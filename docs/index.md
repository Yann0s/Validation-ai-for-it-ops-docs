---
title: "AI for IT & OPS — documentation"
status: wip
depends_on: []
visibility: public
publish: true
updated: 2026-12-09
---

# Documentation du projet

Deux projets, un corpus : le **lab** (maquettes Windows Server / Active Directory via Dockur, pilotées par des
agents MCP) et la **chaîne YouTube** qui les raconte. Cette documentation sert trois lecteurs, avec le même contenu
source.

## Par où commencer

- **Tu veux refaire le lab** → [[parcours/index|le parcours en 10 étapes]].
- **Tu veux comprendre les choix** → [[dat/dat|le DAT]] et les [[adr/ADR-001-docs-as-code|ADR]].
- **Tu cherches une procédure précise** → [[briques/00-socle-documentaire|les runbooks]], de 00 à 09.
- **Tu es un agent** → `AGENTS.md` à la racine du dépôt.

## Les trois artefacts

| | Rôle | Mise à jour |
|---|---|---|
| **DAT** | architecture cible, exigences, risques, statut des briques | à chaque jalon |
| **Runbooks** | une brique = une page = une procédure + ses preuves | pendant le travail |
| **Journal** | décisions, incidents, prompts des sessions | automatique |

## Une règle simple

Une page n'est `verified` que si une sortie de commande, committée dans `evidence/`, le prouve — et si cette preuve
a moins de 90 jours. Le reste est une intention, et c'est écrit comme tel.