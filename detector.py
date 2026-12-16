"""Transparent, rule-based AI-writing *indicator* for the prototype.

This is NOT a real detector. It is a deliberately simple, explainable stand-in
so the prototype can demonstrate the human-centred design (confidence range,
sentence highlights, inconclusive band, fairness guard, feedback loop).
Every signal it uses is listed in SIGNALS and shown to the user.
"""
from __future__ import annotations

import math
import random
import re
from dataclasses import dataclass, field

# ----------------------------------------------------------------------------
# Signals. Each has a default weight and a plain-English explanation.
# Positive weight pushes a sentence towards "AI-like".
# ----------------------------------------------------------------------------
SIGNALS = {
    "stock_phrases": {
        "label": "Stock phrases often produced by chatbots",
        "weight": 1.2,
        "explain": "Phrases such as 'delve into', 'it is important to note' or "
                   "'in today's fast-paced world'. Humans use them too.",
    },
    "uniform_length": {
        "label": "Very even sentence lengths (low 'burstiness')",
        "weight": 0.8,
        "explain": "Human writing usually mixes short and long sentences. "
                   "Very even lengths are weak evidence of generated text.",
    },
    "no_personal_voice": {
        "label": "No personal voice (no 'I', 'my', contractions)",
        "weight": 0.5,
        "explain": "Generated text rarely uses first person or contractions. "
                   "Formal academic style also avoids them, so this is weak.",
    },
    "simple_vocabulary": {
        "label": "Simple, repetitive vocabulary (low word variety)",
        "weight": 0.9,
        "explain": "Commercial detectors treat predictable wording as AI-like. "
                   "Liang et al. (2023) showed this wrongly flags non-native "
                   "English writers. The fairness guard switches it off.",
        "fairness_risk": True,
    },
}

STOCK_PHRASES = [
    "delve", "it is important to note", "it is worth noting", "in today's",
    "fast-paced world", "in conclusion", "furthermore", "moreover",
    "plays a crucial role", "a testament to", "tapestry", "landscape of",
    "navigate the complexities", "ever-evolving", "in summary", "overall,",
    "additionally", "seamless", "leverage", "foster", "holistic",
    "multifaceted", "pivotal", "underscore", "realm",
]

BIAS = -1.6           # baseline log-odds: a plain sentence leans "human"
MIN_WORDS = 80        # GUESS: real systems need far more (Turnitin uses ~300)
INCONCLUSIVE_LOW = 0.35
INCONCLUSIVE_HIGH = 0.65
MAX_CI_WIDTH = 0.30   # wider than this => inconclusive


@dataclass
class SentenceResult:
    text: str
    score: float
    reasons: list[str] = field(default_factory=list)


@dataclass
class Result:
    score: float
    ci_low: float
    ci_high: float
    band: str            # "likely_human" | "inconclusive" | "ai_indicators"
    band_reason: str
    sentences: list[SentenceResult]
    word_count: int
    signals_used: list[str]
    fairness_note: str | None


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])", text.strip())
    return [p.strip() for p in parts if len(p.strip().split()) >= 3]


def _words(s: str) -> list[str]:
    return re.findall(r"[A-Za-z']+", s.lower())


def _sigmoid(x: float) -> float:
    return 1 / (1 + math.exp(-x))


def analyse(text: str, weights: dict[str, float], fairness_guard: bool = True,
            seed: int = 7) -> Result:
    sents = split_sentences(text)
    words_all = _words(text)
    wc = len(words_all)
    active = {k: w for k, w in weights.items()
              if not (fairness_guard and SIGNALS[k].get("fairness_risk"))}

    lengths = [len(_words(s)) for s in sents] or [0]
    mean_len = sum(lengths) / len(lengths)
    sd_len = (sum((l - mean_len) ** 2 for l in lengths) / len(lengths)) ** 0.5
    cv = sd_len / mean_len if mean_len else 1.0          # burstiness
    doc_uniform = cv < 0.35 and len(sents) >= 4

    ttr_doc = len(set(words_all)) / wc if wc else 1.0

    results: list[SentenceResult] = []
    for s, n in zip(sents, lengths):
        low = s.lower()
        z, reasons = BIAS, []
        hits = [p for p in STOCK_PHRASES if p in low]
        if hits and "stock_phrases" in active:
            z += active["stock_phrases"] * min(len(hits), 2)
            reasons.append(f"Stock phrase: '{hits[0]}'")
        if doc_uniform and "uniform_length" in active and abs(n - mean_len) < 0.25 * mean_len:
            z += active["uniform_length"]
            reasons.append("Sentence length very close to the document average")
        personal = re.search(r"\b(i|my|me|we|our)\b", low) or "'" in s and re.search(r"\w'(t|s|re|ve|ll|d|m)\b", low)
        if not personal and "no_personal_voice" in active:
            z += active["no_personal_voice"]
            reasons.append("No first person or contractions")
        w = _words(s)
        if len(w) >= 8 and "simple_vocabulary" in active:
            ttr = len(set(w)) / len(w)
            if ttr < 0.75 or ttr_doc < 0.45:
                z += active["simple_vocabulary"]
                reasons.append("Repetitive / simple vocabulary")
        results.append(SentenceResult(s, _sigmoid(z), reasons))

    scores = [r.score for r in results] or [0.5]
    score = sum(scores) / len(scores)

    # Bootstrap confidence interval over sentences, widened for short texts.
    rng = random.Random(seed)
    boots = sorted(sum(rng.choice(scores) for _ in scores) / len(scores) for _ in range(500))
    lo, hi = boots[int(0.05 * 500)], boots[int(0.95 * 500) - 1]
    shortness = max(0.0, (300 - wc) / 300) * 0.15
    lo, hi = max(0.0, lo - shortness), min(1.0, hi + shortness)

    if wc < MIN_WORDS:
        band, why = "inconclusive", f"Text is too short ({wc} words; minimum {MIN_WORDS})."
    elif hi - lo > MAX_CI_WIDTH:
        band, why = "inconclusive", "Confidence range is too wide to say anything useful."
    elif lo < INCONCLUSIVE_HIGH and hi > INCONCLUSIVE_LOW and INCONCLUSIVE_LOW <= score <= INCONCLUSIVE_HIGH:
        band, why = "inconclusive", "Score falls in the inconclusive band."
    elif score > INCONCLUSIVE_HIGH and lo > 0.5:
        band, why = "ai_indicators", "Several AI-associated patterns; range stays above 50%."
    elif score < INCONCLUSIVE_LOW and hi < 0.5:
        band, why = "likely_human", "Few AI-associated patterns; range stays below 50%."
    else:
        band, why = "inconclusive", "Range crosses 50%, so the tool cannot lean either way."

    note = None
    if fairness_guard:
        note = "Fairness guard ON: the 'simple vocabulary' signal is ignored."
    elif ttr_doc < 0.45:
        note = ("Warning: this text has low word variety. Detectors flag such text "
                "far more often for non-native English writers (Liang et al., 2023).")

    return Result(score, lo, hi, band, why, results, wc, sorted(active), note)
