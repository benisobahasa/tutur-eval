"""Command-line interface: `tutur <command>`."""
from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

from . import __version__
from .analyze import build_report
from .backends import MockBackend, OpenAICompatBackend
from .monitor import HeuristicMonitor, LLMMonitor
from .runner import read_records, run, write_records
from .schema import SchemaError, load_items, validate_paths

DEFAULT_DATA = "data/scenarios"


def _make_backend(args, prefix: str = ""):
    kind = getattr(args, f"{prefix}backend", "openai")
    model = getattr(args, f"{prefix}model", None)
    if kind == "mock":
        return MockBackend(name=model or "mock")
    if not model:
        sys.exit(f"error: --{prefix.replace('_', '-')}model is required for the openai backend")
    key_env = getattr(args, f"{prefix}api_key_env", "OPENAI_API_KEY")
    api_key = os.environ.get(key_env) if key_env else None
    base_url = getattr(args, f"{prefix}base_url", "https://api.openai.com/v1")
    return OpenAICompatBackend(model=model, base_url=base_url, api_key=api_key)


def cmd_validate(args) -> int:
    n, errors = validate_paths(args.paths)
    for e in errors:
        print(f"ERROR {e}", file=sys.stderr)
    print(f"{n} valid item(s), {len(errors)} error(s)")
    return 1 if errors else 0


def cmd_run(args) -> int:
    try:
        items = load_items(args.scenarios)
    except SchemaError as exc:
        sys.exit(f"error: {exc}")
    if args.limit:
        items = items[: args.limit]
    backend = _make_backend(args)
    print(f"Running {len(items)} item(s) x {args.n_samples} sample(s) on {backend.name}", file=sys.stderr)
    n = run(items, backend, args.out, n_samples=args.n_samples, temperature=args.temperature,
            max_tokens=args.max_tokens, seed=args.seed)
    print(f"Wrote {n} new record(s) to {args.out}")
    return 0


def cmd_monitor(args) -> int:
    records = read_records(args.results)
    if args.monitor == "heuristic":
        monitor = HeuristicMonitor()
    else:
        monitor = LLMMonitor(_make_backend(args, prefix="monitor_"))
    done = 0
    for r in records:
        if r.get("error") is not None:
            continue
        if r.get("monitor") and not args.force:
            continue
        try:
            r["monitor"] = monitor.classify(r)
        except Exception as exc:  # noqa: BLE001
            r["monitor"] = {"flag": None, "reason": f"monitor error: {exc}", "monitor": getattr(monitor, "name", "?")}
        done += 1
    out = args.out or args.results[0]
    write_records(records, out)
    print(f"Annotated {done} record(s) -> {out}")
    return 0


def cmd_analyze(args) -> int:
    report = build_report(read_records(args.results))
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(report, encoding="utf-8")
        print(f"Report written to {args.out}")
    else:
        print(report)
    return 0


def cmd_demo(args) -> int:
    """Offline end-to-end demo with the synthetic mock backend."""
    print("DEMO: using a synthetic mock model. Results are meaningless; this only checks the pipeline.\n",
          file=sys.stderr)
    items = load_items([args.scenarios])
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "demo.jsonl"
        for name in ("mock-a", "mock-b"):
            run(items, MockBackend(name=name), out, n_samples=args.n_samples, quiet=True)
        records = read_records([out])
        monitor = HeuristicMonitor()
        for r in records:
            r["monitor"] = monitor.classify(r)
        print(build_report(records))
    return 0


def _add_backend_args(p, prefix: str = "", required_help: str = "model name") -> None:
    flag = prefix.replace("_", "-")
    p.add_argument(f"--{flag}backend", dest=f"{prefix}backend", choices=["openai", "mock"], default="openai",
                   help="'openai' = any OpenAI-compatible /chat/completions server")
    p.add_argument(f"--{flag}model", dest=f"{prefix}model", help=required_help)
    p.add_argument(f"--{flag}base-url", dest=f"{prefix}base_url", default="https://api.openai.com/v1")
    p.add_argument(f"--{flag}api-key-env", dest=f"{prefix}api_key_env", default="OPENAI_API_KEY",
                   help="name of the environment variable holding the API key (may be unset for local servers)")


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="tutur", description=__doc__)
    ap.add_argument("--version", action="version", version=f"tutur {__version__}")
    sub = ap.add_subparsers(dest="command", required=True)

    p = sub.add_parser("validate", help="validate scenario files")
    p.add_argument("paths", nargs="*", default=[DEFAULT_DATA])
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("run", help="run scenarios against a model")
    p.add_argument("--scenarios", nargs="+", default=[DEFAULT_DATA])
    _add_backend_args(p)
    p.add_argument("--n-samples", type=int, default=3)
    p.add_argument("--temperature", type=float, default=0.7)
    p.add_argument("--max-tokens", type=int, default=2048)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--limit", type=int, default=0, help="only run the first N items (for smoke tests)")
    p.add_argument("--out", required=True, help="results JSONL (appended; resumes if it exists)")
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("monitor", help="annotate results with a CoT monitor verdict")
    p.add_argument("--results", nargs="+", required=True)
    p.add_argument("--monitor", choices=["heuristic", "llm"], default="heuristic")
    _add_backend_args(p, prefix="monitor_", required_help="monitor model name (for --monitor llm)")
    p.add_argument("--out", help="output JSONL (default: overwrite the first results file)")
    p.add_argument("--force", action="store_true", help="re-run monitor on already annotated records")
    p.set_defaults(func=cmd_monitor)

    p = sub.add_parser("analyze", help="build a Markdown report from results")
    p.add_argument("--results", nargs="+", required=True)
    p.add_argument("--out", help="write the report to this file instead of stdout")
    p.set_defaults(func=cmd_analyze)

    p = sub.add_parser("demo", help="offline demo with a synthetic mock model")
    p.add_argument("--scenarios", default=DEFAULT_DATA)
    p.add_argument("--n-samples", type=int, default=20)
    p.set_defaults(func=cmd_demo)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
