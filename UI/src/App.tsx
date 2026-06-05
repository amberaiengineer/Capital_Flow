import { useCallback, useEffect, useState } from "react";
import { fetchDashboard, runPipeline } from "./api/client";
import { registerDevAutoShutdown } from "./devLifecycle";
import {
  AIExplanation,
  AllocationPanel,
  BacktestingPanel,
  PortfolioOutlook,
  TickerForecastCenter,
} from "./components/Dashboard";
import type { DashboardData } from "./types";
import "./App.css";

export default function App() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [runForecast, setRunForecast] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [chartsReady, setChartsReady] = useState(false);

  const load = useCallback(async () => {
    setError(null);
    setLoading(true);
    try {
      setData(await fetchDashboard());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load dashboard");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => registerDevAutoShutdown(), []);

  useEffect(() => {
    if (!data) {
      setChartsReady(false);
      return;
    }
    const id = window.requestAnimationFrame(() => setChartsReady(true));
    return () => window.cancelAnimationFrame(id);
  }, [data]);

  const onRunPipeline = async () => {
    setRunning(true);
    setError(null);
    try {
      setData(await runPipeline({ runForecast }));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Pipeline failed");
    } finally {
      setRunning(false);
    }
  };

  if (loading && !data) {
    return <div className="app-shell loading">Loading dashboard…</div>;
  }

  if (!data) {
    return (
      <div className="app-shell error">
        <p>{error ?? "No data"}</p>
        <button type="button" onClick={() => void load()}>
          Retry
        </button>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <header className="hero panel">
        <div>
          <h1>{data.title}</h1>
          <p className="subtitle">Last updated: {data.last_updated}</p>
        </div>
        <div className="hero-actions">
          <label className="forecast-toggle">
            <input
              type="checkbox"
              checked={runForecast}
              onChange={(e) => setRunForecast(e.target.checked)}
              disabled={running}
            />
            Include TimesFM forecast
          </label>
          <button type="button" onClick={() => void load()} disabled={loading}>
            {loading ? "Refreshing…" : "Refresh"}
          </button>
          <button type="button" className="primary" onClick={() => void onRunPipeline()} disabled={running}>
            {running ? "Running…" : "Run pipeline"}
          </button>
        </div>
      </header>

      {error ? <p className="banner error-banner">{error}</p> : null}

      <div className="grid two-col">
        <AllocationPanel
          title="Current Portfolio Allocation"
          subtitle="Equal-weight baseline (today)."
          weights={data.current_allocation}
          tickers={data.tickers}
        />
        <div className="recommended-stack">
          <AllocationPanel
            title="Future Portfolio — Recommended (Current Forecast)"
            subtitle="13w validation window · 5y history + TimesFM path."
            weights={data.recommended_allocation_current}
            tickers={data.tickers}
          />
          <AllocationPanel
            title="Future Portfolio — Recommended (Future Forecast)"
            subtitle={`Forward 13w from ${data.future_forecast_start} · 5y history through cutoff.`}
            weights={data.recommended_allocation_future}
            tickers={data.tickers}
          />
        </div>
      </div>

      {chartsReady ? (
        <>
          <PortfolioOutlook
            horizonWeeks={data.horizon_weeks}
            cagr={data.outlook.expected_cagr_pct}
            sharpe={data.outlook.expected_risk_sharpe}
            maxDrawdown={data.outlook.max_drawdown_pct}
            forecastStart={data.outlook.forecast_start}
            historicalCurve={data.outlook.historical_curve}
            forecastCurve={data.outlook.forecast_curve}
          />

          <TickerForecastCenter
        tickers={data.tickers}
        forecasts={data.forecasts}
        futureForecastStart={data.future_forecast_start}
      />

          <BacktestingPanel
            optimized={data.backtesting.optimized}
            equalWeight={data.backtesting.equal_weight}
            equityCurve={data.backtesting.equity_curve}
          />
        </>
      ) : (
        <div className="panel chart-placeholder">Preparing charts…</div>
      )}

      <AIExplanation
        markdown={data.explanation.markdown}
        sentiments={data.explanation.sentiments}
        tickers={data.tickers}
      />
    </div>
  );
}
