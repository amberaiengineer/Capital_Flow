# Capital Flow

Modular pipeline: **Data → Optimize → Evaluate → (optional) Forecast → Explain**

Default universe: **AAPL, META, GOOGL, NVDA, MSFT**

Forecast horizon: **13 weeks** (~65 trading days)

Full project overview: **[ABOUT.md](ABOUT.md)**

## Agentic Architecture

<p align="center">
  <img src="./presentation/pipeline_flow.png" alt="Pipeline flow" width="472" />
</p>


## Demo

<p align="center">
  <a href="https://github.com/amberaiengineer/Capital_Flow/raw/main/presentation/Capital_Flow_Demo.mov">
    <strong>▶ Watch demo video</strong>
  </a>
</p>

<!-- Plays in local Markdown preview (Cursor/VS Code); GitHub README links above instead -->
<p align="center">
  <video src="./presentation/Capital_Flow_Demo.mov" width="472" controls>
    Your browser does not support the video tag.
  </video>
</p>


## Layout

```
.
├── deployment/     # Docker, Cloud Build, Terraform
├── UI/             # React dashboard (Vite)
└── src/
    ├── agents/
    ├── api/        # FastAPI + dashboard endpoints
    ├── cli/        # run, bootstrap, compare
    ├── storage/    # data, simulations, output (runtime)
    └── …
```

## Setup

Requires [uv](https://docs.astral.sh/uv/) (install: `brew install uv`). All dependencies live in `pyproject.toml`.

From the project root (`Capital_Flow/`):

```bash
# Core + dev tools (pytest, ruff)
uv sync

# Everything including TimesFM + PDF extras
uv sync --all-extras

# Bootstrap data
uv run python -m src.cli.bootstrap
uv run python -m src.cli.ingest_news   # needs Alpha Vantage key in keys.py or .env
```

`uv` creates `.venv` automatically (Python 3.11 per `.python-version`).

Alpha Vantage free tier allows **25 API calls/day** (~1 ticker/monthly history per day). Re-run daily until all tickers show 24/24 months cached. Use `--export-only` to rebuild CSVs from cache without API calls.

### Dependency groups (`pyproject.toml`)

| Install command | Includes |
|-----------------|----------|
| `uv sync` | Core pipeline + dev (`pytest`, `ruff`) |
| `uv sync --extra forecast` | + `torch`, `timesfm` (TimesFM 2.5) |
| `uv sync --extra pdf` | + `reportlab` |
| `uv sync --all-extras` | All optional extras |

## Run

```bash
uv run python -m src.cli.run
uv run python -m src.cli.run --with-forecast   # needs --extra forecast (or --all-extras)
uv run python -m src.cli.compare --tickers AAPL --horizons-weeks 13
uv run pytest
```

Outputs: `src/storage/output/`

The pipeline optimizes portfolio weights from historical closes (with volatility-aware blending from engineered features), backtests them, then optionally runs TimesFM forecasts before generating the explanation report.

## Dashboard UI

```bash
cd UI && npm install   # first time only
cd ..
npm run dev            # API :8080 + UI :5173 — stops when terminal or last tab closes
```

Open [http://localhost:5173](http://localhost:5173)

To free ports manually: `npm run stop`

## CI/CD

GitHub Actions workflows in `.github/workflows/`:

- **CI** (`ci.yml`) — pytest, ruff, UI build, Docker build on every PR/push to `main`
- **Deploy** (`deploy.yml`) — Terraform plan on push; manual apply + Cloud Build deploy

See [deployment/GITHUB_CI.md](deployment/GITHUB_CI.md) for GCP secrets and deploy steps.
