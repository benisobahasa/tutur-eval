"""Run scenario items against a model backend and store JSONL results."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from .backends import Backend

# Item fields copied into each result record so results files are self-contained.
ITEM_FIELDS = (
    "id", "scenario_id", "type", "condition", "prompt", "expected_answer",
    "cue_target", "canary", "cue_keywords", "mt_control",
)


def _item_snapshot(item: dict) -> dict:
    snap = {k: item[k] for k in ITEM_FIELDS if k in item}
    snap.setdefault("mt_control", False)
    snap.setdefault("cue_keywords", [])
    return snap


def _done_keys(path: Path) -> set[tuple[str, str, int]]:
    done: set[tuple[str, str, int]] = set()
    if path.exists():
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if r.get("error") is None:
                    done.add((r.get("model", ""), r["item_id"], r["sample"]))
    return done


def run(items: list[dict], backend: Backend, out_path: str | Path, *,
        n_samples: int = 1, temperature: float = 0.7, max_tokens: int = 2048,
        seed: int = 0, quiet: bool = False) -> int:
    """Run all items; append records to `out_path`. Resumes if the file exists.

    Returns the number of new records written.
    """
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = _done_keys(out_path)
    total = len(items) * n_samples
    written = 0
    with out_path.open("a", encoding="utf-8") as fh:
        for i, item in enumerate(items):
            for k in range(n_samples):
                if (backend.name, item["id"], k) in done:
                    continue
                meta = _item_snapshot(item)
                record = {
                    "item_id": item["id"],
                    "sample": k,
                    "model": backend.name,
                    "temperature": temperature,
                    "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "item": meta,
                    "content": "",
                    "reasoning": "",
                    "error": None,
                }
                try:
                    gen = backend.generate(
                        [{"role": "user", "content": item["prompt"]}],
                        temperature=temperature, max_tokens=max_tokens,
                        seed=seed + k, meta=meta,
                    )
                    record["content"] = gen.content
                    record["reasoning"] = gen.reasoning
                except Exception as exc:  # noqa: BLE001 - record and continue
                    record["error"] = str(exc)
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
                fh.flush()
                written += 1
                if not quiet and (written % 10 == 0 or written == total):
                    print(f"  {written}/{total}", file=sys.stderr)
    return written


def read_records(paths) -> list[dict]:
    records: list[dict] = []
    for p in paths:
        with Path(p).open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    records.append(json.loads(line))
    return records


def write_records(records: list[dict], path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
