"""Hybrid retrieval: FTS5 (BM25) + vector cosine, RRF fusion, graph expansion,
typo-tolerant query correction."""

from __future__ import annotations

import re

import numpy as np

from .citations import CITATION_RELS, SERVES_REL
from .store import Store

RRF_K = 60
# one-hop neighbors rank at half the source score
EXPAND_SCORE_FACTOR = 0.5
MIN_CORRECT_TOKEN_LEN = 4
MIN_SHARED_TRIGRAMS = 2

_WORD_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]+")


def damerau_levenshtein(a: str, b: str) -> int:
    la, lb = len(a), len(b)
    d = [[0] * (lb + 1) for _ in range(la + 1)]
    for i in range(la + 1):
        d[i][0] = i
    for j in range(lb + 1):
        d[0][j] = j
    for i in range(1, la + 1):
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[la][lb]


def _max_edit_distance(token_len: int) -> int:
    if token_len <= 5:
        return 1
    if token_len <= 9:
        return 2
    return 3


def _trigrams(word: str) -> set[str]:
    return {word[i : i + 3] for i in range(len(word) - 2)}


def correct_token(token: str, vocab_words: list[tuple[str, set[str]]], vocab_set: set[str]) -> str | None:
    t = token.lower()
    if len(t) < MIN_CORRECT_TOKEN_LEN or t in vocab_set:
        return None
    tgrams = _trigrams(t)
    if not tgrams:
        return None
    limit = _max_edit_distance(len(t))
    best: tuple[int, int, str] | None = None
    for word, wgrams in vocab_words:
        if abs(len(word) - len(t)) > limit:
            continue
        if len(wgrams & tgrams) < MIN_SHARED_TRIGRAMS:
            continue
        dist = damerau_levenshtein(t, word)
        if dist > limit:
            continue
        key = (dist, len(word), word)
        if best is None or key < best:
            best = key
    return best[2] if best else None


# implements: REQ-CORRECTION-1 to REQ-CORRECTION-4, D-PHUSE-16
def detect_corrections(query: str, vocab: set[str]) -> dict[str, str]:
    vocab_set = {w.lower() for w in vocab}
    candidates = [
        token for token in _WORD_RE.findall(query)
        if len(token.lower()) >= MIN_CORRECT_TOKEN_LEN and token.lower() not in vocab_set
    ]
    if not candidates:
        return {}
    vocab_words = [(w, _trigrams(w)) for w in vocab_set if len(w) >= MIN_CORRECT_TOKEN_LEN]
    corrections: dict[str, str] = {}
    for token in candidates:
        if token in corrections:
            continue
        fixed = correct_token(token, vocab_words, vocab_set)
        if fixed and fixed != token.lower():
            corrections[token] = fixed
    return corrections


def _apply_corrections(query: str, corrections: dict[str, str]) -> str:
    def repl(match: re.Match) -> str:
        return corrections.get(match.group(0), match.group(0))

    return _WORD_RE.sub(repl, query)


# implements: REQ-QUERY-6, D-PHUSE-19
def _kind_match(chunk_kind: str, kind: str) -> bool:
    if kind == "all":
        return True
    if kind == "spec":
        return chunk_kind == "section"
    return chunk_kind != "section"


def _cosine_scores(query_vec: np.ndarray, mat: np.ndarray, ids: list[int]) -> dict[int, float]:
    if mat.shape[0] == 0:
        return {}
    sims = mat @ query_vec
    return dict(zip(ids, sims.tolist()))


# implements: REQ-QUERY-1, D-PHUSE-12
def _rrl_fuse(rankings: list[list[int]]) -> dict[int, float]:
    scores: dict[int, float] = {}
    for ranking in rankings:
        for rank, chunk_id in enumerate(ranking):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (RRF_K + rank + 1)
    return scores


# implements: REQ-QUERY-1, REQ-QUERY-7, REQ-QUERY-8, REQ-QUERY-9, REQ-RELATIONSHIPS-3
# implements: REQ-RELATIONSHIPS-4, REQ-CORRECTION-5, D-PHUSE-13, D-PHUSE-32, D-PHUSE-33
# implements: REQ-RELATIONSHIPS-7, REQ-RELATIONSHIPS-9, D-PHUSE-45, D-PHUSE-58
class Searcher:
    def __init__(self, store: Store, embedder):
        self.store = store
        self.embedder = embedder

    def search(self, query: str, k: int = 10, expand: bool = True, correct: bool = True,
               kind: str = "all", min_sim: float | None = None) -> tuple[list[dict], dict[str, str]]:
        corrections = detect_corrections(query, self.store.vocabulary()) if correct else {}
        if corrections:
            query = _apply_corrections(query, corrections)
        if min_sim is None:
            min_sim = getattr(self.embedder, "min_sim", 0.0)
        fused, cos, fts_ids = self._ranking(query, k)
        ordered = sorted(fused.items(), key=lambda kv: -kv[1])

        results = []
        seen_symbols: set[str] = set()
        max_score = ordered[0][1] if ordered else 1.0
        for chunk_id, score in ordered:
            if len(results) >= k:
                break
            sim = cos.get(chunk_id, 0.0)
            # FTS-matched results bypass the threshold; vector-only
            # results below it are dropped before the top-k cut
            if chunk_id not in fts_ids and sim < min_sim:
                continue
            chunk = self.store.get_chunk(chunk_id)
            if chunk is None or not _kind_match(chunk["kind"], kind):
                continue
            results.append({
                **chunk,
                "score": round(score / max_score, 4) if max_score > 0 else 0.0,
                "sim": round(sim, 4),
                "via": None,
                "corrections": dict(corrections),
            })
            seen_symbols.add(chunk["symbol"])

        if expand:
            seen_ids = {r["id"] for r in results}
            extra = []
            for res in results:
                for other, rel, outgoing in self.store.neighbors(res["symbol"], res["id"]):
                    anchor_endpoint = rel == SERVES_REL or (outgoing and rel in CITATION_RELS)
                    if anchor_endpoint:
                        chunk_id = self.store.anchor_definition_id(other)
                        if chunk_id is None:
                            continue
                        definition = self.store.get_chunk(chunk_id)
                        if definition is None:
                            continue
                        neighbors = [definition]
                    else:
                        neighbors = self.store.chunks_for_symbol(other)
                    for nchunk in neighbors:
                        if nchunk["id"] in seen_ids:
                            continue
                        if not anchor_endpoint and nchunk["symbol"] in seen_symbols:
                            continue
                        if not _kind_match(nchunk["kind"], kind):
                            continue
                        seen_ids.add(nchunk["id"])
                        seen_symbols.add(nchunk["symbol"])
                        # render the stored edge direction, so an upward pull
                        # reads parent --contains--> child, never inverted
                        if outgoing:
                            via = f"{res['symbol']} --{rel}--> {other}"
                        else:
                            via = f"{other} --{rel}--> {res['symbol']}"
                        extra.append({
                            **nchunk,
                            "score": round(res["score"] * EXPAND_SCORE_FACTOR, 4),
                            # expansion shows its own raw cosine, unfiltered
                            "sim": round(cos.get(nchunk["id"], 0.0), 4),
                            "via": via,
                            "corrections": dict(corrections),
                        })
            extra.sort(key=lambda r: -r["score"])
            results.extend(extra[:k])

        results.sort(key=lambda r: -r["score"])
        for r in results:
            r["snippet"] = r.pop("text", "")[:400]
        return results, corrections

    def _ranking(self, query: str, k: int) -> tuple[dict[int, float], dict[int, float], set[int]]:
        fts_hits = self.store.search_fts(query, k * 4)
        fts_ranking = [chunk_id for chunk_id, _ in fts_hits]

        query_vec = self.embedder.embed_query([query])[0]
        mat, ids = self.store.load_vectors()
        cos = _cosine_scores(query_vec, mat, ids)
        vec_ranking = [cid for cid, _ in sorted(cos.items(), key=lambda kv: -kv[1])][: k * 4]

        fused = _rrl_fuse([fts_ranking, vec_ranking])
        return fused, cos, set(fts_ranking)


def search(repo_store: Store, embedder, query: str, k: int = 10, expand: bool = True,
           correct: bool = True, kind: str = "all", min_sim: float | None = None) -> tuple[list[dict], dict[str, str]]:
    return Searcher(repo_store, embedder).search(query, k=k, expand=expand, correct=correct,
                                                 kind=kind, min_sim=min_sim)
