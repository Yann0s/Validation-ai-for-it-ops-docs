---
title: "ADR-003 — Quartz pour le web, Obsidian pour l'édition"
adr: 3
status: accepted
date: 2026-12-09
visibility: public
publish: true
updated: 2026-12-12
---

# ADR-003 — Quartz pour le web, Obsidian pour l'édition

## Contexte

Le corpus est écrit pendant qu'on manipule des machines&nbsp;: il faut un éditeur qui ouvre vite, travaille hors
ligne et gère les liens internes. Le site doit être statique, sans base de données à administrer sur `vps`.

## Options

1. MkDocs Material — excellent manuel, navigation dense, versionnage par release.
2. Quartz — générateur statique qui parle nativement le dialecte Obsidian (wikilinks, transclusions, callouts,
   backlinks, graphe).
3. Un wiki serveur (Wiki.js).

## Décision

Quartz pour le web, le même dossier `docs/` ouvert comme vault Obsidian pour l'édition.

## Conséquences

- Zéro conversion&nbsp;: `[[lien]]`, les callouts et les transclusions fonctionnent dans l'éditeur et sur le site.
- Build statique, déployable sur GitHub Pages&nbsp;; aucune charge sur le VPS pour la cible publique.
- Contrepartie assumée&nbsp;: pas de sélecteur de version pour le DAT. Si le besoin apparaît, on migrera **le DAT**
  vers MkDocs + `mike`, pas le corpus entier.