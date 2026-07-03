"""Rules for aws_security_group / ingress-egress rules."""
from .base import Rule, Severity

SENSITIVE_PORTS = {22: "SSH", 3389: "RDP", 3306: "MySQL", 5432: "PostgreSQL",
                    1433: "MSSQL", 6379: "Redis", 27017: "MongoDB", 9200: "Elasticsearch"}


def _open_to_world(rule: dict) -> bool:
    cidrs = rule.get("cidr_blocks", []) or []
    ipv6 = rule.get("ipv6_cidr_blocks", []) or []
    return "0.0.0.0/0" in cidrs or "::/0" in ipv6


class SGOpenIngressAnyPort(Rule):
    id = "IACG-SG-001"
    severity = Severity.CRITICAL
    title = "Security group allows unrestricted ingress on all ports"
    description = ("An ingress rule permits traffic from 0.0.0.0/0 (or ::/0) "
                   "across a wide port range or all ports, exposing every "
                   "service on the instance to the internet.")
    remediation = "Restrict cidr_blocks to known IP ranges and narrow from_port/to_port."
    references = ["https://docs.aws.amazon.com/vpc/latest/userguide/VPC_SecurityGroups.html"]
    applies_to = ("aws_security_group",)

    def check(self, resource_type, resource_name, config, file_path, line):
        findings = []
        ingress = config.get("ingress", []) or []
        if isinstance(ingress, dict):
            ingress = [ingress]
        for rule in ingress:
            from_port = rule.get("from_port", 0)
            to_port = rule.get("to_port", 0)
            wide_range = (to_port - from_port) >= 100 or from_port == 0
            if _open_to_world(rule) and wide_range:
                findings.append(self._finding(resource_type, resource_name, file_path, line))
        return findings


class SGOpenSensitivePort(Rule):
    id = "IACG-SG-002"
    severity = Severity.HIGH
    title = "Security group exposes a sensitive admin port to the internet"
    description = ("An ingress rule opens a well-known administrative or "
                   "database port (SSH/RDP/MySQL/PostgreSQL/Redis/etc.) to "
                   "0.0.0.0/0, a top cause of breach in cloud environments.")
    remediation = "Limit access to a bastion host, VPN CIDR, or a Security Group reference."
    references = ["https://owasp.org/www-project-cloud-security/"]
    applies_to = ("aws_security_group",)

    def check(self, resource_type, resource_name, config, file_path, line):
        findings = []
        ingress = config.get("ingress", []) or []
        if isinstance(ingress, dict):
            ingress = [ingress]
        for rule in ingress:
            if not _open_to_world(rule):
                continue
            from_port = rule.get("from_port", 0)
            to_port = rule.get("to_port", 0)
            exposed = [f"{port}/{name}" for port, name in SENSITIVE_PORTS.items()
                       if from_port <= port <= to_port]
            if exposed:
                f = self._finding(resource_type, resource_name, file_path, line)
                f.description += f" Exposed ports: {', '.join(exposed)}."
                findings.append(f)
        return findings


RULES = [SGOpenIngressAnyPort(), SGOpenSensitivePort()]
