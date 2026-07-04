"""Cluster health score and cost-waste estimation."""
from __future__ import annotations
from dataclasses import dataclass

# Static Azure AKS on-demand hourly rates (USD, East US, approximate) used for
# cost-waste estimation in demo mode. In production this would call the
# Azure Retail Prices API.
AZURE_VM_HOURLY_USD = {
    "Standard_D2s_v5": 0.096,
    "Standard_D4s_v5": 0.192,
    "Standard_D8s_v5": 0.384,
    "Standard_E4s_v5": 0.252,
    "Standard_B2s": 0.0416,
    "unknown": 0.10,
}

SEVERITY_WEIGHT = {"CRITICAL": 25, "HIGH": 10, "MEDIUM": 4, "LOW": 1, "INFO": 0}


@dataclass
class ClusterHealth:
    score: int
    grade: str
    total_findings: int
    by_severity: dict[str, int]
    estimated_monthly_cost_usd: float
    estimated_monthly_waste_usd: float


def compute_health_score(findings: list, nodes: list[dict]) -> ClusterHealth:
    by_severity: dict[str, int] = {}
    for f in findings:
        by_severity[f.severity] = by_severity.get(f.severity, 0) + 1

    penalty = sum(SEVERITY_WEIGHT.get(sev, 0) * count for sev, count in by_severity.items())
    score = max(0, 100 - penalty)

    if score >= 90:
        grade = "A"
    elif score >= 75:
        grade = "B"
    elif score >= 60:
        grade = "C"
    elif score >= 40:
        grade = "D"
    else:
        grade = "F"

    monthly_cost = 0.0
    for n in nodes:
        rate = AZURE_VM_HOURLY_USD.get(n.get("instance_type", "unknown"), AZURE_VM_HOURLY_USD["unknown"])
        monthly_cost += rate * 24 * 30

    cost_findings = [f for f in findings if f.category == "cost"]
    # Heuristic: each orphaned/underused resource finding wastes ~4% of monthly node cost.
    waste = monthly_cost * 0.04 * len(cost_findings)

    return ClusterHealth(
        score=score,
        grade=grade,
        total_findings=len(findings),
        by_severity=by_severity,
        estimated_monthly_cost_usd=round(monthly_cost, 2),
        estimated_monthly_waste_usd=round(waste, 2),
    )
