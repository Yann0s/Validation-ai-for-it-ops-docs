"""Client d'embeddings : OpenRouter, texte uniquement, avec lotissement et reprise."""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

from config import EMBED_BATCH, EMBED_DIM, EMBED_MODEL, EMBED_URL


def _api_key() -> str:
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if key:
        return key
    env_file = Path.home() / ".hermes" / ".env"
    if env_file.exists():
        match = re.search(r"^OPENROUTER_API_KEY=(.+)$", env_file.read_text(encoding="utf-8"), re.M)
        if match:
            return match.group(1).strip().strip('"').strip("'")
    raise RuntimeError("OPENROUTER_API_KEY absente (environnement ou ~/.hermes/.env)")


def _post(batch: list[str], key: str, attempt: int = 0):
    payload = json.dumps({"model": EMBED_MODEL, "input": batch}).encode()
    request = urllib.request.Request(
        EMBED_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/Yann0s/ai-for-it-ops-docs",
            "X-Title": "AI for IT and OPS docs RAG",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            data = json.load(response)
        vectors = [item["embedding"] for item in data["data"]]
        for vector in vectors:
            if len(vector) != EMBED_DIM:
                raise RuntimeError(f"dimension inattendue : {len(vector)} au lieu de {EMBED_DIM}")
        return vectors, data.get("usage", {})
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as error:
        if attempt >= 3:
            raise
        time.sleep(2 ** attempt)
        return _post(batch, key, attempt + 1)


def embed_texts(texts: list[str]) -> tuple[list[list[float]], dict]:
    """Embedding par lots. Retourne les vecteurs et l'usage cumulé (tokens, coût)."""
    key = _api_key()
    vectors: list[list[float]] = []
    tokens = 0
    cost = 0.0
    for start in range(0, len(texts), EMBED_BATCH):
        batch = texts[start : start + EMBED_BATCH]
        batch_vectors, usage = _post(batch, key)
        vectors.extend(batch_vectors)
        tokens += int(usage.get("prompt_tokens") or usage.get("total_tokens") or 0)
        cost += float(usage.get("cost") or 0.0)
    return vectors, {"tokens": tokens, "cost": cost, "batches": (len(texts) + EMBED_BATCH - 1) // EMBED_BATCH}


def embedding_text(chunk) -> str:
    """Le texte soumis au modèle inclut le chemin de titres : il porte le contexte."""
    return f"{chunk.heading_path}\n\n{chunk.body}"
