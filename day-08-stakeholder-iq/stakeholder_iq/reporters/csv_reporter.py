"""CSV reporter — flat RTM and KPI exports."""
from __future__ import annotations
import csv
from pathlib import Path
from typing import List

from stakeholder_iq.models import RTMEntry, KPIReport


def write_rtm_csv(entries: List[RTMEntry], output_dir: Path) -> Path:
    out = output_dir / "rtm.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "req_id", "req_title", "priority", "category", "req_status",
            "linked_stories", "linked_tests", "test_count",
            "coverage_%", "pass_rate_%", "orphaned", "risk_flag"
        ])
        for e in entries:
            writer.writerow([
                e.req_id, e.req_title, e.req_priority, e.req_category, e.req_status,
                "|".join(e.linked_stories), "|".join(e.linked_tests), len(e.linked_tests),
                e.coverage, e.pass_rate,
                "YES" if e.is_orphaned else "NO",
                "YES" if e.risk_flag else "NO",
            ])
    return out


def write_kpi_csv(kpi: KPIReport, output_dir: Path) -> Path:
    out = output_dir / "kpi_summary.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["metric", "value"])
        writer.writerows([
            ["project", kpi.project],
            ["generated_at", kpi.generated_at],
            ["total_requirements", kpi.total_requirements],
            ["implemented", kpi.implemented],
            ["in_progress", kpi.in_progress],
            ["planned", kpi.planned],
            ["deferred", kpi.deferred],
            ["implementation_%", kpi.implementation_pct],
            ["total_tests", kpi.total_tests],
            ["tests_passed", kpi.tests_passed],
            ["tests_failed", kpi.tests_failed],
            ["tests_not_run", kpi.tests_not_run],
            ["test_pass_rate_%", kpi.pass_rate_pct],
            ["total_stories", kpi.total_stories],
            ["stories_done", kpi.stories_done],
            ["stories_in_progress", kpi.stories_in_progress],
            ["stories_todo", kpi.stories_todo],
            ["coverage_%", kpi.coverage_pct],
            ["orphaned_requirements", kpi.orphaned_requirements],
            ["high_priority_orphaned", kpi.high_priority_orphaned],
            ["risk_score", kpi.risk_score],
            ["risk_level", kpi.risk_level],
        ])
    return out
