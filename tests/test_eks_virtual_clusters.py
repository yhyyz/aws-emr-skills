"""Tests for EMR on EKS virtual cluster management."""

from __future__ import annotations

import pytest
from botocore.exceptions import ClientError

from scripts.on_eks.virtual_clusters import EMRVirtualClusterManager


# ---------------------------------------------------------------------------
# Test constants for EMR on EKS virtual clusters
# ---------------------------------------------------------------------------

_VC_ID = "vc-test-001"
_VC_NAME = "test-virtual-cluster"
_VC_ARN = "arn:aws:emr-containers:us-east-1:123456789012:/virtualclusters/vc-test-001"
_EKS_CLUSTER_ID = "eks-cluster-001"
_NAMESPACE = "spark-jobs"


def test_list_virtual_clusters(mock_config, mock_boto3_clients, mock_emr_client):
    """list_virtual_clusters returns a list of clean dicts with expected keys."""
    mock_emr_client.list_virtual_clusters.return_value = {
        "virtualClusters": [
            {
                "id": _VC_ID,
                "name": _VC_NAME,
                "arn": _VC_ARN,
                "state": "RUNNING",
                "containerProvider": {
                    "type": "EKS",
                    "id": _EKS_CLUSTER_ID,
                    "info": {
                        "eksInfo": {
                            "namespace": _NAMESPACE,
                        }
                    },
                },
                "createdAt": "2024-01-01T00:00:00Z",
                "tags": {"env": "test"},
            }
        ]
    }

    mgr = EMRVirtualClusterManager(mock_config)
    clusters = mgr.list_virtual_clusters()

    assert isinstance(clusters, list)
    assert len(clusters) == 1
    vc = clusters[0]
    assert vc["id"] == _VC_ID
    assert vc["name"] == _VC_NAME
    assert vc["state"] == "RUNNING"
    assert vc["container_provider_type"] == "EKS"
    assert vc["container_provider_id"] == _EKS_CLUSTER_ID
    assert vc["namespace"] == _NAMESPACE
    assert "created_at" in vc
    assert vc["tags"] == {"env": "test"}


def test_list_virtual_clusters_with_state_filter(
    mock_config, mock_boto3_clients, mock_emr_client
):
    """list_virtual_clusters passes state and provider filters to boto3."""
    mock_emr_client.list_virtual_clusters.return_value = {"virtualClusters": []}

    mgr = EMRVirtualClusterManager(mock_config)
    mgr.list_virtual_clusters(
        states=["RUNNING"],
        container_provider_id=_EKS_CLUSTER_ID,
    )

    mock_emr_client.list_virtual_clusters.assert_called_once_with(
        states=["RUNNING"],
        containerProviderId=_EKS_CLUSTER_ID,
        containerProviderType="EKS",
        maxResults=50,
    )


def test_describe_virtual_cluster(mock_config, mock_boto3_clients, mock_emr_client):
    """describe_virtual_cluster returns a detail dict with snake_case keys."""
    mock_emr_client.describe_virtual_cluster.return_value = {
        "virtualCluster": {
            "id": _VC_ID,
            "name": _VC_NAME,
            "arn": _VC_ARN,
            "state": "RUNNING",
            "containerProvider": {
                "type": "EKS",
                "id": _EKS_CLUSTER_ID,
                "info": {
                    "eksInfo": {
                        "namespace": _NAMESPACE,
                    }
                },
            },
            "createdAt": "2024-01-01T00:00:00Z",
            "tags": {},
        }
    }

    mgr = EMRVirtualClusterManager(mock_config)
    vc = mgr.describe_virtual_cluster(_VC_ID)

    assert isinstance(vc, dict)
    assert vc["id"] == _VC_ID
    assert vc["name"] == _VC_NAME
    assert vc["state"] == "RUNNING"
    assert vc["namespace"] == _NAMESPACE
    assert vc["arn"] == _VC_ARN
    mock_emr_client.describe_virtual_cluster.assert_called_once_with(id=_VC_ID)


def test_create_virtual_cluster(mock_config, mock_boto3_clients, mock_emr_client):
    """create_virtual_cluster returns dict with id, name, arn."""
    mock_emr_client.create_virtual_cluster.return_value = {
        "id": _VC_ID,
        "name": _VC_NAME,
        "arn": _VC_ARN,
    }

    mgr = EMRVirtualClusterManager(mock_config)
    result = mgr.create_virtual_cluster(
        name=_VC_NAME,
        eks_cluster_id=_EKS_CLUSTER_ID,
        namespace=_NAMESPACE,
        tags={"env": "test"},
    )

    assert result["id"] == _VC_ID
    assert result["name"] == _VC_NAME
    assert result["arn"] == _VC_ARN
    mock_emr_client.create_virtual_cluster.assert_called_once()
    call_kwargs = mock_emr_client.create_virtual_cluster.call_args[1]
    assert call_kwargs["name"] == _VC_NAME
    assert call_kwargs["containerProvider"]["id"] == _EKS_CLUSTER_ID
    assert call_kwargs["tags"] == {"env": "test"}


def test_delete_virtual_cluster(mock_config, mock_boto3_clients, mock_emr_client):
    """delete_virtual_cluster calls boto3 and returns status dict."""
    mock_emr_client.delete_virtual_cluster.return_value = {}

    mgr = EMRVirtualClusterManager(mock_config)
    result = mgr.delete_virtual_cluster(_VC_ID)

    assert result["id"] == _VC_ID
    assert result["status"] == "delete_requested"
    mock_emr_client.delete_virtual_cluster.assert_called_once_with(id=_VC_ID)


def test_describe_virtual_cluster_client_error(
    mock_config, mock_boto3_clients, mock_emr_client
):
    """describe_virtual_cluster raises RuntimeError on ClientError."""
    mock_emr_client.describe_virtual_cluster.side_effect = ClientError(
        {"Error": {"Code": "ResourceNotFoundException", "Message": "Not found"}},
        "DescribeVirtualCluster",
    )

    mgr = EMRVirtualClusterManager(mock_config)
    with pytest.raises(RuntimeError, match="Failed to describe virtual cluster"):
        mgr.describe_virtual_cluster("vc-nonexistent")
