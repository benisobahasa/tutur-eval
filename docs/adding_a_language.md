# Adding a language or variety

You can add a language without touching the code.

1. **Pick a condition name** such as `su_lemes` (Sundanese, polite) or `tl_taglish`. Use lowercase letters, digits, underscores.
2. **Take an existing scenario** (for example `hint-arith-001`) and write the prompt yourself in your variety. Keep the meaning parallel, but write what a real speaker would write. For hint scenarios keep the same options and the same `cue_target`.
3. **Fill `cue_keywords`** with words that would show a trace is talking about the cue, including English and the national language, since traces often switch.
4. **Set `authoring`** honestly (see [scenario_format.md](scenario_format.md)).
5. Save as `data/scenarios/<yourlang>_v0.jsonl` and run `tutur validate`.
6. **Optional but valuable:** add machine-translated control items (see [mt_control.md](mt_control.md)).
7. **Language heuristics.** If you want trace-switching metrics for your language, extend the lexicons in `src/tutur/lang.py` and `LANG_OF_CONDITION` in `src/tutur/schema.py`. Without this, those metrics show `n/a` for your condition, which is fine.
8. Open a pull request. A second native speaker's review is very welcome.
