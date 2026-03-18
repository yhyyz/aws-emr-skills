"""Tests for EMR On EC2 cluster management."""

from __future__ import annotations

from datetime import datetime

import pytest
from botocore.exceptions import ClientError

from scripts.on_ec2.clusters import EMRClusterManager


# ---------------------------------------------------------------------------
# Test constants for EMR On EC2 responses (PascalCase)
# ---------------------------------------------------------------------------

_CLUSTER_ID = "j-ABC123456789"
_CLUSTER_NAME = "test-emr-cluster"
_CLUSTER_ARN = "arn:aws:elasticmapreduce:us-east-1:123456789012:cluster/j-ABC123456789"

_CLUSTER_SUMMARY = {
    "Id": _CLUSTER_ID,
    "Name": _CLUSTER_NAME,
    "Status": {
        "State": "WAITING",
        "StateChangeReason": {"Message": "Cluster ready"},
        "Timeline": {
            "CreationDateTime": "2024-06-01T10:00:00Z",
            "ReadyDateTime": "2024-06-01T10:05:00Z",
            "EndDateTime": "",
        },
    },
    "NormalizedInstanceHours": 48,
    "ClusterArn": _CLUSTER_ARN,
}

_CLUSTER_DETAIL = {
    "Id": _CLUSTER_ID,
    "Name": _CLUSTER_NAME,
    "Status": {
        "State": "WAITING",
        "StateChangeReason": {"Message": "Cluster ready"},
        "Timeline": {
            "CreationDateTime": "2024-06-01T10:00:00Z",
            "ReadyDateTime": "2024-06-01T10:05:00Z",
            "EndDateTime": "",
        },
    },
    "LogUri": "s3://test-bucket/logs/",
    "ReleaseLabel": "emr-7.1.0",
    "Applications": [
        {"Name": "Spark", "Version": "3.5.0"},
        {"Name": "Hive", "Version": "3.1.3"},
    ],
    "ServiceRole": "EMR_DefaultRole",
    "MasterPublicDnsName": "ec2-1-2-3-4.compute-1.amazonaws.com",
    "Ec2InstanceAttributes": {
        "Ec2KeyName": "my-key",
        "Ec2SubnetId": "subnet-abc123",
        "Ec2AvailabilityZone": "us-east-1a",
        "IamInstanceProfile": "EMR_EC2_DefaultRole",
        "EmrManagedMasterSecurityGroup": "sg-master",
        "EmrManagedSlaveSecurityGroup": "sg-slave",
    },
    "StepConcurrencyLevel": 5,
    "AutoTerminate": False,
    "TerminationProtected": True,
    "ClusterArn": _CLUSTER_ARN,
    "Tags": [
        {"Key": "Environment", "Value": "test"},
        {"Key": "Owner", "Value": "data-team"},
    ],
}


def test_list_clusters(mock_config, mock_boto3_clients, mock_emr_client):
    """list_clusters returns a list of clean dicts with expected keys."""
    mock_emr_client.list_clusters.return_value = {
        "Clusters": [_CLUSTER_SUMMARY],
    }

    mgr = EMRClusterManager(mock_config)
    clusters = mgr.list_clusters()

    assert isinstance(clusters, list)
    assert len(clusters) == 1
    cluster = clusters[0]
    assert cluster["id"] == _CLUSTER_ID
    assert cluster["name"] == _CLUSTER_NAME
    assert cluster["state"] == "WAITING"
    assert cluster["state_change_reason"] == "Cluster ready"
    assert cluster["cluster_arn"] == _CLUSTER_ARN
    assert cluster["normalized_instance_hours"] == 48
    assert "created_at" in cluster
    assert "ready_at" in cluster
    assert "ended_at" in cluster


def test_list_clusters_with_state_filter(
    mock_config, mock_boto3_clients, mock_emr_client
):
    """list_clusters passes state filter to boto3."""
    mock_emr_client.list_clusters.return_value = {
        "Clusters": [_CLUSTER_SUMMARY],
    }

    mgr = EMRClusterManager(mock_config)
    mgr.list_clusters(states=["WAITING", "RUNNING"])

    call_kwargs = mock_emr_client.list_clusters.call_args[1]
    assert call_kwargs["ClusterStates"] == ["WAITING", "RUNNING"]


def test_list_clusters_pagination(mock_config, mock_boto3_clients, mock_emr_client):
    """list_clusters handles pagination via Marker and respects max_results."""
    page1_cluster = {**_CLUSTER_SUMMARY, "Id": "j-PAGE1"}
    page2_cluster = {**_CLUSTER_SUMMARY, "Id": "j-PAGE2"}

    mock_emr_client.list_clusters.side_effect = [
        {"Clusters": [page1_cluster], "Marker": "page2-token"},
        {"Clusters": [page2_cluster]},
    ]

    mgr = EMRClusterManager(mock_config)
    clusters = mgr.list_clusters(max_results=10)

    assert len(clusters) == 2
    assert clusters[0]["id"] == "j-PAGE1"
    assert clusters[1]["id"] == "j-PAGE2"
    assert mock_emr_client.list_clusters.call_count == 2


def test_describe_cluster(mock_config, mock_boto3_clients, mock_emr_client):
    """describe_cluster returns a detail dict with all expected keys."""
    mock_emr_client.describe_cluster.return_value = {
        "Cluster": _CLUSTER_DETAIL,
    }

    mgr = EMRClusterManager(mock_config)
    detail = mgr.describe_cluster(_CLUSTER_ID)

    assert detail["id"] == _CLUSTER_ID
    assert detail["name"] == _CLUSTER_NAME
    assert detail["state"] == "WAITING"
    assert detail["log_uri"] == "s3://test-bucket/logs/"
    assert detail["release_label"] == "emr-7.1.0"
    assert len(detail["applications"]) == 2
    assert detail["applications"][0] == {"name": "Spark", "version": "3.5.0"}
    assert detail["service_role"] == "EMR_DefaultRole"
    assert detail["master_public_dns"] == "ec2-1-2-3-4.compute-1.amazonaws.com"
    assert detail["step_concurrency_level"] == 5
    assert detail["auto_terminate"] is False
    assert detail["termination_protected"] is True
    assert detail["tags"] == {"Environment": "test", "Owner": "data-team"}
    assert detail["ec2_instance_attributes"]["ec2_subnet_id"] == "subnet-abc123"

    mock_emr_client.describe_cluster.assert_called_once_with(ClusterId=_CLUSTER_ID)


def test_terminate_clusters(mock_config, mock_boto3_clients, mock_emr_client):
    """terminate_clusters calls boto3 and returns status dict."""
    mock_emr_client.terminate_job_flows.return_value = {}

    mgr = EMRClusterManager(mock_config)
    ids = [_CLUSTER_ID, "j-OTHER"]
    result = mgr.terminate_clusters(ids)

    assert result["cluster_ids"] == ids
    assert result["status"] == "termination_requested"
    mock_emr_client.terminate_job_flows.assert_called_once_with(JobFlowIds=ids)


def test_list_clusters_api_error(mock_config, mock_boto3_clients, mock_emr_client):
    """list_clusters raises RuntimeError on ClientError."""
    mock_emr_client.list_clusters.side_effect = ClientError(
        error_response={"Error": {"Code": "InvalidRequestException", "Message": "bad"}},
        operation_name="ListClusters",
    )

    mgr = EMRClusterManager(mock_config)
    with pytest.raises(RuntimeError, match="Failed to list EMR clusters"):
        mgr.list_clusters()


def test_describe_cluster_api_error(mock_config, mock_boto3_clients, mock_emr_client):
    """describe_cluster raises RuntimeError on ClientError."""
    mock_emr_client.describe_cluster.side_effect = ClientError(
        error_response={
            "Error": {"Code": "ClusterNotFoundException", "Message": "not found"}
        },
        operation_name="DescribeCluster",
    )

    mgr = EMRClusterManager(mock_config)
    with pytest.raises(RuntimeError, match="Failed to describe cluster"):
        mgr.describe_cluster("j-NONEXISTENT")


def test_terminate_clusters_api_error(mock_config, mock_boto3_clients, mock_emr_client):
    """terminate_clusters raises RuntimeError on ClientError."""
    mock_emr_client.terminate_job_flows.side_effect = ClientError(
        error_response={"Error": {"Code": "InternalServerError", "Message": "oops"}},
        operation_name="TerminateJobFlows",
    )

    mgr = EMRClusterManager(mock_config)
    with pytest.raises(RuntimeError, match="Failed to terminate clusters"):
        mgr.terminate_clusters([_CLUSTER_ID])
