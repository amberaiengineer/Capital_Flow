#!/usr/bin/env node
/**
 * Start API + UI together. Stops both when:
 * - you press Ctrl+C
 * - the terminal window/tab closes
 * - the last dashboard browser tab closes (after a short grace period)
 */

import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import {
  API_PORT,
  CONTROL_PORT,
  UI_PORT,
  assertPortFree,
  killDevPorts,
} from "./ports.mjs";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const UI_DIR = join(ROOT, "UI");
const VITE_BIN = join(UI_DIR, "node_modules/vite/bin/vite.js");
const VENV_UVICORN = join(ROOT, ".venv", "bin", "uvicorn");
const SHUTDOWN_DELAY_MS = 2000;

const children = [];
let shutdownTimer = null;
let controlServer = null;

function log(msg) {
  console.log(`[dev] ${msg}`);
}

function killChildren() {
  for (const child of children) {
    if (child.killed || child.exitCode != null) {
      continue;
    }
    try {
      child.kill("SIGTERM");
    } catch {
      /* ignore */
    }
  }
}

function scheduleShutdown(reason) {
  if (shutdownTimer) {
    clearTimeout(shutdownTimer);
  }
  log(`${reason} — stopping servers in ${SHUTDOWN_DELAY_MS / 1000}s (open dashboard again to cancel)`);
  shutdownTimer = setTimeout(() => {
    log("Shutting down.");
    cleanupAndExit(0);
  }, SHUTDOWN_DELAY_MS);
}

function cancelShutdown() {
  if (shutdownTimer) {
    clearTimeout(shutdownTimer);
    shutdownTimer = null;
    log("Shutdown cancelled (dashboard still open).");
  }
}

function cleanupAndExit(code = 0) {
  killChildren();
  if (controlServer) {
    controlServer.close();
  }
  killDevPorts();
  process.exit(code);
}

function spawnProc(name, command, args, options = {}) {
  const child = spawn(command, args, {
    cwd: ROOT,
    stdio: "inherit",
    env: { ...process.env, ...options.env },
    ...options,
  });
  child.on("exit", (code, signal) => {
    if (signal !== "SIGTERM" && code !== 0 && code !== null) {
      log(`${name} exited (${code ?? signal})`);
    }
    cleanupAndExit(code ?? 0);
  });
  children.push(child);
  return child;
}

function startControlServer() {
  controlServer = createServer((req, res) => {
    if (req.method === "POST" && req.url === "/ping") {
      cancelShutdown();
      res.writeHead(204);
      res.end();
      return;
    }
    if (req.method === "POST" && req.url === "/shutdown") {
      scheduleShutdown("Last browser tab closed");
      res.writeHead(204);
      res.end();
      return;
    }
    res.writeHead(404);
    res.end();
  });

  controlServer.listen(CONTROL_PORT, "127.0.0.1", () => {
    log(`Auto-shutdown control on http://127.0.0.1:${CONTROL_PORT}`);
  });

  return controlServer;
}

async function main() {
  if (!existsSync(VENV_UVICORN)) {
    console.error("Missing .venv. Run: uv sync --all-extras");
    process.exit(1);
  }

  log("Clearing stale dev servers…");
  const stopped = await killDevPorts((msg) => log(msg.replace(/^Force stopped /, "Freed ")));
  if (stopped > 0) {
    log(`Cleaned up ${stopped} stale process(es).`);
  }

  try {
    assertPortFree(API_PORT, "API");
    assertPortFree(UI_PORT, "UI");
    assertPortFree(CONTROL_PORT, "Control");
  } catch (err) {
    console.error(String(err.message));
    process.exit(1);
  }

  log(`Starting API on :${API_PORT} and UI on :${UI_PORT}`);
  log("Close this terminal OR close all dashboard tabs to stop servers.");

  startControlServer();

  spawnProc(
    "api",
    VENV_UVICORN,
    ["src.api.routes:app", "--reload", "--port", String(API_PORT)],
    { env: { PYTHONPATH: ROOT } },
  );

  if (!existsSync(VITE_BIN)) {
    console.error("Missing Vite. Run: cd UI && npm install");
    process.exit(1);
  }
  spawnProc("ui", process.execPath, [VITE_BIN], { cwd: UI_DIR });

  process.on("SIGINT", () => cleanupAndExit(0));
  process.on("SIGTERM", () => cleanupAndExit(0));
  process.on("SIGHUP", () => cleanupAndExit(0));
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
