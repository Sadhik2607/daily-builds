"""CSV reporter - stakeholder-friendly flat export."""
import csv
import io


FIELDNAMES = ["rule_id", "severity", "title", "resource_type", "resource_name",
              "file", "line", "remediation"]


def render(result) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=FIELDNAMES)
    writer.writeheader()
    for f in result.findings:
        writer.writerow({
            "rule_id": f.rule_id,
            "severity": f.severity.value,
            "title": f.title,
            "resource_type": f.resource_type,
            "resource_name": f.resource_name,
            "file": f.file_path,
            "line": f.line,
            "remediation": f.remediation,
        })
    return buf.getvalue()
