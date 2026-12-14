---
title: "Socle documentaire — dépôt, schéma, site, journal"
brick: 0
status: wip
depends_on: []
visibility: public
publish: true
updated: 2026-12-09
evidence:
  - evidence/2026-12-09-socle-doc/01-doc-status.txt
  - evidence/2026-12-09-socle-doc/06-quartz-build.txt
---

# 00 · Socle documentaire

Cette brique ne décrit pas le lab : elle décrit **le système qui documente le lab**. Elle passe en premier parce
que tout le reste s'écrit dedans.

## Objectif

Un dépôt unique, un schéma de frontmatter, un site dérivé, et un journal alimenté par Hermes — de sorte qu'aucune
information ne soit saisie deux fois.

## Décisions

- [[adr/ADR-001-docs-as-code|ADR-001]] — le markdown versionné est la source de vérité, pas un wiki applicatif.
- [[adr/ADR-002-depot-unique|ADR-002]] — un seul dépôt `ai-for-it-ops-docs`, deux sorties (publique filtrée, privée).
- [[adr/ADR-003-quartz|ADR-003]] — Quartz pour le web, Obsidian pour l'édition.
- [[adr/ADR-006-journal-automatique|ADR-006]] — le journal des prompts est exporté depuis `~/.hermes/state.db`.

## Procédure

1. **Dépôt** — privé, `Yann0s/ai-for-it-ops-docs`. Cloné sur `vps` dans `~/ai-for-it-ops-docs`.
2. **Schéma** — frontmatter obligatoire (`title`, `brick`, `status`, `depends_on`, `visibility`, `publish`,
   `updated`), documenté dans `AGENTS.md`.
3. **Vérification** — `python3 tools/doc-status.py --check` valide les clés, la cohérence `publish`/`visibility`,
   les preuves des pages `verified`, l'unicité des numéros et la résolution des wikilinks.
4. **DAT généré** — `python3 tools/doc-status.py --write-dat` injecte le tableau de statut entre les marqueurs
   `<!-- STATUS:BEGIN -->` et `<!-- STATUS:END -->` de `docs/dat/dat.md`.
5. **Journal** — `python3 tools/journal-export.py --since AAAA-MM-JJ` écrit dans `journal/prompts/`, avec
   caviardage et compteur de remplacements. `--check` échoue si un motif sensible subsiste.

## Pièges rencontrés

- **Deux endroits pour un statut.** Un tableau de DAT saisi à la main dérive en une semaine. D'où l'injection :
  le tableau n'est jamais édité directement, il est régénéré.
- **`publish` et `visibility` peuvent se contredire.** Le filtre du site public lit `publish`, la politique de
  confidentialité lit `visibility`. Une page avec `visibility: private` et `publish: true` fuiterait : c'est une
  erreur bloquante, pas un avertissement.
- **Les preuves vides passent inaperçues.** Un fichier de 0 octet satisfait « la preuve existe ». Le contrôle
  vérifie aussi la taille.

## Checklist de validation

- [x] Dépôt créé, privé, avec README et `AGENTS.md`
- [x] `doc-status.py --check` passe sur l'arborescence initiale
- [x] Tableau de statut généré dans le DAT
- [x] Export du journal testé sur une session réelle, caviardage actif
- [x] Site Quartz construit en local (21 pages → 219 fichiers, 4 s)
- [ ] Déploiement GitHub Pages de la cible publique
- [ ] Cron de reconstruction de la cible privée sur `vps`

## Preuves

`evidence/2026-12-09-socle-doc/` — sorties de `doc-status.py` et de l'export du journal.