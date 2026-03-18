"""Tests for Hive query job submission."""

from __future__ import annotations

from scripts.on_serverless.jobs import EMRServerlessJobManager


def test_submit_hive_query_sync(mock_config, mock_boto3_clients, mock_emr_client):
    """submit_hive_query with is_sync=True waits for completion."""
    mgr = EMRServerlessJobManager(mock_config)
    result = mgr.submit_hive_query(
        query="SHOW DATABASES",
        is_sync=True,
        timeout=10,
    )
    assert result["state"] == "SUCCESS"
    call_kwargs = mock_emr_client.start_job_run.call_args[1]
    assert call_kwargs["jobDriver"]["hive"]["query"] == "SHOW DATABASES"


def test_submit_hive_with_parameters(mock_config, mock_boto3_clients, mock_emr_client):
    """submit_hive_query passes parameters correctly."""
    mgr = EMRServerlessJobManager(mock_config)
    mgr.submit_hive_query(
        query="SELECT * FROM db.table",
        parameters="--hiveconf mapred.reduce.tasks=10",
        is_sync=False,
    )
    call_kwargs = mock_emr_client.start_job_run.call_args[1]
    assert (
        call_kwargs["jobDriver"]["hive"]["parameters"]
        == "--hiveconf mapred.reduce.tasks=10"
    )
