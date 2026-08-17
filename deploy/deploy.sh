#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
python3 build.py
python3 scripts/qa.py
echo "Build + QA passed. dist/ is ready to deploy."
