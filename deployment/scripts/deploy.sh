#!/usr/bin/env bash
# Provision Terraform and deploy the Capital Flow API via Cloud Build.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ENV="${1:-dev}"
ACTION="${2:-all}"

usage() {
  echo "Usage: $0 <dev|staging|prod> [plan|apply|secrets|deploy|all|destroy]"
  exit 1
}

case "$ENV" in dev|staging|prod) ;; *) usage ;; esac

ENV_DIR="$ROOT/deployment/environments/$ENV"
TFVARS="$ENV_DIR/terraform.tfvars"

if [[ ! -f "$TFVARS" ]]; then
  echo "Missing $TFVARS — copy from terraform.tfvars.example and edit."
  exit 1
fi

tf() {
  (cd "$ENV_DIR" && terraform "$@")
}

ensure_invoker_email() {
  local placeholder='user:you@example.com'
  local current
  current="$(grep '^iap_allowed_user_email' "$TFVARS" | sed -E 's/^[^=]*=[[:space:]]*"([^"]+)".*/\1/')"
  if [[ "$current" == "$placeholder" ]]; then
    local account
    account="$(gcloud config get-value account 2>/dev/null | tr -d '[:space:]')"
    if [[ -n "$account" ]]; then
      local member="user:${account}"
      if [[ "$account" == user:* ]]; then
        member="$account"
      fi
      echo "Updating iap_allowed_user_email in terraform.tfvars -> ${member}"
      sed -i '' "s|^iap_allowed_user_email.*|iap_allowed_user_email = \"${member}\"|" "$TFVARS"
    else
      echo "Set iap_allowed_user_email in $TFVARS (e.g. user:you@gmail.com)"
      exit 1
    fi
  fi
}

load_alpha_vantage_tf_var() {
  if [[ -f "$ROOT/keys.py" ]]; then
    export TF_VAR_alpha_vantage_api_key
    TF_VAR_alpha_vantage_api_key="$(bash "$ROOT/deployment/scripts/read-alpha-vantage-key.sh")"
    echo "Loaded Alpha Vantage key from keys.py for Terraform."
  else
    echo "Warning: $ROOT/keys.py not found; secret version will not be created until keys.py exists."
  fi
}

sync_secrets() {
  bash "$ROOT/deployment/scripts/sync-secrets.sh" "$ENV"
}

case "$ACTION" in
  plan)
    ensure_invoker_email
    load_alpha_vantage_tf_var
    tf init -upgrade
    tf plan -var-file=terraform.tfvars
    ;;
  apply)
    ensure_invoker_email
    load_alpha_vantage_tf_var
    tf init -upgrade
    tf apply -var-file=terraform.tfvars
    ;;
  deploy)
    PROJECT="$(grep '^google_cloud_project' "$TFVARS" | sed -E 's/^[^=]*=[[:space:]]*"([^"]+)".*/\1/')"
    SERVICE="$(cd "$ENV_DIR" && terraform output -raw cloud_run_service_name 2>/dev/null || true)"
    CB_SA="$(cd "$ENV_DIR" && terraform output -raw cloud_build_sa_resource_name 2>/dev/null || true)"
    if [[ -z "$PROJECT" || -z "$SERVICE" || -z "$CB_SA" ]]; then
      echo "Run 'apply' first to create infrastructure and outputs."
      exit 1
    fi
    gcloud builds submit "$ROOT" \
      --project="$PROJECT" \
      --config="$ROOT/deployment/cloudbuild.yaml" \
      --substitutions="_PROJECT_ID=${PROJECT},_SERVICE_NAME=${SERVICE},_APP_ENV=${ENV},_CLOUD_BUILD_SA_RESOURCE_NAME=${CB_SA}"
    ;;
  secrets)
    sync_secrets
    ;;
  all)
    "$0" "$ENV" apply
    "$0" "$ENV" deploy
    URL="$(cd "$ENV_DIR" && terraform output -raw cloud_run_service_url)"
    echo "Deployed. Smoke test: curl ${URL}/health"
    ;;
  destroy)
    tf init
    tf destroy -var-file=terraform.tfvars
    ;;
  *)
    usage
    ;;
esac
