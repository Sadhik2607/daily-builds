from __future__ import annotations
import json
from datetime import datetime, timezone


def render(state, health, findings, cluster_name: str = "default") -> str:
    payload = {
        "cluster": cluster_name,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "nodes": len(state.nodes),
            "pods": len(state.pods),
            "deployments": len(state.deployments),
            "health_score": health.score,
            "grade": health.grade,
            "total_findings": health.total_findings,
            "by_severity": health.by_severity,
            "estimated_monthly_cost_usd": health.estimated_monthly_cost_usd,
            "estimated_monthly_waste_usd": health.estimated_monthly_waste_usd,
        },
        "findings": [f.to_dict() for f in findings],
    }
    return json.dumps(payload, indent=2)
