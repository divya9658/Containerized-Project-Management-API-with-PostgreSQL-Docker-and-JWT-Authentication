"""
Shared pytest fixtures for integration tests.

Per the task's own FAQ guidance, integration tests run against an in-memory
SQLite database (rather than requiring a live Postgres instance) so the full
HTTP request lifecycle - routing, middleware, validation, services,
repositories, ORM models - can be exercised quickly and in isolation.
"""
import os

# Must be set before `app.main` (and therefore `app.core.config`) is
# imported: the app's startup event calls Base.metadata.create_all() and
# optionally seeds demo data against this URL. Pointing it at an in-memory
# SQLite DB means tests never require a live Postgres instance, and disabling
# seeding keeps that startup step a no-op (each test builds its own isolated
# schema/data via the `db_session`/`client` fixtures below instead).
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("SEED_DEMO_DATA", "false")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def registered_user(client):
    payload = {"email": "alice@example.com", "password": "SuperSecret123"}
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 201
    return payload


@pytest.fixture()
def auth_headers(client, registered_user):
    response = client.post(
        "/api/auth/login",
        json={"email": registered_user["email"], "password": registered_user["password"]},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def other_auth_headers(client):
    payload = {"email": "bob@example.com", "password": "AnotherSecret123"}
    client.post("/api/auth/register", json=payload)
    response = client.post("/api/auth/login", json=payload)
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
