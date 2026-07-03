"""SARIF 2.1.0 reporter - consumable by GitHub Advanced Security code scanning."""
import json

from .. import __version__

SCHEMA = "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json"


def _rules_catalog(findings):
    seen = {}
    for f in findings:
        if f.rule_id in seen:
            continue
        seen[f.rule_id] = {
            "id": f.rule_id,
            "name": f.title.replace(" ", ""),
            "shortDescription": {"text": f.title},
            "fullDescription": {"text": f.description},
            "help": {"text": f.remediation},
            "helpUri": f.references[0] if f.references else "",
            "properties": {"security-severity": _security_severity(f.severity.value)},
            "defaultConfiguration": {"level": f.severity.sarif_level},
        }
    return list(seen.values())


def _security_severity(sev: str) -> str:
    return {"CRITICAL": "9.5", "HIGH": "8.0", "MEDIUM": "5.5", "LOW": "3.0"}[sev]


def render(result, repo_root: str = ".") -> str:
    results = []
    for f in result.findings:
        rel_path = f.file_path
        if rel_path.startswith(repo_root):
            rel_path = rel_path[len(repo_root):].lstrip("/")
        results.append({
            "ruleId": f.rule_id,
            "level": f.severity.sarif_level,
            "message": {"text": f"{f.title} — resource {f.resource_type}.{f.resource_name}. {f.description}"},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": rel_path},
                    "region": {"startLine": max(f.line, 1)},
                }
            }],
        })

    sarif = {
        "$schema": SCHEMA,
        "version": "2.1.0",
        "runs": [{
            "tool": {
                "driver": {
                    "name": "IaCGuard",
                    "informationUri": "https://github.com/Sadhik2607/daily-builds",
                    "version": __version__,
                    "rules": _rules_catalog(result.findings),
                }
            },
            "results": results,
        }],
    }
    return json.dumps(sarif, indent=2)
