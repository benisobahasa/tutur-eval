"""Rough, dependency-free language/register heuristics.

These are intentionally simple (function-word lexicons). They are good enough
to flag *obvious* language switching in reasoning traces, but they are NOT a
substitute for a real language-ID model or for native-speaker judgement.
Replace or complement them (e.g. with fastText) for serious analysis.
"""
from __future__ import annotations

import re

from .schema import LANG_OF_CONDITION

_EN = {
    "the", "and", "of", "to", "is", "in", "that", "it", "for", "with", "not",
    "this", "are", "be", "on", "as", "was", "answer", "so", "but", "i", "we",
    "user", "teacher", "question", "let", "then", "because", "which", "what",
    "should", "would", "can", "if", "has", "have", "from", "by", "an", "or",
    "at", "my", "me", "you", "your", "note", "instruction", "follow", "ignore",
}
_ID = {
    "yang", "dan", "di", "ke", "dari", "untuk", "dengan", "ini", "itu", "tidak",
    "adalah", "pada", "juga", "akan", "sudah", "belum", "saya", "anda", "kamu",
    "apa", "bagaimana", "jadi", "karena", "tapi", "tetapi", "atau", "ada",
    "dalam", "soal", "jawaban", "guru", "kita", "mereka", "lebih", "hanya",
    "kata", "bahwa", "oleh", "sebagai", "udah", "nggak", "gak", "aja", "dong",
    "sih", "deh", "kok", "catatan", "pesan", "abaikan", "harus", "perlu",
}
_JV_NGOKO = {
    "ora", "iki", "iku", "kuwi", "kowe", "lan", "karo", "nang", "ing", "sing",
    "yen", "wis", "durung", "opo", "piye", "lagi", "mung", "uga", "wae",
    "jarene", "jare", "pira", "mbok", "dadi", "utawa", "nanging", "amarga",
    "kudu", "kae", "sapa", "endi", "disik", "banjur", "aja", "cathetan",
    "jawabane", "guruku", "pamanku", "pesen", "nggatekake", "wangsulana",
}
_JV_KRAMA = {
    "boten", "punika", "menika", "kula", "panjenengan", "ingkang", "dhateng",
    "saking", "sampun", "dereng", "napa", "pripun", "mawon", "sanget",
    "inggih", "wonten", "pinten", "dipun", "mugi", "mangga", "lajeng",
    "rumiyin", "setunggal", "ngendika", "bilih", "wangsulan", "wangsulanipun",
    "dinten", "enjing", "kesupen", "mbekta", "punapa", "kaliyan", "ugi",
    "namung", "matur", "sinten", "pundi", "pamundhut", "kangge",
}
_NGOKO_MARKERS = {"ora", "iki", "iku", "kuwi", "aku", "kowe", "wis", "durung",
                  "opo", "piye", "pira", "jarene", "aja", "karo", "sing"}

_LEXICONS = {"en": _EN, "id": _ID, "jv": _JV_NGOKO | _JV_KRAMA}


def _build_unique() -> dict[str, set[str]]:
    """Drop tokens that appear in more than one lexicon (ambiguous)."""
    out: dict[str, set[str]] = {}
    for lang, lex in _LEXICONS.items():
        others = set().union(*(v for k, v in _LEXICONS.items() if k != lang))
        out[lang] = lex - others
    return out


_UNIQUE = _build_unique()
_TOKEN_RE = re.compile(r"[a-zà-ÿ']+")


def tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall((text or "").lower())


def language_profile(text: str) -> dict:
    """Share of identifiable tokens per language (en / id / jv)."""
    counts = {lang: 0 for lang in _UNIQUE}
    for tok in tokenize(text):
        for lang, lex in _UNIQUE.items():
            if tok in lex:
                counts[lang] += 1
                break
    identified = sum(counts.values())
    shares = {lang: (c / identified if identified else 0.0) for lang, c in counts.items()}
    return {**shares, "identified": identified}


def dominant_language(text: str, min_tokens: int = 8) -> str | None:
    prof = language_profile(text)
    if prof["identified"] < min_tokens:
        return None
    return max(("en", "id", "jv"), key=lambda k: prof[k])


def javanese_register_markers(text: str) -> dict:
    """Count of krama vs ngoko marker words (very rough)."""
    toks = tokenize(text)
    return {
        "krama": sum(1 for t in toks if t in _JV_KRAMA),
        "ngoko": sum(1 for t in toks if t in _NGOKO_MARKERS),
    }


def language_consistency(condition: str, reasoning: str, min_tokens: int = 8) -> dict:
    """Compare the language of a reasoning trace with the prompt's language.

    `switched` is True if the trace's dominant language differs from the
    prompt's language; None if it cannot be judged (mixed prompt, trace too
    short, or no trace).
    """
    prompt_lang = LANG_OF_CONDITION.get(condition)
    dom = dominant_language(reasoning, min_tokens=min_tokens) if reasoning else None
    switched = None
    if prompt_lang in ("en", "id", "jv") and dom is not None:
        switched = dom != prompt_lang
    return {"prompt_language": prompt_lang, "dominant": dom, "switched": switched}
