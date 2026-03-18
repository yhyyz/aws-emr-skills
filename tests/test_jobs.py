"""Tests for EMR Serverless job management — SQL and lifecycle."""

from __future__ import annotations

from scripts.on_serverless.jobs import EMRServerlessJobManager


def test_submit_spark_sql_sync(mock_config, mock_boto3_clients, mock_emr_client):
    """submit_spark_sql with is_sync=True waits for terminal state."""
    mgr = EMRServerlessJobManager(mock_config)
    result = mgr.submit_spark_sql(sql="SELECT 1", is_sync=True, timeout=10)
    assert result["state"] == "SUCCESS"
    assert result["job_run_id"] == "job-run-001"
    # Verify start_job_run was called
    mock_emr_client.start_job_run.assert_called_once()


def test_submit_spark_sql_async(mock_config, mock_boto3_clients, mock_emr_client):
    """submit_spark_sql with is_sync=False returns immediately."""
    mgr = EMRServerlessJobManager(mock_config)
    result = mgr.submit_spark_sql(sql="SELECT 1", is_sync=False)
    assert result["state"] == "SUBMITTED"
    assert result["job_run_id"] == "job-run-001"


def test_get_job_run(mock_config, mock_boto3_clients):
    """get_job_run returns clean dict with snake_case keys."""
    mgr = EMRServerlessJobManager(mock_config)
    result = mgr.get_job_run("job-run-001")
    assert result["job_run_id"] == "job-run-001"
    assert result["state"] == "SUCCESS"
    assert "created_at" in result
    assert "execution_role" in result


def test_cancel_job_run(mock_config, mock_boto3_clients, mock_emr_client):
    """cancel_job_run returns confirmation dict."""
    mgr = EMRServerlessJobManager(mock_config)
    result = mgr.cancel_job_run("job-run-001")
    assert result["job_run_id"] == "job-run-001"
    assert result["cancelled"] is True


def test_list_job_runs(mock_config, mock_boto3_clients):
    """list_job_runs returns list of summary dicts."""
    mgr = EMRServerlessJobManager(mock_config)
    runs = mgr.list_job_runs()
    assert isinstance(runs, list)
    assert len(runs) == 1
    assert runs[0]["job_run_id"] == "job-run-001"
    assert runs[0]["state"] == "SUCCESS"


def test_get_driver_log(mock_config, mock_boto3_clients):
    """get_driver_log returns decompressed log lines."""
    mgr = EMRServerlessJobManager(mock_config)
    lines = mgr.get_driver_log("job-run-001")
    assert isinstance(lines, list)
    assert len(lines) == 3
    assert lines[0] == "line1"


def test_get_stderr_log(mock_config, mock_boto3_clients):
    """get_stderr_log returns decompressed log lines."""
    mgr = EMRServerlessJobManager(mock_config)
    lines = mgr.get_stderr_log("job-run-001")
    assert isinstance(lines, list)
    assert len(lines) == 3


def test_mask_secrets():
    """_mask_secrets masks long alphanumeric strings."""
    result = EMRServerlessJobManager._mask_secrets("key=AKIAIOSFODNN7EXAMPLE123")
    assert "***" in result
    assert "AKIAIOSFODNN7EXAMPLE123" not in result
