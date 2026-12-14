#!/usr/bin/env bash
# Sauvegarde logique de la base documentaire, rotation incluse.
#   rag/backup.sh                 -> ~/backups/pg/docs-<horodatage>.dump
#   KEEP=30 rag/backup.sh         -> conserve 30 archives
set -euo pipefail

DEST="${BACKUP_DIR:-$HOME/backups/pg}"
KEEP="${KEEP:-14}"
DB="${PGDATABASE:-docs}"

mkdir -p "$DEST"
STAMP="$(date +%Y%m%dT%H%M%S)"
OUT="$DEST/${DB}-${STAMP}.dump"

pg_dump -h /var/run/postgresql -p 5432 -U hermes -d "$DB" -Fc -f "$OUT"
SIZE="$(du -h "$OUT" | cut -f1)"

# rotation : on garde les KEEP plus récents
ls -1t "$DEST/${DB}"-*.dump | tail -n +$((KEEP + 1)) | xargs -r rm --

echo "$(date -Is)  $OUT  $SIZE  ($(ls -1 "$DEST/${DB}"-*.dump | wc -l) archives)"