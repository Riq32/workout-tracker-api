from marshmallow import Schema, fields, validate, validates_schema, ValidationError

from models import ALLOWED_CATEGORIES


# ---------- lightweight "summary" schemas (used inside nested output so we don't
# ---------- recurse forever: Exercise -> Workout -> Exercise -> ...) ----------

class ExerciseSummarySchema(Schema):
    id = fields.Int(dump_only=True)
    name = fields.Str(dump_only=True)
    category = fields.Str(dump_only=True)
    equipment_needed = fields.Bool(dump_only=True)


class WorkoutSummarySchema(Schema):
    id = fields.Int(dump_only=True)
    date = fields.Date(dump_only=True)
    duration_minutes = fields.Int(dump_only=True)


# ---------- join table schema ----------

class WorkoutExerciseSchema(Schema):
    id = fields.Int(dump_only=True)
    workout_id = fields.Int(dump_only=True)
    exercise_id = fields.Int(required=True)
    reps = fields.Int(allow_none=True, validate=validate.Range(min=1, error="reps must be greater than 0"))
    sets = fields.Int(allow_none=True, validate=validate.Range(min=1, error="sets must be greater than 0"))
    duration_seconds = fields.Int(
        allow_none=True, validate=validate.Range(min=1, error="duration_seconds must be greater than 0")
    )
    exercise = fields.Nested(ExerciseSummarySchema, dump_only=True)

    # --- Schema validation #1: at least one of reps/sets/duration must be given ---
    @validates_schema
    def validate_progress_data(self, data, **kwargs):
        if not data.get("reps") and not data.get("sets") and not data.get("duration_seconds"):
            raise ValidationError(
                "Provide at least one of reps, sets, or duration_seconds.",
                field_name="_schema",
            )


# ---------- Exercise ----------

class ExerciseSchema(Schema):
    id = fields.Int(dump_only=True)
    # --- Schema validation #2: name length ---
    name = fields.Str(required=True, validate=validate.Length(min=1, max=100, error="name must be 1-100 characters"))
    # --- Schema validation #3: category must be one of the allowed values ---
    category = fields.Str(
        required=True,
        validate=validate.OneOf(ALLOWED_CATEGORIES, error="category must be one of: {choices}"),
    )
    equipment_needed = fields.Bool(load_default=False)


class ExerciseDetailSchema(ExerciseSchema):
    """Used for GET /exercises/<id> - includes the workouts this exercise appears in."""

    workouts = fields.Nested(WorkoutSummarySchema, many=True, dump_only=True)


# ---------- Workout ----------

class WorkoutSchema(Schema):
    id = fields.Int(dump_only=True)
    date = fields.Date(required=True)
    # --- Schema validation #4: sane bounds on duration ---
    duration_minutes = fields.Int(
        required=True, validate=validate.Range(min=1, max=600, error="duration_minutes must be between 1 and 600")
    )
    notes = fields.Str(allow_none=True, validate=validate.Length(max=1000))


class WorkoutDetailSchema(WorkoutSchema):
    """Used for GET /workouts/<id> - includes each exercise plus its reps/sets/duration."""

    workout_exercises = fields.Nested(WorkoutExerciseSchema, many=True, dump_only=True)


# ---------- ready-to-use instances ----------

exercise_schema = ExerciseSchema()
exercises_schema = ExerciseSchema(many=True)
exercise_detail_schema = ExerciseDetailSchema()

workout_schema = WorkoutSchema()
workouts_schema = WorkoutSchema(many=True)
workout_detail_schema = WorkoutDetailSchema()

workout_exercise_schema = WorkoutExerciseSchema()
