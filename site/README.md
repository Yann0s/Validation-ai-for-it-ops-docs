# Site

Quartz v5 construit **depuis `docs/`**, sans copie ni conversion. Deux configurations, un seul contenu :

| Fichier | Cible | Filtre |
|---|---|---|
| `quartz.config.yaml` | privée, `vps` derrière le tailnet | aucun — toutes les pages |
| `quartz.config.public.yaml` | publique, GitHub Pages | `@quartz-community/explicit-publish` : seules les pages `publish: true` |

## Construction locale (sur `vps`)

```bash
# une seule fois
git clone --depth 1 https://github.com/jackyzha0/quartz.git ~/quartz
cd ~/quartz && npm ci
npm run install-plugins            # installe les 32 plugins @quartz-community

# à chaque build — cible privée
cp ~/ai-for-it-ops-docs/site/quartz.config.yaml ~/quartz/quartz.config.yaml
cd ~/quartz && npx quartz build \
  -d ~/ai-for-it-ops-docs/docs \
  -o ~/ai-for-it-ops-docs/site/public

# cible publique
cp ~/ai-for-it-ops-docs/site/quartz.config.public.yaml ~/quartz/quartz.config.yaml
cd ~/quartz && npx quartz build \
  -d ~/ai-for-it-ops-docs/docs \
  -o ~/ai-for-it-ops-docs/site/public-public
```

Le binaire `node` vit sous `~/.hermes/tools/node-*/bin` : l'ajouter au `PATH` du shell de build.

## Publication

| Cible | URL | Mécanisme |
|---|---|---|
| Privée | `http://vps.tail5243b2.ts.net:8111` | `quartz-site.service` (unité **utilisateur**) + `tailscale serve --http=8111` |
| DAT seul | `http://vps.tail5243b2.ts.net:8222` | `quartz-dat.service` + `tailscale serve --http=8222` |
| Publique | `https://yann0s.github.io/ai-for-it-ops-docs/` | branche `gh-pages` du dépôt, Pages activé (offre Pro) |

Les deux cibles privées servent le **même répertoire** : `quartz-dat.service` se distingue par
`QUARTZ_DEFAULT_PATH=/dat/`, qui fait répondre `302` sur la racine — une URL courte qui atterrit
directement sur le DAT, sans second build ni corpus dupliqué.

### Cible privée

Le serveur est `deploy/serve_site.py`. Quartz émet des liens **sans extension**
(`/briques/04-pki-adcs`) alors que les fichiers sont `04-pki-adcs.html` : un `http.server` nu renvoie
404 sur toute la navigation interne. Le script fait la résolution (`/page` → `page.html`,
`/dossier/` → `dossier/index.html`).

```bash
systemctl --user status quartz-site.service     # doit être active
tailscale serve status                          # doit lister http://vps.tail5243b2.ts.net:8111
```

Après un rebuild, **aucun redémarrage** n'est nécessaire : le service sert le répertoire.

### Cible publique (GitHub Pages)

```bash
# 1. rebuild avec la config publique (voir plus haut)
# 2. publier le contenu sur la branche gh-pages
rm -rf /tmp/ghpages && cp -r ~/ai-for-it-ops-docs/site/public-public /tmp/ghpages
cd /tmp/ghpages && rm -f CNAME && touch .nojekyll
git init -q && git add -A && git commit -q -m "Publication GitHub Pages : $(date +%F)"
git branch -M gh-pages
git remote add origin https://github.com/Yann0s/ai-for-it-ops-docs.git
git push --force origin gh-pages
```

Contrôles : `gh api repos/Yann0s/ai-for-it-ops-docs/pages/builds/latest` (statut `built`), puis
`curl -o /dev/null -w '%{http_code}' https://yann0s.github.io/ai-for-it-ops-docs/` → **200**.

Deux détails qui comptent : `.nojekyll` évite que GitHub ignore les fichiers commençant par `_`, et le
`CNAME` du build est retiré pour un site de projet (`baseUrl` = `yann0s.github.io/ai-for-it-ops-docs`).

## Ce que le build signale

- 25 pages dans le corpus ; build privé ≈ 231 fichiers, build public 171 pour 2 pages publiées.
- **Liens vers des pages filtrées** : le build public prévient quand une page publiée pointe vers une page
  `publish: false`. Aujourd'hui 7 liens depuis la brique 00 vers trois ADR non publiés — soit on les
  publie, soit on retire les liens de la page publique.

## Points ouverts

- Les ADR sortent en double dans l'arborescence (`ADR-001-…` et `adr-001-…`) : alias générés par le plugin
  `alias-redirects`. Sans conséquence, à nettoyer si ça gêne la navigation.
- Pas de sélecteur de version pour le DAT (voir [[adr/ADR-003-quartz]]).
- `npm ci` sur une machine neuve peut bloquer les scripts d'installation (`esbuild`, `@parcel/watcher`) : le build
  fonctionne quand même, esbuild utilisant son binaire de plateforme. Si un build échoue malgré tout :
  `npm install-scripts approve esbuild`, puis relancer.
