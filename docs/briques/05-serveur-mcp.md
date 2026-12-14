---
title: "Serveur Linux MCP — surface d'outils AD / DNS / DHCP / PKI"
brick: 5
status: wip
depends_on: [04-pki-adcs]
visibility: private
publish: false
updated: 2026-12-09
---

# 05 · Serveur Linux MCP

`srv-linux`, conteneur Linux du lab. Il porte les serveurs MCP qui exposent l'infrastructure Windows aux agents.

## Objectif

Qu'un agent puisse lire et modifier AD, DNS, DHCP et la PKI par des outils nommés, avec un compte à privilège
minimal et une trace auditable de chaque appel.

## Décisions

- Un conteneur, plusieurs serveurs MCP : le conteneur isole le réseau, les serveurs restent séparés par domaine
  d'outils.
- **Lecture libre, écriture sous approbation** (voir [[briques/08-pilotage-hermes]]). C'est la règle du projet,
  pas un réglage par défaut.
- Compte de service dédié plutôt que `Domain Admin` : le lab doit montrer la bonne pratique, pas seulement la
  démonstration.

## Procédure (à valider)

1. Inventorier ce que `srv-linux` exécute déjà. Constaté le 9/12 : conteneur `qemux/qemu` sur
   `10.0.0.10.0.0.248` — donc une VM QEMU conteneurisée, pas une maquette Dockur. Adressage interne, image
   invitée et services à documenter.
2. Déclarer la surface d'outils, un fichier par serveur : `mcp/ad.json`, `mcp/dns.json`, `mcp/dhcp.json`,
   `mcp/pki.json` — nom d'outil, paramètres, portée, lecture ou écriture.
3. Créer le compte de service et ses délégations (ou une gMSA), puis vérifier par un **refus attendu**.
4. Journaliser : chaque appel produit une ligne (outil, paramètres, résultat, identité).

## Surface cible

| Outil | Portée | Mode |
|---|---|---|
| `ad_user_search`, `ad_user_get` | lecture des objets utilisateurs | lecture |
| `ad_user_create`, `ad_group_add_member` | écriture annuaire | approbation |
| `dns_record_list`, `dns_record_add` | zones `aiitops.local` | lecture / approbation |
| `dhcp_scope_list`, `dhcp_lease_list` | étendues et baux | lecture |
| `pki_request_cert`, `pki_revoke_cert` | autorité émettrice | approbation |

## Pièges à éviter

- **`Domain Admin` « pour que ça marche ».** Ça marche, et ça invalide la démo.
- **Un outil qui accepte du texte libre comme filtre LDAP.** Injection garantie ; les paramètres sont typés.
- **Pas de journal.** Sans trace, impossible de distinguer une action de l'agent d'une action humaine.

## Checklist de validation

- [ ] inventaire de `srv-linux` écrit dans cette page
- [ ] un appel MCP réussi par domaine d'outils
- [ ] un refus attendu, avec le message d'erreur exact
- [ ] trace côté Windows (journal de sécurité) pour un appel d'écriture
- [ ] compte de service documenté, portée minimale prouvée

## Preuves

`evidence/05-mcp/` — à créer.