"""Accès à la base documentaire (Postgres 18, sans pgvector — voir ADR-009)."""

from __future__ import annotations

import hashlib
from typing import Iterable

import psycopg
from psycopg.rows import dict_row

from config import PG

SCHEMA = """
create table if not exists chunk (
  id           bigserial primary key,
  path         text not null,
  heading_path text not null,
  anchor       text not null default '',
  visibility   text not null check (visibility in ('public','private')),
  status       text not null,
  sha          text not null unique,
  body         text not null,
  embedding    vector(1536),
  updated_at   timestamptz not null default now(),
  tsv          tsvector generated always as (to_tsvector('french', body)) stored
);
create index if not exists chunk_path_idx on chunk (path);
create index if not exists chunk_tsv_idx on chunk using gin (tsv);
create index if not exists chunk_embedding_idx on chunk using hnsw (embedding vector_cosine_ops);

create table if not exists ingest_run (
  id          bigserial primary key,
  started_at  timestamptz not null default now(),
  commit_sha  text,
  chunks_seen int,
  chunks_new  int,
  chunks_del  int,
  status      text
);
"""


def connect():
    return psycopg.connect(**PG, row_factory=dict_row)


def to_sql_vector(vector) -> str:
    """Représentation texte d'un vecteur, castée en `vector` par la requête.

    Plus robuste que l'adaptateur : aucune dépendance à l'enregistrement d'un type
    côté pilote, et un coût d'écriture négligeable (~15 Ko par vecteur).
    """
    return "[" + ",".join(f"{float(x):.6f}" for x in vector) + "]"


def init_schema(conn):
    with conn.cursor() as cur:
        cur.execute(SCHEMA)
    conn.commit()


def ensure_database():
    """Crée la base `docs` si elle n'existe pas. Se connecte d'abord à `postgres`."""
    admin = dict(PG)
    admin["dbname"] = "postgres"
    with psycopg.connect(**admin, autocommit=True) as conn:
        exists = conn.execute("select 1 from pg_database where datname = %s", (PG["dbname"],)).fetchone()
        if not exists:
            conn.execute(f'create database "{PG["dbname"]}"')
            return True
    return False


def existing_shas(conn) -> set[str]:
    return {row["sha"] for row in conn.execute("select sha from chunk")}


def upsert_chunks(conn, rows: Iterable[dict]) -> int:
    count = 0
    with conn.cursor() as cur:
        for row in rows:
            cur.execute(
                """
                insert into chunk (path, heading_path, anchor, visibility, status, sha, body, embedding)
                values (%(path)s, %(heading_path)s, %(anchor)s, %(visibility)s, %(status)s, %(sha)s,
                        %(body)s, %(embedding)s::vector)
                on conflict (sha) do update
                  set body = excluded.body,
                      embedding = excluded.embedding,
                      updated_at = now()
                """,
                row,
            )
            count += 1
    conn.commit()
    return count


def prune_page(conn, path: str, keep_shas: list[str]) -> int:
    """Supprime les chunks d'une page qui ne correspondent plus à aucune section."""
    if not keep_shas:
        deleted = conn.execute("delete from chunk where path = %s", (path,)).rowcount
    else:
        deleted = conn.execute(
            "delete from chunk where path = %s and not (sha = any(%s))", (path, keep_shas)
        ).rowcount
    conn.commit()
    return deleted


def refresh_page_meta(conn, path: str, visibility: str, status: str) -> int:
    """Une page peut changer de statut sans qu'aucune section ne change de texte.

    Sans ce rafraîchissement, un chunk garde indéfiniment le statut de sa dernière
    modification de contenu (constaté : une page `verified` servie avec des chunks `spec`).
    """
    updated = conn.execute(
        "update chunk set status = %s, visibility = %s"
        " where path = %s and (status is distinct from %s or visibility is distinct from %s)",
        (status, visibility, path, status, visibility),
    ).rowcount
    conn.commit()
    return updated


def record_run(conn, commit_sha: str, seen: int, new: int, deleted: int, status: str):
    conn.execute(
        "insert into ingest_run (commit_sha, chunks_seen, chunks_new, chunks_del, status)"
        " values (%s, %s, %s, %s, %s)",
        (commit_sha, seen, new, deleted, status),
    )
    conn.commit()


def last_run(conn):
    return conn.execute("select * from ingest_run order by id desc limit 1").fetchone()


def stats(conn):
    row = conn.execute(
        """
        select count(*) as chunks,
               count(distinct path) as pages,
               count(*) filter (where embedding is null) as missing_embedding,
               max(updated_at) as updated_at
        from chunk
        """
    ).fetchone()
    return row


def fingerprint(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
