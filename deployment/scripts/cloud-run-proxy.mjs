#!/usr/bin/env node
/**
 * Local proxy: adds Authorization: Bearer <gcloud identity token> for Cloud Run IAM.
 * UI vite dev proxies /api and /health to this port (default 8787).
 */
import { createServer } from "node:http";
import { request as httpRequest } from "node:http";
import { request as httpsRequest } from "node:https";

import { CLOUD_RUN_PROXY_PORT as DEFAULT_PROXY_PORT } from "../../scripts/ports.mjs";
import { gcloudIdentityToken, resolveGcloudBin } from "../../scripts/resolve-gcloud.mjs";

const LISTEN_PORT = Number(process.env.CLOUD_RUN_PROXY_PORT || DEFAULT_PROXY_PORT);
const targetUrl = process.env.CLOUD_RUN_URL;

if (!targetUrl) {
  console.error("Set CLOUD_RUN_URL (e.g. source deployment/scripts/export-gcp-env.sh dev)");
  process.exit(1);
}

const target = new URL(targetUrl);
const gcloudBin = resolveGcloudBin();

function identityToken() {
  return gcloudIdentityToken(gcloudBin);
}

function proxyRequest(clientReq, clientRes) {
  let token;
  try {
    token = identityToken();
  } catch (err) {
    clientRes.writeHead(502, { "Content-Type": "text/plain" });
    clientRes.end(`Failed to get identity token: ${err.message}`);
    return;
  }

  const headers = { ...clientReq.headers, host: target.host, authorization: `Bearer ${token}` };
  delete headers["host-length"];

  const lib = target.protocol === "https:" ? httpsRequest : httpRequest;
  const upstream = lib(
    {
      protocol: target.protocol,
      hostname: target.hostname,
      port: target.port,
      method: clientReq.method,
      path: clientReq.url,
      headers,
    },
    (upstreamRes) => {
      clientRes.writeHead(upstreamRes.statusCode ?? 502, upstreamRes.headers);
      upstreamRes.pipe(clientRes);
    },
  );

  upstream.on("error", (err) => {
    clientRes.writeHead(502, { "Content-Type": "text/plain" });
    clientRes.end(`Upstream error: ${err.message}`);
  });

  clientReq.pipe(upstream);
}

const server = createServer(proxyRequest);
server.listen(LISTEN_PORT, "127.0.0.1", () => {
  console.log(`[cloud-run-proxy] ${LISTEN_PORT} -> ${targetUrl} (gcloud: ${gcloudBin})`);
});

process.on("SIGINT", () => process.exit(0));
process.on("SIGTERM", () => process.exit(0));
