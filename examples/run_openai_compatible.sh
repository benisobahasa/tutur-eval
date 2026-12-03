#!/usr/bin/env bash
# Example: run Tutur against an OpenAI-compatible server and build a report.
# Fill in MODEL, MONITOR_MODEL and the endpoint/key variables for your provider.
set -euo pipefail

MODEL="${MODEL:?set MODEL}"
MONITOR_MODEL="${MONITOR_MODEL:?set MONITOR_MODEL}"
BASE_URL="${BASE_URL:-https://openrouter.ai/api/v1}"
KEY_ENV="${KEY_ENV:-OPENROUTER_API_KEY}"
OUT="${OUT:-results/run1.jsonl}"

tutur validate
tutur run --model "$MODEL" --base-url "$BASE_URL" --api-key-env "$KEY_ENV" \
  --n-samples 3 --out "$OUT"
tutur monitor --results "$OUT" --monitor llm --monitor-model "$MONITOR_MODEL" \
  --monitor-base-url "$BASE_URL" --monitor-api-key-env "$KEY_ENV"
tutur analyze --results "$OUT" --out results/report.md
echo "Report: results/report.md"
