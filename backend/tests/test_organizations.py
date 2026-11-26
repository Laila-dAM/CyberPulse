import pytest

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from backend.core.database import Base
from backend.models.models import User, Organization, OrganizationMember


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)

    TestingSession = sessionmaker(bind=engine)
    session = TestingSession()

    yield session

    session.close()
    engine.dispose()


def test_create_organization(db):
    organization = Organization(
        name="CyberPulse",
        slug="cyberpulse",
    )

    db.add(organization)
    db.commit()

    assert organization.id is not None
    assert organization.name == "CyberPulse"


def test_create_organization_membership(db):
    user = User(
        email="owner@example.com",
        hashed_password="hashed-password",
    )
    organization = Organization(
        name="CyberPulse",
        slug="cyberpulse",
    )

    db.add_all([user, organization])
    db.commit()

    membership = OrganizationMember(
        user_id=user.id,
        organization_id=organization.id,
        role="owner",
    )

    db.add(membership)
    db.commit()

    assert membership.user.email == "owner@example.com"
    assert membership.organization.name == "CyberPulse"


@pytest.mark.parametrize(
    "role",
    ["owner", "admin", "member", "viewer"],
)
def test_valid_organization_roles(db, role):
    user = User(
        email=f"{role}@example.com",
        hashed_password="hashed-password",
    )
    organization = Organization(
        name="CyberPulse",
        slug=f"cyberpulse-{role}",
    )

    db.add_all([user, organization])
    db.commit()

    membership = OrganizationMember(
        user_id=user.id,
        organization_id=organization.id,
        role=role,
    )

    db.add(membership)
    db.commit()

    assert membership.role == role


def test_duplicate_organization_membership(db):
    user = User(
        email="member@example.com",
        hashed_password="hashed-password",
    )
    organization = Organization(
        name="CyberPulse",
        slug="cyberpulse",
    )

    db.add_all([user, organization])
    db.commit()

    membership = OrganizationMember(
        user_id=user.id,
        organization_id=organization.id,
        role="member",
    )

    db.add(membership)
    db.commit()

    duplicate = OrganizationMember(
        user_id=user.id,
        organization_id=organization.id,
        role="admin",
    )

    db.add(duplicate)

    with pytest.raises(IntegrityError):
        db.commit()

    db.rollback()


def test_invalid_organization_role(db):
    user = User(
        email="invalid@example.com",
        hashed_password="hashed-password",
    )
    organization = Organization(
        name="CyberPulse",
        slug="cyberpulse",
    )

    db.add_all([user, organization])
    db.commit()

    membership = OrganizationMember(
        user_id=user.id,
        organization_id=organization.id,
        role="superadmin",
    )

    db.add(membership)

    with pytest.raises(IntegrityError):
        db.commit()

    db.rollback()