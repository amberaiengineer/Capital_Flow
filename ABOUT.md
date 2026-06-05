# About Capital Flow

**Capital Flow** is a modular investment analytics platform that ingests market data, optimizes a multi-stock portfolio, backtests performance, optionally forecasts prices with Google's TimesFM foundation model, and explains results through reports and an interactive dashboard.

**Default universe:** AAPL, META, GOOGL, NVDA, MSFT  
**Forecast horizon:** 13 weeks (~65 trading days)

---

## What it does

The system answers a practical portfolio question:

> Given five large-cap tech stocks, what weights should we hold, how would that portfolio have performed historically, what might prices do over the next quarter, and why?

It is built as a **pipeline of agents** — plain Python classes (not LLM agents) — each wrapping a focused domain step. Data flows through ingest → optimization → evaluation → optional forecasting → explanation. Results are written to disk and served to a React dashboard.

---

## Architecture

![Pipeline flow](./presentation/pipeline_flow.png)

**Execution order** (`run_pipeline`):

1. **DataAgent** — load panel, validate OHLCV, engineer features
2. **OptimizationAgent** — genetic algorithm portfolio weights
3. **EvaluationAgent** — backtest vs equal-weight benchmark
4. **ForecastAgent** *(optional)* — TimesFM 2.5 forecasts
5. **ExplainAgent** — markdown report + sentiment context

**Parallel paths:**

- **News sentiment** (Alpha Vantage) is ingested via a separate CLI and feeds the explanation layer and dashboard — not the optimizer directly.
- **Dashboard forecasts** also read pre-exported simulation CSVs (TimesFM vs Nexus baselines) for validation charts and forecast-informed weight recommendations.

See also the full agent diagram: [`presentation/agent_architecture.png`](./presentation/agent_architecture.png).

---

## Tech stack

| Layer | Technology |
|-------|------------|
| Backend | Python 3.11+, pandas, numpy |
| API | FastAPI + uvicorn |
| Forecasting | TimesFM 2.5 (optional: `torch`, `timesfm`) |
| Optimization | Genetic algorithm (Sharpe maximization, long-only constraints) |
| Data ingest | yfinance (OHLCV), Alpha Vantage (news sentiment) |
| Frontend | React 19, Vite, Recharts |
| Packaging | [uv](https://docs.astral.sh/uv/), `pyproject.toml`, `uv.lock` |
| Infra | GCP (Terraform, Cloud Run, Cloud Build, Secret Manager) |
| CI/CD | GitHub Actions (pytest, ruff, UI build, Docker build, deploy) |

---

## Repository layout

```
Capital_Flow/
├── src/
│   ├── agents/          # Thin orchestration facades
│   ├── orchestrator/    # run_pipeline() coordinator
│   ├── data/            # Ingestion, features, news scoring
│   ├── optimization/    # Genetic algorithm + constraints
│   ├── evaluation/      # Backtesting, benchmarks, metrics
│   ├── forecasting/     # TimesFM service + forecast pipeline
│   ├── reporting/       # Markdown reports, sentiment
│   ├── api/             # FastAPI routes + dashboard payload builder
│   ├── cli/             # run, bootstrap, ingest_news, compare
│   └── storage/         # Runtime data, simulations, output
├── UI/                  # React dashboard
├── deployment/          # Docker, Terraform, Cloud Build
├── presentation/        # Architecture diagrams, demo assets
└── tests/               # pytest suite
```

---

## Core pipeline detail

### DataAgent
Loads `src/storage/data/stock_panel.csv`, validates per-ticker history, and builds technical features (RSI, MACD, rolling volatility).

### OptimizationAgent
Runs a genetic algorithm to maximize Sharpe ratio under long-only constraints (max 40% per name). Blends GA weights with inverse-volatility weights from engineered features.

### EvaluationAgent
Walk-forward backtest over 5 years. Compares optimized weights to an equal-weight benchmark. Outputs Sharpe, CAGR, max drawdown, and an equity curve.

### ForecastAgent *(optional)*
Uses **TimesFM 2.5** (`google/timesfm-2.5-200m-pytorch`) to produce 65-day point forecasts per ticker. Requires `uv sync --extra forecast`.

### ExplainAgent
Merges backtest metrics, optional forecasts, and monthly news sentiment into `src/storage/output/investment_report.md`.

---

## Dashboard

Single-page React app started via `npm run dev` (API :8080 + UI :5173):

- Current vs recommended allocations (including forecast-informed weights)
- Portfolio outlook and per-ticker forecast charts (validation + future modes)
- Backtest metrics and equity curve
- AI explanation panel with sentiment snapshots

---

## Data & outputs

| Path | Purpose |
|------|---------|
| `src/storage/data/stock_panel.csv` | OHLCV panel (yfinance bootstrap) |
| `src/storage/data/news/{TICKER}/` | Monthly sentiment CSVs/JSON |
| `src/storage/simulations/` | Exported forecast CSVs for chart comparison |
| `src/storage/output/` | `pipeline_summary.json`, reports, dashboard cache |

---

## Deployment

Production targets **Google Cloud Run** via Terraform and Cloud Build. Secrets (e.g. Alpha Vantage API key) are stored in GCP Secret Manager. The API is containerized; the dashboard is primarily a local dev tool.

See [deployment/GITHUB_CI.md](deployment/GITHUB_CI.md) for CI/CD and GCP setup.

---

## Design principles

- **File-based persistence** — No database required for the MVP; artifacts are CSV/JSON on disk.
- **Optional heavy dependencies** — TimesFM/torch are extras; the core pipeline runs without them.
- **Validation gates** — Pipeline aborts if panel data fails quality checks.
- **Reproducible environments** — `uv` + lockfile; CI installs core + dev deps only (no TimesFM in CI).

---

## One-line summary

*Capital Flow is a Python + React portfolio analytics pipeline that optimizes and backtests a 5-ticker tech basket, optionally forecasts with TimesFM, explains results with sentiment-aware reports, and visualizes everything in a dashboard — deployable to GCP via Terraform and GitHub Actions.*
