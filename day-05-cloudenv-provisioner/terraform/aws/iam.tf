# Scope the runtime role to its own bucket. Deployment OIDC is bootstrapped
# outside this stack and is a separate, reviewed identity.
data "aws_iam_policy_document" "assume_role" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ec2.amazonaws.com"]
    }
  }
}

data "aws_iam_policy_document" "artifacts" {
  statement {
    sid       = "ListEnvironmentArtifacts"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.env_bucket.arn]
  }

  statement {
    sid       = "UseEnvironmentArtifacts"
    actions   = ["s3:GetObject", "s3:PutObject"]
    resources = ["${aws_s3_bucket.env_bucket.arn}/*"]
  }
}

resource "aws_iam_role" "env_role" {
  name               = "${local.name_prefix}-role"
  assume_role_policy = data.aws_iam_policy_document.assume_role.json
  tags               = local.common_tags
}

resource "aws_iam_role_policy" "artifacts" {
  name   = "${local.name_prefix}-artifacts"
  role   = aws_iam_role.env_role.id
  policy = data.aws_iam_policy_document.artifacts.json
}

resource "aws_iam_instance_profile" "env" {
  name = "${local.name_prefix}-profile"
  role = aws_iam_role.env_role.name
  tags = local.common_tags
}
