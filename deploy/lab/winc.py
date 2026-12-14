#!/usr/bin/env python3
"""winc — pilotage des clients Windows du lab par SSH (remplace l'ancien /tmp/winc.py).

Usage :
  winc <hote> run "<commande>"          # execute une commande (powershell si pas de shell)
  winc <hote> put <local> <remote>      # copie un fichier
  winc <hote> get <remote> <local>      # rapatrie un fichier

Les hotes raccourcis sont resolus ici ; l'authentification utilise sshpass.
"""
import base64
import os
import subprocess
import sys

PASSWORD = os.environ.get("WINC_PASSWORD", "")

HOSTS = {
    "win-client-1": ("10.0.0.10.0.0.242", "User01"),
    "win-client-2": ("10.0.0.192.10.0.0.247User02"),
    "dc": ("10.0.0.10.0.0.241", "Administrateur"),
    "ad-controller": ("10.0.0.192.10.0.0.241Administrateur"),
}


def resolve(host):
    if host in HOSTS:
        return HOSTS[host]
    return host, os.environ.get("WINC_USER", "User02")


def ssh(host, remote_cmd, extra=()):
    ip, user = resolve(host)
    cmd = ["sshpass", "-p", PASSWORD, "ssh",
           "-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=10",
           *extra, f"{user}@{ip}", remote_cmd]
    return subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=180)


def main():
    if not PASSWORD:
        print("WINC_PASSWORD absent — le lire dans lab-credentials.txt (srv-linux:~/)", file=sys.stderr)
        return 2
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    host, action = sys.argv[1], sys.argv[2]

    if action == "run":
        cmd = sys.argv[3]
        if cmd.lower().startswith("powershell") or cmd.lower().startswith("cmd "):
            remote = cmd
        else:
            enc = base64.b64encode(cmd.encode("utf-16-le")).decode()
            remote = f"powershell -NoProfile -EncodedCommand {enc}"
        r = ssh(host, remote)
        out = (r.stdout or "") + (r.stderr or "")
        sys.stdout.write(out.replace("\r\n", "\n"))
        return r.returncode

    if action == "put":
        local, remote = sys.argv[3], sys.argv[4]
        ip, user = resolve(host)
        cmd = ["sshpass", "-p", PASSWORD, "scp",
               "-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=10",
               local, f"{user}@{ip}:{remote}"]
        r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=300)
        print("PUT", "OK" if r.returncode == 0 else "KO", r.stderr.strip()[:200])
        return r.returncode

    if action == "get":
        remote, local = sys.argv[3], sys.argv[4]
        ip, user = resolve(host)
        cmd = ["sshpass", "-p", PASSWORD, "scp",
               "-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=10",
               f"{user}@{ip}:{remote}", local]
        r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=300)
        print("GET", "OK" if r.returncode == 0 else "KO", r.stderr.strip()[:200])
        return r.returncode

    print(f"action inconnue : {action}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
