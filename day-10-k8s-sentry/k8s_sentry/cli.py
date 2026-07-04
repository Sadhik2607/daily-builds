"""K8sSentry CLI entrypoint."""
from __future__ import annotations
import argparse
import os
import sys

from . import collectors, rules, metrics, notifier
from .reporters import terminal, json_report, html_report, csv_report

FORMAT_RENDERERS = {
    "terminal": terminal.render,
    "json": json_report.render,
    "html": html_report.render,
    "csv": csv_report.render,
}


def _write_output(fmt: str, content: str, output_dir: str) -> str:
    os.makedirs(output_dir, exist_ok=True)
    ext = {"terminal": "txt", "json": "json", "html": "html", "csv": "csv"}[fmt]
    path = os.path.join(output_dir, f"k8s_sentry_report.{ext}")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)
    return path


def cmd_scan(args: argparse.Namespace) -> int:
    if args.demo or not args.kubeconfig:
        state = collectors.load_demo_state(args.demo_file)
    else:
        try:
            state = collectors.load_live_state(args.kubeconfig, args.context)
        except RuntimeError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

    findings = rules.run_all_checks(state, desired_state_path=args.desired_state, restart_threshold=args.restart_threshold)
    health = metrics.compute_health_score(findings, state.nodes)

    formats = FORMAT_RENDERERS.keys() if args.format == "all" else [args.format]
    written = []
    for fmt in formats:
        content = FORMAT_RENDERERS[fmt](state, health, findings, args.cluster_name)
        if fmt == "terminal" and not args.output_dir:
            print(content)
            continue
        written.append(_write_output(fmt, content, args.output_dir or "./reports"))

    if written:
        print(f"Wrote {len(written)} report(s) to {args.output_dir or './reports'}: "
              f"{', '.join(os.path.basename(w) for w in written)}")

    if args.slack_webhook:
        ok, detail = notifier.send_slack_alert(args.slack_webhook, health, findings, args.cluster_name)
        print(f"Slack alert: {'sent' if ok else 'FAILED'} ({detail})")
    if args.webhook:
        ok, detail = notifier.send_generic_webhook(args.webhook, health, findings, args.cluster_name)
        print(f"Webhook alert: {'sent' if ok else 'FAILED'} ({detail})")

    critical_count = health.by_severity.get("CRITICAL", 0)
    if args.fail_on_critical and critical_count > 0:
        print(f"FAIL: {critical_count} CRITICAL finding(s) detected.", file=sys.stderr)
        return 1
    return 0


def cmd_health(args: argparse.Namespace) -> int:
    state = collectors.load_demo_state(args.demo_file) if (args.demo or not args.kubeconfig) else collectors.load_live_state(args.kubeconfig, args.context)
    findings = rules.run_all_checks(state, desired_state_path=args.desired_state)
    health = metrics.compute_health_score(findings, state.nodes)
    print(f"Health score: {health.score}/100 (grade {health.grade})")
    print(f"Findings: {health.total_findings}  by severity: {health.by_severity}")
    print(f"Estimated monthly cost: ${health.estimated_monthly_cost_usd:,.2f}")
    print(f"Estimated monthly waste: ${health.estimated_monthly_waste_usd:,.2f}")
    return 0


def cmd_drift(args: argparse.Namespace) -> int:
    state = collectors.load_demo_state(args.demo_file) if (args.demo or not args.kubeconfig) else collectors.load_live_state(args.kubeconfig, args.context)
    findings = [f for f in rules.check_drift(state.deployments, args.desired_state)]
    if not findings:
        print("No drift detected between live cluster and desired state.")
        return 0
    for f in findings:
        print(f"[{f.severity}] {f.resource}: {f.message}")
    return 1 if any(f.severity in ("HIGH", "CRITICAL") for f in findings) else 0


def cmd_formats(_args: argparse.Namespace) -> int:
    print("Supported output formats: terminal, json, html, csv, all")
    print("Supported input modes: --demo (bundled sample_data/cluster_state.json), --kubeconfig PATH (live cluster)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="k8s-sentry", description="Kubernetes cluster health, drift & cost auditor")
    parser.add_argument("--demo", action="store_true", help="Force demo mode using the bundled sample cluster snapshot")
    parser.add_argument("--demo-file", default=os.path.join(os.path.dirname(__file__), "..", "sample_data", "cluster_state.json"))
    parser.add_argument("--kubeconfig", default=os.environ.get("KUBECONFIG"), help="Path to kubeconfig for live cluster mode")
    parser.add_argument("--context", default=None, help="kubeconfig context to use")
    parser.add_argument("--cluster-name", default="demo-cluster")

    sub = parser.add_subparsers(dest="command", required=True)

    p_scan = sub.add_parser("scan", help="Run all health/drift/cost checks and produce a report")
    p_scan.add_argument("--format", choices=["terminal", "json", "html", "csv", "all"], default="terminal")
    p_scan.add_argument("--output-dir", default=None)
    p_scan.add_argument("--desired-state", default=None, help="Path to GitOps desired-state YAML for drift checks")
    p_scan.add_argument("--restart-threshold", type=int, default=5)
    p_scan.add_argument("--slack-webhook", default=os.environ.get("SLACK_WEBHOOK_URL"))
    p_scan.add_argument("--webhook", default=os.environ.get("WEBHOOK_URL"))
    p_scan.add_argument("--fail-on-critical", action="store_true", help="Exit non-zero if any CRITICAL finding exists (for CI gates)")
    p_scan.set_defaults(func=cmd_scan)

    p_health = sub.add_parser("health", help="Print a one-line cluster health summary")
    p_health.add_argument("--desired-state", default=None)
    p_health.set_defaults(func=cmd_health)

    p_drift = sub.add_parser("drift", help="Compare live cluster state against a GitOps desired-state manifest")
    p_drift.add_argument("--desired-state", required=True)
    p_drift.set_defaults(func=cmd_drift)

    p_formats = sub.add_parser("formats", help="List supported input/output formats")
    p_formats.set_defaults(func=cmd_formats)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
