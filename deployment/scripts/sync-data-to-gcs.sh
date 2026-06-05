#!/usr/bin/env bash
# Upload local pipeline data (news, panel, cache) to the Terraform data bucket.
set -euo pipefail

ENV="${1:-dev}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
LOCAL_DATA="$ROOT/src/storage/data"

# shellcheck source=/dev/null
source "$ROOT/deployment/scripts/export-gcp-env.sh" "$ENV"

if [[ -z "${data_bucket_name:-}" ]]; then
  echo "Missing data_bucket_name — run terraform apply first."
  exit 1
fi

if [[ ! -d "$LOCAL_DATA" ]]; then
  echo "Nothing to sync: $LOCAL_DATA does not exist."
  exit 1
fi

echo "Syncing $LOCAL_DATA -> gs://${data_bucket_name}/data/ ..."
gcloud storage rsync -r "$LOCAL_DATA" "gs://${data_bucket_name}/data/" --project="${GOOGLE_CLOUD_PROJECT}"
echo "Done."
