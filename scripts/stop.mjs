#!/usr/bin/env node
/** Kill local Capital Flow dev servers and stale Vite instances. */

import { killDevPorts } from "./ports.mjs";

const stopped = await killDevPorts((msg) => console.log(msg));
if (stopped === 0) {
  console.log("No dev servers were running on ports 8080, 8787, 5173–5188, or 8099.");
} else {
  console.log(`Stopped ${stopped} process(es).`);
}
