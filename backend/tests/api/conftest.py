import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core import files
from app.core.database import Base, get_db
from app.main import app
from app.models import contracts  # noqa: F401
from app.api import routes


@pytest.fixture
def client(tmp_path, monkeypatch):
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(test_engine, "connect")
    def enable_foreign_keys(connection, _record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(test_engine)
    test_sessions = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    rules_path = Path(__file__).parents[2] / "app" / "risk" / "rules.json"
    rules = json.loads(rules_path.read_text(encoding="utf-8"))
    with test_sessions() as db:
        if db.query(contracts.Rule).count() == 0:
            for rule in rules:
                db.add(contracts.Rule(id=rule["id"], category=rule["category"], patterns=rule["patterns"], condition=rule.get("condition"), weight=rule["weight"], explanation=rule["explanation"], recommendation=rule["recommendation"]))
            db.commit()

    def override_get_db():
        db = test_sessions()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    app.state.test_session_factory = test_sessions
    monkeypatch.setattr(files, "UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(routes, "UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(routes.settings, "DEMO_API_KEY", None)
    routes._upload_attempts.clear()

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        del app.state.test_session_factory
        Base.metadata.drop_all(test_engine)
        test_engine.dispose()
