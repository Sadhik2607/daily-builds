"""JSON parser for requirements, test cases, and user stories."""
from __future__ import annotations
import json
from pathlib import Path
from typing import List

from stakeholder_iq.models import Requirement, TestCase, UserStory


def parse_requirements_json(path: str | Path) -> List[Requirement]:
    data = json.loads(Path(path).read_text())
    items = data if isinstance(data, list) else data.get("requirements", [])
    reqs = []
    for item in items:
        req = Requirement(
            req_id=item.get("req_id", item.get("id", "")),
            title=item.get("title", item.get("name", "")),
            priority=item.get("priority", "Medium"),
            category=item.get("category", "General"),
            status=item.get("status", "Planned"),
            description=item.get("description", ""),
        )
        if req.req_id:
            reqs.append(req)
    return reqs


def parse_test_cases_json(path: str | Path) -> List[TestCase]:
    data = json.loads(Path(path).read_text())
    items = data if isinstance(data, list) else data.get("test_cases", [])
    tests = []
    for item in items:
        tc = TestCase(
            test_id=item.get("test_id", item.get("id", "")),
            title=item.get("title", ""),
            req_id=item.get("req_id", ""),
            status=item.get("status", "Not Run"),
            type=item.get("type", "Functional"),
            last_run=item.get("last_run"),
        )
        if tc.test_id:
            tests.append(tc)
    return tests
