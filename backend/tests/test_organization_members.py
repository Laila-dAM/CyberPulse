from backend.core.security import create_access_token
from backend.models.models import OrganizationMember, User


def create_user(db_session, email, organization_id, role="member"):
    user = User(
        email=email,
        hashed_password="test-password-hash",
    )
    db_session.add(user)
    db_session.flush()

    membership = OrganizationMember(
        user_id=user.id,
        organization_id=organization_id,
        role=role,
    )
    db_session.add(membership)
    db_session.commit()

    return user


def authenticate_as(client, user, organization_id):
    token = create_access_token(str(user.id))
    client.cookies.set("access_token", token)
    client.headers.update({"X-Organization-ID": str(organization_id)})
    return client


def test_list_organization_members(authenticated_client):
    response = authenticated_client.get("/organizations/members/")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["email"] == "backend-integration@example.com"
    assert response.json()[0]["role"] == "owner"


def test_add_organization_member(authenticated_client, db_session):
    organization_id = int(
        authenticated_client.headers["X-Organization-ID"]
    )
    user = User(
        email="new-member@example.com",
        hashed_password="test-password-hash",
    )
    db_session.add(user)
    db_session.commit()

    response = authenticated_client.post(
        "/organizations/members/",
        json={"email": user.email, "role": "member"},
    )

    assert response.status_code == 201
    assert response.json()["email"] == user.email
    assert response.json()["role"] == "member"

    membership = (
        db_session.query(OrganizationMember)
        .filter_by(
            organization_id=organization_id,
            user_id=user.id,
        )
        .first()
    )
    assert membership is not None


def test_add_existing_member_returns_conflict(
    authenticated_client,
    db_session,
):
    organization_id = int(
        authenticated_client.headers["X-Organization-ID"]
    )
    user = create_user(
        db_session,
        "existing-member@example.com",
        organization_id,
    )

    response = authenticated_client.post(
        "/organizations/members/",
        json={"email": user.email, "role": "member"},
    )

    assert response.status_code == 409


def test_add_unknown_user_returns_not_found(authenticated_client):
    response = authenticated_client.post(
        "/organizations/members/",
        json={"email": "unknown@example.com", "role": "member"},
    )

    assert response.status_code == 404


def test_update_member_role(authenticated_client, db_session):
    organization_id = int(
        authenticated_client.headers["X-Organization-ID"]
    )
    user = create_user(
        db_session,
        "role-change@example.com",
        organization_id,
    )

    response = authenticated_client.patch(
        f"/organizations/members/{user.id}/role",
        json={"role": "viewer"},
    )

    assert response.status_code == 200
    assert response.json()["role"] == "viewer"


def test_remove_member(authenticated_client, db_session):
    organization_id = int(
        authenticated_client.headers["X-Organization-ID"]
    )
    user = create_user(
        db_session,
        "remove-member@example.com",
        organization_id,
    )

    response = authenticated_client.delete(
        f"/organizations/members/{user.id}"
    )

    assert response.status_code == 204

    membership = (
        db_session.query(OrganizationMember)
        .filter_by(
            organization_id=organization_id,
            user_id=user.id,
        )
        .first()
    )
    assert membership is None


def test_last_owner_cannot_be_removed(
    authenticated_client,
    db_session,
):
    owner = (
        db_session.query(User)
        .filter_by(email="backend-integration@example.com")
        .first()
    )

    response = authenticated_client.delete(
        f"/organizations/members/{owner.id}"
    )

    assert response.status_code == 409


def test_last_owner_cannot_be_demoted(
    authenticated_client,
    db_session,
):
    owner = (
        db_session.query(User)
        .filter_by(email="backend-integration@example.com")
        .first()
    )

    response = authenticated_client.patch(
        f"/organizations/members/{owner.id}/role",
        json={"role": "admin"},
    )

    assert response.status_code == 409


def test_viewer_cannot_add_members(
    authenticated_client,
    db_session,
):
    organization_id = int(
        authenticated_client.headers["X-Organization-ID"]
    )
    viewer = create_user(
        db_session,
        "viewer@example.com",
        organization_id,
        role="viewer",
    )
    authenticate_as(authenticated_client, viewer, organization_id)

    response = authenticated_client.post(
        "/organizations/members/",
        json={"email": "someone@example.com", "role": "member"},
    )

    assert response.status_code == 403


def test_member_cannot_access_another_organizations_member(
    authenticated_client,
    db_session,
):
    organization_id = int(
        authenticated_client.headers["X-Organization-ID"]
    )
    other_user = User(
        email="other-owner@example.com",
        hashed_password="test-password-hash",
    )
    db_session.add(other_user)
    db_session.flush()

    from backend.models.models import Organization

    other_organization = Organization(
        name="Other Organization",
        slug="other-organization",
    )
    db_session.add(other_organization)
    db_session.flush()

    db_session.add(
        OrganizationMember(
            user_id=other_user.id,
            organization_id=other_organization.id,
            role="owner",
        )
    )
    db_session.commit()

    response = authenticated_client.delete(
        f"/organizations/members/{other_user.id}"
    )

    assert response.status_code == 404

def test_admin_cannot_change_another_admin_role(
    authenticated_client,
    db_session,
):
    organization_id = int(
        authenticated_client.headers["X-Organization-ID"]
    )
    admin = create_user(
        db_session,
        "admin@example.com",
        organization_id,
        role="admin",
    )
    another_admin = create_user(
        db_session,
        "another-admin@example.com",
        organization_id,
        role="admin",
    )
    authenticate_as(authenticated_client, admin, organization_id)

    response = authenticated_client.patch(
        f"/organizations/members/{another_admin.id}/role",
        json={"role": "viewer"},
    )

    assert response.status_code == 403


def test_admin_cannot_remove_another_admin(
    authenticated_client,
    db_session,
):
    organization_id = int(
        authenticated_client.headers["X-Organization-ID"]
    )
    admin = create_user(
        db_session,
        "admin-remove@example.com",
        organization_id,
        role="admin",
    )
    another_admin = create_user(
        db_session,
        "another-admin-remove@example.com",
        organization_id,
        role="admin",
    )
    authenticate_as(authenticated_client, admin, organization_id)

    response = authenticated_client.delete(
        f"/organizations/members/{another_admin.id}"
    )

    assert response.status_code == 403


def test_admin_cannot_add_another_admin(
    authenticated_client,
    db_session,
):
    organization_id = int(
        authenticated_client.headers["X-Organization-ID"]
    )
    admin = create_user(
        db_session,
        "admin-add@example.com",
        organization_id,
        role="admin",
    )
    new_user = User(
        email="new-admin@example.com",
        hashed_password="test-password-hash",
    )
    db_session.add(new_user)
    db_session.commit()

    authenticate_as(authenticated_client, admin, organization_id)

    response = authenticated_client.post(
        "/organizations/members/",
        json={"email": new_user.email, "role": "admin"},
    )

    assert response.status_code == 403


def test_admin_cannot_promote_member_to_admin(
    authenticated_client,
    db_session,
):
    organization_id = int(
        authenticated_client.headers["X-Organization-ID"]
    )
    admin = create_user(
        db_session,
        "admin-promote@example.com",
        organization_id,
        role="admin",
    )
    member = create_user(
        db_session,
        "member-promote@example.com",
        organization_id,
        role="member",
    )
    authenticate_as(authenticated_client, admin, organization_id)

    response = authenticated_client.patch(
        f"/organizations/members/{member.id}/role",
        json={"role": "admin"},
    )

    assert response.status_code == 403
