"""Rules for aws_s3_bucket resources."""
from .base import Rule, Severity


class S3PublicAcl(Rule):
    id = "IACG-S3-001"
    severity = Severity.CRITICAL
    title = "S3 bucket ACL grants public access"
    description = ("The bucket's 'acl' attribute is set to 'public-read', "
                   "'public-read-write', or a similarly permissive value, "
                   "exposing objects to anyone on the internet.")
    remediation = ("Set acl = \"private\" and use aws_s3_bucket_public_access_block "
                   "to block public ACLs/policies explicitly.")
    references = ["https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html"]
    applies_to = ("aws_s3_bucket",)

    def check(self, resource_type, resource_name, config, file_path, line):
        acl = str(config.get("acl", "")).lower()
        if acl in ("public-read", "public-read-write", "authenticated-read"):
            return [self._finding(resource_type, resource_name, file_path, line)]
        return []


class S3MissingEncryption(Rule):
    id = "IACG-S3-002"
    severity = Severity.HIGH
    title = "S3 bucket has no server-side encryption configured"
    description = ("No 'server_side_encryption_configuration' block (or "
                   "aws_s3_bucket_server_side_encryption_configuration resource) "
                   "was found for this bucket, so data at rest is unencrypted.")
    remediation = ("Add a server_side_encryption_configuration block using "
                   "AES256 or aws:kms.")
    references = ["https://docs.aws.amazon.com/AmazonS3/latest/userguide/bucket-encryption.html"]
    applies_to = ("aws_s3_bucket",)

    def check(self, resource_type, resource_name, config, file_path, line):
        if "server_side_encryption_configuration" not in config:
            return [self._finding(resource_type, resource_name, file_path, line)]
        return []


class S3MissingVersioning(Rule):
    id = "IACG-S3-003"
    severity = Severity.MEDIUM
    title = "S3 bucket versioning is not enabled"
    description = ("Versioning protects against accidental deletion/overwrite "
                   "and is required for reliable ransomware/rollback recovery.")
    remediation = "Add a versioning { enabled = true } block."
    references = ["https://docs.aws.amazon.com/AmazonS3/latest/userguide/Versioning.html"]
    applies_to = ("aws_s3_bucket",)

    def check(self, resource_type, resource_name, config, file_path, line):
        versioning = config.get("versioning")
        enabled = False
        if isinstance(versioning, list) and versioning:
            enabled = bool(versioning[0].get("enabled", False))
        elif isinstance(versioning, dict):
            enabled = bool(versioning.get("enabled", False))
        if not enabled:
            return [self._finding(resource_type, resource_name, file_path, line)]
        return []


class S3MissingLogging(Rule):
    id = "IACG-S3-004"
    severity = Severity.LOW
    title = "S3 bucket access logging is not configured"
    description = "No 'logging' block found; access logs aid incident investigation."
    remediation = "Add a logging { target_bucket = ... target_prefix = ... } block."
    references = ["https://docs.aws.amazon.com/AmazonS3/latest/userguide/ServerLogs.html"]
    applies_to = ("aws_s3_bucket",)

    def check(self, resource_type, resource_name, config, file_path, line):
        if "logging" not in config:
            return [self._finding(resource_type, resource_name, file_path, line)]
        return []


RULES = [S3PublicAcl(), S3MissingEncryption(), S3MissingVersioning(), S3MissingLogging()]
