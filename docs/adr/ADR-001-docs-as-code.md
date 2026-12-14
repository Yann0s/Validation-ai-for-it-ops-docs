---
title: "ADR-001 — La documentation est du code"
adr: 1
status: accepted
date: 2026-12-09
visibility: public
publish: true
updated: 2026-12-12
---

# ADR-001 — La documentation est du code

## Contexte

Deux projets, un corpus&nbsp;: un lab d'infrastructure qui change à chaque brique, et une chaîne YouTube qui en tire
des épisodes. Les faits techniques (adresses, versions, résultats de commandes) doivent rester exacts sur la durée,
et le corpus doit être interrogeable par un agent.

## Options

1. **Wiki applicatif** (Wiki.js, BookStack, Confluence, Notion) — édition en ligne, base de données propre.
2. **Obsidian Publish** — vault rendu par un service propriétaire.
3. **Markdown versionné dans git**, édité dans Obsidian.

## Décision

Option 3. Le markdown dans un dépôt git est la seule source de vérité. Le web et l'index RAG en sont dérivés.

## Conséquences

- Chaque affirmation a un commit, un diff, un auteur, un retour arrière.
- Le RAG indexe des fichiers, pas du HTML scrapé&nbsp;: le découpage suit les titres, pas la mise en page.
- Contrepartie&nbsp;: il faut accepter git pour corriger une faute. C'est le prix de la traçabilité, et il est
  faible pour un projet qui produit déjà du code et des scripts.