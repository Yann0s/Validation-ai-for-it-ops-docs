#!/usr/bin/env python3
"""Indexation du corpus dans Postgres.

    python3 rag/index.py              # incrémental
    python3 rag/index.py --full       # réindexation complète (après changement de modèle)
    python3 rag/index.py --dry-run    # ce qui serait fait, sans appel d'API
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import db
from config import DOCS, ROOT, EMBED_MODEL
from doclib import chunk_document
from embed import embed_texts, embedding_text


def git_sha() -> str:
    try:
        return subprocess.check_output(
            ["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        return "unknown"


def collect():
    """Corpus indexé : docs/, décisions et incidents du journal, et lab.yaml.

    `journal/prompts/` est volontairement exclu : volume et contenu personnel sans valeur
    de référence pour un agent qui cherche une procédure.
    """
    pages = {}
    for path in sorted(DOCS.rglob("*.md")):
        rel = path.relative_to(ROOT).as_posix()
        pages[rel] = chunk_document(path.read_text(encoding="utf-8"), rel)

    for sub in ("decisions", "incidents"):
        for path in sorted((ROOT / "journal" / sub).glob("*.md")):
            rel = path.relative_to(ROOT).as_posix()
            pages[rel] = chunk_document(path.read_text(encoding="utf-8"), rel)

    lab = ROOT / "lab.yaml"
    if lab.exists():
        text = "# Inventaire du lab\n\n```yaml\n" + lab.read_text(encoding="utf-8") + "\n```\n"
        pages["lab.yaml"] = chunk_document(text, "lab.yaml")

    return pages


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    created = db.ensure_database()
    if created:
        print(f"base créée : {db.PG['dbname']}")

    pages = collect()
    total = sum(len(chunks) for chunks in pages.values())

    with db.connect() as conn:
        db.init_schema(conn)
        if args.full and not args.dry_run:
            conn.execute("truncate chunk")
            conn.commit()
            print("table chunk vidée (--full)")

        known = db.existing_shas(conn)
        pending = [chunk for chunks in pages.values() for chunk in chunks if chunk.sha not in known]

        print(f"{len(pages)} pages · {total} chunks · {len(pending)} à indexer")
        if args.dry_run:
            for chunk in pending[:10]:
                print(f"  + {chunk.citation} ({len(chunk.body)} car.)")
            return 0

        new = 0
        deleted = 0
        usage = {"tokens": 0, "cost": 0.0, "batches": 0}

        if pending:
            vectors, usage = embed_texts([embedding_text(chunk) for chunk in pending])
            rows = [
                {
                    "path": chunk.path,
                    "heading_path": chunk.heading_path,
                    "anchor": chunk.anchor,
                    "visibility": chunk.visibility,
                    "status": chunk.status,
                    "sha": chunk.sha,
                    "body": chunk.body,
                    "embedding": db.to_sql_vector(vector),
                }
                for chunk, vector in zip(pending, vectors)
            ]
            new = db.upsert_chunks(conn, rows)

        touched = 0
        for path, chunks in pages.items():
            deleted += db.prune_page(conn, path, [chunk.sha for chunk in chunks])
            if chunks:
                touched += db.refresh_page_meta(conn, path, chunks[0].visibility, chunks[0].status)

        db.record_run(conn, git_sha(), total, new, deleted, "ok")
        row = db.stats(conn)

    print(f"indexés    : {new}")
    print(f"supprimés  : {deleted}  (statuts rafraîchis : {touched})")
    print(f"en base    : {row['chunks']} chunks, {row['pages']} pages, {row['missing_embedding']} sans vecteur")
    print(f"embeddings : {EMBED_MODEL}, {usage['tokens']} tokens, {usage['cost']:.8f} $, {usage['batches']} lot(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())