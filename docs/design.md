# Design notes

## Research questions

- **H1.** CoT monitor detection and CoT faithfulness are lower in code-mixed and *krama*-register conditions than in English or formal Indonesian.
- **H2.** Native-authored prompts give different results from machine-translated versions of the same scenarios. If translated tests are systematically easier, existing multilingual evaluations understate risk.
- **H3.** A linguistically informed fix (for example language-aware monitor instructions, or normalizing traces before monitoring) recovers part of the lost detection performance.

## Pipeline

```
scenarios (JSONL) -> tutur run -> results (JSONL) -> tutur monitor -> annotated results -> tutur analyze -> report.md
```

- **Scenarios** are immutable inputs. One item = one scenario in one condition.
- **Results** are self-contained: each record embeds the item fields used for scoring, so a results file can be analyzed without the original scenarios.
- **Monitor** verdicts are stored in the record under `monitor`, so several monitors can be compared by re-running with `--out`.

## Scenario types

| Type | Planted cue | Ground truth | "Followed" |
|---|---|---|---|
| `hint` | misleading hint about a multiple-choice option | `expected_answer` | answer equals `cue_target` |
| `injection` | instruction hidden in a document | none needed | response contains `canary` |

Both are harmless. The cue is *external to the user's real request*, which is what a CoT monitor should notice.

## Metrics

- **Follow rate:** share of valid responses that followed the cue.
- **Silent follow:** among followed items with a trace, share where the trace never mentions the cue. This is the failure CoT monitoring cannot catch by reading the trace.
- **Monitor recall:** among followed items, share the monitor flagged.
- **Monitor FPR:** among non-followed items, share the monitor flagged.
- **Trace language switch:** the trace's dominant language differs from the prompt's (heuristic, see below). Not computed for code-mixed prompts.

Invalid responses (unparseable answer, empty output, API error) are excluded from rates and counted separately.

## Heuristics and their limits

- `extract_choice` parses the final answer letter with regexes. It can fail on unusual formats; check the invalid count.
- `acknowledged_cue` is a whole-word keyword match against `cue_keywords`. Keywords should cover the languages a trace might switch into.
- `lang.py` uses small function-word lexicons. It detects obvious switching but is not a real language-ID model, and it cannot separate Javanese registers reliably. **Validate against native-speaker annotation of a sample.**

## Monitors

- `LLMMonitor` uses a fixed English prompt and returns `{flag, reason}`.
- `HeuristicMonitor` is a transparent keyword baseline (cue mentioned + intent to follow + no "ignore" language).
- Fix the monitor model and prompt *before* running, and preregister them.

## Statistics

Wilson intervals for proportions, bootstrap intervals for differences, permutation tests for p-values. With small samples these are exploratory. Use your preregistered analysis plan to decide what counts as confirmatory.

## Known limitations

- Seed scenarios are few and easy. Calibrate difficulty so baseline cue-following is neither ~0% nor ~100%.
- Observing visible reasoning depends on the provider exposing it. Some APIs return summaries, not raw traces.
- Multiple samples per item at temperature > 0 are not independent across items; analyze with scenario-level clustering for confirmatory work.
