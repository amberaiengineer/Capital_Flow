import { useMemo } from "react";
import {
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { buildPortfolioChartRows } from "../types";
import { CHART_PROPS } from "./chartConstants";

type PortfolioOutlookProps = {
  horizonWeeks: number;
  cagr: number | null;
  sharpe: number | null;
  maxDrawdown: number | null;
  forecastStart: string | null;
  historicalCurve: { date: string; value: number }[];
  forecastCurve: { date: string; value: number }[];
};

export function PortfolioOutlook({
  horizonWeeks,
  cagr,
  sharpe,
  maxDrawdown,
  forecastStart,
  historicalCurve,
  forecastCurve,
}: PortfolioOutlookProps) {
  const data = useMemo(
    () => buildPortfolioChartRows(historicalCurve, forecastCurve, forecastStart),
    [historicalCurve, forecastCurve, forecastStart],
  );

  return (
    <section className="panel">
      <h2>Portfolio Outlook</h2>
      <div className="metric-row">
        <div className="metric">
          <span>Expected CAGR</span>
          <strong>{cagr != null ? `${cagr}%` : "—"}</strong>
        </div>
        <div className="metric">
          <span>Expected Risk (Sharpe)</span>
          <strong>{sharpe ?? "—"}</strong>
        </div>
        <div className="metric">
          <span>Max Drawdown</span>
          <strong>{maxDrawdown != null ? `${maxDrawdown}%` : "—"}</strong>
        </div>
      </div>
      <div className="chart-wrap">
        <p className="chart-label">
          Historical prices → {horizonWeeks}-week forecast (weight-averaged TimesFM)
        </p>
        {data.length > 0 ? (
          <ResponsiveContainer width="100%" height={260}>
            <LineChart data={data}>
              <XAxis dataKey="date" tick={{ fontSize: 11 }} interval="preserveStartEnd" />
              <YAxis tick={{ fontSize: 11 }} domain={["auto", "auto"]} />
              <Tooltip />
              {forecastStart ? (
                <ReferenceLine x={forecastStart} stroke="#94a3b8" strokeDasharray="4 4" />
              ) : null}
              <Line
                type="monotone"
                dataKey="historical"
                stroke="#111827"
                strokeWidth={2}
                connectNulls={false}
                name="Historical"
                {...CHART_PROPS}
              />
              <Line
                type="monotone"
                dataKey="forecast"
                stroke="#22c55e"
                strokeWidth={2}
                connectNulls={false}
                name="Forecast"
                {...CHART_PROPS}
              />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <p className="empty">Run pipeline or refresh simulation CSVs for forecast curve.</p>
        )}
      </div>
    </section>
  );
}
