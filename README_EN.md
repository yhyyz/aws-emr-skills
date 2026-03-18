English | [中文](README.md)

# AWS EMR Skills

An AI agent skill for managing AWS EMR across three deployment modes: **EMR Serverless**, **EMR on EC2**, and **EMR on EKS**.

This is not a standalone CLI tool. It is a skill designed for AI agent platforms like [OpenCode](https://github.com/opencode-ai/opencode), Claude Code, and [ClawHub.ai](https://clawhub.ai), enabling AI assistants to manage EMR clusters, submit Spark/Hive jobs, and retrieve logs through natural language.

> **SKILL.md** is the LLM-facing skill descriptor. This README is for humans.

## Features

**32 @tool functions** covering three EMR deployment modes:

| Mode | Tools | Capabilities |
|------|-------|-------------|
| **EMR Serverless** | 14 | Application management (list/describe/start/stop), job submission (Spark SQL/JAR/PySpark/Hive, sync/async), job status, cancel, logs, SQL result retrieval |
| **EMR on EC2** | 10 | Cluster management (list/describe/terminate), step submission (Spark/PySpark/Hive), step status, cancel, log retrieval |
| **EMR on EKS** | 8 | Virtual cluster management (list/describe/create/delete), job submission (Spark/Spark SQL), job status, cancel, log retrieval |

Additional features:

- AWS credentials resolved via boto3 default credential chain — no keys stored or logged
- Automatic secret masking in log output
- All environment variables are optional, validated at point of use

## Project Structure

```
aws-emr-skills/
├── SKILL.md                          # AI agent skill descriptor (LLM-facing)
├── scripts/
│   ├── config/emr_config.py          # Unified configuration management
│   ├── client/boto_client.py         # boto3 client factory
│   ├── on_serverless/                # EMR Serverless (14 tools)
│   ├── on_ec2/                       # EMR on EC2 (10 tools)
│   └── on_eks/                       # EMR on EKS (8 tools)
├── references/                       # LLM reference guides (6 operation guides)
├── examples/                         # Example scripts
└── tests/                            # Unit tests (49 tests)
```

## Installation

### Option 1: Install via ClawHub (Recommended)

[ClawHub](https://clawhub.ai) is a package registry for AI agent skills. Install with one command:

```bash
npx clawhub@latest install aws-emr-skills
```

The skill will be automatically placed in `~/.claude/skills/aws-emr-skills/`.

### Option 2: Manual install via Git

```bash
# Clone the repository
git clone https://github.com/yhyyz/aws-emr-skills.git

# Symlink into the skills directory
ln -s "$(pwd)/aws-emr-skills" ~/.claude/skills/aws-emr-skills
```

### Dependencies

Ensure boto3 is installed in your Python environment:

```bash
pip install "boto3>=1.26.0"
```

Requires **Python 3.8+**.

## Configuration

All environment variables are optional. AWS credentials are resolved via the boto3 default credential chain (env vars → `~/.aws/config` → IAM Role).

| Variable | Description | Default |
|----------|-------------|---------|
| `AWS_REGION` | AWS region | `us-east-1` |
| `EMR_SERVERLESS_APP_ID` | Serverless application ID | — |
| `EMR_SERVERLESS_EXEC_ROLE_ARN` | Serverless execution role ARN | — |
| `EMR_SERVERLESS_S3_LOG_URI` | Serverless log S3 path | — |
| `EMR_CLUSTER_ID` | EC2 cluster ID | — |
| `EMR_EKS_VIRTUAL_CLUSTER_ID` | EKS virtual cluster ID | — |
| `EMR_EKS_EXEC_ROLE_ARN` | EKS execution role ARN | — |

Priority: **Environment variables > Config file > Built-in defaults**

## Usage Examples

After installation, trigger the skill with natural language in your AI assistant:

```
"List all EMR Serverless applications"
"Submit a Spark SQL job to EMR Serverless"
"Check the status of EMR cluster j-XXXXX"
"Add a PySpark step to my EMR cluster"
"Cancel the running EMR job"
"Get EMR step logs"
"Create an EMR on EKS virtual cluster"
"Submit a PySpark job to EMR Serverless, script at s3://my-bucket/scripts/etl.py"
```

The AI assistant will automatically recognize intent and invoke the corresponding tool functions.

## Development & Testing

```bash
# Run all tests (49 unit tests)
pytest tests/ -v

# Run tests for a specific module
pytest tests/test_applications.py -v        # Serverless applications
pytest tests/test_ec2_clusters.py -v         # EC2 clusters
pytest tests/test_eks_virtual_clusters.py -v # EKS virtual clusters
```

## License

MIT License
