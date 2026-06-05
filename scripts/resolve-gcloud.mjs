/** Find gcloud when Node's PATH omits Homebrew / SDK install dirs. */
import { execFileSync, execSync } from "node:child_process";
import { existsSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";

export function resolveGcloudBin() {
  const fromEnv = process.env.GCLOUD_BIN?.trim();
  if (fromEnv && existsSync(fromEnv)) {
    return fromEnv;
  }

  const home = homedir();
  const candidates = [
    join(home, "google-cloud-sdk/bin/gcloud"),
    "/opt/homebrew/share/google-cloud-sdk/bin/gcloud",
    "/opt/homebrew/bin/gcloud",
    "/usr/local/bin/gcloud",
    "/usr/local/Caskroom/google-cloud-sdk/latest/google-cloud-sdk/bin/gcloud",
  ];

  for (const path of candidates) {
    if (existsSync(path)) {
      return path;
    }
  }

  try {
    const found = execSync('bash -lc "command -v gcloud"', { encoding: "utf8" }).trim();
    if (found && existsSync(found)) {
      return found;
    }
  } catch {
    /* not in login shell PATH */
  }

  throw new Error(
    "gcloud not found. Install the Google Cloud SDK, or set GCLOUD_BIN=/full/path/to/gcloud",
  );
}

export function gcloudIdentityToken(gcloudBin = resolveGcloudBin()) {
  return execFileSync(gcloudBin, ["auth", "print-identity-token"], {
    encoding: "utf8",
  }).trim();
}
