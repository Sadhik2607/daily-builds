"""Unit tests for IaCGuard rule engine and scanner."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from iacguard.scanner import scan_directory  # noqa: E402
from iacguard.rules.aws_s3 import S3PublicAcl, S3MissingEncryption  # noqa: E402
from iacguard.rules.aws_sg import SGOpenIngressAnyPort, SGOpenSensitivePort  # noqa: E402
from iacguard.rules.aws_iam import IamWildcardAction  # noqa: E402
from iacguard.rules.general import HardcodedSecret  # noqa: E402

SAMPLES_ROOT = Path(__file__).resolve().parents[1] / "samples"


def test_vulnerable_samples_produce_findings():
    result = scan_directory(str(SAMPLES_ROOT / "vulnerable"))
    assert result.resources_scanned > 0
    assert len(result.findings) > 0
    assert not result.passed  # CRITICAL/HIGH findings should fail the build


def test_secure_samples_are_clean():
    result = scan_directory(str(SAMPLES_ROOT / "secure"))
    assert result.resources_scanned > 0
    assert result.passed
    assert result.by_severity()["CRITICAL"] == 0
    assert result.by_severity()["HIGH"] == 0


def test_s3_public_acl_rule_direct():
    rule = S3PublicAcl()
    findings = rule.check("aws_s3_bucket", "demo", {"acl": "public-read"}, "s3.tf", 1)
    assert len(findings) == 1
    assert findings[0].rule_id == "IACG-S3-001"


def test_s3_private_acl_is_clean():
    rule = S3PublicAcl()
    findings = rule.check("aws_s3_bucket", "demo", {"acl": "private"}, "s3.tf", 1)
    assert findings == []


def test_s3_missing_encryption_flagged():
    rule = S3MissingEncryption()
    findings = rule.check("aws_s3_bucket", "demo", {"acl": "private"}, "s3.tf", 1)
    assert len(findings) == 1


def test_sg_open_wide_port_range():
    rule = SGOpenIngressAnyPort()
    config = {"ingress": [{"from_port": 0, "to_port": 65535, "cidr_blocks": ["0.0.0.0/0"]}]}
    findings = rule.check("aws_security_group", "demo", config, "sg.tf", 1)
    assert len(findings) == 1


def test_sg_sensitive_port_ssh():
    rule = SGOpenSensitivePort()
    config = {"ingress": [{"from_port": 22, "to_port": 22, "cidr_blocks": ["0.0.0.0/0"]}]}
    findings = rule.check("aws_security_group", "demo", config, "sg.tf", 1)
    assert len(findings) == 1
    assert "22" in findings[0].description


def test_sg_restricted_cidr_is_clean():
    rule = SGOpenSensitivePort()
    config = {"ingress": [{"from_port": 22, "to_port": 22, "cidr_blocks": ["10.0.0.0/24"]}]}
    findings = rule.check("aws_security_group", "demo", config, "sg.tf", 1)
    assert findings == []


def test_iam_wildcard_action():
    rule = IamWildcardAction()
    config = {"policy": '{"Statement": [{"Effect": "Allow", "Action": "*", "Resource": "*"}]}'}
    findings = rule.check("aws_iam_policy", "demo", config, "iam.tf", 1)
    assert len(findings) == 1


def test_hardcoded_secret_detected():
    rule = HardcodedSecret()
    config = {"password": "SuperSecret123!"}
    findings = rule.check("aws_db_instance", "demo", config, "rds.tf", 1)
    assert len(findings) == 1


def test_hardcoded_secret_ignores_variable_ref():
    rule = HardcodedSecret()
    config = {"password": "var.db_password"}
    findings = rule.check("aws_db_instance", "demo", config, "rds.tf", 1)
    assert findings == []
