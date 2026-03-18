"""Tests for EMR on EKS job run management."""

from __future__ import annotations

import pytest
from botocore.exceptions import ClientError

from scripts.on_eks.job_runs import EMRContainersJobRunManager


# ---------------------------------------------------------------------------
# Test constants for EMR on EKS job runs
# ---------------------------------------------------------------------------

_VC_ID = "vc-test-001"
_JOB_RUN_ID = "job-eks-001"
_JOB_NAME = "test-eks-spark-job"
_JOB_ARN = (
    "arn:aws:emr-containers:us-east-1:123456789012:"
    f"/virtualclusters/{_VC_ID}/jobruns/{_JOB_RUN_ID}"
)
_EKS_EXEC_ROLE = "arn:aws:iam::123456789012:role/test-eks-role"
_ENTRY_POINT = "s3://test-bucket/scripts/spark_job.py"


def test_submit_spark_job(mock_config, mock_boto3_clients, mock_emr_client):
    """submit_spark_job returns job run info dict with expected keys."""
    mock_config.virtual_cluster_id = _VC_ID
    mock_config.eks_execution_role_arn = _EKS_EXEC_ROLE

    mock_emr_client.start_job_run.return_value = {
        "id": _JOB_RUN_ID,
        "name": _JOB_NAME,
        "arn": _JOB_ARN,
        "virtualClusterId": _VC_ID,
    }

    mgr = EMRContainersJobRunManager(mock_config)
    result = mgr.submit_spark_job(
        virtual_cluster_id=None,
        entry_point=_ENTRY_POINT,
        name=_JOB_NAME,
    )

    assert result["id"] == _JOB_RUN_ID
    assert result["name"] == _JOB_NAME
    assert result["virtual_cluster_id"] == _VC_ID
    assert result["state"] == "PENDING"
    assert result["execution_role_arn"] == _EKS_EXEC_ROLE
    mock_emr_client.start_job_run.assert_called_once()


def test_submit_spark_job_missing_virtual_cluster_id(
    mock_config,
    mock_boto3_clients,
):
    """submit_spark_job raises RuntimeError when virtual_cluster_id is missing."""
    # mock_config.virtual_cluster_id defaults to None
    mock_config.virtual_cluster_id = None

    mgr = EMRContainersJobRunManager(mock_config)
    with pytest.raises(RuntimeError, match="Virtual cluster ID is not configured"):
        mgr.submit_spark_job(virtual_cluster_id=None, entry_point=_ENTRY_POINT)


def test_submit_spark_job_missing_execution_role(
    mock_config,
    mock_boto3_clients,
):
    """submit_spark_job raises RuntimeError when execution role ARN is missing."""
    mock_config.virtual_cluster_id = _VC_ID
    mock_config.eks_execution_role_arn = None

    mgr = EMRContainersJobRunManager(mock_config)
    with pytest.raises(RuntimeError, match="EKS execution role ARN is not configured"):
        mgr.submit_spark_job(virtual_cluster_id=None, entry_point=_ENTRY_POINT)


def test_describe_job_run(mock_config, mock_boto3_clients, mock_emr_client):
    """describe_job_run returns a clean dict with snake_case keys."""
    mock_config.virtual_cluster_id = _VC_ID

    mock_emr_client.describe_job_run.return_value = {
        "jobRun": {
            "id": _JOB_RUN_ID,
            "name": _JOB_NAME,
            "arn": _JOB_ARN,
            "virtualClusterId": _VC_ID,
            "state": "COMPLETED",
            "stateDetails": "",
            "createdAt": "2024-01-01T00:00:00Z",
            "finishedAt": "2024-01-01T00:05:00Z",
            "executionRoleArn": _EKS_EXEC_ROLE,
            "releaseLabel": "emr-7.1.0-latest",
        }
    }

    mgr = EMRContainersJobRunManager(mock_config)
    result = mgr.describe_job_run(_JOB_RUN_ID)

    assert result["id"] == _JOB_RUN_ID
    assert result["state"] == "COMPLETED"
    assert result["virtual_cluster_id"] == _VC_ID
    assert result["execution_role_arn"] == _EKS_EXEC_ROLE
    assert "created_at" in result
    assert "release_label" in result
    mock_emr_client.describe_job_run.assert_called_once_with(
        virtualClusterId=_VC_ID,
        id=_JOB_RUN_ID,
    )


def test_list_job_runs(mock_config, mock_boto3_clients, mock_emr_client):
    """list_job_runs returns list of summary dicts."""
    mock_config.virtual_cluster_id = _VC_ID

    mock_emr_client.list_job_runs.return_value = {
        "jobRuns": [
            {
                "id": _JOB_RUN_ID,
                "name": _JOB_NAME,
                "arn": _JOB_ARN,
                "virtualClusterId": _VC_ID,
                "state": "COMPLETED",
                "stateDetails": "",
                "createdAt": "2024-01-01T00:00:00Z",
                "finishedAt": "2024-01-01T00:05:00Z",
                "executionRoleArn": _EKS_EXEC_ROLE,
                "releaseLabel": "emr-7.1.0-latest",
            }
        ]
    }

    mgr = EMRContainersJobRunManager(mock_config)
    runs = mgr.list_job_runs()

    assert isinstance(runs, list)
    assert len(runs) == 1
    assert runs[0]["id"] == _JOB_RUN_ID
    assert runs[0]["state"] == "COMPLETED"
    assert runs[0]["virtual_cluster_id"] == _VC_ID


def test_list_job_runs_with_state_filter(
    mock_config, mock_boto3_clients, mock_emr_client
):
    """list_job_runs passes state filter to boto3."""
    mock_config.virtual_cluster_id = _VC_ID

    mock_emr_client.list_job_runs.return_value = {"jobRuns": []}

    mgr = EMRContainersJobRunManager(mock_config)
    mgr.list_job_runs(states=["RUNNING", "PENDING"])

    mock_emr_client.list_job_runs.assert_called_once_with(
        virtualClusterId=_VC_ID,
        states=["RUNNING", "PENDING"],
        maxResults=50,
    )


def test_cancel_job_run(mock_config, mock_boto3_clients, mock_emr_client):
    """cancel_job_run returns confirmation dict."""
    mock_config.virtual_cluster_id = _VC_ID

    mock_emr_client.cancel_job_run.return_value = {}

    mgr = EMRContainersJobRunManager(mock_config)
    result = mgr.cancel_job_run(_JOB_RUN_ID)

    assert result["id"] == _JOB_RUN_ID
    assert result["virtual_cluster_id"] == _VC_ID
    assert result["status"] == "cancel_requested"
    mock_emr_client.cancel_job_run.assert_called_once_with(
        virtualClusterId=_VC_ID,
        id=_JOB_RUN_ID,
    )


def test_cancel_job_run_client_error(mock_config, mock_boto3_clients, mock_emr_client):
    """cancel_job_run raises RuntimeError on ClientError."""
    mock_config.virtual_cluster_id = _VC_ID

    mock_emr_client.cancel_job_run.side_effect = ClientError(
        {"Error": {"Code": "ResourceNotFoundException", "Message": "Not found"}},
        "CancelJobRun",
    )

    mgr = EMRContainersJobRunManager(mock_config)
    with pytest.raises(RuntimeError, match="Failed to cancel job run"):
        mgr.cancel_job_run("job-nonexistent")
