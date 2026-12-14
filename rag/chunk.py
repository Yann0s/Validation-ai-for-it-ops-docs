#!/usr/bin/env python3
"""Analyse du découpage documentaire, sans base ni réseau.

    python3 rag/chunk.py                 # statistiques sur docs/
    python3 rag/chunk.py --show 3        # aperçu de trois chunks
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from doclib import chunk_document  # noqa: E402


def load(docs_root: Path):
    chunks = []
    for path in sorted(docs_root.rglob("*.md")):
        rel = path.relative_to(ROOT).as_posix()
        chunks.extend(chunk_document(path.read_text(encoding="utf-8"), rel))
    return chunks


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--show", type=int, default=0)
    parser.add_argument("--docs", default=str(ROOT / "docs"))
    args = parser.parse_args()

    chunks = load(Path(args.docs))
    sizes = sorted(len(c.body) for c in chunks)
    if not chunks:
        print("aucun chunk")
        return 1

    pages = Counter(c.path for c in chunks)
    print(f"pages      : {len(pages)}")
    print(f"chunks     : {len(chunks)}")
    print(f"taille     : min {sizes[0]} · médiane {sizes[len(sizes)//2]} · max {sizes[-1]} caractères")
    print(f"visibilité : {dict(Counter(c.visibility for c in chunks))}")
    print(f"statuts    : {dict(Counter(c.status for c in chunks))}")
    print(f"sha uniques: {len({c.sha for c in chunks})}")
    print("\npages les plus découpées :")
    for path, count in pages.most_common(5):
        print(f"  {count:>3}  {path}")

    for chunk in chunks[: args.show]:
        print("\n" + "=" * 78)
        print(chunk.citation)
        print(f"statut={chunk.status} visibilité={chunk.visibility} taille={len(chunk.body)}")
        print("-" * 78)
        print(chunk.body[:600])
    return 0


if __name__ == "__main__":
    sys.exit(main())