---
title: "Décisions de cadrage — documentation et RAG"
status: accepted
date: 2026-12-09
visibility: private
publish: false
updated: 2026-12-09
---

# Décisions de cadrage — documentation et RAG

Validées par Yann0s le 9 décembre 2026, après lecture des deux notes d'architecture. Elles fondent les ADR 001 à 008.

| # | Décision | Conséquence |
|---|---|---|
| D1 | Dépôt unique `ai-for-it-ops-docs`, privé | deux sorties (publique filtrée, privée) depuis une seule copie |
| D2 | Site privé servi sur `vps` derrière le tailnet | aucun port public ouvert, accès déjà en place |
| D3 | Embeddings par API au démarrage&nbsp;: `text-embedding-3-small` | pas d'`ollama`, pas de dépendance à `srv-linux` pour le RAG |
| D4 | `embeddinggemma-2` réservé au cas multimodal | décision reportée&nbsp;; réindexation complète si bascule |
| D5 | Le dépôt de doc héberge aussi `journal/` | le « comment on y est arrivé » reste dans le même dépôt |
| D6 | Parcours apprenant publié à partir de trois briques `verified` | pas de vitrine à trous |
| D7 | Agent&nbsp;: lecture libre, écriture sur approbation explicite, compte de service dédié | s'applique à AD, DNS, DHCP, PKI |
| D8 | Séquence des briques validée&nbsp;: 00 → 09, avec Hermes tôt et Postgres avant le RAG | voir `docs/dat/dat.md` §3 |
| D9 | Pas de maquette macOS dans le périmètre | Dockur macOS hors scope, pour raison de licence et d'absence de GPU |

## Ce que ces décisions excluent

- Un wiki applicatif (Wiki.js, BookStack, Notion) comme source de vérité.
- Un modèle d'embedding auto-hébergé sur `vps`&nbsp;: la machine n'a pas la marge, et l'API coûte quelques centimes
  par an.
- Une maquette macOS&nbsp;: la licence Apple ne suit pas, et sans accélération GPU la démo n'apporterait rien à
  l'administration d'infra.

## Prochaine revue

Au passage de la brique 04 (PKI), pour vérifier que les décisions tiennent devant la réalité du lab — en particulier
D7 (approbations) et D2 (site privé).