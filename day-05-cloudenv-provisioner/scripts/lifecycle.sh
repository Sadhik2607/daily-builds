#!/usr/bin/env bash
set -euo pipefail

# CI is the intended caller. Never run against an organization's account.
[[ ${CLOUDENV_CONFIRMED:-} == true ]] || { echo "Explicit sandbox confirmation required." >&2; exit 2; }
[[ ${CLOUDENV_PR_NUMBER:-} =~ ^[1-9][0-9]{0,10}$ ]] || { echo "Invalid PR number." >&2; exit 2; }
[[ ${TF_VAR_owner:-} =~ ^[A-Za-z0-9][A-Za-z0-9-]{0,38}$ ]] || { echo "Invalid owner." >&2; exit 2; }
[[ ${GITHUB_REPOSITORY:-} =~ ^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$ ]] || { echo "Repository slug required." >&2; exit 2; }
case "${CLOUDENV_OPERATION:-}" in
  apply) flags=() ;;
  destroy) flags=(-destroy) ;;
  *) echo "Invalid operation." >&2; exit 2 ;;
esac

export TF_VAR_environment_id="pr-${CLOUDENV_PR_NUMBER}"
export TF_VAR_environment=dev
export TF_VAR_tags='{}'
key="cloudenv/${GITHUB_REPOSITORY}/${TF_VAR_environment_id}.tfstate"
repo_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"

# Both operations use the same stack and remote state, never an ephemeral
# runner's local state. Missing settings fail before Terraform runs.
case "${CLOUDENV_CLOUD:-}" in
  aws)
    : "${S3_STATE_BUCKET:?}" "${TF_VAR_account_id:?}" "${TF_VAR_region:?}" "${TF_VAR_subnet_id:?}"
    init=(-backend-config="bucket=$S3_STATE_BUCKET" -backend-config="key=$key"
          -backend-config="region=$TF_VAR_region" -backend-config="encrypt=true"
          -backend-config="use_lockfile=true")
    ;;
  azure)
    : "${AZURE_STATE_ACCOUNT:?}" "${AZURE_STATE_CONTAINER:?}" "${TF_VAR_subscription_id:?}"
    : "${ARM_CLIENT_ID:?}" "${ARM_TENANT_ID:?}" "${TF_VAR_location:?}" "${TF_VAR_ssh_public_key:?}"
    init=(-backend-config="storage_account_name=$AZURE_STATE_ACCOUNT"
          -backend-config="container_name=$AZURE_STATE_CONTAINER" -backend-config="key=$key"
          -backend-config="use_oidc=true" -backend-config="use_azuread_auth=true")
    ;;
  *) echo "Invalid cloud." >&2; exit 2 ;;
esac

scratch="$(mktemp -d)"
trap 'rm -rf -- "$scratch"' EXIT
export TF_DATA_DIR="$scratch/data"
tf=(terraform "-chdir=$repo_dir/terraform/$CLOUDENV_CLOUD")
"${tf[@]}" init -input=false -lockfile=readonly "${init[@]}"
"${tf[@]}" plan -input=false -lock-timeout=120s "${flags[@]}" -out="$scratch/change.tfplan"
"${tf[@]}" apply -input=false -lock-timeout=120s "$scratch/change.tfplan"
