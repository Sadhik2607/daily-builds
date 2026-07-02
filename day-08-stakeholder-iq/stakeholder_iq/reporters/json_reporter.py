"""JSON reporter — machine-readable summary export."""
from __future__ import annotations
import json
from dataclasses import asdict
from pathlib import Path
from typing import List

from stakeholder_iq.models import RTMEntry, KPIReport


def write_summary_json(kpi: KPIReport, entries: List[RTMEntry], output_dir: Path) -> Path:
    out = output_dir / "summary.json"
    payload = {
        "kpi": asdict(kpi),
        "rtm_entries": [
            {
                "req_id": e.req_id,
                "req_title": e.req_title,
                "priority": e.req_priority,
                "category": e.req_category,
                "status": e.req_status,
                "linked_stories": e.linked_stories,
                "linked_tests": e.linked_tests,
                "coverage_pct": e.coverage,
                "pass_rate_pct": e.pass_rate,
                "orphaned": e.is_orphaned,
                "risk_flag": e.risk_flag,
            }
            for e in entries
        ],
        "gaps": {
            "orphaned_requirements": [e.req_id for e in entries if e.is_orphaned],
            "risk_flagged": [e.req_id for e in entries if e.risk_flag],
        },
    }
    out.write_text(json.dumps(payload, indent=2))
    return out
