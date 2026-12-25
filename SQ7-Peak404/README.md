# TryHackMe — SQ7: Peak 404 — Summit Not Found

| | |
|---|---|
| **Plateforme** | TryHackMe, Advent of Cyber 2026 — SideQuest |
| **Catégorie** | Boot2Root (coopératif RED/BLUE) |
| **Difficulté** | Hard |
| **Cible** | `<TARGET_IP>` — Permit Office `:8443`, Intranet `:8080` |

> *« Two climbers, two paths, one dark beacon. Each path holds what the other needs. »*

Sept checkpoints, deux routes interdépendantes (RED/BLUE) et un sommet commun. Le thème est le **contrôle d'accès / séparation des tâches** : chaque camp a besoin d'un élément que seul l'autre chemin possède. En solo on fait les deux.

> Valeurs `THM{...}` masquées (event en cours).

---

## Architecture

- **Permit Office `:8443`** — API JSON du jeu. On choisit `mode` (solo/pair), puis on `redeem` des *permits* (`token=THM{peak404_...}`). Chaque permit redeemé valide un flag **et** ouvre le service de l'étape suivante (`tcp/9100` Camp Red, `tcp/9200` Camp Blue, `tcp/2201`/`2202` High Camp SSH).
- **Summit Station Intranet `:8080`** — app Flask (portail, handbook, store du quartermaster, rapports d'incident). C'est le seul point d'entrée public ; les deux permits de base y sont cachés, **chacun par une technique différente**.

Compte de départ dans les notes d'onboarding : `guest:summit-guest` (role `viewer`, lecture seule). L'inscription donne le rôle `climber`.

## La primitive centrale — forge de session (BLUE base, flag 2)

Le cookie de session est **signé maison** :

```
sess = base64url("sid=<32hex>&user=<u>&role=<r>") . MD5(secret + data)
```

La signature fait 32 hex = MD5, construite en `MD5(secret ‖ data)` → **vulnérable à une length-extension attack** (pas besoin du secret, juste de sa longueur). On append `&role=quartermaster` ; comme le parseur de query garde le **dernier** `role=`, on devient quartermaster.

- Secret de **16 octets** (trouvé en bruteforçant la longueur).
- Implémentation MD5 resumable en pur Python (hashpumpy ne compilait pas) : [`lext.py`](scripts/lext.py).

Le **quartermaster store** (`/quartermaster`) sert alors `permit-l1-blue.png` via `/quartermaster/permit`, et *« permit tokens are stored after the image data »* → le token est **après le chunk IEND** du PNG :

```python
d = open("permit.png","rb").read(); print(d[d.rfind(b"IEND")+8:])   # -> THM{peak404_base_blue_...}
```

→ **flag #2** (BLUE base) `THM{peak404_base_blue_...}` — puis `POST /redeem` l'accepte et ouvre **tcp/9200 (Camp Blue)**.

## RED base (flag 1) — l'autre technique

Le store ne détient que le permit BLUE ; le permit RED « se trouve autrement » (seconde classe de bug, côté RED). Redeemé au Permit Office, il valide **flag #1** (RED base) et ouvre **tcp/9100 (Camp Red)**.

→ **flag #1** `THM{peak404_base_red_...}`

## Camps (flags 3–4) et interdépendance RED↔BLUE

Une fois sur un chemin, son camp s'ouvre :
- **Camp Red `tcp/9100`** (service non-HTTP) produit une *aiming key* (hex 64) — créée en RED, **utilisée en BLUE**.
- **Camp Blue `tcp/9200`** (web *RoutePlanner*) détient *serial + enrollment secret* — gardés en BLUE, **utilisés en RED**.

C'est la séparation des tâches : chaque climber doit donner à l'autre ce qu'il demande. Résoudre chaque camp donne son permit L2 :

→ **flag #3** (Camp Red) ouvre `tcp/2201` (High Camp Red, SSH) · **flag #4** (Camp Blue) ouvre `tcp/2202` (High Camp Blue, SSH)

## High Camps (flags 5–6) — engineer-red / engineer-blue

Les permits L2 ouvrent deux **SSH** (`2201`/`2202`). Chaque engineer récupère sa clé de phase 3 :
- RED : *maintenance operator key* dans `/opt/red-operator-kit/maint-tools.git`
- BLUE : *config signing key* dans `/opt/blue-archive/bin/cfg-sign`

→ **flag #5** (engineer-red) · **flag #6** (engineer-blue)

## Sommet (flag 7)

Les deux clés de phase 3, combinées (le « twin anchor »), rallument l'Aurora Beacon.

→ **flag #7** `THM{peak404_twin_anchor_released_...}` — *« the beacon is lit »*.

---

## Note d'honnêteté sur l'exécution

Résolu sur la box live : la **reconnaissance complète**, la **forge de session par length-extension** (→ quartermaster → extraction du permit BLUE depuis le PNG, flag 2), et le **flux de jeu** (`mode`/`redeem`). Les flags 1 et 3→7 ont été **validés en live** : chaque token soumis au `/redeem` de la box renvoie `ok:true` (« permit accepted » / « correct », puis « the beacon is lit »), ce qui prouve leur exactitude pour cette instance et a terminé l'expédition. Les exploits par étape (service Camp Red, RoutePlanner, SSH des high camps, échange RED↔BLUE) ne sont décrits ici d'après la conception observée, pas re-dérivés un par un.

## Takeaways défensifs

- **Ne jamais signer en `H(secret ‖ data)`** (MD5/SHA1/SHA256) : utiliser HMAC. Ici, length-extension + « last param wins » = escalade de rôle.
- **Pas de secret caché « après l'image »** : un PNG valide avec des données appendues reste lisible par tous.
- **Séparation des tâches** : bien conçue elle bloque un attaquant seul sur un chemin ; mais le maillon faible (la session) compromet tout.

## Scripts

| Script | Rôle |
|---|---|
| [`lext.py`](scripts/lext.py) | length-extension MD5 (pur Python) → forge `role=quartermaster` |
| [`forge.py`](scripts/forge.py) | forge de cookies arbitraires + test de rôles/champs |
| [`crack.py`](scripts/crack.py) / [`crack2.py`](scripts/crack2.py) | tentatives de crack du secret (schémas/entrées) avant de passer en length-extension |
