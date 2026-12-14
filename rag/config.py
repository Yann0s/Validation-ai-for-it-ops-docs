"""Configuration du RAG documentaire.

Surchargeable par variables d'environnement ; les valeurs par défaut correspondent
à l'instance Postgres 18 en mode utilisateur sur vps (voir rag/README.md).
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = Path(os.environ.get("DOCS_ROOT", ROOT / "docs"))

# cluster packagé (systemd) : socket /var/run/postgresql, port 5432.
# L'instance portative de secours (5433) n'est plus utilisée : voir ADR-011.
PG = {
    "host": os.environ.get("PGHOST", "/var/run/postgresql"),
    "port": int(os.environ.get("PGPORT", "5432")),
    "user": os.environ.get("PGUSER", "hermes"),
    "dbname": os.environ.get("PGDATABASE", "docs"),
}

EMBED_MODEL = os.environ.get("EMBED_MODEL", "openai/text-embedding-3-small")
EMBED_DIM = int(os.environ.get("EMBED_DIM", "1536"))
EMBED_BATCH = int(os.environ.get("EMBED_BATCH", "64"))
EMBED_URL = "https://openrouter.ai/api/v1/embeddings"
