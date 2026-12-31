import os
from pathlib import Path
from flask import Flask, flash, jsonify, redirect, render_template, request, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import IntegrityError

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"
INSTANCE_DIR.mkdir(exist_ok=True)

DB_PATH = INSTANCE_DIR / "cafes.db"

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-change-in-production")
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DB_PATH}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


class Cafe(db.Model):
    __tablename__ = "cafe"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(250), unique=True, nullable=False)
    map_url = db.Column(db.String(500), nullable=False)
    img_url = db.Column(db.String(500), nullable=False)
    location = db.Column(db.String(250), nullable=False)
    has_sockets = db.Column(db.Boolean, nullable=False, default=False)
    has_toilet = db.Column(db.Boolean, nullable=False, default=False)
    has_wifi = db.Column(db.Boolean, nullable=False, default=False)
    can_take_calls = db.Column(db.Boolean, nullable=False, default=False)
    seats = db.Column(db.String(250), nullable=True)
    coffee_price = db.Column(db.String(250), nullable=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "map_url": self.map_url,
            "img_url": self.img_url,
            "location": self.location,
            "amenities": {
                "has_sockets": self.has_sockets,
                "has_toilet": self.has_toilet,
                "has_wifi": self.has_wifi,
                "can_take_calls": self.can_take_calls,
            },
            "seats": self.seats,
            "coffee_price": self.coffee_price,
        }


def parse_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


@app.route("/")
def index():
    location = request.args.get("location", "").strip()
    search = request.args.get("q", "").strip()
    need_wifi = request.args.get("wifi") == "1"
    need_sockets = request.args.get("sockets") == "1"
    need_toilet = request.args.get("toilet") == "1"
    need_calls = request.args.get("calls") == "1"

    query = Cafe.query
    if location:
        query = query.filter(Cafe.location == location)
    if search:
        like = f"%{search}%"
        query = query.filter(
            db.or_(Cafe.name.ilike(like), Cafe.location.ilike(like))
        )
    if need_wifi:
        query = query.filter(Cafe.has_wifi.is_(True))
    if need_sockets:
        query = query.filter(Cafe.has_sockets.is_(True))
    if need_toilet:
        query = query.filter(Cafe.has_toilet.is_(True))
    if need_calls:
        query = query.filter(Cafe.can_take_calls.is_(True))

    cafes = query.order_by(Cafe.name.asc()).all()
    locations = [
        row[0]
        for row in db.session.query(Cafe.location)
        .distinct()
        .order_by(Cafe.location.asc())
        .all()
    ]

    return render_template(
        "index.html",
        cafes=cafes,
        locations=locations,
        filters={
            "location": location,
            "q": search,
            "wifi": need_wifi,
            "sockets": need_sockets,
            "toilet": need_toilet,
            "calls": need_calls,
        },
    )


@app.route("/add", methods=["GET", "POST"])
def add_cafe():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        map_url = request.form.get("map_url", "").strip()
        img_url = request.form.get("img_url", "").strip()
        location = request.form.get("location", "").strip()
        seats = request.form.get("seats", "").strip() or None
        coffee_price = request.form.get("coffee_price", "").strip() or None

        if not all([name, map_url, img_url, location]):
            flash("Name, map URL, image URL, and location are required.", "error")
            return render_template("add.html"), 400

        cafe = Cafe(
            name=name,
            map_url=map_url,
            img_url=img_url,
            location=location,
            has_sockets=parse_bool(request.form.get("has_sockets")),
            has_toilet=parse_bool(request.form.get("has_toilet")),
            has_wifi=parse_bool(request.form.get("has_wifi")),
            can_take_calls=parse_bool(request.form.get("can_take_calls")),
            seats=seats,
            coffee_price=coffee_price,
        )

        db.session.add(cafe)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash(f'A cafe named "{name}" already exists.', "error")
            return render_template("add.html"), 409

        flash(f'Added "{cafe.name}" to the directory.', "success")
        return redirect(url_for("index"))

    return render_template("add.html")


@app.route("/delete/<int:cafe_id>", methods=["POST"])
def delete_cafe(cafe_id: int):
    cafe = db.session.get(Cafe, cafe_id)
    if cafe is None:
        flash("Cafe not found.", "error")
        return redirect(url_for("index"))

    name = cafe.name
    db.session.delete(cafe)
    db.session.commit()
    flash(f'Removed "{name}".', "success")
    return redirect(url_for("index"))


# --- REST API endpoints (Day 66 compatibility) ---


@app.get("/api/cafes")
def api_all_cafes():
    cafes = Cafe.query.order_by(Cafe.id.asc()).all()
    return jsonify(cafes=[c.to_dict() for c in cafes])


@app.get("/api/cafes/random")
def api_random_cafe():
    cafe = Cafe.query.order_by(db.func.random()).first()
    if cafe is None:
        return jsonify(error={"Not Found": "No cafes in database."}), 404
    return jsonify(cafe=cafe.to_dict())


@app.post("/api/cafes")
def api_add_cafe():
    data = request.get_json(silent=True) or request.form
    required = ("name", "map_url", "img_url", "location")
    if not all(data.get(field) for field in required):
        return jsonify(error="Missing required fields: name, map_url, img_url, location"), 400

    cafe = Cafe(
        name=str(data["name"]).strip(),
        map_url=str(data["map_url"]).strip(),
        img_url=str(data["img_url"]).strip(),
        location=str(data["location"]).strip(),
        has_sockets=parse_bool(data.get("has_sockets", False)),
        has_toilet=parse_bool(data.get("has_toilet", False)),
        has_wifi=parse_bool(data.get("has_wifi", False)),
        can_take_calls=parse_bool(data.get("can_take_calls", False)),
        seats=data.get("seats"),
        coffee_price=data.get("coffee_price"),
    )
    db.session.add(cafe)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="Cafe with that name already exists."), 409

    return jsonify(response={"success": "Successfully added the new cafe.", "id": cafe.id}), 201


@app.delete("/api/cafes/<int:cafe_id>")
def api_delete_cafe(cafe_id: int):
    cafe = db.session.get(Cafe, cafe_id)
    if cafe is None:
        return jsonify(error={"Not Found": "Cafe ID not found."}), 404

    db.session.delete(cafe)
    db.session.commit()
    return jsonify(response={"success": "Cafe deleted."}), 200


with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)