"""Tests for KPI metrics engine."""
import pytest
from stakeholder_iq.models import Requirement, TestCase, UserStory
from stakeholder_iq.rtm_builder import build_rtm
from stakeholder_iq.metrics import compute_kpis


def _make_req(req_id, priority="High", status="Implemented"):
    return Requirement(req_id, f"Req {req_id}", priority, "General", status)


def _make_tc(test_id, req_id, status="Passed"):
    return TestCase(test_id, f"Test {test_id}", req_id, status)


def test_coverage_100_when_all_reqs_have_tests():
    reqs = [_make_req("R1"), _make_req("R2")]
    tcs  = [_make_tc("T1", "R1"), _make_tc("T2", "R2")]
    rtm  = build_rtm(reqs, tcs, [])
    kpi  = compute_kpis(reqs, tcs, [], rtm)
    assert kpi.coverage_pct == 100.0
    assert kpi.orphaned_requirements == 0


def test_coverage_0_when_no_tests():
    reqs = [_make_req("R1"), _make_req("R2")]
    rtm  = build_rtm(reqs, [], [])
    kpi  = compute_kpis(reqs, [], [], rtm)
    assert kpi.coverage_pct == 0.0
    assert kpi.orphaned_requirements == 2


def test_pass_rate_calculation():
    reqs = [_make_req("R1")]
    tcs  = [
        _make_tc("T1", "R1", "Passed"),
        _make_tc("T2", "R1", "Passed"),
        _make_tc("T3", "R1", "Failed"),
        _make_tc("T4", "R1", "Not Run"),
    ]
    rtm = build_rtm(reqs, tcs, [])
    kpi = compute_kpis(reqs, tcs, [], rtm)
    assert kpi.tests_passed == 2
    assert kpi.tests_failed == 1
    assert kpi.tests_not_run == 1
    assert kpi.pass_rate_pct == 50.0


def test_risk_score_high_with_many_orphans():
    reqs = [_make_req(f"R{i}", "High", "Planned") for i in range(10)]
    rtm  = build_rtm(reqs, [], [])
    kpi  = compute_kpis(reqs, [], [], rtm)
    assert kpi.risk_score > 40  # Should be medium or high risk
    assert kpi.orphaned_requirements == 10
    assert kpi.high_priority_orphaned == 10


def test_implementation_pct():
    reqs = [
        _make_req("R1", status="Implemented"),
        _make_req("R2", status="Implemented"),
        _make_req("R3", status="Planned"),
        _make_req("R4", status="Planned"),
    ]
    rtm = build_rtm(reqs, [], [])
    kpi = compute_kpis(reqs, [], [], rtm)
    assert kpi.implementation_pct == 50.0
    assert kpi.implemented == 2


def test_story_breakdown():
    reqs = [_make_req("R1")]
    tcs  = [_make_tc("T1", "R1")]
    stories = [
        UserStory("US-1", "Done story", "R1", "S1", 3, "Done", "Alice"),
        UserStory("US-2", "In prog",    "R1", "S1", 5, "In Progress", "Bob"),
        UserStory("US-3", "Todo",       "R1", "S1", 2, "To Do", ""),
    ]
    rtm = build_rtm(reqs, tcs, stories)
    kpi = compute_kpis(reqs, tcs, stories, rtm)
    assert kpi.total_stories == 3
    assert kpi.stories_done == 1
    assert kpi.stories_in_progress == 1
    assert kpi.stories_todo == 1
