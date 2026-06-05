import { memo, useMemo, useState } from "react";
import {
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ForecastViewMode, TickerForecast, TickerForecastBundle } from "../types";
import { buildForecastChartRows } from "../types";
import { CHART_PROPS } from "./chartConstants";

type TickerForecastCenterProps = {
  tickers: string[];
  forecasts: Record<string, TickerForecastBundle>;
  futureForecastStart: string;
};

function formatMetric(value: number | null, digits = 2): string {
  if (value == null || Number.isNaN(value)) {
    return "—";
  }
  return value.toFixed(digits);
}

function TickerMetricsTable({ forecast }: { forecast: TickerForecast }) {
  const rows = [
    { label: "TimesFM", metrics: forecast.metrics.timesfm },
    { label: "Nexus", metrics: forecast.metrics.nexus_no_context },
    { label: "Nexus + context", metrics: forecast.metrics.nexus_with_context },
  ];

  return (
    <table className="ticker-metrics">
      <thead>
        <tr>
          <th>Model</th>
          <th>MAPE</th>
          <th>MSE</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.label}>
            <td>{row.label}</td>
            <td>{row.metrics.n ? `${formatMetric(row.metrics.mape)}%` : "—"}</td>
            <td>{row.metrics.n ? formatMetric(row.metrics.mse, 4) : "—"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

const TickerDetail = memo(function TickerDetail({
  ticker,
  forecast,
  showMetrics,
}: {
  ticker: string;
  forecast: TickerForecast | undefined;
  showMetrics: boolean;
}) {
  const data = useMemo(() => {
    if (!forecast) {
      return [];
    }
    return buildForecastChartRows(forecast.historical, forecast.forecast_start, {
      actual_forward: forecast.actual_forward,
      timesfm: forecast.timesfm,
      nexus_no_context: forecast.nexus_no_context,
      nexus_with_context: forecast.nexus_with_context,
    });
  }, [forecast]);

  if (!forecast) {
    return <p className="empty">No simulation data for {ticker}.</p>;
  }

  const warning =
    forecast.mode === "future" && forecast.timesfm_warning ? (
      <p className="banner error-banner small">{forecast.timesfm_warning}</p>
    ) : null;

  return (
    <article className="ticker-detail">
      <h3>{ticker}</h3>
      {warning}
      {data.length > 0 ? (
        <ResponsiveContainer width="100%" height={280}>
          <LineChart data={data}>
            <XAxis dataKey="date" tick={{ fontSize: 11 }} interval="preserveStartEnd" />
            <YAxis tick={{ fontSize: 11 }} domain={["auto", "auto"]} width={52} />
            <Tooltip />
            {forecast.forecast_start ? (
              <ReferenceLine x={forecast.forecast_start} stroke="#94a3b8" strokeDasharray="3 3" />
            ) : null}
            <Line type="monotone" dataKey="historical" stroke="#111827" strokeWidth={2} connectNulls={false} {...CHART_PROPS} />
            <Line type="monotone" dataKey="actual_forward" stroke="#64748b" strokeWidth={1.5} strokeDasharray="4 2" connectNulls={false} {...CHART_PROPS} />
            <Line type="monotone" dataKey="timesfm" stroke="#22c55e" strokeWidth={1.5} connectNulls={false} {...CHART_PROPS} />
            <Line type="monotone" dataKey="nexus_no_context" stroke="#f59e0b" strokeWidth={1.5} connectNulls={false} {...CHART_PROPS} />
            <Line type="monotone" dataKey="nexus_with_context" stroke="#8b5cf6" strokeWidth={1.5} connectNulls={false} {...CHART_PROPS} />
          </LineChart>
        </ResponsiveContainer>
      ) : (
        <p className="empty">No chart data for {ticker}.</p>
      )}
      <div className="legend-inline">
        <span>■ history</span>
        <span>■ actual (fwd)</span>
        <span className="timesfm">■ timesfm</span>
        <span className="nexus">■ nexus</span>
        <span className="context">■ w/ context</span>
      </div>
      {showMetrics ? (
        <TickerMetricsTable forecast={forecast} />
      ) : (
        <p className="empty small">MAPE/MSE available in Current view.</p>
      )}
    </article>
  );
});

export function TickerForecastCenter({
  tickers,
  forecasts,
  futureForecastStart,
}: TickerForecastCenterProps) {
  const [viewMode, setViewMode] = useState<ForecastViewMode>("current");
  const [active, setActive] = useState(tickers[0] ?? "AAPL");
  const activeForecast = forecasts[active]?.[viewMode];

  return (
    <section className="panel">
      <div className="forecast-center-header">
        <h2>5-Ticker Forecast Center (13-week horizon)</h2>
        <div className="view-mode-bar">
          <button
            type="button"
            className={viewMode === "current" ? "view-mode active" : "view-mode"}
            onClick={() => setViewMode("current")}
          >
            Current
          </button>
          <button
            type="button"
            className={viewMode === "future" ? "view-mode active" : "view-mode"}
            onClick={() => setViewMode("future")}
          >
            Future
          </button>
        </div>
      </div>
      <p className="chart-label">
        {viewMode === "current"
          ? "Validation window — historical prices vs model forecasts (MAPE/MSE below)."
          : `Forward projection from ${futureForecastStart} (next 13 weeks), informed by 5 years of history through the cutoff.`}
      </p>
      <div className="ticker-tab-bar">
        {tickers.map((ticker) => (
          <button
            key={ticker}
            type="button"
            className={ticker === active ? "ticker-tab active" : "ticker-tab"}
            onClick={() => setActive(ticker)}
          >
            {ticker}
          </button>
        ))}
      </div>
      {viewMode === "current" ? (
        <div className="ticker-metrics-grid">
          {tickers.map((ticker) => {
            const f = forecasts[ticker]?.current;
            const tfm = f?.metrics.timesfm;
            return (
              <button
                key={ticker}
                type="button"
                className={ticker === active ? "metric-chip active" : "metric-chip"}
                onClick={() => setActive(ticker)}
              >
                <strong>{ticker}</strong>
                <span>{tfm?.n ? `MAPE ${formatMetric(tfm.mape)}%` : "—"}</span>
              </button>
            );
          })}
        </div>
      ) : null}
      <TickerDetail ticker={active} forecast={activeForecast} showMetrics={viewMode === "current"} />
    </section>
  );
}
