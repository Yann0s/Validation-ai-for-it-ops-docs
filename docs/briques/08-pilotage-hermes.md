---
title: "Pilotage Hermes — Desktop sur le Mac, Agent sur le VPS"
brick: 8
status: wip
depends_on: [05-serveur-mcp, 07-rag-mcp]
visibility: private
publish: false
updated: 2026-12-10
evidence:
  - evidence/2026-12-10-rag/10-mcp-hermes.txt
  - evidence/2026-12-10-rag/11-mcp-http.txt
---

# 08 · Pilotage Hermes

Hermes Desktop sur le Mac, Hermes Agent sur `vps`, les serveurs MCP du lab à portée. C'est la chaîne de pilotage
du projet — et la source du journal.

## Objectif

Qu'une session de travail (humain + agent) laisse une trace exploitable : ce qui a été demandé, ce qui a été
exécuté, avec quelle approbation, et sur quel état du lab.

## Décisions

- L'agent tourne **sur le VPS**, pas sur le Mac : les tâches longues survivent à la fermeture du portable.
- Les serveurs MCP sont déclarés côté agent ; le poste n'est qu'un client.
- **Écriture sur approbation explicite** pour AD, DNS, DHCP, PKI, et toute suppression de maquette.
- Le journal des prompts est exporté automatiquement ([[briques/00-socle-documentaire]]), jamais saisi.

## Chaîne

```
Hermes Desktop (Mac)
   │  tailnet, session persistante
   ▼
Hermes Agent (vps)
   ├── MCP docs   → RAG documentaire (lecture seule)
   ├── MCP lab    → srv-linux (AD, DNS, DHCP, PKI)
   ├── terminal   → srv-linux (docker, snapshots)
   └── state.db   → journal des prompts
```

## Procédure (à valider)

1. Déclarer les serveurs MCP dans la configuration de l'agent (transport, commande, portée).
2. Écrire la politique d'approbation : liste des outils qui exigent une confirmation, et ce que « confirmation »
   veut dire (une action, un diff, un délai).
3. Rejouer trois scénarios depuis un poste vierge : lecture doc, modification AD approuvée, action refusée.
4. Vérifier que chaque scénario a produit son entrée de journal.

## Pièges à éviter

- **Un agent qui a le droit d'écrire dans AD sans approbation.** Spectaculaire en démo, inacceptable en pratique —
  et c'est justement le sujet de la chaîne.
- **Un journal reconstitué après coup.** Il perd les impasses, qui sont la partie la plus utile à un apprenant.
- **Confondre session locale et session d'agent.** Deux historiques, deux vérités : c'est le VPS qui fait foi.

## État réel (10/12)

Le serveur MCP documentaire est déclaré côté agent et **interrogé de bout en bout** :

```
hermes mcp add docs --command /home/hermes/ai-for-it-ops-docs/rag/mcp_ro.sh
```

- transport stdio : l'agent lance `rag/mcp_ro.sh`, qui se connecte à Postgres avec le rôle `rag_ro`
  (lecture seule) — les identifiants sont lus dans `~/.hermes/.env`, jamais dans `config.yaml` ;
- `hermes mcp test docs` : connexion en 2,4 s, 5 outils découverts ;
- un processus Hermes neuf a répondu à « quelle commande sauvegarde la base ? » en citant
  `docs/briques/06-postgres.md#sauvegarde`, sans lecture préalable de ce fichier.

### Point d'accès partagé (HTTP)

Pour les clients qui ne vivent pas sur `vps` (Claude Code sur le Mac, agents du lab), le même serveur est exposé
en HTTP sur le tailnet : `http://100.86.98.63:8765/mcp`, jeton porteur obligatoire, unité `systemd --user`
versionnée dans `deploy/systemd/docs-mcp.service`.

```
systemctl --user status docs-mcp
curl -H "Authorization: Bearer $MCP_DOCS_TOKEN" http://100.86.98.63:8765/health
```

Vérifié le 10/12 : 401 sans jeton depuis `srv-linux`, 401 sans jeton en local, client MCP officiel (SDK 2.3.0,
streamable HTTP) connecté, 5 outils listés, recherche fonctionnelle. Le serveur est sans état (une connexion
Postgres par requête) et ne sert pas de flux SSE.

Le stdio reste la voie de l'agent local : pas de jeton, pas de port, pas de dépendance réseau
([[adr/ADR-012-mcp-http-partage]]).

## Checklist de validation

- [x] serveur MCP documentaire déclaré, testé, interrogé par un agent neuf
- [x] point d'accès HTTP partagé : jeton, unité `systemd --user`, client MCP officiel validé
- [x] le journal d'une session contient les prompts de cette session
- [ ] trois scénarios rejoués depuis un poste vierge
- [ ] une action refusée produit un message clair, pas une exception
- [ ] la coupure du Mac n'interrompt pas une tâche lancée sur le VPS
- [ ] politique d'approbation écrite, pas seulement appliquée

## Preuves

`evidence/2026-12-10-rag/10-mcp-hermes.txt` — `hermes mcp ls`, `hermes mcp test docs`, et la réponse d'un agent
neuf avec sa citation. `journal/prompts/` — export réel d'une session.