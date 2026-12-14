---
title: "ADR-005 — CRL et AIA en HTTP, pas en LDAP"
adr: 5
status: accepted
date: 2026-12-09
visibility: private
publish: false
updated: 2026-12-09
---

# ADR-005 — CRL et AIA en HTTP, pas en LDAP

## Contexte

L'autorité émettrice doit publier sa CRL et son certificat quelque part. Les valeurs par défaut d'AD CS pointent
souvent vers `ldap:///CN=…` ou `file://…`, ce qui fonctionne pour une machine jointe au domaine et échoue partout
ailleurs.

## Options

1. Valeurs par défaut (`ldap://`, `file://`) — zéro configuration.
2. HTTP sur l'autorité émettrice, avec un répertoire servi par IIS ou nginx.
3. HTTP hébergé ailleurs (conteneur du lab).

## Décision

Option 2, avec les URL annoncées dans le certificat&nbsp;: `http://pki.aiitops.local/crl/` et `.../certs/`.

## Conséquences

- Un client Linux, un conteneur ou un poste non joint peut valider une chaîne et vérifier une révocation.
- La révocation devient démontrable&nbsp;: on révoque, on republie, on vérifie depuis un client hors domaine.
- Contrepartie&nbsp;: il faut penser à republier la CRL (tâche planifiée) et à laisser le service HTTP accessible
  aux clients concernés — donc l'inclure dans la matrice de flux du DAT.