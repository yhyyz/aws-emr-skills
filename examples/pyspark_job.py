#!/usr/bin/env python3
"""Example: Submit a PySpark script job to EMR Serverless.

This script demonstrates how to:
- Submit a PySpark script to EMR Serverless
- Monitor job execution
- Retrieve driver logs

Required environment variables:
- EMR_SERVERLESS_APP_ID: Your EMR Serverless application ID
- EMR_SERVERLESS_EXEC_ROLE_ARN: IAM role ARN for job execution
- EMR_SERVERLESS_S3_LOG_URI: S3 URI for job logs (e.g., s3://bucket/logs/)
- PYSPARK_SCRIPT_S3_PATH: S3 URI of the PySpark script (e.g., s3://bucket/scripts/job.py)

Optional environment variables:
- PYSPARK_ARGS: Space-separated script arguments
"""

import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.on_serverless.emr_serverless_cli import (
    submit_pyspark,
    get_job_run,
    get_driver_log,
)


def main():
    """Submit a PySpark job and monitor its execution."""
    try:
        # Get required parameters from environment
        script_path = os.getenv("PYSPARK_SCRIPT_S3_PATH")

        if not script_path:
            print(
                "Error: PYSPARK_SCRIPT_S3_PATH environment variable is required",
                file=sys.stderr,
            )
            print("\nExample usage:", file=sys.stderr)
            print(
                "  export PYSPARK_SCRIPT_S3_PATH=s3://my-bucket/scripts/wordcount.py",
                file=sys.stderr,
            )
            print(
                "  export PYSPARK_ARGS='input.txt output/'  # Optional", file=sys.stderr
            )
            sys.exit(1)

        # Parse optional arguments
        script_args = None
        args_str = os.getenv("PYSPARK_ARGS")
        if args_str:
            script_args = args_str.split()

        print(f"Submitting PySpark job:")
        print(f"  Script: {script_path}")
        print(f"  Arguments: {script_args}")

        # Submit the PySpark job (synchronous mode)
        result = submit_pyspark(
            script=script_path,
            args=script_args,
            task_name="example-pyspark-job",
            is_sync=True,
            timeout=600,
        )

        # Print job information
        job_run_id = result.get("job_run_id")
        state = result.get("state")
        print(f"\nJob Run ID: {job_run_id}")
        print(f"State: {state}")

        # Get detailed job information
        print("\n=== Job Details ===")
        job_details = get_job_run(job_run_id)
        print(f"Application ID: {job_details.get('application_id')}")
        print(f"Release Label: {job_details.get('release_label')}")
        print(f"State Details: {job_details.get('state_details')}")

        if job_details.get("started_at"):
            print(f"Started At: {job_details.get('started_at')}")
        if job_details.get("ended_at"):
            print(f"Ended At: {job_details.get('ended_at')}")
        if job_details.get("total_execution_duration_seconds"):
            print(
                f"Execution Duration: {job_details.get('total_execution_duration_seconds')} seconds"
            )

        # Fetch driver logs
        print("\n=== Driver Log (last 20 lines) ===")
        logs = get_driver_log(job_run_id, max_lines=20)
        for line in logs:
            print(f"  {line}")

    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
