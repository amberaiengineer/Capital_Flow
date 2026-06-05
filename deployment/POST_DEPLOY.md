# After Cloud Run deploy

Your dev API (example): `https://time-agents-api-dev-5dtcujc54q-uc.a.run.app`

Refresh with:

```bash
source deployment/scripts/export-gcp-env.sh dev
echo $CLOUD_RUN_URL
```

---

## 1. Dashboard UI → Cloud Run

Cloud Run requires an identity token. Use the local proxy (recommended):

```bash
gcloud auth login   # if needed
npm run dev:cloud
```

If Node cannot find `gcloud`, set: `export GCLOUD_BIN="$HOME/google-cloud-sdk/bin/gcloud"`

Open http://localhost:5173 — Vite proxies `/api` through `127.0.0.1:8787` with your `gcloud` token.

**Local API + UI** (no GCP):

```bash
npm run dev
```

---

## 2. Ingest / pipeline + GCS buckets

The app still reads/writes **`src/storage/`** locally. Terraform buckets are for cloud runtime and backup.

```bash
# Load bucket names
source deployment/scripts/export-gcp-env.sh dev

# Ingest news (uses keys.py / ALPHA_VANTAGE_API_KEY)
export PYTHONPATH=.
uv run python -m src.cli.ingest_news

# Optional: upload data to GCS
bash deployment/scripts/sync-data-to-gcs.sh dev

# Run pipeline locally
uv run python -m src.cli.run
```

Download from GCS:

```bash
gcloud storage cp -r "gs://${DATA_BUCKET}/data/" src/storage/data/
```

> **Note:** The Cloud Run API does not yet read panel/news from GCS automatically; sync keeps data in the project bucket for future wiring.

---

## 3. Smoke test API

```bash
TOKEN="$(gcloud auth print-identity-token)"
curl -s -H "Authorization: Bearer $TOKEN" "$CLOUD_RUN_URL/health"
curl -s -H "Authorization: Bearer $TOKEN" "$CLOUD_RUN_URL/api/dashboard" | head
```

---

## 4. GitHub Actions

See [GITHUB_CI.md](./GITHUB_CI.md) for WIF + secrets, then run **Deploy Capital Flow** workflow with `apply`.
