# CloudEnv Provisioner

A Terraform design for disposable personal sandbox environments keyed by a GitHub pull request. AWS provisions an EC2 instance, a private artifact bucket and an instance role. Azure provisions a private-address VM, a VNet, a storage account with public network and shared-key access disabled, and an optional resource-group operator role. Both stacks use common ownership tags and opt-in budget notifications.

**Verification boundary:** the repo contains Terraform and an opt-in lifecycle runner. No AWS or Azure environment was created for this portfolio check; OIDC, IAM/RBAC enforcement, billing notifications and live teardown are not end-to-end verified. Never connect this to an employer or production account.

## Local checks (no credentials)

```bash
cd day-05-cloudenv-provisioner
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m cloudenv.cli tag --env dev --owner example --cloud aws --id pr-42
python -m cloudenv.cli iam --env dev --owner example --cloud aws --id pr-42 \
  --bucket-arn arn:aws:s3:::example-artifacts
python -m cloudenv.cli cost --env dev --owner example --cloud aws --amount 26 --threshold 25  # exits 1
for cloud in aws azure; do
  terraform -chdir="terraform/$cloud" fmt -check -recursive
  terraform -chdir="terraform/$cloud" init -backend=false -lockfile=readonly
  terraform -chdir="terraform/$cloud" validate
done
```

Local tests exercise CLI generation, exact permission scope, cost thresholds and fixture responses. The actual lifecycle script is invoked against a recording fake executable; tests check apply and destroy share a backend key, the destroy plan flag is present only for teardown, and invalid input fails before Terraform. These are tests of the workflow boundary, not live cloud evidence.

## Lifecycle and cost controls

- The root `cloudenv-ci.yml` workflow checks PRs without cloud credentials. The root `cloudenv-lifecycle.yml` is **off by default**. It never checks out a PR head under cloud credentials. An authorized maintainer can dispatch apply for an open PR and destroy for a closed/merged PR, using code from the default branch and the protected `cloudenv-sandbox` environment. PR open/close alone does not trigger billable operations.
- Both operations use `cloudenv/<repository>/pr-<number>.tfstate` in the relevant cloud's remote backend. AWS uses S3 lockfiles; Azure uses blob leases. Backend and role bootstrap are deliberately out of scope. ExpiryDate is descriptive metadata only; do not rely on it to shut anything down. Run destroy after the PR closes, and separately verify inventory and billing. State/lock infrastructure persists independently.
- EC2 has no inbound security-group rules or public IP, requires IMDSv2, and uses encrypted root storage. Its role can list only its own bucket and get/put objects in that bucket. Azure has no public NIC or custom inbound SSH allowance; its VNet and NSG use Azure defaults otherwise. VM access and private Azure blob connectivity are not configured by this project; add a separately reviewed path if needed. The optional Entra operator role cannot grant roles or retrieve storage keys.
- AWS Budgets filters on the `CloudEnvId` cost-allocation tag (activate it separately; use a dedicated personal sandbox so another repository cannot reuse the same tag value). The Azure Consumption budget is resource-group scoped. Setting an alert email opts into 80% forecast and 100% actual thresholds, subject to provider support and billing lag. Budgets notify; they do not cap or stop spend. Prior estimated USD values cannot be compared to non-USD Azure billing data without conversion.
- Only disposable artifacts may be stored in the AWS bucket: it is configured to delete all object versions during teardown. Do not put state or backups in it. An Azure resource group is similarly project-owned, not a place for shared resources.

## Prerequisites before any real deployment

1. Explicitly approve cloud spend in a personal account and check compute, storage, budget and state fees. Configure the `cloudenv-sandbox` environment to accept only the default branch and require reviewers. Set the repository variable `CLOUDENV_DEPLOY_ENABLED=true` **only after** putting these controls in place. Restrict AWS/Azure workload identity federation to the intended repository and environment; only this workflow should request OIDC there.
2. AWS: bootstrap a separate encrypted versioned state bucket and narrowly scoped deployment IAM role including the intended state-key prefix and its lockfiles. Set `CLOUDENV_AWS_DEPLOY_ROLE`, `CLOUDENV_AWS_ACCOUNT`, `CLOUDENV_AWS_REGION`, `CLOUDENV_AWS_SUBNET`, `CLOUDENV_S3_STATE_BUCKET`. Use a private sandbox subnet and keep the state bucket in that region. The workflow and provider each check the expected AWS account.
3. Azure: bootstrap an encrypted state account/container and grant the deployment identity scoped blob access to it. Register required providers separately. Set `CLOUDENV_AZURE_CLIENT`, `CLOUDENV_AZURE_TENANT`, `CLOUDENV_AZURE_SUBSCRIPTION`, `CLOUDENV_AZURE_LOCATION`, `CLOUDENV_AZURE_SSH_PUBLIC_KEY`, `CLOUDENV_AZURE_STATE_ACCOUNT`, `CLOUDENV_AZURE_STATE_CONTAINER`. Ensure the state account is reachable from the approved runner. Do not provide a private SSH key. A cloud administrator must review exact deployment permissions against the plan; the workload role does not grant deployment access.
4. Optionally set the protected `CLOUDENV_ALERT_EMAIL` secret for cloud-native budgets. Dispatch the workflow for one cloud and one PR. Review account, tags, firewall and plan; verify quota and resources after apply. After PR closure, manually dispatch destroy using the same PR number and check the cloud inventory/state. If a PR closes before an apply finishes, dispatch destroy only after apply has settled. No remote apply/destroy is needed to reproduce local tests.

Sources: [Terraform S3 state](https://developer.hashicorp.com/terraform/language/backend/s3), [AzureRM state](https://developer.hashicorp.com/terraform/language/backend/azurerm), [secure GitHub Actions usage](https://docs.github.com/en/actions/reference/security/secure-use).

License: MIT (as declared by this project).
