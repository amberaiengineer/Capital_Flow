---
name: deployment
description: >-
  Deploy Time Agents to GCP using Terraform, Cloud Build, and Cloud Run.
  Use when the user invokes /deployment, asks to deploy to GCP, change CI/CD,
  refactor deployment/, terraform, cloudbuild.yaml, Dockerfile, or Vertex AI endpoints.
disable-model-invocation: true
---

# Time Agents — GCP Deployment

Read `deployment/GUIDE.md` first. This skill implements that architecture for the **REFACTOR** root (`deployment/` + `src/` only).

## Target architecture

```
GitHub Repo → GitHub Actions → Terraform Apply → GCP infra → Cloud Run → Vertex AI Endpoint
```

**Terraform modules (target layout under `deployment/terraform/`):**

| Module | Purpose |
|--------|---------|
| `network/` | VPC, subnets, firewall |
| `pubsub/` | Async job / event bus |
| `bigquery/` | Analytics, backtest exports |
| `storage/` | Panel data, artifacts, cache |
| `cloudrun/` | FastAPI dashboard API (`src.api.routes:app`) |
| `monitoring/` | Alerts, dashboards, SLOs |
| `secrets/` | API keys (Alpha Vantage, etc.) via Secret Manager |
| `vertexai/` | Nexus / LLM endpoints |

**Environments:** `dev`, `staging`, `prod` — separate tfvars/state per env.

**Application code (lives in `src/`, not Terraform):**

- Agents, TimesFM, optimization, prompt templates

## Current vs target

Modular Terraform and per-env roots are implemented under `deployment/terraform/` and `deployment/environments/`. See [reference.md](reference.md) for module details.

## Agent workflow

Copy this checklist and track progress:

```
Deployment task:
- [ ] Confirm environment (dev | staging | prod) and GCP project
- [ ] Read GUIDE.md + touched terraform/cloudbuild files
- [ ] Keep secrets out of git (Secret Manager / CI vars)
- [ ] Terraform plan before apply
- [ ] Cloud Build deploy after infra is ready
- [ ] Smoke-test Cloud Run `/api/dashboard` (or health route)
```

### 1. Prerequisites (tell user if missing)

```bash
gcloud auth login
gcloud auth application-default login
# terraform >= 1.5, gcloud SDK installed
```

### 2. Provision infrastructure

From `REFACTOR/deployment/environments/{env}/`:

```bash
cp terraform.tfvars.example terraform.tfvars   # first time
bash ../../scripts/deploy.sh dev plan
bash ../../scripts/deploy.sh dev apply
```

Or: `terraform init && terraform apply -var-file=terraform.tfvars`

### 3. Build and deploy app

Cloud Build context is **REFACTOR root** (not `deployment/`):

```bash
gcloud builds submit . \
  --config=deployment/cloudbuild.yaml \
  --substitutions=_PROJECT_ID=PROJECT_ID,_SERVICE_NAME=SERVICE,_APP_ENV=staging,...
```

Pipeline (`deployment/cloudbuild.yaml`):

1. Docker build (`deployment/Dockerfile` → `uvicorn src.api.routes:app`)
2. Push to Artifact Registry
3. `gcloud run services update` with new image

### 4. CI/CD (GitHub Actions)

Add or update `.github/workflows/deploy.yml` to mirror GUIDE:

1. **Plan/apply Terraform** on merge to main (per env)
2. **Trigger Cloud Build** after successful apply
3. Optional: deploy Vertex AI model artifacts from `src/` forecast agents

Use workload identity / SA keys in GitHub secrets — never commit keys.

### 5. Container contract

`deployment/Dockerfile` must:

- `COPY src ./src` and root `requirements.txt`
- Expose `8080`, `PYTHONPATH=/app`
- CMD: `uvicorn src.api.routes:app --host 0.0.0.0 --port ${PORT}`

UI (`UI/`) is dev-only unless you add a static build stage or separate Cloud Run service.

### 6. Teardown

```bash
terraform destroy   # same var files as apply
```

Warn user: destroys buckets, Firestore, Cloud Run.

## Editing rules

- **Scope:** infra changes stay in `deployment/`; app logic stays in `src/`.
- **Rename genmedia defaults** (`genmedia-images`, `izumi-demos`) to Time Agents names when touching those files.
- **State:** prefer remote GCS backend for team envs; document bucket in terraform README.
- **Images:** Cloud Run `lifecycle { ignore_changes = [image] }` — Terraform bootstraps; Cloud Build owns image updates.
- **Do not** run `terraform apply` or `gcloud builds submit` without explicit user approval unless they asked to deploy.

## Additional resources

- Architecture target: `deployment/GUIDE.md`
- Operator docs: `deployment/README.md`
- Module migration map: [reference.md](reference.md)
