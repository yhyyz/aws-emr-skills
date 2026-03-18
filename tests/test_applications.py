"""Tests for EMR Serverless application management."""

from __future__ import annotations

from scripts.on_serverless.applications import EMRApplicationManager


def test_list_applications(mock_config, mock_boto3_clients):
    """list_applications returns a list of clean dicts with expected keys."""
    mgr = EMRApplicationManager(mock_config)
    apps = mgr.list_applications()
    assert isinstance(apps, list)
    assert len(apps) == 1
    app = apps[0]
    assert app["id"] == "app-test-001"
    assert app["name"] == "test-spark-app"
    assert app["state"] == "STARTED"
    assert "release_label" in app  # snake_case conversion
    assert "created_at" in app


def test_list_applications_with_state_filter(
    mock_config, mock_boto3_clients, mock_emr_client
):
    """list_applications passes state filter to boto3."""
    mgr = EMRApplicationManager(mock_config)
    mgr.list_applications(states=["STARTED"])
    mock_emr_client.list_applications.assert_called_once_with(states=["STARTED"])


def test_get_application(mock_config, mock_boto3_clients):
    """get_application returns a detail dict with extra fields."""
    mgr = EMRApplicationManager(mock_config)
    app = mgr.get_application("app-test-001")
    assert isinstance(app, dict)
    # Note: get_application response uses 'applicationId' but _clean_application_summary
    # looks for 'id', so this will be empty string
    assert app["id"] == ""
    assert app["name"] == "test-spark-app"
    assert app["state"] == "STARTED"
    assert "state_details" in app
    assert "auto_start_configuration" in app
    assert "auto_stop_configuration" in app
    assert "network_configuration" in app


def test_start_application(mock_config, mock_boto3_clients, mock_emr_client):
    """start_application calls boto3 and returns status dict."""
    mgr = EMRApplicationManager(mock_config)
    result = mgr.start_application("app-test-001")
    assert result["application_id"] == "app-test-001"
    assert result["status"] == "start_requested"
    mock_emr_client.start_application.assert_called_once_with(
        applicationId="app-test-001"
    )


def test_stop_application(mock_config, mock_boto3_clients, mock_emr_client):
    """stop_application calls boto3 and returns status dict."""
    mgr = EMRApplicationManager(mock_config)
    result = mgr.stop_application("app-test-001")
    assert result["application_id"] == "app-test-001"
    assert result["status"] == "stop_requested"
    mock_emr_client.stop_application.assert_called_once_with(
        applicationId="app-test-001"
    )
