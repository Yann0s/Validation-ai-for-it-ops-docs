# Outils du lab

Scripts qui pilotent les maquettes Windows et qui n'ont pas leur place dans `/tmp` : un
`apt upgrade` ou une rotation de `systemd-tmpfiles` les efface, et le tournage d'un épisode ne
se rejoue pas toujours le lendemain.

## `winc.py` — piloter un client Windows en SSH

Depuis `srv-linux` (où `sshpass` est installé et où le réseau `10.0.0.0/24` est routé) :

```bash
python3 winc.py win-client-2 run "hostname"
python3 winc.py win-client-2 put ./script.ps1 C:/Lab/script.ps1
python3 winc.py win-client-2 get C:/Lab/captures/capture-20261212-184000.png ./local.png
```

Hôtes résolus en dur (`win-client-1`, `win-client-2`, `dc`) ; le mot de passe vient de `WINC_PASSWORD`.
**Depuis `vps`, `sshpass` est absent** : lancer le script *sur* `srv-linux`, ou copier le fichier là-bas
d'abord. Les commandes PowerShell passent en base64 UTF-16 (`-EncodedCommand`), ce qui évite tous
les problèmes d'échappement — c'est le piège qui coûte le plus de temps quand on appelle PowerShell
depuis deux shells imbriqués.

## `capture.ps1` + `mk_shortcut.ps1` — capture d'écran au clavier

Sur la VM cible (ex. `win-client-2`) :

```powershell
# une fois
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Lab\mk_shortcut.ps1
# puis, dans la session RDP : Ctrl+Alt+C
```

`mk_shortcut.ps1` crée un raccourci sur le Bureau dont la touche de raccourci est `Ctrl+Alt+C` ;
il appelle `capture.ps1`, qui écrit `C:\Lab\captures\capture-AAAAMMJJ-HHMMSS.png`, copie l'image
dans le presse-papiers et affiche une bulle de confirmation.

Trois choses à savoir :

- **`Win+Shift+S` ne fonctionne pas sur Server** : l'outil Capture est une application Store absente
  de l'édition serveur. `Impr. écran` ne dépose que dans le presse-papiers de la session, sans
  fichier — inutilisable comme preuve.
- **La capture exige une session interactive.** Lancé depuis SSH (session 0), le script échoue en
  `Win32Exception` : il n'y a pas de bureau à photographier. Ce n'est pas un bug, c'est le signe que
  la chaîne est correcte.
- **Pour la vidéo, enregistrer côté poste** (`Cmd+Shift+5` sur macOS, fenêtre RDP) : une capture
  dans la VM ne produit que des images fixes.
