#!/usr/bin/env python3
"""Serveur MCP documentaire, transport stdio, lecture seule.

Outils exposés : docs_search, docs_get, docs_links, docs_adr, docs_status.
Aucun outil d'écriture : une modification passe par une branche et une pull request.

    python3 rag/mcp_server.py        # parle JSON-RPC sur stdin/stdout
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import db
import search
from config import DOCS, ROOT
from doclib import parse_frontmatter

VERSION = "0.1.0"
WIKILINK = re.compile(r"\[\[([^\]\|#]+)(?:#[^\]\|]+)?(?:\|[^\]]+)?\]\]")

TOOLS = [
    {
        "name": "docs_search",
        "description": "Recherche hybride dans la documentation du lab et de la chaîne. Retourne des passages cités (page#ancre).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Question ou mots-clés"},
                "k": {"type": "integer", "minimum": 1, "maximum": 20, "default": 8},
                "scope": {"type": "string", "enum": ["all", "public", "private"], "default": "all"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "docs_get",
        "description": "Renvoie le markdown complet d'une page, tel qu'il est sur le disque.",
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "ex. briques/04-pki-adcs"}},
            "required": ["path"],
        },
    },
    {
        "name": "docs_links",
        "description": "Liste les liens [[wikilinks]] sortants d'une page, avec leur résolution.",
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
        },
    },
    {
        "name": "docs_adr",
        "description": "Liste les décisions d'architecture (ADR), filtrables par mot-clé.",
        "inputSchema": {
            "type": "object",
            "properties": {"topic": {"type": "string", "description": "mot-clé facultatif"}},
        },
    },
    {
        "name": "docs_status",
        "description": "Fraîcheur de l'index : commit indexé, nombre de chunks, âge de la dernière ingestion.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def resolve_path(raw: str) -> Path | None:
    candidate = raw.strip()
    if candidate.startswith("docs/"):
        candidate = candidate[len("docs/") :]
    if not candidate.endswith(".md"):
        candidate += ".md"
    path = (DOCS / candidate).resolve()
    try:
        path.relative_to(DOCS.resolve())
    except ValueError:
        return None
    return path if path.exists() else None


def tool_search(conn, args):
    return search.search(conn, args["query"], k=int(args.get("k", 8)), scope=args.get("scope", "all"))


def tool_get(args):
    path = resolve_path(args["path"])
    if not path:
        return {"error": "page introuvable", "path": args["path"]}
    text = path.read_text(encoding="utf-8")
    frontmatter, _ = parse_frontmatter(text)
    return {
        "path": path.relative_to(ROOT).as_posix(),
        "frontmatter": {k: v for k, v in (frontmatter or {}).items() if k in {"title", "status", "brick", "updated", "verified_at"}},
        "markdown": text,
    }


def tool_links(args):
    path = resolve_path(args["path"])
    if not path:
        return {"error": "page introuvable", "path": args["path"]}
    body = path.read_text(encoding="utf-8")
    links = []
    for match in WIKILINK.finditer(body):
        target = match.group(1).strip()
        if target.startswith("http"):
            continue
        if "/" in target:
            candidate = DOCS / f"{target}.md"
        else:
            candidate = next((p for p in DOCS.rglob(f"{target}.md")), None)
        links.append(
            {
                "target": target,
                "resolved": candidate.relative_to(ROOT).as_posix() if candidate and candidate.exists() else None,
            }
        )
    return {"path": path.relative_to(ROOT).as_posix(), "links": links}


def tool_adr(conn, args):
    topic = (args.get("topic") or "").strip()
    rows = conn.execute(
        "select distinct on (path) path, heading_path from chunk"
        " where path like 'docs/adr/%%' and (%s = '' or body ilike %s) order by path, id",
        (topic, f"%{topic}%"),
    ).fetchall()
    return [{"path": row["path"], "title": row["heading_path"].split(" > ")[0]} for row in rows]


def tool_status(conn):
    row = db.stats(conn)
    run = db.last_run(conn)
    try:
        head = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        head = "unknown"
    age = conn.execute(
        "select extract(epoch from (now() - coalesce(max(started_at), now())))::int as age from ingest_run"
    ).fetchone()["age"]
    return {
        "commit_depot": head,
        "commit_indexe": run["commit_sha"] if run else None,
        "chunks": row["chunks"],
        "pages": row["pages"],
        "sans_vecteur": row["missing_embedding"],
        "derniere_ingestion_age_s": age,
        "retard": age > 1800 or (run and run["commit_sha"] != head),
    }


def dispatch(conn, name, args):
    if name == "docs_search":
        return tool_search(conn, args)
    if name == "docs_get":
        return tool_get(args)
    if name == "docs_links":
        return tool_links(args)
    if name == "docs_adr":
        return tool_adr(conn, args)
    if name == "docs_status":
        return tool_status(conn)
    raise ValueError(f"outil inconnu : {name}")


def reply(request_id, result):
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def error(request_id, code, message):
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def handle(conn, message: dict):
    """Traite un message JSON-RPC. Retourne la réponse, ou None pour une notification."""
    method = message.get("method")
    request_id = message.get("id")

    if method == "initialize":
        return reply(request_id, {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "ai-for-it-ops-docs", "version": VERSION},
        })
    if method in {"notifications/initialized", "initialized", "notifications/cancelled"}:
        return None
    if method == "ping":
        return reply(request_id, {})
    if method == "tools/list":
        return reply(request_id, {"tools": TOOLS})
    if method == "tools/call":
        params = message.get("params") or {}
        name = params.get("name")
        arguments = params.get("arguments") or {}
        try:
            result = dispatch(conn, name, arguments)
            return reply(request_id, {
                "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False, indent=2)}],
                "isError": False,
            })
        except Exception as exc:  # l'agent doit voir l'erreur, pas une trace
            return reply(request_id, {
                "content": [{"type": "text", "text": f"{type(exc).__name__}: {exc}"}],
                "isError": True,
            })
    return error(request_id, -32601, f"méthode inconnue : {method}")


def run_stdio():
    conn = db.connect()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            continue
        out = handle(conn, message)
        if out is None:
            continue
        sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
        sys.stdout.flush()


# --------------------------------------------------------------------------- #
# transport HTTP (Streamable HTTP minimal, sans flux serveur)                 #
# --------------------------------------------------------------------------- #
def run_http(host: str, port: int):
    import http.server
    import os
    from socketserver import ThreadingMixIn

    token = os.environ.get("MCP_DOCS_TOKEN", "").strip()
    if not token:
        sys.exit("MCP_DOCS_TOKEN absente : refus de servir le corpus sans authentification")
    if host not in {"127.0.0.1", "::1", "localhost"} and not token:
        sys.exit("écoute non locale sans jeton : refusé")

    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        server_version = "ai-for-it-ops-docs/" + VERSION

        def log_message(self, fmt, *args):  # journal minimal sur stderr
            sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))

        def _send(self, code: int, payload=None, extra_headers=None):
            body = b"" if payload is None else json.dumps(payload, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            for key, value in (extra_headers or {}).items():
                self.send_header(key, value)
            self.end_headers()
            if body:
                self.wfile.write(body)

        def _authorized(self):
            header = self.headers.get("Authorization", "")
            return header == f"Bearer {token}"

        def do_GET(self):
            if not self._authorized():
                return self._send(401, {"error": "jeton absent ou invalide"},
                                  {"WWW-Authenticate": "Bearer"})
            if self.path.rstrip("/") == "/health":
                try:
                    with db.connect() as conn:
                        stats = db.stats(conn)
                    return self._send(200, {"status": "ok", "chunks": stats["chunks"]})
                except Exception as exc:
                    return self._send(503, {"status": "degraded", "error": str(exc)})
            self._send(405, {"error": "seul POST /mcp est accepté"})

        def do_POST(self):
            if self.path.rstrip("/") not in {"/mcp", ""}:
                return self._send(404, {"error": "chemin inconnu"})
            if not self._authorized():
                return self._send(401, {"error": "jeton absent ou invalide"},
                                  {"WWW-Authenticate": "Bearer"})
            try:
                length = int(self.headers.get("Content-Length") or 0)
                payload = json.loads(self.rfile.read(length) or b"{}")
            except Exception:
                return self._send(400, {"error": "corps JSON invalide"})

            messages = payload if isinstance(payload, list) else [payload]
            responses = []
            try:
                with db.connect() as conn:
                    for message in messages:
                        out = handle(conn, message)
                        if out is not None:
                            responses.append(out)
            except Exception as exc:
                return self._send(500, {"error": f"erreur interne : {type(exc).__name__}: {exc}"})

            if not responses:
                self.send_response(202)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            self._send(200, responses if isinstance(payload, list) else responses[0])

    class Server(ThreadingMixIn, http.server.HTTPServer):
        daemon_threads = True
        allow_reuse_address = True

    httpd = Server((host, port), Handler)
    sys.stderr.write(f"ai-for-it-ops-docs MCP sur http://{host}:{port}/mcp (jeton requis)\n")
    sys.stderr.flush()
    httpd.serve_forever()


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Serveur MCP documentaire")
    parser.add_argument("--http", action="store_true", help="transport HTTP au lieu de stdio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    if args.http:
        run_http(args.host, args.port)
    else:
        run_stdio()


if __name__ == "__main__":
    main()
