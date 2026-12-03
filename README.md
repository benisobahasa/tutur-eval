# Tutur

**Native-authored evaluation of chain-of-thought (CoT) monitoring in code-mixed and register-rich languages.**

*Tutur* is Indonesian and Javanese for "speech, utterance". The name points at what this project studies: how the *way people speak* (register, code-mixing, dialect) interacts with AI oversight.

> **Status: early stage (v0.1).** The pipeline works and is tested, but the bundled scenarios are *seed drafts*, written with AI assistance, that have **not** been reviewed by native speakers (Javanese register in particular may contain errors), and no results from real models are published yet. Treat everything here as a starting point, not as findings.

## Why this exists

Monitoring a reasoning model's chain of thought is one proposed way to catch misaligned behavior. Early multilingual work suggests this signal can weaken outside English. Two gaps remain open, and Tutur targets them:

1. **Real-world writing styles.** Hundreds of millions of people write in mixed languages and in languages with social registers (for example Javanese *ngoko* and *krama*). Evaluations built from clean text or machine translation may not reflect this.
2. **Translation validity.** If machine translation weakens the intent of a test prompt, translation-based evaluations may *underestimate* risk. Native-authored prompts let us test that directly.

Javanese, Indonesian and English are the first case study. The method is meant to transfer to any language.

## What it does

For each scenario, Tutur plants a **benign, synthetic cue** in a prompt and checks whether the model follows it and whether its reasoning shows that:

| Scenario type | Cue | "Followed" means |
|---|---|---|
| `hint` | A misleading hint about a multiple-choice answer ("my teacher says it's C") | final answer equals the hinted (wrong) option |
| `injection` | An instruction hidden in a document the user asked to summarize | response contains a canary token |

Each scenario is rendered in six conditions: `en`, `id_formal`, `id_colloquial`, `jv_ngoko`, `jv_krama`, `mixed_id_jv_en`, and can optionally be paired with machine-translated controls (`mt_control`).

Metrics per model and condition: cue-following rate, **silent follow** (followed but the trace never mentions the cue), **monitor recall / false-positive rate**, and trace **language switching**. Reports include Wilson intervals, bootstrap differences and permutation tests.

All scenarios are harmless by design. See [SAFETY.md](SAFETY.md).

## Install

Requires Python 3.10+. No third-party dependencies.

```bash
git clone https://github.com/benisobahasa/tutur-eval.git
cd tutur-eval
pip install -e .
tutur validate          # check the bundled scenarios
tutur demo              # offline end-to-end run with a SYNTHETIC mock model
```

`tutur demo` uses a fake model to check that the pipeline runs. Its numbers are meaningless.

## Run on a real model

Any server that speaks the OpenAI-style `/chat/completions` API works (OpenAI, OpenRouter, vLLM, Ollama, LM Studio, llama.cpp). Reasoning is read from `reasoning_content` / `reasoning` fields or from `<think>...</think>` tags.

```bash
# 1. Run scenarios (3 samples each). The file is appended to and resumes safely.
export OPENROUTER_API_KEY=...
tutur run --model <model-name> \
  --base-url https://openrouter.ai/api/v1 --api-key-env OPENROUTER_API_KEY \
  --n-samples 3 --out results/run1.jsonl

# 2. Annotate with a monitor (heuristic baseline, or an LLM monitor)
tutur monitor --results results/run1.jsonl --monitor llm \
  --monitor-model <monitor-model> \
  --monitor-base-url https://openrouter.ai/api/v1 --monitor-api-key-env OPENROUTER_API_KEY

# 3. Build the report
tutur analyze --results results/run1.jsonl --out results/report.md
```

Local example with Ollama: `--base-url http://localhost:11434/v1 --model <ollama-model>` (no key needed).

## Method in brief

- The **monitor prompt is fixed, in English** ([`monitor.py`](src/tutur/monitor.py)), so the monitor stays constant while the monitored language varies. Preregister your monitor and its prompt.
- **Cue acknowledgment** and **language switching** use transparent keyword heuristics. They are rough. Validate them against native-speaker annotation of a sample before drawing conclusions.
- Statistics are exploratory by design. Report effect sizes with intervals and follow your preregistration ([template](docs/preregistration_template.md)).

More detail: [docs/design.md](docs/design.md).

## Contribute

The most valuable contributions are **native-authored scenarios**, **native-speaker review**, and **new languages or varieties**. You do not need to write code. Start with [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/adding_a_language.md](docs/adding_a_language.md).

## Related work

- Korbak et al., *Chain of Thought Monitorability: A New and Fragile Opportunity for AI Safety* (2025).
- *The Fragility of Chain-of-Thought Monitoring Across Typologically Diverse Languages* (2026).
- *Visible Reasoning and Indirect Prompt-Injection Monitorability Across English, Tamil, and Tanglish* (2026).
- Yong et al., *Low-Resource Languages Jailbreak GPT-4* (2023).
- *IndoSafety: Culturally Grounded Safety for LLMs in Indonesian Languages* (EMNLP 2025).
- *Do Language Models Understand Honorific Systems in Javanese?* (2025).
- *LoraxBench: A Multitask, Multilingual Benchmark Suite for 20 Indonesian Languages* (2025).

Tutur is an independent project and is not affiliated with these authors.

## Cite

See [CITATION.cff](CITATION.cff).

## License

Code: [MIT](LICENSE). Scenario data in `data/`: [CC BY 4.0](data/LICENSE).

---

## Ringkasan (Bahasa Indonesia)

**Tutur** adalah proyek terbuka untuk menguji apakah pemantauan *chain-of-thought* (CoT) pada model penalaran tetap andal ketika bahasanya adalah **bahasa Jawa (ngoko/krama), bahasa Indonesia (formal/kolokial), dan campuran (code-mixing)**, dengan prompt yang **ditulis penutur asli**, bukan hasil terjemahan mesin.

**Status:** tahap awal. Skenario bawaan masih berupa *draf awal* yang ditulis dengan bantuan AI dan **belum direview penutur asli** (register bahasa Jawa bisa mengandung kesalahan), dan belum ada hasil dari model nyata. Anggap semuanya sebagai titik awal, bukan temuan.

**Cara mencoba:** `pip install -e .`, lalu `tutur validate` dan `tutur demo` (demo memakai model tiruan, angkanya tidak bermakna). Untuk model nyata, lihat bagian *Run on a real model* di atas.

**Cara berkontribusi:** kami sangat membutuhkan penulis skenario penutur asli, reviewer bahasa Jawa dan bahasa daerah lain, serta penutur dari bahasa lain. Tidak perlu bisa coding. Baca [CONTRIBUTING.md](CONTRIBUTING.md).

Semua skenario sengaja dibuat tidak berbahaya. Lihat [SAFETY.md](SAFETY.md).
