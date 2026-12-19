---
title: "ADR-004 — Deux adresses par maquette Dockur"
adr: 4
status: accepted
date: 2026-12-09
visibility: private
publish: false
updated: 2026-12-09
---

# ADR-004 — Deux adresses par maquette Dockur

## Contexte

Dockur exécute Windows dans un conteneur Docker avec macvlan et `DHCP: "Y"`. Le conteneur et l'invité ont donc
chacun une adresse sur `10.10.10.0/24`. Les tableaux d'adressage existants mélangent parfois les deux.

## Options

1. Une seule adresse documentée, « celle qu'on utilise ».
2. Les deux adresses, nommées explicitement, dans un tableau unique.

## Décision

Option 2. Convention&nbsp;: `container` et `guest`, toujours nommés. `lab.yaml` porte les deux, et aucun document ne
cite une adresse sans son rôle.

## Conséquences

- Fini les diagnostics fantômes&nbsp;: `ping .240` qui échoue ne veut pas dire que la machine est en panne.
- Le tunnel VNC pointe le conteneur (`.240:5900`), l'administration pointe l'invité (`.241`). La distinction est
  visible dans chaque procédure.
- Contrepartie&nbsp;: un peu plus verbeux dans les tableaux. C'est le prix d'un adressage qui ne se confond pas.