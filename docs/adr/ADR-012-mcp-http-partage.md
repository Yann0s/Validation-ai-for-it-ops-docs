---
title: "ADR-012 — Point d'accès MCP HTTP partagé sur le tailnet"
adr: 12
status: accepted
date: 2026-12-10
visibility: private
publish: false
updated: 2026-12-10
---

# ADR-012 — Point d'accès MCP HTTP partagé

## Contexte

Le serveur MCP documentaire est déclaré en stdio pour l'agent de `vps` : c'est suffisant pour l'agent qui vit sur
la même machine, pas pour les autres clients du projet — Claude Code sur le Mac, les agents du lab, un futur client
tiers. Un serveur stdio ne se partage pas : chaque client spawn son propre processus.

## Options

1. **Rien** : chaque client lance son propre serveur stdio, avec sa propre copie du corpus.
2. **Point d'accès HTTP sur le tailnet**, avec un jeton porteur, servi par une unité `systemd --user`.
3. **`tailscale serve`** devant un serveur HTTP local, avec l'authentification de Tailscale.
4. **Tunnel SSH** par client — pas un service, et une configuration par poste.

## Décision

Option 2. `rag/mcp_server.py --http` expose `POST /mcp` (JSON-RPC 2.0) et `GET /health`, écoutant sur l'adresse
tailnet `100.86.98.63:8765`, jeton `MCP_DOCS_TOKEN` obligatoire (lu dans `~/.hermes/.env` par `rag/mcp_ro.sh`).
L'unité `deploy/systemd/docs-mcp.service` est versionnée dans le dépôt et liée dans `~/.config/systemd/user/`.

Le transport stdio reste en place pour l'agent local : pas de jeton à gérer, pas de port, pas de dépendance réseau
pour le cas d'usage principal.

## Conséquences

- Un seul code, deux transports ; `handle()` est partagé, seule la boucle d'entrée/sortie change.
- Le serveur est **sans état** : une connexion Postgres par requête, aucune session MCP conservée. Les clients qui
  exigent un flux SSE serveur ne sont pas servis — c'est le cas rare, et le SDK officiel (`mcp` 2.3.0, transport
  streamable HTTP) fonctionne, vérifié en preuve.
- Le jeton est un secret de `.env` : rotation = modifier la valeur puis `systemctl --user restart docs-mcp`.
- `ExecStartPre=pg_isready` évite la course au démarrage entre le cluster et le service ; `Restart=on-failure`
  absorbe le reste. `Linger=yes` est déjà actif : le service tourne sans session ouverte.
- Le corpus servi est **privé** (visibilité `private` incluse). Le tailnet est chiffré et privé, mais il n'est pas un
  contrôle d'accès : le jeton l'est. Toute machine du tailnet sans jeton reçoit 401.
- Trace : `journalctl --user -u docs-mcp` journalise chaque requête avec l'adresse source et le code HTTP.

## Ce qui invaliderait cette décision

Un besoin de TLS applicatif, de quotas par utilisateur ou d'accès hors tailnet : on passerait alors à
`tailscale serve` (option 3) avec une authentification par identité plutôt que par jeton partagé.