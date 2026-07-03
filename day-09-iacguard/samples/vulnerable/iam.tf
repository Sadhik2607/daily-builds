# INTENTIONALLY VULNERABLE - for IaCGuard demo purposes only. Do not deploy.

resource "aws_iam_policy" "admin_everything" {
  name = "demo-admin-everything"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = "*"
        Resource = "*"
      }
    ]
  })
}

resource "aws_iam_role_policy" "app_broad_s3" {
  name = "demo-app-broad-s3"
  role = "demo-app-role"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:PutObject"]
        Resource = "*"
      }
    ]
  })
}
