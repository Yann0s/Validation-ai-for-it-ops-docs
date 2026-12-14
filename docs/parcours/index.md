---
title: "Parcours — refaire le lab en 10 étapes"
status: spec
visibility: private
publish: false
updated: 2026-12-09
---

# Parcours

> Vue « apprenant ». Elle reste **privée** jusqu'à ce que trois briques soient `verified`&nbsp;: un parcours à trous
> donne une mauvaise première impression, et il est plus dur à corriger qu'à écrire.

Dix étapes, dans l'ordre des dépendances. Chaque étape renvoie à son runbook, qui contient la procédure exacte et les
pièges rencontrés.

| # | Étape | Runbook | Statut |
|---|---|---|---|
| 0 | Comprendre le système documentaire avant de toucher au lab | [[briques/00-socle-documentaire]] | `wip` |
| 1 | Hôte KVM, Docker, Dockur, réseau macvlan | [[briques/01-socle-lab]] | `done` |
| 2 | Forêt `aiitops.local`, DNS, FSMO | [[briques/02-ad-ds]] | `done` |
| 3 | Second contrôleur, réplication, DHCP | [[briques/03-dc2-replication]] | `wip` |
| 4 | PKI&nbsp;: racine hors ligne, autorité émettrice, CRL | [[briques/04-pki-adcs]] | `spec` |
| 5 | Serveur Linux MCP, compte de service, surface d'outils | [[briques/05-serveur-mcp]] | `wip` |
| 6 | Postgres et rôles séparés | [[briques/06-postgres]] | `spec` |
| 7 | RAG documentaire et outils MCP en lecture | [[briques/07-rag-mcp]] | `spec` |
| 8 | Pilotage Hermes, approbations, journal | [[briques/08-pilotage-hermes]] | `wip` |
| 9 | Automatisation Dockur idempotente | [[briques/09-automatisation-dockur]] | `spec` |

## Ce qu'il faut savoir avant de commencer

- **Deux adresses par maquette.** Lire [[adr/ADR-004-adressage-dockur]] avant le premier `ping` qui échoue.
- **Une page n'est vraie que si elle est `verified`.** Le statut est dans le frontmatter, et il est contrôlé en CI.
- **Les commandes se copient.** Si une procédure n'a pas été exécutée, elle est marquée `Non exécuté — à valider`.

## Prérequis matériels

| Ressource | Minimum constaté |
|---|---|
| Hôte KVM | 12 vCPU, 125 Go de RAM (`srv-linux`) |
| Stockage | 636 Go sur `/vm-gold`, dont 27 Go libres au 9/12 — à surveiller |
| Réseau | un /24 dédié, passerelle `.254` |
| Poste | un client Windows pour les tests d'authentification |