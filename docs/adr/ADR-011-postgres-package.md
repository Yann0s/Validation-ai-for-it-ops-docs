---
title: "ADR-011 — Bascule sur PostgreSQL packagé dès que sudo est disponible"
adr: 11
status: accepted
date: 2026-12-10
visibility: private
publish: false
updated: 2026-12-10
---

# ADR-011 — Bascule sur PostgreSQL packagé

Remplace [[adr/ADR-010-pgvector-sans-root]] : l'extraction d'un `.deb` était un contournement, pas une cible.

## Contexte

Postgres 18.7 tournait en binaires portables (`~/opt/pg18`, port 5433) parce que `sudo` demandait un mot de passe.
Dès que le mot de passe a été fourni, trois limites du montage portatif devenaient gratuites à lever :

| Limite portative | Conséquence |
|---|---|
| Pas de `psql` ni `pg_dump` | sauvegarde applicative à écrire, restauration non testable proprement |
| Pas de service au boot | `cron @reboot` en guise de supervision |
| `pgvector` extrait d'un `.deb` | extension non gérée, jamais mise à jour |

## Décision

Installer `postgresql-18`, `postgresql-18-pgvector` et `postgresql-client-18`, puis migrer la base `docs` sur le
cluster `18/main` (port 5432, socket `/var/run/postgresql`), et basculer `rag/config.py` dessus.

## Migration effectuée

1. Schéma recréé par `rag/db.py` sur le cluster système.
2. Données exportées **en data-only** depuis l'instance portative, puis restaurées (les 156 chunks et leurs
   vecteurs, sans ré-embedding).
3. Instance portative arrêtée ; ligne `@reboot` retirée du cron ; réindexation de 10 minutes conservée.
4. Rôles `rag_ro` (lecture) et `rag_rw` (indexation), `hermes` restant propriétaire de la base.
5. Sauvegarde `pg_dump -Fc` quotidienne à 03:15, rotation 14 archives, **test de restauration réel** : 336 ms,
   156 chunks, 1 536 dimensions, requête de voisinage fonctionnelle.

## Conséquences

- L'authentification locale est en `peer` : le rôle `hermes` doit exister côté PostgreSQL, ce qui explique la
  création de rôle par `postgres` lors de l'installation.
- L'écoute reste limitée à `127.0.0.1` et `::1` : aucun accès réseau, même depuis le tailnet. Le RAG est un service
  local, consommé par l'agent sur la même machine.
- `rag/pg.sh` et `~/pgdata` restent en place, arrêtés, le temps de vérifier qu'aucune donnée ne manque. À supprimer
  après une semaine sans incident.
- Le serveur MCP tourne encore avec le rôle propriétaire : la bascule vers `rag_ro` appartient à la brique 08
  (unité de service), pas à celle-ci.

## Ce qui invaliderait cette décision

Rien d'attendu : c'est la cible écrite dans ADR-007, atteinte avec un jour de retard et deux contournements
documentés.