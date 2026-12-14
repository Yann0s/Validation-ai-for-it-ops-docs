#!/usr/bin/env python3
"""Cohérence de la documentation : frontmatter, preuves, liens, dépendances.

Aucune dépendance externe. Trois usages :

    python3 tools/doc-status.py --check       # sort en erreur si une règle est violée
    python3 tools/doc-status.py --table       # tableau markdown des briques
    python3 tools/doc-status.py --write-dat   # injecte ce tableau dans docs/dat/dat.md

Règles (voir AGENTS.md) :
  - clés obligatoires dans le frontmatter de chaque page de docs/
  - `publish` vrai si et seulement si `visibility: public`
  - `status: verified` exige `verified_at` (< 90 jours) et au moins une preuve existante
  - `depends_on` doit référencer une brique existante
  - `[[wikilinks]]` doivent résoudre vers un fichier du dépôt
  - un numéro de brique est unique
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
DAT = DOCS / "dat" / "dat.md"

REQUIRED = ["title", "brick", "status", "depends_on", "visibility", "publish", "updated"]
REQUIRED_PAGE = ["title", "status", "visibility", "publish", "updated"]
STATUSES = {"spec", "wip", "done", "verified"}
ADR_STATUSES = {"proposed", "accepted", "superseded", "rejected"}
VISIBILITIES = {"public", "private"}
MAX_AGE_DAYS = 90

BEGIN = "<!-- STATUS:BEGIN -->"
END = "<!-- STATUS:END -->"

WIKILINK = re.compile(r"\[\[([^\]\|#]+)(?:#[^\]\|]+)?(?:\|[^\]]+)?\]\]")


# --------------------------------------------------------------------------- #
# frontmatter : sous-ensemble YAML suffisant (scalaires, listes en ligne/bloc) #
# --------------------------------------------------------------------------- #
def _scalar(value: str):
    value = value.strip()
    if value == "":
        return None
    if value[0] in "\"'":
        quote = value[0]
        end = value.rfind(quote)
        return value[1:end] if end > 0 else value[1:]
    low = value.lower()
    if low in {"true", "yes"}:
        return True
    if low in {"false", "no"}:
        return False
    if re.fullmatch(r"-?\d+", value):
        return int(value)
    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        if not inner:
            return []
        return [_scalar(part) for part in inner.split(",")]
    return value


def parse_frontmatter(text: str):
    if not text.startswith("---"):
        return None, text
    end = text.find("\n---", 3)
    if end == -1:
        return None, text
    block = text[3:end]
    body = text[end + 4 :]

    data: dict = {}
    key = None
    for raw in block.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        stripped = raw.strip()
        if stripped.startswith("- "):
            if key is None:
                continue
            data.setdefault(key, [])
            if not isinstance(data[key], list):
                data[key] = []
            data[key].append(_scalar(stripped[2:]))
            continue
        name, sep, value = stripped.partition(":")
        if not sep:
            continue
        key = name.strip()
        parsed = _scalar(value)
        data[key] = [] if parsed is None else parsed
    return data, body


# --------------------------------------------------------------------------- #
# collecte                                                                     #
# --------------------------------------------------------------------------- #
def collect():
    pages = []
    for path in sorted(DOCS.rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        fm, body = parse_frontmatter(text)
        pages.append({"path": path, "rel": path.relative_to(ROOT).as_posix(), "fm": fm, "body": body})
    return pages


def stems(pages):
    """nom de fichier sans extension -> chemin relatif, pour résoudre les wikilinks"""
    index = {}
    for page in pages:
        index[page["path"].stem.lower()] = page["rel"]
        index.setdefault(page["path"].name.lower(), page["rel"])
    return index


def brick_label(page):
    number = page["fm"].get("brick")
    if isinstance(number, int):
        return f"{number:02d}"
    return "—"


def run_checks(pages):
    errors, warnings = [], []
    index = stems(pages)
    bricks_seen = {}

    for page in pages:
        fm = page["fm"]
        rel = page["rel"]
        if fm is None:
            if page["path"].name in {"index.md"}:
                errors.append(f"{rel}: frontmatter absent")
            else:
                errors.append(f"{rel}: frontmatter absent (--- ... ---)")
            continue

        required = REQUIRED if "/briques/" in rel else REQUIRED_PAGE
        for key in required:
            if key not in fm:
                errors.append(f"{rel}: clé obligatoire manquante « {key} »")

        allowed = ADR_STATUSES if rel.startswith("docs/adr/") else STATUSES
        status = fm.get("status")
        if status not in allowed:
            errors.append(f"{rel}: status « {status} » invalide (attendu : {sorted(allowed)})")

        visibility = fm.get("visibility")
        if visibility not in VISIBILITIES:
            errors.append(f"{rel}: visibility « {visibility} » invalide")

        publish = fm.get("publish")
        if isinstance(publish, bool) and publish != (visibility == "public"):
            errors.append(
                f"{rel}: publish={publish} incohérent avec visibility={visibility} "
                "(publish doit valoir true si et seulement si visibility est public)"
            )
        elif not isinstance(publish, bool):
            errors.append(f"{rel}: publish doit être un booléen (true/false)")

        number = fm.get("brick")
        if isinstance(number, int):
            if number in bricks_seen:
                errors.append(f"{rel}: numéro de brique {number} déjà utilisé par {bricks_seen[number]}")
            else:
                bricks_seen[number] = rel

        if status == "verified":
            verified_at = fm.get("verified_at")
            if not verified_at:
                errors.append(f"{rel}: status verified sans verified_at")
            else:
                try:
                    when = dt.date.fromisoformat(str(verified_at))
                except ValueError:
                    errors.append(f"{rel}: verified_at « {verified_at} » n'est pas une date ISO")
                else:
                    age = (dt.date.today() - when).days
                    if age > MAX_AGE_DAYS:
                        errors.append(f"{rel}: vérifié il y a {age} jours (> {MAX_AGE_DAYS}), repasser en wip")

            evidence = fm.get("evidence") or []
            if not evidence:
                errors.append(f"{rel}: status verified sans preuve déclarée")
            for item in evidence:
                target = ROOT / str(item)
                if not target.exists():
                    errors.append(f"{rel}: preuve introuvable « {item} »")
                elif target.stat().st_size == 0:
                    errors.append(f"{rel}: preuve vide « {item} »")

        depends = fm.get("depends_on") or []
        for dep in depends:
            if str(dep).lower() not in index:
                errors.append(f"{rel}: depends_on référence une cible inconnue « {dep} »")

        scan = re.sub(r"```.*?```", "", page["body"], flags=re.S)
        scan = re.sub(r"`[^`\n]*`", "", scan)
        for match in WIKILINK.finditer(scan):
            target = match.group(1).strip()
            if target.startswith("http"):
                continue
            if "/" in target:
                if not (DOCS / f"{target}.md").exists() and not (DOCS / target).exists():
                    warnings.append(f"{rel}: wikilink non résolu [[{target}]]")
                continue
            if Path(target).stem.lower() not in index:
                warnings.append(f"{rel}: wikilink non résolu [[{target}]]")

    return errors, warnings


def status_table(pages):
    rows: list[dict] = []
    for page in pages:
        fm = page["fm"] or {}
        if not isinstance(fm.get("brick"), int):
            continue
        number = fm["brick"]
        deps = fm.get("depends_on") or []
        rows.append(
            {
                "brick": number,
                "label": f"{number:02d}",
                "title": fm.get("title", "—"),
                "status": fm.get("status", "—"),
                "depends": ", ".join(str(d) for d in deps) if deps else "—",
                "verified": str(fm.get("verified_at") or "—"),
                "evidence": len(fm.get("evidence") or []),
                "path": page["rel"],
            }
        )
    rows.sort(key=lambda r: r["brick"])

    out = [
        "| # | Brique | Statut | Dépend de | Vérifié le | Preuves |",
        "|---|---|---|---|---|---|",
    ]
    for r in rows:
        link = r["path"][len("docs/"):-3]
        out.append(
            f"| {r['label']} | [{r['title']}](/{link}) | `{r['status']}` | {r['depends']} | {r['verified']} | {r['evidence']} |"
        )
    return "\n".join(out)


def write_dat(table):
    if not DAT.exists():
        return False, f"{DAT.relative_to(ROOT)} introuvable"
    text = DAT.read_text(encoding="utf-8")
    if BEGIN not in text or END not in text:
        return False, f"marqueurs {BEGIN} / {END} absents de {DAT.relative_to(ROOT)}"
    start = text.index(BEGIN) + len(BEGIN)
    stop = text.index(END)
    updated = text[:start] + "\n" + table + "\n" + text[stop:]
    if updated != text:
        DAT.write_text(updated, encoding="utf-8")
        return True, "tableau du DAT régénéré"
    return True, "tableau du DAT déjà à jour"


def main():
    parser = argparse.ArgumentParser(description="Cohérence de la documentation")
    parser.add_argument("--check", action="store_true", help="vérifie et sort en erreur si nécessaire")
    parser.add_argument("--table", action="store_true", help="affiche le tableau des briques")
    parser.add_argument("--write-dat", action="store_true", help="injecte le tableau dans le DAT")
    parser.add_argument("--json", action="store_true", help="sortie machine")
    args = parser.parse_args()

    if not DOCS.exists():
        print(f"répertoire introuvable : {DOCS}", file=sys.stderr)
        return 2

    pages = collect()
    errors, warnings = run_checks(pages)

    if args.json:
        print(json.dumps({"errors": errors, "warnings": warnings, "pages": len(pages)}, ensure_ascii=False, indent=2))
        return 1 if errors else 0

    if args.table:
        print(status_table(pages))

    if args.write_dat:
        ok, message = write_dat(status_table(pages))
        print(("[ok] " if ok else "[erreur] ") + message)
        if not ok:
            errors.append(message)

    if args.check or not (args.table or args.write_dat):
        for warning in warnings:
            print(f"[avertissement] {warning}")
        for error in errors:
            print(f"[erreur] {error}")
        print(f"{len(pages)} pages, {len(errors)} erreur(s), {len(warnings)} avertissement(s)")

    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())