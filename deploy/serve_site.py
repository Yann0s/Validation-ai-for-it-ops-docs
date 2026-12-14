#!/usr/bin/env python3
"""Serveur statique du site Quartz (privé, tailnet).

Quartz émet des liens sans extension (`/briques/04-pki-adcs`) alors que les fichiers
sont `04-pki-adcs.html`. Un serveur statique nu renvoie donc 404 sur toute la
navigation interne. Ce serveur résout :

    /                     -> index.html
    /dat/                 -> dat/index.html
    /briques/04-pki-adcs  -> briques/04-pki-adcs.html

Usage : serve_site.py [port] [--bind adresse]
"""
from __future__ import annotations

import http.server
import os
import sys

ROOT = os.environ.get(
    "QUARTZ_SITE_DIR", "/home/hermes/ai-for-it-ops-docs/site/public"
)
# Racine redirigée (ex. "/dat/") : publie le DAT sur son propre port sans
# dupliquer le corpus.
DEFAULT_PATH = os.environ.get("QUARTZ_DEFAULT_PATH", "")


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def do_GET(self) -> None:
        if DEFAULT_PATH and self.path in ("", "/"):
            self.send_response(302)
            self.send_header("Location", DEFAULT_PATH)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        super().do_GET()

    def translate_path(self, path: str) -> str:
        resolved = super().translate_path(path)
        if os.path.isdir(resolved):
            index = os.path.join(resolved, "index.html")
            return index if os.path.exists(index) else resolved
        if os.path.exists(resolved):
            return resolved
        if os.path.exists(resolved + ".html"):
            return resolved + ".html"
        index = os.path.join(resolved, "index.html")
        if os.path.exists(index):
            return index
        return resolved

    def log_message(self, format: str, *args) -> None:  # journal court
        sys.stderr.write("%s - %s\n" % (self.address_string(), format % args))


def main() -> int:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8111
    host = "127.0.0.1"
    if "--bind" in sys.argv:
        host = sys.argv[sys.argv.index("--bind") + 1]
    if not os.path.isdir(ROOT):
        print(f"serve_site.py : {ROOT} introuvable", file=sys.stderr)
        return 1
    http.server.ThreadingHTTPServer((host, port), Handler).serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
