resource "aws_s3_bucket" "env_bucket" {
  bucket = "cloudenv-${local.name_prefix}-${var.account_id}"
  # This bucket is dedicated to disposable build artifacts. Never add backups or state.
  force_destroy = true
  tags          = local.common_tags
}

resource "aws_s3_bucket_public_access_block" "env_bucket" {
  bucket                  = aws_s3_bucket.env_bucket.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "env_bucket" {
  bucket = aws_s3_bucket.env_bucket.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_versioning" "env_bucket" {
  bucket = aws_s3_bucket.env_bucket.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "env_bucket" {
  bucket     = aws_s3_bucket.env_bucket.id
  depends_on = [aws_s3_bucket_versioning.env_bucket]

  rule {
    id     = "expire-noncurrent-versions"
    status = "Enabled"

    filter {}

    noncurrent_version_expiration {
      noncurrent_days = 7
    }
  }
}
