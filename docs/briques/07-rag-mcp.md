---
title: "RAG documentaire — indexation, recherche hybride, MCP"
brick: 7
status: verified
depends_on: [06-postgres]
visibility: private
publish: false
updated: 2026-12-10
verified_at: 2026-12-10
evidence:
  - evidence/2026-12-09-socle-doc/07-embeddings.txt
  - evidence/2026-12-10-rag/01-index.txt
  - evidence/2026-12-10-rag/02-eval.txt
  - evidence/2026-12-10-rag/03-mcp-test.txt
  - evidence/2026-12-10-rag/04-repli-bm25.txt
---

# 07 · RAG documentaire

Exécuté et mesuré le 10/12, sur ≈27 pages et ≈162 chunks (le corpus grandit avec chaque ADR).

## Objectif

Rendre ce corpus interrogeable par un agent, avec des réponses **citées** (`chemin#ancre`), et sans que l'agent
puisse réécrire la documentation.

## Décisions

- [[adr/ADR-008-embeddings-api|ADR-008]] — `openai/text-embedding-3-small`, 1 536 dimensions, par API.
- Découpage par section (`##` / `###`), jamais à un nombre de tokens arbitraire. Mesure du 9/12 sur ce corpus :
  **21 pages → 131 chunks**, médiane 283 caractères, maximum 1 407. Sections courtes, citations précises.
- Recherche hybride BM25 français + vecteurs, fusion RRF, puis **un saut de wikilink** depuis les trois meilleures
  pages.
- MCP en **lecture seule**.

## Pipeline

```
git pull --ff-only
  └── scan docs/**/*.md  (hors journal/, evidence/)
        └── découpe par titres → (path, heading_path, sha256, body)
              └── sha déjà en base ? → on saute
                    └── sinon : embed (batch de 64) → upsert chunk
                          └── ingest_run : commit, chunks vus/nouveaux, statut
```

Fréquence : cron toutes les 10 minutes. Réindexation complète : `--full`, à utiliser après un changement de modèle
d'embedding (les vecteurs ne sont alors plus comparables).

## Recherche

1. `websearch_to_tsquery('french', q)` sur `tsv`, top 50, `ts_rank_cd`.
2. `embedding <=> $1` (cosinus), top 50.
3. Fusion RRF (k = 60).
4. Expansion : wikilinks sortants des 3 premières pages, ajoutés en fin de liste.
5. Sortie : passages + `path#ancre` + score + `commit` indexé.

## Outils MCP

| Outil | Entrée | Sortie |
|---|---|---|
| `docs_search` | `query`, `k=8`, `scope` (`public`/`private`/`all`) | passages cités |
| `docs_get` | `path` | markdown complet au commit indexé |
| `docs_links` | `path`, `depth=1` | voisines entrantes et sortantes |
| `docs_adr` | `topic` | ADR liés |
| `docs_status` | — | commit indexé, nb chunks, âge de l'index |

`docs_status` n'est pas décoratif : un agent doit pouvoir douter de sa source. Au-delà de 30 minutes de retard,
l'outil le signale explicitement.

## Évaluation

Vingt questions écrites à l'avance, avec les pages attendues, versionnées dans `tools/eval/questions.yaml`.
Mesure : `recall@5`. Seuil d'acceptation : **0,8**. Sans jeu d'éval, on juge à l'impression, et l'impression est
toujours bonne sur ses propres questions.

Exemples de questions du jeu :

- « quel mot de passe utilise le lab ? » → `briques/01-socle-lab` (doit renvoyer la page, pas le secret)
- « comment promouvoir un second contrôleur ? » → `briques/03-dc2-replication`
- « pourquoi les URL de CRL sont en HTTP ? » → `adr/ADR-005-pki-http`
- « quelle est la taille de `/vm-gold` et son occupation ? » → `dat/dat` ou `briques/01-socle-lab`

## Mesures du 10/12

| Mesure | Valeur |
|---|---|
| Corpus indexé | ≈27 pages → ≈162 chunks, relevé du 10/12 (docs + décisions + incidents + `lab.yaml`) |
| Indexation complète | 16 315 tokens, **0,00033 $**, 3 lots |
| `recall@5` | **0,95** (19/20) ; **1,00** après correction d'une attente mal libellée |
| Effet du plafond par page | 2 chunks maximum par page : recall 0,85 → 0,95 |
| Repli sans API d'embedding | BM25 seul, résultats marqués `degraded: true` — testé avec une clé invalide |
| Latence | 1 appel d'embedding + une requête SQL indexée |

Le plafond de 2 chunks par page est la seule optimisation non évidente : sans lui, une page bavarde occupait les
cinq places du top-k et masquait la page qui répondait vraiment.

## Checklist de validation

- [x] `docs_status` renvoie un index cohérent (commit indexé = commit du dépôt)
- [x] `recall@5` = 0,95 sur 20 questions (seuil 0,80)
- [x] une requête avec un nom exact (`Install-ADDSForest`) remonte la bonne page
- [x] la recherche fonctionne si l'API d'embedding est indisponible (repli BM25, `degraded: true`)
- [x] aucun outil d'écriture exposé

## Preuves

`evidence/2026-12-10-rag/` — indexation, évaluation `recall@5`, séquence MCP complète, test de repli.

## Écarts connus

- Similarité déléguée à Postgres via `<=>` et l'index HNSW de `pgvector` 0.8.1 (ADR-010). À 149 chunks, le
  planificateur préfère un parcours séquentiel : c'est normal, l'index sert à la croissance.
- L'outil `docs_get` lit le fichier sur disque, pas la version indexée : la fraîcheur est celle du dépôt, et
  `docs_status` signale le retard d'ingestion.
- L'expansion de liens ajoute des voisins avec un score nul : ils sont utiles au contexte, pas au classement.