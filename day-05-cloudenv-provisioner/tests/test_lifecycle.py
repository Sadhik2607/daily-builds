"""Local contract tests call the actual shell entry point using a fake Terraform."""

import json
import os
from pathlib import Path
import subprocess

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "lifecycle.sh"


@pytest.fixture
def local_env(tmp_path):
    fake = tmp_path / "terraform"
    fake.write_text(
        "#!/usr/bin/env python3\n"
        "import json, os, sys\n"
        "with open(os.environ['CLOUDENV_TEST_RECORD'], 'a') as stream:\n"
        "    stream.write(json.dumps(sys.argv[1:]) + chr(10))\n"
    )
    fake.chmod(0o700)
    record = tmp_path / "tf-called.jsonl"
    env = {
        **os.environ,
        "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
        "CLOUDENV_TEST_RECORD": str(record),
        "CLOUDENV_CONFIRMED": "true",
        "CLOUDENV_PR_NUMBER": "42",
        "CLOUDENV_OPERATION": "apply",
        "CLOUDENV_CLOUD": "aws",
        "GITHUB_REPOSITORY": "user/daily-builds",
        "TF_VAR_owner": "example",
        "S3_STATE_BUCKET": "example-state",
        "TF_VAR_account_id": "000000000000",
        "TF_VAR_region": "us-east-1",
        "TF_VAR_subnet_id": "subnet-123456",
        "AZURE_STATE_ACCOUNT": "example",
        "AZURE_STATE_CONTAINER": "state",
        "TF_VAR_subscription_id": "00000000-0000-0000-0000-000000000000",
        "ARM_CLIENT_ID": "placeholder",
        "ARM_TENANT_ID": "placeholder",
        "TF_VAR_location": "eastus",
        "TF_VAR_ssh_public_key": "example",
    }
    return env, record


@pytest.mark.parametrize("cloud", ["aws", "azure"])
def test_apply_and_destroy_reuse_one_pr_state_key(local_env, cloud):
    env, record = local_env
    env["CLOUDENV_CLOUD"] = cloud
    observed = []
    for operation in ("apply", "destroy"):
        env["CLOUDENV_OPERATION"] = operation
        subprocess.run(["bash", str(SCRIPT)], env=env, check=True)
        init, plan, apply = map(json.loads, record.read_text().splitlines())
        assert init[1] == "init" and plan[1] == "plan" and apply[1] == "apply"
        assert init[0].endswith(f"/terraform/{cloud}")
        assert ("-destroy" in plan) == (operation == "destroy")
        assert plan[-1].split("=", 1)[-1] == apply[-1]
        observed.append(next(arg for arg in init if arg.startswith("-backend-config=key=")))
        assert not Path(apply[-1]).parent.exists()
        record.unlink()
    assert observed == ["-backend-config=key=cloudenv/user/daily-builds/pr-42.tfstate"] * 2


@pytest.mark.parametrize("key,value", [
    ("CLOUDENV_CONFIRMED", "false"),
    ("CLOUDENV_PR_NUMBER", "../../../../state"),
    ("TF_VAR_owner", "$(whoami)"),
    ("S3_STATE_BUCKET", ""),
])
def test_refuses_unconfirmed_or_invalid_configuration(local_env, key, value):
    env, record = local_env
    env[key] = value
    result = subprocess.run(["bash", str(SCRIPT)], env=env, capture_output=True)
    assert result.returncode != 0
    assert not record.exists()
