import { useMemo } from "react";
import {
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { DashboardData } from "../types";
import { CHART_PROPS } from "./chartConstants";

type BacktestingPanelProps = {
  optimized: DashboardData["backtesting"]["optimized"];
  equalWeight: DashboardData["backtesting"]["equal_weight"];
  equityCurve: { date: string; portfolio_value: number }[];
};

export function BacktestingPanel({ optimized, equalWeight, equityCurve }: BacktestingPanelProps) {
  const sampled = useMemo(
    () =>
      equityCurve.length > 120
        ? equityCurve.filter((_, i) => i % Math.ceil(equityCurve.length / 120) === 0)
        : equityCurve,
    [equityCurve],
  );

  return (
    <section className="panel">
      <h2>Backtesting &amp; Validation</h2>
      <table className="bench-table">
        <thead>
          <tr>
            <th>Strategy</th>
            <th>Final $100</th>
            <th>Sharpe</th>
            <th>CAGR</th>
            <th>Max DD</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Optimized</td>
            <td>${optimized.final_value}</td>
            <td>{optimized.sharpe}</td>
            <td>{optimized.cagr_pct}%</td>
            <td>{optimized.max_drawdown_pct}%</td>
          </tr>
          <tr>
            <td>Equal weight</td>
            <td>${equalWeight.final_value}</td>
            <td>{equalWeight.sharpe}</td>
            <td>{equalWeight.cagr_pct}%</td>
            <td>{equalWeight.max_drawdown_pct}%</td>
          </tr>
        </tbody>
      </table>
      <div className="chart-wrap">
        <p className="chart-label">5-year equity curve (optimized weights)</p>
        {sampled.length > 0 ? (
          <ResponsiveContainer width="100%" height={260}>
            <LineChart data={sampled}>
              <XAxis dataKey="date" tick={{ fontSize: 11 }} interval="preserveStartEnd" />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Line
                type="monotone"
                dataKey="portfolio_value"
                stroke="#6366f1"
                strokeWidth={2}
                {...CHART_PROPS}
              />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <p className="empty">No equity curve available.</p>
        )}
      </div>
    </section>
  );
}
