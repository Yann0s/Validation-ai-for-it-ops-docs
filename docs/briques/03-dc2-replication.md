---
title: "Second contrôleur et réplication"
brick: 3
status: wip
depends_on: [02-ad-ds]
visibility: private
publish: false
updated: 2026-12-12
---

# 03 · Second contrôleur, réplication

`ad-controller2` (conteneur `10.0.0.244`, invité `10.0.0.245promu contrôleur de domaine, réplication vérifiée
dans les deux sens. Il reste la bascule FSMO et le rapatriement des preuves : c'est ce qui maintient la brique en `wip`.

## Objectif

Prouver qu'un second contrôleur peut être ajouté sans casser l'annuaire, et que la réplication est mesurable —
deux choses qu'un agent MCP doit savoir vérifier, pas seulement provoquer.

## Décisions

- Deux contrôleurs, pas trois : suffisant pour démontrer la réplication et la bascule FSMO.
- **Aucun rôle DHCP sur les contrôleurs du lab.** Le DHCP est fourni par le réseau (routeur du lab) ;
  les DC ne portent qu'AD DS et DNS. Un service à bail sur un DC complique la sauvegarde et la restauration
  de l'annuaire sans rien apporter à la démonstration.
- `DISK_FMT=qcow2` sur `ad-controller2` (disque de 80 Go), OEM dédié dans `docker/oem-ad-controller-2/` pour l'automatisation
  de la promotion.

## Procédure

```
Install-ADDSDomainController -DomainName aiitops.local `
  -InstallDns -Credential (Get-Credential) -Force
```

Après redémarrage :

```
repadmin /replsummary
repadmin /showrepl
netdom query fsmo
```

Puis test de bascule : transfert d'un rôle FSMO vers `ad-controller2`, vérification, retour.

## Pièges rencontrés

- **Le profil de console change après promotion.** Le compte devient un compte de domaine
  (`aiitops\admin`, profil `C:\Users\Admin.AIITOPS`) : les réglages VNC/console et le clavier doivent être
  réappliqués pour **ce** profil-là. C'est la cause d'un « le clavier est repassé en US » difficile à expliquer.
- **Réplication « à zéro échec » n'est pas immédiate.** Après une promotion, il faut un cycle complet avant que
  `repadmin` soit propre. Mesurer avant de conclure produit un faux négatif.
- **Le DNS du second contrôleur doit être le premier**, pas la passerelle, sinon la promotion part en boucle de
  résolution.

## Reste à faire

- Bascule d'un rôle FSMO vers `ad-controller2`, vérification, retour.
- Rapatriement des preuves (voir plus bas) et passage en `verified`.

## Checklist de validation

- [x] second contrôleur promu, DNS installé
- [x] réplication à zéro échec dans les deux sens
- [ ] bascule FSMO testée et documentée
- [ ] preuves committées

## Preuves

À rapatrier : `repadmin /replsummary`, `repadmin /showrepl`, sortie `dcdiag`, événement DFSR 4604.