# GitHub Actions CI/CD

Two workflows:

| Workflow | File | When it runs |
|----------|------|--------------|
| **CI** | [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) | Every push/PR to `main` |
| **Deploy** | [`.github/workflows/deploy.yml`](../.github/workflows/deploy.yml) | Push to `main` (plan only) + manual deploy |

## CI (`ci.yml`)

Runs on every pull request and push to `main`:

1. **Python** — `uv sync`, `ruff check`, `pytest`
2. **UI** — `npm ci`, `npm run build`
3. **Docker** — builds `deployment/Dockerfile` to verify the API image

No secrets required. Uses `uv.lock` for reproducible installs (core + dev only; TimesFM extras are not installed in CI).

## Deploy (`deploy.yml`)

### Push to `main`

Terraform **plan only** (no apply, no container deploy). Triggers when `src/`, `deployment/`, `pyproject.toml`, or `uv.lock` change.

### Manual deploy

**Actions → Deploy Capital Flow → Run workflow**

- Environment: `dev` | `staging` | `prod`
- Action: `apply` → Terraform apply + Cloud Build container deploy
- Action: `plan` → Terraform plan only

## GCP prerequisites

In your target GCP project:

1. Enable APIs (Terraform `module.apis` does this on first apply).
2. Create a **Workload Identity Pool** + provider for GitHub Actions.
3. Create service accounts:
   - **Terraform SA** — roles to manage project resources (or narrower custom role).
   - **Cloud Build SA** — `run.admin`, `artifactregistry.writer`, `iam.serviceAccountUser`, etc.

Bind WIF to both SAs (`roles/iam.workloadIdentityUser` on the SA for your repo).

Official guide: [Google Cloud GitHub Actions auth](https://github.com/google-github-actions/auth#setting-up-workload-identity-federation)

## GitHub environment secrets

Repo → **Settings → Environments → dev** (create if missing) → **Environment secrets**:

| Secret | Example / notes |
|--------|------------------|
| `GCP_WORKLOAD_IDENTITY_PROVIDER` | `projects/123/locations/global/workloadIdentityPools/github/providers/oidc` |
| `GCP_TERRAFORM_SA` | `terraform-ci@PROJECT.iam.gserviceaccount.com` |
| `GCP_CLOUD_BUILD_SA` | `capital-flow-build-dev@PROJECT.iam.gserviceaccount.com` |
| `TFVARS` | Full contents of `deployment/environments/dev/terraform.tfvars` |
| `ALPHA_VANTAGE_API_KEY` | Same value as `keys.py` (not committed) |

`TFVARS` must include at least:

```hcl
google_cloud_project   = "your-project-id"
google_cloud_location  = "us-central1"
app_env                = "dev"
iap_allowed_user_email = "user:you@example.com"
enable_iap             = false
create_storage_buckets = true
```

Repeat secrets for `staging` / `prod` environments when ready.

## Local vs CI

| Task | Local | CI / CD |
|------|-------|---------|
| Tests | `uv run pytest` | `ci.yml` on every PR |
| UI build | `cd UI && npm run build` | `ci.yml` on every PR |
| Terraform + secret version | `bash deployment/scripts/deploy.sh dev apply` | Deploy workflow + `ALPHA_VANTAGE_API_KEY` |
| Container image | `bash deployment/scripts/deploy.sh dev deploy` | Cloud Build job after manual apply |
| `keys.py` | Used by `deploy.sh` locally | Use GitHub secret instead |

## Recommended flow

1. Open PR → **CI** runs automatically
2. Merge to `main` → **CI** runs again; **Deploy** runs Terraform plan
3. When ready to release → **Actions → Deploy Capital Flow → apply** on target environment
