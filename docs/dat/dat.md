---
title: "DAT — architecture technique du lab et de la chaîne"
status: wip
visibility: private
publish: false
updated: 2026-12-12
---

# Document d'architecture technique

**Version**&nbsp;: v0.4 (socle documentaire, Postgres et RAG en service, PKI AD CS vérifiée et racine hors ligne, annuaire à deux contrôleurs rétabli)
**Portée**&nbsp;: lab de maquettes Windows Server / Active Directory piloté par agents MCP, et chaîne YouTube
« AI for IT & OPS ».
**Règle de version**&nbsp;: `v0.x` pendant la construction, `v1.0` au premier lab rejoué de bout en bout, puis un ADR
pour toute modification de cible.

| Version | Date | Changement |
|---|---|---|
| v0.1 | 2026-12-09 | cible initiale, 10 briques, 8 ADR |
| v0.2 | 2026-12-10 | socle documentaire et RAG en service (briques 00 et 07 `verified`), `pgvector` 0.8.1, ADR-009 puis ADR-010 |
| v0.3 | 2026-12-10 | bascule sur PostgreSQL packagé, rôles `rag_ro`/`rag_rw`, sauvegarde et restauration testées (brique 06 `verified`), ADR-011 |
| v0.4 | 2026-12-12 | PKI exécutée et vérifiée (brique 04 `verified`, 7 preuves) : racine hors ligne, CRL et AIA en HTTP, chaîne validée sur client ; second contrôleur retiré de la forêt (objet orphelin) **puis réintégré proprement** en fin de journée — promotion, réplication et SYSVOL vérifiés |

## 1 · Contexte et exigences

Le projet doit démontrer, en vidéo et de façon reproductible, qu'un agent peut administrer une infrastructure
Windows réelle (AD, DNS, PKI) via MCP, et documenter cette infrastructure dans un corpus interrogeable par
l'agent lui-même.

| Réf. | Exigence | Vérifiée par |
|---|---|---|
| EX-01 | Créer une maquette Windows Server en quelques minutes, sans intervention manuelle dans l'hyperviseur | brique 01 |
| EX-02 | Annuaire à deux contrôleurs, réplication mesurable | briques 02, 03 |
| EX-03 | PKI utilisable par les services Windows **et** par les clients Linux | brique 04 |
| EX-04 | Surface MCP d'administration, à privilège minimal et auditable | brique 05 |
| EX-05 | Documentation versionnée, interrogeable par un agent, avec citations | briques 00, 06, 07 |
| EX-06 | Chaîne de pilotage Mac → VPS → lab, avec journal des prompts | brique 08 |
| EX-07 | Déploiement du lab automatisé et idempotent | brique 09 |
| EX-08 | Aucun secret dans un dépôt public à l'issue de la phase 1 | revue de dépôt |

## 2 · Vue d'ensemble

Trois plans, un seul dépôt de documentation&nbsp;:

```
   Mac (Yann0s)                    vps (VPS)                     srv-linux (hôte KVM)
 ┌───────────────┐   tailnet    ┌──────────────────┐   tailnet   ┌────────────────────┐
 │ Hermes Desktop│─────────────▶│ Hermes Agent     │────────────▶│ Docker + Dockur    │
 │ Obsidian      │              │ Postgres+pgvector│             │  ad-controller   .240/.241│
 │ (édition)     │              │ RAG MCP (lecture)│             │  ad-controller-2  .244/.245│
 └───────────────┘              │ site privé Quartz│             │  win-client-1   .243/.242│
        │                       └──────────────────┘             │  srv-linux (MCP)   │
        │ git push                       ▲                       └────────────────────┘
        ▼                                │ git pull (cron 10 min)
 ┌──────────────────────────────────────────────────┐
 │ GitHub — ai-for-it-ops-docs (privé)              │
 │ docs/ · journal/ · evidence/ · lab.yaml · tools/ │
 └──────────────────────────────────────────────────┘
        │ build public (publish: true uniquement)
        ▼
   GitHub Pages — site public filtré
```

### Publication du corpus

| Cible | URL | Qui voit quoi |
|---|---|---|
| **Privée** | `http://vps.tail5243b2.ts.net:8111` | tailnet uniquement — toutes les pages, y compris `private` |
| **DAT seul** | `http://vps.tail5243b2.ts.net:8222` | tailnet — la racine redirige sur `/dat/` |
| **Publique** | `https://yann0s.github.io/ai-for-it-ops-docs/` | monde — seules les pages `publish: true` (accueil, brique 00 et quatre ADR) |

La cible privée est servie par une unité utilisateur `quartz-site.service` qui lance
`deploy/serve_site.py` (résout `/page` → `page.html`, Quartz émettant des liens sans extension),
exposée par `tailscale serve --http=8111` — aucun port public. La cible publique est le contenu de la
branche `gh-pages`, reconstruite et poussée à chaque publication. Procédure exacte&nbsp;: `site/README.md`.

## 3 · Briques et statut

Tableau **généré** par `tools/doc-status.py --write-dat`. Ne pas éditer à la main.

<!-- STATUS:BEGIN -->
| # | Brique | Statut | Dépend de | Vérifié le | Preuves |
|---|---|---|---|---|---|
| 00 | [Socle documentaire — dépôt, schéma, site, journal](/briques/00-socle-documentaire) | `wip` | — | — | 2 |
| 01 | [Socle lab — KVM, Docker, Dockur, réseau macvlan](/briques/01-socle-lab) | `done` | 00-socle-documentaire | — | 0 |
| 02 | [AD DS — forêt aiitops.local, DNS, FSMO](/briques/02-ad-ds) | `done` | 01-socle-lab | — | 0 |
| 03 | [Second contrôleur et réplication](/briques/03-dc2-replication) | `wip` | 02-ad-ds | — | 0 |
| 04 | [PKI — autorité de certification AD CS](/briques/04-pki-adcs) | `verified` | 02-ad-ds | 2026-12-12 | 7 |
| 05 | [Serveur Linux MCP — surface d'outils AD / DNS / DHCP / PKI](/briques/05-serveur-mcp) | `wip` | 04-pki-adcs | — | 0 |
| 06 | [Postgres — base du RAG et inventaire](/briques/06-postgres) | `verified` | 00-socle-documentaire | 2026-12-10 | 5 |
| 07 | [RAG documentaire — indexation, recherche hybride, MCP](/briques/07-rag-mcp) | `verified` | 06-postgres | 2026-12-10 | 5 |
| 08 | [Pilotage Hermes — Desktop sur le Mac, Agent sur le VPS](/briques/08-pilotage-hermes) | `wip` | 05-serveur-mcp, 07-rag-mcp | — | 2 |
| 09 | [Automatisation Dockur — lab.yaml, labctl, idempotence](/briques/09-automatisation-dockur) | `spec` | 01-socle-lab, 08-pilotage-hermes | — | 0 |
<!-- STATUS:END -->

## 4 · Adressage et flux

Source unique&nbsp;: `lab.yaml` à la racine du dépôt. Convention&nbsp;: chaque maquette a deux adresses — `container`
et `guest` ([[adr/ADR-004-adressage-dockur|ADR-004]]).

| Maquette | Conteneur | Invité | Rôle |
|---|---|---|---|
| `ad-controller` | 10.0.0.10.0.0.240 | 10.0.0.192.10.0.0.241remier contrôleur, PDC, FSMO |
| `ad-controller-2` | 10.0.0.10.0.0.0.0.2440.10.0.0.210.0.0.245ntrôleur, DNS, autorité émettrice (cible) |
| `win-client-1` | 10.0.0.10.0.0.243 |10.0.0.2438.10.242 | cli10.0.0.242 |
| `srv-linux` | à documenter | — | serveurs MCP |

Réseau `10.0.0.0/24`, passerelle `.254`. Les tunnels VNC visent le **conteneur** (`5900`), l'administration vise
l'**invité**.

| Flux | Source | Destination | Port | Usage |
|---|---|---|---|---|
| Pilotage | `vps` | `srv-linux` | 22 | docker, snapshots |
| MCP infra | `vps` | `srv-linux` | à définir | outils AD/DNS/DHCP/PKI |
| VNC | poste | `srv-linux` | 22 → 590x | console des maquettes |
| Documentation | `vps` | GitHub | 443 | pull du corpus |
| Embeddings | `vps` | OpenRouter | 443 | indexation uniquement |

## 5 · Identités et secrets

- Comptes du lab&nbsp;: créés depuis `seed/ad_seed.json`, **hors** du dépôt de documentation.
- Compte de service MCP&nbsp;: dédié, portée minimale, gMSA si le temps le permet. Jamais `Domain Admin`.
- Secrets d'infrastructure&nbsp;: `.env` non versionné, `.env.example` documenté. Le fichier `docker-compose.yml`
  ne doit contenir aucune valeur en clair (voir l'incident du 9/12).
- Le mot de passe de démonstration actuel est **déjà dans l'historique public**&nbsp;: rotation obligatoire avant la
  brique 04.

## 6 · PKI

Réalisé&nbsp;: racine autonome `SRV-PKI-RCA` (hors domaine), **hors ligne** après signature, et autorité émettrice
`SRV-PKI-ICA` jointe au domaine. CRL et AIA publiées en HTTP par l'autorité émettrice elle-même
(`pki.aiitops.local`), conformément à [[adr/ADR-005-pki-http|ADR-005]] : c'est la présence de ces extensions dans
le certificat de l'ICA qui conditionne l'émission, pas un réglage de la CA. Modèle `WebServer` en service,
révocation vérifiée depuis un client du domaine. Détail et pièges&nbsp;: [[briques/04-pki-adcs]].

## 7 · Données

| Base | Hôte | Contenu | Sauvegarde |
|---|---|---|---|
| `docs` | `vps` | index documentaire (chunks, vecteurs 1 536 d), cluster `18/main` port 5432, `pgvector` 0.8.1 | `pg_dump -Fc` quotidien, restauration testée (336 ms) |
| `lab_inv` (cible) | `vps` | inventaire des objets et des maquettes | idem |

RPO annoncé&nbsp;: 24 h. RTO annoncé&nbsp;: 1 h. **Les deux doivent être testés** (brique 06)&nbsp;; sinon ils sont
décoratifs.

## 8 · Surface MCP

Deux serveurs distincts, deux portées&nbsp;:

| Serveur | Contenu | Mode |
|---|---|---|
| `docs` | `docs_search`, `docs_get`, `docs_links`, `docs_adr`, `docs_status` | **en service** — stdio pour l'agent local, HTTP + jeton sur le tailnet (ADR-012), rôle `rag_ro` |
| `lab` | outils AD / DNS / DHCP / PKI | lecture libre, écriture sous approbation |

Toute écriture sur `lab` exige une approbation explicite et laisse une trace (journal applicatif + journal Windows).

## 9 · Pilotage Hermes

Desktop sur le Mac, agent sur `vps`, sessions persistantes&nbsp;: fermer le portable n'interrompt pas une tâche
lancée. Les prompts sont exportés depuis `~/.hermes/state.db` vers `journal/prompts/`
([[adr/ADR-006-journal-automatique|ADR-006]]). Détail&nbsp;: [[briques/08-pilotage-hermes]].

## 10 · Exploitation

- Postgres du RAG&nbsp;: cluster `18/main`, service `systemd` (démarrage au boot assuré par le paquet)&nbsp;;
  réindexation toutes les 10 minutes (`git pull` + `rag/index.py`), sauvegarde quotidienne à 03:15.
  Aucune supervision active&nbsp;: une panne ne se voit qu'à l'usage, et c'est assumé pour un lab.
- Reconstruction complète&nbsp;: `labctl down && labctl up && labctl verify` (cible, brique 09).
- Sauvegardes&nbsp;: Postgres nocturne, snapshots `srv-linux` avant chaque brique risquée.
- Supervision&nbsp;: à définir. Aucun engagement avant la brique 08.
- Contrainte connue&nbsp;: `/vm-gold` à 96&nbsp;% (27 Go libres) — à traiter avant toute nouvelle maquette.

## 11 · Risques

| Risque | Prob. | Impact | Mitigation | Déclencheur |
|---|---|---|---|---|
| Secret dans un dépôt public | avéré | moyen | rotation, `.env`, contrôle en CI | immédiat |
| Dérive doc / réalité | avéré | moyen | statut + preuves + CI | permanent |
| Licence Windows d'évaluation (180 j) | haute | moyen | snapshot de base + script de réarmement | brique 01 |
| `/vm-gold` saturé | haute | haut | purge des snapshots, extension du volume | avant brique 04 |
| PKI validée seulement dans le domaine | moyenne | haut | CRL/AIA en HTTP, test hors domaine | brique 04 |
| Agent avec trop de droits | moyenne | haut | compte dédié + approbation | brique 05 |
| Index RAG périmé | moyenne | moyen | `docs_status` + alerte 30 min | brique 07 |

## 12 · Décisions

| ADR | Sujet | Statut |
|---|---|---|
| [[adr/ADR-001-docs-as-code]] | documentation = code | accepté |
| [[adr/ADR-002-depot-unique]] | un dépôt, deux sorties | accepté |
| [[adr/ADR-003-quartz]] | Quartz + Obsidian | accepté |
| [[adr/ADR-004-adressage-dockur]] | deux adresses par maquette | accepté |
| [[adr/ADR-005-pki-http]] | CRL/AIA en HTTP | accepté |
| [[adr/ADR-006-journal-automatique]] | journal exporté | accepté |
| [[adr/ADR-007-postgres-pgvector]] | Postgres + pgvector | accepté |
| [[adr/ADR-008-embeddings-api]] | embeddings par API | accepté |
| [[adr/ADR-009-similarite-exacte]] | similarité exacte sans pgvector | remplacé |
| [[adr/ADR-010-pgvector-sans-root]] | pgvector installé sans root | remplacé |
| [[adr/ADR-011-postgres-package]] | bascule sur PostgreSQL packagé | accepté |
| [[adr/ADR-012-mcp-http-partage]] | point d'accès MCP HTTP partagé | accepté |

## 13 · Traçabilité

| Exigence | Brique | Preuve attendue |
|---|---|---|
| EX-01 | 01 | `docker compose config`, préflight KVM |
| EX-02 | 02, 03 | `dcdiag`, `repadmin /replsummary` |
| EX-03 | 04 | `certutil -CAInfo`, CRL en HTTP depuis un client hors domaine |
| EX-04 | 05 | appels MCP + journal Windows |
| EX-05 | 00, 06, 07 | `doc-status --check`, éval `recall@5` |
| EX-06 | 08 | trois scénarios rejoués + extrait de journal |
| EX-07 | 09 | `lab up` / `verify` / `down` |
| EX-08 | transverse | revue de dépôt, `grep` des motifs sensibles |