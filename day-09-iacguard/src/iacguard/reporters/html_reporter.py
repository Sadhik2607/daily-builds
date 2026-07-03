"""Self-contained HTML reporter for stakeholder delivery."""
from datetime import datetime, timezone
from html import escape

SEVERITY_COLORS = {
    "CRITICAL": "#7f1d1d",
    "HIGH": "#b91c1c",
    "MEDIUM": "#b45309",
    "LOW": "#0e7490",
}

TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>IaCGuard Scan Report</title>
<style>
  body {{ font-family: -apple-system, Segoe UI, Roboto, sans-serif; background:#0b0f14; color:#e6edf3; margin:0; padding:32px; }}
  h1 {{ margin-bottom:4px; }}
  .meta {{ color:#8b949e; margin-bottom:24px; }}
  .summary {{ display:flex; gap:12px; margin-bottom:24px; flex-wrap: wrap; }}
  .pill {{ padding:10px 16px; border-radius:8px; font-weight:600; }}
  table {{ width:100%; border-collapse: collapse; background:#161b22; border-radius:8px; overflow:hidden; }}
  th, td {{ text-align:left; padding:10px 12px; border-bottom:1px solid #30363d; font-size:14px; }}
  th {{ background:#21262d; }}
  .sev {{ padding:3px 10px; border-radius:6px; color:white; font-weight:700; font-size:12px; }}
  .status-pass {{ color:#3fb950; font-weight:700; }}
  .status-fail {{ color:#f85149; font-weight:700; }}
  code {{ background:#21262d; padding:2px 6px; border-radius:4px; }}
</style>
</head>
<body>
<h1>IaCGuard Security Scan Report</h1>
<div class="meta">Generated {generated_at} &middot; {files_scanned} file(s) &middot; {resources_scanned} resource(s) &middot; {duration}s &middot;
  Build status: <span class="{status_class}">{status}</span></div>
<div class="summary">
{summary_pills}
</div>
<table>
<tr><th>Severity</th><th>Rule</th><th>Title</th><th>Resource</th><th>Location</th><th>Remediation</th></tr>
{rows}
</table>
</body>
</html>
"""

ROW_TEMPLATE = """<tr>
<td><span class="sev" style="background:{color}">{severity}</span></td>
<td><code>{rule_id}</code></td>
<td>{title}</td>
<td><code>{resource_type}.{resource_name}</code></td>
<td>{file}:{line}</td>
<td>{remediation}</td>
</tr>"""


def render(result) -> str:
    counts = result.by_severity()
    pills = "".join(
        f'<div class="pill" style="background:{SEVERITY_COLORS[k]}">{k}: {v}</div>'
        for k, v in counts.items()
    )
    rows = "\n".join(
        ROW_TEMPLATE.format(
            color=SEVERITY_COLORS[f.severity.value],
            severity=f.severity.value,
            rule_id=escape(f.rule_id),
            title=escape(f.title),
            resource_type=escape(f.resource_type),
            resource_name=escape(f.resource_name),
            file=escape(f.file_path),
            line=f.line,
            remediation=escape(f.remediation),
        )
        for f in result.findings
    ) or '<tr><td colspan="6">No findings — all scanned resources passed.</td></tr>'

    return TEMPLATE.format(
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        files_scanned=result.files_scanned,
        resources_scanned=result.resources_scanned,
        duration=result.duration_seconds,
        status_class="status-pass" if result.passed else "status-fail",
        status="PASS" if result.passed else "FAIL",
        summary_pills=pills,
        rows=rows,
    )
