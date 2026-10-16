# 01 — L'image de référence (« baserom »)

_Mis à jour le 2026-10-16._

## Pourquoi partir d'un dump RAM et pas du disque

> **Correction (phase 3, 2026-10-16) : la conclusion de cette section est fausse.** Le jeu
> n'est ni dans `1ST_READ.BIN` (le chargeur) ni dans `2_DP.BIN` (Dream Passport 2, le
> navigateur web). Il est dans **`DP_ADDRESS.JPN`**, chiffré par l'Enhancement Pack avec un
> simple XOR 32 bits (clé `0010241C`). `tools/decode_disc_image.py` le décode depuis la piste
> de données. Le code est **identique à l'octet près** à la baserom : vérifié, aucune
> différence avant `8C290178`. Voir [15-disc-image](15-disc-image.md). La baserom reste issue
> du dump pour l'analyse, car elle reflète l'état d'exécution que les heuristiques et les dumps
> partagent. L'image disque sert de référence pour les **valeurs initiales** et pour repérer
> les variables (cf. [02-memory-map](02-memory-map.md)). Le texte ci-dessous est conservé
> comme trace de l'impasse.

Sur le disque (CDI de l'Enhancement Pack d'Aleron Ives, extrait dans
`../pso-solo-enhancement/cdi-work/stage2-disc/`), l'exécutable est
`1ST_READ.BIN` (156 976 octets), plus un second binaire, `2_DP.BIN`
(2 848 196 octets). Les deux sont chiffrés par PSO lui-même. Vérification
faite dans cette session :

- les 0x2C premiers octets des deux fichiers sont identiques à la RAM en
  `0x8C010000` (un stub en clair : `09 00 09 00 … 05 D0 02 61 …`) ;
- au-delà, aucune séquence de 256 octets ou plus ne correspond à la RAM, ni
  dans la version brute, ni dans les versions « descrambled » ;
- les sessions précédentes étaient arrivées à la même conclusion
  (`../pso-solo-enhancement/docs/build-custom-cdi.md`).

Le code en clair n'existe donc qu'en RAM, après l'exécution du chargeur. On
reconstruit l'image depuis les dumps Flycast.

> Piste non explorée : décompiler le stub de déchiffrement de `1ST_READ.BIN`
> pour produire l'image en clair directement depuis le disque. On
> s'affranchirait ainsi des dumps et on obtiendrait une image vierge de tout
> état d'exécution (`.data` initial, `.bss` à zéro).

## Choix du dump de référence

`tools/diff_dumps.py` compare octet par octet la zone de code des 23 dumps.
Dans `0x8C010000–0x8C2F0000`, toutes les différences sont des **patchs client
newserv** appliqués en ligne (plus un mot de données en `0x8C2EDB48`) :

| Adresse | Patch newserv | Dumps patchés | `pso-ram.bin` |
|---|---|---|---|
| `8C012980` | ExpShare (hook d'épilogue) | 19 / 23 | vierge |
| `8C01B6A4` | ? (2 octets, mêmes dumps que ExpShare) | 19 / 23 | vierge |
| `8C0280AA` | ItemLossPrevention | 22 / 23 | vierge |
| `8C02B258` | (version 1 d'ExpShare, sur `add_exp`) | 3 / 23 | vierge |
| `8C02BBA0` | NoWeaponDrop | 22 / 23 | vierge |
| `8C02DB60–8C02E030` | RareDropNotifications (code custom) | 19 / 23 | vierge |
| `8C03B94E` | NpcRevive (refus « type 3 ») | 2 / 23 | vierge |
| `8C0739B0`, `8C195478` | RareDropNotifications (redirection d'appel) | 19 / 23 | vierge |
| `8C0D9EE9` | NpcRevive (masque `0x78000` → `0x70000`) | 1 / 23 | vierge |
| `8C16BDFE`, `8C17F1DC` … `8C1834D0` | ItemLossPrevention | 22 / 23 | vierge |
| `8C19BD4A`, `8C19BD66` | code AR `2OEF` de `notes/ar-codes.txt` | 19 / 23 | vierge |
| `8C21A28C`, `8C21A300` | RaresInQuests | 19 / 23 | vierge |
| `8C296BA0` | trampolines ExpShare / NpcInfiniteItems | 19 / 23 | vierge (zéros) |

**`pso-ram.bin` est le seul dump dont le code est vierge.** C'est la
référence. `tools/make_baserom.py` en extrait la zone statique :

```
build/baserom.bin   0x8C000000 .. 0x8C5DDC20   (0x5DDC20 octets)
sha1                3a01797301cbcefdb5b7d4c03ed677c96fbacecb
```

La limite haute `0x8C5DDC20` est la base du heap `malloc9`, lue dans les
globals `0x8C578230..38` (cf. `../pso-solo-enhancement/docs/pso-v2-memory-layout.md`).
Tout ce qui est au-dessus est alloué dynamiquement et n'appartient pas au
binaire.

### Limites connues

- La zone `.data`/`.bss` de la baserom contient l'**état d'exécution** au
  moment du dump (partie en cours), pas les valeurs initiales. Les tables
  constantes ne sont pas affectées, mais une variable globale lue dans la
  baserom n'a pas forcément sa valeur de démarrage.
- `0x8C000000–0x8C010000` (zone système, IP.BIN, vecteurs) est inclus tel quel.
  Les premiers 0x100 octets sont à `0xFF` dans le dump.
- Version : Ver.2 USA, code newserv `2OEF`, via le CDI de l'Enhancement Pack.
  L'EP modifie des données (tables de drop `ITEMRT.AFS`…), pas le code :
  toutes les adresses newserv `2OEF` concordent.

## Reproduire

```bash
python3 tools/make_baserom.py            # dumps par défaut : ../pso-solo-enhancement/dumps
sha1sum build/baserom.bin                # 3a01797301cbcefdb5b7d4c03ed677c96fbacecb
python3 tools/diff_dumps.py              # tableau ci-dessus
```
