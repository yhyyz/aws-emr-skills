"""Tests for PySpark script job submission."""

from __future__ import annotations

from scripts.on_serverless.jobs import EMRServerlessJobManager


def test_submit_pyspark_sync(mock_config, mock_boto3_clients, mock_emr_client):
    """submit_pyspark with is_sync=True waits for completion."""
    mgr = EMRServerlessJobManager(mock_config)
    result = mgr.submit_pyspark(
        script="s3://bucket/scripts/job.py",
        is_sync=True,
        timeout=10,
    )
    assert result["state"] == "SUCCESS"
    call_kwargs = mock_emr_client.start_job_run.call_args[1]
    assert (
        call_kwargs["jobDriver"]["sparkSubmit"]["entryPoint"]
        == "s3://bucket/scripts/job.py"
    )


def test_submit_pyspark_with_args(mock_config, mock_boto3_clients, mock_emr_client):
    """submit_pyspark passes args correctly."""
    mgr = EMRServerlessJobManager(mock_config)
    mgr.submit_pyspark(
        script="s3://bucket/scripts/job.py",
        args=["--input", "s3://data/input"],
        is_sync=False,
    )
    call_kwargs = mock_emr_client.start_job_run.call_args[1]
    assert call_kwargs["jobDriver"]["sparkSubmit"]["entryPointArguments"] == [
        "--input",
        "s3://data/input",
    ]
