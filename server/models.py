from sqlalchemy import CheckConstraint, UniqueConstraint
from sqlalchemy.ext.associationproxy import association_proxy
from sqlalchemy.orm import validates
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

# Allowed exercise categories - used by both the model validation
# and the Marshmallow schema validation.
ALLOWED_CATEGORIES = ("strength", "cardio", "mobility", "balance", "plyometric")


class Exercise(db.Model):
    __tablename__ = "exercises"

    __table_args__ = (
        # --- Table constraint #1: no two exercises can share a name ---
        UniqueConstraint("name", name="uq_exercises_name"),
        # --- Table constraint #2: category can't be an empty/blank string ---
        CheckConstraint("length(trim(category)) > 0", name="ck_exercises_category_not_blank"),
    )

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    equipment_needed = db.Column(db.Boolean, nullable=False, default=False)

    # Exercise has many WorkoutExercises; deleting an Exercise cleans up its join rows.
    workout_exercises = db.relationship(
        "WorkoutExercise",
        back_populates="exercise",
        cascade="all, delete-orphan",
    )
    # Exercise has many Workouts through WorkoutExercises
    workouts = association_proxy("workout_exercises", "workout")

    # --- Model validation #1: name required, non-blank, trimmed ---
    @validates("name")
    def validate_name(self, key, value):
        if not value or not value.strip():
            raise ValueError("Exercise name cannot be blank.")
        return value.strip()

    # --- Model validation #2: category must be one of the allowed values ---
    @validates("category")
    def validate_category(self, key, value):
        if value not in ALLOWED_CATEGORIES:
            raise ValueError(f"category must be one of {ALLOWED_CATEGORIES}.")
        return value

    def __repr__(self):
        return f"<Exercise {self.id} {self.name}>"


class Workout(db.Model):
    __tablename__ = "workouts"

    __table_args__ = (
        # --- Table constraint #3: a workout can't have zero/negative duration ---
        CheckConstraint("duration_minutes > 0", name="ck_workouts_duration_positive"),
    )

    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False)
    notes = db.Column(db.Text)

    # Workout has many WorkoutExercises; deleting a Workout cleans up its join rows.
    workout_exercises = db.relationship(
        "WorkoutExercise",
        back_populates="workout",
        cascade="all, delete-orphan",
    )
    # Workout has many Exercises through WorkoutExercises
    exercises = association_proxy("workout_exercises", "exercise")

    # --- Model validation #3: duration must be a positive integer ---
    @validates("duration_minutes")
    def validate_duration_minutes(self, key, value):
        if value is None or value <= 0:
            raise ValueError("duration_minutes must be a positive integer.")
        return value

    # --- Model validation #4: date is required ---
    @validates("date")
    def validate_date(self, key, value):
        if value is None:
            raise ValueError("date is required.")
        return value

    def __repr__(self):
        return f"<Workout {self.id} {self.date}>"


class WorkoutExercise(db.Model):
    """Join table: an Exercise placed inside a Workout, with its own reps/sets/duration."""

    __tablename__ = "workout_exercises"

    __table_args__ = (
        # --- Table constraints #4-6: if provided, these numbers must be positive ---
        CheckConstraint("reps IS NULL OR reps > 0", name="ck_we_reps_positive"),
        CheckConstraint("sets IS NULL OR sets > 0", name="ck_we_sets_positive"),
        CheckConstraint("duration_seconds IS NULL OR duration_seconds > 0", name="ck_we_duration_positive"),
    )

    id = db.Column(db.Integer, primary_key=True)
    workout_id = db.Column(db.Integer, db.ForeignKey("workouts.id"), nullable=False)
    exercise_id = db.Column(db.Integer, db.ForeignKey("exercises.id"), nullable=False)
    reps = db.Column(db.Integer)
    sets = db.Column(db.Integer)
    duration_seconds = db.Column(db.Integer)

    workout = db.relationship("Workout", back_populates="workout_exercises")
    exercise = db.relationship("Exercise", back_populates="workout_exercises")

    # --- Model validations #5-7: mirror the table constraints at the Python level ---
    @validates("reps")
    def validate_reps(self, key, value):
        if value is not None and value <= 0:
            raise ValueError("reps must be a positive integer.")
        return value

    @validates("sets")
    def validate_sets(self, key, value):
        if value is not None and value <= 0:
            raise ValueError("sets must be a positive integer.")
        return value

    @validates("duration_seconds")
    def validate_duration_seconds(self, key, value):
        if value is not None and value <= 0:
            raise ValueError("duration_seconds must be a positive integer.")
        return value

    def __repr__(self):
        return f"<WorkoutExercise workout={self.workout_id} exercise={self.exercise_id}>"
