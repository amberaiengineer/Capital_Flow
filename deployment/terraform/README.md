# Terraform modules

Modular IaC for Time Agents on GCP. Environment roots live in `../environments/{dev,staging,prod}/`.

## Layout

```
terraform/
├── apis/         # Enable GCP APIs
├── network/      # Optional VPC connector
├── storage/      # GCS buckets + Firestore
├── pubsub/       # Pipeline async topic
├── bigquery/     # Analytics dataset
├── secrets/      # Secret Manager shells
├── vertexai/     # Forecast endpoint placeholder
├── cloudrun/     # Artifact Registry, Cloud Run, IAM, IAP
└── monitoring/   # Uptime check on /health
```

## Quick start

```bash
cd ../environments/dev
cp terraform.tfvars.example terraform.tfvars
# edit terraform.tfvars

terraform init
terraform plan
terraform apply
```

Or from repo root:

```bash
bash deployment/scripts/deploy.sh dev plan
bash deployment/scripts/deploy.sh dev apply
bash deployment/scripts/deploy.sh dev deploy   # Cloud Build after apply
bash deployment/scripts/deploy.sh dev all      # apply + deploy
```

## After apply

1. Add Alpha Vantage key to Secret Manager:
   ```bash
   echo -n "YOUR_KEY" | gcloud secrets versions add time-agents-alpha-vantage-dev --data-file=-
   ```
2. Cloud Build updates the container image; Terraform ignores image changes on Cloud Run.

## Remote state

Uncomment the `backend "gcs"` block in `environments/*/versions.tf` and create a state bucket:

```bash
gsutil mb -l us-central1 gs://YOUR_PROJECT-time-agents-tfstate
```

## CI/CD

GitHub Actions workflow: `.github/workflows/deploy.yml`  
Requires secrets: `GCP_WORKLOAD_IDENTITY_PROVIDER`, `GCP_TERRAFORM_SA`, `GCP_CLOUD_BUILD_SA`, `TFVARS`.
