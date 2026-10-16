# 15 — Image vierge de l'exécutable depuis le disque

_Rédigé le 2026-10-16 (phase 3, US4 : T013–T015). Les chiffres détaillés sont dans
[symbols/image-sources.md](../symbols/image-sources.md)._

## En bref

On sait maintenant produire l'exécutable **en clair depuis le disque** de l'Enhancement Pack, sans
passer par un dump RAM :

```bash
python3 -I tools/decode_disc_image.py
sha1sum build/disc/dp_address.dec     # cf11fa9ec31cd363cb47f11c0bb62f084fa4ce19 (chargé en 0x8C010000)
sha1sum build/disc/disc-image.bin     # 4beee732019b8d9d4837f904f7be691e0b03378f (0x8C000000..0x8C5DDC20)
```

Le code du jeu est identique à l'octet près à celui de la baserom. Les seules différences sont
des variables écrites à l'exécution, plus le `.bss`. Il n'y a ni relocation ni différence
inexpliquée.

[01-source-image](01-source-image.md) concluait l'inverse (« le code en clair n'existe qu'en
RAM »). Cette conclusion venait d'une erreur de fichier : on avait comparé `1ST_READ.BIN` et
`2_DP.BIN`, alors que le jeu est dans `DP_ADDRESS.JPN`.

## Les fichiers du disque (T013)

Le CDI de l'EP contient deux pistes de données : `tdata01.iso` (session 1) et `tdata02.iso`
(session 2, celle qui démarre). Les extents ISO9660 de `tdata02.iso` sont des LBA absolus, avec une
base à **105000**. C'est pour ça que `isoinfo` ne liste rien à la racine et que la note de
`no-weapon-drop-patch-writeup.md` parle de « LBAs pointant hors de la track ». Le script trouve
cette base tout seul : l'entrée `.` de la racine pointe sur elle-même. La piste contient 1 845
fichiers (`build/disc/iso-listing.txt`). Ceux qui comptent :

| Fichier | Taille | Rôle |
|---|---|---|
| `IP.BIN` (secteurs 0–15) | 32 Kio | en-tête `SEGA SEGAKATANA`, boot file `1ST_READ.BIN`, chargé en `0x8C008000` |
| `1ST_READ.BIN` | 156 976 | **chargeur**. Contient les chaînes `iwashi.sea`, `katsuo.sea`, `dp_address.jpn`. Démarre par le même stub de 0x2C octets que le jeu |
| `DP_ADDRESS.JPN` | 4 231 264 | **l'exécutable du jeu**, chiffré. Le nom est un leurre |
| `KATSUO.SEA` | 15 360 | table des index de fixups. Pointeurs basés en `0x8C008400` (mot en `+0x3BFC`), 3 848 pas |
| `IWASHI.SEA` | 16 384 | table des valeurs de fixups. Pointeurs basés en `0x8C004000` (mot en `+0x3FFC`) |
| `2_DP.BIN` | 2 848 196 | **Dream Passport 2**, le navigateur web (configuré par `DP2.INI`). Ce n'est pas le jeu |
| `MAIGO.BIN`, `DP2.INI`, `DP*/`, `BROADBAND/` | | navigateur, polices, modem/BBA |

`tdata02.modified.iso` (le CDI personnalisé avec `ITEMRT.AFS` modifié) contient exactement les
mêmes sept fichiers exécutables (SHA-1 identiques).

## Le chiffrement (newserv, `src/DCSerialNumbers.cc`)

Deux schémas existent :

1. **Schéma Sega d'origine** (`decrypt_dp_address_jpn`) : `DP_ADDRESS.JPN` est compressé en PRS
   puis chiffré avec le chiffrement de flux PR2. Le chargeur déchiffre, écrit les valeurs
   d'`IWASHI.SEA` aux positions données par `KATSUO.SEA` (des pas `<< 2` dans le flux
   **compressé**), puis décompresse. Le disque PAL du projet finalbillybong utilise ce schéma :
   son `DP_ADDRESS.JPN` fait 2 326 823 octets compressés pour une image de 4 162 912 octets
   (`config/reference.json`, `docs/BUILDING.md`).
2. **Schéma de l'Enhancement Pack d'Ives** (`crypt_dp_address_jpn_simple`) : l'exécutable
   **non compressé** est XORé mot à mot avec une clé de 32 bits. Comme l'exécutable contient
   beaucoup de mots nuls, la clé est le mot le plus fréquent du fichier chiffré. Ici la clé est
   **`0010241C`**, et la sortie a la taille du fichier. La « couche MAG'94 » évoquée dans
   `no-weapon-drop-patch-writeup.md` est très probablement ce schéma.

Sur ce disque, `1ST_READ.BIN` appartient donc à l'EP, qui a remplacé le schéma d'origine par le
XOR. `KATSUO.SEA` est resté intact : il a le même SHA-256 que celui du disque PAL d'origine, et il
reste en RAM en `0x8C008400`, identique au dump. On ne sait pas s'il sert encore, mais le XOR seul
reproduit le code de la RAM, donc les fixups ne sont pas appliqués à l'exécutable en clair.

Le script réimplémente le XOR (quelques lignes) et compare son résultat à celui de
`newserv decrypt-dcv2-executable --simple` : il est identique. Pour un disque d'origine, il
délègue le schéma PR2 + PRS + fixups à newserv (`--indexes=KATSUO.SEA --values=IWASHI.SEA`) au
lieu de le réécrire.

Adresse de chargement : `0x8C010000`. Trois raisons : les 0x2C premiers octets sont le stub
`09 00 … 05 D0 02 61 …` déjà vu en RAM à cette adresse ; le mot en `+0x2C` donne le point
d'entrée `0x8C34D788` ; et la comparaison donne 0 différence dans tout le code à ce décalage.

## Comparaison avec la baserom (T014)

`tools/decode_disc_image.py` construit `disc-image.bin` sur la même étendue que la baserom
(`0x8C000000..0x8C5DDC20`). Il y place `IP.BIN` en `0x8C008000`, `KATSUO.SEA` en `0x8C008400`,
l'exécutable en `0x8C010000`, et des zéros partout ailleurs. Il compare ensuite l'image à la
baserom octet par octet, en s'aidant des 23 dumps pour séparer ce qui varie de ce qui est fixe :

| Classe | Octets | Commentaire |
|---|---|---|
| `system` | 29 379 | sous `0x8C010000` : BIOS, pile, IP.BIN écrasé. Pas l'exécutable |
| `ep-patch` | non mesurable | les modifications de l'EP sont dans les deux images |
| `runtime-state` | 3 640 (1 082 mots) | variables du `.data` écrites à l'exécution : initialiseurs statiques, init du SDK, état de jeu (224 octets varient d'un dump à l'autre) |
| `bss` | 328 821 | après `0x8C419060`, à zéro au chargement |
| `relocation` | 0 | |
| `unexplained` | 0 | aucune différence dans le code du jeu |

### Conséquences pour le projet

1. **La baserom peut être remplacée pour le code et les données constantes.**
   `disc-image.bin` contient les **valeurs initiales** du `.data` et un `.bss` à zéro, ce que le
   dump ne pouvait pas fournir. Pour les noms et les types, c'est l'image à privilégier : une
   globale y a sa valeur de démarrage.
2. **Ce qui dépend encore des dumps** : la zone système sous `0x8C010000`, et l'état d'exécution
   lui-même. C'est utile pour comprendre le contenu des objets alloués (tas statique `8C46xxxx`,
   tables de pointeurs remplies au démarrage, `0x8C490000–0x8C4B0000`). Le tas au-delà de
   `0x8C5DDC20` n'était de toute façon pas dans la baserom.
3. **`memory-map.csv` mérite d'être corrigé avec l'image disque :**
   - 120 mots de `sdk_text` (`r-x`) sont en fait des variables. Elles ont la même valeur dans les
     23 dumps, donc le découpage par comparaison de dumps ne les a pas vues. Ghidra les replie en
     constantes avec leur valeur d'exécution. Il faut les découper en `rw-`, avec l'image disque
     comme seconde source de vérité (liste dans `build/disc/diff-words.csv`) ;
   - la fin des données initialisées est **`0x8C419060`** (fin du fichier), pas `0x8C418C84`.
   Ce chantier ne modifie pas `memory_map.py` : la correction est à faire à l'intégration.
4. **Les sha1 changent** si on bascule : `3a017973…` (dump) → `4beee732…` (disque, même étendue)
   ou `cf11fa9e…` (exécutable seul). Les adresses ne changent pas.

## Impasses et limites

- **`--simple` sur `2_DP.BIN`** (essai antérieur, [10-pal-project](10-pal-project.md)) : la clé
  détectée valait `00000000`, et la sortie était identique à l'entrée. Ce n'était pas le mauvais
  mode, mais le mauvais fichier : `2_DP.BIN` est le navigateur. Il semble d'ailleurs en clair :
  14,6 % de zéros et 6,91 bits/octet d'entropie, contre 12,6 % et 6,95 pour le jeu décodé, et
  4,4 % et 7,30 pour `DP_ADDRESS.JPN` chiffré.
- **`isoinfo -l` sur `tdata02.iso`** : la racine est vide, parce que les LBA sont absolus (base
  105000). `bsdtar` répond « Invalid length of directory record » et `7z` « Cannot open the file
  as archive » ; `pycdlib` n'est pas installé. Le script lit donc l'ISO9660 lui-même.
- **Le schéma d'origine n'a pas été testé** : sur ce disque, `decrypt-dcv2-executable --indexes
  --values` échoue (« backreference offset beyond beginning of output »). C'est normal, car le
  fichier n'est plus au format PR2 + PRS.
- **Les patchs de l'EP restent invisibles.** Il faudrait la piste de données d'un **PSO Ver.2
  USA original** (dump GD-ROM, piste 3), c'est-à-dire ses `DP_ADDRESS.JPN`, `KATSUO.SEA` et
  `IWASHI.SEA`. Il suffirait alors de lancer
  `python3 -I tools/decode_disc_image.py --iso <piste3.iso> --out build/disc-orig` (décodage via
  newserv), puis `--original-exe build/disc-orig/dp_address.dec` sur l'image EP. La commande
  `diff-executables` de newserv ne gère que les formats DOL et XBE.
- **`IWASHI.SEA` n'est pas retrouvé en RAM** (`0x8C004000` est écrasé), et l'IP.BIN n'est intact
  que sur `0x8C008000–0x8C008300` : la zone système ne peut pas être reconstruite depuis le disque.
- Le désassemblage du chargeur `1ST_READ.BIN` n'a pas été fait : on n'en a pas eu besoin, puisque
  newserv documente le schéma et que le résultat se vérifie contre la RAM.

## Règles respectées

Tous les fichiers extraits et décodés restent dans `build/disc/`, qui est ignoré par git. Rien n'a
été modifié dans `../pso-solo-enhancement/`. Le seul binaire exécuté est le newserv local de
l'utilisateur. Le code du projet PAL n'a pas été consulté : seuls `docs/BUILDING.md` et
`config/reference.json` ont été lus.
