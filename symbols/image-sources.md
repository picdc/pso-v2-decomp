# Sources de l'image : disque contre dump RAM

_Généré le 2026-10-16 avec `tools/decode_disc_image.py` (phase 3, US4, T014). Méthode et
impasses : [docs/15-disc-image.md](../docs/15-disc-image.md)._

## Résultat

L'exécutable du jeu se décode **entièrement depuis le disque** de l'Enhancement Pack. Chargé en
`0x8C010000`, il est identique à `build/baserom.bin` sur **4 227 624 octets sur 4 231 264
(99,91 %)**. Tout le code du jeu (`0x8C010000–0x8C290178`) est identique à l'octet près. Les
3 640 octets qui diffèrent sont tous des variables que le programme écrit en cours d'exécution.

## Empreintes

| Fichier | Taille | SHA-1 | SHA-256 |
|---|---|---|---|
| `tdata02.iso` (piste de données de l'EP, `stage1-extract/`) | 520 257 536 | | `f4b5377c…5a064` |
| `IP.BIN` (secteurs 0–15 de la piste) | 32 768 | `6df2922b10858d0cbd53fbb0481b94d89b328646` | `d7e319a5…dae04` |
| `1ST_READ.BIN` (chargeur), LBA 358786 | 156 976 | `4f42ac9fa1350e3373dc88b98a38468b8f71a0f9` | `dc784a91…2e8e3` |
| `DP_ADDRESS.JPN` (exécutable chiffré), LBA 356719 | 4 231 264 | `bfbbd559c8c52fabc5a457c233f5f16379176520` | `c41ca606…948f5` |
| `KATSUO.SEA` (index de fixups), LBA 356703 | 15 360 | `98d25c0f747de804b3edc51076a5a41c6265c704` | `62f1d555…82f5f` ⁽¹⁾ |
| `IWASHI.SEA` (valeurs de fixups), LBA 356711 | 16 384 | `d3541126262beef4a9242c62cb6d5044213cfb7a` | `0569014c…a5a94` |
| `2_DP.BIN` (Dream Passport 2, navigateur web) | 2 848 196 | `666333fee7a0ad2c1b6212c5a5208b35669a6199` | |
| **`dp_address.dec`** (exécutable décodé, chargé en `0x8C010000`) | 4 231 264 | **`cf11fa9ec31cd363cb47f11c0bb62f084fa4ce19`** | `71ee748a…d0e1a` |
| **`disc-image.bin`** (`0x8C000000..0x8C5DDC20`, même étendue que la baserom) | 0x5DDC20 | **`4beee732019b8d9d4837f904f7be691e0b03378f`** | `603c4783…d0e1a` |
| `baserom.bin` (dump `pso-ram.bin`), pour comparaison | 0x5DDC20 | `3a01797301cbcefdb5b7d4c03ed677c96fbacecb` | |

⁽¹⁾ Même SHA-256 que le `KATSUO.SEA` du disque PAL d'origine (`config/reference.json` du
projet PAL). Notre `1ST_READ.BIN` a la même taille que le sien (156 976 octets), mais pas le même
contenu.

Chiffrement : schéma « simple » de l'Enhancement Pack d'Ives. Chaque mot 32 bits LE est XORé
avec la clé `0010241C`, qui est le mot le plus fréquent du fichier. Il n'y a pas de compression.
newserv `decrypt-dcv2-executable --simple` donne une sortie identique, ce que le script vérifie.
Point d'entrée : `0x8C34D788` (mot en `+0x2C` de l'en-tête, appelé par le stub en `0x8C010000`).

## Classification des différences (disc-image.bin contre baserom.bin)

Pour chaque octet qui diffère, le script regarde aussi les 23 dumps. Un octet est `variable`
s'il n'a pas la même valeur dans tous les dumps, et `init` s'il a la même valeur partout
(écriture déterministe au démarrage).

| Classe | Définition | `init` (octets / mots) | `variable` (octets / mots) |
|---|---|---|---|
| `system` | sous `0x8C010000`, hors exécutable : BIOS, vecteurs, pile, zone de l'IP.BIN | 27 331 / 6 857 | 2 048 / 580 |
| `ep-patch` | modifications de l'EP par rapport à l'exécutable original | **non mesurable** ⁽²⁾ | |
| `runtime-state` | dans l'exécutable, variable écrite à l'exécution | 3 416 / 984 | 224 / 98 |
| `bss` | après la fin du fichier (`0x8C419060`), à zéro au chargement | 89 878 / 26 796 | 238 943 / 69 272 |
| `relocation` | décalage systématique entre le disque et la RAM | 0 | 0 |
| `unexplained` | différence dans le code du jeu (`game_text`) | 0 | 0 |
| **Total** | | 361 840 octets | |

⁽²⁾ Les modifications de l'EP sont intégrées à `DP_ADDRESS.JPN`, donc présentes à la fois dans
l'image disque et dans le dump : la comparaison ne peut pas les voir. Pour les mesurer, il faut
l'exécutable d'un disque **USA original** (option `--original-exe`, voir docs/15).

### Dans l'exécutable : 3 640 octets, 1 082 mots, tous `runtime-state`

- Première différence : `0x8C290178`, c'est-à-dire après le code du jeu et les vtables. Aucune
  différence dans `game_text` ni dans `game_vtables`.
- **1 021 mots valent 0 sur le disque** et sont presque tous fixes en RAM. Ce sont des objets globaux
  remplis par les initialiseurs statiques (`8C28D390–8C28FAE4`) ou par l'initialisation du SDK.
  On y trouve des flottants (`8C2ECC48–8C2ECC8C`), des tables de pointeurs vers le tas
  statique `8C46xxxx` (`8C2FAF20`, `8C30DC68–8C30DEF4`, 109 mots) et des pointeurs vers fonction
  membre `{FFFFFFFF, 8C09xxxx}` (`8C30C83C`, `8C315E98`, `8C31C5EC`, `8C3226A4`,
  `8C331DB0–8C333470`…).
- **61 mots ont une valeur non nulle sur le disque** et une autre en RAM. Ce sont
  tous des variables : le code contient leur adresse exacte dans un literal pool (vérifié pour
  `8C30F660`, `8C308154`, `8C334B78`, `8C341DB8`, `8C345F78`, `8C37EA64`, `8C4107E4`, `8C410B50`,
  `8C410D14`…). Exemples : chaînage du `malloc9` (`8C3797E0`/`8C37983C` : `8C379870` →
  `8C3799D8`), pointeur passé en zone P2 non cachée (`8C37EA64` : `8C37EA68` → `AC37EA68`),
  paramètres flottants modifiés (`8C312E18` : 100.0 → 426.0, `8C40CD54` : 0.2 → 0.3).

Répartition par région de `memory-map.csv` :

| Région | Droits | `init` | `variable` |
|---|---|---|---|
| `game_data` | rw- | 846 | 36 |
| `sdk_text_var*` (îlots déjà découpés) | rw- | 18 | 62 |
| **`sdk_text`** | **r-x** | **120** | 0 |

**Les 120 mots de `sdk_text` en `r-x` sont des données mal classées.** Ils ont la même valeur
dans les 23 dumps, donc `memory_map.py` ne les a pas découpés en îlots `rw-`. Ghidra les traite
alors comme des constantes et propage leur valeur **d'exécution**. Il s'agit du « risque
résiduel » signalé dans [docs/02](../docs/02-memory-map.md), et il est maintenant mesuré. Groupes :
`8C3797E0`, `8C37983C`, `8C37EA64`, `8C404278`, `8C40B748–8C40CD60` (une vingtaine de groupes),
`8C40EF28–8C40EF68`, `8C4107E4`, `8C410AA8`, `8C410B50–8C410B98`, `8C410C98`,
`8C410D14–8C410D34`, `8C410FC0`. La liste complète est dans `build/disc/diff-words.csv`
(`class=runtime-state`, `perms=r-x`).

### Après l'exécutable : `.bss`

Le fichier s'arrête en `0x8C419060`. Tout ce qui suit, jusqu'à `0x8C5DDC20` (1 854 400 octets),
est à zéro au démarrage. Dans le dump, 328 821 de ces octets sont non nuls, dont 89 878 avec la
même valeur dans les 23 dumps (allocations faites au démarrage). `memory-map.csv` fait commencer
`data_bss` en `0x8C418C84`. L'image disque donne la vraie limite des données initialisées :
`0x8C419060`.

### Sous `0x8C010000` : `system`

- `IP.BIN` en `0x8C008000` : seul l'en-tête `0x8C008000–0x8C008300` est encore intact dans le
  dump. La suite est écrasée.
- `KATSUO.SEA` en `0x8C008400` : **identique au dump sur ses 15 360 octets**. Le chargeur le
  laisse à l'adresse de base de ses pointeurs (`0x8C008400`).
- `IWASHI.SEA` (base `0x8C004000`) n'apparaît nulle part dans le dump : il a été écrasé.
- Le reste (BIOS/syscalls `0x8C000000–0x8C008000`, pile `0x8C00C000–0x8C010000`) ne vient pas du
  disque.

## Reproduire

```bash
python3 -I tools/decode_disc_image.py        # sorties dans build/disc/
#   --iso    ../pso-solo-enhancement/cdi-work/stage1-extract/tdata02.iso   (défaut)
#   --dumps  ../pso-solo-enhancement/dumps                                 (défaut)
#   --newserv PATH       contre-vérification --simple, décodeur du schéma original
#   --original-exe DEC   exécutable d'un disque original : mesure ep-patch
sha1sum build/disc/dp_address.dec build/disc/disc-image.bin
#   cf11fa9ec31cd363cb47f11c0bb62f084fa4ce19  dp_address.dec
#   4beee732019b8d9d4837f904f7be691e0b03378f  disc-image.bin
cat build/disc/summary.txt                   # tableau ci-dessus
```

Fichiers produits (dans `build/`, ignoré par git, jamais versionnés) : `files/` (fichiers extraits),
`iso-listing.txt` (1 845 fichiers de la piste), `dp_address.dec`, `disc-image.bin`/`.sha1`,
`diff-words.csv`, `summary.txt`.
