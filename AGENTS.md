# Règles pour les agents

Ce fichier est lu par les agents (Hermes, Claude Code, Codex) qui travaillent sur ce dépôt. Il fait foi sur les
conventions ; en cas de doute, il prime sur le README.

## Où écrire

| Contenu | Emplacement | Interdit |
|---|---|---|
| Procédure d'une brique | `docs/briques/NN-*.md`, section `## Procédure` | créer une brique non numérotée |
| Décision structurante | `docs/adr/ADR-NNN-titre.md` | modifier un ADR existant (créer un ADR qui le remplace) |
| Sortie de commande, capture | `evidence/<brique>/<date>-<objet>.txt|png` | éditer un fichier de `evidence/` après commit |
| Prompt de session | `journal/prompts/` via `tools/journal-export.py` | écrire à la main ce que l'outil génère |
| Vue apprenant | `docs/parcours/` | y dupliquer une procédure (utiliser une transclusion) |
| Statut d'une brique | frontmatter de la page | éditer le tableau du DAT à la main |

## Contrat de frontmatter

Obligatoire sur toute page de `docs/` :

```yaml
---
title: "PKI — autorité de certification AD CS"
brick: 04                 # entier, unique, ordre du parcours
status: verified          # spec | wip | done | verified
depends_on: [03-dc2-replication]
visibility: private       # public | private
publish: false            # true si et seulement si visibility: public
updated: 2026-12-09
verified_at: 2026-12-09   # requis si status: verified
evidence: [evidence/04-pki/2026-12-09-certutil-cainfo.txt]
---
```

## Ce qui est interdit

1. **Passer une page en `verified` sans preuve.** `tools/doc-status.py --check` échoue, et la CI refuse.
2. **Écrire un secret** (mot de passe, clé, token) dans un fichier versionné, y compris dans un exemple.
3. **Inventer une procédure non exécutée.** Si elle n'a pas été lancée, la page reste en `spec` et la section
   `## Procédure` commence par `> Non exécuté — à valider`.
4. **Réécrire une preuve.** `evidence/` est un journal : on ajoute, on ne corrige pas.
5. **Modifier `lab.yaml` pour refléter un état souhaité.** Ce fichier décrit l'état réel ; l'écart se documente.

## Boucle de travail attendue

```
1. lire la brique (docs/briques/NN-*.md) et ses ADR liés
2. exécuter la procédure sur le lab
3. capturer la sortie brute dans evidence/
4. mettre à jour la page : statut, pièges rencontrés, checklist
5. python3 tools/doc-status.py --check
6. python3 tools/doc-status.py --write-dat        # si un statut a changé
7. commit + push (branche dédiée si l'agent n'est pas seul)
```

## Ce que l'agent ne fait pas seul

- Modifier AD, DNS, DHCP ou la PKI sans approbation explicite.
- Supprimer une VM, un snapshot ou un volume de `srv-linux`.
- Pousser sur `main` un changement de `lab.yaml` sans que la modification soit justifiée dans le message de commit.

## Surface de lecture

Le corpus est interrogeable par MCP (`docs_search`, `docs_get`, `docs_links`, `docs_status`). En l'absence du
serveur MCP, lire les fichiers directement — ne pas reconstruire l'information de mémoire.