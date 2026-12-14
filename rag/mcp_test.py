#!/usr/bin/env python3
"""Client de test du serveur MCP : lance le serveur, joue une séquence, imprime les réponses.

    python3 rag/mcp_test.py
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

CALLS = [
    {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
    {"jsonrpc": "2.0", "method": "notifications/initialized"},
    {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
     "params": {"name": "docs_search", "arguments": {"query": "comment promouvoir un second contrôleur de domaine ?", "k": 3}}},
    {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
     "params": {"name": "docs_search", "arguments": {"query": "Install-ADDSForest", "k": 2}}},
    {"jsonrpc": "2.0", "id": 5, "method": "tools/call",
     "params": {"name": "docs_status", "arguments": {}}},
    {"jsonrpc": "2.0", "id": 6, "method": "tools/call",
     "params": {"name": "docs_adr", "arguments": {"topic": "CRL"}}},
]


def main():
    payload = "\n".join(json.dumps(call, ensure_ascii=False) for call in CALLS) + "\n"
    process = subprocess.run(
        [sys.executable, str(HERE / "mcp_server.py")],
        input=payload, capture_output=True, text=True, timeout=120,
    )
    if process.stderr.strip():
        print("[stderr]", process.stderr.strip(), file=sys.stderr)

    for line in process.stdout.splitlines():
        message = json.loads(line)
        label = f"#{message.get('id')}"
        if message.get("id") == 2:
            names = [tool["name"] for tool in message["result"]["tools"]]
            print(f"{label} outils : {', '.join(names)}")
            continue
        if message.get("id") == 1:
            print(f"{label} serveur : {message['result']['serverInfo']['name']} "
                  f"protocole {message['result']['protocolVersion']}")
            continue
        result = message.get("result", {})
        if "content" in result:
            body = json.loads(result["content"][0]["text"])
            print(f"\n{label} {'ERREUR' if result.get('isError') else ''}")
            print(json.dumps(body, ensure_ascii=False, indent=2)[:900])
        else:
            print(f"\n{label} {json.dumps(result, ensure_ascii=False)[:400]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())