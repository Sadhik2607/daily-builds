"""Rules for aws_iam_policy / aws_iam_role_policy documents."""
import json
from .base import Rule, Severity


def _iter_statements(policy_doc):
    if isinstance(policy_doc, str):
        try:
            policy_doc = json.loads(policy_doc)
        except (ValueError, TypeError):
            return []
    if not isinstance(policy_doc, dict):
        return []
    stmts = policy_doc.get("Statement", [])
    if isinstance(stmts, dict):
        stmts = [stmts]
    return stmts


class IamWildcardAction(Rule):
    id = "IACG-IAM-001"
    severity = Severity.CRITICAL
    title = "IAM policy grants wildcard (*) actions"
    description = ("A policy statement uses Action: \"*\" combined with an "
                   "Allow effect, granting unrestricted permissions across "
                   "every AWS service.")
    remediation = "Scope Action to the specific API calls the role actually needs (least privilege)."
    references = ["https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html"]
    applies_to = ("aws_iam_policy", "aws_iam_role_policy", "aws_iam_user_policy")

    def check(self, resource_type, resource_name, config, file_path, line):
        findings = []
        for stmt in _iter_statements(config.get("policy")):
            if stmt.get("Effect") != "Allow":
                continue
            actions = stmt.get("Action", [])
            if isinstance(actions, str):
                actions = [actions]
            if "*" in actions:
                findings.append(self._finding(resource_type, resource_name, file_path, line))
        return findings


class IamWildcardResource(Rule):
    id = "IACG-IAM-002"
    severity = Severity.HIGH
    title = "IAM policy grants access to all resources (Resource: *)"
    description = ("A policy statement allows an action against Resource: \"*\" "
                   "instead of scoping to specific ARNs.")
    remediation = "Scope Resource to specific ARNs or ARN patterns."
    references = ["https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html"]
    applies_to = ("aws_iam_policy", "aws_iam_role_policy", "aws_iam_user_policy")

    def check(self, resource_type, resource_name, config, file_path, line):
        findings = []
        for stmt in _iter_statements(config.get("policy")):
            if stmt.get("Effect") != "Allow":
                continue
            resources = stmt.get("Resource", [])
            if isinstance(resources, str):
                resources = [resources]
            actions = stmt.get("Action", [])
            if isinstance(actions, str):
                actions = [actions]
            if "*" in resources and "*" not in actions:
                findings.append(self._finding(resource_type, resource_name, file_path, line))
        return findings


RULES = [IamWildcardAction(), IamWildcardResource()]
