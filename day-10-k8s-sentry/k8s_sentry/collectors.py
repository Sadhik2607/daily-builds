"""Collectors: pull cluster state either from a live cluster (kubernetes client)
or from a demo JSON snapshot (sample_data/cluster_state.json).
"""
from __future__ import annotations
import json
import os
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ClusterState:
    nodes: list[dict[str, Any]] = field(default_factory=list)
    pods: list[dict[str, Any]] = field(default_factory=list)
    deployments: list[dict[str, Any]] = field(default_factory=list)
    pvcs: list[dict[str, Any]] = field(default_factory=list)
    collected_at: str = ""


def load_demo_state(path: str) -> ClusterState:
    """Load a mock cluster snapshot from JSON (used when no kubeconfig is available)."""
    with open(path, "r", encoding="utf-8") as fh:
        raw = json.load(fh)
    return ClusterState(
        nodes=raw.get("nodes", []),
        pods=raw.get("pods", []),
        deployments=raw.get("deployments", []),
        pvcs=raw.get("pvcs", []),
        collected_at=raw.get("collected_at", ""),
    )


def load_live_state(kubeconfig: str | None = None, context: str | None = None) -> ClusterState:
    """Collect live cluster state via the official kubernetes python client.

    Requires `kubernetes` package and a reachable cluster. Falls back with a
    clear error if the client library or connection is unavailable, so the
    CLI can gracefully suggest --demo mode instead.
    """
    try:
        from kubernetes import client, config  # type: ignore
    except ImportError as exc:  # pragma: no cover - exercised only without dep
        raise RuntimeError(
            "kubernetes python client not installed. Run 'pip install kubernetes' "
            "or use --demo to run against the bundled sample cluster snapshot."
        ) from exc

    if kubeconfig:
        config.load_kube_config(config_file=kubeconfig, context=context)
    else:
        config.load_kube_config(context=context)

    v1 = client.CoreV1Api()
    apps = client.AppsV1Api()

    nodes = []
    for n in v1.list_node().items:
        alloc = n.status.allocatable or {}
        nodes.append({
            "name": n.metadata.name,
            "instance_type": n.metadata.labels.get("node.kubernetes.io/instance-type", "unknown"),
            "cpu_allocatable": alloc.get("cpu", "0"),
            "memory_allocatable": alloc.get("memory", "0"),
            "conditions": [c.type for c in (n.status.conditions or []) if c.status == "True"],
        })

    pods = []
    for p in v1.list_pod_for_all_namespaces().items:
        containers = p.spec.containers or []
        pods.append({
            "name": p.metadata.name,
            "namespace": p.metadata.namespace,
            "phase": p.status.phase,
            "node": p.spec.node_name,
            "containers": [
                {
                    "name": c.name,
                    "image": c.image,
                    "resources": {
                        "requests": (c.resources.requests or {}) if c.resources else {},
                        "limits": (c.resources.limits or {}) if c.resources else {},
                    },
                    "liveness_probe": bool(c.liveness_probe),
                    "readiness_probe": bool(c.readiness_probe),
                }
                for c in containers
            ],
            "restart_count": sum(
                cs.restart_count for cs in (p.status.container_statuses or [])
            ),
            "waiting_reason": next(
                (
                    cs.state.waiting.reason
                    for cs in (p.status.container_statuses or [])
                    if cs.state and cs.state.waiting
                ),
                None,
            ),
        })

    deployments = []
    for d in apps.list_deployment_for_all_namespaces().items:
        deployments.append({
            "name": d.metadata.name,
            "namespace": d.metadata.namespace,
            "desired_replicas": d.spec.replicas,
            "available_replicas": d.status.available_replicas or 0,
            "strategy": d.spec.strategy.type if d.spec.strategy else "unknown",
        })

    pvcs = []
    for c in v1.list_persistent_volume_claim_for_all_namespaces().items:
        pvcs.append({
            "name": c.metadata.name,
            "namespace": c.metadata.namespace,
            "phase": c.status.phase,
            "bound_pod": None,
        })

    from datetime import datetime, timezone
    return ClusterState(
        nodes=nodes, pods=pods, deployments=deployments, pvcs=pvcs,
        collected_at=datetime.now(timezone.utc).isoformat(),
    )
