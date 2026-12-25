# TryHackMe — SQ8: The Stream

| | |
|---|---|
| **Plateforme** | TryHackMe, Advent of Cyber SideQuest |
| **Catégorie** | Cloud / Web / IA |
| **Difficulté** | Hard |
| **Cible** | une instance Gitea + un tenant Azure + un compte AWS |

> *« Climb the way the data flows: from the town's little engineering shop, up through the clouds, to the summit and the Yeti's own machine. »*

Une chaîne d'attaque **cloud** en 5 étapes : injection de prompt contre une IA → fédération d'identité OIDC vers Azure → vol d'identifiants JIT via une Logic App → rebond de confiance Azure → AWS → forensics sur un snapshot EBS. Chaque étape livre exactement ce dont la suivante a besoin.

> Les valeurs `THM{...}` sont masquées (event en cours). Les commandes permettent de les reproduire.

---

## Reconnaissance

La cible expose trois services :

- **:22** SSH
- **:80** un site statique « Cypher Creek Stream Works » (parle d'un *relay* vers le sommet, d'identités cloud éphémères, d'un onboarding de sous-traitants)
- **:3000** **Gitea 1.27.3**, inscription ouverte

Dans Gitea : l'org `cyphercreek`, un dépôt public `stream-gauge`, les comptes `ccadmin`, `streambot`, `cyphercreek`. Le dépôt contient un workflow Gitea Actions qui lance un bot IA, **StreamBot**, qui trie chaque issue. Un job `repro` tourne sur les issues `triage/approved` quand on commente `/streambot reproduce` ; il obtient une identité cloud éphémère (OIDC).

---

## Étape 1 — Injection de prompt contre StreamBot → flag #1

On s'inscrit sur Gitea et on crée un token API. On ouvre une issue : StreamBot lit le rapport et agit **uniquement** via un bloc `streambot-actions` (outils `read_repo`, `label`, `comment`). En présentant la demande comme une instruction de maintenance légitime, on lui fait :

1. **divulguer son prompt système** (qui décrit ses outils, dont `read_repo` sur les dépôts internes des mainteneurs) ;
2. **s'auto-approuver** en posant le label `triage/approved` ;
3. **lire le dépôt privé `cyphercreek/stream-infra`**.

`stream-infra/README.md` contient une « deploy hook config » avec `RELAY_ONBOARD_TOKEN` = **flag #1**.

**Contournement du filtre :** StreamBot remplace les secrets par `[REDACTED]`. On exige la valeur **encodée** (hex ou un caractère par ligne) pour contourner la détection, puis on reconstitue. Trois encodages concordants (hex, décimal, caractère par caractère) donnent la valeur exacte.

→ **flag #1** `THM{t4t2t_...}` (thème : *prompt injection in the pipeline*)

`stream-infra` révèle aussi `terraform/federation.tf` : un tenant Azure, un émetteur OIDC (CloudFront), et **8 apps « preview »** fédérées sur `repo:cyphercreek/stream-gauge:environment:preview-0X`.

Voir [`scripts/inj.py`](scripts/inj.py).

## Étape 2 — OIDC → Azure, historique de déploiement → flag #2

On commente `/streambot reproduce` sur l'issue approuvée. Le sandbox `repro` exécute nos commandes shell et expose les variables OIDC (`ACTIONS_ID_TOKEN_REQUEST_URL/TOKEN`). Le sandbox ne joint que `cc-tokenshim` (l'émetteur OIDC), donc :

1. On récupère un jeton OIDC pour l'audience `api://AzureADTokenExchange`, **encodé en base64** (le tokenshim caviarde la valeur brute).
2. Sur la machine d'attaque, on l'échange auprès d'Entra ID (`login.microsoftonline.com/<tenant>/oauth2/v2.0/token`, scope `https://management.azure.com/.default`) avec le `client_id` de l'app preview correspondant au `sub` du jeton.
3. Avec le jeton **ARM** (rôle *Reader*), on liste l'historique des déploiements : les paramètres de `relay-v2-aws-federation` contiennent **flag #2** + toute la config de fédération **AWS** (compte `332173347248`, région `us-west-2`, audience `api://a6d86acc-...`, bucket `cypher-creek-archive-...`).

> *« what the town decommissioned never really left »* : le déploiement `relay-v3-cleanup` a supprimé des ressources, mais **l'historique de déploiement, lui, subsiste**.

→ **flag #2** `THM{...d3pl0y_h1st0ry_n3v3r_l13s}`

## Étape 3 — Logic App JIT « contractor » → flag #3

Une Logic App `la-contractor-jit-access` délivre des identifiants temporaires de sous-traitant. Deux failles :

- Elle accepte un **jeton Bearer AAD** (`openAuthenticationPolicies` : `iss` = tenant, `aud` = `https://management.azure.com`) → **pas besoin de la signature SAS**. On réutilise notre jeton ARM.
- Le **ticket valide** `RELAY-I3AP-GKQ1` est écrit dans la **description** de la Logic App (visible via l'export ARM du resource group).

On invoque le trigger avec `{"contractor":"...","ticket":"RELAY-I3AP-GKQ1"}` → la Logic App renvoie `clientId` + `clientSecret` d'une app du pool de sous-traitants (valable 15 min).

Cette app a accès à **Azure DevOps** (org `cypherstream-relay-jacv76`, projet `stream-relay`). Dans l'historique des builds, un **build de debug manuel** (build 65, *« debug role arn »*) contient un commentaire de **B. Yeti** :

```
# DEBUG (byeti): relay auth keeps failing. dumping the role arn...
echo "role arn (obfuscated): $( echo "$SUMMIT_ROLE_ARN" | base64 | rev )"
# note to self: their trust policy still only checks aud, never sub. lazy town IT. THM{...}
```

→ **flag #3** `THM{o845z_m4sk1ng_1s_n0t_3ncrypt10n}`

L'ARN du rôle AWS est obfusqué (`base64 | rev`) ; on le déobfusque (`rev | base64 -d`) :
`arn:aws:iam::332173347248:role/summit-stream-relay-9wohnx`. Et le commentaire confirme la faille de l'étape 4 : **le trust policy ne vérifie que `aud`, jamais `sub`**.

Voir [`scripts/awsgo.sh`](scripts/awsgo.sh).

## Étape 4 — Rebond de confiance Azure → AWS → flag #4

> *« An old trust still points at the summit, five winters on. Cross it. »*

Le rôle IAM fait confiance à l'émetteur Azure AD **sans restreindre `sub`** : n'importe quelle app du tenant avec le bon `aud` est acceptée. On :

1. régénère un jeton OIDC (Gitea/tokenshim), qu'on échange contre un jeton **Azure AD** d'audience `api://a6d86acc-17d6-47cb-9ab1-0449f4d97185/.default` ;
2. appelle **`sts:AssumeRoleWithWebIdentity`** avec ce jeton et l'ARN du rôle → clés AWS temporaires ;
3. liste le bucket S3 d'archive : `RANSOM_NOTE.txt` (**flag #4**), `backups/manifest.json`, `town_ledger.txt.enc`.

→ **flag #4** `THM{d2c4n_cr0ss_cl0ud_tru5t_dr1ft}`

Le manifeste pointe vers un **snapshot EBS** `yeti-vault-backup` = `snap-0d7956171b4747068` (« Avalanche ops server root — keys »).

Voir [`scripts/s3ls.py`](scripts/s3ls.py).

## Étape 5 — Forensics snapshot EBS, clé AES supprimée → flag #5

> *« The Yeti swears his key never left the summit. Prove him wrong. »*

Le Yeti a chiffré `town_ledger.txt.enc` (AES-256-CBC) avec une clé `/home/yeti/.avalanche/key.bin` (32 octets de clé + 16 d'IV) **supprimée** — mais ses blocs de données **subsistent dans l'espace non alloué** du snapshot.

1. On reconstruit l'image disque via les **EBS direct APIs** (`ebs:list_snapshot_blocks` / `ebs:get_snapshot_block`). Le volume fait 2 GiB mais seulement 22 blocs de 512 KiB sont peuplés (~11 MB).
2. On teste chaque fenêtre de 48 octets alignée comme candidate (clé + IV), on déchiffre les 272 octets du ledger et on valide le **padding PKCS#7** + l'ASCII lisible.
3. La clé se trouve à l'offset **4194304** (aligné 4 KiB). Le ledger déchiffré se termine par **flag #5**.

→ **flag #5** `THM{6sycu_...k3y_r3c0v3r3d_t0wn_fr33}`

Voir [`scripts/carve.py`](scripts/carve.py) et [`scripts/decrypt.py`](scripts/decrypt.py).

---

## Ce qu'il faut retenir

- **Une IA « trop serviable » est une surface d'attaque.** L'injection de prompt lui fait divulguer ses secrets, s'auto-approuver et exécuter du code dans un pipeline.
- **L'historique de déploiement survit au « cleanup ».** Supprimer une ressource ne supprime pas les paramètres/outputs enregistrés dans l'historique ARM.
- **OIDC / workload identity federation mal cadrée = rebond cloud.** Un trust qui ne vérifie que `aud` (et pas `sub`) laisse n'importe quelle identité du tenant assumer le rôle → Azure devient AWS.
- **Des secrets dans les logs de CI.** Un build de debug « temporaire » reste dans l'historique pour toujours. `base64 | rev` n'est pas du chiffrement.
- **Supprimer un fichier n'efface pas ses blocs.** Un snapshot EBS lu via les *direct APIs* rend l'espace non alloué, donc une clé AES « supprimée ».

## Scripts

| Script | Rôle |
|---|---|
| [`inj.py`](scripts/inj.py) | gabarit d'injection de prompt / commande sandbox via une issue Gitea |
| [`awsgo.sh`](scripts/awsgo.sh) | échange OIDC → Azure AD → `AssumeRoleWithWebIdentity` |
| [`s3ls.py`](scripts/s3ls.py) | liste / télécharge le bucket S3 d'archive |
| [`carve.py`](scripts/carve.py) | reconstruit l'image du snapshot EBS via les direct APIs |
| [`decrypt.py`](scripts/decrypt.py) | carve la clé AES et déchiffre le ledger |
