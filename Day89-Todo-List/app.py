import os
from datetime import datetime
from pathlib import Path

from flask import Flask, flash, jsonify, redirect, render_template, request, url_for
from flask_sqlalchemy import SQLAlchemy

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"
INSTANCE_DIR.mkdir(exist_ok=True)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-change-in-production")
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{INSTANCE_DIR / 'todos.db'}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

VALID_STATUSES = ("todo", "doing", "done")
VALID_PRIORITIES = ("low", "medium", "high")


class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    notes = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="todo")
    priority = db.Column(db.String(20), nullable=False, default="medium")
    due_date = db.Column(db.String(20), nullable=True)
    completed = db.Column(db.Boolean, nullable=False, default=False)
    position = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "notes": self.notes or "",
            "status": self.status,
            "priority": self.priority,
            "due_date": self.due_date or "",
            "completed": self.completed,
            "position": self.position,
        }


@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    priority = request.args.get("priority", "").strip().lower()

    query = Task.query
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(Task.title.ilike(like), Task.notes.ilike(like)))
    if priority in VALID_PRIORITIES:
        query = query.filter(Task.priority == priority)

    tasks = query.order_by(Task.position.asc(), Task.id.desc()).all()
    columns = {
        "todo": [t for t in tasks if t.status == "todo"],
        "doing": [t for t in tasks if t.status == "doing"],
        "done": [t for t in tasks if t.status == "done"],
    }
    return render_template("index.html", columns=columns, q=q, priority=priority)


@app.post("/tasks")
def create_task():
    title = request.form.get("title", "").strip()
    notes = request.form.get("notes", "").strip() or None
    priority = request.form.get("priority", "medium").lower()
    due_date = request.form.get("due_date", "").strip() or None
    status = request.form.get("status", "todo").lower()

    if not title:
        flash("Task title is required.", "error")
        return redirect(url_for("index"))

    if priority not in VALID_PRIORITIES:
        priority = "medium"
    if status not in VALID_STATUSES:
        status = "todo"

    task = Task(
        title=title,
        notes=notes,
        priority=priority,
        due_date=due_date,
        status=status,
        completed=(status == "done"),
    )
    db.session.add(task)
    db.session.commit()
    flash("Task added.", "success")
    return redirect(url_for("index"))


@app.post("/tasks/<int:task_id>/toggle")
def toggle_task(task_id: int):
    task = db.get_or_404(Task, task_id)
    task.completed = not task.completed
    task.status = "done" if task.completed else "todo"
    db.session.commit()
    return redirect(url_for("index"))


@app.post("/tasks/<int:task_id>/delete")
def delete_task(task_id: int):
    task = db.get_or_404(Task, task_id)
    db.session.delete(task)
    db.session.commit()
    flash("Task deleted.", "success")
    return redirect(url_for("index"))


@app.patch("/api/tasks/<int:task_id>")
def api_update_task(task_id: int):
    task = db.get_or_404(Task, task_id)
    payload = request.get_json(silent=True) or {}

    if "status" in payload and payload["status"] in VALID_STATUSES:
        task.status = payload["status"]
        task.completed = task.status == "done"
    if "completed" in payload:
        task.completed = bool(payload["completed"])
        if task.completed:
            task.status = "done"
        elif task.status == "done":
            task.status = "todo"
    if "position" in payload:
        try:
            task.position = int(payload["position"])
        except (TypeError, ValueError):
            pass
    if "title" in payload and str(payload["title"]).strip():
        task.title = str(payload["title"]).strip()

    db.session.commit()
    return jsonify(task=task.to_dict())


with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)