#!/usr/bin/env bash
# Source Terraform outputs as shell env vars (data buckets, Cloud Run URL, etc.).
# Usage: source deployment/scripts/export-gcp-env.sh dev
set -euo pipefail

ENV="${1:-dev}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ENV_DIR="$ROOT/deployment/environments/$ENV"

if [[ ! -d "$ENV_DIR" ]]; then
  echo "Unknown environment: $ENV" >&2
  return 1 2>/dev/null || exit 1
fi

_export() {
  local name="$1"
  local value
  value="$(cd "$ENV_DIR" && terraform output -raw "$name" 2>/dev/null || true)"
  if [[ -n "$value" ]]; then
    export "$name=$value"
  fi
}

TFVARS="$ENV_DIR/terraform.tfvars"
if [[ -f "$TFVARS" ]]; then
  google_cloud_project="$(grep '^google_cloud_project' "$TFVARS" | sed -E 's/^[^=]*=[[:space:]]*"([^"]+)".*/\1/')"
  export google_cloud_project
fi

_export cloud_run_service_url
_export data_bucket_name
_export artifact_bucket_name
_export cloud_run_service_name
_export alpha_vantage_secret_id
_export pubsub_topic
_export bigquery_dataset_id

# Aliases used by app / gsutil docs
if [[ -n "${data_bucket_name:-}" ]]; then
  export DATA_BUCKET="$data_bucket_name"
  export GCS_DATA_BUCKET="$data_bucket_name"
fi
if [[ -n "${artifact_bucket_name:-}" ]]; then
  export ARTIFACT_BUCKET="$artifact_bucket_name"
  export GCS_ARTIFACT_BUCKET="$artifact_bucket_name"
fi
if [[ -n "${cloud_run_service_url:-}" ]]; then
  export CLOUD_RUN_URL="$cloud_run_service_url"
  export VITE_API_BASE="$cloud_run_service_url"
fi
export APP_ENV="$ENV"
export GOOGLE_CLOUD_PROJECT="${google_cloud_project:-investment-498012}"

echo "GCP env ($ENV):" >&2
echo "  CLOUD_RUN_URL=${cloud_run_service_url:-<run terraform apply>}" >&2
echo "  DATA_BUCKET=${data_bucket_name:-}" >&2
echo "  ARTIFACT_BUCKET=${artifact_bucket_name:-}" >&2
