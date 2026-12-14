---
title: "ADR-007 — Postgres + pgvector plutôt qu'une base vectorielle dédiée"
adr: 7
status: accepted
date: 2026-12-09
visibility: private
publish: false
updated: 2026-12-09
---

# ADR-007 — Postgres + pgvector plutôt qu'une base vectorielle dédiée

## Contexte

Corpus visé&nbsp;: ~150 à 300 pages, soit 2&nbsp;000 à 5&nbsp;000 chunks. Machine cible&nbsp;: `vps`, 4 vCPU,
7 Go de RAM, qui héberge déjà l'agent et la production vidéo.

## Options

1. Base vectorielle dédiée (Qdrant, Weaviate, Milvus).
2. Postgres + `pgvector` (HNSW).
3. Base graphe temporelle (Neo4j + Graphiti) comme stockage principal.

## Décision

Option 2. Une instance Postgres porte l'index, la recherche lexicale (`tsvector` français) et, plus tard,
l'inventaire du lab.

## Conséquences

- Un seul service à sauvegarder, un seul moteur à connaître, recherche hybride dans la même requête.
- Empreinte mesurée&nbsp;: ~450–600 Mo de RSS pour `shared_buffers=512MB`.
- Option 3 écartée&nbsp;: un graphe temporel reformule les faits, alors qu'une documentation doit citer le texte
  exact. Elle reste un candidat pour la mémoire d'agent (phase ultérieure), pas pour le stockage documentaire.