"""Find the runbooks that best match an alert, using BM25.

BM25 is the classic search-engine formula. A word counts for more when it is rare across all runbooks,
and repeating it in one runbook helps less each time. For a few dozen runbooks full of exact terms like
"OOMKilled" it is accurate, instant, free and explainable. See docs/decisions/0002 for why there is no
vector database here.
"""

from __future__ import annotations

import heapq
import math
import re
from collections import Counter, defaultdict

from .models import Candidate
from .runbooks import Runbook

# How much a word counts depending on where it appears in the runbook.
FIELD_WEIGHTS = {"title": 3, "keywords": 3, "symptoms": 2, "body": 1}

# Standard BM25 settings: K1 controls how fast repeats stop helping, B how much long documents are penalised.
K1 = 1.2
B = 0.75

# Below this score we say "no match" instead of guessing. On the dev split the weakest right answer scores
# 5.75 and the strongest wrong one 3.97, so this sits between them. The test split was not used to pick it.
MIN_SCORE = 5.0

_STOP_WORDS = frozenset(
    "a an and are as at be been by for from has have in is it its more no not of on or over than that the "
    "this to too was were when which while will with namespace prod production cluster service app".split()
)


def tokenize(text: str) -> list[str]:
    """Split text into lowercase words. "KubePodCrashLooping" also yields kube, pod, crash and looping."""
    tokens = []
    for word in re.findall(r"[A-Za-z0-9]+", text):
        tokens.append(word.lower())
        pieces = re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+", word)
        if len(pieces) > 1:
            tokens.extend(piece.lower() for piece in pieces)
    return [_stem(t) for t in tokens if t not in _STOP_WORDS and len(t) > 1]


def _stem(word: str) -> str:
    """Trim simple plurals so "certificates" matches "certificate". Deliberately not a full stemmer."""
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


class RunbookIndex:
    """An inverted index: for each word, which runbooks contain it and how strongly."""

    def __init__(self, runbooks: list[Runbook], field_weights: dict[str, int] = FIELD_WEIGHTS) -> None:
        self.runbooks = {r.id: r for r in runbooks}
        self._postings: dict[str, dict[str, int]] = defaultdict(dict)
        self._lengths: dict[str, int] = {}

        for runbook in runbooks:
            weighted: Counter[str] = Counter()
            fields = {
                "title": runbook.title,
                "keywords": " ".join(runbook.keywords),
                "symptoms": runbook.symptoms,
                "body": runbook.body,
            }
            for field, text in fields.items():
                for token in tokenize(text):
                    weighted[token] += field_weights.get(field, 0)
            self._lengths[runbook.id] = weighted.total()
            for token, count in weighted.items():
                if count:
                    self._postings[token][runbook.id] = count

        self._average_length = sum(self._lengths.values()) / len(self._lengths)

    def search(self, query: str, top_k: int = 3, min_score: float = MIN_SCORE) -> list[Candidate]:
        scores: dict[str, float] = defaultdict(float)
        for token in set(tokenize(query)):
            matches = self._postings.get(token, {})
            if not matches:
                continue
            rarity = math.log(1 + (len(self.runbooks) - len(matches) + 0.5) / (len(matches) + 0.5))
            for runbook_id, count in matches.items():
                length_penalty = 1 - B + B * self._lengths[runbook_id] / self._average_length
                scores[runbook_id] += rarity * count * (K1 + 1) / (count + K1 * length_penalty)

        # A heap finds the top k without sorting everything.
        best = heapq.nlargest(top_k, scores.items(), key=lambda item: item[1])
        return [
            Candidate(runbook_id=rid, title=self.runbooks[rid].title, score=round(score, 2))
            for rid, score in best
            if score >= min_score
        ]
