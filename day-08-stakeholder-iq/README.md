# 📊 StakeholderIQ — Requirements Traceability & KPI Reporting Tool

> **Day 08 of #100DaysOfBuilding** | Stream: BA / BSA  
> Automated Requirements Traceability Matrix (RTM) generation and stakeholder KPI dashboards — in Excel, HTML, and CSV — from plain CSV/JSON/Excel requirements input.

---

## 🔍 What It Does

Business Analysts spend hours manually stitching requirements to test cases and user stories. StakeholderIQ automates that entire traceability chain:

| Input | Processing | Output |
|-------|-----------|--------|
| Requirements CSV/Excel/JSON | RTM builder + KPI engine | Excel report (formatted, charts) |
| Test cases CSV | Coverage gap analysis | HTML stakeholder dashboard |
| User stories CSV | Status aggregation | CSV export |
|  | Priority + risk scoring | JSON summary |

**Key capabilities:**
- Auto-generate RTM linking requirements → user stories → test cases
- Calculate coverage %, implementation status, test pass rates
- Flag orphaned requirements (no test coverage) and untested stories
- Generate executive KPI summary (scope completeness, test coverage, risk score)
- Multi-format output: Excel (with charts + conditional formatting), HTML dashboard, CSV, JSON
- Slack/Teams webhook alerting on low coverage thresholds
- Docker-ready; GitHub Actions CI on every push

---

## ⚡ Quick Start

### Docker (recommended)

```bash
docker pull ghcr.io/sadhik2607/stakeholder-iq:latest
# or build locally:
docker build -t stakeholder-iq .

# Run with sample data
docker run --rm -v $(pwd)/sample_data:/app/sample_data \
           -v $(pwd)/output:/app/output \
           stakeholder-iq analyze \
           --requirements sample_data/requirements.csv \
           --tests sample_data/test_cases.csv \
           --stories sample_data/user_stories.csv \
           --output output/ \
           --formats excel html csv json
```

### Local (Python 3.11+)

```bash
git clone https://github.com/Sadhik2607/daily-builds.git
cd daily-builds/day-08-stakeholder-iq

pip install -r requirements.txt

# Full analysis with all output formats
python -m stakeholder_iq analyze \
  --requirements sample_data/requirements.csv \
  --tests        sample_data/test_cases.csv \
  --stories      sample_data/user_stories.csv \
  --output       ./output/ \
  --formats      excel html csv json

# Coverage check only (CI gate)
python -m stakeholder_iq check \
  --requirements sample_data/requirements.csv \
  --tests        sample_data/test_cases.csv \
  --min-coverage 80

# Generate RTM only
python -m stakeholder_iq rtm \
  --requirements sample_data/requirements.csv \
  --tests        sample_data/test_cases.csv \
  --stories      sample_data/user_stories.csv \
  --output       ./output/rtm.xlsx
```

---

## 🏗️ Architecture

```
stakeholder_iq/
├── cli.py                  ← Typer CLI (analyze / check / rtm commands)
├── parsers/
│   ├── csv_parser.py       ← CSV & Excel requirements loader
│   └── json_parser.py      ← JSON requirements loader
├── rtm_builder.py          ← Core RTM linkage engine
├── metrics.py              ← KPI calculations (coverage, risk, velocity)
├── reporters/
│   ├── excel_reporter.py   ← openpyxl: formatted xlsx + charts
│   ├── html_reporter.py    ← Jinja2: responsive stakeholder dashboard
│   ├── csv_reporter.py     ← flat CSV export
│   └── json_reporter.py    ← machine-readable JSON summary
└── alerting.py             ← Slack / Teams webhook notifications
```

---

## 📋 Input Format

### requirements.csv

```csv
req_id,title,priority,category,status,description
REQ-001,User Authentication,High,Security,In Progress,System shall authenticate users via SSO
REQ-002,Dashboard Load Time,High,Performance,Implemented,Dashboard shall load within 2 seconds
REQ-003,Export to CSV,Medium,Reporting,Planned,Users shall export any report to CSV
```

### test_cases.csv

```csv
test_id,title,req_id,status,type,last_run
TC-001,SSO login happy path,REQ-001,Passed,Functional,2026-06-28
TC-002,SSO login failure,REQ-001,Passed,Functional,2026-06-28
TC-003,Dashboard load benchmark,REQ-002,Failed,Performance,2026-06-29
TC-004,CSV export columns,REQ-003,Not Run,Functional,
```

### user_stories.csv

```csv
story_id,title,req_id,sprint,story_points,status,assignee
US-001,As a user I can log in with SSO,REQ-001,Sprint 3,5,Done,Alice
US-002,As a user I see dashboard in <2s,REQ-002,Sprint 3,3,In Progress,Bob
US-003,As a user I can export to CSV,REQ-003,Sprint 4,2,To Do,
```

---

## 📊 Sample Output

### Terminal

```
╔══════════════════════════════════════════════════════╗
║           StakeholderIQ — Analysis Report            ║
╠══════════════════════════════════════════════════════╣
║  Requirements         : 12 total                     ║
║  Implemented          : 7  (58.3%)                   ║
║  Test Coverage        : 9/12 (75.0%)  ⚠ BELOW 80%   ║
║  Test Pass Rate       : 6/9  (66.7%)  ✗ FAILING      ║
║  Orphaned Reqs        : 3  (no tests linked)         ║
║  Untested Stories     : 2                            ║
║  Risk Score           : 42/100  (Medium)             ║
╠══════════════════════════════════════════════════════╣
║  Output written to: ./output/                        ║
║    ✓ stakeholder_report.xlsx                         ║
║    ✓ dashboard.html                                  ║
║    ✓ rtm.csv                                         ║
║    ✓ summary.json                                    ║
╚══════════════════════════════════════════════════════╝
```

### Excel Report Tabs
- **Executive Summary** — KPI tiles + bar chart (coverage by category)
- **RTM** — colour-coded traceability matrix (green=covered, red=gap)
- **Requirements** — full requirements register with status indicators
- **Test Cases** — test register with pass/fail conditional formatting
- **User Stories** — story register with sprint breakdown
- **Gaps** — orphaned requirements + untested stories highlighted

---

## ⚙️ CLI Reference

```
Usage: python -m stakeholder_iq [COMMAND] [OPTIONS]

Commands:
  analyze   Full analysis + all output formats
  check     Coverage gate check (returns exit code 1 if below threshold)
  rtm       Generate RTM only
  report    Generate reports from an existing RTM JSON

Options (analyze):
  --requirements PATH   Requirements file (CSV, XLSX, or JSON)
  --tests PATH          Test cases file
  --stories PATH        User stories file  [optional]
  --output DIR          Output directory [default: ./output]
  --formats TEXT        Comma-separated: excel,html,csv,json [default: all]
  --min-coverage FLOAT  Alert threshold % [default: 80.0]
  --webhook URL         Slack/Teams webhook for alerts
  --project TEXT        Project name for report header
  --sprint TEXT         Sprint label for filtering
```

---

## 🔗 Roles Targeted

| Role | How this helps |
|------|---------------|
| Business Analyst | RTM generation, gap analysis, requirement status tracking |
| BSA / Systems Analyst | End-to-end traceability from business req → test → story |
| QA Lead | Test coverage visibility, orphaned test detection |
| Project Manager | KPI dashboard, risk scoring, sprint-level rollup |
| Scrum Master | Story-to-requirement linking, sprint velocity metrics |

---

## 📁 Sample Outputs (included)

- `sample_outputs/stakeholder_report.xlsx` — pre-generated Excel report
- `sample_outputs/dashboard.html` — pre-generated HTML dashboard
- `sample_outputs/rtm.csv` — flat RTM CSV
- `sample_outputs/summary.json` — JSON KPI summary

---

## 🐳 Docker

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENTRYPOINT ["python", "-m", "stakeholder_iq"]
```

```bash
# Build
docker build -t stakeholder-iq .

# Run interactively
docker run --rm -it \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/output:/app/output \
  stakeholder-iq analyze \
  --requirements data/requirements.csv \
  --tests data/test_cases.csv \
  --output output/
```

---

## 🤖 GitHub Actions

The included workflow (`.github/workflows/ci.yml`) runs on every push:
1. Installs dependencies
2. Runs unit tests
3. Executes `check` command against sample data (fails if coverage < 80%)
4. Uploads HTML report as a build artifact

---

## 📦 Tech Stack

- **Python 3.11** — core runtime
- **Typer** — CLI framework
- **openpyxl** — Excel generation with charts + conditional formatting
- **Jinja2** — HTML dashboard templating
- **pandas** — data processing and aggregation
- **rich** — terminal output formatting
- **pytest** — unit testing
- **Docker** — containerisation
- **GitHub Actions** — CI/CD

---

*Part of [Sadhik Ahamed's daily-builds](https://github.com/Sadhik2607/daily-builds) — 100 days of portfolio projects targeting DevOps, DevSecOps, Data, BA/BSA, and SRE roles.*
