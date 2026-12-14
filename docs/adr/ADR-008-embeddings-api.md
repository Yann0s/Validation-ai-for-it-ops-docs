---
title: "ADR-008 — Embeddings par API, text-embedding-3-small"
adr: 8
status: accepted
date: 2026-12-09
visibility: private
publish: false
updated: 2026-12-09
---

# ADR-008 — Embeddings par API, text-embedding-3-small

## Contexte

Le RAG a besoin d'un modèle d'embedding dès la première indexation. Deux familles&nbsp;: un modèle local
(EmbeddingGemma 2, 270 M pour la tour texte, 768 dimensions) ou un modèle servi par API.

## Options

1. `openai/text-embedding-3-small` via OpenRouter — 1 536 dimensions, 0,02&nbsp;$/M tokens.
2. `google/embeddinggemma-2` auto-hébergé via Ollama — 768 dimensions, Apache 2.0, aucune dépendance externe,
   mais un service à opérer et du CPU à trouver.
3. Modèle multilingue plus gros (`qwen/qwen3-embedding-8b`, 0,01&nbsp;$/M).

## Décision

Option 1 au démarrage. Le besoin multimodal (retrouver une capture d'écran de VM par une requête texte) n'existe pas
aujourd'hui&nbsp;; il justifierait EmbeddingGemma 2 dans sa variante 740 M, qui projette texte et images dans le même
espace 768d.

## Conséquences

- Aucun modèle à héberger, aucune machine à dimensionner, aucune dépendance à `srv-linux`&nbsp;: le RAG démarre avec une
  clé API et Postgres.
- Coût mesuré&nbsp;: ~0,004&nbsp;$ pour une réindexation complète de 180k tokens&nbsp;; quelques centimes par an en
  incrémental.
- Bascule possible mais **coûteuse en réindexation**&nbsp;: changer de modèle change l'espace vectoriel, donc tous
  les chunks doivent être ré-embeddés. Décision à prendre tôt ou pas du tout — ici, tôt.
- Contrepartie&nbsp;: dépendance réseau à l'indexation. Sans conséquence sur la recherche, qui reste locale.