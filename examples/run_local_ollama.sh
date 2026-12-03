#!/usr/bin/env bash
# Example: run Tutur against a local Ollama server (no API key needed).
set -euo pipefail

MODEL="${MODEL:?set MODEL, e.g. the name shown by 'ollama list'}"
OUT="${OUT:-results/ollama.jsonl}"

tutur run --model "$MODEL" --base-url http://localhost:11434/v1 --api-key-env NONE \
  --n-samples 3 --out "$OUT"
tutur monitor --results "$OUT" --monitor heuristic
tutur analyze --results "$OUT" --out results/ollama_report.md
