"""Rule registry for IaCGuard."""
from . import aws_s3, aws_sg, aws_iam, aws_rds, aws_ebs, azure, general

ALL_RULES = (
    aws_s3.RULES + aws_sg.RULES + aws_iam.RULES + aws_rds.RULES
    + aws_ebs.RULES + azure.RULES + general.RULES
)


def rules_for_resource_type(resource_type: str):
    matched = []
    for rule in ALL_RULES:
        if "*" in rule.applies_to or resource_type in rule.applies_to:
            matched.append(rule)
    return matched
