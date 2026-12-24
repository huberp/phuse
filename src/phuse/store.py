"""SQLite store: chunks, FTS5 full-text index, embeddings, relationship edges."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import numpy as np

from .citations import ANCHOR_RELS, SERVES_REL
from .prose import definition_anchor

SCHEMA = """
CREATE TABLE IF NOT EXISTS files( -- D-PHUSE-24: the per-file sha256 is the incrementality basis
    path TEXT PRIMARY KEY,
    sha256 TEXT NOT NULL, -- skip-on-unchanged basis (D-PHUSE-24)
    indexed_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chunks( -- D-PHUSE-2: the chunk model; symbol is the join handle for edges, aliases, expansion (REQ-QUERY-3)
    id INTEGER PRIMARY KEY,
    path TEXT NOT NULL REFERENCES files(path), -- immediate FK: parent row must exist first (D-PHUSE-28)
    line_start INTEGER NOT NULL,
    line_end INTEGER NOT NULL,
    kind TEXT NOT NULL,
    symbol TEXT NOT NULL, -- join handle (REQ-QUERY-3)
    context TEXT NOT NULL,
    signature TEXT NOT NULL,
    doc_comment TEXT NOT NULL DEFAULT '',
    text TEXT NOT NULL,
    embed_text TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_chunks_path ON chunks(path);
CREATE INDEX IF NOT EXISTS idx_chunks_symbol ON chunks(symbol);
CREATE TABLE IF NOT EXISTS embeddings( -- D-PHUSE-10: 1:1 with chunks; vec is float32 L2-normalized, so cosine is a dot product
    chunk_id INTEGER PRIMARY KEY REFERENCES chunks(id), -- orphan insert rejected (D-PHUSE-28)
    vec BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS edges( -- D-PHUSE-22: src/dst reference symbols, not chunk rows — externals have no row (D-PHUSE-21)
    src TEXT NOT NULL,
    dst TEXT NOT NULL,
    rel TEXT NOT NULL,
    path TEXT NOT NULL,
    PRIMARY KEY(src, dst, rel, path) -- per-file replacement + dedup (D-PHUSE-15)
);
CREATE INDEX IF NOT EXISTS idx_edges_src ON edges(src);
CREATE INDEX IF NOT EXISTS idx_edges_dst ON edges(dst);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5( -- D-PHUSE-9: the rowid must equal chunks.id or FTS hits dangle (REQ-QUERY-1)
    symbol, signature, doc_comment, text
);
CREATE TABLE IF NOT EXISTS vocab( -- D-PHUSE-16: rebuilt from stored chunks only, no re-embedding (REQ-CORRECTION-4)
    word TEXT PRIMARY KEY
);
CREATE TABLE IF NOT EXISTS chunk_aliases( -- D-PHUSE-18: fallback fires only when the exact symbol lookup misses (REQ-QUERY-3)
    chunk_id INTEGER NOT NULL REFERENCES chunks(id), -- orphan insert rejected (D-PHUSE-28)
    alias TEXT NOT NULL,
    PRIMARY KEY(chunk_id, alias)
);
CREATE INDEX IF NOT EXISTS idx_aliases_alias ON chunk_aliases(alias);
CREATE TABLE IF NOT EXISTS meta( -- D-PHUSE-30: records the embedder that produced the stored vectors
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""

_TOKEN_RE = __import__("re").compile(r"[A-Za-z_][A-Za-z0-9_]*")
_PART_RE = __import__("re").compile(r"[A-Z]+(?![a-z])|[A-Za-z][a-z0-9]*")

# children first, so dropping passes with PRAGMA foreign_keys=ON
_DROP_ALL = """
DROP TABLE IF EXISTS chunks_fts;
DROP TABLE IF EXISTS chunk_aliases;
DROP TABLE IF EXISTS meta;
DROP TABLE IF EXISTS vocab;
DROP TABLE IF EXISTS edges;
DROP TABLE IF EXISTS embeddings;
DROP TABLE IF EXISTS chunks;
DROP TABLE IF EXISTS files;
"""


def _vocab_tokens(text: str) -> set[str]:
    out = set()
    for raw in _TOKEN_RE.findall(text or ""):
        out.add(raw.lower())
        for part in _PART_RE.findall(raw):
            if len(part) >= 3:
                out.add(part.lower())
    return out


class Store:
    # implements: REQ-INDEXING-5, REQ-ROBUSTNESS-1, REQ-ROBUSTNESS-2, REQ-RELATIONSHIPS-6
    # implements: D-PHUSE-9, D-PHUSE-11, D-PHUSE-22, D-PHUSE-28
    def __init__(self, db_path: Path | str):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.execute("PRAGMA journal_mode=WAL")
        # declarative integrity for the three keyed relations
        self.conn.execute("PRAGMA foreign_keys=ON")
        cols = {row[1] for row in self.conn.execute("PRAGMA table_info(edges)").fetchall()}
        if cols and "path" not in cols:
            self.conn.execute("DROP TABLE edges")
        self.conn.executescript(SCHEMA)
        # SQLite cannot add FKs via ALTER: a pre-FK database is derived data, so rebuild it
        if not self.conn.execute("PRAGMA foreign_key_list(chunks)").fetchall():
            self.conn.executescript(_DROP_ALL)
            self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self):
        self.conn.close()

    def meta_get(self, key: str, default: str | None = None) -> str | None:
        row = self.conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return row[0] if row else default

    def meta_set(self, key: str, value: str):
        self.conn.execute(
            "INSERT INTO meta(key, value) VALUES (?, ?)"
            " ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
        self.conn.commit()

    def file_hash(self, path: str) -> str | None:
        row = self.conn.execute("SELECT sha256 FROM files WHERE path = ?", (path,)).fetchone()
        return row[0] if row else None

    def all_file_hashes(self) -> dict[str, str]:
        return dict(self.conn.execute("SELECT path, sha256 FROM files").fetchall())

    def known_types(self) -> dict[str, list[str]]:
        rows = self.conn.execute(
            "SELECT DISTINCT symbol FROM chunks WHERE kind IN ('class', 'struct', 'enum')"
        ).fetchall()
        mapping: dict[str, list[str]] = {}
        for (symbol,) in rows:
            mapping.setdefault(symbol, []).append(symbol)
            simple = symbol.split("::")[-1]
            if simple != symbol:
                mapping.setdefault(simple, []).append(symbol)
        return mapping

    # implements: REQ-ROBUSTNESS-2, REQ-MODELSELECTION-5, D-PHUSE-28, D-PHUSE-30
    def replace_file(self, path: str, sha256: str, indexed_at: str, chunks, vectors, edges, embedder_id: str | None = None):
        cur = self.conn.cursor()
        cur.execute("BEGIN")
        try:
            # bind the stored vectors to the embedder that produced them,
            # written once when the first vectors are stored
            if embedder_id is not None and self.meta_get("embedder") is None:
                cur.execute("INSERT INTO meta(key, value) VALUES ('embedder', ?)", (embedder_id,))
            old = cur.execute("SELECT id FROM chunks WHERE path = ?", (path,)).fetchall()
            for (chunk_id,) in old:
                cur.execute("DELETE FROM chunks_fts WHERE rowid = ?", (chunk_id,))
                cur.execute("DELETE FROM embeddings WHERE chunk_id = ?", (chunk_id,))
                cur.execute("DELETE FROM chunk_aliases WHERE chunk_id = ?", (chunk_id,))
            cur.execute("DELETE FROM chunks WHERE path = ?", (path,))
            cur.execute("DELETE FROM edges WHERE path = ?", (path,))
            cur.execute("DELETE FROM files WHERE path = ?", (path,))
            # files first: chunks.path references files(path), so the parent must exist
            # before the chunk inserts (immediate FK)
            cur.execute("INSERT INTO files(path, sha256, indexed_at) VALUES (?,?,?)", (path, sha256, indexed_at))
            for chunk, vec in zip(chunks, vectors):
                cur.execute(
                    "INSERT INTO chunks(path, line_start, line_end, kind, symbol, context,"
                    " signature, doc_comment, text, embed_text) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (
                        chunk.path, chunk.line_start, chunk.line_end, chunk.kind, chunk.symbol,
                        json.dumps(chunk.context), chunk.signature, chunk.doc_comment,
                        chunk.text, chunk.embed_text,
                    ),
                )
                chunk_id = cur.lastrowid
                cur.execute(
                    "INSERT INTO embeddings(chunk_id, vec) VALUES (?, ?)",
                    (chunk_id, np.asarray(vec, dtype=np.float32).tobytes()),
                )
                cur.execute(
                    "INSERT INTO chunks_fts(rowid, symbol, signature, doc_comment, text)"
                    " VALUES (?,?,?,?,?)",
                    (chunk_id, chunk.symbol, chunk.signature, chunk.doc_comment, chunk.text),
                )
                for alias in getattr(chunk, "aliases", []):
                    cur.execute(
                        "INSERT OR IGNORE INTO chunk_aliases(chunk_id, alias) VALUES (?,?)",
                        (chunk_id, alias),
                    )
            for src, dst, rel in edges:
                cur.execute(
                    "INSERT OR IGNORE INTO edges(src, dst, rel, path) VALUES (?,?,?,?)",
                    (src, dst, rel, path),
                )
            cur.execute("COMMIT")
        except Exception:
            cur.execute("ROLLBACK")
            raise

    def delete_file(self, path: str):
        self.replace_file(path, "-", "-", [], [], [])
        self.conn.execute("DELETE FROM files WHERE path = ?", (path,))
        self.conn.commit()

    def prune_missing(self, present_paths: set[str]):
        rows = self.conn.execute("SELECT path FROM files").fetchall()
        for (path,) in rows:
            if path not in present_paths:
                self.delete_file(path)

    # implements: REQ-QUERY-1, REQ-QUERY-8, D-PHUSE-59
    def search_fts(self, query: str, k: int) -> list[tuple[int, float]]:
        terms = [t for t in __import__("re").findall(r"\w+", query) if t]
        if not terms:
            return []
        match = " OR ".join(f'"{t}"*' for t in terms)
        try:
            rows = self.conn.execute(
                "SELECT rowid, bm25(chunks_fts) FROM chunks_fts WHERE chunks_fts MATCH ?"
                " ORDER BY bm25(chunks_fts) LIMIT ?",
                (match, k),
            ).fetchall()
        except Exception:
            return []
        return [(rowid, -rank) for rowid, rank in rows]

    # implements: REQ-QUERY-1, D-PHUSE-10
    def load_vectors(self) -> tuple[np.ndarray, list[int]]:
        rows = self.conn.execute("SELECT chunk_id, vec FROM embeddings").fetchall()
        if not rows:
            return np.zeros((0, 1), dtype=np.float32), []
        ids = [r[0] for r in rows]
        mat = np.vstack([np.frombuffer(r[1], dtype=np.float32) for r in rows])
        return mat, ids

    def get_chunk(self, chunk_id: int) -> dict | None:
        row = self.conn.execute(
            "SELECT id, path, line_start, line_end, kind, symbol, context, text FROM chunks"
            " WHERE id = ?",
            (chunk_id,),
        ).fetchone()
        if row is None:
            return None
        return {
            "id": row[0], "path": row[1], "line_start": row[2], "line_end": row[3],
            "kind": row[4], "symbol": row[5], "context": json.loads(row[6]), "text": row[7],
        }

    # implements: REQ-QUERY-3, REQ-PROSE-3, D-PHUSE-18
    def chunks_for_symbol(self, symbol: str, limit: int = 1) -> list[dict]:
        rows = self.conn.execute(
            "SELECT id FROM chunks WHERE symbol = ? ORDER BY id LIMIT ?", (symbol, limit)
        ).fetchall()
        if not rows:
            rows = self.conn.execute(
                "SELECT chunk_id FROM chunk_aliases WHERE alias = ? ORDER BY chunk_id LIMIT ?",
                (symbol, limit),
            ).fetchall()
        return [self.get_chunk(r[0]) for r in rows]

    # implements: REQ-RELATIONSHIPS-7, REQ-RELATIONSHIPS-9, REQ-GRAPHEXPORT-6, D-PHUSE-45
    def anchor_definition_id(self, anchor: str) -> int | None:
        rows = self.conn.execute(
            "SELECT c.id, c.path, c.signature FROM chunk_aliases a JOIN chunks c ON c.id = a.chunk_id"
            " WHERE a.alias = ? AND c.kind = 'section'", (anchor,))
        target = None
        for chunk_id, path, signature in rows:
            if definition_anchor(path, signature) != anchor:
                continue
            if target is not None:
                return None
            target = chunk_id
        return target

    # implements: REQ-RELATIONSHIPS-3, REQ-RELATIONSHIPS-7, REQ-RELATIONSHIPS-9, D-PHUSE-45, D-PHUSE-58
    def neighbors(self, symbol: str, chunk_id: int) -> list[tuple[str, str, bool]]:
        """Return (other, rel, outgoing) edges for a hit.

        Anchor endpoints match the defining chunk id, not the hit's symbol.
        """
        simple = symbol.split("::")[-1]
        heading = self.conn.execute(
            "SELECT path, signature FROM chunks WHERE id = ? AND kind = 'section'",
            (chunk_id,)).fetchone()
        anchor = definition_anchor(*heading) if heading else None
        if anchor is not None and self.anchor_definition_id(anchor) != chunk_id:
            anchor = None
        rows = self.conn.execute(
            "SELECT src, dst, rel FROM edges WHERE (src IN (?, ?) AND rel != ?)"
            " OR (dst IN (?, ?) AND rel NOT IN (?, ?, ?))"
            " OR (dst = ? AND rel IN (?, ?, ?)) OR (src = ? AND rel = ?)",
            (symbol, simple, SERVES_REL, symbol, simple, *ANCHOR_RELS,
             anchor, *ANCHOR_RELS, anchor, SERVES_REL),
        ).fetchall()
        out = []
        for src, dst, rel in rows:
            if src in (symbol, simple) or (src == anchor and rel == SERVES_REL):
                out.append((dst, rel, True))
            else:
                out.append((src, rel, False))
        return out

    def rebuild_vocab(self) -> int:
        rows = self.conn.execute("SELECT symbol, text FROM chunks").fetchall()
        words: set[str] = set()
        for symbol, text in rows:
            words |= _vocab_tokens(symbol)
            words |= _vocab_tokens(text)
        self.conn.execute("DELETE FROM vocab")
        self.conn.executemany("INSERT OR IGNORE INTO vocab(word) VALUES (?)", ((w,) for w in sorted(words)))
        self.conn.commit()
        return len(words)

    def vocabulary(self) -> set[str]:
        return {r[0] for r in self.conn.execute("SELECT word FROM vocab")}

    def counts(self) -> dict:
        return {
            "files": self.conn.execute("SELECT COUNT(*) FROM files").fetchone()[0],
            "chunks": self.conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0],
            "edges": self.conn.execute("SELECT COUNT(*) FROM edges").fetchone()[0],
            "vocab": self.conn.execute("SELECT COUNT(*) FROM vocab").fetchone()[0],
        }
