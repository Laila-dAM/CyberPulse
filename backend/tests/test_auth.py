import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.core.database import Base, get_db_session
from backend.core.config import pwd_context
from backend.main import app
from backend.models.models import User, Organization, OrganizationMember


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    previous_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_db_session] = override_get_db

    with TestClient(app) as test_client:
        yield test_client, TestingSessionLocal

    app.dependency_overrides.clear()
    app.dependency_overrides.update(previous_overrides)
    engine.dispose()


def test_register_creates_user_organization_and_owner(client):
    test_client, session_factory = client

    response = test_client.post(
        "/auth/register",
        json={
            "email": "owner@example.com",
            "password": "StrongPassword123",
            "organization_name": "CyberPulse",
        },
    )

    assert response.status_code == 200

    db = session_factory()
    try:
        user = db.query(User).filter_by(email="owner@example.com").first()
        assert user is not None
        assert pwd_context.verify("StrongPassword123", user.hashed_password)

        organization = db.query(Organization).filter_by(
            name="CyberPulse"
        ).first()
        assert organization is not None

        membership = db.query(OrganizationMember).filter_by(
            user_id=user.id,
            organization_id=organization.id,
        ).first()

        assert membership is not None
        assert membership.role == "owner"
    finally:
        db.close()


def test_register_without_organization_name(client):
    test_client, session_factory = client

    response = test_client.post(
        "/auth/register",
        json={
            "email": "default@example.com",
            "password": "StrongPassword123",
        },
    )

    assert response.status_code == 200

    db = session_factory()
    try:
        organization = db.query(Organization).first()
        assert organization is not None
        assert organization.name == "default Workspace"
    finally:
        db.close()


def test_register_rejects_duplicate_email(client):
    test_client, _ = client

    payload = {
        "email": "duplicate@example.com",
        "password": "StrongPassword123",
        "organization_name": "CyberPulse",
    }

    first_response = test_client.post("/auth/register", json=payload)
    second_response = test_client.post("/auth/register", json=payload)

    assert first_response.status_code == 200
    assert second_response.status_code == 400
    assert second_response.json()["detail"] == "Email already registered"


def test_register_generates_unique_organization_slugs(client):
    test_client, session_factory = client

    first_response = test_client.post(
        "/auth/register",
        json={
            "email": "first@example.com",
            "password": "StrongPassword123",
            "organization_name": "My Company",
        },
    )

    second_response = test_client.post(
        "/auth/register",
        json={
            "email": "second@example.com",
            "password": "StrongPassword123",
            "organization_name": "My Company",
        },
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    db = session_factory()
    try:
        organizations = db.query(Organization).order_by(
            Organization.id
        ).all()

        assert len(organizations) == 2
        assert organizations[0].slug == "my-company"
        assert organizations[1].slug == "my-company-2"
    finally:
        db.close()
