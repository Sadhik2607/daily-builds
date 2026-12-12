"""Preview the same narrow runtime permissions as the Terraform modules.

This models workload/operator permissions, not the separately reviewed
infrastructure-deployment role. Nothing here calls a cloud API.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from .config import EnvironmentConfig

_AZURE_ACTIONS = [
    "Microsoft.Compute/virtualMachines/read",
    "Microsoft.Compute/virtualMachines/start/action",
    "Microsoft.Compute/virtualMachines/deallocate/action",
    "Microsoft.Storage/storageAccounts/read",
    "Microsoft.Resources/subscriptions/resourceGroups/read",
]


def generate_aws_policy(
    cfg: EnvironmentConfig, bucket_arn: str = "arn:aws:s3:::example-artifacts"
) -> dict:
    """Preview exact bucket and object permissions; no provisioning privileges."""
    if not re.fullmatch(r"arn:aws(?:-[a-z]+)*:s3:::[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]", bucket_arn):
        raise ValueError("provide an exact S3 bucket ARN, not a prefix or wildcard")
    return {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "ListEnvironmentArtifacts",
                "Effect": "Allow",
                "Action": ["s3:ListBucket"],
                "Resource": bucket_arn,
            },
            {
                "Sid": "UseEnvironmentArtifacts",
                "Effect": "Allow",
                "Action": ["s3:GetObject", "s3:PutObject"],
                "Resource": f"{bucket_arn}/*",
            },
        ],
    }


def generate_azure_role_definition(
    cfg: EnvironmentConfig, subscription_id: str = "<subscription-id>"
) -> dict:
    scope = f"/subscriptions/{subscription_id}/resourceGroups/rg-{cfg.environment}-{cfg.environment_id}"
    return {
        "Name": f"CloudEnv-{cfg.environment}-{cfg.environment_id}-Operator",
        "IsCustom": True,
        "Description": "Environment-scoped VM lifecycle access, no role admin or storage keys.",
        "Actions": _AZURE_ACTIONS.copy(),
        "NotActions": [],
        "DataActions": [],
        "NotDataActions": [],
        "AssignableScopes": [scope],
    }


def write_policy_files(
    cfg: EnvironmentConfig,
    output_dir: str,
    *,
    bucket_arn: str = "arn:aws:s3:::example-artifacts",
    subscription_id: str = "<subscription-id>",
) -> tuple[str, str]:
    """Write policy previews; Terraform derives actual policy from resource IDs."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    prefix = f"{cfg.environment}-{cfg.environment_id}"
    aws_path = out / f"{prefix}-aws-policy.json"
    azure_path = out / f"{prefix}-azure-role.json"
    aws_path.write_text(json.dumps(generate_aws_policy(cfg, bucket_arn), indent=2) + "\n", encoding="utf-8")
    azure_path.write_text(
        json.dumps(generate_azure_role_definition(cfg, subscription_id), indent=2) + "\n",
        encoding="utf-8",
    )
    return str(aws_path), str(azure_path)
