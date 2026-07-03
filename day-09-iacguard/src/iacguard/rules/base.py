"""Base classes for IaCGuard security rules."""
from dataclasses import dataclass, field
from enum import Enum


class Severity(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"

    @property
    def sarif_level(self) -> str:
        return {
            Severity.CRITICAL: "error",
            Severity.HIGH: "error",
            Severity.MEDIUM: "warning",
            Severity.LOW: "note",
        }[self]

    @property
    def rank(self) -> int:
        return {
            Severity.CRITICAL: 0,
            Severity.HIGH: 1,
            Severity.MEDIUM: 2,
            Severity.LOW: 3,
        }[self]


@dataclass
class Finding:
    rule_id: str
    severity: Severity
    title: str
    description: str
    resource_type: str
    resource_name: str
    file_path: str
    line: int
    remediation: str
    references: list = field(default_factory=list)


class Rule:
    """A single security check applied to a Terraform resource block."""

    id: str = "IACG000"
    severity: Severity = Severity.MEDIUM
    title: str = "Unnamed rule"
    description: str = ""
    remediation: str = ""
    references: list = []
    applies_to: tuple = ()  # resource types this rule inspects, e.g. ("aws_s3_bucket",)

    def check(self, resource_type: str, resource_name: str, config: dict,
              file_path: str, line: int) -> list:
        """Return a list of Finding objects (empty if resource is compliant)."""
        raise NotImplementedError

    def _finding(self, resource_type, resource_name, file_path, line) -> Finding:
        return Finding(
            rule_id=self.id,
            severity=self.severity,
            title=self.title,
            description=self.description,
            resource_type=resource_type,
            resource_name=resource_name,
            file_path=file_path,
            line=line,
            remediation=self.remediation,
            references=list(self.references),
        )
