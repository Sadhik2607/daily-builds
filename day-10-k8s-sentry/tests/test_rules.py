import os
from k8s_sentry import collectors, rules

SAMPLE = os.path.join(os.path.dirname(__file__), "..", "sample_data", "cluster_state.json")
DESIRED = os.path.join(os.path.dirname(__file__), "..", "sample_data", "desired_state.yaml")


def _state():
    return collectors.load_demo_state(SAMPLE)


def test_crashloop_detected():
    findings = rules.check_crashloop_and_restarts(_state().pods)
    ids = [f.id for f in findings]
    assert any("K8S-CRASH-001" in i for i in ids), "expected a CrashLoopBackOff finding"


def test_missing_resource_limits_detected():
    findings = rules.check_missing_resource_limits(_state().pods)
    resources = [f.resource for f in findings]
    assert any("payments-worker" in r for r in resources)


def test_mutable_image_tag_detected():
    findings = rules.check_mutable_image_tags(_state().pods)
    assert any("payments-worker" in f.resource for f in findings)


def test_single_replica_deployment_flagged():
    findings = rules.check_single_replica_deployments(_state().deployments)
    assert any(f.resource == "deployment/legacy-reporting" for f in findings)


def test_availability_gap_flagged():
    findings = rules.check_single_replica_deployments(_state().deployments)
    assert any(
        f.resource == "deployment/payments-worker" and "available" in f.message
        for f in findings
    )


def test_orphaned_pvc_flagged():
    state = _state()
    findings = rules.check_orphaned_pvcs(state.pvcs, state.pods)
    assert any(f.resource == "pvc/reporting-archive-pvc" for f in findings)


def test_drift_detects_missing_deployment_and_replica_mismatch():
    state = _state()
    findings = rules.check_drift(state.deployments, DESIRED)
    messages = " ".join(f.message for f in findings)
    assert "fraud-detector" in messages
    assert any("Replica drift" in f.message for f in findings)


def test_run_all_checks_sorted_by_severity():
    state = _state()
    findings = rules.run_all_checks(state, desired_state_path=DESIRED)
    severities = [rules.SEVERITY_ORDER[f.severity] for f in findings]
    assert severities == sorted(severities)
    assert len(findings) > 0
