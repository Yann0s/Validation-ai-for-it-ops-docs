---
title: "Postgres — base du RAG et inventaire"
brick: 6
status: verified
depends_on: [00-socle-documentaire]
visibility: private
publish: false
updated: 2026-12-10
verified_at: 2026-12-10
evidence:
  - evidence/2026-12-10-rag/05-postgres.txt
  - evidence/2026-12-10-rag/06-pgvector.txt
  - evidence/2026-12-10-rag/07-roles.txt
  - evidence/2026-12-10-rag/08-backup-restore.txt
  - evidence/2026-12-10-rag/09-postgres-systeme.txt
---

# 06 · Postgres

En service sur le cluster packagé (Postgres 18.7 + `pgvector` 0.8.1, port 5432), rôles séparés, sauvegarde
quotidienne et restauration testée.

## Objectif

Une base sur `vps` qui porte l'index documentaire (`pgvector`) et, plus tard, l'inventaire du lab. Rôles
séparés, sauvegarde testée, restauration **réellement** exécutée.

## Décisions

- [[adr/ADR-007-postgres-pgvector|ADR-007]] — Postgres + `pgvector` plutôt qu'une base vectorielle dédiée.
- Postgres vit sur `vps`, à côté de l'agent qui l'interroge, et non dans le lab qui est reconstruit.
- Trois rôles : `rag_ro` (lecture), `rag_rw` (indexation), `lab_inv` (inventaire, écriture séparée).

## Installation

Cluster packagé Ubuntu : `postgresql-18` 18.7 + `postgresql-18-pgvector` 0.8.1, port 5432, socket
`/var/run/postgresql`, données `/var/lib/postgresql/18/main`, service `systemd`. Écoute limitée à la boucle
locale.

```bash
sudo apt install -y postgresql-18 postgresql-18-pgvector postgresql-client-18
# le rôle applicatif doit exister côté PostgreSQL (auth peer) :
sudo -u postgres psql -c "create role hermes login createrole createdb"
sudo -u postgres createdb -O hermes docs
sudo -u postgres psql -d docs -c "create extension if not exists vector"
```

Historique : une instance portative (`~/opt/pg18`, port 5433) a servi de secours avant que `sudo` soit disponible.
Elle est arrêtée et n'est plus utilisée ([[adr/ADR-011-postgres-package]]).

### Sauvegarde

`rag/backup.sh` — `pg_dump -Fc` quotidien à 03:15, rotation 14 archives dans `~/backups/pg/`.
`rag/restore_test.sh` — restauration réelle dans une base jetable, contrôle du nombre de chunks, des dimensions et
d'une requête de voisinage, puis suppression.

## Schéma cible

```sql
create database docs;
\c docs
-- pas de pgvector : voir ADR-009 (similarité exacte sur real[])

create table chunk (
  id            bigserial primary key,
  path          text        not null,
  heading_path  text        not null,
  visibility    text        not null check (visibility in ('public','private')),
  sha           text        not null unique,
  body          text        not null,
  tsv           tsvector generated always as (to_tsvector('french', body)) stored,
  embedding     real[],       -- 1536 dimensions, cosinus calculé en Python
  updated_at    timestamptz not null default now()
);
-- pas d'index HNSW : la recherche exacte suffit à 142 chunks (seuil de bascule : 20 000)
create index chunk_tsv_idx on chunk using gin (tsv);
create index chunk_path_idx on chunk (path);

create table ingest_run (
  id          bigserial primary key,
  started_at  timestamptz not null default now(),
  commit_sha  text,
  chunks_seen int,
  chunks_new  int,
  status      text
);
```

## Procédure

1. Installer, puis `initdb` implicite par le paquet ; écouter sur `127.0.0.1:5432` uniquement.
2. Créer les rôles et la base, `pg_hba` en `scram-sha-256`.
3. Appliquer le schéma, vérifier `\dx` (extension `vector` présente) et les index.
4. Sauvegarde : `pg_dump -Fc` nocturne dans `~/backups/pg/`, rotation 14 jours.
5. **Test de restauration** dans une base jetable, chronométré, avec la sortie committée en preuve.

## Pièges à éviter

- **Un seul superutilisateur pour tout.** Le jour où un agent écrit, il écrit partout.
- **Une sauvegarde jamais restaurée** n'est pas une sauvegarde.
- **`shared_buffers` trop généreux** sur 7 Go de RAM : 512 Mo suffisent pour ce corpus.

## Checklist de validation

- [x] extension `vector` 0.8.1 disponible (ADR-010)
- [x] colonne migrée en `vector(1536)`, index HNSW et GIN créés
- [x] `rag_ro` lit, `rag_rw` écrit, `rag_ro` ne peut pas insérer (erreur vérifiée)
- [x] restauration réelle chronométrée : 336 ms
- [x] écoute limitée à `127.0.0.1:5433` + socket local

## État réel (10/12)

| Fait | Détail |
|---|---|
| Cluster | 18/main, port 5432, écoute `127.0.0.1` et `::1` uniquement |
| Extension | `vector` 0.8.1, installée par le paquet Ubuntu |
| Schéma | `chunk` + `ingest_run` ; GIN (`tsv`, 248 ko) et HNSW (`embedding`, 1,2 Mo) |
| Données | 162 chunks, 27 pages, tous vectorisés en 1 536 dimensions (relevé du 10/12) |
| Rôles | `rag_ro` (lecture), `rag_rw` (indexation), `hermes` propriétaire |
| Sauvegarde | 1,1 Mo, rotation 14, quotidienne à 03:15 |
| Restauration | testée en 336 ms, données et vecteurs intacts |

**Reste à faire, hors périmètre de cette brique :**

- faire tourner le serveur MCP avec `rag_ro` plutôt qu'avec le rôle propriétaire (brique 08, unité de service) ;
- supprimer `~/pgdata` et `rag/pg.sh` après une semaine sans incident.

## Preuves

`evidence/2026-12-10-rag/05-postgres.txt` — version, schéma, statistiques d'index.