---
title: "ADR-002 — Un dépôt, deux sorties"
adr: 2
status: accepted
date: 2026-12-09
visibility: public
publish: true
updated: 2026-12-12
---

# ADR-002 — Un dépôt, deux sorties

## Contexte

Le corpus contient à la fois de la matière publiable (méthode, parcours d'apprentissage, principes) et des éléments
qui ne doivent pas sortir (adressage du lab, chemins internes, extraits de journal).

## Options

1. Deux dépôts&nbsp;: un public, un privé, avec duplication contrôlée.
2. Un dépôt privé, deux builds filtrés par frontmatter.
3. Tout public, en espérant que personne ne lise.

## Décision

Option 2. Dépôt `ai-for-it-ops-docs` privé, un champ `visibility` (`public` / `private`) et un champ `publish`
qui doit valoir `true` si et seulement si la page est publique. Le site public filtre sur `publish`&nbsp;; la
politique de confidentialité lit `visibility`. Les deux champs sont contrôlés en CI pour éviter la divergence.

## Conséquences

- Une seule copie à maintenir. Publier, c'est changer un booléen, pas déplacer un fichier.
- La cible publique ne contient que ce qui est explicitement publié (`Plugin.ExplicitPublish` de Quartz).
- Contrepartie&nbsp;: une page privée liée depuis une page publique produit un lien mort sur le site public. Le
  contrôle de liens le signale, et la page publique doit être écrite pour ne pas dépendre du détail privé.