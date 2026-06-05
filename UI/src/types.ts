export type Weights = Record<string, number>;

export type SeriesPoint = { date: string; value: number };

export type ModelMetrics = {
  mape: number | null;
  mse: number | null;
  n: number;
};

export type TickerForecast = {
  horizon_weeks: number;
  forecast_start: string | null;
  context_years?: number;
  mode?: "current" | "future";
  historical: SeriesPoint[];
  actual_forward: SeriesPoint[];
  timesfm: SeriesPoint[];
  nexus_no_context: SeriesPoint[];
  nexus_with_context: SeriesPoint[];
  metrics: {
    timesfm: ModelMetrics;
    nexus_no_context: ModelMetrics;
    nexus_with_context: ModelMetrics;
  };
  timesfm_source?: string;
  timesfm_warning?: string | null;
};

export type TickerForecastBundle = {
  current: TickerForecast;
  future: TickerForecast;
};

export type ForecastViewMode = "current" | "future";

export type DashboardData = {
  title: string;
  last_updated: string;
  horizon_weeks: number;
  future_forecast_start: string;
  tickers: string[];
  current_allocation: Weights;
  recommended_allocation: Weights;
  recommended_allocation_current: Weights;
  recommended_allocation_future: Weights;
  outlook: {
    expected_cagr_pct: number | null;
    expected_risk_sharpe: number | null;
    max_drawdown_pct: number | null;
    forecast_start: string | null;
    historical_curve: SeriesPoint[];
    forecast_curve: SeriesPoint[];
  };
  forecasts: Record<string, TickerForecastBundle>;
  explanation: {
    markdown: string;
    sentiments: Record<
      string,
      { month: string; net_sentiment: string; article_count: number }[]
    >;
  };
  backtesting: {
    optimized: {
      weights: Weights;
      sharpe: number;
      max_drawdown_pct: number;
      cagr_pct: number;
      final_value: number;
    };
    equal_weight: {
      weights: Weights;
      sharpe: number;
      max_drawdown_pct: number;
      cagr_pct: number;
      final_value: number;
    };
    equity_curve: { date: string; portfolio_value: number }[];
  };
};

export type ChartRow = {
  date: string;
  historical?: number;
  actual_forward?: number;
  timesfm?: number;
  nexus_no_context?: number;
  nexus_with_context?: number;
  forecast?: number;
};

type ChartValueKey = Exclude<keyof ChartRow, "date">;

export function buildForecastChartRows(
  historical: SeriesPoint[],
  forecastStart: string | null,
  series: Record<string, SeriesPoint[]>,
): ChartRow[] {
  const byDate = new Map<string, ChartRow>();

  const put = (date: string, key: ChartValueKey, value: number) => {
    const row = byDate.get(date) ?? { date };
    row[key] = value;
    byDate.set(date, row);
  };

  historical.forEach((p) => put(p.date, "historical", p.value));
  Object.entries(series).forEach(([key, points]) => {
    const field = key as ChartValueKey;
    points.forEach((p) => put(p.date, field, p.value));
  });

  const lastHistorical = historical.at(-1);
  const bridgeDate = forecastStart ?? lastHistorical?.date;
  const bridgeValue = forecastStart
    ? (byDate.get(forecastStart)?.historical ?? lastHistorical?.value)
    : lastHistorical?.value;

  if (bridgeDate && bridgeValue != null) {
    put(bridgeDate, "timesfm", bridgeValue);
    put(bridgeDate, "nexus_no_context", bridgeValue);
    put(bridgeDate, "nexus_with_context", bridgeValue);
    put(bridgeDate, "actual_forward", bridgeValue);
  }

  return [...byDate.values()].sort((a, b) => a.date.localeCompare(b.date));
}

export function buildPortfolioChartRows(
  historical: SeriesPoint[],
  forecast: SeriesPoint[],
  forecastStart: string | null,
): ChartRow[] {
  const byDate = new Map<string, ChartRow>();
  historical.forEach((p) => {
    byDate.set(p.date, { date: p.date, historical: p.value });
  });
  forecast.forEach((p) => {
    const row = byDate.get(p.date) ?? { date: p.date };
    row.forecast = p.value;
    byDate.set(p.date, row);
  });
  if (forecastStart) {
    const anchor = byDate.get(forecastStart);
    const bridge = anchor?.historical ?? historical.at(-1)?.value;
    if (bridge != null) {
      const row = byDate.get(forecastStart) ?? { date: forecastStart };
      row.forecast = bridge;
      byDate.set(forecastStart, row);
    }
  }
  return [...byDate.values()].sort((a, b) => a.date.localeCompare(b.date));
}
