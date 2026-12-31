import json
import os
import sqlite3
from pathlib import Path

import stripe
from flask import Flask, jsonify, redirect, render_template, request, session, url_for

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")

stripe.api_key = os.getenv("STRIPE_SECRET_KEY", "")
WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET", "")

DB_PATH = Path(__file__).with_name("shop.db")

# Prices are stored in smallest currency unit (e.g., paise for INR, cents for USD).
CURRENCY = "inr"
SAMPLE_PRODUCTS = [
    ("mech-kb", "Compact Mechanical Keyboard", 499900, "Hot-swappable 65% board with tactile switches."),
    ("desk-mat", "Desk Mat (900x400mm)", 129900, "Water-resistant stitched-edge cloth surface."),
    ("mug-term", "Insulated Desk Mug", 89900, "Double-wall stainless steel, 350 ml."),
]


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS products (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                unit_amount INTEGER NOT NULL,
                description TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stripe_session_id TEXT UNIQUE NOT NULL,
                customer_email TEXT,
                amount_total INTEGER NOT NULL,
                currency TEXT NOT NULL,
                status TEXT NOT NULL,
                items_json TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        for pid, name, amount, desc in SAMPLE_PRODUCTS:
            conn.execute(
                """
                INSERT OR IGNORE INTO products (id, name, unit_amount, description)
                VALUES (?, ?, ?, ?)
                """,
                (pid, name, amount, desc),
            )


def get_cart() -> dict[str, int]:
    return session.setdefault("cart", {})


def build_cart_items(cart: dict[str, int]) -> tuple[list[dict], int]:
    if not cart:
        return [], 0
    placeholders = ",".join("?" for _ in cart)
    with get_db() as conn:
        rows = conn.execute(
            f"SELECT id, name, unit_amount, description FROM products WHERE id IN ({placeholders})",
            tuple(cart.keys()),
        ).fetchall()

    items = []
    subtotal = 0
    for row in rows:
        qty = cart.get(row["id"], 0)
        if qty <= 0:
            continue
        line_total = row["unit_amount"] * qty
        subtotal += line_total
        items.append(
            {
                "id": row["id"],
                "name": row["name"],
                "description": row["description"],
                "unit_amount": row["unit_amount"],
                "qty": qty,
                "line_total": line_total,
            }
        )
    return items, subtotal


@app.template_filter("money")
def format_money(unit_amount: int) -> str:
    symbol = "₹" if CURRENCY == "inr" else "$"
    return f"{symbol}{unit_amount / 100:,.2f}"


@app.route("/", methods=["GET"])
def index():
    with get_db() as conn:
        products = conn.execute(
            "SELECT id, name, unit_amount, description FROM products"
        ).fetchall()
    cart = get_cart()
    cart_items, subtotal = build_cart_items(cart)
    return render_template(
        "index.html",
        products=products,
        cart_items=cart_items,
        subtotal=subtotal,
    )


@app.post("/cart/add/<product_id>")
def add_to_cart(product_id: str):
    with get_db() as conn:
        exists = conn.execute("SELECT 1 FROM products WHERE id = ?", (product_id,)).fetchone()
    if exists:
        cart = get_cart()
        cart[product_id] = cart.get(product_id, 0) + 1
        session.modified = True
    return redirect(url_for("index"))


@app.post("/cart/remove/<product_id>")
def remove_from_cart(product_id: str):
    cart = get_cart()
    if product_id in cart:
        cart[product_id] -= 1
        if cart[product_id] <= 0:
            del cart[product_id]
        session.modified = True
    return redirect(url_for("index"))


@app.post("/checkout")
def checkout():
    if not stripe.api_key:
        return "STRIPE_SECRET_KEY is not configured.", 500

    cart = get_cart()
    cart_items, _ = build_cart_items(cart)
    if not cart_items:
        return redirect(url_for("index"))

    line_items = [
        {
            "price_data": {
                "currency": CURRENCY,
                "product_data": {
                    "name": item["name"],
                    "description": item["description"],
                },
                "unit_amount": item["unit_amount"],
            },
            "quantity": item["qty"],
        }
        for item in cart_items
    ]

    checkout_session = stripe.checkout.Session.create(
        mode="payment",
        line_items=line_items,
        metadata={"cart_json": json.dumps({i["id"]: i["qty"] for i in cart_items})},
        success_url=url_for("success", _external=True) + "?session_id={CHECKOUT_SESSION_ID}",
        cancel_url=url_for("cancel", _external=True),
    )
    return redirect(checkout_session.url, code=303)


@app.get("/success")
def success():
    session_id = request.args.get("session_id", "")
    order = None
    if session_id and stripe.api_key:
        checkout_session = stripe.checkout.Session.retrieve(session_id)
        if checkout_session.payment_status == "paid":
            session.pop("cart", None)
            with get_db() as conn:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO orders
                        (stripe_session_id, customer_email, amount_total, currency, status, items_json)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        checkout_session.id,
                        (checkout_session.customer_details or {}).get("email"),
                        checkout_session.amount_total or 0,
                        checkout_session.currency or CURRENCY,
                        checkout_session.payment_status,
                        checkout_session.metadata.get("cart_json", "{}"),
                    ),
                )
                order = conn.execute(
                    "SELECT * FROM orders WHERE stripe_session_id = ?",
                    (checkout_session.id,),
                ).fetchone()
    return render_template("success.html", order=order)


@app.get("/cancel")
def cancel():
    return render_template("cancel.html")


@app.post("/webhook")
def webhook():
    payload = request.get_data()
    sig_header = request.headers.get("Stripe-Signature", "")
    if not WEBHOOK_SECRET:
        return jsonify({"error": "Webhook secret not set"}), 400

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, WEBHOOK_SECRET)
    except (ValueError, stripe.error.SignatureVerificationError):
        return jsonify({"error": "Invalid signature"}), 400

    if event["type"] == "checkout.session.completed":
        cs = event["data"]["object"]
        with get_db() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO orders
                    (stripe_session_id, customer_email, amount_total, currency, status, items_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    cs["id"],
                    (cs.get("customer_details") or {}).get("email"),
                    cs.get("amount_total", 0),
                    cs.get("currency", CURRENCY),
                    cs.get("payment_status", "paid"),
                    (cs.get("metadata") or {}).get("cart_json", "{}"),
                ),
            )

    return jsonify({"received": True})


if __name__ == "__main__":
    init_db()
    app.run(debug=True)