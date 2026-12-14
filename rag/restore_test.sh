#!/usr/bin/env bash
# Test de restauration réel : sauvegarde -> base jetable -> contrôle -> suppression.
#
#   rag/restore_test.sh              # utilise la sauvegarde la plus récente
#   rag/restore_test.sh <fichier>
#
# Note : la base de test est clonée depuis `docs` (template) pour hériter de l'extension
# `vector` — CREATE EXTENSION exige un superutilisateur, et le rôle applicatif n'en est pas un.
# Les tables sont ensuite supprimées pour que la restauration recrée réellement schéma et données.
set -euo pipefail

DUMP="${1:-$(ls -1t "$HOME/backups/pg"/docs-*.dump | head -1)}"
TEST_DB="docs_restore_test"
PSQL=(psql -h /var/run/postgresql -p 5432 -U hermes -q -tA)

[ -f "$DUMP" ] || { echo "sauvegarde introuvable : $DUMP" >&2; exit 1; }

dropdb -h /var/run/postgresql -U hermes --if-exists "$TEST_DB"
createdb -h /var/run/postgresql -U hermes -T docs "$TEST_DB"
"${PSQL[@]}" -d "$TEST_DB" -c "drop table if exists chunk, ingest_run cascade" >/dev/null

START=$(date +%s%N)
# l'extension appartient à postgres : pg_restore ne peut pas commenter l'objet, sans conséquence
pg_restore -h /var/run/postgresql -p 5432 -U hermes -d "$TEST_DB" --no-owner --no-privileges "$DUMP" 2>&1 \
  | grep -vE "must be owner of extension|COMMENT ON EXTENSION|errors ignored on restore|^$" || true
END=$(date +%s%N)

CHUNKS=$("${PSQL[@]}" -d "$TEST_DB" -c "select count(*) from chunk")
VECTORS=$("${PSQL[@]}" -d "$TEST_DB" -c "select count(embedding) from chunk")
DIMS=$("${PSQL[@]}" -d "$TEST_DB" -c "select vector_dims(embedding) from chunk limit 1")
NEIGHBOURS=$("${PSQL[@]}" -d "$TEST_DB" -c "select count(*) from (
  select path from chunk order by embedding <=> (select embedding from chunk limit 1) limit 3
) t where path is not null")

printf 'sauvegarde      : %s\n' "$(basename "$DUMP")"
printf 'durée restaure  : %s ms\n' "$(( (END - START) / 1000000 ))"
printf 'chunks          : %s\n' "$CHUNKS"
printf 'vecteurs        : %s (dimensions %s)\n' "$VECTORS" "$DIMS"
printf 'requête voisine : %s résultats\n' "$NEIGHBOURS"

dropdb -h /var/run/postgresql -U hermes "$TEST_DB"

if [ "$CHUNKS" -gt 0 ] && [ "$CHUNKS" = "$VECTORS" ] && [ "$DIMS" = "1536" ] && [ "$NEIGHBOURS" -gt 0 ]; then
  echo "RESTAURATION OK"
  exit 0
fi
echo "RESTAURATION EN ÉCHEC" >&2
exit 1