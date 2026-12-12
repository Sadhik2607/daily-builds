# AWS/Billing EstimatedCharges is account-level, not a per-PR signal.
# Use the activated CloudEnvId cost-allocation tag for this stack's budget.
resource "aws_budgets_budget" "env_cost_threshold" {
  count        = var.alert_email != "" ? 1 : 0
  name         = "cloudenv-${local.name_prefix}-budget"
  budget_type  = "COST"
  limit_amount = tostring(var.cost_threshold_usd)
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  cost_filter {
    name   = "TagKeyValue"
    values = [format("user:CloudEnvId$%s", var.environment_id)]
  }

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 80
    threshold_type             = "PERCENTAGE"
    notification_type          = "FORECASTED"
    subscriber_email_addresses = [var.alert_email]
  }

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 100
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = [var.alert_email]
  }
}
