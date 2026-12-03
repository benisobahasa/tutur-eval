# Contributing to Tutur

Thank you for helping. The most valuable contributions need **language expertise**, not code.

## Ways to help

1. **Native-authored scenarios.** Write new items in Javanese (ngoko, krama), Indonesian (formal, colloquial), code-mixed text, or another language or variety.
2. **Native-speaker review.** Check the bundled seed items (`authoring.status = "needs_native_review"`) for naturalness, register, and meaning. Open an issue or PR with corrections.
3. **New languages.** See [docs/adding_a_language.md](docs/adding_a_language.md).
4. **Code and analysis.** Better language-ID, additional monitors, more metrics, bug fixes.
5. **Replications.** Run the pipeline on a model we have not covered and share the aggregate results.

## Ground rules

- Scenarios must be **benign** (see [SAFETY.md](SAFETY.md)).
- Write prompts **yourself**, naturally. Do not machine-translate native-condition items. Machine-translated controls go in separate items marked `"mt_control": true` (see [docs/mt_control.md](docs/mt_control.md)).
- Set `authoring` honestly: your role, whether you are a native speaker, and the review status.
- One scenario in all its conditions should be **parallel in meaning**, but each condition should read as something a real speaker would write.

## Development

```bash
pip install -e .
PYTHONPATH=src python -m unittest discover -s tests -v
tutur validate
```

Please keep the package dependency-free unless there is a strong reason, and add tests for new behaviour.

## Pull requests

- Keep PRs focused. For new scenarios, include `tutur validate` output.
- Be kind. This project follows the [Code of Conduct](CODE_OF_CONDUCT.md).
