---
title: "ADR-009 — Similarité exacte sur real[] tant que pgvector est indisponible"
adr: 9
status: superseded
date: 2026-12-10
visibility: private
publish: false
updated: 2026-12-10
---

# ADR-009 — Similarité exacte sur `real[]` tant que `pgvector` est indisponible

> **Remplacé le 10/12 par [[adr/ADR-010-pgvector-sans-root]]** : `pgvector` s'installe sans root, en extrayant le
> paquet Ubuntu. Conservé pour la trace du raisonnement, pas pour la procédure.

## Contexte

`vps` n'a pas de `sudo` sans mot de passe, donc pas d'`apt install postgresql-18-pgvector`. Postgres 18.7 est
néanmoins disponible et opérationnel via des binaires portables (voir `rag/README.md`), mais sans `pgvector` : pas
de type `vector`, pas d'index HNSW. `pgserver` et `postgresql-wheel` n'ont pas de distribution pour Python 3.14, et
compiler l'extension demanderait `gcc`, absent.

## Options

1. **Attendre l'installation système** de `postgresql-18-pgvector` — architecture cible, délai inconnu.
2. **Similarité exacte** : stocker les vecteurs dans une colonne `real[]` et calculer le cosinus à la lecture.
3. **Base vectorielle embarquée** (SQLite + index en mémoire) — deuxième moteur à maintenir, hors ADR-007.

## Décision

Option 2, à 142 chunks. La recherche exacte est ici **meilleure** que l'approchée : 100 % de rappel, aucun réglage
d'index, et un coût de calcul négligeable (142 × 1 536 flottants).

## Conséquences

- Le schéma perd `embedding vector(1536)` et l'index HNSW ; il garde `embedding real[]` et le `tsvector` français.
- Seuil de bascule inscrit dans le code (`rag/config.py`, `EXACT_SEARCH_LIMIT = 20000`) : au-delà, la recherche
  exacte lève une erreur explicite plutôt que de ralentir sans le dire. À 20 000 chunks, on installe `pgvector` et
  on migre (`alter table chunk alter column embedding type vector(1536) using embedding::vector`).
- `pg_dump` est absent des binaires portables : la sauvegarde se fait par export logique applicatif
  (`rag/backup.py`), pas par l'outil standard. C'est un écart à corriger à la première installation système.
- **Réversible** : aucune donnée n'est perdue, seule la représentation du vecteur change.

## Ce qui invaliderait cette décision

- `sudo apt install postgresql-18-pgvector` exécuté sur `vps` → migration immédiate.
- Corpus au-delà de 20 000 chunks (peu probable : il faudrait ~3 000 pages).