"""CSV and Excel parser for requirements, test cases, and user stories."""
from __future__ import annotations
import csv
import json
from pathlib import Path
from typing import List

import pandas as pd

from stakeholder_iq.models import Requirement, TestCase, UserStory


def _read_df(path: str | Path) -> pd.DataFrame:
    """Read CSV or Excel file into a DataFrame."""
    p = Path(path)
    if p.suffix.lower() in (".xlsx", ".xls"):
        return pd.read_excel(p, dtype=str).fillna("")
    return pd.read_csv(p, dtype=str).fillna("")


def parse_requirements(path: str | Path) -> List[Requirement]:
    """Parse a requirements file (CSV or Excel) into Requirement objects."""
    df = _read_df(path)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    reqs: List[Requirement] = []
    for _, row in df.iterrows():
        req = Requirement(
            req_id=row.get("req_id", row.get("id", "")).strip(),
            title=row.get("title", row.get("name", "")).strip(),
            priority=row.get("priority", "Medium").strip(),
            category=row.get("category", "General").strip(),
            status=row.get("status", "Planned").strip(),
            description=row.get("description", row.get("desc", "")).strip(),
        )
        if req.req_id:
            reqs.append(req)
    return reqs


def parse_test_cases(path: str | Path) -> List[TestCase]:
    """Parse a test cases file (CSV or Excel) into TestCase objects."""
    df = _read_df(path)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    tests: List[TestCase] = []
    for _, row in df.iterrows():
        tc = TestCase(
            test_id=row.get("test_id", row.get("id", "")).strip(),
            title=row.get("title", row.get("name", "")).strip(),
            req_id=row.get("req_id", row.get("requirement_id", "")).strip(),
            status=row.get("status", "Not Run").strip(),
            type=row.get("type", "Functional").strip(),
            last_run=row.get("last_run", row.get("last_executed", None)) or None,
        )
        if tc.test_id:
            tests.append(tc)
    return tests


def parse_user_stories(path: str | Path) -> List[UserStory]:
    """Parse a user stories file (CSV or Excel) into UserStory objects."""
    df = _read_df(path)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    stories: List[UserStory] = []
    for _, row in df.iterrows():
        try:
            pts = int(float(row.get("story_points", "0") or "0"))
        except (ValueError, TypeError):
            pts = 0

        story = UserStory(
            story_id=row.get("story_id", row.get("id", "")).strip(),
            title=row.get("title", row.get("name", "")).strip(),
            req_id=row.get("req_id", row.get("requirement_id", "")).strip(),
            sprint=row.get("sprint", "").strip(),
            story_points=pts,
            status=row.get("status", "To Do").strip(),
            assignee=row.get("assignee", "").strip(),
        )
        if story.story_id:
            stories.append(story)
    return stories
