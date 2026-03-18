#!/usr/bin/env python3
"""Example: Submit a Spark SQL job to EMR Serverless.

This script demonstrates how to:
- Submit a SQL query to EMR Serverless
- Wait for job completion
- Retrieve query results
- Fetch driver logs

Required environment variables:
- EMR_SERVERLESS_APP_ID: Your EMR Serverless application ID
- EMR_SERVERLESS_EXEC_ROLE_ARN: IAM role ARN for job execution
- EMR_SERVERLESS_S3_LOG_URI: S3 URI for job logs (e.g., s3://bucket/logs/)

Optional environment variables:
- SQL_QUERY: Custom SQL query (default: "SELECT 1 AS result")
"""

import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.on_serverless.emr_serverless_cli import (
    submit_spark_sql,
    get_job_result,
    get_driver_log,
)


def main():
    """Submit a SQL job and retrieve results."""
    try:
        # Get SQL query from environment or use default
        sql = os.getenv("SQL_QUERY", "SELECT 1 AS result")
        print(f"Submitting SQL query: {sql}")

        # Submit the SQL job (synchronous mode)
        result = submit_spark_sql(
            sql=sql, task_name="example-sql-job", is_sync=True, timeout=600
        )

        # Print job information
        job_run_id = result.get("job_run_id")
        state = result.get("state")
        print(f"\nJob Run ID: {job_run_id}")
        print(f"State: {state}")

        # If job succeeded, retrieve results
        if state == "SUCCESS":
            print("\n=== Query Results ===")
            job_result = get_job_result(job_run_id)

            if "error" in job_result:
                print(f"Error retrieving results: {job_result['error']}")
            else:
                columns = job_result.get("columns", [])
                rows = job_result.get("rows", [])
                row_count = job_result.get("row_count", 0)

                print(f"Columns: {columns}")
                print(f"Row count: {row_count}")
                print(f"Rows: {rows}")

            # Fetch driver logs
            print("\n=== Driver Log (last 20 lines) ===")
            logs = get_driver_log(job_run_id, max_lines=20)
            for line in logs:
                print(f"  {line}")
        else:
            print(f"\nJob did not complete successfully. Final state: {state}")

    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
