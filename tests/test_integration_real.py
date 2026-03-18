"""Integration tests against real AWS EMR Serverless.

These tests require real AWS credentials and an active EMR Serverless application.
They are skipped by default and only run when explicitly requested:

    pytest -v tests/test_integration_real.py -m integration

Required environment variables:
    EMR_SERVERLESS_APP_ID
    EMR_SERVERLESS_EXEC_ROLE_ARN
    EMR_SERVERLESS_S3_LOG_URI
"""

from __future__ import annotations

import os

import pytest

pytestmark = pytest.mark.integration

requires_aws = pytest.mark.skipif(
    not os.getenv("EMR_SERVERLESS_APP_ID"),
    reason="EMR_SERVERLESS_APP_ID not set — skipping integration tests",
)


@requires_aws
def test_list_applications():
    """Verify list_applications returns a non-empty list with expected keys."""
    from scripts.on_serverless.emr_serverless_cli import list_applications

    apps = list_applications()
    assert isinstance(apps, list)
    assert len(apps) > 0
    app = apps[0]
    assert "id" in app
    assert "state" in app


@requires_aws
def test_get_application():
    """Verify get_application returns details for the configured app."""
    from scripts.on_serverless.emr_serverless_cli import get_application

    app_id = os.getenv("EMR_SERVERLESS_APP_ID")
    assert app_id, "EMR_SERVERLESS_APP_ID must be set"
    app = get_application(app_id)
    assert isinstance(app, dict)
    assert "state" in app
    assert "name" in app
    assert "type" in app


@requires_aws
def test_submit_spark_sql_and_get_logs():
    """Submit a simple SQL query, wait for SUCCESS, then retrieve driver logs."""
    from scripts.on_serverless.emr_serverless_cli import (
        get_driver_log,
        submit_spark_sql,
    )

    result = submit_spark_sql(
        sql="SELECT 1 AS test_col",
        task_name="pytest-integration",
        # Workaround: conf must be non-empty to avoid empty sparkSubmitParameters
        # which triggers AWS API ParamValidationError (min length 1).
        conf={"spark.app.name": "pytest-integration"},
        is_sync=True,
        timeout=600,
    )
    assert result["state"] == "SUCCESS"
    assert result["job_run_id"]

    logs = get_driver_log(result["job_run_id"], max_lines=20)
    assert isinstance(logs, list)
    assert len(logs) > 0
