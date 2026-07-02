"""HTML reporter — responsive stakeholder dashboard (Jinja2-free, self-contained)."""
from __future__ import annotations
from pathlib import Path
from typing import List

from stakeholder_iq.models import RTMEntry, KPIReport


def write_html_dashboard(kpi: KPIReport, entries: List[RTMEntry], output_dir: Path) -> Path:
    orphaned = [e for e in entries if e.is_orphaned]
    risky    = [e for e in entries if e.risk_flag]

    def pct_color(val: float) -> str:
        if val >= 80:
            return "#27ae60"
        if val >= 60:
            return "#f39c12"
        return "#e74c3c"

    def gauge_bar(val: float, color: str) -> str:
        return (
            f'<div style="background:#e0e0e0;border-radius:4px;height:10px;margin-top:6px;">'
            f'<div style="background:{color};width:{min(val,100):.0f}%;height:10px;border-radius:4px;"></div></div>'
        )

    risk_color = {"High": "#e74c3c", "Medium": "#f39c12", "Low": "#27ae60"}[kpi.risk_level]

    # RTM rows
    rtm_rows = ""
    for e in entries:
        cov_c = pct_color(e.coverage)
        pr_c  = pct_color(e.pass_rate)
        orp   = '<span style="color:#e74c3c;font-weight:700">YES</span>' if e.is_orphaned else '<span style="color:#27ae60">NO</span>'
        risk  = '<span style="color:#e74c3c;font-weight:700">⚠ YES</span>' if e.risk_flag else '<span style="color:#27ae60">NO</span>'
        rtm_rows += (
            f'<tr><td><b>{e.req_id}</b></td><td>{e.req_title}</td>'
            f'<td>{e.req_priority}</td><td>{e.req_category}</td><td>{e.req_status}</td>'
            f'<td>{", ".join(e.linked_tests) or "—"}</td>'
            f'<td style="color:{cov_c};font-weight:700">{e.coverage:.0f}%</td>'
            f'<td style="color:{pr_c};font-weight:700">{e.pass_rate:.0f}%</td>'
            f'<td>{orp}</td><td>{risk}</td></tr>\n'
        )

    # Gap rows
    gap_rows = ""
    for e in orphaned:
        gap_rows += (
            f'<tr style="background:#ffeaea"><td><b>{e.req_id}</b></td>'
            f'<td>{e.req_title}</td><td>{e.req_priority}</td>'
            f'<td style="color:#e74c3c;font-weight:700">No Tests</td></tr>\n'
        )

    sprint_label = f" | Sprint: {kpi.sprint}" if kpi.sprint else ""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>StakeholderIQ — {kpi.project}</title>
<style>
  *, *::before, *::after {{ box-sizing: border-box; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
         margin: 0; padding: 0; background: #f0f4f8; color: #1a1a2e; }}
  header {{ background: linear-gradient(135deg,#1F3864,#2E75B6);
            color:#fff; padding:24px 32px; }}
  header h1 {{ margin:0; font-size:1.8rem; }}
  header p  {{ margin:6px 0 0; opacity:.85; font-size:.9rem; }}
  .container {{ max-width:1200px; margin:24px auto; padding:0 16px; }}
  .kpi-grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(200px,1fr));
               gap:16px; margin-bottom:24px; }}
  .kpi-card {{ background:#fff; border-radius:10px; padding:20px;
               box-shadow:0 2px 8px rgba(0,0,0,.08); }}
  .kpi-card .label {{ font-size:.78rem; color:#888; text-transform:uppercase;
                      letter-spacing:.05em; margin-bottom:4px; }}
  .kpi-card .value {{ font-size:2rem; font-weight:700; }}
  .kpi-card .sub   {{ font-size:.75rem; color:#aaa; margin-top:2px; }}
  .section {{ background:#fff; border-radius:10px; padding:24px;
              box-shadow:0 2px 8px rgba(0,0,0,.08); margin-bottom:24px; }}
  .section h2 {{ margin:0 0 16px; font-size:1.1rem; color:#1F3864;
                 border-bottom:2px solid #e0e8f5; padding-bottom:8px; }}
  table {{ width:100%; border-collapse:collapse; font-size:.85rem; }}
  th {{ background:#1F3864; color:#fff; padding:10px 12px; text-align:left;
        position:sticky; top:0; }}
  td {{ padding:9px 12px; border-bottom:1px solid #eee; vertical-align:middle; }}
  tr:hover td {{ background:#f8f9ff; }}
  .badge {{ display:inline-block; padding:2px 10px; border-radius:12px;
            font-size:.75rem; font-weight:600; }}
  .badge-green {{ background:#d4edda; color:#155724; }}
  .badge-red   {{ background:#f8d7da; color:#721c24; }}
  .badge-amber {{ background:#fff3cd; color:#856404; }}
  footer {{ text-align:center; color:#aaa; font-size:.8rem; padding:24px 0; }}
</style>
</head>
<body>
<header>
  <h1>📊 StakeholderIQ — {kpi.project}</h1>
  <p>Generated: {kpi.generated_at}{sprint_label}</p>
</header>

<div class="container">

  <!-- KPI Cards -->
  <div class="kpi-grid">
    <div class="kpi-card">
      <div class="label">Requirements</div>
      <div class="value">{kpi.total_requirements}</div>
      <div class="sub">{kpi.implemented} implemented</div>
    </div>
    <div class="kpi-card">
      <div class="label">Implementation</div>
      <div class="value" style="color:{pct_color(kpi.implementation_pct)}">{kpi.implementation_pct:.0f}%</div>
      {gauge_bar(kpi.implementation_pct, pct_color(kpi.implementation_pct))}
    </div>
    <div class="kpi-card">
      <div class="label">Test Coverage</div>
      <div class="value" style="color:{pct_color(kpi.coverage_pct)}">{kpi.coverage_pct:.0f}%</div>
      {gauge_bar(kpi.coverage_pct, pct_color(kpi.coverage_pct))}
    </div>
    <div class="kpi-card">
      <div class="label">Test Pass Rate</div>
      <div class="value" style="color:{pct_color(kpi.pass_rate_pct)}">{kpi.pass_rate_pct:.0f}%</div>
      <div class="sub">{kpi.tests_passed}/{kpi.total_tests} passed</div>
    </div>
    <div class="kpi-card">
      <div class="label">Orphaned Reqs</div>
      <div class="value" style="color:{'#e74c3c' if kpi.orphaned_requirements > 0 else '#27ae60'}">{kpi.orphaned_requirements}</div>
      <div class="sub">No test coverage</div>
    </div>
    <div class="kpi-card">
      <div class="label">Risk Score</div>
      <div class="value" style="color:{risk_color}">{kpi.risk_score}<span style="font-size:1rem;color:#aaa">/100</span></div>
      <div class="sub" style="color:{risk_color};font-weight:700">{kpi.risk_level} Risk</div>
    </div>
    <div class="kpi-card">
      <div class="label">User Stories</div>
      <div class="value">{kpi.total_stories}</div>
      <div class="sub">{kpi.stories_done} done · {kpi.stories_in_progress} in progress</div>
    </div>
  </div>

  <!-- RTM Table -->
  <div class="section">
    <h2>📋 Requirements Traceability Matrix</h2>
    <div style="overflow-x:auto;">
    <table>
      <thead>
        <tr>
          <th>Req ID</th><th>Title</th><th>Priority</th><th>Category</th>
          <th>Status</th><th>Linked Tests</th><th>Coverage</th>
          <th>Pass Rate</th><th>Orphaned</th><th>Risk</th>
        </tr>
      </thead>
      <tbody>
        {rtm_rows or '<tr><td colspan="10" style="text-align:center;color:#aaa">No data</td></tr>'}
      </tbody>
    </table>
    </div>
  </div>

  <!-- Gaps -->
  <div class="section">
    <h2>⚠️ Coverage Gaps — Orphaned Requirements</h2>
    {'<p style="color:#27ae60;font-weight:600">✅ All requirements have test coverage!</p>' if not orphaned else ''}
    {'<div style="overflow-x:auto;"><table><thead><tr><th>Req ID</th><th>Title</th><th>Priority</th><th>Issue</th></tr></thead><tbody>' + gap_rows + '</tbody></table></div>' if orphaned else ''}
  </div>

</div>
<footer>
  StakeholderIQ v1.0 · <a href="https://github.com/Sadhik2607/daily-builds" style="color:#2E75B6">github.com/Sadhik2607/daily-builds</a>
</footer>
</body>
</html>"""

    out = output_dir / "dashboard.html"
    out.write_text(html, encoding="utf-8")
    return out
