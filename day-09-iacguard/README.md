# IaCGuard

Day 9 of a daily build series (DevOps / DevSecOps / Ops / BA / BSA / BI / Data Analytics).

IaCGuard is a static security scanner for Terraform. It parses `.tf` files with
`python-hcl2`, runs 17 rules against AWS and Azure resources, and produces
**SARIF** output that uploads directly into GitHub Advanced Security's code
scanning tab — alongside terminal, JSON, HTML, and CSV reports for local use
and stakeholder delivery.

It exists because `tfsec`/`checkov` are great but heavyweight to extend; IaCGuard
is a ~700-line reference implementation of the same idea: parse HCL into plain
dicts, run small stateless rule classes against each resource block, render the
findings into whatever format the consumer (a human, a CI gate, or GitHub's
Security tab) needs.

## What it catches

| Category | Examples |
|---|---|
| S3 | public ACLs, missing encryption/versioning/logging |
| Security Groups | 0.0.0.0/0 ingress on all ports, open SSH/RDP/DB ports |
| IAM | `Action: "*"`, `Resource: "*"` on Allow statements |
| RDS | publicly accessible, unencrypted storage, no backups, no deletion protection |
| EBS / EC2 | unencrypted volumes, auto-assigned public IPs |
| Azure | storage accounts allowing HTTP or public blob access, NSGs open to the internet |
| General | hardcoded passwords/keys/tokens, missing resource tags |

Each finding carries a severity (CRITICAL/HIGH/MEDIUM/LOW), the exact resource
and file:line, and a one-line remediation.

## Architecture

```
                 ┌─────────────────┐
   *.tf files -->│  parser.py       │  python-hcl2 -> {resource_type, name, config, file, line}
                 └────────┬─────────┘
                          │  one call per resource block
                          v
                 ┌─────────────────┐
                 │  rules/*.py      │  17 stateless Rule classes, matched by
                 │  (Rule.check)    │  resource_type via rules_for_resource_type()
                 └────────┬─────────┘
                          │  list[Finding]
                          v
                 ┌─────────────────┐
                 │  scanner.py      │  aggregates findings, sorts by severity,
                 │  ScanResult      │  computes pass/fail
                 └────────┬─────────┘
                          │
                          v
                 ┌─────────────────┐
                 │ reporters/*.py   │  terminal | json | sarif | html | csv
                 └─────────────────┘
```

## Quick start

```bash
git clone https://github.com/Sadhik2607/daily-builds.git
cd daily-builds/day-09-iacguard
pip install -e .

# scan the bundled vulnerable sample and print to terminal
iacguard samples/vulnerable

# scan and write every report format
iacguard samples/vulnerable -f terminal -f json -f sarif -f html -f csv -o iacguard-reports

# scan your own Terraform and fail the build on HIGH or worse (default)
iacguard /path/to/your/terraform --fail-on high
```

### Docker

```bash
docker build -t iacguard .
docker run --rm -v "$(pwd)/samples/vulnerable:/scan" iacguard -f json -f sarif -o /scan/reports
```

### GitHub Actions

`.github/workflows/iac-security-scan.yml` runs the scanner on every push/PR
that touches this directory, uploads `scan-report.sarif` to GitHub Advanced
Security via `github/codeql-action/upload-sarif`, and publishes all reports as
a workflow artifact.

## CLI reference

```
usage: iacguard [-h] [-f {terminal,json,sarif,html,csv}] [-o OUTPUT_DIR]
                 [--no-color] [--fail-on {critical,high,medium,low,never}]
                 [--version]
                 [path]

positional arguments:
  path                  Directory to scan (default: current directory)

options:
  -f, --format          Output format(s). Repeatable. Default: terminal
  -o, --output-dir      Directory to write non-terminal reports (default: iacguard-reports)
  --no-color            Disable ANSI color in terminal output
  --fail-on             Minimum severity that causes a non-zero exit code (default: high)
  --version             Show version and exit
```

Exit code is `1` when a finding at or above `--fail-on` severity exists
(`never` always exits `0`), `2` on a bad path — designed to gate a CI job.

## Sample output

Full generated reports for the bundled `samples/vulnerable` fixtures (6 files,
10 resources, 26 findings) are checked in under [`sample_outputs/`](sample_outputs/):

- [`terminal-output.txt`](sample_outputs/terminal-output.txt) — colorless terminal render
- [`scan-report.json`](sample_outputs/scan-report.json) — full structured findings
- [`scan-report.sarif`](sample_outputs/scan-report.sarif) — GitHub Advanced Security-ready SARIF 2.1.0
- [`scan-report.html`](sample_outputs/scan-report.html) — self-contained report for stakeholders
- [`scan-report.csv`](sample_outputs/scan-report.csv) — flat export for spreadsheets

Terminal excerpt:

```
IaCGuard - Infrastructure-as-Code Security Scan
Files scanned: 6   Resources scanned: 10   Duration: 0.008s
------------------------------------------------------------------------
[CRITICAL] IACG-AZ-002  Azure storage account allows public blob access
  resource: azurerm_storage_account.demo_sa
  location: samples/vulnerable/azure.tf:3
  fix:      Set allow_nested_items_to_be_public = false.

[CRITICAL] IACG-RDS-001  RDS instance is publicly accessible
  resource: aws_db_instance.orders_db
  location: samples/vulnerable/rds.tf:3
  fix:      Set publicly_accessible = false and access the DB through a private subnet/VPN/bastion.
...
------------------------------------------------------------------------
Summary -> CRITICAL: 6  HIGH: 7  MEDIUM: 4  LOW: 9
Build status: FAIL
```

## Project layout

```
day-09-iacguard/
├── src/iacguard/
│   ├── cli.py              # argparse entry point
│   ├── parser.py           # .tf -> resource blocks (python-hcl2)
│   ├── scanner.py          # orchestration + ScanResult
│   ├── rules/               # one module per resource family, 17 rules total
│   └── reporters/            # terminal / json / sarif / html / csv
├── samples/
│   ├── vulnerable/          # intentionally insecure demo Terraform
│   └── secure/              # hardened reference Terraform (0 findings)
├── sample_outputs/           # pre-generated reports from samples/vulnerable
├── tests/                    # pytest, 15 tests
├── Dockerfile
├── .github/workflows/iac-security-scan.yml
└── pyproject.toml
```

## Tests

```bash
pip install pytest
pytest tests/ -v
```

15 tests cover individual rules (positive and negative cases), full-directory
scans against both the vulnerable and secure sample sets, and CLI exit-code
behavior for every `--fail-on` threshold.

## Roles this targets

DevSecOps, Cloud Security, Platform/DevOps engineers who need a lightweight,
extensible IaC scanning gate that speaks native SARIF instead of a vendor
format.
