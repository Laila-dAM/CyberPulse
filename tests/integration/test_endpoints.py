def test_get_latest_metrics(authenticated_client):
    response = authenticated_client.get("/metrics/latest")
    assert response.status_code == 200
    assert "cpu" in response.json()


def test_get_all_metrics(authenticated_client):
    response = authenticated_client.get("/metrics")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_metric_history(authenticated_client):
    response = authenticated_client.get("/metrics/history?limit=10")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_alerts_endpoint(authenticated_client):
    response = authenticated_client.get("/alerts")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_prediction_endpoint(client):
    response = client.get("/predict")
    assert response.status_code == 200
    assert "prediction" in response.json()


def test_invalid_route(client):
    response = client.get("/nonexistent")
    assert response.status_code == 404
