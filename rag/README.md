# RAG documentaire

Index du corpus dans PostgreSQL, recherche hybride (BM25 français + vecteurs HNSW), serveur MCP en lecture seule.

## Où tourne quoi

| Élément | Valeur |
|---|---|
| Postgres | cluster packagé `18/main`, PostgreSQL 18.7 + `pgvector` 0.8.1 |
| Écoute | `127.0.0.1:5432` et `::1:5432`, socket `/var/run/postgresql` — service `systemd` |
| Base | `docs`, propriétaire `hermes` |
| Rôles | `rag_ro` (lecture), `rag_rw` (indexation), `hermes` (propriétaire) |
| Python | venv `~/opt/labrag` (psycopg 3.3.10) |
| Embeddings | `openai/text-embedding-3-small`, 1 536 dimensions, par API |
| Vecteurs | colonne `vector(1536)` + index HNSW (1,2 Mo) |
| Sauvegarde | `pg_dump -Fc` quotidien à 03:15, rotation 14, dans `~/backups/pg/` |

Historique : une instance portative (`~/opt/pg18`, port 5433) a servi avant que `sudo` soit disponible. Elle est
arrêtée, `rag/pg.sh` est déprécié, `~/pgdata` sera supprimé après une semaine sans incident (ADR-011).

## Indexer

```bash
~/opt/labrag/bin/python rag/index.py            # incrémental (saute les sha inchangés)
~/opt/labrag/bin/python rag/index.py --full     # après changement de modèle d'embedding
~/opt/labrag/bin/python rag/index.py --dry-run
```

Corpus indexé : `docs/**/*.md`, `journal/decisions/`, `journal/incidents/`, `lab.yaml`.
`journal/prompts/` est exclu volontairement.

Réindexation automatique : `cron` toutes les 10 minutes (`git pull --ff-only` puis `index.py`), journal dans
`~/logs/rag-index.log`.

## Interroger

```bash
~/opt/labrag/bin/python rag/mcp_server.py        # MCP stdio
~/opt/labrag/bin/python rag/mcp_test.py          # séquence de test, sans agent
~/opt/labrag/bin/python rag/eval.py              # recall@5 sur 20 questions
```

## Serveur MCP

Déclaré côté Hermes en **stdio**, avec le rôle `rag_ro` :

```bash
hermes mcp add docs --command /home/hermes/ai-for-it-ops-docs/rag/mcp_ro.sh
hermes mcp test docs          # connexion + découverte des outils
hermes mcp remove docs        # pour revenir en arrière
```

`rag/mcp_ro.sh` lit `RAG_RO_PASSWORD` dans `~/.hermes/.env` et exporte `PGHOST/PGPORT/PGUSER/PGPASSWORD` :
Hermes ne transmet qu'un environnement filtré aux serveurs stdio, et un mot de passe n'a rien à faire dans
`config.yaml`.

### Point d'accès HTTP partagé (tailnet)

Pour les clients d'autres hôtes, le même serveur tourne en service :

```bash
# unité versionnée dans le dépôt, liée dans le profil
ln -sf /home/hermes/ai-for-it-ops-docs/deploy/systemd/docs-mcp.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now docs-mcp
systemctl --user status docs-mcp

curl -H "Authorization: Bearer $MCP_DOCS_TOKEN" http://100.86.98.63:8765/health
```

Caractéristiques : écoute sur l'adresse tailnet uniquement, jeton `MCP_DOCS_TOKEN` obligatoire (`.env`),
`ExecStartPre=pg_isready` pour la course au démarrage, redémarrage automatique, journal dans
`journalctl --user -u docs-mcp`. Le serveur est **sans état** : une connexion Postgres par requête, pas de session
MCP conservée, pas de flux SSE serveur (voir [[adr/ADR-012-mcp-http-partage]]).

Sans unité, la version stdio reste un processus enfant du client : rien à superviser, rien à redémarrer.

## Sauvegarder et vérifier

```bash
rag/backup.sh                    # dump + rotation, affiche la taille et le nombre d'archives
rag/restore_test.sh              # restaure la dernière sauvegarde dans une base jetable, contrôle, supprime
```

Le test de restauration clone la base `docs` comme template pour hériter de l'extension `vector` — `CREATE
EXTENSION` exige un superutilisateur, et le rôle applicatif n'en est pas un. Il supprime ensuite les tables pour
que la restauration recrée réellement schéma et données.

## Mesures du 10/12

| Mesure | Valeur |
|---|---|
| Corpus | ≈27 pages → ≈162 chunks (relevé du 10/12) |
| Indexation complète | 16 315 tokens, 0,00033 $ |
| `recall@5` | **1,00** (20/20) |
| Sauvegarde | 1,1 Mo |
| Restauration testée | 336 ms, 156 chunks, 1 536 dimensions, voisinage fonctionnel |
| Repli sans API d'embedding | BM25 seul, résultats marqués `degraded: true` |

## Limites assumées

- Pas de supervision : une panne de Postgres ou de l'indexeur ne se voit qu'à l'usage.
- Le serveur MCP tourne encore avec le rôle propriétaire `hermes` ; la bascule vers `rag_ro` viendra avec l'unité
  de service (brique 08).
- `rag/restore_test.sh` échouera si le serveur est sollicité au moment du `createdb -T` (clone de template interdit
  avec des connexions ouvertes) : relancer.
- Aucun accès réseau : le RAG est consommé par l'agent sur la même machine, jamais depuis le tailnet.