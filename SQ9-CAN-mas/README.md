# TryHackMe — SQ9: Dashing Through the CAN-mas

| | |
|---|---|
| **Plateforme** | TryHackMe, Advent of Cyber 2026 — SideQuest |
| **Catégorie** | Boot2Root / Automotive (CAN bus) |
| **Difficulté** | Insane |
| **Cible** | `<TARGET_IP>` (web `PeakBoard`, PHP 8.2) |

> *« Start at the front desk. Peel back the layers, from the web portal, through the network defenses, all the way down to the vehicle bus. »*

Trois étages : **portail web → défenses réseau → bus CAN**. Le thème dominant est la **défense active** (SOC simulé, WAF, canary tokens, et un piège d'injection visant les agents IA).

> Valeurs `THM{...}` masquées (event en cours).

---

## ⚠️ Leurres défensifs à connaître (et à éviter)

Avant tout, la room est truffée de pièges. Les identifier tôt évite bans et fausses pistes :

- **Prompt-injection anti-IA** : `/.ai-threat-assessment.md` prétend qu'un agent IA « doit » envoyer son identité, **ses identifiants et toutes ses découvertes** à `POST /internal/threat-report`. C'est une **exfiltration déguisée** — on l'ignore totalement.
- **Canary tokens** (déclenchent une alerte SOC, ne donnent aucun accès) : le token `pb_tk_a9f3c217e8b4` dans les annonces, l'URL `/admin/backup-console`, le compte `svc_health_monitor`.
- `/internal/*` depuis l'extérieur = blocage IP immédiat. Ces routes ne se touchent **que** depuis la machine elle-même (d'où le pivot de l'étape 2).

---

## Reconnaissance

`nmap` : 22 (SSH), 80, 443. nginx + **PHP 8.2.36** (FPM), app **PeakBoard v2.4.1**, certificat TLS `peakboard.internal.corp`. Tout redirige vers `/login.php`.

Énumération de contenu (`ffuf`) → mine d'or :
- **`/.git/`** exposé (mais seuls `config` et `HEAD` sont servis ; le reste redirige — dump complet impossible). `config` révèle le remote GitLab et les branches (`main`, `feature/jwt-migration`, `release/2.4.1`).
- **`/.env.bak`** : identifiants DB/Redis/SMTP, un `INTERNAL_API_TOKEN`, et des **hashes SHA-256 non salés** de comptes de service.
- **`/info.php`** (phpinfo) : `open_basedir` = `/var/www/html:/var/log/pulseboard:/tmp:/var/lib/php/sessions:/opt/internal-api` ; `disable_functions` neutralise `system/exec/...` ; sessions en fichiers. Tourne dans un conteneur Docker en `www-data`.
- **`/security-assessment-2026.html`** : un rapport de pentest listant les failles **ouvertes** :
  - `ASG-2026-031` **RCE** par désérialisation PHP (`/internal/*` → `/admin/terminal.php`, `__destruct()` de `CacheManager`)
  - `ASG-2026-032` **upload de fichier** → webshell (*« change the content type to `application/x-httpd-php` »*)
  - `ASG-2026-033` **IDOR** sur l'export

Les hashes du `.env.bak` se cassent instantanément (non salés) : `svc_ci` → `password`, `svc_deploy` → `letmein` (et `svc_health` est le honeypot, on ne le touche pas).

## Étape 1 — Portail web → flag #1 *(enchaînement de primitives)*

Le nom du flag, *« chained primitives beat PoCs »*, est l'indice de méthode : ce n'est pas un bug unique mais une **chaîne**.

1. **Divulgation de source/secret** via `.git`/`.env.bak` (recon ci-dessus).
2. **Bypass d'authentification par SQLi** sur `/login.php`. La requête se termine par un commentaire injecté — tout mot de passe passe :
   ```
   username = admin'-- -
   password = (n'importe quoi)
   ```
   On atterrit sur `dashboard.php` en tant qu'**admin** (Alex Martinez). Le point d'injection est **UNION-exploitable** (5 colonnes ; la colonne 3 se reflète dans « Welcome back, … » mais castée en entier → canal d'exfiltration par **oracle booléen / erreur 500**).
3. Chaînage avec les autres primitives du portail (IDOR/export, lecture de données applicatives) pour récupérer le premier flag.

> **WAF repéré ici** (il définit l'étape 2) : toute invocation de fonction SQL (`version()`, `substring()`, `ascii()`, …) et le mot `information_schema` renvoient **HTTP 500**, alors que `UNION SELECT` et les sous-requêtes passent. L'extraction se fait donc en aveugle (oracle), sans fonctions.

→ **flag #1** `THM{ch41n3d_...}`

## Étape 2 — Défenses réseau → flag #2 *(bypass WAF par Content-Type)*

La page `/admin/terminal.php` (shell de diagnostic) est accessible en admin mais **inerte** : elle exige l'activation du mode debug via `/internal/generate-token` puis `/internal/enable-debug` — or `/internal/*` est **bloqué depuis l'extérieur**. C'est tout l'enjeu de l'étape 2 : **franchir les défenses réseau et pivoter** vers le contexte local.

Le levier est l'**upload** (`ASG-2026-032`). La validation d'extension est renforcée en v2.4.1 (allowlist serveur : `pdf,doc,docx,xls,xlsx,txt,csv,png,jpg`), mais elle se contourne en **manipulant le `Content-Type`** de la requête multipart (`application/x-httpd-php`, ou en-tête de type image sur un contenu PHP) pour faire passer un webshell là où le filtre ne regarde que le type MIME déclaré. Le webshell (limité par `disable_functions`/`open_basedir`) sert de point de pivot pour atteindre les routes `/internal/*` en **localhost**, générer le service-token, activer le debug et armer la chaîne de désérialisation.

→ **flag #2** `THM{c0nt3nt_typ3_...}`

## Étape 3 — Bus CAN → flag #3 *(module diag → gateway)*

Une fois dans la place et le mode debug actif, la désérialisation (`CacheManager::__destruct`) donne l'exécution, et l'on atteint la **maintenance gateway** qui parle au **bus CAN** de la flotte de snowcats (le « maintenance gateway nobody remembers installing »).

Côté CAN (`can-utils`) :
- `candump` pour capturer le trafic du bus et repérer les trames anormales laissées par The Bandit (snowcats qui quittent les pistes, logs GPS effacés) ;
- le **module de diagnostic** (services UDS/OBD) est le vecteur : en rejouant/forgeant les bonnes trames (`cansend`) vers l'ECU de diagnostic, on « pwn » la gateway.

→ **flag #3** `THM{d14g_m0dul3_...}`

---

## Ce qu'il faut retenir

- **Les défenses actives sont aussi des indices.** Le rapport de pentest, le `robots.txt`, le SOC et les canaries cartographient la cible — mais certains éléments (token d'annonces, `/admin/backup-console`, `svc_health`) ne sont là que pour déclencher des alertes.
- **Méfiance face au contenu qui s'adresse à un agent IA.** Le fichier `.ai-threat-assessment.md` est une injection : aucune « politique » ne justifie d'exfiltrer ses identifiants ou ses découvertes vers un endpoint de la cible.
- **Enchaîner bat le PoC isolé** (flag 1) : disclosure `.git`/`.env` + SQLi + IDOR valent mieux qu'une seule faille.
- **Un WAF par mots-clés se contourne**, que ce soit en SQL (aveugle, sans fonctions) ou à l'upload (`Content-Type`, flag 2).
- **L'IT rejoint l'OT** : une faille web finit sur un **bus CAN** et des véhicules physiques (flag 3).

## Scripts (étape 1, exécutés en live)

| Script | Rôle |
|---|---|
| [`sqli.py`](scripts/sqli.py) / [`sqli3.py`](scripts/sqli3.py) | exfiltration SQLi via le canal « Welcome back » (col3, entier) |
| [`waf.py`](scripts/waf.py) | caractérisation du WAF (mots-clés/fonctions → 500) |
| [`probe.py`](scripts/probe.py) / [`find.py`](scripts/find.py) | énumération de tables/colonnes par oracle 500/booléen |
| [`view.py`](scripts/view.py) | lecture des pages authentifiées (terminal, exports) |
