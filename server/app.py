from flask import Flask, request, jsonify
from flask_migrate import Migrate
from marshmallow import ValidationError
from sqlalchemy.exc import IntegrityError

from models import db, Exercise, Workout, WorkoutExercise
from schemas import (
    exercise_schema,
    exercises_schema,
    exercise_detail_schema,
    workout_schema,
    workouts_schema,
    workout_detail_schema,
    workout_exercise_schema,
)

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///app.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

migrate = Migrate(app, db)
db.init_app(app)


def db_error_message(err):
    """Pull a readable message out of an IntegrityError/ValueError."""
    if isinstance(err, IntegrityError):
        return str(err.orig)
    return str(err)


@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "resource not found"}), 404


# --------------------------------------------------------------------------
# The Workouts
# --------------------------------------------------------------------------

@app.get("/workouts")
def list_workouts():
    workouts = Workout.query.all()
    return jsonify(workouts_schema.dump(workouts)), 200


@app.get("/workouts/<int:id>")
def get_workout(id):
    workout = db.session.get(Workout, id)
    if not workout:
        return jsonify({"error": f"Workout {id} not found"}), 404
    return jsonify(workout_detail_schema.dump(workout)), 200


@app.post("/workouts")
def create_workout():
    json_data = request.get_json(silent=True) or {}
    try:
        data = workout_schema.load(json_data)
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 400

    try:
        workout = Workout(
            date=data["date"],
            duration_minutes=data["duration_minutes"],
            notes=data.get("notes"),
        )
        db.session.add(workout)
        db.session.commit()
    except (IntegrityError, ValueError) as err:
        db.session.rollback()
        return jsonify({"errors": [db_error_message(err)]}), 400

    return jsonify(workout_schema.dump(workout)), 201


@app.delete("/workouts/<int:id>")
def delete_workout(id):
    workout = db.session.get(Workout, id)
    if not workout:
        return jsonify({"error": f"Workout {id} not found"}), 404
    db.session.delete(workout)  # cascade also deletes its WorkoutExercises
    db.session.commit()
    return "", 204


# --------------------------------------------------------------------------
# The Exercises
# --------------------------------------------------------------------------

@app.get("/exercises")
def list_exercises():
    exercises = Exercise.query.all()
    return jsonify(exercises_schema.dump(exercises)), 200


@app.get("/exercises/<int:id>")
def get_exercise(id):
    exercise = db.session.get(Exercise, id)
    if not exercise:
        return jsonify({"error": f"Exercise {id} not found"}), 404
    return jsonify(exercise_detail_schema.dump(exercise)), 200


@app.post("/exercises")
def create_exercise():
    json_data = request.get_json(silent=True) or {}
    try:
        data = exercise_schema.load(json_data)
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 400

    try:
        exercise = Exercise(
            name=data["name"],
            category=data["category"],
            equipment_needed=data.get("equipment_needed", False),
        )
        db.session.add(exercise)
        db.session.commit()
    except (IntegrityError, ValueError) as err:
        db.session.rollback()
        return jsonify({"errors": [db_error_message(err)]}), 400

    return jsonify(exercise_schema.dump(exercise)), 201


@app.delete("/exercises/<int:id>")
def delete_exercise(id):
    exercise = db.session.get(Exercise, id)
    if not exercise:
        return jsonify({"error": f"Exercise {id} not found"}), 404
    db.session.delete(exercise)  # cascade also deletes its WorkoutExercises
    db.session.commit()
    return "", 204


# --------------------------------------------------------------------------
# Adding an Exercise to a Workout session
# --------------------------------------------------------------------------

@app.post("/workouts/<int:workout_id>/exercises/<int:exercise_id>/workout_exercises")
def add_exercise_to_workout(workout_id, exercise_id):
    workout = db.session.get(Workout, workout_id)
    if not workout:
        return jsonify({"error": f"Workout {workout_id} not found"}), 404

    exercise = db.session.get(Exercise, exercise_id)
    if not exercise:
        return jsonify({"error": f"Exercise {exercise_id} not found"}), 404

    json_data = request.get_json(silent=True) or {}
    json_data["exercise_id"] = exercise_id  # comes from the URL, not the body

    try:
        data = workout_exercise_schema.load(json_data)
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 400

    try:
        workout_exercise = WorkoutExercise(
            workout_id=workout_id,
            exercise_id=exercise_id,
            reps=data.get("reps"),
            sets=data.get("sets"),
            duration_seconds=data.get("duration_seconds"),
        )
        db.session.add(workout_exercise)
        db.session.commit()
    except (IntegrityError, ValueError) as err:
        db.session.rollback()
        return jsonify({"errors": [db_error_message(err)]}), 400

    return jsonify(workout_exercise_schema.dump(workout_exercise)), 201


if __name__ == "__main__":
    app.run(port=5555, debug=True)
