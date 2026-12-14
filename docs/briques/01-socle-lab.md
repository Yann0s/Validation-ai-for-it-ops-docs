---
title: "Socle lab — KVM, Docker, Dockur, réseau macvlan"
brick: 1
status: done
depends_on: [00-socle-documentaire]
visibility: private
publish: false
updated: 2026-12-09
---

# 01 · Socle lab

Hôte `srv-linux` (12 vCPU, 125 Go de RAM, `[ip lab tailnet]` sur le tailnet). Les maquettes Windows sont des conteneurs
Dockur/Docker, pas des VM QEMU gérées à la main.

## Objectif

Pouvoir créer, démarrer, restaurer et détruire une maquette Windows Server en quelques minutes, avec un adressage
stable et un accès console utilisable à distance.

## Décisions

- [[adr/ADR-004-adressage-dockur|ADR-004]] — deux adresses par maquette : celle du conteneur et celle de l'invité.
- Dockur plutôt qu'un hyperviseur classique : la définition de la machine est un `docker-compose.yml` versionné,
  donc relisible et rejouable.
- `DISK_FMT=qcow2` sur `ad-controller-2` pour garder un disque fin et snapshottable.

## Procédure

1. Stockage : les disques des invités vivent sous `/vm-gold/dockur/<nom>`, montés dans `/storage`.
2. Définition : un service par maquette dans `docker/docker-compose.yml` (image `dockurr/windows`), avec
   `VERSION`, `LANGUAGE`, `REGION`, `KEYBOARD`, `RAM_SIZE`, `CPU_CORES`, `DISK_SIZE`, `DHCP: "Y"`, `IP`,
   `GATEWAY`, `DNS`, `COMMAND` (script OEM d'installation).
3. Périphériques : `/dev/kvm` et `/dev/net/tun` en `devices`, `NET_ADMIN` en `cap_add`.
4. Réseau : macvlan sur `10.0.0.0/24`, passerelle `.254`. Un shim (`docker/setup-macvlan-shim.sh`) permet à
   l'hôte de joindre les invités.
5. Console : tunnel SSH depuis `srv-linux`, `-L 5901:10.0.0.192.10.0.0.2400` (SRV-DC) et `-L 5903:10.0.0.10.0.0.0.0.244  (SRV-DC2), puis un client VNC.

## Pièges rencontrés

- **Deux IP par machine.** Le conteneur garde `.240`, l'invité prend `.241` par DHCP. Confondre les deux fait
  diagnostiquer un problème réseau qui n'existe pas. Le tableau d'adressage doit toujours nommer les deux.
- **`/dev/kvm` absent = VM inutilisable.** Sans lui, Dockur démarre mais l'invité rame à un niveau qui ne se
  répare pas : c'est un préflight, pas un diagnostic.
- **Le shim macvlan est nécessaire** pour que l'hôte parle aux invités ; sans lui, `ping` échoue alors que la
  maquette fonctionne.
- **`/vm-gold` se remplit vite** (636 Go, 96 % occupé au 9/12) : la place des snapshots est un sujet de
  planification, pas d'urgence.

## Checklist de validation

- [ ] `docker compose up -d` crée les trois maquettes
- [ ] chaque invité répond sur son IP invitée, pas seulement sur celle du conteneur
- [ ] console VNC accessible par tunnel SSH
- [ ] snapshot pris, restauré, et durée mesurée
- [ ] `/dev/kvm` contrôlé avant démarrage

## Preuves

À rapatrier depuis `srv-linux` : sortie de `docker compose config`, `ls -l /dev/kvm`, `ip -br a` sur l'hôte, capture
VNC. Cette brique était `done` avant l'ouverture du dépôt ; elle repassera `verified` quand les preuves seront
committées.