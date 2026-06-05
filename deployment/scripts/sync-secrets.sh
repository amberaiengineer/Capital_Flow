#!/usr/bin/env bash
# Push Alpha Vantage API key from gitignored keys.py into Secret Manager (gcloud).
# Prefer `deploy.sh apply`, which sets the secret version via Terraform before Cloud Run.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ENV="${1:-dev}"
ENV_DIR="$ROOT/deployment/environments/$ENV"
TFVARS="$ENV_DIR/terraform.tfvars"

if [[ ! -f "$TFVARS" ]]; then
  echo "Missing $TFVARS"
  exit 1
fi

PROJECT="$(grep '^google_cloud_project' "$TFVARS" | sed -E 's/^[^=]*=[[:space:]]*"([^"]+)".*/\1/')"
if [[ -z "$PROJECT" || "$PROJECT" == "YOUR_GCP_PROJECT_ID" ]]; then
  echo "Set google_cloud_project in $TFVARS"
  exit 1
fi

SECRET_ID="$(cd "$ENV_DIR" && terraform output -raw alpha_vantage_secret_id 2>/dev/null || true)"
if [[ -z "$SECRET_ID" ]]; then
  APP_ENV="$(grep '^app_env' "$TFVARS" | sed -E 's/^[^=]*=[[:space:]]*"([^"]+)".*/\1/' || echo "$ENV")"
  SECRET_ID="time-agents-alpha-vantage-${APP_ENV}"
fi

API_KEY="$(bash "$ROOT/deployment/scripts/read-alpha-vantage-key.sh")"

echo "Syncing Secret Manager secret ${SECRET_ID} (project ${PROJECT}) from keys.py ..."
printf '%s' "$API_KEY" | gcloud secrets versions add "$SECRET_ID" \
  --project="$PROJECT" \
  --data-file=-
echo "Secret version added (latest)."
