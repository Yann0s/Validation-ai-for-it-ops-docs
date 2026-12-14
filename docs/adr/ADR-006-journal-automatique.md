---
title: "ADR-006 — Le journal des prompts est un export, pas une saisie"
adr: 6
status: accepted
date: 2026-12-09
visibility: public
publish: true
updated: 2026-12-12
---

# ADR-006 — Le journal des prompts est un export, pas une saisie

## Contexte

«&nbsp;Reproductible depuis le dépôt&nbsp;» est l'argument central du projet. Une reconstruction manuelle de
l'historique (comme l'export HTML de 119 prompts d'une session) est faisable une fois, pas systématiquement&nbsp;:
elle oublie les impasses, et elle est réécrite par celui qui se souvient.

## Options

1. Rédiger un journal après coup, à partir des commits.
2. Exporter les sessions depuis la base d'état de l'agent, avec caviardage.
3. Ne rien garder, s'appuyer sur les commits seuls.

## Décision

Option 2. `tools/journal-export.py` lit `~/.hermes/state.db` (table `messages`), ne garde que les messages
utilisateur actifs, applique un caviardage obligatoire (mots de passe, tokens, clés privées, e-mails, adresses IP),
et écrit un fichier par session dans `journal/prompts/`.

## Conséquences

- Le journal contient les tâtonnements, qui sont la partie la plus utile à un apprenant.
- Le caviardage est une barrière, pas une garantie&nbsp;: `--check` échoue si un motif subsiste, et le journal vit
  dans un dépôt privé.
- Contrepartie&nbsp;: le journal n'est pas un guide. Le runbook est la synthèse&nbsp;; le journal sert à vérifier que
  le runbook dit vrai.