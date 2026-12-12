from pathlib import Path

import pytest

from cloudenv.config import EnvironmentConfig
from cloudenv.iam_policy import generate_aws_policy, generate_azure_role_definition, write_policy_files


def _cfg(**overrides):
    base = dict(environment="dev", cloud="aws", owner="jsmith", environment_id="pr-10")
    base.update(overrides)
    return EnvironmentConfig(**base)


def test_aws_policy_grants_only_bucket_listing_and_object_read_write():
    bucket = "arn:aws:s3:::cloudenv-dev-pr-10-123456789012"
    statement_list, statement_object = generate_aws_policy(_cfg(), bucket)["Statement"]
    assert statement_list["Resource"] == bucket
    assert statement_list["Action"] == ["s3:ListBucket"]
    assert statement_object["Resource"] == f"{bucket}/*"
    assert statement_object["Action"] == ["s3:GetObject", "s3:PutObject"]


@pytest.mark.parametrize("invalid", ["*", "arn:aws:s3:::bucket-*", "arn:aws:s3:::bucket/key"])
def test_aws_policy_rejects_wildcards_and_prefixes(invalid):
    with pytest.raises(ValueError):
        generate_aws_policy(_cfg(), invalid)


def test_azure_role_is_scoped_to_the_pr_resource_group():
    role = generate_azure_role_definition(_cfg(), subscription_id="sub-123")
    assert role["AssignableScopes"] == ["/subscriptions/sub-123/resourceGroups/rg-dev-pr-10"]
    assert role["IsCustom"] is True


def test_azure_role_has_no_authorization_or_storage_key_access():
    role = generate_azure_role_definition(_cfg())
    assert all("*" not in action and "/listKeys/" not in action and "Microsoft.Authorization" not in action
               for action in role["Actions"])
    assert role["DataActions"] == []


def test_preview_files_are_unique_by_pr(tmp_path):
    first = write_policy_files(_cfg(), str(tmp_path))
    second = write_policy_files(_cfg(environment_id="pr-11"), str(tmp_path))
    assert len(set(first + second)) == 4
    assert all(Path(f).is_file() for f in first + second)
