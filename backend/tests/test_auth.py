
import inspect

import pytest

from fastapi import Depends, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.core.config import create_access_token, pwd_context
from backend.core.database import Base, get_db_session
from backend.core.deps import (
    OrganizationContext,
    get_current_user,
    get_current_organization,
    require_roles,
)
from backend.main import app
from backend.models.models import (
    User,
    Organization,
    OrganizationMember,
)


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

    try:
        with TestClient(app) as test_client:
            yield test_client, TestingSessionLocal
    finally:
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
        user = db.query(User).filter_by(
            email="owner@example.com"
        ).first()

        assert user is not None
        assert pwd_context.verify(
            "StrongPassword123",
            user.hashed_password,
        )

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

    first_response = test_client.post(
        "/auth/register",
        json=payload,
    )

    second_response = test_client.post(
        "/auth/register",
        json=payload,
    )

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


def test_get_current_user_rejects_missing_token(client):
    _, session_factory = client
    db = session_factory()

    try:
        with pytest.raises(HTTPException) as exc:
            get_current_user(
                access_token=None,
                db=db,
            )

        assert exc.value.status_code == 401
        assert exc.value.detail == "Not authenticated"
    finally:
        db.close()


def test_get_current_user_rejects_invalid_token(client):
    _, session_factory = client
    db = session_factory()

    try:
        with pytest.raises(HTTPException) as exc:
            get_current_user(
                access_token="invalid-token",
                db=db,
            )

        assert exc.value.status_code == 401
        assert exc.value.detail == "Invalid token"
    finally:
        db.close()


def test_get_current_user_rejects_nonexistent_user(client):
    _, session_factory = client
    db = session_factory()

    try:
        token = create_access_token({"sub": "999"})

        with pytest.raises(HTTPException) as exc:
            get_current_user(
                access_token=token,
                db=db,
            )

        assert exc.value.status_code == 401
        assert exc.value.detail == "User not found"
    finally:
        db.close()


def test_get_current_user_returns_database_user(client):
    _, session_factory = client
    db = session_factory()

    try:
        user = User(
            email="authenticated@example.com",
            hashed_password=pwd_context.hash("StrongPassword123"),
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        token = create_access_token({"sub": str(user.id)})

        authenticated_user = get_current_user(
            access_token=token,
            db=db,
        )

        assert isinstance(authenticated_user, User)
        assert authenticated_user.id == user.id
        assert authenticated_user.email == user.email
    finally:
        db.close()


def test_get_current_organization_returns_context(client):
    _, session_factory = client
    db = session_factory()

    try:
        user = User(
            email="member@example.com",
            hashed_password="hashed-password",
        )

        organization = Organization(
            name="CyberPulse",
            slug="cyberpulse",
            is_active=1,
        )

        db.add_all([user, organization])
        db.commit()
        db.refresh(user)
        db.refresh(organization)

        membership = OrganizationMember(
            user_id=user.id,
            organization_id=organization.id,
            role="owner",
        )

        db.add(membership)
        db.commit()

        context = get_current_organization(
            organization_id=organization.id,
            current_user=user,
            db=db,
        )

        assert context.user.id == user.id
        assert context.organization.id == organization.id
        assert context.role == "owner"
    finally:
        db.close()


def test_get_current_organization_rejects_nonexistent_organization(client):
    _, session_factory = client
    db = session_factory()

    try:
        user = User(
            email="member@example.com",
            hashed_password="hashed-password",
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        with pytest.raises(HTTPException) as exc:
            get_current_organization(
                organization_id=999,
                current_user=user,
                db=db,
            )

        assert exc.value.status_code == 404
        assert exc.value.detail == "Organization not found"
    finally:
        db.close()


def test_get_current_organization_rejects_inactive_organization(client):
    _, session_factory = client
    db = session_factory()

    try:
        user = User(
            email="member@example.com",
            hashed_password="hashed-password",
        )

        organization = Organization(
            name="Inactive Company",
            slug="inactive-company",
            is_active=0,
        )

        db.add_all([user, organization])
        db.commit()
        db.refresh(user)
        db.refresh(organization)

        with pytest.raises(HTTPException) as exc:
            get_current_organization(
                organization_id=organization.id,
                current_user=user,
                db=db,
            )

        assert exc.value.status_code == 404
        assert exc.value.detail == "Organization not found"
    finally:
        db.close()


def test_get_current_organization_rejects_non_member(client):
    _, session_factory = client
    db = session_factory()

    try:
        user = User(
            email="outsider@example.com",
            hashed_password="hashed-password",
        )

        organization = Organization(
            name="Private Company",
            slug="private-company",
            is_active=1,
        )

        db.add_all([user, organization])
        db.commit()
        db.refresh(user)
        db.refresh(organization)

        with pytest.raises(HTTPException) as exc:
            get_current_organization(
                organization_id=organization.id,
                current_user=user,
                db=db,
            )

        assert exc.value.status_code == 403
        assert exc.value.detail == (
            "You are not a member of this organization"
        )
    finally:
        db.close()


@pytest.mark.parametrize(
    "role",
    ["owner", "admin", "member", "viewer"],
)
def test_require_roles_accepts_allowed_role(role):
    context = OrganizationContext(
        user=None,
        organization=None,
        role=role,
    )

    checker = require_roles(role)

    result = checker(context=context)

    assert result is context


@pytest.mark.parametrize(
    ("user_role", "allowed_roles"),
    [
        ("member", ("owner", "admin")),
        ("viewer", ("owner", "admin")),
        ("admin", ("owner",)),
        ("owner", ("admin",)),
    ],
)
def test_require_roles_rejects_unauthorized_role(
    user_role,
    allowed_roles,
):
    context = OrganizationContext(
        user=None,
        organization=None,
        role=user_role,
    )

    checker = require_roles(*allowed_roles)

    with pytest.raises(HTTPException) as exc:
        checker(context=context)

    assert exc.value.status_code == 403
    assert exc.value.detail == "Insufficient organization permissions"


@pytest.mark.parametrize(
    "allowed_roles",
    [
        (),
        ("invalid",),
        ("owner", "invalid"),
    ],
)
def test_require_roles_rejects_invalid_configuration(allowed_roles):
    with pytest.raises(ValueError):
        require_roles(*allowed_roles)


def test_require_roles_uses_current_organization_dependency():
    checker = require_roles("owner", "admin")

    parameter = inspect.signature(checker).parameters["context"]

    assert parameter.default.dependency is get_current_organization