from __future__ import annotations
import csv
import io


def render(state, health, findings, cluster_name: str = "default") -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "severity", "category", "resource", "namespace", "message", "recommendation"])
    for f in findings:
        writer.writerow([f.id, f.severity, f.category, f.resource, f.namespace, f.message, f.recommendation])
    return buf.getvalue()
