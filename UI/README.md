# Dashboard UI

React dashboard for the Capital Flow pipeline (see wireframe below).

## Dev (recommended — auto-stops when you close the terminal or dashboard)

From the project root `Capital_Flow/` (one command for API + UI):

```bash
cd UI && npm install   # first time only
cd ..
npm run dev
```

Open http://localhost:5173

### UI against deployed Cloud Run (GCP)

From `Capital_Flow/` (after `terraform apply` + Cloud Build deploy):

```bash
npm run dev:cloud
```

Uses a local proxy that attaches your `gcloud` identity token. See `deployment/POST_DEPLOY.md`.

**Servers stop automatically when:**
- you close the terminal tab/window running `npm run dev`
- you close **all** dashboard browser tabs (2s grace period; refresh keeps them alive)

Manual stop:

```bash
npm run stop
```

### Manual two-terminal mode (ports stay open until you kill them)

Terminal 1 — API:

```bash
uv run uvicorn src.api.routes:app --reload --port 8080
```

Terminal 2 — UI:

```bash
cd UI && npm run dev
```

## Layout

```
┌─────────────────────────────────────────────────────────────┐
│ AI Portfolio Advisor                                        │
│ Last Updated: …                                             │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────┬───────────────────────────────────────┐
│ Current Portfolio   │ Future Portfolio                      │
│ Allocation          │ Recommended Allocation                │
└─────────────────────┴───────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ Portfolio Outlook                                            │
│ Expected CAGR · Sharpe · Portfolio Forecast Curve            │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ 5-Ticker Forecast Center                                     │
│ AAPL · NVDA · GOOGL · META · MSFT                            │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ AI Explanation · Sentiment                                   │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ Backtesting & Validation                                     │
└─────────────────────────────────────────────────────────────┘
```

Data source: `GET /api/dashboard` reads `src/storage/output/` and simulation CSVs.
