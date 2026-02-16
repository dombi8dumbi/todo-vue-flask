from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
CORS(app)

# Base SQLite (un fichier todo.db sera créé dans ce dossier)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///todo.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# -------- TABLE Task ----------
class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    done = db.Column(db.Boolean, default=False, nullable=False)
    remind_at = db.Column(db.String(50), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "done": self.done,
            "remind_at": self.remind_at,
        }

# Crée la base + table si elles n'existent pas
with app.app_context():
    db.create_all()

# -------- ROUTES ----------
@app.route("/tasks", methods=["GET"])
def get_tasks():
    tasks = Task.query.order_by(Task.id.desc()).all()
    return jsonify([t.to_dict() for t in tasks]), 200

@app.route("/tasks", methods=["POST"])
def add_task():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()

    if not title:
        return jsonify({"error": "Le champ 'title' est requis"}), 400

    task = Task(title=title, done=False, remind_at=None)
    db.session.add(task)
    db.session.commit()

    return jsonify(task.to_dict()), 201

@app.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    task = Task.query.get(task_id)
    if not task:
        return jsonify({"error": "Tâche introuvable"}), 404

    db.session.delete(task)
    db.session.commit()
    return jsonify({"message": "Tâche supprimée"}), 200

@app.route("/tasks/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    task = Task.query.get(task_id)
    if not task:
        return jsonify({"error": "Tâche introuvable"}), 404

    data = request.get_json(silent=True) or {}

    if "title" in data:
        title = (data.get("title") or "").strip()
        if not title:
            return jsonify({"error": "Le champ 'title' est requis"}), 400
        task.title = title

    done = data.get("done")
    if isinstance(done, bool):
        task.done = done

    if "remind_at" in data:
        remind_at = data.get("remind_at")
        if remind_at is None:
            task.remind_at = None
        elif isinstance(remind_at, str):
            task.remind_at = remind_at

    db.session.commit()
    return jsonify(task.to_dict()), 200

if __name__ == "__main__":
    app.run(debug=True)
