import {
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";
import type { Weights } from "../types";
import { COLORS } from "./chartConstants";

export function weightsToChart(weights: Weights, tickers: string[]) {
  return tickers.map((ticker, i) => ({
    name: ticker,
    value: Math.round((weights[ticker] ?? 0) * 1000) / 10,
    fill: COLORS[i % COLORS.length],
  }));
}

type AllocationPanelProps = {
  title: string;
  subtitle?: string;
  weights: Weights;
  tickers: string[];
};

export function AllocationPanel({ title, subtitle, weights, tickers }: AllocationPanelProps) {
  const data = weightsToChart(weights, tickers);

  return (
    <section className="panel allocation-panel">
      <h2>{title}</h2>
      {subtitle ? <p className="chart-label">{subtitle}</p> : null}
      <div className="allocation-body">
        <ResponsiveContainer width="100%" height={220}>
          <PieChart>
            <Pie
              data={data}
              dataKey="value"
              nameKey="name"
              innerRadius={52}
              outerRadius={88}
              paddingAngle={2}
            >
              {data.map((entry) => (
                <Cell key={entry.name} fill={entry.fill} />
              ))}
            </Pie>
            <Tooltip formatter={(v: number) => [`${v}%`, "Weight"]} />
            <Legend />
          </PieChart>
        </ResponsiveContainer>
        <ul className="weight-list">
          {data.map((row) => (
            <li key={row.name}>
              <span className="dot" style={{ background: row.fill }} />
              <span>{row.name}</span>
              <strong>{row.value}%</strong>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
