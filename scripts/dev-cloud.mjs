#!/usr/bin/env node
/** UI dev server + Cloud Run proxy (no local uvicorn). */
import { spawn, execSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import {
  CLOUD_RUN_PROXY_PORT,
  assertPortFree,
  killDevPorts,
} from "./ports.mjs";
import { gcloudIdentityToken, resolveGcloudBin } from "./resolve-gcloud.mjs";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const UI_DIR = join(ROOT, "UI");
const VITE_BIN = join(UI_DIR, "node_modules/vite/bin/vite.js");
const PROXY = join(ROOT, "deployment/scripts/cloud-run-proxy.mjs");
const ENV = process.env.DEPLOY_ENV || "dev";
const ENV_DIR = join(ROOT, "deployment/environments", ENV);

function cloudRunUrl() {
  try {
    const url = execSync("terraform output -raw cloud_run_service_url", {
      cwd: ENV_DIR,
      encoding: "utf8",
    }).trim();
    if (url) return url;
  } catch {
    /* fall through */
  }
  throw new Error(
    "cloud_run_service_url missing — run: bash deployment/scripts/deploy.sh dev apply",
  );
}

const children = [];

function run(cmd, args, opts = {}) {
  const child = spawn(cmd, args, {
    stdio: "inherit",
    env: { ...process.env, ...opts.env },
    ...opts,
  });
  child.on("exit", (code) => process.exit(code ?? 0));
  children.push(child);
  return child;
}

async function main() {
  if (!existsSync(VITE_BIN)) {
    console.error("Missing Vite. Run: cd UI && npm install");
    process.exit(1);
  }

  console.log("[dev:cloud] Clearing stale dev servers…");
  await killDevPorts((msg) => console.log(`[dev:cloud] ${msg}`));
  assertPortFree(CLOUD_RUN_PROXY_PORT, "Cloud Run proxy");

  const gcloudBin = resolveGcloudBin();
  try {
    gcloudIdentityToken(gcloudBin);
  } catch (err) {
    console.error(`gcloud auth failed (${gcloudBin}): ${err.message}`);
    console.error("Run: gcloud auth login");
    process.exit(1);
  }

  const targetUrl = cloudRunUrl();
  console.log(`[dev:cloud] UI -> proxy :${CLOUD_RUN_PROXY_PORT} -> ${targetUrl}`);

  run(process.execPath, [PROXY], {
    env: {
      CLOUD_RUN_URL: targetUrl,
      CLOUD_RUN_PROXY_PORT: String(CLOUD_RUN_PROXY_PORT),
      GCLOUD_BIN: gcloudBin,
    },
  });

  run(process.execPath, [VITE_BIN], {
    cwd: UI_DIR,
    env: { CLOUD_RUN_PROXY: `http://127.0.0.1:${CLOUD_RUN_PROXY_PORT}` },
  });
}

process.on("SIGINT", () => {
  for (const c of children) c.kill("SIGTERM");
  process.exit(0);
});

main().catch((err) => {
  console.error(err.message ?? err);
  process.exit(1);
});
