"""Rules for aws_db_instance (RDS)."""
from .base import Rule, Severity


class RDSPubliclyAccessible(Rule):
    id = "IACG-RDS-001"
    severity = Severity.CRITICAL
    title = "RDS instance is publicly accessible"
    description = "publicly_accessible = true exposes the database endpoint to the internet."
    remediation = "Set publicly_accessible = false and access the DB through a private subnet/VPN/bastion."
    references = ["https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_VPC.html"]
    applies_to = ("aws_db_instance",)

    def check(self, resource_type, resource_name, config, file_path, line):
        if bool(config.get("publicly_accessible", False)):
            return [self._finding(resource_type, resource_name, file_path, line)]
        return []


class RDSMissingEncryption(Rule):
    id = "IACG-RDS-002"
    severity = Severity.HIGH
    title = "RDS instance storage is not encrypted"
    description = "storage_encrypted is false or unset; data at rest is unencrypted."
    remediation = "Set storage_encrypted = true (and optionally kms_key_id) at creation time."
    references = ["https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Overview.Encryption.html"]
    applies_to = ("aws_db_instance",)

    def check(self, resource_type, resource_name, config, file_path, line):
        if not bool(config.get("storage_encrypted", False)):
            return [self._finding(resource_type, resource_name, file_path, line)]
        return []


class RDSMissingBackupRetention(Rule):
    id = "IACG-RDS-003"
    severity = Severity.MEDIUM
    title = "RDS backup retention is disabled or too short"
    description = "backup_retention_period is 0 or missing; automated backups are effectively off."
    remediation = "Set backup_retention_period to at least 7 (days)."
    references = ["https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_WorkingWithAutomatedBackups.html"]
    applies_to = ("aws_db_instance",)

    def check(self, resource_type, resource_name, config, file_path, line):
        if int(config.get("backup_retention_period", 0) or 0) < 7:
            return [self._finding(resource_type, resource_name, file_path, line)]
        return []


class RDSMissingDeletionProtection(Rule):
    id = "IACG-RDS-004"
    severity = Severity.LOW
    title = "RDS deletion protection is disabled"
    description = "deletion_protection is false or unset; the DB can be deleted with a single API call."
    remediation = "Set deletion_protection = true for production databases."
    references = ["https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_DeleteInstance.html"]
    applies_to = ("aws_db_instance",)

    def check(self, resource_type, resource_name, config, file_path, line):
        if not bool(config.get("deletion_protection", False)):
            return [self._finding(resource_type, resource_name, file_path, line)]
        return []


RULES = [RDSPubliclyAccessible(), RDSMissingEncryption(), RDSMissingBackupRetention(),
         RDSMissingDeletionProtection()]
