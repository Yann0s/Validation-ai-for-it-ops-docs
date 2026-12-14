#!/usr/bin/env python3
"""Évaluation du RAG : recall@k sur un jeu de questions à pages attendues.

    python3 rag/eval.py            # recall@5, seuil 0,8
    python3 rag/eval.py --k 8
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import db
import search
from config import ROOT

QUESTIONS = ROOT / "tools" / "eval" / "questions.json"
THRESHOLD = 0.8


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    hits = 0
    misses = []

    with db.connect() as conn:
        for index, item in enumerate(questions, start=1):
            results = search.search(conn, item["q"], k=args.k, with_expansion=False)
            found = [result["path"] for result in results]
            ok = any(expected in found for expected in item["expect"])
            hits += ok
            flag = "ok  " if ok else "RATÉ"
            print(f"{index:02d} {flag} {item['q']}")
            if not ok:
                misses.append({"question": item["q"], "attendus": item["expect"], "obtenus": found})
            if args.verbose:
                for result in results:
                    print(f"      {result['score']:.4f} {result['path']} ({','.join(result['origins'])})")

    recall = hits / len(questions)
    print(f"\nrecall@{args.k} = {recall:.2f}  ({hits}/{len(questions)})")
    for miss in misses:
        print(f"  raté : {miss['question']}")
        print(f"         attendu {miss['attendus']}")
        print(f"         obtenu  {miss['obtenus']}")
    return 0 if recall >= THRESHOLD else 1


if __name__ == "__main__":
    sys.exit(main())