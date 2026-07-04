from __future__ import annotations
from datetime import datetime, timezone

SEVERITY_BG = {
    "CRITICAL": "#7f1d1d",
    "HIGH": "#b91c1c",
    "MEDIUM": "#b45309",
    "LOW": "#0e7490",
    "INFO": "#374151",
}


def render(state, health, findings, cluster_name: str = "default") -> str:
    rows = []
    for f in findings:
        bg = SEVERITY_BG.get(f.severity, "#374151")
        rows.append(f"""
        <tr>
          <td><span class="badge" style="background:{bg}">{f.severity}</span></td>
          <td>{f.category}</td>
          <td><code>{f.resource}</code></td>
          <td>{f.namespace}</td>
          <td>{f.message}</td>
          <td>{f.recommendation}</td>
        </tr>""")

    severity_cells = "".join(
        f'<div class="stat"><div class="stat-num">{health.by_severity.get(s, 0)}</div>'
        f'<div class="stat-label" style="color:{SEVERITY_BG.get(s, "#374151")}">{s}</div></div>'
        for s in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO")
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>K8sSentry Report — {cluster_name}</title>
<style>
  body {{ font-family: 'Segoe UI', Arial, sans-serif; background:#0f1115; color:#e5e7eb; margin:0; padding:32px; }}
  h1 {{ margin-bottom:4px; }}
  .meta {{ color:#9ca3af; margin-bottom:24px; }}
  .grade {{ font-size:48px; font-weight:800; }}
  .summary {{ display:flex; gap:24px; align-items:center; background:#1a1d24; border-radius:12px; padding:24px; margin-bottom:24px; flex-wrap:wrap; }}
  .stats {{ display:flex; gap:20px; flex-wrap:wrap; }}
  .stat-num {{ font-size:24px; font-weight:700; }}
  .stat-label {{ font-size:12px; letter-spacing:0.05em; }}
  table {{ width:100%; border-collapse:collapse; background:#1a1d24; border-radius:12px; overflow:hidden; }}
  th, td {{ text-align:left; padding:10px 12px; border-bottom:1px solid #2a2e37; font-size:14px; }}
  th {{ background:#20242c; text-transform:uppercase; font-size:11px; letter-spacing:0.05em; color:#9ca3af; }}
  .badge {{ color:white; padding:3px 8px; border-radius:6px; font-size:11px; font-weight:700; }}
  code {{ color:#93c5fd; }}
  .cost {{ margin-top:8px; color:#9ca3af; }}
</style>
</head>
<body>
  <h1>K8sSentry — Cluster Health Report</h1>
  <div class="meta">Cluster: <strong>{cluster_name}</strong> · Generated {datetime.now(timezone.utc).isoformat()}</div>

  <div class="summary">
    <div>
      <div class="grade">{health.grade}</div>
      <div class="stat-label">Score {health.score}/100</div>
    </div>
    <div class="stats">{severity_cells}</div>
    <div class="cost">
      Est. monthly cost: <strong>${health.estimated_monthly_cost_usd:,.2f}</strong><br>
      Est. monthly waste: <strong>${health.estimated_monthly_waste_usd:,.2f}</strong>
    </div>
  </div>

  <table>
    <thead>
      <tr><th>Severity</th><th>Category</th><th>Resource</th><th>Namespace</th><th>Message</th><th>Recommendation</th></tr>
    </thead>
    <tbody>{"".join(rows)}</tbody>
  </table>
</body>
</html>"""
