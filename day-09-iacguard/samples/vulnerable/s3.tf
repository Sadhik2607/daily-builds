# INTENTIONALLY VULNERABLE - for IaCGuard demo purposes only. Do not deploy.

resource "aws_s3_bucket" "public_reports" {
  bucket = "acme-public-reports-demo"
  acl    = "public-read"
}

resource "aws_s3_bucket" "customer_uploads" {
  bucket = "acme-customer-uploads-demo"
  acl    = "private"
  # no server_side_encryption_configuration -> IACG-S3-002
  # no versioning block                     -> IACG-S3-003
  # no logging block                        -> IACG-S3-004
}
