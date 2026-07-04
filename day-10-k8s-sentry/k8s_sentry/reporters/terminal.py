"""Colour terminal report (falls back to plain text if `rich` is unavailable)."""
from __future__ import annotations
from datetime import datetime, timezone

SEVERITY_COLOR = {
    "CRITICAL": "\033[1;41m",  # red bg
    "HIGH": "\033[1;31m",      # red
    "MEDIUM": "\033[1;33m",    # yellow
    "LOW": "\033[1;36m",       # cyan
    "INFO": "\033[1;37m",      # white
}
RESET = "\033[0m"


def render(state, health, findings, cluster_name: str = "default") -> str:
    lines = []
    lines.append("=" * 64)
    lines.append(f" K8sSentry — Cluster Health Report: {cluster_name}")
    lines.append(f" Generated: {datetime.now(timezone.utc).isoformat()}")
    lines.append("=" * 64)
    lines.append("")
    lines.append(f"Health Score : {health.score}/100  (Grade {health.grade})")
    lines.append(f"Nodes        : {len(state.nodes)}")
    lines.append(f"Pods         : {len(state.pods)}")
    lines.append(f"Deployments  : {len(state.deployments)}")
    lines.append(f"Findings     : {health.total_findings}")
    for sev in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"):
        count = health.by_severity.get(sev, 0)
        if count:
            color = SEVERITY_COLOR.get(sev, "")
            lines.append(f"  {color}{sev:<9}{RESET} {count}")
    lines.append("")
    lines.append(f"Est. monthly cluster cost : ${health.estimated_monthly_cost_usd:,.2f}")
    lines.append(f"Est. monthly waste        : ${health.estimated_monthly_waste_usd:,.2f}")
    lines.append("")
    lines.append("-" * 64)
    lines.append("Findings (sorted by severity)")
    lines.append("-" * 64)
    for f in findings:
        color = SEVERITY_COLOR.get(f.severity, "")
        lines.append(f"{color}[{f.severity:<8}]{RESET} {f.resource} ({f.namespace})")
        lines.append(f"   {f.message}")
        lines.append(f"   -> {f.recommendation}")
        lines.append("")
    return "\n".join(lines)
