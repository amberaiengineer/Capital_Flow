# Deployment reference

## Module map

| Module | Path | Resources |
|--------|------|-----------|
| apis | `terraform/apis/` | GCP API enablement |
| network | `terraform/network/` | Optional VPC access connector |
| storage | `terraform/storage/` | GCS data/artifact buckets, Firestore |
| pubsub | `terraform/pubsub/` | Pipeline topic + worker subscription |
| bigquery | `terraform/bigquery/` | `time_agents_{env}` dataset, metrics table |
| secrets | `terraform/secrets/` | `time-agents-alpha-vantage-{env}` secret shell |
| vertexai | `terraform/vertexai/` | Forecast endpoint placeholder |
| cloudrun | `terraform/cloudrun/` | SAs, Artifact Registry, Cloud Run, IAP |
| monitoring | `terraform/monitoring/` | Uptime check on `/health` |

## Environment roots

| Env | Path | Backend prefix (optional) |
|-----|------|---------------------------|
| dev | `environments/dev/` | `dev` |
| staging | `environments/staging/` | `staging` |
| prod | `environments/prod/` | `prod` |

## Cloud Build substitutions

| Variable | Default |
|----------|---------|
| `_APP_ENV` | `dev` |
| `_LOCATION` | `us-central1` |
| `_ARTIFACT_REGISTRY_REPO` | `time-agents-images` |
| `_IMAGE_NAME` | `time-agents-api` |
| `_PROJECT_ID` | from tf output / tfvars |
| `_SERVICE_NAME` | `time-agents-api-{env}` |
| `_CLOUD_BUILD_SA_RESOURCE_NAME` | from tf output |

## GitHub Actions secrets

| Secret | Purpose |
|--------|---------|
| `GCP_WORKLOAD_IDENTITY_PROVIDER` | WIF provider for Terraform |
| `GCP_TERRAFORM_SA` | SA email for terraform apply |
| `GCP_CLOUD_BUILD_SA` | SA for `gcloud builds submit` |
| `TFVARS` | Full contents of `terraform.tfvars` per environment |

## Runtime

- Container: `deployment/Dockerfile` → `uvicorn src.api.routes:app`
- Health: `GET /health`
- Dashboard API: `GET /api/dashboard`
- Local UI: `UI/` on `:5173` (not deployed by default)
