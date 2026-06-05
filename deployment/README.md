# Capital Flow — GCP Deployment

Deploy the FastAPI pipeline and dashboard API to **Cloud Run** on GCP.

**Architecture:** [GUIDE.md](./GUIDE.md)  
**Terraform modules:** [terraform/README.md](./terraform/README.md)

---

## Layout

```
deployment/
├── GUIDE.md
├── Dockerfile
├── cloudbuild.yaml
├── scripts/deploy.sh
├── terraform/           # modules (apis, storage, cloudrun, …)
└── environments/
    ├── dev/
    ├── staging/
    └── prod/
```

---

## Prerequisites

```bash
gcloud auth login
gcloud auth application-default login
# terraform >= 1.5
```

---

## Deploy (recommended)

```bash
cd Capital_Flow
cp deployment/environments/dev/terraform.tfvars.example deployment/environments/dev/terraform.tfvars
# edit terraform.tfvars

bash deployment/scripts/deploy.sh dev all
```

Ensure `keys.py` has `Alpha_Vantage_API_KEY` set locally (gitignored). `deploy.sh` loads it into Terraform so the secret **version** exists before Cloud Run is created. Use `deploy.sh apply` (not raw `terraform apply` alone).

Steps: `plan` | `apply` | `secrets` | `deploy` | `all` | `destroy`

---

## Manual steps

### 1. Terraform

```bash
cd deployment/environments/dev
terraform init
terraform apply -var-file=terraform.tfvars
```

### 2. Secrets

After `apply`, `deploy.sh` syncs `Alpha_Vantage_API_KEY` from gitignored `keys.py` into Secret Manager. To sync only:

```bash
bash deployment/scripts/sync-secrets.sh dev
# or: bash deployment/scripts/deploy.sh dev secrets
```

### 3. Cloud Build

```bash
bash deployment/scripts/deploy.sh dev deploy
```

### 4. Verify

```bash
curl "$(terraform output -raw cloud_run_service_url)/health"
curl "$(terraform output -raw cloud_run_service_url)/api/dashboard" | head
```

---

## After deploy

See **[POST_DEPLOY.md](./POST_DEPLOY.md)** (UI, GCS sync, smoke tests) and **[GITHUB_CI.md](./GITHUB_CI.md)** (Actions secrets).

Quick UI against Cloud Run: `npm run dev:cloud`

## CI/CD

```
GitHub → Actions → Terraform → Cloud Build → Cloud Run → Vertex AI
```

Configure `.github/workflows/deploy.yml` secrets for workload identity, then run workflow dispatch for `staging` / `prod`.

---

## Teardown

```bash
bash deployment/scripts/deploy.sh dev destroy
```
