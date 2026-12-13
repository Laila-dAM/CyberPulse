
from backend.models.models import Organization, OrganizationMember


def test_get_organization(authenticated_client):
    response = authenticated_client.get("/organizations/")

    assert response.status_code == 200

    data = response.json()

    assert data["name"] == "Backend Test Organization"
    assert data["slug"] == "backend-test-organization"
    assert data["is_active"] == 1
    assert "id" in data
    assert "created_at" in data


def test_update_organization_name(authenticated_client):
    response = authenticated_client.patch(
        "/organizations/",
        json={"name": "CyberPulse Organization"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "CyberPulse Organization"


def test_viewer_cannot_update_organization(
    authenticated_client,
    db_session,
):
    membership = (
        db_session.query(OrganizationMember)
        .filter(OrganizationMember.role == "owner")
        .first()
    )

    membership.role = "viewer"
    db_session.commit()

    response = authenticated_client.patch(
        "/organizations/",
        json={"name": "Unauthorized Update"},
    )

    assert response.status_code == 403


def test_update_organization_rejects_short_name(
    authenticated_client,
):
    response = authenticated_client.patch(
        "/organizations/",
        json={"name": " "},
    )

    assert response.status_code == 422


def test_organization_data_is_scoped_to_membership(
    authenticated_client,
):
    authenticated_client.headers.update(
        {"X-Organization-ID": "99999"}
    )

    response = authenticated_client.get("/organizations/")

    assert response.status_code == 404


def test_user_cannot_access_another_organizations_data(
    authenticated_client,
    db_session,
):
    other_organization = Organization(
        name="Other Organization",
        slug="other-organization",
    )

    db_session.add(other_organization)
    db_session.commit()

    authenticated_client.headers.update(
        {"X-Organization-ID": str(other_organization.id)}
    )

    response = authenticated_client.get("/organizations/")

    assert response.status_code == 403
