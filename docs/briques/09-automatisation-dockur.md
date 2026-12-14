---
title: "Automatisation Dockur — lab.yaml, labctl, idempotence"
brick: 9
status: spec
depends_on: [01-socle-lab, 08-pilotage-hermes]
visibility: private
publish: false
updated: 2026-12-09
---

# 09 · Automatisation Dockur

> Non exécuté — à valider. Dernière brique, volontairement : automatiser ce qui n'est pas encore reproductible à la
> main ne produit que de l'échec plus vite.

## Objectif

Qu'un agent (ou un humain) parte d'un hôte vierge et obtienne le lab complet, vérifié, puis le détruise proprement —
sans qu'aucune adresse IP ni taille de RAM soit écrite ailleurs que dans `lab.yaml`.

## Décisions

- `lab.yaml` est la **source unique** : une IP ou une taille de disque écrite ailleurs est un bug.
- `labctl` génère `docker-compose.yml` et les scripts OEM, puis valide. Il ne « répare » pas à la main.
- Trois verbes seulement : `up`, `verify`, `down`. Un quatrième serait une fuite de périmètre.

## Contrat

```
labctl up      # préflight /dev/kvm, réseau, stockage → rendu compose → démarrage → attente de disponibilité
labctl verify  # rejoue les checklists des briques déclarées `required` pour la cible
labctl down    # arrêt, conservation ou destruction explicite des volumes
```

Idempotence : un second `up` sans changement ne doit produire aucun diff de conteneur. Un `down` suivi de `up`
doit retrouver le même adressage.

## Ce que l'agent doit refuser

- Écrire une IP en dur dans un fichier généré.
- Démarrer sans `/dev/kvm`.
- Détruire un volume sans confirmation nommée (`--destroy-volumes`).

## Checklist de validation

- [ ] `lab up` depuis un hôte vierge, sans intervention manuelle
- [ ] `lab verify` vert sur les briques marquées `required`
- [ ] second `up` : aucun redémarrage inutile
- [ ] `lab down` propre, volumes conservés par défaut
- [ ] aucune adresse en dur hors `lab.yaml` (contrôle par grep)

## Preuves

`evidence/09-automatisation/` — à créer : sorties des trois verbes, diff avant/après.