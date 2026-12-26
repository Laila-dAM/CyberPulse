
from datetime import datetime

from agent.collector import collect_metrics


def test_collect_metrics_returns_expected_sections():
    metrics = collect_metrics()

    assert "timestamp" in metrics
    assert "cpu" in metrics
    assert "memory" in metrics
    assert "disk" in metrics
    assert "network" in metrics
    assert "system" in metrics


def test_collect_metrics_returns_valid_cpu_data():
    metrics = collect_metrics()

    assert 0 <= metrics["cpu"]["usage_percent"] <= 100
    assert metrics["cpu"]["logical_cores"] > 0


def test_collect_metrics_returns_valid_memory_data():
    metrics = collect_metrics()
    memory = metrics["memory"]

    assert memory["total_bytes"] > 0
    assert memory["available_bytes"] >= 0
    assert memory["used_bytes"] >= 0
    assert 0 <= memory["usage_percent"] <= 100


def test_collect_metrics_returns_valid_disk_data():
    metrics = collect_metrics()
    disk = metrics["disk"]

    assert disk["total_bytes"] > 0
    assert disk["used_bytes"] >= 0
    assert disk["free_bytes"] >= 0
    assert 0 <= disk["usage_percent"] <= 100


def test_collect_metrics_returns_valid_network_data():
    metrics = collect_metrics()
    network = metrics["network"]

    assert network["bytes_sent"] >= 0
    assert network["bytes_received"] >= 0


def test_collect_metrics_returns_system_information():
    metrics = collect_metrics()
    system = metrics["system"]

    assert system["hostname"]
    assert system["operating_system"]
    assert system["os_release"]
    assert system["architecture"]


def test_collect_metrics_returns_valid_timestamp():
    metrics = collect_metrics()

    timestamp = datetime.fromisoformat(metrics["timestamp"])

    assert timestamp.tzinfo is not None
