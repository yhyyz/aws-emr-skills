#!/usr/bin/env python3
"""Example: Submit a Spark JAR job to EMR Serverless.

This script demonstrates how to:
- Submit a JAR application to EMR Serverless
- Monitor job status
- Retrieve driver logs

Required environment variables:
- EMR_SERVERLESS_APP_ID: Your EMR Serverless application ID
- EMR_SERVERLESS_EXEC_ROLE_ARN: IAM role ARN for job execution
- EMR_SERVERLESS_S3_LOG_URI: S3 URI for job logs (e.g., s3://bucket/logs/)
- JAR_S3_PATH: S3 URI of the JAR file (e.g., s3://bucket/path/app.jar)
- MAIN_CLASS: Fully qualified main class name (e.g., com.example.SparkPi)

Optional environment variables:
- JAR_ARGS: Space-separated application arguments
"""

import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.on_serverless.emr_serverless_cli import (
    submit_spark_jar,
    get_job_run,
    get_driver_log,
)


def main():
    """Submit a JAR job and monitor its execution."""
    try:
        # Get required parameters from environment
        jar_path = os.getenv("JAR_S3_PATH")
        main_class = os.getenv("MAIN_CLASS")

        if not jar_path or not main_class:
            print(
                "Error: JAR_S3_PATH and MAIN_CLASS environment variables are required",
                file=sys.stderr,
            )
            print("\nExample usage:", file=sys.stderr)
            print(
                "  export JAR_S3_PATH=s3://my-bucket/spark-examples.jar",
                file=sys.stderr,
            )
            print("  export MAIN_CLASS=com.example.SparkPi", file=sys.stderr)
            print("  export JAR_ARGS='100'  # Optional", file=sys.stderr)
            sys.exit(1)

        # Parse optional arguments
        jar_args = None
        args_str = os.getenv("JAR_ARGS")
        if args_str:
            jar_args = args_str.split()

        print(f"Submitting JAR job:")
        print(f"  JAR: {jar_path}")
        print(f"  Main class: {main_class}")
        print(f"  Arguments: {jar_args}")

        # Submit the JAR job (synchronous mode)
        result = submit_spark_jar(
            jar=jar_path,
            main_class=main_class,
            main_args=jar_args,
            task_name="example-jar-job",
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
        print(f"Created At: {job_details.get('created_at')}")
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
