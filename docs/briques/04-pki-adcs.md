---
title: "PKI — autorité de certification AD CS"
brick: 4
status: verified
depends_on: [02-ad-ds]
target_host: SRV-PKI-ICA
visibility: private
publish: false
updated: 2026-12-12
verified_at: 2026-12-12
evidence:
  - evidence/2026-12-12-pki/01-racine.txt
  - evidence/2026-12-12-pki/02-ica-cdp-aia.txt
  - evidence/2026-12-12-pki/03-publication-http.txt
  - evidence/2026-12-12-pki/04-chaine-cli02.txt
  - evidence/2026-12-12-pki/05-publication-ad.txt
  - evidence/2026-12-12-pki/06-feuille.txt
  - evidence/2026-12-12-pki/07-finale.txt
adr: [ADR-005-pki-http]
---

# 04 · PKI AD CS

> Exécuté et vérifié le 12/12/2026. Cette page décrit ce qui tourne réellement, pas une cible.

## Objectif

Une racine **réellement hors ligne**, une autorité émettrice dans le domaine, et une révocation qui se
propage par un canal qu'un client non-Windows peut lire : **HTTP**, conformément à [[adr/ADR-005-pki-http|ADR-005]].

## Décisions

- **Deux machines, deux autorités.** `SRV-PKI-RCA` (racine autonome, hors domaine, coupée après usage) et
  `SRV-PKI-ICA` (autorité émettrice d'entreprise, jointe au domaine). Pas de troisième invité, pas de
  racine en ligne.
- **Publication par l'autorité émettrice elle-même**, sur `http://pki.aiitops.local` : IIS sert `/crl/` et
  `/certs/`. La racine hors ligne ne publie pas — sa CRL et son certificat sont copiés sur ce serveur.
- **La racine est configurée avant de signer.** Les URL de CRL et d'AIA sont posées sur la racine *avant*
  l'émission du certificat de l'ICA : c'est la seule façon que ces extensions existent dans le certificat.

## Architecture réalisée

| Élément | Valeur |
|---|---|
| Racine | `SRV-PKI-RCA` — Server 2025 Core, WORKGROUP, `10.0.0.250`, `CN=AIITOPS-Root-CA`, 4096 bits, 5 ans (2031), **hors ligne** |
| Émettrice | `SRV-PKI-ICA` — Server 2025 Core, `aiitops.local`, `10.0.0.10.0.0.230`, `CN=AIITOPS-Issuing-CA`, 4096 bits, 1 an (2027) |
| Publication | `pki.aiitops.local` (A → `.230`), IIS : `/crl/AIITOPS-Root-CA.crl`, `/crl/AIITOPS-Issuing-CA.crl`, `/certs/*.crt` |
| CDP du certificat ICA | `http://pki.aiitops.local/crl/AIITOPS-Root-CA.crl` |
| AIA du certificat ICA | `http://pki.aiitops.local/certs/SRV-PKI-RCA_AIITOPS-Root-CA.crt` |
| Modèle utilisé | `WebServer` (certificat de test `CN=test.pki.aiitops.local`) |

## Procédure

Sur la racine (hors domaine) :

```
Install-WindowsFeature ADCS-Cert-Authority
Install-AdcsCertificationAuthority -CAType StandaloneRootCA -CACommonName "AIITOPS-Root-CA" `
  -KeyLength 4096 -HashAlgorithm SHA256
# publication AVANT toute signature
Set-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Services\CertSvc\Configuration\AIITOPS-Root-CA' `
  -Name CRLPublicationURLs -Type MultiString -Value @(
    '1:C:\Windows\System32\CertSrv\CertEnroll\%3%8%9.crl',
    '2:http://pki.aiitops.local/crl/%3%8%9.crl')
Set-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Services\CertSvc\Configuration\AIITOPS-Root-CA' `
  -Name CACertPublicationURLs -Type MultiString -Value @(
    '1:C:\Windows\System32\CertSrv\CertEnroll\%1_%3%4.crt',
    '2:http://pki.aiitops.local/certs/%1_%3%4.crt')
Restart-Service certsvc ; certutil -CRL
```

Sur l'émettrice : rôle installé, demande de certificat (`win_ca_request`), signature sur la racine
(`certreq -submit`, puis `certutil -resubmit`), installation du certificat, puis **la même** configuration
`CRLPublicationURLs` / `CACertPublicationURLs`, `certutil -CRL`, et copie des fichiers vers
`C:\inetpub\wwwroot\crl` et `\certs`. Publication AD : `certutil -dspublish -f <racine>.crt RootCA` puis
`NTAuthCA`. Enfin `Disable-NetAdapter` sur la racine.

## Pièges rencontrés

- **`0x80092012 CRYPT_E_NO_REVOCATION_CHECK` à l'émission.** Une CA dont le certificat n'a **aucune**
  extension CDP refuse toute demande. `CRLFlags` (2 → 0 → 0x200), `Policy\RevocationChecks` et
  `PolicyModules\…\RevocationType` (256 → 0) ne changent **rien**. Un certificat déjà signé ne peut pas
  acquérir un CDP : il faut re-signer. Diagnostic dans le journal : `event 53`, « refusé la demande N ».
- **`0x80072082 ERROR_DS_RANGE_CONSTRAINT` à l'installation.** Écriture dans l'annuaire impossible depuis
  une session WinRM **NTLM** (double saut). L'installation doit passer par **CredSSP**.
- **`certutil -installCert` muet.** Se bloque tant que le certificat n'a pas de clé privée associée :
  importer dans `LocalMachine\My`, `certutil -repairstore My <thumb>` (`HasPrivateKey=True`), puis installer
  — en session interactive.
- **`certreq -submit` et `-retrieve` se bloquent sous WinRM.** Les exécuter dans une tâche SYSTEM qui écrit
  son journal dans un fichier ; récupérer un certificat émis par
  `certutil -view -restrict "RequestID=N" -out "RawCertificate"`.
- **Soumission en tâche SYSTEM refusée** (`Refusé par le module de stratégie`) : le modèle n'autorise pas
  l'inscription aux comptes d'ordinateur. Émettre depuis une session utilisateur.
- **Copie par joker** : `Copy-Item CertEnroll\*.crl` écrase la CRL de la nouvelle racine par celle de
  l'ancienne (même nom de fichier, taille différente). Copier fichier par fichier et vérifier la taille servie.
- **Dérive d'horloge** : l'ICA et le DC une heure en retard → `CERT_E_EXPIRED` sur un certificat
  fraîchement émis. Vérifier `Get-Date -Format o` sur les trois machines avant de conclure à une erreur PKI.
- **Installation incomplète** : `net start certsvc` avant `installCert` donne l'erreur 1604, et il peut
  rester une clé `Policy` absente — signe d'une installation jamais terminée.

## Checklist de validation

- [x] racine créée (4096 / 5 ans), certificat exporté, **adaptateur réseau désactivé** — `ping`, `5985` et `22` à `False` depuis le DC
- [x] autorité émettrice installée et `certsvc` en service
- [x] certificat de l'ICA porteur d'un **CDP et d'une AIA en HTTP**
- [x] CRL des deux autorités servies en HTTP (`712` et `763` octets, code 200)
- [x] chaîne validée sur un client du domaine avec révocation **Online** (`chaine=True`)
- [x] `certutil -urlfetch` récupère réellement la CRL et le certificat par HTTP
- [x] racine publiée dans l'annuaire (`Certification Authorities`, `NTAuthCertificates` = 7 entrées)
- [x] certificat feuille émis portant le CDP de l'ICA

## Preuves

`evidence/2026-12-12-pki/` — relevés, certificats et CRL publics (aucune clé privée) :

| Fichier | Contenu |
|---|---|
| `01-racine.txt` | identité et empreinte de la racine, relevé avant coupure |
| `02-ica-cdp-aia.txt` | certificat de l'ICA et ses deux extensions |
| `03-publication-http.txt` | les quatre URL, code et taille depuis le DC |
| `04-chaine-cli02.txt` | `chaine=True` et `certutil -urlfetch` sur `win-client-2` |
| `05-publication-ad.txt` | publication AD et conteneurs vérifiés |
| `06-feuille.txt` | certificat de test et ses extensions |
| `07-finale.txt` | racine injoignable, PKI toujours servie |
