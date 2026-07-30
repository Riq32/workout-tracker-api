from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError

from models import db, Exercise, Workout, WorkoutExercise


class TestExercise:
    def test_can_be_created(self, test_client):
        exercise = Exercise(name="Push-up", category="strength", equipment_needed=False)
        db.session.add(exercise)
        db.session.commit()

        assert exercise.id is not None

    def test_model_validation_rejects_blank_name(self, test_client):
        with pytest.raises(ValueError):
            Exercise(name="   ", category="strength")

    def test_model_validation_rejects_invalid_category(self, test_client):
        with pytest.raises(ValueError):
            Exercise(name="Squat", category="not-a-real-category")

    def test_table_constraint_rejects_duplicate_name(self, test_client):
        db.session.add(Exercise(name="Plank", category="mobility"))
        db.session.commit()

        db.session.add(Exercise(name="Plank", category="mobility"))
        with pytest.raises(IntegrityError):
            db.session.commit()


class TestWorkout:
    def test_can_be_created(self, test_client):
        workout = Workout(date=date(2026, 8, 1), duration_minutes=30)
        db.session.add(workout)
        db.session.commit()

        assert workout.id is not None

    def test_model_validation_rejects_non_positive_duration(self, test_client):
        with pytest.raises(ValueError):
            Workout(date=date(2026, 8, 1), duration_minutes=0)


class TestWorkoutExercise:
    def test_relationships_and_association_proxies(self, test_client):
        """Covers: WorkoutExercise belongs to Workout/Exercise, Workout has
        many WorkoutExercises, and the has-many-through association proxies
        on both sides."""
        workout = Workout(date=date(2026, 8, 1), duration_minutes=30)
        exercise = Exercise(name="Row", category="cardio")
        db.session.add_all([workout, exercise])
        db.session.commit()

        we = WorkoutExercise(workout_id=workout.id, exercise_id=exercise.id, reps=10, sets=3)
        db.session.add(we)
        db.session.commit()

        assert we in workout.workout_exercises
        assert we in exercise.workout_exercises
        assert exercise in workout.exercises
        assert workout in exercise.workouts

    def test_model_validation_rejects_non_positive_reps(self, test_client):
        with pytest.raises(ValueError):
            WorkoutExercise(reps=0)

    def test_table_constraint_rejects_non_positive_sets(self, test_client):
        workout = Workout(date=date(2026, 8, 1), duration_minutes=30)
        exercise = Exercise(name="Row", category="cardio")
        db.session.add_all([workout, exercise])
        db.session.commit()

        we = WorkoutExercise(workout_id=workout.id, exercise_id=exercise.id)
        db.session.add(we)
        db.session.commit()

        # Bypass the Python-level validator with raw SQL to prove the
        # DB-level CHECK constraint holds independently of it.
        with pytest.raises(IntegrityError):
            db.session.execute(
                db.text("UPDATE workout_exercises SET sets = -1 WHERE id = :id"), {"id": we.id}
            )
            db.session.commit()
