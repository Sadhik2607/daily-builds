"""Tests for CSV parser."""
import csv
import tempfile
from pathlib import Path

import pytest

from stakeholder_iq.parsers.csv_parser import (
    parse_requirements, parse_test_cases, parse_user_stories
)


@pytest.fixture
def req_csv(tmp_path):
    p = tmp_path / "requirements.csv"
    p.write_text(
        "req_id,title,priority,category,status,description\n"
        "REQ-001,Auth,High,Security,Implemented,SSO auth\n"
        "REQ-002,Perf,Medium,Performance,Planned,Load time\n"
    )
    return p


@pytest.fixture
def test_csv(tmp_path):
    p = tmp_path / "tests.csv"
    p.write_text(
        "test_id,title,req_id,status,type,last_run\n"
        "TC-001,Login test,REQ-001,Passed,Functional,2026-06-28\n"
        "TC-002,Fail test,REQ-001,Failed,Functional,2026-06-29\n"
    )
    return p


@pytest.fixture
def story_csv(tmp_path):
    p = tmp_path / "stories.csv"
    p.write_text(
        "story_id,title,req_id,sprint,story_points,status,assignee\n"
        "US-001,SSO login,REQ-001,Sprint 1,5,Done,Alice\n"
    )
    return p


def test_parse_requirements(req_csv):
    reqs = parse_requirements(req_csv)
    assert len(reqs) == 2
    assert reqs[0].req_id == "REQ-001"
    assert reqs[0].priority == "High"
    assert reqs[1].status == "Planned"


def test_parse_test_cases(test_csv):
    tcs = parse_test_cases(test_csv)
    assert len(tcs) == 2
    assert tcs[0].test_id == "TC-001"
    assert tcs[0].status == "Passed"
    assert tcs[1].req_id == "REQ-001"


def test_parse_user_stories(story_csv):
    stories = parse_user_stories(story_csv)
    assert len(stories) == 1
    assert stories[0].story_id == "US-001"
    assert stories[0].story_points == 5
    assert stories[0].assignee == "Alice"


def test_parse_requirements_skips_empty_ids(tmp_path):
    p = tmp_path / "bad.csv"
    p.write_text(
        "req_id,title,priority,category,status,description\n"
        "REQ-001,Real,High,Security,Planned,ok\n"
        ",Empty id row,Low,General,Planned,skip me\n"
    )
    reqs = parse_requirements(p)
    assert len(reqs) == 1
    assert reqs[0].req_id == "REQ-001"


def test_parse_stories_handles_missing_points(tmp_path):
    p = tmp_path / "stories.csv"
    p.write_text(
        "story_id,title,req_id,sprint,story_points,status,assignee\n"
        "US-001,Title,REQ-001,S1,,To Do,\n"
    )
    stories = parse_user_stories(p)
    assert stories[0].story_points == 0
