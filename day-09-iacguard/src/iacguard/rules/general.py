"""Cross-resource-type rules (hardcoded secrets, missing tags, etc.)."""
import re
from .base import Rule, Severity

SECRET_KEY_PATTERN = re.compile(
    r"(password|secret|api_key|apikey|access_key|token|private_key)", re.IGNORECASE
)
# crude heuristics for values that look like real secrets rather than variable refs
PLACEHOLDER_PATTERN = re.compile(
    r"^(var\.|local\.|data\.|\$\{|<|change[_-]?me|example|placeholder|xxxx)", re.IGNORECASE
)


class HardcodedSecret(Rule):
    id = "IACG-GEN-001"
    severity = Severity.CRITICAL
    title = "Hardcoded credential-like value in resource configuration"
    description = ("An attribute whose name suggests a password, secret, API "
                   "key, or token contains a literal string value instead of "
                   "a variable, secret manager reference, or data source.")
    remediation = ("Move the value to a Terraform variable marked sensitive = true, "
                   "or reference a secrets manager (AWS Secrets Manager, Azure Key "
                   "Vault, HashiCorp Vault).")
    references = ["https://developer.hashicorp.com/terraform/language/values/variables#suppressing-values-in-cli-output"]
    applies_to = ("*",)

    def check(self, resource_type, resource_name, config, file_path, line):
        findings = []
        for key, value in config.items():
            if not SECRET_KEY_PATTERN.search(key):
                continue
            if not isinstance(value, str) or not value:
                continue
            if PLACEHOLDER_PATTERN.match(value.strip()):
                continue
            findings.append(self._finding(resource_type, resource_name, file_path, line))
        return findings


class MissingTags(Rule):
    id = "IACG-GEN-002"
    severity = Severity.LOW
    title = "Resource is missing a 'tags' block"
    description = "No tags/tags_all attribute found; untagged resources are hard to attribute for cost or ownership."
    remediation = "Add a tags block with at minimum Environment, Owner, and Project keys."
    references = ["https://docs.aws.amazon.com/general/latest/gr/aws_tagging.html"]
    applies_to = ("aws_s3_bucket", "aws_instance", "aws_db_instance", "aws_ebs_volume",
                  "aws_security_group")

    def check(self, resource_type, resource_name, config, file_path, line):
        if "tags" not in config and "tags_all" not in config:
            return [self._finding(resource_type, resource_name, file_path, line)]
        return []


RULES = [HardcodedSecret(), MissingTags()]
