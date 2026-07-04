"""Slack incoming-webhook and generic webhook alerting."""
from __future__ import annotations
import json
import urllib.request
from typing import Any


def _post_json(url: str, payload: dict[str, Any], timeout: int = 5) -> tuple[bool, str]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return 200 <= resp.status < 300, f"HTTP {resp.status}"
    except Exception as exc:  # noqa: BLE001 - report to caller, don't crash the scan
        return False, str(exc)


def send_slack_alert(webhook_url: str, health, findings: list, cluster_name: str = "default") -> tuple[bool, str]:
    critical = [f for f in findings if f.severity == "CRITICAL"]
    high = [f for f in findings if f.severity == "HIGH"]
    lines = [
        f"*K8sSentry Alert — {cluster_name}*",
        f"Health score: *{health.score}/100* (grade {health.grade})",
        f"Findings: {health.total_findings} total — {len(critical)} CRITICAL, {len(high)} HIGH",
        f"Estimated monthly waste: ${health.estimated_monthly_waste_usd:,.2f}",
    ]
    for f in (critical + high)[:5]:
        lines.append(f"  • [{f.severity}] {f.resource}: {f.message}")
    payload = {"text": "\n".join(lines)}
    return _post_json(webhook_url, payload)


def send_generic_webhook(webhook_url: str, health, findings: list, cluster_name: str = "default") -> tuple[bool, str]:
    payload = {
        "cluster": cluster_name,
        "health_score": health.score,
        "grade": health.grade,
        "total_findings": health.total_findings,
        "by_severity": health.by_severity,
        "estimated_monthly_cost_usd": health.estimated_monthly_cost_usd,
        "estimated_monthly_waste_usd": health.estimated_monthly_waste_usd,
        "findings": [f.to_dict() for f in findings],
    }
    return _post_json(webhook_url, payload)
