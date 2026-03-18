---
name: aws-emr-serverless-skill
description: |
  AWS EMR Serverless interaction skill for submitting and managing Spark and Hive jobs,
  application lifecycle management, job status monitoring, and log retrieval.
  Use this skill when the user mentions EMR, Spark, Hive, Serverless, big data jobs,
  submit job, query job status, get job logs, cancel job, or similar keywords.
  Supports Spark SQL, Spark Jar, PySpark, and Hive query job types.
version: 1.0.0
metadata:
  openclaw:
    requires:
      env:
        - AWS_REGION
        - EMR_SERVERLESS_APP_ID
        - EMR_SERVERLESS_EXEC_ROLE_ARN
        - EMR_SERVERLESS_S3_LOG_URI
      bins:
        - python3
    primaryEnv: AWS_REGION
    emoji: "⚡"
    homepage: https://github.com/aws-emr-serverless-skill
---

# AWS EMR Serverless Skill

A Python skill for interacting with AWS EMR Serverless. Submit Spark and Hive jobs, manage application lifecycle, monitor job status, and retrieve logs, all through a clean function-based API.

## 1. Overview

This skill wraps the AWS EMR Serverless API (via `boto3`) into a set of focused, easy-to-call Python functions. It covers four main areas:

- **Application Management**: List, inspect, start, and stop EMR Serverless applications.
- **Job Submission**: Submit Spark SQL queries, Spark Jar jobs, PySpark scripts, and Hive queries. Both synchronous (wait for completion) and asynchronous modes are supported.
- **Job Lifecycle**: Check job status, cancel running jobs, list recent job runs, and fetch structured results from SQL queries.
- **Log Retrieval**: Pull driver stdout and stderr logs for debugging, with built-in secret masking.

All configuration flows through environment variables and an optional config file. AWS credentials are handled by boto3's standard credential chain, so you never need to pass access keys directly.

## 2. Prerequisites

Before using this skill, make sure you have:

1. **Python 3.8+** installed.
2. **boto3** (the AWS SDK for Python). Install with:
   ```bash
   pip install boto3>=1.26.0
   ```
3. **AWS credentials** configured through any method boto3 supports:
   - Environment variables (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`)
   - AWS credentials file (`~/.aws/credentials`)
   - IAM instance profile (on EC2/ECS/Lambda)
   - SSO or assumed role
4. **An EMR Serverless application** already created in your AWS account. You can discover its Application ID via `list_applications()`.
5. **An IAM execution role** with permissions to run EMR Serverless jobs and access your S3 buckets (required only when submitting jobs).
6. **S3 bucket(s)** for storing job artifacts (JARs, scripts, Python venvs) and optionally for log output.

## 3. Quick Start

Get a Spark SQL query running in under a minute:

```bash
# 1. Set environment variables (all optional — see Section 4)
export AWS_REGION="us-east-1"
export EMR_SERVERLESS_APP_ID="00abcdef12345678"      # Or discover via list_applications()
export EMR_SERVERLESS_EXEC_ROLE_ARN="arn:aws:iam::123456789012:role/EMRServerlessRole"

# 2. (Optional) Set log output location
export EMR_SERVERLESS_S3_LOG_URI="s3://my-emr-logs/logs/"

# 3. Install the skill
pip install -e .
```

```python
from skill_core import submit_spark_sql, get_job_result

# Submit a SQL query and wait for it to finish
job = submit_spark_sql(sql="SELECT 1 AS hello, 'world' AS greeting", is_sync=True)
print(f"Job ID: {job['job_run_id']}")
print(f"State: {job['state']}")

# Fetch the result
result = get_job_result(job["job_run_id"])
print(result)
```

## 4. Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `AWS_REGION` | No | `us-east-1` | AWS region for the EMR Serverless service |
| `EMR_SERVERLESS_APP_ID` | No | - | EMR Serverless application ID (needed for job submission; can also be passed per-call) |
| `EMR_SERVERLESS_EXEC_ROLE_ARN` | No | - | IAM execution role ARN (needed for job submission; can also be passed per-call) |
| `EMR_SERVERLESS_S3_LOG_URI` | No | - | S3 URI for log output, e.g. `s3://bucket/logs/` |
| `EMR_SERVERLESS_JOB_PREFIX` | No | `emr-skill` | Prefix for auto-generated job names |
| `EMR_SKILL_CONFIG` | No | - | Path to a KEY=VALUE config file (see Section 17) |

AWS credentials are resolved automatically by boto3's credential provider chain — environment variables, `~/.aws/credentials`, IAM instance profiles (EC2/ECS/Lambda), SSO, or assumed roles. No explicit credential configuration is needed when running on AWS infrastructure with an appropriate IAM role.

All environment variables above are optional. You can use `list_applications()` without any configuration to discover available application IDs, then pass them directly as function parameters.

## 5. Directory Structure

```
aws-emr-skill/
├── SKILL.md                   # This documentation file
├── pyproject.toml             # Project metadata and dependencies
├── config/
│   ├── __init__.py
│   └── emr_config.py          # Configuration loading (env vars + config file)
├── skill_core/
│   ├── __init__.py            # Package entry point, exports all skill functions
│   ├── applications.py        # Application management (list, get, start, stop)
│   ├── jobs.py                # Job submission and lifecycle (submit, get, cancel, list)
│   └── logs.py                # Log retrieval (driver log, stderr log)
├── examples/                  # Usage examples
├── tests/                     # Test suite
│   └── __init__.py
└── .gitignore
```

## 6. Application Management

EMR Serverless applications are the compute environments where your jobs run. You must start an application before submitting jobs to it (or configure it for auto-start).

### list_applications

List all EMR Serverless applications in your account, optionally filtered by state.

```python
from skill_core import list_applications

# List all applications
apps = list_applications()
for app in apps:
    print(f"{app['id']} - {app['name']} ({app['state']})")

# List only running applications
running = list_applications(states=["STARTED"])
```

**Signature**: `list_applications(states=None) -> List[Dict]`

| Parameter | Type | Default | Description |
|---|---|---|---|
| `states` | `List[str]` or `None` | `None` | Filter by states, e.g. `["CREATED", "STARTED", "STOPPED"]` |

### get_application

Get detailed information about a specific application.

```python
from skill_core import get_application

app = get_application("00abcdef12345678")
print(f"Name: {app['name']}")
print(f"State: {app['state']}")
print(f"Release: {app['releaseLabel']}")
print(f"Type: {app['type']}")
```

**Signature**: `get_application(application_id) -> Dict`

| Parameter | Type | Required | Description |
|---|---|---|---|
| `application_id` | `str` | Yes | The EMR Serverless application ID |

### start_application

Start a stopped application so it can accept job submissions.

```python
from skill_core import start_application

result = start_application("00abcdef12345678")
print(f"Application starting: {result}")
```

**Signature**: `start_application(application_id) -> Dict`

### stop_application

Stop a running application. Any queued or running jobs will be cancelled.

```python
from skill_core import stop_application

result = stop_application("00abcdef12345678")
print(f"Application stopping: {result}")
```

**Signature**: `stop_application(application_id) -> Dict`

## 7. Job Submission

Four job types are supported. Each submission function returns a dict with the `job_run_id` and job metadata. Set `is_sync=True` to block until the job completes (or times out), or `is_sync=False` to return immediately after submission.

### submit_spark_sql

Run a Spark SQL query on EMR Serverless.

```python
from skill_core import submit_spark_sql

# Synchronous: wait for completion
job = submit_spark_sql(
    sql="SELECT count(*) AS total FROM my_database.my_table",
    task_name="count-records",
    is_sync=True,
    timeout=600,
)
print(f"Job {job['job_run_id']} finished with state: {job['state']}")

# Asynchronous: submit and check later
job = submit_spark_sql(
    sql="INSERT INTO target_table SELECT * FROM source_table",
    task_name="etl-insert",
    is_sync=False,
)
print(f"Submitted job: {job['job_run_id']}")
```

**Signature**: `submit_spark_sql(sql, task_name=None, application_id=None, conf=None, is_sync=True, timeout=300) -> Dict`

| Parameter | Type | Default | Description |
|---|---|---|---|
| `sql` | `str` | - | The SQL statement to execute |
| `task_name` | `str` or `None` | `None` | Custom job name (auto-generated if omitted) |
| `application_id` | `str` or `None` | `None` | Override the default application ID |
| `conf` | `Dict` or `None` | `None` | Extra Spark configuration properties |
| `is_sync` | `bool` | `True` | Wait for job completion if `True` |
| `timeout` | `int` | `300` | Max seconds to wait (only when `is_sync=True`) |

### submit_spark_jar

Submit a Spark application packaged as a JAR file.

```python
from skill_core import submit_spark_jar

job = submit_spark_jar(
    jar="s3://my-bucket/jars/spark-etl-1.0.jar",
    main_class="com.example.ETLJob",
    main_args=["--date", "2026-03-18", "--output", "s3://my-bucket/output/"],
    task_name="daily-etl",
    conf={
        "spark.executor.instances": "10",
        "spark.executor.memory": "8g",
        "spark.executor.cores": "4",
    },
    is_sync=False,
)
print(f"Submitted JAR job: {job['job_run_id']}")
```

**Signature**: `submit_spark_jar(jar, main_class, main_args=None, task_name=None, application_id=None, conf=None, is_sync=True, timeout=300) -> Dict`

| Parameter | Type | Default | Description |
|---|---|---|---|
| `jar` | `str` | - | S3 path to the JAR file |
| `main_class` | `str` | - | Fully qualified main class name |
| `main_args` | `List[str]` or `None` | `None` | Arguments passed to the main class |
| `task_name` | `str` or `None` | `None` | Custom job name |
| `application_id` | `str` or `None` | `None` | Override the default application ID |
| `conf` | `Dict` or `None` | `None` | Extra Spark configuration properties |
| `is_sync` | `bool` | `True` | Wait for job completion if `True` |
| `timeout` | `int` | `300` | Max seconds to wait |

### submit_pyspark

Submit a PySpark script stored on S3.

```python
from skill_core import submit_pyspark

job = submit_pyspark(
    script="s3://my-bucket/scripts/transform.py",
    args=["--input", "s3://my-bucket/raw/", "--output", "s3://my-bucket/processed/"],
    task_name="transform-data",
    conf={
        "spark.executor.memory": "4g",
        "spark.executor.instances": "5",
    },
    is_sync=True,
    timeout=900,
)
print(f"PySpark job {job['job_run_id']} state: {job['state']}")
```

**Signature**: `submit_pyspark(script, args=None, task_name=None, application_id=None, conf=None, is_sync=True, timeout=300) -> Dict`

| Parameter | Type | Default | Description |
|---|---|---|---|
| `script` | `str` | - | S3 path to the PySpark script |
| `args` | `List[str]` or `None` | `None` | Arguments passed to the script |
| `task_name` | `str` or `None` | `None` | Custom job name |
| `application_id` | `str` or `None` | `None` | Override the default application ID |
| `conf` | `Dict` or `None` | `None` | Extra Spark configuration properties |
| `is_sync` | `bool` | `True` | Wait for job completion if `True` |
| `timeout` | `int` | `300` | Max seconds to wait |

### submit_hive_query

Submit a Hive SQL query on EMR Serverless.

```python
from skill_core import submit_hive_query

job = submit_hive_query(
    query="SELECT count(*) FROM my_hive_db.events WHERE dt='2026-03-18'",
    task_name="hive-count",
    parameters={
        "hive.exec.scratchdir": "s3://my-bucket/hive-scratch/",
    },
    is_sync=True,
    timeout=600,
)
print(f"Hive job {job['job_run_id']} state: {job['state']}")
```

**Signature**: `submit_hive_query(query, task_name=None, application_id=None, parameters=None, is_sync=True, timeout=300) -> Dict`

| Parameter | Type | Default | Description |
|---|---|---|---|
| `query` | `str` | - | The Hive SQL query to execute |
| `task_name` | `str` or `None` | `None` | Custom job name |
| `application_id` | `str` or `None` | `None` | Override the default application ID |
| `parameters` | `Dict` or `None` | `None` | Hive configuration parameters |
| `is_sync` | `bool` | `True` | Wait for job completion if `True` |
| `timeout` | `int` | `300` | Max seconds to wait |

## 8. Job Lifecycle

### get_job_run

Get detailed status and metadata for a specific job run.

```python
from skill_core import get_job_run

job = get_job_run("00abcdef12345678")
print(f"State: {job['state']}")
print(f"Created: {job['createdAt']}")
print(f"Total execution time: {job.get('totalExecutionDurationSeconds')} seconds")
```

**Signature**: `get_job_run(job_run_id, application_id=None) -> Dict`

| Parameter | Type | Default | Description |
|---|---|---|---|
| `job_run_id` | `str` | - | The job run ID |
| `application_id` | `str` or `None` | `None` | Override the default application ID |

### cancel_job_run

Cancel a running or queued job.

```python
from skill_core import cancel_job_run

result = cancel_job_run("00abcdef12345678")
print(f"Cancellation requested: {result}")
```

**Signature**: `cancel_job_run(job_run_id, application_id=None) -> Dict`

| Parameter | Type | Default | Description |
|---|---|---|---|
| `job_run_id` | `str` | - | The job run ID to cancel |
| `application_id` | `str` or `None` | `None` | Override the default application ID |

### list_job_runs

List recent job runs for an application, optionally filtered by state.

```python
from skill_core import list_job_runs

# List all recent jobs
jobs = list_job_runs(max_results=20)
for j in jobs:
    print(f"{j['id']} - {j['name']} - {j['state']}")

# List only failed jobs
failed = list_job_runs(states=["FAILED"], max_results=10)
```

**Signature**: `list_job_runs(application_id=None, states=None, max_results=50) -> List[Dict]`

| Parameter | Type | Default | Description |
|---|---|---|---|
| `application_id` | `str` or `None` | `None` | Override the default application ID |
| `states` | `List[str]` or `None` | `None` | Filter by states, e.g. `["SUCCESS", "FAILED", "RUNNING"]` |
| `max_results` | `int` | `50` | Maximum number of results to return |

### get_job_result

Fetch the structured result set from a completed Spark SQL job.

```python
from skill_core import submit_spark_sql, get_job_result

job = submit_spark_sql(sql="SELECT 1 AS id, 'Alice' AS name", is_sync=True)
result = get_job_result(job["job_run_id"])
print(result)
# Example output: {"columns": ["id", "name"], "rows": [[1, "Alice"]]}
```

**Signature**: `get_job_result(job_run_id, application_id=None) -> Dict`

| Parameter | Type | Default | Description |
|---|---|---|---|
| `job_run_id` | `str` | - | The job run ID |
| `application_id` | `str` or `None` | `None` | Override the default application ID |

> **Note**: `get_job_result` is designed for small result sets from SQL queries. For large-scale data processing, write results to S3 within your job logic.

## 9. Log Retrieval

Logs are essential for debugging failed or slow jobs. Both functions support secret masking to prevent accidental credential exposure.

### get_driver_log

Retrieve the driver's stdout log for a job run.

```python
from skill_core import get_driver_log

lines = get_driver_log("00abcdef12345678", max_lines=200)
for line in lines:
    print(line)
```

**Signature**: `get_driver_log(job_run_id, application_id=None, max_lines=100, mask_secrets=True) -> List[str]`

| Parameter | Type | Default | Description |
|---|---|---|---|
| `job_run_id` | `str` | - | The job run ID |
| `application_id` | `str` or `None` | `None` | Override the default application ID |
| `max_lines` | `int` | `100` | Maximum number of log lines to return |
| `mask_secrets` | `bool` | `True` | Mask sensitive patterns (keys, tokens) in output |

### get_stderr_log

Retrieve the driver's stderr log for a job run. Useful for Spark framework-level errors and warnings.

```python
from skill_core import get_stderr_log

lines = get_stderr_log("00abcdef12345678", max_lines=200, mask_secrets=True)
for line in lines:
    print(line)
```

**Signature**: `get_stderr_log(job_run_id, application_id=None, max_lines=100, mask_secrets=True) -> List[str]`

| Parameter | Type | Default | Description |
|---|---|---|---|
| `job_run_id` | `str` | - | The job run ID |
| `application_id` | `str` or `None` | `None` | Override the default application ID |
| `max_lines` | `int` | `100` | Maximum number of log lines to return |
| `mask_secrets` | `bool` | `True` | Mask sensitive patterns in output |

## 10. S3 Resource Upload

Before submitting Spark Jar or PySpark jobs, you need to upload your artifacts to S3. Use the AWS CLI:

### Upload a Spark JAR

```bash
aws s3 cp target/spark-etl-1.0.jar s3://my-bucket/jars/spark-etl-1.0.jar

# Verify the upload
aws s3 ls s3://my-bucket/jars/
```

### Upload a PySpark Script

```bash
aws s3 cp transform.py s3://my-bucket/scripts/transform.py

# Verify
aws s3 ls s3://my-bucket/scripts/
```

### Upload Supporting Files

For jobs that need additional files (config files, lookup data, etc.):

```bash
# Upload a directory of supporting files
aws s3 sync ./resources/ s3://my-bucket/resources/

# Upload a single config file
aws s3 cp application.conf s3://my-bucket/config/application.conf
```

> **Tips**:
> - Make sure the IAM execution role has `s3:GetObject` permission on the uploaded paths.
> - Keep your S3 bucket in the same region as your EMR Serverless application to avoid cross-region transfer costs.
> - Use versioned paths (e.g., `s3://bucket/jars/v1.2.0/app.jar`) to track deployments.

## 11. Python Virtual Environment Management

When your PySpark jobs depend on third-party Python packages, you need to package a virtual environment and ship it with the job. EMR Serverless supports this through Spark's `spark.archives` configuration.

### Step 1: Create and Package the Virtual Environment

```bash
# Create a venv with the same Python version EMR Serverless uses
python3 -m venv pyspark_venv

# Activate and install your dependencies
source pyspark_venv/bin/activate
pip install pandas numpy scikit-learn boto3
pip install -r requirements.txt  # or from a requirements file

# Deactivate
deactivate

# Package as a tar.gz archive
tar -czf pyspark_venv.tar.gz -C pyspark_venv .
```

### Step 2: Upload to S3

```bash
aws s3 cp pyspark_venv.tar.gz s3://my-bucket/venvs/pyspark_venv.tar.gz
```

### Step 3: Configure the Job to Use the Venv

Pass the venv archive and Python path through Spark configuration:

```python
from skill_core import submit_pyspark

job = submit_pyspark(
    script="s3://my-bucket/scripts/ml_pipeline.py",
    task_name="ml-training",
    conf={
        "spark.archives": "s3://my-bucket/venvs/pyspark_venv.tar.gz#environment",
        "spark.emr-serverless.driverEnv.PYSPARK_DRIVER_PYTHON": "./environment/bin/python",
        "spark.emr-serverless.driverEnv.PYSPARK_PYTHON": "./environment/bin/python",
        "spark.executorEnv.PYSPARK_PYTHON": "./environment/bin/python",
    },
    is_sync=True,
    timeout=1800,
)
print(f"ML job completed: {job['state']}")
```

> **Key points**:
> - The `#environment` suffix in `spark.archives` tells Spark to unpack the archive into a directory called `environment`.
> - Both driver and executor need `PYSPARK_PYTHON` set to the unpacked venv's Python binary.
> - Build the venv on a Linux x86_64 (or ARM64 if using Graviton) machine to match the EMR Serverless runtime.
> - For ARM64/Graviton applications, build on an ARM64 instance (e.g., `c7g`, `m7g` EC2 types).

## 12. EMR Serverless Storage

EMR Serverless Storage is a managed, high-performance storage layer available on EMR releases 7.1.0 and later. It provides fast local scratch space for Spark shuffle data and temporary files without relying on S3 for intermediate I/O.

### What It Does

- Provides up to **200 GB** of fast, ephemeral storage per worker.
- Replaces the need to configure EBS volumes or rely on S3 for shuffle data.
- Reduces shuffle-heavy job latency by keeping intermediate data on fast local storage.

### How to Enable

EMR Serverless Storage is available on applications running EMR release **7.1.0 or later**. When creating or updating your application, configure the disk resource per worker:

```python
# When creating the application via AWS CLI or SDK:
# Set worker disk to use Serverless Storage
# Example with AWS CLI:
# aws emr-serverless create-application \
#   --release-label emr-7.1.0 \
#   --type SPARK \
#   --initial-capacity '{
#     "DRIVER": {
#       "workerCount": 1,
#       "workerConfiguration": {
#         "cpu": "4vCPU", "memory": "16GB", "disk": "200GB"
#       }
#     }
#   }'
```

You can also configure disk per worker in your Spark job configuration:

```python
from skill_core import submit_spark_sql

job = submit_spark_sql(
    sql="SELECT * FROM large_table ORDER BY key",
    task_name="shuffle-heavy-query",
    conf={
        "spark.executor.disk": "200GB",
    },
    is_sync=True,
    timeout=1200,
)
```

### Benefits

- **Lower latency**: Shuffle and spill data stays on fast local storage instead of going through S3.
- **Simpler configuration**: No need to manage EBS volumes or external shuffle services.
- **Cost effective**: Included in the worker pricing, no separate EBS charges.

### Limitations

- Maximum **200 GB** per worker. For jobs that need more scratch space, consider repartitioning your data or increasing the number of workers.
- Ephemeral only. Data is lost when the worker terminates. Don't use it for persistent storage.
- Requires EMR release **7.1.0+**.

## 13. Best Practices

### Use ARM64 (Graviton) for Cost Savings

EMR Serverless supports Graviton (ARM64) processors, which offer up to 35% better price-performance compared to x86_64. When creating your application, choose an ARM64 architecture:

```bash
aws emr-serverless create-application \
  --release-label emr-7.1.0 \
  --type SPARK \
  --architecture ARM64
```

> Remember to build your JAR files and Python venvs on ARM64 machines when targeting Graviton.

### Worker Right-Sizing

Choose CPU-to-memory ratios based on your workload profile:

| Ratio | vCPU : Memory | Best For |
|---|---|---|
| **1:2** | 4 vCPU, 8 GB | CPU-intensive workloads (ML training, compression) |
| **1:4** | 4 vCPU, 16 GB | General-purpose workloads (ETL, SQL queries) |
| **1:8** | 4 vCPU, 32 GB | Memory-intensive workloads (large joins, caching) |

```python
# Example: memory-intensive job configuration
job = submit_spark_sql(
    sql="SELECT * FROM large_table a JOIN huge_table b ON a.id = b.id",
    conf={
        "spark.executor.cores": "4",
        "spark.executor.memory": "30g",
        "spark.executor.instances": "20",
        "spark.driver.cores": "4",
        "spark.driver.memory": "16g",
    },
    is_sync=True,
    timeout=1800,
)
```

### Dynamic Resource Allocation (DRA) T-Shirt Sizing

For jobs where you don't know the exact resource needs upfront, use DRA with t-shirt-sized presets:

| Size | Executors (min/max) | Executor Memory | Executor Cores | Good For |
|---|---|---|---|---|
| **Small** | 1 / 10 | 4g | 2 | Ad-hoc queries, small datasets |
| **Medium** | 5 / 50 | 8g | 4 | Regular ETL, medium datasets |
| **Large** | 10 / 200 | 16g | 4 | Large-scale processing, heavy joins |

```python
# Medium DRA configuration
medium_conf = {
    "spark.dynamicAllocation.enabled": "true",
    "spark.dynamicAllocation.minExecutors": "5",
    "spark.dynamicAllocation.maxExecutors": "50",
    "spark.dynamicAllocation.initialExecutors": "10",
    "spark.executor.memory": "8g",
    "spark.executor.cores": "4",
}

job = submit_pyspark(
    script="s3://my-bucket/scripts/daily_etl.py",
    task_name="daily-etl",
    conf=medium_conf,
    is_sync=True,
    timeout=3600,
)
```

### Enable EMR Serverless Storage

For shuffle-heavy workloads, enable Serverless Storage (see Section 12) to keep intermediate data on fast local disks instead of S3.

### Multi-AZ Deployment

Configure your EMR Serverless application to use multiple Availability Zones for higher resilience. This is set at the application level through the AWS Console or CLI, not per-job.

### CloudWatch Monitoring

EMR Serverless publishes metrics to CloudWatch automatically. Key metrics to watch:

- **CPUAllocated / MemoryAllocated**: Track resource consumption.
- **RunningJobCount**: Monitor concurrent job load.
- **JobRunStatusChanged**: Set alarms on job failures.

```bash
# Example: Create a CloudWatch alarm for failed jobs
aws cloudwatch put-metric-alarm \
  --alarm-name "EMR-Serverless-Job-Failures" \
  --metric-name "FailedJobRuns" \
  --namespace "AWS/EMRServerless" \
  --statistic Sum \
  --period 300 \
  --threshold 1 \
  --comparison-operator GreaterThanOrEqualToThreshold \
  --evaluation-periods 1 \
  --alarm-actions "arn:aws:sns:us-east-1:123456789012:alerts"
```

## 14. Security

### IAM Best Practices

- **Least privilege**: Grant only the permissions your execution role actually needs. A typical role needs `s3:GetObject`, `s3:PutObject` on your data buckets, and `emr-serverless:*` actions scoped to your application.
- **Separate roles**: Use different execution roles for different environments (dev, staging, prod).
- **Resource-based policies**: Scope IAM policies to specific S3 prefixes and EMR Serverless application ARNs.

Example minimal execution role policy:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::my-data-bucket",
        "arn:aws:s3:::my-data-bucket/*",
        "arn:aws:s3:::my-emr-logs",
        "arn:aws:s3:::my-emr-logs/*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": [
        "glue:GetDatabase",
        "glue:GetTable",
        "glue:GetPartitions"
      ],
      "Resource": "*"
    }
  ]
}
```

### Credential Handling

- **Never hardcode credentials** in your code, configuration files, or job arguments.
- Rely on boto3's credential chain: environment variables, `~/.aws/credentials`, IAM roles, or SSO.
- The skill's log retrieval functions mask sensitive patterns by default (`mask_secrets=True`). Keep this enabled when sharing logs.
- Store secrets in AWS Secrets Manager or SSM Parameter Store if your jobs need database passwords or API keys.

### Data Privacy & Trust

- **What leaves your machine**: API calls to AWS EMR Serverless and S3 in your configured region. SQL queries, job configurations, and script paths are sent as part of job submission requests.
- **What stays local**: Configuration values, credentials, and this skill's source code never leave your machine. Credentials are managed entirely by boto3's local credential chain.
- **No telemetry**: This skill does not collect usage analytics, send telemetry, or phone home to any service.
- **Secret masking**: Log retrieval functions mask potential credentials by default (`mask_secrets=True`).

> **Trust Statement**: By using this skill, your job configurations and SQL queries are sent to AWS EMR Serverless and S3 services in your configured AWS region. Only install this skill if you trust AWS with your workload data. Review the [AWS Shared Responsibility Model](https://aws.amazon.com/compliance/shared-responsibility-model/) for details.

## 15. External Endpoints

This skill communicates exclusively with AWS services. No data is sent to any non-AWS endpoint.

| Endpoint | Protocol | Data Sent | Purpose |
|---|---|---|---|
| `emr-serverless.{region}.amazonaws.com` | HTTPS | API requests (job configs, SQL queries) | EMR Serverless API (list apps, submit/manage jobs) |
| `s3.{region}.amazonaws.com` | HTTPS | Job artifacts, logs, SQL runner script | S3 storage (upload scripts, read logs/results) |

All traffic uses HTTPS with AWS Signature V4 authentication. No data is sent to third-party services.

## 16. Troubleshooting

### Authentication Failures

**Symptom**: `botocore.exceptions.NoCredentialsError` or `AccessDeniedException`.

**Fix**:
1. Verify AWS credentials are configured: `aws sts get-caller-identity`
2. Check that the IAM user/role has `emr-serverless:*` permissions.
3. If using an assumed role, confirm it hasn't expired.
4. Verify `AWS_REGION` matches the region where your application exists.

### S3 Permission Errors

**Symptom**: Job fails with `Access Denied` when reading from or writing to S3.

**Fix**:
1. Check the execution role's IAM policy includes the S3 bucket and prefix.
2. Verify the S3 bucket is in the same region as the EMR Serverless application.
3. Check for S3 bucket policies that might deny access.
4. Test access manually: `aws s3 ls s3://my-bucket/path/ --region us-east-1`

### Job Failures

**Symptom**: Job state is `FAILED`.

**Fix**:
1. Pull the driver log and stderr log:
   ```python
   from skill_core import get_driver_log, get_stderr_log

   stdout = get_driver_log("job-run-id", max_lines=500)
   stderr = get_stderr_log("job-run-id", max_lines=500)
   for line in stderr:
       print(line)
   ```
2. Common causes:
   - **OutOfMemoryError**: Increase `spark.executor.memory` or `spark.driver.memory`.
   - **ClassNotFoundException** (JAR jobs): Verify the `main_class` and JAR path.
   - **ModuleNotFoundError** (PySpark): Package a venv with the required dependencies (see Section 11).
   - **SQL syntax errors**: Test your query locally first.

### Job Stuck in SUBMITTED State

**Symptom**: Job stays in `SUBMITTED` for a long time without transitioning to `RUNNING`.

**Fix**:
1. Check that the application is in `STARTED` state: `get_application(app_id)`.
2. The application might be at capacity. Check the application's max capacity settings.
3. If using pre-initialized capacity, verify workers are available.

### Configuration Not Loading

**Symptom**: Job submission fails with "application ID is not configured" or "execution role ARN is not configured".

**Fix**:
1. For job submission, you need either environment variables or per-call parameters:
   - Set `EMR_SERVERLESS_APP_ID` and `EMR_SERVERLESS_EXEC_ROLE_ARN`, OR
   - Pass `application_id` directly to each function call
2. If using a config file, check the path in `EMR_SKILL_CONFIG` and verify the file format:
   ```
   EMR_SERVERLESS_APP_ID=00abcdef12345678
   EMR_SERVERLESS_EXEC_ROLE_ARN=arn:aws:iam::123456789012:role/MyRole
   ```
3. Environment variables take priority over config file values.

## 17. Configuration File

As an alternative to environment variables, you can store configuration in a simple KEY=VALUE file. Set the `EMR_SKILL_CONFIG` environment variable to point to it.

### File Format

```
# EMR Serverless Skill Configuration
# Lines starting with # are comments
# Blank lines are ignored

AWS_REGION=us-east-1
EMR_SERVERLESS_APP_ID=00abcdef12345678
EMR_SERVERLESS_EXEC_ROLE_ARN=arn:aws:iam::123456789012:role/EMRServerlessRole
EMR_SERVERLESS_S3_LOG_URI=s3://my-emr-logs/logs/
EMR_SERVERLESS_JOB_PREFIX=my-project
```

### Usage

```bash
# Point to your config file
export EMR_SKILL_CONFIG="/path/to/emr-config.env"

# Now all skill functions will pick up the configuration automatically
python my_script.py
```

### Priority Order

Configuration values are resolved in this order (first match wins):

1. **Environment variables** (highest priority)
2. **Config file** values
3. **Built-in defaults** (lowest priority)

This means you can set a base configuration in the file and override specific values with environment variables for different environments or CI/CD pipelines.

---

## Reference Links

- [AWS EMR Serverless Documentation](https://docs.aws.amazon.com/emr/latest/EMR-Serverless-UserGuide/emr-serverless.html)
- [boto3 EMR Serverless API Reference](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/emr-serverless.html)
- [EMR Serverless Best Practices](https://docs.aws.amazon.com/emr/latest/EMR-Serverless-UserGuide/best-practices.html)
- [Spark Configuration Reference](https://spark.apache.org/docs/latest/configuration.html)
