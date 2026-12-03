
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.core.database import Base, get_db_session
from backend.main import app


@pytest.fixture
def db_session():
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

    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()
        engine.dispose()


@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    previous_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_db_session] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)

@pytest.fixture
def authenticated_client(client, db_session):
    from backend.core.security import create_access_token
    from backend.models.models import Organization, OrganizationMember, User

    user = User(
        email="backend-integration@example.com",
        hashed_password="test-password-hash",
    )
    organization = Organization(
        name="Backend Test Organization",
        slug="backend-test-organization",
    )

    db_session.add_all([user, organization])
    db_session.flush()

    db_session.add(
        OrganizationMember(
            user_id=user.id,
            organization_id=organization.id,
            role="owner",
        )
    )
    db_session.commit()

    token = create_access_token(str(user.id))
    client.cookies.set("access_token", token)
    client.headers.update({"X-Organization-ID": str(organization.id)})

    return client
