import type { DashboardData } from "../types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "";

export async function fetchDashboard(): Promise<DashboardData> {
  const res = await fetch(`${API_BASE}/api/dashboard`);
  if (!res.ok) {
    throw new Error(`Dashboard request failed (${res.status})`);
  }
  return res.json() as Promise<DashboardData>;
}

export async function runPipeline(options?: { runForecast?: boolean }): Promise<DashboardData> {
  const params = new URLSearchParams();
  if (options?.runForecast) {
    params.set("run_forecast", "true");
  }
  const query = params.toString();
  const url = `${API_BASE}/api/pipeline/run${query ? `?${query}` : ""}`;
  const res = await fetch(url, { method: "POST" });
  if (!res.ok) {
    throw new Error(`Pipeline run failed (${res.status})`);
  }
  const body = (await res.json()) as { dashboard: DashboardData };
  return body.dashboard;
}
