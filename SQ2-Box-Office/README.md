# TryHackMe — SQ2: Box Office

| | |
|---|---|
| **Plateforme** | TryHackMe, Advent of Cyber SideQuest |
| **Catégorie** | File Forensics / Reverse Engineering |
| **Difficulté** | Medium |
| **Outils** | Python 3, `objdump`, `hexdump` |

> *« The Bandit Yeti sent a video message. Look deep within. »*

On reçoit une vidéo MP4 du Yeti, et il faut y retrouver un code au format `ABC-DEFGH`. Il n'y a pas de machine cible.

---

## TL;DR

1. Le MP4 contient, après les données vidéo, une box `free` avec une énigme, un en-tête ELF en hexadécimal et du code x86-64.
2. On écrase les 64 premiers octets du MP4 avec cet en-tête : la vidéo devient un exécutable Linux.
3. Ce binaire est un Sokoban en terminal, avec une carte et des textes chiffrés par XOR.
4. On pousse les caisses A, B, C, D sur les cases lettres, dans l'ordre croissant de gauche à droite. La rangée de cases donne alors le flag.

---

## 1. Inspection du conteneur MP4

La vidéo se lit normalement : le Yeti fait son monologue et rien de particulier n'apparaît à l'écran. On regarde donc la structure du fichier. Un MP4 est une suite de *boxes* (`[taille 32 bits][type 4 octets][données]`), facile à parcourir à la main ([`scripts/boxes.py`](scripts/boxes.py)) :

```
b'ftyp' off=0        size=32
b'moov' off=32       size=36417
  ...
b'free' off=36449    size=8
b'mdat' off=36457    size=9809438
b'free' off=9845895  size=7487     <-- ???
```

Une box `free` de 7 Ko après le `mdat`, ce n'est pas ce que produit ffmpeg. Voyons ce qu'elle contient :

```
$ tail -c 7487 challenge.mp4 | hexdump -C | head
00000000  00 00 1d 3f 66 72 65 65  0a 41 20 76 69 64 65 6f  |...?free.A video|
...
```

```
A video I leave for the fools who ascend,
but films become fangs when the first bytes you bend.
Strike the head from the reel, sixty-four runes overwrite,
and the elf beneath wakes to greet you tonight.

7f454c460201010000000000000000000200 3e0001000000163ed60000000000de3d96...
```

On l'interprète ainsi :

- **« first bytes you bend » / « strike the head from the reel »** : modifier le début du fichier.
- **« sixty-four runes overwrite »** : écraser 64 octets.
- **« the elf beneath wakes »** : on obtient un **ELF**.

La chaîne hexadécimale commence par `7f 45 4c 46`, soit `\x7fELF`. Elle fait 128 caractères, donc **64 octets** : la taille exacte d'un en-tête ELF64.

## 2. Réveiller l'ELF

[`scripts/rebuild.py`](scripts/rebuild.py) colle l'en-tête à la place des 64 premiers octets de la vidéo :

```python
d = bytearray(open("challenge.mp4", "rb").read())
hdr = bytes.fromhex(hex_string)   # 64 octets
d[:64] = hdr
open("yeti.elf", "wb").write(d)
```

Lecture de l'en-tête :

| Champ | Valeur | Signification |
|---|---|---|
| `e_type` | `2` | exécutable statique |
| `e_machine` | `0x3e` | x86-64 |
| `e_entry` | `0xd63e16` | point d'entrée |
| `e_phoff` | `0x963dde` | program header… à la fin du fichier |
| `e_phnum` | `1` | un seul segment |

Le program header se trouve dans la box `free` :

```
PT_LOAD  flags=R+X  offset=0  vaddr=0x400000  filesz=memsz=0x9659c6
```

Tout le fichier est donc mappé à `0x400000`. Le point d'entrée correspond à l'offset `0xd63e16 - 0x400000 = 0x963e16`, juste après le program header. Les ~9,8 Mo de vidéo ne servent que de remplissage, et le vrai programme tient dans les 7 Ko de fin.

> ⚠️ Je n'ai pas exécuté le binaire. Tout ce qui suit vient d'une analyse statique.

```
objdump -D -b binary -m i386:x86-64 --adjust-vma=0x400000 \
        --start-address=0xd63e16 yeti.elf
```

```asm
d63e16:  xor    %rbp,%rbp
d63e19:  and    $0xfffffffffffffff0,%rsp
d63e1d:  call   0xd64168          ; main
d63e22:  mov    $0x3c,%rax        ; exit(0)
d63e29:  xor    %rdi,%rdi
d63e2c:  syscall
```

C'est un `_start` minimal, sans libc : uniquement des syscalls bruts (`ioctl`, `write`, `read`, `nanosleep`).

## 3. Reverse du programme

### 3.1 Le terminal

`main` commence par `ioctl(0, TCGETS)` puis `ioctl(0, TCSETS)`, avec `c_lflag &= ~(ICANON|ECHO)` et `VMIN = VTIME = 0`. Le terminal passe en mode brut non bloquant. On a donc affaire à un jeu interactif.

### 3.2 La carte chiffrée

La fonction `0xd63e6d` renvoie la case `(x, y)` :

```asm
mov    $0xb,%al
imul   %edi,%eax          ; 11*x
...
mov    $0x1d,%al
imul   %esi,%eax          ; 29*y
imul   $0x4c,%rsi,%rsi    ; y*76
lea    0x37(%rdx,%rax,1),%eax
lea    0x12e8(%rip),%rdx  ; 0xd65176
xor    (%rdx,%rdi,1),%al
```

Autrement dit :

```python
cell(x, y) = MAP[0xd65176 + y*76 + x] ^ ((0x37 + 11*x + 29*y) & 0xff)
```

`main` balaie ensuite la grille 76×28. `@` est la position du joueur, et chaque lettre minuscule `a`–`z` est enregistrée dans un tableau d'objets mobiles. [`scripts/map.py`](scripts/map.py) affiche la grille déchiffrée :

```
                               ############
                               ############
                               ##BCD#FGHIJ#
                               #  #      ##
                               # b c#d##a #
                               # #        #
                               #   #@ #####
                               ############
```

Il y a des murs `#`, un joueur `@`, quatre objets `a b c d` et huit cases lettres. C'est un **Sokoban**.

### 3.3 Les textes chiffrés

Plusieurs routines déchiffrent des chaînes avec un keystream additif :

```python
plain[i] = data[i] ^ ((0x5a + 0x6d*i) & 0xff)
```

Le caractère `\x01` sert de marqueur : il colore la lettre qui suit. [`scripts/strs.py`](scripts/strs.py) donne :

```
To get the flag, push crates A B C D onto letter tiles.
Their final positions must ascend from left to right.
For example, the flag could read:   AC B  F CH DJ
See you in the next challenge.  Or not...
```

On trouve aussi la bannière, dessinée en `#` (avec un léger effet de tremblement) :

```
###   ##  #  #  ###  ##  #   # #   # ### ###
#  # #  # ## # #    #  # ## ## ## ##  #   #
###  #### # ##  ##  #  # # # # # # #  #   #
# #  #  # #  #    # #  # #   # #   #  #   #
#  # #  # #  # ###   ##  #   # #   # ###  #
```

Plus la ligne d'aide : `↑↓←→/wasd move   u/z undo   r reset   q quit`.

### 3.4 Où est le flag ?

Le binaire ne compare rien et n'affiche aucun message de victoire. Le flag se lit directement sur le plateau. Au rendu, une caisse posée sur une case s'affiche avec sa lettre en majuscule (`crate_letter - 0x20`) et masque la lettre de la case.

La rangée du haut, `BCD#FGHIJ`, contient 3 cases, un mur, puis 5 cases. C'est exactement le format `ABC-DEFGH`, le mur jouant le rôle du tiret. L'exemple du binaire, `ACB-FCHDJ`, le confirme : quatre lettres sont des caisses, les quatre autres sont les lettres des cases restées libres.

## 4. Résolution du Sokoban

Les contraintes :

- les 4 caisses doivent être sur des cases lettres (rangée y = 6) ;
- leurs positions doivent vérifier `x(A) < x(B) < x(C) < x(D)`.

Une fois contre le mur du haut, une caisse ne peut plus que glisser latéralement, et les culs-de-sac sont nombreux. Plutôt que de chercher à la main, j'ai écrit un BFS sur l'espace d'états (position du joueur, positions des 4 caisses) : [`scripts/solve.py`](scripts/solve.py).

```
$ python3 solve.py yeti.elf
states 14568000
B**-***** 127 <masqué>
```

Sur ~14,5 millions d'états atteignables, **une seule configuration finale** respecte les contraintes :

```
##???#?????#   (masqué jusqu'à la fin de l'event)
```

Solution complète, en 127 coups (`wasd`) :

```
<masqué jusqu'à la fin de l'event — lance solve.py>
```

## 🚩 Flag

```
B**-*****
```

---

## Ce qu'il faut retenir

- **Un MP4 qui se lit bien peut quand même cacher des données.** Les lecteurs ignorent les boxes inconnues ou `free`, ce qui permet d'y placer n'importe quoi. Parcourir les boxes (ou lancer `binwalk`, `exiftool`, `strings`) est le premier réflexe à avoir.
- **Les fichiers polyglottes** : un en-tête ELF n'a besoin que des 64 premiers octets et d'un program header placé n'importe où. Le reste du fichier peut être une vidéo valide… jusqu'à ce qu'on écrase son en-tête.
- **L'analyse statique suffit** : `objdump -b binary` sur un blob sans sections, plus quelques lignes de Python pour reproduire le XOR, et on n'a jamais besoin d'exécuter un binaire inconnu.
- **Automatiser plutôt que jouer** : un BFS de 30 lignes prouve que la solution est unique, ce qu'on ne peut pas garantir en jouant à la main.

## Scripts

| Script | Rôle |
|---|---|
| [`boxes.py`](scripts/boxes.py) | liste les boxes MP4 et repère les données en trop |
| [`rebuild.py`](scripts/rebuild.py) | reconstruit l'ELF à partir du MP4 |
| [`map.py`](scripts/map.py) | déchiffre et affiche la carte |
| [`strs.py`](scripts/strs.py) | déchiffre la bannière et les textes |
| [`solve.py`](scripts/solve.py) | solveur Sokoban (BFS) |
