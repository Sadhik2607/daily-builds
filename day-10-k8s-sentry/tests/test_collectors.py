import os
from k8s_sentry import collectors

SAMPLE = os.path.join(os.path.dirname(__file__), "..", "sample_data", "cluster_state.json")


def test_load_demo_state_counts():
    state = collectors.load_demo_state(SAMPLE)
    assert len(state.nodes) == 3
    assert len(state.deployments) == 4
    assert len(state.pods) == 9
    assert state.collected_at


def test_pod_fields_present():
    state = collectors.load_demo_state(SAMPLE)
    crashy = [p for p in state.pods if p["waiting_reason"] == "CrashLoopBackOff"]
    assert len(crashy) == 1
    assert crashy[0]["name"] == "payments-worker-5f7b-xyz01"
