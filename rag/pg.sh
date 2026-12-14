#!/usr/bin/env bash
# DÉPRÉCIÉ (ADR-011) : le cluster packagé `18/main` remplace l'instance portative.
# Conservé le temps de vérifier qu'aucune donnée ne manque dans ~/pgdata.
# Contrôle de l'instance Postgres portative (binaires, sans root).
set -euo pipefail

PG_BIN="$HOME/opt/pg18/bin"
PGDATA="$HOME/pgdata"
SOCK="$HOME/pgsock"
PORT="${PGPORT:-5433}"
LOG="$PGDATA/server.log"

mkdir -p "$SOCK"

case "${1:-status}" in
  start)
    if "$PG_BIN/pg_ctl" -D "$PGDATA" status >/dev/null 2>&1; then
      echo "déjà démarré"
    else
      "$PG_BIN/pg_ctl" -D "$PGDATA" \
        -o "-p $PORT -c listen_addresses=127.0.0.1 -c unix_socket_directories=$SOCK" \
        -l "$LOG" -w start
    fi
    ;;
  stop)
    "$PG_BIN/pg_ctl" -D "$PGDATA" -m fast -w stop
    ;;
  status)
    "$PG_BIN/pg_ctl" -D "$PGDATA" status || true
    ;;
  log)
    tail -n 40 "$LOG"
    ;;
  *)
    echo "usage : $0 {start|stop|status|log}" >&2
    exit 2
    ;;
esac