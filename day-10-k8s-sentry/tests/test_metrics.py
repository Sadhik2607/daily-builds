import os
from k8s_sentry import collectors, rules, metrics

SAMPLE = os.path.join(os.path.dirname(__file__), "..", "sample_data", "cluster_state.json")


def test_health_score_in_range():
    state = collectors.load_demo_state(SAMPLE)
    findings = rules.run_all_checks(state)
    health = metrics.compute_health_score(findings, state.nodes)
    assert 0 <= health.score <= 100
    assert health.grade in {"A", "B", "C", "D", "F"}
    assert health.estimated_monthly_cost_usd > 0


def test_critical_findings_tank_score():
    state = collectors.load_demo_state(SAMPLE)
    findings = rules.run_all_checks(state)
    health = metrics.compute_health_score(findings, state.nodes)
    # CrashLoopBackOff in the sample data should meaningfully reduce the score.
    assert health.score < 100
