"""Utilitaires partagés : frontmatter, slugs, découpage markdown.

Bibliothèque standard uniquement. Utilisée par tools/doc-status.py et par le RAG.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass, field

HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
FENCE = re.compile(r"^\s*```")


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
    """Retourne (dict, corps). Le dict vaut None si le fichier n'a pas de frontmatter."""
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
            if not isinstance(data.get(key), list):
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


def slug(text: str) -> str:
    """Slug proche de celui de GitHub/Quartz : minuscules, tirets, sans accents."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"\s+", "-", text.strip())
    return text


@dataclass
class Chunk:
    path: str            # docs/briques/04-pki-adcs.md
    title: str
    heading_path: str    # PKI > Autorité émettrice > Templates
    anchor: str
    body: str
    visibility: str
    status: str
    sha: str
    ordinal: int = 0
    meta: dict = field(default_factory=dict)

    @property
    def citation(self) -> str:
        return f"{self.path}#{self.anchor}" if self.anchor else self.path


def _blocks(body: str):
    """Découpe en blocs (heading, texte) en ignorant le code clôturé."""
    lines = body.splitlines()
    current_heading = ""
    current_level = 0
    buffer: list[str] = []
    in_fence = False

    for line in lines:
        if FENCE.match(line):
            in_fence = not in_fence
            buffer.append(line)
            continue
        match = None if in_fence else HEADING.match(line)
        if match:
            if "".join(buffer).strip():
                yield current_level, current_heading, "\n".join(buffer).strip()
            current_level = len(match.group(1))
            current_heading = match.group(2).strip()
            buffer = []
        else:
            buffer.append(line)
    if "".join(buffer).strip():
        yield current_level, current_heading, "\n".join(buffer).strip()


def chunk_document(text: str, path: str, max_chars: int = 3200, overlap_chars: int = 300):
    """Découpe par section (##), puis par sous-section (###) si nécessaire."""
    fm, body = parse_frontmatter(text)
    fm = fm or {}
    title = str(fm.get("title") or path)
    visibility = str(fm.get("visibility") or "private")
    status = str(fm.get("status") or "unknown")

    chunks: list[Chunk] = []
    h2 = ""
    h2_body: list[str] = []
    h3 = ""
    h3_body: list[str] = []

    def emit(path_title: str, anchor_source: str, body_text: str):
        body_text = body_text.strip()
        if not body_text:
            return
        digest = hashlib.sha256(f"{path}|{path_title}|{body_text}".encode("utf-8")).hexdigest()
        chunks.append(
            Chunk(
                path=path,
                title=title,
                heading_path=path_title,
                anchor=slug(anchor_source) if anchor_source else "",
                body=body_text,
                visibility=visibility,
                status=status,
                sha=digest,
            )
        )

    for level, heading, text in _blocks(body):
        if level <= 1 and not heading:
            # préambule avant le premier titre
            emit(title, "", text)
            continue
        if level <= 2:
            if h3_body:
                emit(f"{title} > {h2} > {h3}".strip(" >"), h3, "\n".join(h3_body))
                h3, h3_body = "", []
            if h2_body:
                emit(f"{title} > {h2}".strip(" >"), h2, "\n".join(h2_body))
            h2 = heading
            h2_body = [text]
            h3 = ""
        else:
            if h3_body:
                emit(f"{title} > {h2} > {h3}".strip(" >"), h3, "\n".join(h3_body))
            h3 = heading
            h3_body = [text]
    if h3_body:
        emit(f"{title} > {h2} > {h3}".strip(" >"), h3, "\n".join(h3_body))
    elif h2_body:
        emit(f"{title} > {h2}".strip(" >"), h2, "\n".join(h2_body))

    # sous-découpage des sections trop longues, avec recouvrement
    final: list[Chunk] = []
    for chunk in chunks:
        if len(chunk.body) <= max_chars:
            final.append(chunk)
            continue
        start = 0
        while start < len(chunk.body):
            piece = chunk.body[start : start + max_chars]
            if piece.strip():
                digest = hashlib.sha256(f"{chunk.path}|{chunk.heading_path}|{start}|{piece}".encode()).hexdigest()
                final.append(
                    Chunk(
                        path=chunk.path, title=chunk.title, heading_path=chunk.heading_path,
                        anchor=chunk.anchor, body=piece.strip(), visibility=chunk.visibility,
                        status=chunk.status, sha=digest,
                    )
                )
            start += max_chars - overlap_chars

    # fusion des petits morceaux frères : un chunk de 300 caractères isole trop le contexte
    merged: list[Chunk] = []
    for chunk in final:
        parts = chunk.heading_path.split(" > ")
        parent = " > ".join(parts[:2])
        if (
            merged
            and " > ".join(merged[-1].heading_path.split(" > ")[:2]) == parent
            and merged[-1].path == chunk.path
            and len(merged[-1].body) + len(chunk.body) + 2 <= 1200
        ):
            previous = merged[-1]
            body = previous.body + "\n\n" + chunk.body
            previous.body = body
            previous.heading_path = parent
            previous.anchor = slug(parts[1]) if len(parts) > 1 else previous.anchor
            previous.sha = hashlib.sha256(f"{previous.path}|{parent}|{body}".encode("utf-8")).hexdigest()
            continue
        merged.append(chunk)

    for index, chunk in enumerate(merged):
        chunk.ordinal = index
    return merged