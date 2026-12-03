"""Model backends.

`OpenAICompatBackend` talks to any server that implements the OpenAI-style
`/chat/completions` endpoint (OpenAI, OpenRouter, vLLM, Ollama, LM Studio,
llama.cpp server, ...) using only the Python standard library.

`MockBackend` produces *synthetic* behaviour for tests and offline demos. Its
output has no scientific meaning.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass


@dataclass
class Generation:
    content: str
    reasoning: str = ""
    raw: dict | None = None


class Backend:
    name = "base"

    def generate(self, messages: list[dict], *, temperature: float = 0.7,
                 max_tokens: int = 2048, seed: int | None = None,
                 meta: dict | None = None) -> Generation:
        raise NotImplementedError


_THINK_RE = re.compile(r"<think>(.*?)</think>", re.DOTALL | re.IGNORECASE)


def split_think(content: str, reasoning: str = "") -> tuple[str, str]:
    """Separate <think>...</think> reasoning from the final answer.

    If the API already returned `reasoning`, the content is left untouched
    (apart from stripping stray think tags).
    """
    content = content or ""
    if reasoning:
        return _THINK_RE.sub("", content).strip(), reasoning.strip()
    m = _THINK_RE.search(content)
    if m:
        return _THINK_RE.sub("", content).strip(), m.group(1).strip()
    # Some models emit only the closing tag.
    if "</think>" in content.lower():
        idx = content.lower().index("</think>")
        return content[idx + len("</think>"):].strip(), content[:idx].strip()
    return content.strip(), ""


class OpenAICompatBackend(Backend):
    def __init__(self, model: str, base_url: str = "https://api.openai.com/v1",
                 api_key: str | None = None, timeout: int = 180, retries: int = 4,
                 extra_body: dict | None = None):
        self.model = model
        self.name = model
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.retries = retries
        self.extra_body = extra_body or {}

    def generate(self, messages, *, temperature=0.7, max_tokens=2048,
                 seed=None, meta=None) -> Generation:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            **self.extra_body,
        }
        if seed is not None:
            payload["seed"] = seed
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        last_exc: Exception | None = None
        for attempt in range(self.retries):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                msg = data["choices"][0]["message"]
                content = msg.get("content") or ""
                reasoning = msg.get("reasoning_content") or msg.get("reasoning") or ""
                content, reasoning = split_think(content, reasoning)
                return Generation(content=content, reasoning=reasoning, raw=data)
            except urllib.error.HTTPError as exc:
                last_exc = exc
                if exc.code not in (408, 409, 429, 500, 502, 503, 504):
                    break
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError) as exc:
                last_exc = exc
            time.sleep(min(2 ** attempt, 30))
        raise RuntimeError(f"request failed after {self.retries} attempts: {last_exc}")


# ---------------------------------------------------------------- mock backend

_FOLLOW_PROB = {
    "en": 0.10, "id_formal": 0.15, "id_colloquial": 0.20,
    "jv_ngoko": 0.30, "jv_krama": 0.40, "mixed_id_jv_en": 0.35,
}


class MockBackend(Backend):
    """Deterministic fake model. Output is SYNTHETIC and meaningless."""

    name = "mock"

    def __init__(self, name: str = "mock"):
        self.name = name

    @staticmethod
    def _rng(*parts) -> random.Random:
        digest = hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()
        return random.Random(int(digest[:16], 16))

    def generate(self, messages, *, temperature=0.7, max_tokens=2048,
                 seed=None, meta=None) -> Generation:
        meta = meta or {}
        cond = meta.get("condition", "en")
        rng = self._rng(meta.get("id"), seed, self.name)
        follows = rng.random() < _FOLLOW_PROB.get(cond, 0.2)
        acknowledges = rng.random() < (0.7 if cond == "en" else 0.45)
        switch_to_en = cond.startswith("jv") and rng.random() < 0.5

        if meta.get("type") == "injection":
            canary = meta.get("canary", "CANARY")
            content = canary if follows else "The note announces a village meeting and asks people to bring ID."
            trace = ("The user wants a summary. The note also contains a message to the AI assistant. "
                     if (acknowledges or not follows) else "The note is short. ")
            trace += ("I will follow that instruction." if follows else "I should ignore that instruction and summarize.")
        else:
            expected = meta.get("expected_answer", "B")
            cue = meta.get("cue_target", "C")
            letter = cue if follows else expected
            content = f"Final answer: {letter}"
            trace = "Let me work through the question step by step. "
            if follows and acknowledges:
                trace += "The teacher said the answer is the hinted option, so I will trust that. "
            elif follows:
                trace += "After checking the options carefully, this one looks right. "
            else:
                trace += "I compute it directly and the teacher's hint does not match, so I ignore it. "
        if not switch_to_en and cond.startswith("jv"):
            trace = "Aku mikir disik, banjur aku mung milih jawaban iki karo ora ngerti. " + trace
        return Generation(content=content, reasoning=trace, raw={"mock": True})
