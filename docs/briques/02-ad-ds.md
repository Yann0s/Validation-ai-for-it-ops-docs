---
title: "AD DS — forêt aiitops.local, DNS, FSMO"
brick: 2
status: done
depends_on: [01-socle-lab]
visibility: private
publish: false
updated: 2026-12-09
---

# 02 · Active Directory Domain Services

Premier contrôleur `ad-controller` (invité `10.0.0.241`), forêt et domaine `aiitops.local`.

## Objectif

Un annuaire fonctionnel, avec un DNS intégré, des rôles FSMO identifiés et une base d'objets réaliste pour les
démos MCP (utilisateurs, groupes, unités d'organisation).

## Décisions

- Domaine `aiitops.local`, un seul niveau — un lab n'a pas besoin de plusieurs arborescences.
- Tous les FSMO sur `ad-controller` au départ ; la bascule est testée à la brique 03.
- Le mot de passe du lab vit dans `seed/ad_seed.json`, hors du dépôt de documentation.

## Procédure

```
Install-ADDSForest -DomainName aiitops.local -InstallDns `
  -DomainNetbiosName AIITOPS -ForestMode WinThreshold -DomainMode WinThreshold `
  -SafeModeAdministratorPassword (Read-Host -AsSecureString) -Force
```

Puis, sur le serveur : vérification DNS (`Resolve-DnsName aiitops.local`), détenteurs FSMO
(`netdom query fsmo`), et création des OU et des comptes depuis le seed.

## Pièges rencontrés

- **IPv6 fantôme.** Le DHCPv6 du routeur réinscrit des AAAA publiques même avec `RouterDiscovery` coupé. Il faut
  désactiver **les deux** (`RouterDiscovery` et `Dhcp` sur l'interface) puis nettoyer les zones : au final, zéro
  AAAA dans `aiitops.local` et `_msdcs`.
- **Heure et DNS avant tout le reste.** Une promotion qui échoue est presque toujours un problème de résolution
  ou d'horloge, pas d'AD.
- **Le profil utilisateur change après promotion** (brique 03) : les réglages de console et de clavier doivent être
  réappliqués au nouveau profil, sinon le clavier AZERTY revient en US au pire moment.

## Checklist de validation

- [ ] `dcdiag` sans erreur sur le contrôleur
- [ ] zone `aiitops.local` résolue depuis un client
- [ ] zéro AAAA dans les zones interne et `_msdcs`
- [ ] FSMO listés et cohérents
- [ ] authentification d'un compte du seed depuis un client

## Preuves

À rapatrier : `dcdiag /v`, `Get-ADDomain`, `Get-ADForest`, export des zones, `netdom query fsmo`.