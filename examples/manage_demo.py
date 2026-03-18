#!/usr/bin/env python3
"""Example: Manage EMR Serverless applications.

This script demonstrates how to:
- List all EMR Serverless applications
- Get detailed information for specific applications
- Display application states and configurations

Required environment variables:
- AWS credentials must be configured (via environment, ~/.aws/credentials, or IAM role)

Optional environment variables:
- AWS_REGION: AWS region (default: us-east-1)
"""

import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.on_serverless.emr_serverless_cli import list_applications, get_application


def print_table_header():
    """Print table header for application list."""
    print("\n" + "=" * 100)
    print(
        f"{'Application ID':<25} {'Name':<30} {'State':<12} {'Type':<10} {'Release':<12}"
    )
    print("=" * 100)


def print_application_row(app):
    """Print a single application row."""
    app_id = app.get("id", "N/A")[:24]
    name = app.get("name", "N/A")[:29]
    state = app.get("state", "N/A")
    app_type = app.get("type", "N/A")
    release = app.get("release_label", "N/A")

    print(f"{app_id:<25} {name:<30} {state:<12} {app_type:<10} {release:<12}")


def main():
    """List and display EMR Serverless applications."""
    try:
        print("Fetching EMR Serverless applications...")

        # List all applications
        applications = list_applications()

        if not applications:
            print("\nNo EMR Serverless applications found.")
            print("\nTo create an application, use the AWS CLI or Console:")
            print("  aws emr-serverless create-application \\")
            print("    --name my-spark-app \\")
            print("    --type SPARK \\")
            print("    --release-label emr-6.10.0")
            return

        # Print summary table
        print(f"\nFound {len(applications)} application(s)")
        print_table_header()

        for app in applications:
            print_application_row(app)

        print("=" * 100)

        # Get detailed information for the first application
        if applications:
            first_app = applications[0]
            app_id = first_app.get("id")

            print(f"\n\n=== Detailed Information for Application: {app_id} ===")
            details = get_application(app_id)

            print(f"\nBasic Information:")
            print(f"  ID: {details.get('id')}")
            print(f"  Name: {details.get('name')}")
            print(f"  State: {details.get('state')}")
            print(f"  Type: {details.get('type')}")
            print(f"  Release Label: {details.get('release_label')}")
            print(f"  Architecture: {details.get('architecture', 'N/A')}")

            print(f"\nTimestamps:")
            print(f"  Created At: {details.get('created_at')}")
            print(f"  Updated At: {details.get('updated_at')}")

            # Auto-start configuration
            auto_start = details.get("auto_start_configuration")
            if auto_start:
                print(f"\nAuto-Start Configuration:")
                print(f"  Enabled: {auto_start.get('enabled', False)}")

            # Auto-stop configuration
            auto_stop = details.get("auto_stop_configuration")
            if auto_stop:
                print(f"\nAuto-Stop Configuration:")
                print(f"  Enabled: {auto_stop.get('enabled', False)}")
                if auto_stop.get("idle_timeout_minutes"):
                    print(
                        f"  Idle Timeout: {auto_stop.get('idle_timeout_minutes')} minutes"
                    )

            # Network configuration
            network_config = details.get("network_configuration")
            if network_config:
                print(f"\nNetwork Configuration:")
                if network_config.get("subnet_ids"):
                    print(
                        f"  Subnet IDs: {', '.join(network_config.get('subnet_ids', []))}"
                    )
                if network_config.get("security_group_ids"):
                    print(
                        f"  Security Group IDs: {', '.join(network_config.get('security_group_ids', []))}"
                    )

            # State details
            state_details = details.get("state_details")
            if state_details:
                print(f"\nState Details: {state_details}")

        # Filter by state example
        print("\n\n=== Applications by State ===")
        states_to_check = ["STARTED", "STOPPED", "CREATING"]

        for state in states_to_check:
            filtered_apps = list_applications(states=[state])
            print(f"\n{state}: {len(filtered_apps)} application(s)")
            for app in filtered_apps:
                print(f"  - {app.get('name')} ({app.get('id')})")

    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
