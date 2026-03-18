#!/usr/bin/env python3
"""Example: Submit a Hive query job to EMR Serverless.

This script demonstrates how to:
- Submit a Hive query to EMR Serverless
- Monitor job execution
- Retrieve job status

Note: This requires an EMR Serverless application configured for Hive workloads.

Required environment variables:
- EMR_SERVERLESS_APP_ID: Your EMR Serverless application ID (must be Hive-type)
- EMR_SERVERLESS_EXEC_ROLE_ARN: IAM role ARN for job execution
- EMR_SERVERLESS_S3_LOG_URI: S3 URI for job logs (e.g., s3://bucket/logs/)

Optional environment variables:
- HIVE_QUERY: Custom Hive query (default: "SHOW DATABASES")
- HIVE_PARAMETERS: Hive parameters string
"""

import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.on_serverless.emr_serverless_cli import submit_hive_query, get_job_run


def main():
    """Submit a Hive query and monitor its execution."""
    try:
        # Get Hive query from environment or use default
        query = os.getenv("HIVE_QUERY", "SHOW DATABASES")
        parameters = os.getenv("HIVE_PARAMETERS")

        print(f"Submitting Hive query: {query}")
        if parameters:
            print(f"Parameters: {parameters}")

        # Submit the Hive query (synchronous mode)
        result = submit_hive_query(
            query=query,
            task_name="example-hive-job",
            parameters=parameters,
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
        print(f"Created At: {job_details.get('created_at')}")

        if state == "SUCCESS":
            print("\nHive query completed successfully!")
            if job_details.get("total_execution_duration_seconds"):
                print(
                    f"Execution Duration: {job_details.get('total_execution_duration_seconds')} seconds"
                )
        else:
            print(f"\nJob did not complete successfully. Final state: {state}")
            if job_details.get("state_details"):
                print(f"Details: {job_details.get('state_details')}")

    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        print(
            "\nNote: Ensure your EMR Serverless application is configured for Hive workloads.",
            file=sys.stderr,
        )
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
