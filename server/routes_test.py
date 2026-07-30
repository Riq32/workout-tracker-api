from datetime import date

from models import db, Exercise, Workout, WorkoutExercise


class TestExerciseRoutes:
    def test_create_and_list_exercises(self, test_client):
        response = test_client.post(
            "/exercises",
            json={"name": "Burpee", "category": "cardio", "equipment_needed": False},
        )
        assert response.status_code == 201
        assert response.json["name"] == "Burpee"

        response = test_client.get("/exercises")
        assert response.status_code == 200
        assert len(response.json) == 1

    def test_create_exercise_rejects_invalid_category(self, test_client):
        response = test_client.post("/exercises", json={"name": "Burpee", "category": "not-real"})
        assert response.status_code == 400
        assert "errors" in response.json

    def test_get_exercise_includes_workouts(self, test_client):
        exercise = Exercise(name="Squat", category="strength")
        workout = Workout(date=date(2026, 8, 1), duration_minutes=30)
        db.session.add_all([exercise, workout])
        db.session.commit()
        db.session.add(WorkoutExercise(workout_id=workout.id, exercise_id=exercise.id, reps=10, sets=3))
        db.session.commit()

        response = test_client.get(f"/exercises/{exercise.id}")
        assert response.status_code == 200
        assert len(response.json["workouts"]) == 1

    def test_get_exercise_404(self, test_client):
        response = test_client.get("/exercises/999")
        assert response.status_code == 404

    def test_delete_exercise_cascades(self, test_client):
        exercise = Exercise(name="Squat", category="strength")
        workout = Workout(date=date(2026, 8, 1), duration_minutes=30)
        db.session.add_all([exercise, workout])
        db.session.commit()
        db.session.add(WorkoutExercise(workout_id=workout.id, exercise_id=exercise.id, reps=10, sets=3))
        db.session.commit()

        response = test_client.delete(f"/exercises/{exercise.id}")
        assert response.status_code == 204
        assert WorkoutExercise.query.count() == 0


class TestWorkoutRoutes:
    def test_create_and_get_workout(self, test_client):
        response = test_client.post(
            "/workouts", json={"date": "2026-08-01", "duration_minutes": 40, "notes": "Leg day"}
        )
        assert response.status_code == 201
        workout_id = response.json["id"]

        response = test_client.get(f"/workouts/{workout_id}")
        assert response.status_code == 200
        assert response.json["workout_exercises"] == []

    def test_create_workout_rejects_non_positive_duration(self, test_client):
        response = test_client.post(
            "/workouts", json={"date": "2026-08-01", "duration_minutes": 0}
        )
        assert response.status_code == 400
        assert "errors" in response.json

    def test_delete_workout_cascades(self, test_client):
        workout = Workout(date=date(2026, 8, 1), duration_minutes=40)
        exercise = Exercise(name="Squat", category="strength")
        db.session.add_all([workout, exercise])
        db.session.commit()
        db.session.add(WorkoutExercise(workout_id=workout.id, exercise_id=exercise.id, reps=10, sets=3))
        db.session.commit()

        response = test_client.delete(f"/workouts/{workout.id}")
        assert response.status_code == 204
        assert WorkoutExercise.query.count() == 0


class TestWorkoutExerciseRoutes:
    def test_add_exercise_to_workout(self, test_client):
        workout = Workout(date=date(2026, 8, 1), duration_minutes=40)
        exercise = Exercise(name="Squat", category="strength")
        db.session.add_all([workout, exercise])
        db.session.commit()

        response = test_client.post(
            f"/workouts/{workout.id}/exercises/{exercise.id}/workout_exercises",
            json={"reps": 10, "sets": 3},
        )
        assert response.status_code == 201
        assert response.json["exercise"]["name"] == "Squat"

        detail = test_client.get(f"/workouts/{workout.id}")
        assert len(detail.json["workout_exercises"]) == 1

    def test_add_exercise_requires_progress_data(self, test_client):
        """Schema-level validation: at least one of reps/sets/duration_seconds
        must be provided."""
        workout = Workout(date=date(2026, 8, 1), duration_minutes=40)
        exercise = Exercise(name="Squat", category="strength")
        db.session.add_all([workout, exercise])
        db.session.commit()

        response = test_client.post(
            f"/workouts/{workout.id}/exercises/{exercise.id}/workout_exercises", json={}
        )
        assert response.status_code == 400
        assert "errors" in response.json

    def test_add_exercise_to_missing_workout_404s(self, test_client):
        exercise = Exercise(name="Squat", category="strength")
        db.session.add(exercise)
        db.session.commit()

        response = test_client.post(
            f"/workouts/999/exercises/{exercise.id}/workout_exercises", json={"reps": 5, "sets": 5}
        )
        assert response.status_code == 404
