"""Tests for Spark JAR job submission."""

from __future__ import annotations

from scripts.on_serverless.jobs import EMRServerlessJobManager


def test_submit_jar_sync(mock_config, mock_boto3_clients, mock_emr_client):
    """submit_spark_jar with is_sync=True waits for completion."""
    mgr = EMRServerlessJobManager(mock_config)
    result = mgr.submit_spark_jar(
        jar="s3://bucket/app.jar",
        main_class="com.example.Main",
        is_sync=True,
        timeout=10,
    )
    assert result["state"] == "SUCCESS"
    # Verify the job driver contains the jar
    call_kwargs = mock_emr_client.start_job_run.call_args[1]
    assert (
        call_kwargs["jobDriver"]["sparkSubmit"]["entryPoint"] == "s3://bucket/app.jar"
    )
    assert (
        "--class com.example.Main"
        in call_kwargs["jobDriver"]["sparkSubmit"]["sparkSubmitParameters"]
    )


def test_submit_jar_async(mock_config, mock_boto3_clients):
    """submit_spark_jar with is_sync=False returns immediately."""
    mgr = EMRServerlessJobManager(mock_config)
    result = mgr.submit_spark_jar(
        jar="s3://bucket/app.jar",
        main_class="com.example.Main",
        is_sync=False,
    )
    assert result["state"] == "SUBMITTED"
