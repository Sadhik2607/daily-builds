"""Excel reporter — formatted xlsx with charts and conditional formatting."""
from __future__ import annotations
from pathlib import Path
from typing import List

import openpyxl
from openpyxl import Workbook
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side, numbers
)
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.series import DataPoint
from openpyxl.utils import get_column_letter

from stakeholder_iq.models import (
    Requirement, TestCase, UserStory, RTMEntry, KPIReport
)

# ── Colour palette ────────────────────────────────────────────────────────────
C_HEADER_BG   = "1F3864"   # Dark navy
C_HEADER_FG   = "FFFFFF"
C_GREEN_BG    = "C6EFCE"
C_GREEN_FG    = "276221"
C_RED_BG      = "FFC7CE"
C_RED_FG      = "9C0006"
C_AMBER_BG    = "FFEB9C"
C_AMBER_FG    = "9C5700"
C_STRIPE      = "EBF0F8"
C_TITLE_BG    = "2E75B6"

THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def _hdr(ws, row: int, col: int, value: str, bold: bool = True, bg: str = C_HEADER_BG, fg: str = C_HEADER_FG):
    cell = ws.cell(row=row, column=col, value=value)
    cell.font = Font(bold=bold, color=fg, size=10)
    cell.fill = PatternFill("solid", fgColor=bg)
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell.border = BORDER
    return cell


def _cell(ws, row: int, col: int, value, center: bool = False, bold: bool = False, stripe: bool = False):
    cell = ws.cell(row=row, column=col, value=value)
    cell.font = Font(bold=bold, size=10)
    if stripe:
        cell.fill = PatternFill("solid", fgColor=C_STRIPE)
    cell.alignment = Alignment(horizontal="center" if center else "left", vertical="center")
    cell.border = BORDER
    return cell


def _status_fill(status: str) -> PatternFill:
    s = status.lower()
    if s in ("implemented", "done", "passed"):
        return PatternFill("solid", fgColor=C_GREEN_BG)
    if s in ("failed", "deferred", "blocked"):
        return PatternFill("solid", fgColor=C_RED_BG)
    if s in ("in progress", "in-progress"):
        return PatternFill("solid", fgColor=C_AMBER_BG)
    return PatternFill("solid", fgColor="FFFFFF")


def write_excel_report(
    requirements: List[Requirement],
    test_cases: List[TestCase],
    user_stories: List[UserStory],
    rtm_entries: List[RTMEntry],
    kpi: KPIReport,
    output_dir: Path,
) -> Path:
    wb = Workbook()
    wb.remove(wb.active)  # remove default sheet

    _add_executive_summary(wb, kpi)
    _add_rtm_sheet(wb, rtm_entries)
    _add_requirements_sheet(wb, requirements)
    _add_test_cases_sheet(wb, test_cases)
    _add_stories_sheet(wb, user_stories)
    _add_gaps_sheet(wb, rtm_entries)

    out = output_dir / "stakeholder_report.xlsx"
    wb.save(str(out))
    return out


# ── Sheet builders ────────────────────────────────────────────────────────────

def _add_executive_summary(wb: Workbook, kpi: KPIReport):
    ws = wb.create_sheet("Executive Summary")
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 20
    ws.column_dimensions["C"].width = 20
    ws.column_dimensions["D"].width = 20

    # Title
    ws.merge_cells("A1:D1")
    title = ws["A1"]
    title.value = f"StakeholderIQ — {kpi.project}"
    title.font = Font(bold=True, size=16, color="FFFFFF")
    title.fill = PatternFill("solid", fgColor=C_TITLE_BG)
    title.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 35

    ws.merge_cells("A2:D2")
    sub = ws["A2"]
    sub.value = f"Generated: {kpi.generated_at}{(' | Sprint: ' + kpi.sprint) if kpi.sprint else ''}"
    sub.font = Font(italic=True, size=10, color="666666")
    sub.alignment = Alignment(horizontal="center")

    # KPI tiles
    def kpi_tile(row, label, value, suffix="", alert_red=False, alert_amber=False):
        ws.merge_cells(f"A{row}:B{row}")
        lbl = ws[f"A{row}"]
        lbl.value = label
        lbl.font = Font(bold=True, size=10)
        lbl.alignment = Alignment(vertical="center")

        ws.merge_cells(f"C{row}:D{row}")
        val = ws[f"C{row}"]
        val.value = f"{value}{suffix}"
        val.font = Font(bold=True, size=13, color=C_RED_FG if alert_red else (C_AMBER_FG if alert_amber else "276221"))
        val.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[row].height = 22

    row = 4
    ws.cell(row=row, column=1, value="📋 Requirements").font = Font(bold=True, size=12, color=C_TITLE_BG)
    row += 1
    kpi_tile(row,   "Total Requirements",    kpi.total_requirements)     ; row += 1
    kpi_tile(row,   "Implemented",           kpi.implemented)            ; row += 1
    kpi_tile(row,   "Implementation %",      kpi.implementation_pct, "%",
             alert_red=kpi.implementation_pct < 50, alert_amber=kpi.implementation_pct < 80) ; row += 1
    kpi_tile(row,   "Orphaned Requirements", kpi.orphaned_requirements, "",
             alert_red=kpi.orphaned_requirements > 3)                     ; row += 1

    row += 1
    ws.cell(row=row, column=1, value="🧪 Test Coverage").font = Font(bold=True, size=12, color=C_TITLE_BG)
    row += 1
    kpi_tile(row,   "Test Coverage",         kpi.coverage_pct, "%",
             alert_red=kpi.coverage_pct < 60, alert_amber=kpi.coverage_pct < 80) ; row += 1
    kpi_tile(row,   "Tests Passed",          kpi.tests_passed)           ; row += 1
    kpi_tile(row,   "Tests Failed",          kpi.tests_failed, "",
             alert_red=kpi.tests_failed > 0)                              ; row += 1
    kpi_tile(row,   "Pass Rate",             kpi.pass_rate_pct, "%",
             alert_red=kpi.pass_rate_pct < 60, alert_amber=kpi.pass_rate_pct < 80) ; row += 1

    row += 1
    ws.cell(row=row, column=1, value="📊 Risk").font = Font(bold=True, size=12, color=C_TITLE_BG)
    row += 1
    kpi_tile(row,   "Risk Score",            kpi.risk_score, "/100",
             alert_red=kpi.risk_level == "High", alert_amber=kpi.risk_level == "Medium") ; row += 1
    kpi_tile(row,   "Risk Level",            kpi.risk_level, "",
             alert_red=kpi.risk_level == "High", alert_amber=kpi.risk_level == "Medium") ; row += 1

    # Bar chart: coverage by category (placeholder data)
    chart_data_start = row + 2
    categories = ["Coverage %", "Pass Rate %", "Implementation %"]
    values = [kpi.coverage_pct, kpi.pass_rate_pct, kpi.implementation_pct]
    for i, (cat, val) in enumerate(zip(categories, values)):
        ws.cell(row=chart_data_start + i, column=1, value=cat)
        ws.cell(row=chart_data_start + i, column=2, value=val)

    chart = BarChart()
    chart.type = "col"
    chart.title = "Key Metrics Overview"
    chart.y_axis.title = "Percentage"
    chart.y_axis.numFmt = '0"%"'
    chart.y_axis.scaling.min = 0
    chart.y_axis.scaling.max = 100

    data_ref = Reference(ws, min_col=2, min_row=chart_data_start, max_row=chart_data_start + 2)
    cats_ref = Reference(ws, min_col=1, min_row=chart_data_start, max_row=chart_data_start + 2)
    chart.add_data(data_ref)
    chart.set_categories(cats_ref)
    chart.series[0].title = openpyxl.chart.series.SeriesLabel(v="KPIs")
    chart.width = 15
    chart.height = 10
    ws.add_chart(chart, f"A{chart_data_start + 4}")


def _add_rtm_sheet(wb: Workbook, entries: List[RTMEntry]):
    ws = wb.create_sheet("RTM")
    ws.freeze_panes = "A2"
    ws.sheet_view.showGridLines = False

    headers = [
        "Req ID", "Title", "Priority", "Category", "Req Status",
        "Linked Stories", "Linked Tests", "Test Count",
        "Coverage %", "Pass Rate %", "Orphaned", "Risk Flag"
    ]
    col_widths = [12, 35, 10, 15, 15, 20, 20, 10, 12, 12, 10, 10]
    for col, (h, w) in enumerate(zip(headers, col_widths), 1):
        _hdr(ws, 1, col, h)
        ws.column_dimensions[get_column_letter(col)].width = w
    ws.row_dimensions[1].height = 22

    for i, e in enumerate(entries, 2):
        stripe = i % 2 == 0
        _cell(ws, i, 1, e.req_id, center=True, bold=True, stripe=stripe)
        _cell(ws, i, 2, e.req_title, stripe=stripe)

        # Priority colour
        prio_cell = _cell(ws, i, 3, e.req_priority, center=True, stripe=stripe)
        if e.req_priority.lower() == "high":
            prio_cell.font = Font(bold=True, color=C_RED_FG, size=10)
        elif e.req_priority.lower() == "medium":
            prio_cell.font = Font(bold=True, color=C_AMBER_FG, size=10)

        _cell(ws, i, 4, e.req_category, stripe=stripe)

        status_cell = _cell(ws, i, 5, e.req_status, center=True, stripe=stripe)
        status_cell.fill = _status_fill(e.req_status)

        _cell(ws, i, 6, ", ".join(e.linked_stories) or "—", stripe=stripe)
        _cell(ws, i, 7, ", ".join(e.linked_tests) or "—", stripe=stripe)
        _cell(ws, i, 8, len(e.linked_tests), center=True, stripe=stripe)

        cov_cell = _cell(ws, i, 9, f"{e.coverage}%", center=True, stripe=stripe)
        cov_cell.fill = PatternFill("solid", fgColor=C_GREEN_BG if e.coverage >= 80 else (C_AMBER_BG if e.coverage > 0 else C_RED_BG))

        pr_cell = _cell(ws, i, 10, f"{e.pass_rate}%", center=True, stripe=stripe)
        pr_cell.fill = PatternFill("solid", fgColor=C_GREEN_BG if e.pass_rate >= 80 else (C_AMBER_BG if e.pass_rate > 0 else C_RED_BG))

        orp_cell = _cell(ws, i, 11, "YES" if e.is_orphaned else "NO", center=True, stripe=stripe)
        if e.is_orphaned:
            orp_cell.fill = PatternFill("solid", fgColor=C_RED_BG)
            orp_cell.font = Font(bold=True, color=C_RED_FG, size=10)

        risk_cell = _cell(ws, i, 12, "⚠ YES" if e.risk_flag else "NO", center=True, stripe=stripe)
        if e.risk_flag:
            risk_cell.fill = PatternFill("solid", fgColor=C_RED_BG)
            risk_cell.font = Font(bold=True, color=C_RED_FG, size=10)

    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}1"


def _add_requirements_sheet(wb: Workbook, requirements: List[Requirement]):
    ws = wb.create_sheet("Requirements")
    ws.freeze_panes = "A2"
    ws.sheet_view.showGridLines = False

    headers = ["Req ID", "Title", "Priority", "Category", "Status", "Description", "Test Coverage"]
    col_widths = [12, 35, 10, 15, 15, 45, 14]
    for col, (h, w) in enumerate(zip(headers, col_widths), 1):
        _hdr(ws, 1, col, h)
        ws.column_dimensions[get_column_letter(col)].width = w

    for i, req in enumerate(requirements, 2):
        stripe = i % 2 == 0
        _cell(ws, i, 1, req.req_id, center=True, bold=True, stripe=stripe)
        _cell(ws, i, 2, req.title, stripe=stripe)

        prio_cell = _cell(ws, i, 3, req.priority, center=True, stripe=stripe)
        if req.priority.lower() == "high":
            prio_cell.fill = PatternFill("solid", fgColor=C_RED_BG)

        _cell(ws, i, 4, req.category, stripe=stripe)

        st_cell = _cell(ws, i, 5, req.status, center=True, stripe=stripe)
        st_cell.fill = _status_fill(req.status)

        desc_cell = _cell(ws, i, 6, req.description, stripe=stripe)
        desc_cell.alignment = Alignment(wrap_text=True, vertical="top")

        cov_cell = _cell(ws, i, 7, "✓ Covered" if req.test_cases else "✗ No tests", center=True, stripe=stripe)
        cov_cell.fill = PatternFill("solid", fgColor=C_GREEN_BG if req.test_cases else C_RED_BG)
        cov_cell.font = Font(
            color=C_GREEN_FG if req.test_cases else C_RED_FG,
            bold=True, size=10
        )

    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}1"


def _add_test_cases_sheet(wb: Workbook, test_cases: List[TestCase]):
    ws = wb.create_sheet("Test Cases")
    ws.freeze_panes = "A2"
    ws.sheet_view.showGridLines = False

    headers = ["Test ID", "Title", "Req ID", "Type", "Status", "Last Run"]
    col_widths = [12, 40, 12, 15, 12, 18]
    for col, (h, w) in enumerate(zip(headers, col_widths), 1):
        _hdr(ws, 1, col, h)
        ws.column_dimensions[get_column_letter(col)].width = w

    for i, tc in enumerate(test_cases, 2):
        stripe = i % 2 == 0
        _cell(ws, i, 1, tc.test_id, center=True, bold=True, stripe=stripe)
        _cell(ws, i, 2, tc.title, stripe=stripe)
        _cell(ws, i, 3, tc.req_id, center=True, stripe=stripe)
        _cell(ws, i, 4, tc.type, center=True, stripe=stripe)

        st_cell = _cell(ws, i, 5, tc.status, center=True, stripe=stripe)
        st_cell.fill = _status_fill(tc.status)
        if tc.status.lower() == "passed":
            st_cell.font = Font(bold=True, color=C_GREEN_FG, size=10)
        elif tc.status.lower() == "failed":
            st_cell.font = Font(bold=True, color=C_RED_FG, size=10)

        _cell(ws, i, 6, tc.last_run or "—", center=True, stripe=stripe)

    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}1"


def _add_stories_sheet(wb: Workbook, user_stories: List[UserStory]):
    ws = wb.create_sheet("User Stories")
    ws.freeze_panes = "A2"
    ws.sheet_view.showGridLines = False

    headers = ["Story ID", "Title", "Req ID", "Sprint", "Story Points", "Status", "Assignee"]
    col_widths = [12, 40, 12, 15, 13, 15, 15]
    for col, (h, w) in enumerate(zip(headers, col_widths), 1):
        _hdr(ws, 1, col, h)
        ws.column_dimensions[get_column_letter(col)].width = w

    for i, us in enumerate(user_stories, 2):
        stripe = i % 2 == 0
        _cell(ws, i, 1, us.story_id, center=True, bold=True, stripe=stripe)
        _cell(ws, i, 2, us.title, stripe=stripe)
        _cell(ws, i, 3, us.req_id, center=True, stripe=stripe)
        _cell(ws, i, 4, us.sprint, center=True, stripe=stripe)
        _cell(ws, i, 5, us.story_points, center=True, stripe=stripe)

        st_cell = _cell(ws, i, 6, us.status, center=True, stripe=stripe)
        st_cell.fill = _status_fill(us.status)

        _cell(ws, i, 7, us.assignee or "Unassigned", stripe=stripe)

    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}1"


def _add_gaps_sheet(wb: Workbook, entries: List[RTMEntry]):
    ws = wb.create_sheet("Gaps & Risks")
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 15
    ws.column_dimensions["B"].width = 38
    ws.column_dimensions["C"].width = 12
    ws.column_dimensions["D"].width = 15
    ws.column_dimensions["E"].width = 15

    ws.merge_cells("A1:E1")
    title = ws["A1"]
    title.value = "⚠️ Gaps & Risk Register"
    title.font = Font(bold=True, size=14, color="FFFFFF")
    title.fill = PatternFill("solid", fgColor="C00000")
    title.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 28

    orphaned = [e for e in entries if e.is_orphaned]
    risky    = [e for e in entries if e.risk_flag and not e.is_orphaned]

    row = 3
    ws.cell(row=row, column=1, value="🔴 Orphaned Requirements (no test coverage)").font = Font(bold=True, size=11, color="C00000")
    row += 1
    _hdr(ws, row, 1, "Req ID", bg="C00000")
    _hdr(ws, row, 2, "Title", bg="C00000")
    _hdr(ws, row, 3, "Priority", bg="C00000")
    _hdr(ws, row, 4, "Status", bg="C00000")
    _hdr(ws, row, 5, "Category", bg="C00000")
    row += 1

    for e in orphaned:
        _cell(ws, row, 1, e.req_id, center=True, bold=True)
        ws.cell(row=row, column=1).fill = PatternFill("solid", fgColor=C_RED_BG)
        _cell(ws, row, 2, e.req_title)
        _cell(ws, row, 3, e.req_priority, center=True)
        _cell(ws, row, 4, e.req_status, center=True)
        _cell(ws, row, 5, e.req_category)
        row += 1

    if not orphaned:
        ws.cell(row=row, column=1, value="✅ No orphaned requirements").font = Font(color="276221", italic=True)
        row += 1

    row += 1
    ws.cell(row=row, column=1, value="🟡 Risk-Flagged Requirements (high priority + failing/no tests)").font = Font(bold=True, size=11, color="9C5700")
    row += 1
    _hdr(ws, row, 1, "Req ID", bg="9C5700")
    _hdr(ws, row, 2, "Title", bg="9C5700")
    _hdr(ws, row, 3, "Priority", bg="9C5700")
    _hdr(ws, row, 4, "Pass Rate %", bg="9C5700")
    _hdr(ws, row, 5, "Status", bg="9C5700")
    row += 1

    for e in risky:
        _cell(ws, row, 1, e.req_id, center=True, bold=True)
        ws.cell(row=row, column=1).fill = PatternFill("solid", fgColor=C_AMBER_BG)
        _cell(ws, row, 2, e.req_title)
        _cell(ws, row, 3, e.req_priority, center=True)
        _cell(ws, row, 4, f"{e.pass_rate}%", center=True)
        _cell(ws, row, 5, e.req_status, center=True)
        row += 1

    if not risky:
        ws.cell(row=row, column=1, value="✅ No additional risk flags").font = Font(color="276221", italic=True)
