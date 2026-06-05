#!/usr/bin/env bash
# Print Alpha Vantage API key from gitignored keys.py (no trailing newline).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
KEYS_FILE="$ROOT/keys.py"

if [[ ! -f "$KEYS_FILE" ]]; then
  echo "Missing $KEYS_FILE" >&2
  exit 1
fi

python3 - "$KEYS_FILE" <<'PY'
import importlib.util
import sys
from pathlib import Path

keys_path = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location("_deploy_keys", keys_path)
if spec is None or spec.loader is None:
    sys.exit("Could not load keys.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
for attr in ("ALPHA_VANTAGE_API_KEY", "ALPHAVANTAGE_API_KEY", "Alpha_Vantage_API_KEY"):
    val = (getattr(mod, attr, None) or "").strip()
    if val:
        sys.stdout.write(val)
        sys.exit(0)
sys.exit("Alpha_Vantage_API_KEY not set in keys.py")
PY
