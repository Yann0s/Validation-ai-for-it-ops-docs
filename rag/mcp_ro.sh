#!/usr/bin/env bash
# Lance le serveur MCP documentaire avec le rôle PostgreSQL en lecture seule.
#
# Hermes ne transmet qu'un environnement filtré aux serveurs MCP stdio : les identifiants
# sont donc lus ici, dans ~/.hermes/.env, et jamais écrits dans config.yaml ni dans le dépôt.
set -euo pipefail

ENV_FILE="${HERMES_HOME:-$HOME/.hermes}/.env"
if [ ! -f "$ENV_FILE" ]; then
  echo "mcp_ro.sh : $ENV_FILE introuvable" >&2
  exit 1
fi

read_env() { grep -m1 "^$1=" "$ENV_FILE" | cut -d= -f2- | tr -d '"' | tr -d "'" | tr -d '\r'; }

PGPASSWORD_VALUE="$(read_env RAG_RO_PASSWORD)"
if [ -z "$PGPASSWORD_VALUE" ]; then
  echo "mcp_ro.sh : RAG_RO_PASSWORD absente de $ENV_FILE" >&2
  exit 1
fi

export PGHOST=127.0.0.1
export PGPORT=5432
export PGUSER=rag_ro
export PGDATABASE=docs
export PGPASSWORD="$PGPASSWORD_VALUE"

# jeton du point d'accès HTTP partagé (sans objet en stdio)
MCP_DOCS_TOKEN_VALUE="$(read_env MCP_DOCS_TOKEN)"
if [ -n "$MCP_DOCS_TOKEN_VALUE" ]; then
  export MCP_DOCS_TOKEN="$MCP_DOCS_TOKEN_VALUE"
fi

exec /home/hermes/opt/labrag/bin/python /home/hermes/ai-for-it-ops-docs/rag/mcp_server.py "$@"