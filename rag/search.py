"""Recherche hybride : BM25 français + similarité exacte, fusion RRF, expansion de liens."""

from __future__ import annotations

import math
import re
import sys
from typing import Iterable


WIKILINK = re.compile(r"\[\[([^\]\|#]+)(?:#[^\]\|]+)?(?:\|[^\]]+)?\]\]")
from db import to_sql_vector as db_literal  # noqa: E402

SCOPE_SQL = {"all": ["public", "private"], "public": ["public"], "private": ["private"]}


def cosine(a: list[float], b: list[float]) -> float:
    if not a or not b:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def lexical(conn, query: str, scopes: list[str], limit: int = 50):
    return conn.execute(
        """
        select id, path, heading_path, anchor, body, visibility, status, embedding,
               ts_rank_cd(tsv, websearch_to_tsquery('french', %(q)s)) as rank
        from chunk
        where tsv @@ websearch_to_tsquery('french', %(q)s)
          and visibility = any(%(scopes)s)
        order by rank desc
        limit %(limit)s
        """,
        {"q": query, "scopes": scopes, "limit": limit},
    ).fetchall()


def semantic(conn, vector: list[float], scopes: list[str], limit: int = 50):
    """Plus proches voisins par distance cosinus, via l'index HNSW de pgvector."""
    rows = conn.execute(
        """
        select id, path, heading_path, anchor, body, visibility, status,
               1 - (embedding <=> %(v)s::vector) as similarity
        from chunk
        where embedding is not null and visibility = any(%(scopes)s)
        order by embedding <=> %(v)s::vector
        limit %(limit)s
        """,
        {"v": db_literal(vector), "scopes": scopes, "limit": limit},
    ).fetchall()
    return [(row, row["similarity"]) for row in rows]


def _citation(row) -> str:
    anchor = row["anchor"]
    return f"{row['path']}#{anchor}" if anchor else row["path"]


def expand(conn, rows, extra: int = 4):
    """Un saut de wikilink depuis les meilleures pages : la carte locale du corpus."""
    seen = {row["path"] for row in rows}
    targets: list[str] = []
    for row in rows[:3]:
        for match in WIKILINK.finditer(row["body"]):
            target = match.group(1).strip()
            if not target.startswith("http"):
                targets.append(target)

    added = []
    for target in targets:
        if "/" in target:
            candidate = f"docs/{target}.md"
        else:
            hit = conn.execute(
                "select path from chunk where path like %s limit 1", (f"%/{target}.md",)
            ).fetchone()
            candidate = hit["path"] if hit else None
        if not candidate or candidate in seen:
            continue
        page = conn.execute(
            "select id, path, heading_path, anchor, body, visibility, status"
            " from chunk where path = %s order by id limit 1",
            (candidate,),
        ).fetchone()
        if page:
            added.append(page)
            seen.add(candidate)
        if len(added) >= extra:
            break
    return added


def search(conn, query: str, k: int = 8, scope: str = "all", with_expansion: bool = True):
    scopes = SCOPE_SQL.get(scope, SCOPE_SQL["all"])
    from embed import embed_texts

    degraded = False
    try:
        vector, _usage = embed_texts([query])
    except Exception as error:  # panne d'API : on continue en lexical seul
        print(f"[rag] embeddings indisponibles, repli BM25 : {type(error).__name__}", file=sys.stderr)
        vector = None
        degraded = True

    lex = lexical(conn, query, scopes)
    sem = semantic(conn, vector[0], scopes) if vector else []

    scores: dict[int, float] = {}
    rows: dict[int, dict] = {}
    origins: dict[int, set] = {}

    for rank, row in enumerate(lex, start=1):
        scores[row["id"]] = scores.get(row["id"], 0.0) + 1.0 / (60 + rank)
        rows[row["id"]] = row
        origins.setdefault(row["id"], set()).add("bm25")
    for rank, (row, _sim) in enumerate(sem, start=1):
        scores[row["id"]] = scores.get(row["id"], 0.0) + 1.0 / (60 + rank)
        rows.setdefault(row["id"], row)
        origins.setdefault(row["id"], set()).add("vector")

    # plafond de 2 chunks par page : sans lui, une page bavarde occupe tout le top-k
    # et masque la page qui répond vraiment (mesuré : recall@5 0,85 → 0,95).
    ordered = []
    per_page: dict[str, int] = {}
    for chunk_id, score in sorted(scores.items(), key=lambda item: item[1], reverse=True):
        path = rows[chunk_id]["path"]
        if per_page.get(path, 0) >= 2:
            continue
        per_page[path] = per_page.get(path, 0) + 1
        ordered.append((chunk_id, score))
        if len(ordered) >= k:
            break
    results = [
        {
            "path": rows[chunk_id]["path"],
            "heading_path": rows[chunk_id]["heading_path"],
            "anchor": rows[chunk_id]["anchor"],
            "citation": _citation(rows[chunk_id]),
            "visibility": rows[chunk_id]["visibility"],
            "status": rows[chunk_id]["status"],
            "score": round(score, 6),
            "origins": sorted(origins[chunk_id]),
            "degraded": degraded,
            "snippet": rows[chunk_id]["body"][:400],
        }
        for chunk_id, score in ordered
    ]

    if with_expansion and results:
        neighbours = expand(conn, [rows[chunk_id] for chunk_id, _ in ordered])
        for row in neighbours:
            results.append(
                {
                    "path": row["path"],
                    "heading_path": row["heading_path"],
                    "anchor": row["anchor"],
                    "citation": _citation(row),
                    "visibility": row["visibility"],
                    "status": row["status"],
                    "score": 0.0,
                    "origins": ["lien"],
                    "degraded": degraded,
                    "snippet": row["body"][:400],
                }
            )
    return results