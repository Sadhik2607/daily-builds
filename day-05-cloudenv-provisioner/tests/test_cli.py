import json

from click.testing import CliRunner

from cloudenv.cli import main


def test_generate_pr_scoped_azure_variables(tmp_path):
    path = tmp_path / "example.tfvars.json"
    result = CliRunner().invoke(main, [
        "tfvars", "--env", "dev", "--owner", "jsmith", "--cloud", "azure",
        "--id", "pr-10", "--out", str(path),
    ])
    assert result.exit_code == 0, result.output
    payload = json.loads(path.read_text())
    assert payload["location"] == "eastus"
    assert "region" not in payload
    assert payload["environment_id"] == payload["tags"]["CloudEnvId"] == "pr-10"


def test_version_reports_without_installed_package_metadata():
    result = CliRunner().invoke(main, ["--version"])
    assert result.exit_code == 0
    assert "1.0.0" in result.output
