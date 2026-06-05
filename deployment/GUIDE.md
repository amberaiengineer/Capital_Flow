# Deployment architecture

## Terraform modules

```
deployment/terraform/
├── apis/
├── network/
├── pubsub/
├── bigquery/
├── storage/
├── cloudrun/
├── monitoring/
├── secrets/
└── vertexai/
```

## Application code (repo root)

```
src/          Agents, TimesFM, optimization, prompts, FastAPI
UI/           Vite dashboard (local dev; optional second Cloud Run service)
```

## Environments

```
deployment/environments/
├── dev/
├── staging/
└── prod/
```

Each environment has its own `terraform.tfvars` and optional GCS backend prefix.

## CI/CD

```
GitHub
   ↓
GitHub Actions          (.github/workflows/deploy.yml)
   ↓
Terraform Apply         (deployment/environments/{env}/)
   ↓
Deploy Infrastructure
   ↓
Cloud Run               (FastAPI — deployment/Dockerfile)
   ↓
Vertex AI Endpoint      (terraform/vertexai — wire model in CI)
```

## Operator entrypoints

| Command | Purpose |
|---------|---------|
| `bash deployment/scripts/deploy.sh dev plan` | Terraform plan |
| `bash deployment/scripts/deploy.sh dev apply` | Provision GCP |
| `bash deployment/scripts/deploy.sh dev deploy` | Cloud Build → Cloud Run |
| `bash deployment/scripts/deploy.sh dev all` | apply + deploy |

Cursor skill: `/deployment` → `.cursor/skills/deployment/SKILL.md`
