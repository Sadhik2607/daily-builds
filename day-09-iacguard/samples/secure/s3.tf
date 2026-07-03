# Hardened reference configuration - should produce zero IaCGuard findings.

resource "aws_s3_bucket" "hardened_bucket" {
  bucket = "acme-hardened-bucket-demo"
  acl    = "private"

  versioning {
    enabled = true
  }

  server_side_encryption_configuration {
    rule {
      apply_server_side_encryption_by_default {
        sse_algorithm = "aws:kms"
      }
    }
  }

  logging {
    target_bucket = "acme-access-logs-demo"
    target_prefix = "hardened-bucket/"
  }

  tags = {
    Environment = "production"
    Owner       = "platform-team"
    Project     = "iacguard-demo"
  }
}
