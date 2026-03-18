"""Tests for EMR On EC2 step management."""

from __future__ import annotations

import pytest
from botocore.exceptions import ClientError

from scripts.on_ec2.steps import EMRStepManager


# ---------------------------------------------------------------------------
# Test constants for EMR On EC2 step responses (PascalCase)
# ---------------------------------------------------------------------------

_CLUSTER_ID = "j-ABC123456789"
_STEP_ID = "s-STEP001"

_STEP_SUMMARY = {
    "Id": _STEP_ID,
    "Name": "pyspark-test-step",
    "Status": {
        "State": "COMPLETED",
        "Timeline": {
            "CreationDateTime": "2024-06-01T10:00:00Z",
            "StartDateTime": "2024-06-01T10:01:00Z",
            "EndDateTime": "2024-06-01T10:05:00Z",
        },
        "FailureDetails": {},
    },
    "ActionOnFailure": "CONTINUE",
    "Config": {
        "Jar": "command-runner.jar",
        "Args": ["spark-submit", "--deploy-mode", "cluster", "s3://bucket/script.py"],
    },
}


def test_add_spark_submit_step(mock_config, mock_boto3_clients, mock_emr_client):
    """add_spark_submit_step calls add_job_flow_steps and returns step info."""
    mock_emr_client.add_job_flow_steps.return_value = {
        "StepIds": [_STEP_ID],
    }

    mgr = EMRStepManager(mock_config)
    result = mgr.add_spark_submit_step(
        _CLUSTER_ID,
        "s3://bucket/app.jar",
        name="my-spark-step",
        main_class="com.example.Main",
        args=["--input", "s3://bucket/data"],
        conf={"spark.executor.memory": "4g"},
    )

    assert result["step_id"] == _STEP_ID
    assert result["cluster_id"] == _CLUSTER_ID
    assert result["name"] == "my-spark-step"

    mock_emr_client.add_job_flow_steps.assert_called_once()
    call_kwargs = mock_emr_client.add_job_flow_steps.call_args[1]
    assert call_kwargs["JobFlowId"] == _CLUSTER_ID
    step_cfg = call_kwargs["Steps"][0]
    assert step_cfg["Name"] == "my-spark-step"
    assert step_cfg["HadoopJarStep"]["Jar"] == "command-runner.jar"
    step_args = step_cfg["HadoopJarStep"]["Args"]
    assert "spark-submit" in step_args
    assert "--class" in step_args
    assert "com.example.Main" in step_args
    assert "s3://bucket/app.jar" in step_args


def test_add_pyspark_step(mock_config, mock_boto3_clients, mock_emr_client):
    """add_pyspark_step builds correct spark-submit args for a Python script."""
    mock_emr_client.add_job_flow_steps.return_value = {
        "StepIds": [_STEP_ID],
    }

    mgr = EMRStepManager(mock_config)
    result = mgr.add_pyspark_step(
        _CLUSTER_ID,
        "s3://bucket/script.py",
        name="my-pyspark-step",
        args=["--date", "2024-01-01"],
        py_files=["s3://bucket/utils.zip"],
        conf={"spark.dynamicAllocation.enabled": "true"},
    )

    assert result["step_id"] == _STEP_ID
    assert result["cluster_id"] == _CLUSTER_ID
    assert result["name"] == "my-pyspark-step"

    call_kwargs = mock_emr_client.add_job_flow_steps.call_args[1]
    step_args = call_kwargs["Steps"][0]["HadoopJarStep"]["Args"]
    assert "spark-submit" in step_args
    assert "--deploy-mode" in step_args
    assert "s3://bucket/script.py" in step_args
    assert "--py-files" in step_args
    assert "s3://bucket/utils.zip" in step_args
    assert "--date" in step_args


def test_add_pyspark_step_auto_name(mock_config, mock_boto3_clients, mock_emr_client):
    """add_pyspark_step auto-generates a name when none is provided."""
    mock_emr_client.add_job_flow_steps.return_value = {
        "StepIds": [_STEP_ID],
    }

    mgr = EMRStepManager(mock_config)
    result = mgr.add_pyspark_step(_CLUSTER_ID, "s3://bucket/script.py")

    assert result["name"].startswith("pyspark-")
    assert len(result["name"]) > len("pyspark-")


def test_list_steps(mock_config, mock_boto3_clients, mock_emr_client):
    """list_steps returns a list of clean step dicts."""
    mock_emr_client.list_steps.return_value = {
        "Steps": [_STEP_SUMMARY],
    }

    mgr = EMRStepManager(mock_config)
    steps = mgr.list_steps(_CLUSTER_ID)

    assert isinstance(steps, list)
    assert len(steps) == 1
    step = steps[0]
    assert step["id"] == _STEP_ID
    assert step["name"] == "pyspark-test-step"
    assert step["state"] == "COMPLETED"
    assert step["action_on_failure"] == "CONTINUE"
    assert step["jar"] == "command-runner.jar"
    assert "spark-submit" in step["args"]
    assert "created_at" in step
    assert "started_at" in step
    assert "ended_at" in step


def test_list_steps_with_state_filter(mock_config, mock_boto3_clients, mock_emr_client):
    """list_steps passes state filter to boto3."""
    mock_emr_client.list_steps.return_value = {
        "Steps": [_STEP_SUMMARY],
    }

    mgr = EMRStepManager(mock_config)
    mgr.list_steps(_CLUSTER_ID, states=["RUNNING", "PENDING"])

    call_kwargs = mock_emr_client.list_steps.call_args[1]
    assert call_kwargs["ClusterId"] == _CLUSTER_ID
    assert call_kwargs["StepStates"] == ["RUNNING", "PENDING"]


def test_describe_step(mock_config, mock_boto3_clients, mock_emr_client):
    """describe_step returns a detail dict with all expected keys."""
    mock_emr_client.describe_step.return_value = {
        "Step": _STEP_SUMMARY,
    }

    mgr = EMRStepManager(mock_config)
    detail = mgr.describe_step(_CLUSTER_ID, _STEP_ID)

    assert detail["id"] == _STEP_ID
    assert detail["name"] == "pyspark-test-step"
    assert detail["state"] == "COMPLETED"
    assert detail["action_on_failure"] == "CONTINUE"
    assert detail["jar"] == "command-runner.jar"
    assert "failure_reason" in detail
    assert "failure_message" in detail

    mock_emr_client.describe_step.assert_called_once_with(
        ClusterId=_CLUSTER_ID,
        StepId=_STEP_ID,
    )


def test_cancel_steps(mock_config, mock_boto3_clients, mock_emr_client):
    """cancel_steps returns a list of cancellation results."""
    mock_emr_client.cancel_steps.return_value = {
        "CancelStepsInfoList": [
            {
                "StepId": _STEP_ID,
                "Status": "SUBMITTED",
                "Reason": "",
            },
        ],
    }

    mgr = EMRStepManager(mock_config)
    results = mgr.cancel_steps(_CLUSTER_ID, [_STEP_ID])

    assert isinstance(results, list)
    assert len(results) == 1
    assert results[0]["step_id"] == _STEP_ID
    assert results[0]["status"] == "SUBMITTED"
    assert results[0]["reason"] == ""

    mock_emr_client.cancel_steps.assert_called_once_with(
        ClusterId=_CLUSTER_ID,
        StepIds=[_STEP_ID],
        StepCancellationOption="SEND_INTERRUPT",
    )


def test_add_spark_submit_step_api_error(
    mock_config, mock_boto3_clients, mock_emr_client
):
    """add_spark_submit_step raises RuntimeError on ClientError."""
    mock_emr_client.add_job_flow_steps.side_effect = ClientError(
        error_response={
            "Error": {"Code": "InvalidRequestException", "Message": "cluster not ready"}
        },
        operation_name="AddJobFlowSteps",
    )

    mgr = EMRStepManager(mock_config)
    with pytest.raises(RuntimeError, match="Failed to add step"):
        mgr.add_spark_submit_step(_CLUSTER_ID, "s3://bucket/app.jar")
