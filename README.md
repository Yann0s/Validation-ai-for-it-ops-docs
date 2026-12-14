# AI for IT & OPS — documentation

Source de vérité documentaire des deux projets :

- **Lab** — maquettes Windows Server / Active Directory via **Dockur** sur `srv-linux`, et la chaîne MCP associée.
- **Chaîne YouTube** — « AI for IT & OPS », épisodes et matière vidéo.

Ce dépôt n'est pas un export : c'est le lieu où la documentation est écrite, revue et versionnée. Le site web et
l'index RAG en sont dérivés, jamais l'inverse.

## Trois artefacts, trois lecteurs

| Artefact | Répond à | Lecteur | Où |
|---|---|---|---|
| **DAT** | Quelle architecture, et où en est-on ? | toi, un intégrateur, un recruteur | `docs/dat/dat.md` |
| **Runbooks de brique** | Comment refaire cette brique, exactement ? | l'apprenant, toi dans 6 mois | `docs/briques/` |
| **Journal** | Pourquoi c'est comme ça, et qu'a-t-on demandé à l'agent ? | l'agent, toi, la chaîne | `journal/` |

Le DAT ne contient pas de prose dupliquée : son tableau de statut est **généré** depuis le frontmatter des
runbooks (`tools/doc-status.py`). Un statut se met à jour à un seul endroit.

## Règles de statut

```
spec → wip → done → verified
```

- `verified` exige `verified_at` de moins de **90 jours** et au moins un fichier dans `evidence/`.
- `publish: true` est obligatoire pour toute page `visibility: public` (le site public filtre là-dessus).
- Une page `verified` qui perd sa preuve repasse en `wip`. C'est automatique, en CI.

## Structure

```
docs/dat/         DAT (cible + état), versions figées à chaque jalon
docs/briques/     un runbook par brique, numéroté 00 → 09
docs/adr/         une décision par fichier, jamais réécrite
docs/parcours/    la vue « apprenant » (transclusion des runbooks publics)
journal/prompts/  export automatique des sessions Hermes (caviardé)
evidence/         sorties de commandes, captures, logs — immuables
lab.yaml          source unique des IP, tailles et versions du lab
tools/            doc-status.py, journal-export.py, linkcheck.py
```

## Outils

```bash
# Vérifier la cohérence (frontmatter, preuves, liens, dépendances)
python3 tools/doc-status.py --check

# Régénérer le tableau de statut du DAT
python3 tools/doc-status.py --write-dat

# Exporter les prompts d'une session Hermes (caviardage inclus)
python3 tools/journal-export.py --session <session_id>
python3 tools/journal-export.py --since 2026-12-01
```

Aucune dépendance Python externe : uniquement la bibliothèque standard, pour que l'outillage tourne sur n'importe
quel poste, y compris une VM jetable.

## Site

`docs/` est un vault Obsidian et la source du site **Quartz**. Deux cibles :

- **publique** — uniquement les pages `publish: true`, déployée sur GitHub Pages ;
- **privée** — tout, servie sur `vps` derrière le tailnet.

## RAG

En service sur `vps` : PostgreSQL 18.7 + `pgvector` 0.8.1 (cluster packagé, port 5432), recherche hybride (BM25 français + HNSW),
embeddings `openai/text-embedding-3-small` (1 536 dimensions), serveur **MCP en lecture seule** (`docs_search`,
`docs_get`, `docs_links`, `docs_adr`, `docs_status`). `recall@5 = 1,00` sur 20 questions (relevé du 10/12). Détail et limites :
`rag/README.md` et `docs/briques/07-rag-mcp.md`.

## Conventions

- Écriture en français ; les identifiants techniques (commandes, chemins, noms d'objets AD) restent en anglais.
- Une commande se copie, elle ne se raconte pas.
- Aucun secret dans le dépôt. `.env.example` documente les variables, jamais leurs valeurs.