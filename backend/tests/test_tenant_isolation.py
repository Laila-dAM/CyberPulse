from backend.models.alert import Alert
from backend.models.metric import Metric
from backend.models.models import Organization


def create_other_organization(db_session):
    organization = Organization(
        name="Other Organization",
        slug="other-organization",
    )
    db_session.add(organization)
    db_session.commit()
    return organization


def test_metrics_are_isolated_by_organization(
    authenticated_client,
    db_session,
):
    organization_id = int(
        authenticated_client.headers["X-Organization-ID"]
    )
    other_organization = create_other_organization(db_session)

    db_session.add_all([
        Metric(organization_id=organization_id, cpu=25.0),
        Metric(organization_id=other_organization.id, cpu=95.0),
        Metric(organization_id=None, cpu=50.0),
    ])
    db_session.commit()

    response = authenticated_client.get("/metrics/")

    assert response.status_code == 200
    metrics = response.json()
    assert len(metrics) == 1
    assert metrics[0]["cpu"] == 25.0


def test_alerts_are_isolated_by_organization(
    authenticated_client,
    db_session,
):
    organization_id = int(
        authenticated_client.headers["X-Organization-ID"]
    )
    other_organization = create_other_organization(db_session)

    db_session.add_all([
        Alert(
            organization_id=organization_id,
            metric_name="cpu",
            severity="warning",
            message="Own organization alert",
        ),
        Alert(
            organization_id=other_organization.id,
            metric_name="cpu",
            severity="critical",
            message="Other organization alert",
        ),
        Alert(
            organization_id=None,
            metric_name="ram",
            severity="warning",
            message="Legacy alert",
        ),
    ])
    db_session.commit()

    response = authenticated_client.get("/alerts/")

    assert response.status_code == 200
    alerts = response.json()
    assert len(alerts) == 1
    assert alerts[0]["message"] == "Own organization alert"
