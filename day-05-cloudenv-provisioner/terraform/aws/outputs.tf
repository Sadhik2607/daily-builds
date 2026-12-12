output "instance_id" {
  value = aws_instance.env.id
}

output "bucket_name" {
  value = aws_s3_bucket.env_bucket.bucket
}

output "role_arn" {
  value = aws_iam_role.env_role.arn
}

output "cost_budget_name" {
  value = try(aws_budgets_budget.env_cost_threshold[0].name, null)
}
