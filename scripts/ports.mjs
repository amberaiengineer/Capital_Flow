/** Shared port cleanup for Capital Flow dev servers. */

import { execSync } from "node:child_process";

export const API_PORT = 8080;
export const UI_PORT = 5173;
export const CONTROL_PORT = 8099;
export const CLOUD_RUN_PROXY_PORT = 8787;

/** Vite may hop ports if strictPort was off — clean stale instances. */
export const STALE_UI_PORTS = Array.from({ length: 16 }, (_, i) => 5173 + i);

export const DEV_PORTS = [API_PORT, CONTROL_PORT, CLOUD_RUN_PROXY_PORT, ...STALE_UI_PORTS];

export function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export function portsInUse(port) {
  try {
    return execSync(`lsof -ti tcp:${port}`, { encoding: "utf8" })
      .trim()
      .split("\n")
      .filter(Boolean)
      .map((pid) => Number(pid));
  } catch {
    return [];
  }
}

function killPortShell(port, signal = 9) {
  try {
    execSync(`lsof -ti tcp:${port} | xargs kill -${signal} 2>/dev/null`, {
      shell: "/bin/bash",
      stdio: "ignore",
    });
  } catch {
    /* nothing to kill */
  }
}

function pkillPatterns() {
  const patterns = [
    "uvicorn src.api.routes:app",
    "UI/node_modules/.bin/vite",
    "UI/node_modules/vite/bin/vite",
    "cloud-run-proxy.mjs",
  ];
  for (const pattern of patterns) {
    try {
      execSync(`pkill -f "${pattern}" 2>/dev/null || true`, {
        shell: "/bin/bash",
        stdio: "ignore",
      });
    } catch {
      /* ignore */
    }
  }
}

export function collectDevPids() {
  const pids = new Set();
  for (const port of DEV_PORTS) {
    for (const pid of portsInUse(port)) {
      pids.add(pid);
    }
  }
  return pids;
}

export async function killDevPorts(log = () => {}) {
  pkillPatterns();

  let stopped = 0;
  const seen = new Set();

  // Pass 1: graceful
  for (const port of DEV_PORTS) {
    killPortShell(port, 15);
  }
  await sleep(700);

  // Pass 2–4: force + retry (uvicorn --reload can respawn briefly)
  for (let attempt = 0; attempt < 4; attempt += 1) {
    const before = collectDevPids();
    if (before.size === 0) {
      break;
    }

    for (const port of DEV_PORTS) {
      killPortShell(port, 9);
    }

    await sleep(400);

    const after = collectDevPids();
    for (const pid of before) {
      if (!after.has(pid) && !seen.has(pid)) {
        seen.add(pid);
        log(`Stopped PID ${pid}`);
        stopped += 1;
      }
    }
  }

  const remaining = collectDevPids();
  for (const pid of remaining) {
    if (!seen.has(pid)) {
      log(`Stopped PID ${pid}`);
      stopped += 1;
    }
  }

  await sleep(200);
  return stopped;
}

export function assertPortFree(port, label) {
  const pids = portsInUse(port);
  if (pids.length > 0) {
    throw new Error(
      `${label} port ${port} is still in use (PIDs: ${pids.join(", ")}). Run: npm run stop`,
    );
  }
}
