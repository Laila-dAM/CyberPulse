
from backend.models.device import Device
from backend.models.models import Organization, OrganizationMember


def test_create_device(authenticated_client):
    response = authenticated_client.post(
        "/devices/",
        json={
            "name": "Production Server",
            "hostname": "server-01",
            "operating_system": "Ubuntu 24.04",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Production Server"
    assert data["hostname"] == "server-01"
    assert data["operating_system"] == "Ubuntu 24.04"
    assert data["status"] == "offline"


def test_list_devices(authenticated_client):
    authenticated_client.post(
        "/devices/",
        json={
            "name": "Server One",
            "hostname": "server-01",
            "operating_system": "Ubuntu",
        },
    )

    response = authenticated_client.get("/devices/")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["hostname"] == "server-01"


def test_get_device(authenticated_client):
    create_response = authenticated_client.post(
        "/devices/",
        json={
            "name": "Application Server",
            "hostname": "app-01",
            "operating_system": "Debian",
        },
    )

    device_id = create_response.json()["id"]

    response = authenticated_client.get(f"/devices/{device_id}")

    assert response.status_code == 200
    assert response.json()["id"] == device_id


def test_update_device(authenticated_client):
    create_response = authenticated_client.post(
        "/devices/",
        json={
            "name": "Old Name",
            "hostname": "server-01",
            "operating_system": "Ubuntu",
        },
    )

    device_id = create_response.json()["id"]

    response = authenticated_client.patch(
        f"/devices/{device_id}",
        json={"name": "Updated Server"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Server"


def test_delete_device(authenticated_client):
    create_response = authenticated_client.post(
        "/devices/",
        json={
            "name": "Temporary Server",
            "hostname": "temp-01",
            "operating_system": "Windows Server",
        },
    )

    device_id = create_response.json()["id"]

    response = authenticated_client.delete(f"/devices/{device_id}")

    assert response.status_code == 204

    get_response = authenticated_client.get(f"/devices/{device_id}")
    assert get_response.status_code == 404


def test_user_cannot_access_another_organizations_device(
    authenticated_client,
    db_session,
):
    other_organization = Organization(
        name="Other Organization",
        slug="other-organization",
    )

    db_session.add(other_organization)
    db_session.flush()

    other_device = Device(
        organization_id=other_organization.id,
        name="Private Server",
        hostname="private-01",
        operating_system="Linux",
        status="offline",
    )

    db_session.add(other_device)
    db_session.commit()
    db_session.refresh(other_device)

    response = authenticated_client.get(
        f"/devices/{other_device.id}"
    )

    assert response.status_code == 404


def test_viewer_cannot_create_device(authenticated_client, db_session):
    organization_id = int(
        authenticated_client.headers["X-Organization-ID"]
    )

    membership = (
        db_session.query(OrganizationMember)
        .filter(
            OrganizationMember.organization_id == organization_id
        )
        .first()
    )

    membership.role = "viewer"
    db_session.commit()

    response = authenticated_client.post(
        "/devices/",
        json={
            "name": "Unauthorized Server",
            "hostname": "unauthorized-01",
            "operating_system": "Linux",
        },
    )

    assert response.status_code == 403
