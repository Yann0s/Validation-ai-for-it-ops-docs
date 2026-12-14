---
title: "Incident — mot de passe en clair dans un dépôt public"
status: open
date: 2026-12-09
visibility: private
publish: false
updated: 2026-12-09
---

# Mot de passe en clair dans un dépôt public

## Symptôme

`docker/docker-compose.yml` du dépôt **public** `Yann0s/ai-for-it-ops-demos` contient les identifiants des maquettes
en variables d'environnement (`USERNAME`, `PASSWORD`), en clair. Le fichier est public, et l'historique git l'est
aussi.

## Pourquoi ce n'est pas anodin

Le mot de passe est un mot de passe de démonstration&nbsp;: l'impact immédiat est faible. Ce qui compte, c'est le
**motif**&nbsp;: le même fichier servira à la PKI et aux comptes de service. Un secret qui a déjà fuité une fois
fuira une deuxième fois si la mécanique ne change pas.

## Correctif

1. Rotation du mot de passe de démonstration (toutes les maquettes concernées).
2. Passage en variables `.env` non versionnées&nbsp;; `docker-compose.yml` ne référence plus que `${...}`.
3. `.env.example` documente les noms de variables, jamais les valeurs.
4. Contrôle en CI sur les motifs sensibles (`PASSWORD`, `Bearer`, `sk-`, `ghp_`, clé privée).

## Ce qu'on ne fait pas

- Réécrire l'historique git pour effacer la valeur&nbsp;: elle est déjà publique, la réécriture donne une fausse
  impression de sécurité et casse les clones existants. On rotate, on documente, on avance.

## Suivi

- [ ] rotation effectuée
- [ ] compose passé en `${VARS}`
- [ ] contrôle CI ajouté
- [ ] incident clos, avec la date de rotation

## Leçon retenue

Une valeur secrète dans un fichier de composition est un secret versionné. La règle du dépôt de documentation
s'applique aux autres dépôts&nbsp;: aucun secret dans un fichier suivi, même «&nbsp;pour la démo&nbsp;».