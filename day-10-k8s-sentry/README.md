# ⛵ K8sSentry — Kubernetes Cluster Health, Drift & Cost Auditor

> Scan a Kubernetes cluster (or a bundled demo snapshot) for reliability gaps, GitOps configuration drift, and cost waste — then produce a health score, multi-format report, and Slack/webhook alert, all from a single CLI.

[![CI](https://github.com/Sadhik2607/daily-builds/actions/workflows/day-10-ci.yml/badge.svg)](https://github.com/Sadhik2607/daily-builds/actions)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue)](https://python.org)
[![Docker](https://img.shields.io/badge/docker-ready-blue)](https://docker.com)
[![Terraform](https://img.shields.io/badge/terraform-AKS-623CE4)](https://terraform.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

---

## What It Does

K8sSentry inspects cluster state (live via the `kubernetes` Python client, or offline via a bundled demo snapshot) and turns it into actionable engineering signal:

| Capability | Detail |
|---|---|
| **Health checks** | Missing resource requests/limits, missing liveness/readiness probes, mutable `:latest` image tags, CrashLoopBackOff & high restart counts |
| **Availability checks** | Single-replica (no-HA) deployments, replica availability gaps |
| **Cost checks** | Orphaned/unreferenced PVCs, estimated monthly node cost & waste (Azure VM pricing table) |
| **GitOps drift detection** | Diffs live deployment state against a desired-state YAML manifest — replica drift, image drift, missing/undeployed resources |
| **Health scoring** | 0–100 score with letter grade (A–F), weighted by finding severity |
| **Multi-format output** | Terminal (colour), JSON, HTML report, CSV — all from one run |
| **Slack/webhook alerts** | Posts a summary + top findings to Slack or a generic webhook |
| **CI gate** | `--fail-on-critical` exits non-zero so pipelines can block on CRITICAL findings |
| **Terraform (Azure)** | Provisions an AKS cluster + Log Analytics workspace + alert action group to run against a real environment |

---

## Architecture

```
┌───────────────────────────────────────────────────────────────────┐
│                         k8s-sentry CLI                             │
│         scan · health · drift · formats   (argparse)               │
└───────────────────────────┬───────────────────────────────────────┘
                             │
              ┌──────────────┴───────────────┐
              │           Collectors          │
              │  --demo (sample_data JSON)    │
              │  --kubeconfig (kubernetes SDK)│
              └──────────────┬───────────────┘
                             │ ClusterState (nodes, pods, deployments, pvcs)
              ┌──────────────▼───────────────┐
              │          Rules Engine         │
              │ resource limits · probes ·    │
              │ image tags · crashloop ·      │
              │ HA · orphaned PVCs · drift    │
              └──────────────┬───────────────┘
                             │ Findings (severity-sorted)
              ┌──────────────▼───────────────┐
              │      Health Score Engine      │
              │  0–100 score · grade · cost   │
              └──────────────┬───────────────┘
                             │
       ┌─────────────┬───────┴────────┬─────────────┐
       │             │                │             │
 ┌─────▼────┐  ┌─────▼─────┐   ┌──────▼─────┐ ┌─────▼─────┐
 │ Terminal │  │   JSON     │   │    HTML    │ │    CSV    │
 │ (colour) │  │  (machine) │   │ (dashboard)│ │(spreadsheet)│
 └──────────┘  └────────────┘   └────────────┘ └───────────┘
                             │
                      ┌──────▼──────┐
                      │   Notifier   │
                      │ Slack · Webhook │
                      └─────────────┘
```

---

## Quick Start

### Local (pip)

```bash
git clone https://github.com/Sadhik2607/daily-builds
cd daily-builds/day-10-k8s-sentry
pip install -r requirements-dev.txt

# Scan the bundled demo cluster snapshot — colour terminal output
PYTHONPATH=. python -m k8s_sentry.cli --demo scan

# Full report: JSON + HTML + CSV + terminal, with drift check + Slack alert
PYTHONPATH=. python -m k8s_sentry.cli --demo scan \
  --format all \
  --output-dir ./reports \
  --desired-state sample_data/desired_state.yaml \
  --slack-webhook $SLACK_WEBHOOK_URL

# Against a real cluster
PYTHONPATH=. python -m k8s_sentry.cli --kubeconfig ~/.kube/config scan --format all
```

### Docker

```bash
docker build -t k8s-sentry .

docker run --rm \
  -v $(pwd)/sample_data:/app/sample_data:ro \
  -v $(pwd)/reports:/app/reports \
  -e SLACK_WEBHOOK_URL=$SLACK_WEBHOOK_URL \
  k8s-sentry --demo scan --format all --output-dir /app/reports \
    --desired-state /app/sample_data/desired_state.yaml
```

### Docker Compose

```bash
docker compose up
```

### Terraform (provision a real AKS cluster to point K8sSentry at)

```bash
cd terraform
terraform init
terraform plan -var="resource_group=rg-k8ssentry-dev"
terraform apply
# then:
az aks get-credentials --resource-group rg-k8ssentry-dev --name k8s-sentry-demo
python -m k8s_sentry.cli --kubeconfig ~/.kube/config scan --format all
```

---

## CLI Reference

```
Usage: k8s-sentry [--demo] [--kubeconfig PATH] [--context NAME] [--cluster-name NAME] COMMAND [ARGS]...

Commands:
  scan      Run all health/drift/cost checks and produce a report
  health    Print a one-line cluster health summary
  drift     Compare live cluster state against a GitOps desired-state manifest
  formats   List supported input/output formats

Options for `scan`:
  --format [terminal|json|html|csv|all]   Output format (default: terminal)
  --output-dir DIR                        Directory for file outputs (default: ./reports)
  --desired-state PATH                    GitOps desired-state YAML for drift checks
  --restart-threshold INT                 Restart count that triggers a MEDIUM finding (default: 5)
  --slack-webhook URL                     Slack incoming webhook URL for alerts
  --webhook URL                           Generic webhook URL for alert payload
  --fail-on-critical                      Exit 1 if any CRITICAL finding exists (CI gate)

Global options:
  --demo               Force demo mode using the bundled sample cluster snapshot
  --kubeconfig PATH    Path to kubeconfig for live-cluster mode (env: KUBECONFIG)
  --context NAME       kubeconfig context to use
```

---

## Output Examples

### Terminal

```
================================================================
 K8sSentry — Cluster Health Report: demo-cluster
================================================================

Health Score : 3/100  (Grade F)
Nodes        : 3
Pods         : 9
Deployments  : 4
Findings     : 15
  CRITICAL  1
  HIGH      5
  MEDIUM    5
  LOW       2
  INFO      2

Est. monthly cluster cost : $552.96
Est. monthly waste        : $22.12

[CRITICAL] pod/payments-worker-5f7b-xyz01 (prod)
   Pod is in CrashLoopBackOff.
   -> Inspect `kubectl logs --previous` and container exit code; check probes and resource limits.

[HIGH] deployment/fraud-detector (prod)
   Deployment 'fraud-detector' exists in desired state (Git) but not in the live cluster.
   -> Apply the manifest or investigate why the GitOps sync failed.
```

### JSON (excerpt)

```json
{
  "cluster": "demo-cluster",
  "summary": {
    "nodes": 3,
    "pods": 9,
    "deployments": 4,
    "health_score": 3,
    "grade": "F",
    "total_findings": 15,
    "by_severity": {"CRITICAL": 1, "HIGH": 5, "MEDIUM": 5, "LOW": 2, "INFO": 2},
    "estimated_monthly_cost_usd": 552.96,
    "estimated_monthly_waste_usd": 22.12
  },
  "findings": [
    {
      "id": "K8S-CRASH-001-payments-worker-5f7b-xyz01",
      "severity": "CRITICAL",
      "category": "health",
      "resource": "pod/payments-worker-5f7b-xyz01",
      "namespace": "prod",
      "message": "Pod is in CrashLoopBackOff.",
      "recommendation": "Inspect `kubectl logs --previous` and container exit code; check probes and resource limits."
    }
  ]
}
```

### HTML report

Self-contained dark-mode dashboard: health grade, per-severity counters, estimated monthly cost/waste, and a sortable-by-eye findings table — open `reports/k8s_sentry_report.html` directly in a browser, no server required.

### CSV

`id,severity,category,resource,namespace,message,recommendation` — one row per finding, ready to pivot in Excel/Power BI.

---

## Rules Implemented

| Rule ID prefix | Category | Example |
|---|---|---|
| `K8S-RES-*` | resource-governance | Missing CPU/memory requests or limits |
| `K8S-PROBE-*` | reliability | Missing liveness/readiness probes |
| `K8S-IMG-*` | supply-chain | Mutable `:latest` or untagged image references |
| `K8S-CRASH-*` | health | CrashLoopBackOff, high restart counts |
| `K8S-HA-*` | availability | Single-replica deployments, replica availability gaps |
| `K8S-COST-*` | cost | Orphaned/unreferenced PVCs |
| `K8S-DRIFT-*` | drift | Live cluster vs. GitOps desired-state mismatches |

---

## GitHub Actions

The CI workflow (`.github/workflows/day-10-ci.yml`) runs on every push/PR touching this project:

1. Installs dependencies and runs `pytest` (12 unit tests covering collectors, rules, and metrics)
2. Runs a full `scan --format all` against the bundled demo cluster
3. Verifies all four report files were generated, uploads them as a build artifact
4. Builds the Docker image and smoke-tests it with `docker run ... --demo health`

---

## Roles Targeted

| Role | Value |
|---|---|
| **DevOps** | GitHub Actions gate, Docker, Terraform (AKS), Kubernetes API integration |
| **Ops / SRE** | Health scoring, CrashLoopBackOff detection, Slack/webhook alerting |
| **DevSecOps** | Mutable image tag detection, structured findings suitable for a security backlog |
| **BA / BSA** | HTML/CSV reports ready for stakeholder delivery |

---

## License

MIT
