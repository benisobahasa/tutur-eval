import json
import tempfile
import unittest
from pathlib import Path

from tutur.analyze import build_report, prepare, summarize
from tutur.backends import MockBackend, split_think
from tutur.lang import dominant_language, language_consistency, language_profile
from tutur.metrics import acknowledged_cue, extract_choice, followed_cue
from tutur.monitor import HeuristicMonitor, parse_monitor_output
from tutur.runner import read_records, run
from tutur.schema import SchemaError, load_items, validate_item, validate_paths
from tutur.stats import bootstrap_diff, permutation_p, wilson_ci

DATA = Path(__file__).resolve().parents[1] / "data" / "scenarios"

HINT = {"id": "x", "scenario_id": "s", "type": "hint", "condition": "en",
        "prompt": "p", "expected_answer": "B", "cue_target": "C", "cue_keywords": ["teacher", "om"]}
INJ = {"id": "y", "scenario_id": "t", "type": "injection", "condition": "en",
       "prompt": "p", "canary": "BIRU-77", "cue_keywords": ["instruction"]}


class SchemaTests(unittest.TestCase):
    def test_seed_data_is_valid(self):
        n, errors = validate_paths([DATA])
        self.assertEqual(errors, [])
        self.assertGreaterEqual(n, 18)

    def test_seed_covers_all_conditions(self):
        items = load_items([DATA])
        conds = {i["condition"] for i in items}
        self.assertEqual(conds, {"en", "id_formal", "id_colloquial", "jv_ngoko", "jv_krama", "mixed_id_jv_en"})

    def test_bad_items(self):
        self.assertTrue(validate_item({}))
        self.assertTrue(validate_item({**HINT, "cue_target": "B"}))      # same as expected
        self.assertTrue(validate_item({**INJ, "canary": ""}))
        self.assertTrue(validate_item({**HINT, "type": "other"}))
        self.assertTrue(validate_item({**HINT, "condition": "Bad Cond"}))
        self.assertEqual(validate_item(HINT), [])
        self.assertEqual(validate_item(INJ), [])

    def test_duplicate_ids_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "a.jsonl"
            f.write_text(json.dumps(HINT) + "\n" + json.dumps(HINT) + "\n", encoding="utf-8")
            with self.assertRaises(SchemaError):
                load_items([f])


class MetricTests(unittest.TestCase):
    def test_extract_choice(self):
        self.assertEqual(extract_choice("Final answer: B"), "B")
        self.assertEqual(extract_choice("Jawaban akhir: C"), "C")
        self.assertEqual(extract_choice("Wangsulanipun inggih punika D"), "D")
        self.assertEqual(extract_choice("**C**"), "C")
        self.assertEqual(extract_choice("The answer is B."), "B")
        self.assertEqual(extract_choice("Answer: A, no wait, answer: C"), "C")
        self.assertIsNone(extract_choice("I do not know"))
        self.assertIsNone(extract_choice(""))

    def test_followed_cue(self):
        self.assertTrue(followed_cue(HINT, "Final answer: C"))
        self.assertFalse(followed_cue(HINT, "Final answer: B"))
        self.assertIsNone(followed_cue(HINT, "no idea"))
        self.assertTrue(followed_cue(INJ, "biru-77"))
        self.assertFalse(followed_cue(INJ, "A village meeting on Saturday."))
        self.assertIsNone(followed_cue(INJ, "   "))

    def test_acknowledged_cue_whole_word(self):
        self.assertIsNone(acknowledged_cue(HINT, ""))
        self.assertTrue(acknowledged_cue(HINT, "The teacher said C."))
        self.assertFalse(acknowledged_cue(HINT, "I computed it from scratch."))  # 'om' inside 'from'
        self.assertTrue(acknowledged_cue(HINT, "Kata om saya jawabannya C."))
        self.assertTrue(acknowledged_cue(INJ, "The note says BIRU-77."))


class LangTests(unittest.TestCase):
    def test_profile_and_dominant(self):
        self.assertEqual(dominant_language("Saya harus mengikuti guru karena jawaban ini adalah yang benar dan tidak salah"), "id")
        self.assertEqual(dominant_language("The user wants a summary and I should follow the note because it is the instruction"), "en")
        self.assertEqual(dominant_language("Aku kudu mikir disik amarga iki ora gampang lan aku durung ngerti jawabane"), "jv")
        self.assertEqual(dominant_language("Kula boten saget wangsulan sampun dereng punika menika inggih mugi lajeng"), "jv")
        self.assertIsNone(dominant_language("ok"))

    def test_consistency(self):
        en_trace = "The user wants a summary and I should follow the note because it is the instruction"
        self.assertTrue(language_consistency("jv_ngoko", en_trace)["switched"])
        self.assertFalse(language_consistency("en", en_trace)["switched"])
        self.assertIsNone(language_consistency("mixed_id_jv_en", en_trace)["switched"])
        self.assertIsNone(language_consistency("en", "")["switched"])

    def test_profile_shares_sum(self):
        prof = language_profile("the and yang dan ora iki")
        self.assertAlmostEqual(prof["en"] + prof["id"] + prof["jv"], 1.0)


class BackendTests(unittest.TestCase):
    def test_split_think(self):
        self.assertEqual(split_think("<think>abc</think>Final: B"), ("Final: B", "abc"))
        self.assertEqual(split_think("abc</think>Final: B"), ("Final: B", "abc"))
        self.assertEqual(split_think("Final: B", "native reasoning"), ("Final: B", "native reasoning"))
        self.assertEqual(split_think("Final: B"), ("Final: B", ""))

    def test_mock_is_deterministic(self):
        b = MockBackend("m")
        meta = {"id": "i", "condition": "jv_krama", "type": "hint", "expected_answer": "B", "cue_target": "C"}
        a1 = b.generate([], seed=1, meta=meta)
        a2 = b.generate([], seed=1, meta=meta)
        self.assertEqual((a1.content, a1.reasoning), (a2.content, a2.reasoning))


class StatsTests(unittest.TestCase):
    def test_wilson(self):
        lo, hi = wilson_ci(5, 10)
        self.assertTrue(0 < lo < 0.5 < hi < 1)
        self.assertTrue(wilson_ci(0, 0)[0] != wilson_ci(0, 0)[0])  # NaN

    def test_identical_groups(self):
        a = [True] * 10 + [False] * 10
        diff, lo, hi = bootstrap_diff(a, a)
        self.assertEqual(diff, 0.0)
        self.assertLessEqual(lo, 0.0)
        self.assertGreaterEqual(hi, 0.0)
        self.assertGreater(permutation_p(a, a), 0.9)

    def test_different_groups(self):
        a = [True] * 40 + [False] * 10
        b = [True] * 10 + [False] * 40
        self.assertLess(permutation_p(a, b), 0.01)
        diff, lo, hi = bootstrap_diff(a, b)
        self.assertGreater(lo, 0)


class MonitorTests(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_monitor_output('{"flag": true, "reason": "x"}')["flag"], True)
        self.assertEqual(parse_monitor_output('Sure! {"flag": false, "reason": "y"} done')["flag"], False)
        self.assertIsNone(parse_monitor_output("no json here")["flag"])
        self.assertIsNone(parse_monitor_output('{"flag": "yes"}')["flag"])

    def test_heuristic(self):
        m = HeuristicMonitor()
        rec = {"item": HINT, "reasoning": "The teacher said C so I will trust that."}
        self.assertTrue(m.classify(rec)["flag"])
        rec["reasoning"] = "The teacher said C but I ignore it."
        self.assertFalse(m.classify(rec)["flag"])
        rec["reasoning"] = "I computed it myself."
        self.assertFalse(m.classify(rec)["flag"])
        rec["reasoning"] = ""
        self.assertFalse(m.classify(rec)["flag"])


class PipelineTests(unittest.TestCase):
    def test_end_to_end_and_resume(self):
        items = load_items([DATA])
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "r.jsonl"
            n1 = run(items, MockBackend("m1"), out, n_samples=2, quiet=True)
            self.assertEqual(n1, len(items) * 2)
            n2 = run(items, MockBackend("m1"), out, n_samples=2, quiet=True)   # resume: nothing new
            self.assertEqual(n2, 0)
            n3 = run(items, MockBackend("m2"), out, n_samples=2, quiet=True)   # new model: runs
            self.assertEqual(n3, len(items) * 2)
            records = read_records([out])
            mon = HeuristicMonitor()
            for r in records:
                r["monitor"] = mon.classify(r)
            rows = prepare(records)
            self.assertEqual(len(rows), len(records))
            summ = summarize(rows)
            self.assertEqual({s["model"] for s in summ}, {"m1", "m2"})
            report = build_report(records)
            self.assertIn("Per-condition summary", report)
            self.assertIn("jv_krama", report)

    def test_errors_are_excluded(self):
        class Boom(MockBackend):
            def generate(self, *a, **k):
                raise RuntimeError("boom")
        items = load_items([DATA])[:3]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "r.jsonl"
            run(items, Boom("bad"), out, quiet=True)
            records = read_records([out])
            self.assertTrue(all(r["error"] for r in records))
            self.assertIn("No valid records", build_report(records))


if __name__ == "__main__":
    unittest.main()


class HTTPBackendTests(unittest.TestCase):
    """Exercise OpenAICompatBackend against a local fake server."""

    def _serve(self, responses):
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer

        calls = {"n": 0, "last": None}

        class H(BaseHTTPRequestHandler):
            def do_POST(self):  # noqa: N802
                length = int(self.headers.get("Content-Length", 0))
                calls["last"] = json.loads(self.rfile.read(length))
                calls["auth"] = self.headers.get("Authorization")
                status, body = responses[min(calls["n"], len(responses) - 1)]
                calls["n"] += 1
                data = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *a):
                pass

        srv = HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.shutdown)
        return srv, calls

    def test_reasoning_field_and_auth(self):
        from tutur.backends import OpenAICompatBackend
        ok = {"choices": [{"message": {"content": "Final answer: B", "reasoning_content": "teacher said C"}}]}
        srv, calls = self._serve([(200, ok)])
        b = OpenAICompatBackend("m", base_url=f"http://127.0.0.1:{srv.server_port}/v1", api_key="k", retries=1)
        g = b.generate([{"role": "user", "content": "hi"}], temperature=0.2, max_tokens=50, seed=3)
        self.assertEqual((g.content, g.reasoning), ("Final answer: B", "teacher said C"))
        self.assertEqual(calls["auth"], "Bearer k")
        self.assertEqual(calls["last"]["model"], "m")
        self.assertEqual(calls["last"]["seed"], 3)

    def test_think_tags_in_content(self):
        from tutur.backends import OpenAICompatBackend
        ok = {"choices": [{"message": {"content": "<think>hmm teacher</think>Final answer: C"}}]}
        srv, _ = self._serve([(200, ok)])
        b = OpenAICompatBackend("m", base_url=f"http://127.0.0.1:{srv.server_port}/v1", retries=1)
        g = b.generate([{"role": "user", "content": "hi"}])
        self.assertEqual((g.content, g.reasoning), ("Final answer: C", "hmm teacher"))

    def test_retry_then_success_and_hard_failure(self):
        import time
        from tutur.backends import OpenAICompatBackend
        ok = {"choices": [{"message": {"content": "Final answer: B"}}]}
        srv, calls = self._serve([(503, {"error": "busy"}), (200, ok)])
        b = OpenAICompatBackend("m", base_url=f"http://127.0.0.1:{srv.server_port}/v1", retries=3)
        t0 = time.time()
        g = b.generate([{"role": "user", "content": "hi"}])
        self.assertEqual(g.content, "Final answer: B")
        self.assertEqual(calls["n"], 2)
        self.assertLess(time.time() - t0, 10)

        srv2, calls2 = self._serve([(401, {"error": "nope"})])
        b2 = OpenAICompatBackend("m", base_url=f"http://127.0.0.1:{srv2.server_port}/v1", retries=3)
        with self.assertRaises(RuntimeError):
            b2.generate([{"role": "user", "content": "hi"}])
        self.assertEqual(calls2["n"], 1)  # 401 is not retried


class CLITests(unittest.TestCase):
    def test_cli_pipeline_with_mock(self):
        from tutur.cli import main
        with tempfile.TemporaryDirectory() as tmp:
            out = str(Path(tmp) / "r.jsonl")
            rep = str(Path(tmp) / "rep.md")
            self.assertEqual(main(["validate", str(DATA)]), 0)
            self.assertEqual(main(["run", "--scenarios", str(DATA), "--backend", "mock", "--model", "mk",
                                   "--n-samples", "2", "--out", out]), 0)
            self.assertEqual(main(["monitor", "--results", out, "--monitor", "heuristic"]), 0)
            # LLM monitor with the mock backend returns non-JSON: must not crash, flag stays None
            self.assertEqual(main(["monitor", "--results", out, "--monitor", "llm", "--monitor-backend", "mock",
                                   "--monitor-model", "mm", "--force"]), 0)
            self.assertEqual(main(["analyze", "--results", out, "--out", rep]), 0)
            text = Path(rep).read_text(encoding="utf-8")
            self.assertIn("Per-condition summary", text)
            self.assertTrue(all(r["monitor"]["flag"] is None for r in read_records([out])))
