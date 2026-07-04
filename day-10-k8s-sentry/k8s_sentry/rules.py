"""Rules engine: health checks, config drift detection, and cost-waste heuristics."""
from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Any
import yaml

SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}


@dataclass
class Finding:
    id: str
    severity: str
    category: str
    resource: str
    namespace: str
    message: str
    recommendation: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _parse_cpu(v: str) -> float:
    if not v:
        return 0.0
    v = str(v)
    if v.endswith("m"):
        return float(v[:-1]) / 1000
    return float(v)


def _parse_mem(v: str) -> float:
    """Return memory in MiB."""
    if not v:
        return 0.0
    v = str(v)
    units = {"Ki": 1 / 1024, "Mi": 1, "Gi": 1024, "K": 1 / 1024, "M": 1, "G": 1024}
    for suffix, mult in units.items():
        if v.endswith(suffix):
            return float(v[: -len(suffix)]) * mult
    return float(v) / (1024 * 1024)


def check_missing_resource_limits(pods: list[dict]) -> list[Finding]:
    findings = []
    for pod in pods:
        for c in pod.get("containers", []):
            res = c.get("resources", {})
            if not res.get("limits"):
                findings.append(Finding(
                    id=f"K8S-RES-001-{pod['name']}-{c['name']}",
                    severity="HIGH",
                    category="resource-governance",
                    resource=f"pod/{pod['name']}/{c['name']}",
                    namespace=pod.get("namespace", "default"),
                    message=f"Container '{c['name']}' has no CPU/memory limits set.",
                    recommendation="Set resources.limits.cpu and resources.limits.memory to prevent noisy-neighbor resource exhaustion.",
                ))
            if not res.get("requests"):
                findings.append(Finding(
                    id=f"K8S-RES-002-{pod['name']}-{c['name']}",
                    severity="MEDIUM",
                    category="resource-governance",
                    resource=f"pod/{pod['name']}/{c['name']}",
                    namespace=pod.get("namespace", "default"),
                    message=f"Container '{c['name']}' has no CPU/memory requests set.",
                    recommendation="Set resources.requests so the scheduler can bin-pack accurately.",
                ))
    return findings


def check_missing_probes(pods: list[dict]) -> list[Finding]:
    findings = []
    for pod in pods:
        for c in pod.get("containers", []):
            if not c.get("liveness_probe"):
                findings.append(Finding(
                    id=f"K8S-PROBE-001-{pod['name']}-{c['name']}",
                    severity="MEDIUM",
                    category="reliability",
                    resource=f"pod/{pod['name']}/{c['name']}",
                    namespace=pod.get("namespace", "default"),
                    message=f"Container '{c['name']}' has no livenessProbe configured.",
                    recommendation="Add a livenessProbe so kubelet can restart hung containers automatically.",
                ))
            if not c.get("readiness_probe"):
                findings.append(Finding(
                    id=f"K8S-PROBE-002-{pod['name']}-{c['name']}",
                    severity="LOW",
                    category="reliability",
                    resource=f"pod/{pod['name']}/{c['name']}",
                    namespace=pod.get("namespace", "default"),
                    message=f"Container '{c['name']}' has no readinessProbe configured.",
                    recommendation="Add a readinessProbe to avoid routing traffic to a pod that isn't ready.",
                ))
    return findings


def check_mutable_image_tags(pods: list[dict]) -> list[Finding]:
    findings = []
    for pod in pods:
        for c in pod.get("containers", []):
            image = c.get("image", "")
            if image.endswith(":latest") or ":" not in image:
                findings.append(Finding(
                    id=f"K8S-IMG-001-{pod['name']}-{c['name']}",
                    severity="HIGH",
                    category="supply-chain",
                    resource=f"pod/{pod['name']}/{c['name']}",
                    namespace=pod.get("namespace", "default"),
                    message=f"Container image '{image}' uses a mutable/untagged reference.",
                    recommendation="Pin to an immutable tag or digest (e.g. image@sha256:...) for reproducible deploys.",
                ))
    return findings


def check_crashloop_and_restarts(pods: list[dict], restart_threshold: int = 5) -> list[Finding]:
    findings = []
    for pod in pods:
        if pod.get("waiting_reason") == "CrashLoopBackOff":
            findings.append(Finding(
                id=f"K8S-CRASH-001-{pod['name']}",
                severity="CRITICAL",
                category="health",
                resource=f"pod/{pod['name']}",
                namespace=pod.get("namespace", "default"),
                message="Pod is in CrashLoopBackOff.",
                recommendation="Inspect `kubectl logs --previous` and container exit code; check probes and resource limits.",
            ))
        restarts = pod.get("restart_count", 0)
        if restarts >= restart_threshold and pod.get("waiting_reason") != "CrashLoopBackOff":
            findings.append(Finding(
                id=f"K8S-CRASH-002-{pod['name']}",
                severity="MEDIUM",
                category="health",
                resource=f"pod/{pod['name']}",
                namespace=pod.get("namespace", "default"),
                message=f"Pod has restarted {restarts} times.",
                recommendation="High restart count often precedes CrashLoopBackOff; investigate before it becomes an incident.",
            ))
    return findings


def check_single_replica_deployments(deployments: list[dict]) -> list[Finding]:
    findings = []
    for d in deployments:
        if d.get("desired_replicas", 1) <= 1:
            findings.append(Finding(
                id=f"K8S-HA-001-{d['name']}",
                severity="MEDIUM",
                category="availability",
                resource=f"deployment/{d['name']}",
                namespace=d.get("namespace", "default"),
                message=f"Deployment '{d['name']}' runs a single replica (no HA).",
                recommendation="Scale to >=2 replicas across nodes/zones for rolling updates without downtime.",
            ))
        if d.get("available_replicas", 0) < d.get("desired_replicas", 0):
            findings.append(Finding(
                id=f"K8S-HA-002-{d['name']}",
                severity="HIGH",
                category="availability",
                resource=f"deployment/{d['name']}",
                namespace=d.get("namespace", "default"),
                message=(
                    f"Deployment '{d['name']}' has {d.get('available_replicas', 0)}/"
                    f"{d.get('desired_replicas', 0)} replicas available."
                ),
                recommendation="Check pod events/logs for scheduling or image pull failures.",
            ))
    return findings


def check_orphaned_pvcs(pvcs: list[dict], pods: list[dict]) -> list[Finding]:
    mounted = {p.get("name") for p in pods}
    findings = []
    for pvc in pvcs:
        if pvc.get("phase") == "Bound" and pvc.get("bound_pod") is None:
            findings.append(Finding(
                id=f"K8S-COST-001-{pvc['name']}",
                severity="LOW",
                category="cost",
                resource=f"pvc/{pvc['name']}",
                namespace=pvc.get("namespace", "default"),
                message=f"PVC '{pvc['name']}' is bound but not referenced by any known pod.",
                recommendation="Verify the volume is still needed; orphaned PVCs incur ongoing storage cost.",
            ))
    return findings


def check_drift(deployments: list[dict], desired_state_path: str) -> list[Finding]:
    """Compare live deployment state against a GitOps desired-state YAML manifest."""
    findings = []
    try:
        with open(desired_state_path, "r", encoding="utf-8") as fh:
            desired_docs = list(yaml.safe_load_all(fh))
    except FileNotFoundError:
        return findings

    desired_by_name = {}
    for doc in desired_docs:
        if not doc or doc.get("kind") != "Deployment":
            continue
        name = doc["metadata"]["name"]
        desired_by_name[name] = doc

    live_by_name = {d["name"]: d for d in deployments}

    for name, desired in desired_by_name.items():
        live = live_by_name.get(name)
        if live is None:
            findings.append(Finding(
                id=f"K8S-DRIFT-001-{name}",
                severity="HIGH",
                category="drift",
                resource=f"deployment/{name}",
                namespace=desired["metadata"].get("namespace", "default"),
                message=f"Deployment '{name}' exists in desired state (Git) but not in the live cluster.",
                recommendation="Apply the manifest or investigate why the GitOps sync failed.",
            ))
            continue

        desired_replicas = desired.get("spec", {}).get("replicas")
        if desired_replicas is not None and desired_replicas != live.get("desired_replicas"):
            findings.append(Finding(
                id=f"K8S-DRIFT-002-{name}",
                severity="MEDIUM",
                category="drift",
                resource=f"deployment/{name}",
                namespace=desired["metadata"].get("namespace", "default"),
                message=(
                    f"Replica drift: desired-state Git manifest specifies {desired_replicas}, "
                    f"live cluster has {live.get('desired_replicas')}."
                ),
                recommendation="Reconcile via `kubectl apply` or your GitOps controller (Argo CD / Flux).",
            ))

        desired_image = (
            desired.get("spec", {})
            .get("template", {})
            .get("spec", {})
            .get("containers", [{}])[0]
            .get("image")
        )
        if desired_image:
            findings.append(Finding(
                id=f"K8S-DRIFT-003-{name}-image-check",
                severity="INFO",
                category="drift",
                resource=f"deployment/{name}",
                namespace=desired["metadata"].get("namespace", "default"),
                message=f"Desired image reference for '{name}' is '{desired_image}' (informational).",
                recommendation="Cross-check against the live pod image reported in the pods section.",
            ))

    return findings


def run_all_checks(state, desired_state_path: str | None = None, restart_threshold: int = 5) -> list[Finding]:
    findings: list[Finding] = []
    findings += check_missing_resource_limits(state.pods)
    findings += check_missing_probes(state.pods)
    findings += check_mutable_image_tags(state.pods)
    findings += check_crashloop_and_restarts(state.pods, restart_threshold)
    findings += check_single_replica_deployments(state.deployments)
    findings += check_orphaned_pvcs(state.pvcs, state.pods)
    if desired_state_path:
        findings += check_drift(state.deployments, desired_state_path)
    findings.sort(key=lambda f: SEVERITY_ORDER.get(f.severity, 9))
    return findings
