#!/usr/bin/env python3
import pytest

from app import app
from models import db


@pytest.fixture(scope="function")
def test_client():
    """Spins up a fresh in-memory SQLite DB for each test, and tears it
    down afterward so tests never leak state into one another."""
    app.config["TESTING"] = True
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    with app.app_context():
        db.create_all()

        yield app.test_client()

        db.session.remove()
        db.drop_all()
