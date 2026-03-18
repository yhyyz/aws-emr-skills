"""Shared pytest fixtures for EMR Serverless skill tests.

Provides mock boto3 clients (EMR Serverless + S3) and a preset
``EMRSkillConfig`` so that all tests can run without real AWS calls.
"""

from __future__ import annotations

import gzip
import io
import json
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from scripts.config.emr_config import EMRSkillConfig


# ---------------------------------------------------------------------------
# Test constants
# ---------------------------------------------------------------------------

_TEST_APP_ID = "app-test-001"
_TEST_JOB_RUN_ID = "job-run-001"
_TEST_REGION = "us-east-1"
_TEST_ROLE_ARN = "arn:aws:iam::123456789012:role/test-role"
_TEST_S3_LOG_URI = "s3://test-bucket/logs/"
_TEST_JOB_PREFIX = "test-job"


# ---------------------------------------------------------------------------
# mock_config
# ---------------------------------------------------------------------------


@pytest.fixture
def mock_config() -> EMRSkillConfig:
    """Return a preset ``EMRSkillConfig`` for testing."""
    return EMRSkillConfig(
        region=_TEST_REGION,
        application_id=_TEST_APP_ID,
        execution_role_arn=_TEST_ROLE_ARN,
        s3_log_uri=_TEST_S3_LOG_URI,
        default_job_name_prefix=_TEST_JOB_PREFIX,
    )


# ---------------------------------------------------------------------------
# mock_emr_client
# ---------------------------------------------------------------------------


@pytest.fixture
def mock_emr_client() -> MagicMock:
    """Return a ``MagicMock`` that mimics ``boto3.client('emr-serverless')``."""
    client = MagicMock()

    # -- list_applications --------------------------------------------------
    client.list_applications.return_value = {
        "applications": [
            {
                "id": _TEST_APP_ID,
                "name": "test-spark-app",
                "state": "STARTED",
                "type": "Spark",
                "releaseLabel": "emr-7.1.0",
                "createdAt": "2024-01-01T00:00:00Z",
                "updatedAt": "2024-01-01T00:00:00Z",
                "architecture": "X86_64",
            }
        ]
    }

    # -- get_application ----------------------------------------------------
    client.get_application.return_value = {
        "application": {
            "applicationId": _TEST_APP_ID,
            "name": "test-spark-app",
            "state": "STARTED",
            "type": "Spark",
            "releaseLabel": "emr-7.1.0",
            "createdAt": "2024-01-01T00:00:00Z",
            "updatedAt": "2024-01-01T00:00:00Z",
            "architecture": "X86_64",
            "stateDetails": "",
            "autoStartConfiguration": {},
            "autoStopConfiguration": {},
            "networkConfiguration": {},
        }
    }

    # -- start / stop application -------------------------------------------
    client.start_application.return_value = {}
    client.stop_application.return_value = {}

    # -- start_job_run ------------------------------------------------------
    client.start_job_run.return_value = {
        "applicationId": _TEST_APP_ID,
        "jobRunId": _TEST_JOB_RUN_ID,
        "arn": (
            f"arn:aws:emr-serverless:{_TEST_REGION}:123456789012:"
            f"/applications/{_TEST_APP_ID}/jobruns/{_TEST_JOB_RUN_ID}"
        ),
    }

    # -- get_job_run --------------------------------------------------------
    client.get_job_run.return_value = {
        "jobRun": {
            "applicationId": _TEST_APP_ID,
            "jobRunId": _TEST_JOB_RUN_ID,
            "name": "test-job",
            "state": "SUCCESS",
            "stateDetails": "",
            "releaseLabel": "emr-7.1.0",
            "createdBy": "test-user",
            "createdAt": "2024-01-01T00:00:00Z",
            "updatedAt": "2024-01-01T00:01:00Z",
            "startedAt": "2024-01-01T00:00:10Z",
            "endedAt": "2024-01-01T00:01:00Z",
            "executionRole": _TEST_ROLE_ARN,
            "totalExecutionDurationSeconds": 50,
            "arn": (
                f"arn:aws:emr-serverless:{_TEST_REGION}:123456789012:"
                f"/applications/{_TEST_APP_ID}/jobruns/{_TEST_JOB_RUN_ID}"
            ),
        }
    }

    # -- cancel_job_run -----------------------------------------------------
    client.cancel_job_run.return_value = {
        "applicationId": _TEST_APP_ID,
        "jobRunId": _TEST_JOB_RUN_ID,
    }

    # -- list_job_runs ------------------------------------------------------
    client.list_job_runs.return_value = {
        "jobRuns": [
            {
                "id": _TEST_JOB_RUN_ID,
                "name": "test-job",
                "applicationId": _TEST_APP_ID,
                "arn": (
                    f"arn:aws:emr-serverless:{_TEST_REGION}:123456789012:"
                    f"/applications/{_TEST_APP_ID}/jobruns/{_TEST_JOB_RUN_ID}"
                ),
                "state": "SUCCESS",
                "stateDetails": "",
                "releaseLabel": "emr-7.1.0",
                "createdBy": "test-user",
                "createdAt": "2024-01-01T00:00:00Z",
                "updatedAt": "2024-01-01T00:01:00Z",
                "type": "Spark",
            }
        ]
    }

    return client


# ---------------------------------------------------------------------------
# mock_s3_client
# ---------------------------------------------------------------------------

# Pre-built gzip payload used by log-reading tests.
_LOG_LINES = "line1\nline2\nline3"
_buf = io.BytesIO()
with gzip.GzipFile(fileobj=_buf, mode="wb") as _gz:
    _gz.write(_LOG_LINES.encode("utf-8"))
_COMPRESSED_LOG: bytes = _buf.getvalue()

# Pre-built JSON payload used by result-reading tests.
_RESULT_JSON = json.dumps(
    {"columns": ["test_col"], "rows": [{"test_col": 1}], "row_count": 1}
)


def _s3_get_object_side_effect(**kwargs):  # type: ignore[no-untyped-def]
    """Route ``get_object`` calls based on the S3 key.

    * Keys ending with ``.gz`` → return gzip-compressed log bytes.
    * All other keys → return JSON result text bytes.
    """
    key: str = kwargs.get("Key", "")

    body = MagicMock()
    if key.endswith(".gz"):
        body.read.return_value = _COMPRESSED_LOG
    else:
        body.read.return_value = _RESULT_JSON.encode("utf-8")

    return {"Body": body}


@pytest.fixture
def mock_s3_client() -> MagicMock:
    """Return a ``MagicMock`` that mimics ``boto3.client('s3')``."""
    client = MagicMock()

    # -- head_object (SQL runner exists) ------------------------------------
    client.head_object.return_value = {}

    # -- put_object ---------------------------------------------------------
    client.put_object.return_value = {}

    # -- get_object (delegates to side_effect) ------------------------------
    client.get_object.side_effect = _s3_get_object_side_effect

    # -- list_objects_v2 (result part file) ---------------------------------
    client.list_objects_v2.return_value = {
        "Contents": [
            {
                "Key": "logs/skill-results/abc123/result.json/part-00000",
                "LastModified": "2024-01-01T00:01:00Z",
            }
        ]
    }

    return client


# ---------------------------------------------------------------------------
# mock_boto3_clients — patches boto3.client to route by service name
# ---------------------------------------------------------------------------


@pytest.fixture
def mock_boto3_clients(
    mock_emr_client: MagicMock,
    mock_s3_client: MagicMock,
):
    """Patch ``boto3.client`` so that EMR Serverless / S3 return mocks."""

    def _client_factory(service_name: str, **kwargs):  # type: ignore[no-untyped-def]
        if service_name == "emr-serverless":
            return mock_emr_client
        if service_name == "emr":
            return mock_emr_client
        if service_name == "emr-containers":
            return mock_emr_client
        if service_name == "s3":
            return mock_s3_client
        raise ValueError(f"Unexpected boto3 service in test: {service_name}")

    with patch("boto3.client", side_effect=_client_factory) as mock:
        yield mock


# ---------------------------------------------------------------------------
# mock_load_config — patches load_emr_skill_config for emr_skill.py tests
# ---------------------------------------------------------------------------


@pytest.fixture
def mock_load_config(mock_config: EMRSkillConfig):
    """Patch ``load_emr_skill_config`` so ``emr_skill.py`` helpers get ``mock_config``."""
    with patch(
        "scripts.config.emr_config.load_emr_skill_config",
        return_value=mock_config,
    ):
        yield mock_config
