"""Rules for aws_ebs_volume / aws_instance root_block_device."""
from .base import Rule, Severity


class EBSMissingEncryption(Rule):
    id = "IACG-EBS-001"
    severity = Severity.HIGH
    title = "EBS volume is not encrypted"
    description = "encrypted is false or unset on this EBS volume; data at rest is unencrypted."
    remediation = "Set encrypted = true (and optionally kms_key_id) on the volume."
    references = ["https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/EBSEncryption.html"]
    applies_to = ("aws_ebs_volume",)

    def check(self, resource_type, resource_name, config, file_path, line):
        if not bool(config.get("encrypted", False)):
            return [self._finding(resource_type, resource_name, file_path, line)]
        return []


class EC2PublicIP(Rule):
    id = "IACG-EC2-001"
    severity = Severity.MEDIUM
    title = "EC2 instance auto-assigns a public IP"
    description = "associate_public_ip_address = true on an instance directly exposes it to the internet."
    remediation = "Set associate_public_ip_address = false and use a NAT gateway/load balancer instead."
    references = ["https://docs.aws.amazon.com/vpc/latest/userguide/vpc-ip-addressing.html"]
    applies_to = ("aws_instance",)

    def check(self, resource_type, resource_name, config, file_path, line):
        if bool(config.get("associate_public_ip_address", False)):
            return [self._finding(resource_type, resource_name, file_path, line)]
        return []


RULES = [EBSMissingEncryption(), EC2PublicIP()]
