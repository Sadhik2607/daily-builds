"""JSON reporter."""
import json
from datetime import datetime, timezone


def render(result) -> str:
    payload = {
        "tool": "iacguard",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "files_scanned": result.files_scanned,
        "resources_scanned": result.resources_scanned,
        "duration_seconds": result.duration_seconds,
        "summary": result.by_severity(),
        "passed": result.passed,
        "findings": [
            {
                "rule_id": f.rule_id,
                "severity": f.severity.value,
                "title": f.title,
                "description": f.description,
                "resource_type": f.resource_type,
                "resource_name": f.resource_name,
                "file": f.file_path,
                "line": f.line,
                "remediation": f.remediation,
                "references": f.references,
            }
            for f in result.findings
        ],
    }
    return json.dumps(payload, indent=2)
