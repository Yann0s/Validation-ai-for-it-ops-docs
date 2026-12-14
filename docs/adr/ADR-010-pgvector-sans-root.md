---
title: "ADR-010 — pgvector installé sans root, depuis le paquet Ubuntu extrait"
adr: 10
status: superseded
date: 2026-12-10
visibility: private
publish: false
updated: 2026-12-10
---

# ADR-010 — pgvector sans root, depuis le paquet Ubuntu extrait

> **Remplacé le 10/12 par [[adr/ADR-011-postgres-package]]** : le mot de passe `sudo` ayant été fourni, la pile
> packagée remplace l'extraction manuelle. Conservé pour la trace.


Remplace [[adr/ADR-009-similarite-exacte]], qui avait conclu un peu vite que `pgvector` était hors de portée.

## Contexte

`pgvector` est une extension C : elle doit être compilée contre les en-têtes de la même version majeure de Postgres,
ce qui demande `gcc` et `make`. Sur `vps`, ni l'un ni l'autre n'est présent, et `sudo` demande un mot de passe.

Mais l'extension n'a pas besoin d'être **compilée sur la machine** : Ubuntu la distribue déjà compilée pour
Postgres 18, dans un `.deb` qui n'exige aucun droit particulier pour être téléchargé puis décompressé.

## Options

1. **Compiler** (`gcc`, `make`, `postgresql-server-dev-18`) — impossible sans root.
2. **Attendre l'installation système** — délai inconnu, bloque la brique 06.
3. **Télécharger le `.deb` et l'extraire** dans l'arborescence du Postgres portable : `vector.so` dans
   `lib/postgresql/`, `vector.control` et les scripts dans `share/postgresql/extension/`.

## Décision

Option 3.

```
apt-get download postgresql-18-pgvector      # 0.8.1-2ubuntu0.1, 263 Ko, aucun root
dpkg-deb -x postgresql-18-pgvector_*.deb root
cp root/usr/lib/postgresql/18/lib/vector.so            ~/opt/pg18/lib/postgresql/
cp root/usr/share/postgresql/18/extension/vector*      ~/opt/pg18/share/postgresql/extension/
```

Puis, côté base : `create extension vector`, `alter table chunk alter column embedding type vector(1536) using
embedding::vector` (149 lignes, 0,1 s), et `create index ... using hnsw (embedding vector_cosine_ops)`.

## Conséquences

- La recherche passe par `embedding <=> $1::vector` et l'index HNSW est disponible ; le plan le confirme
  (`Index Scan using chunk_embedding_idx`) dès que le parcours séquentiel est désactivé. À 149 chunks le
  planificateur préfère le séquentiel : c'est normal, pas un défaut.
- Le code n'utilise plus de cosinus en Python : `rag/search.py` délègue la similarité à Postgres.
- L'extension **n'est pas gérée par un paquet** : une mise à jour de sécurité de `pgvector` ne sera pas appliquée
  automatiquement, et un `initdb` recréé devra être réapprovisionné. À inscrire dans l'exploitation, et à remplacer
  par l'installation `apt` dès que `sudo` est disponible.
- L'ABI est stable à l'intérieur d'une version majeure : un `.so` construit pour 18.x fonctionne sur 18.7. Un
  passage à Postgres 19 exigera un nouveau `.deb`.

## Ce qui invaliderait cette décision

Un `sudo apt install postgresql-18-pgvector` : on repasse alors sur le paquet géré, sans changer une ligne de code.
