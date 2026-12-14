#!/usr/bin/env python3
"""Exporte les prompts d'une session Hermes vers journal/prompts/.

Source : ~/.hermes/state.db, table `messages` (session_id, role, content, timestamp).
Seuls les messages utilisateur sont exportés, avec un caviardage obligatoire.

    python3 tools/journal-export.py --list
    python3 tools/journal-export.py --session 20261209_091334_78d400
    python3 tools/journal-export.py --since 2026-12-01
    python3 tools/journal-export.py --all --min-prompts 5

Le caviardage remplace les motifs sensibles par « [caviardé] ». `--check` sort en
erreur si un fichier de journal/ contient encore un motif sensible : c'est le mode
utilisé en pré-commit.
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTDIR = ROOT / "journal" / "prompts"
DEFAULT_DB = Path(os.environ.get("HERMES_STATE_DB", "~/.hermes/state.db")).expanduser()

SECRET_PATTERNS = [
    (re.compile(r"(?i)\b(password|passwd|mot de passe)\b\s*[:=]\s*\S+"), r"\1: [caviardé]"),
    (re.compile(r"(?i)\bPASSWORD\s*[:=]\s*\S+"), "PASSWORD: [caviardé]"),
    (re.compile(r"Bearer\s+[A-Za-z0-9._\-]{16,}"), "Bearer [caviardé]"),
    (re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}"), "sk-[caviardé]"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}"), "gh*_[caviardé]"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S), "[clé privée caviardée]"),
    (re.compile(r"(?i)\b[A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,}\b"), "[email caviardé]"),
    (re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), "[ip caviardée]"),
]


def redact(text: str):
    """Remplace les motifs sensibles. Les occurrences déjà caviardées ne sont pas recomptées,
    sinon `--check` signalerait éternellement ses propres remplacements."""
    count = 0
    for pattern, replacement in SECRET_PATTERNS:

        def _sub(match, replacement=replacement):
            nonlocal count
            if "caviardé" in match.group(0):
                return match.group(0)
            count += 1
            return match.expand(replacement)

        text = pattern.sub(_sub, text)
    return text, count


def connect(path: Path):
    if not path.exists():
        sys.exit(f"base introuvable : {path}")
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def sessions(conn):
    return conn.execute(
        """
        select m.session_id,
               count(*) as prompts,
               min(m.timestamp) as first_ts,
               max(m.timestamp) as last_ts,
               coalesce(s.title, '') as title,
               coalesce(s.model, '') as model
        from messages m
        left join sessions s on s.id = m.session_id
        where m.role = 'user' and coalesce(m.active, 1) = 1
        group by m.session_id
        order by first_ts desc
        """
    ).fetchall()


def fetch_prompts(conn, session_id=None, since=None):
    query = """
        select session_id, content, timestamp
        from messages
        where role = 'user' and coalesce(active, 1) = 1
    """
    params = []
    if session_id:
        query += " and session_id = ?"
        params.append(session_id)
    if since:
        query += " and timestamp >= ?"
        params.append(since)
    query += " order by timestamp"
    return conn.execute(query, params).fetchall()


def iso(value):
    return dt.datetime.fromtimestamp(value).strftime("%Y-%m-%d %H:%M")


def write_session(conn, row, outdir: Path):
    session_id = row["session_id"]
    first = dt.datetime.fromtimestamp(row["first_ts"]).strftime("%Y-%m-%d")
    path = outdir / f"{first}_{session_id}.md"

    prompts = fetch_prompts(conn, session_id=session_id)
    redacted_total = 0
    body = []
    for index, prompt in enumerate(prompts, start=1):
        content, n = redact((prompt["content"] or "").strip())
        redacted_total += n
        body.append(f"### {index:03d} · {iso(prompt['timestamp'])}\n\n{content}\n")

    header = (
        "---\n"
        f'title: "Journal de session — {first}"\n'
        "status: done\n"
        "visibility: private\n"
        "publish: false\n"
        f"session_id: {session_id}\n"
        f"model: {row['model'] or 'inconnu'}\n"
        f"first_prompt: {iso(row['first_ts'])}\n"
        f"last_prompt: {iso(row['last_ts'])}\n"
        f"prompts: {len(prompts)}\n"
        f"redactions: {redacted_total}\n"
        f"updated: {first}\n"
        "---\n\n"
        f"# Journal de session — {first}\n\n"
        f"Session `{session_id}`, modèle `{row['model'] or 'inconnu'}`, "
        f"{len(prompts)} prompts du {iso(row['first_ts'])} au {iso(row['last_ts'])}.\n"
        f"Caviardage : {redacted_total} motif(s) remplacé(s). Export automatique, ne pas éditer à la main.\n\n"
    )
    path.write_text(header + "\n".join(body), encoding="utf-8")
    return path, len(prompts), redacted_total


def check(outdir: Path):
    problems = []
    for path in sorted(outdir.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        _, count = redact(text)
        if count:
            problems.append(f"{path.relative_to(ROOT)}: {count} motif(s) sensible(s)")
    return problems


def main():
    parser = argparse.ArgumentParser(description="Export du journal des prompts Hermes")
    parser.add_argument("--db", default=str(DEFAULT_DB))
    parser.add_argument("--session")
    parser.add_argument("--since", help="AAAA-MM-JJ")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--min-prompts", type=int, default=3)
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--out", default=str(OUTDIR))
    args = parser.parse_args()

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    if args.check:
        problems = check(outdir)
        for problem in problems:
            print(f"[erreur] {problem}")
        print(f"{len(problems)} fichier(s) à problème")
        return 1 if problems else 0

    conn = connect(Path(args.db))

    if args.list:
        for row in sessions(conn):
            first = dt.datetime.fromtimestamp(row["first_ts"]).strftime("%Y-%m-%d %H:%M")
            last = dt.datetime.fromtimestamp(row["last_ts"]).strftime("%Y-%m-%d %H:%M")
            title = (row["title"] or "")[:44]
            print(f"{row['session_id']}  {row['prompts']:>4} prompts  {first} → {last}  {title}")
        return 0

    since = None
    if args.since:
        since = dt.datetime.fromisoformat(args.since).timestamp()

    selected = []
    for row in sessions(conn):
        if args.session and row["session_id"] != args.session:
            continue
        if since and row["last_ts"] < since:
            continue
        if not args.session and row["prompts"] < args.min_prompts:
            continue
        selected.append(row)

    if not selected:
        print("aucune session ne correspond")
        return 1

    total_prompts = total_redactions = 0
    for row in selected:
        path, count, redactions = write_session(conn, row, outdir)
        total_prompts += count
        total_redactions += redactions
        print(f"{path.name}  {count} prompts  {redactions} caviardage(s)")

    print(f"\n{len(selected)} session(s), {total_prompts} prompts, {total_redactions} motif(s) caviardé(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())