"""Tests for RTM builder."""
import pytest
from stakeholder_iq.models import Requirement, TestCase, UserStory
from stakeholder_iq.rtm_builder import build_rtm, get_orphaned_requirements, get_risk_flagged


@pytest.fixture
def sample_requirements():
    return [
        Requirement("REQ-001", "Auth", "High", "Security", "Implemented"),
        Requirement("REQ-002", "Performance", "High", "Performance", "In Progress"),
        Requirement("REQ-003", "Export", "Low", "Reporting", "Planned"),
    ]


@pytest.fixture
def sample_tests():
    return [
        TestCase("TC-001", "Login test", "REQ-001", "Passed"),
        TestCase("TC-002", "Login fail test", "REQ-001", "Passed"),
        TestCase("TC-003", "Perf test", "REQ-002", "Failed"),
    ]


@pytest.fixture
def sample_stories():
    return [
        UserStory("US-001", "SSO login", "REQ-001", "Sprint 1", 3, "Done", "Alice"),
        UserStory("US-002", "Dashboard speed", "REQ-002", "Sprint 2", 5, "In Progress", "Bob"),
    ]


def test_build_rtm_links_tests_correctly(sample_requirements, sample_tests, sample_stories):
    entries = build_rtm(sample_requirements, sample_tests, sample_stories)
    assert len(entries) == 3

    req1_entry = next(e for e in entries if e.req_id == "REQ-001")
    assert set(req1_entry.linked_tests) == {"TC-001", "TC-002"}
    assert set(req1_entry.linked_stories) == {"US-001"}
    assert req1_entry.coverage == 100.0
    assert req1_entry.is_orphaned is False


def test_orphaned_detection(sample_requirements, sample_tests, sample_stories):
    entries = build_rtm(sample_requirements, sample_tests, sample_stories)
    orphaned = get_orphaned_requirements(entries)
    # REQ-003 has no tests
    assert any(e.req_id == "REQ-003" for e in orphaned)
    assert all(e.req_id != "REQ-001" for e in orphaned)


def test_pass_rate_calculation(sample_requirements, sample_tests, sample_stories):
    entries = build_rtm(sample_requirements, sample_tests, sample_stories)
    req1 = next(e for e in entries if e.req_id == "REQ-001")
    assert req1.pass_rate == 100.0

    req2 = next(e for e in entries if e.req_id == "REQ-002")
    assert req2.pass_rate == 0.0  # 1 test, 1 failed


def test_risk_flag_high_priority_orphaned(sample_requirements, sample_stories):
    # REQ-003 is Low priority + orphaned → no risk flag
    # REQ-002 is High priority + only failing test → risk flag
    entries = build_rtm(
        sample_requirements,
        [TestCase("TC-003", "Perf test", "REQ-002", "Failed")],
        sample_stories
    )
    risky = get_risk_flagged(entries)
    risky_ids = [e.req_id for e in risky]
    assert "REQ-002" in risky_ids
    assert "REQ-003" not in risky_ids  # Low priority


def test_no_stories_still_builds_rtm(sample_requirements, sample_tests):
    entries = build_rtm(sample_requirements, sample_tests, [])
    assert len(entries) == 3
    req1 = next(e for e in entries if e.req_id == "REQ-001")
    assert req1.linked_stories == []
    assert req1.linked_tests == ["TC-001", "TC-002"]
