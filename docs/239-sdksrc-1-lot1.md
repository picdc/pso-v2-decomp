# 239 — Sources C du SDK (`sdk_src`), lot 1 : outillage et pilote `dl_*` (phase 135)

_Chantier de `specs/134-sdksrc-1/`, US1, lot 1. Worktree `wt/p135-1`, branche `phase135-1`. Sous-agent ;
l'agent principal intègre. 2026-12-11. Brouillon durable : `../scratch/p135/lot1/`
(brouillons `a.c`, `b.c`, `d2.c`, `d2p.c`, `e.c` ; `mk.py` qui pose en-têtes et lignes `near` ; `ctl.py`
auto-contrôle ; `p9.py` patterns P9.1620+)._

## Bilan

| Mesure | Valeur |
|---|---:|
| Fonctions `dl_*` prouvées (octets identiques) | **19 sur 30** |
| `near` restantes | 11 (3 à 463 octets) |
| `sdk_src` (`coverage.py --no-append`) | **19/4912**, 0,27 % des octets de `sdk_text` |
| `sdk_matched` / `sdk_equiv` | 4752/4912 et 79/4912 : inchangés |
| `matched` / `shc_matched` | 13 885 et 1148/1177 : inchangés |
| Fonctions ETD_* aux octets identiques, non étiquetées | 10 (lot 2) |
| Contre-épreuve | `dl_xfail_card.c` : échoue comme prévu (1 octet) |
| `run_proofs.sh` (tout le dépôt) | 1 416 fichiers, 0 échec, 0 erreur |
| `check_proofs_symbols.py --check` / `-v` | 0 contradiction |
| Patterns versés | P9.1620 à P9.1631 (12 sections, 12 lignes d'index) |
| Auto-contrôle | 20/20 |

Lecture d'ensemble :

- Le pilote `dl` tient en cinq objets SHC. Un objet = un fichier : les appels internes sont des `bsr`, et la
  place du pool dépend de toutes les fonctions du fichier. Chaque fichier reproduit donc tout son objet.
- Trois objets passent en entier ou presque : l'EEPROM (9/9), l'objet 8C3DD064 (toutes ses fonctions sauf
  `ETD_DriverInit`), l'objet principal à 7 sur 15.
- Les écarts qui restent sont d'allocation (registres échangés, valeur gardée ou relue) et de boucles. Trois
  `near` de l'objet principal ne diffèrent que par la place du pool : elles suivent la taille de
  `dl_receive_frame`.

## Outillage

- `tools/run_proofs.sh` lit aussi `tests/mwshc/sdksrc/*.c` (en-tête et liste des fichiers). Mêmes annotations
  que `tests/mwshc/shc/` (`@compiler shc-…`, `@flags`, `@sym`, `@addr`, `@expect-fail`).
- `tools/coverage.py` : nouvel indicateur `sdk_src` et `sdk_src_bytes_pct`. Il compte les fonctions de `sdk_text`
  étiquetées dans `sdksrc` et absentes de `sdk_matched` et de `sdk_equiv`. Les étiquettes de `sdksrc` ne vont
  jamais dans `sdk_matched` ni dans `sdk_equiv` (calculés sans elles). `matched` ne compte que le jeu : les
  adresses `dl_*` n'y sont pas (vérifié). En-tête du script mis à jour.
- `tools/check_proofs_symbols.py` : il lit tout `tests/mwshc` (`match_units.proof_files`, donc `sdksrc`).
  Aucune modification utile. 0 contradiction ; les noms `dl_*` sont ceux de `symbols/functions.csv`.
- Contre-épreuve : `tests/mwshc/sdksrc/dl_xfail_card.c` (`@expect-fail`). Même source que `dl_card.c`, un seul
  changement : le compteur de `dl_reset_card` en `int` au lieu de `unsigned long`. SHC compare par `cmp/ge` au
  lieu de `cmp/hs` : 1 octet faux. `run_proofs.sh` la compte « failing as expected ».

## Compilateur et options

- **SHC 5.1r13**, `@flags -fpu=single`, comme les îlots. Balayage des versions (P9.1631) : 5.1r03 à 5.1r13
  donnent les mêmes octets, les meilleurs. 5.0r31 à 5.1r01 : pires sur `dl_access_type`, `dl_receive_frame`,
  `ETD_DriverInit`. 5.0r26 : bien pire. 5.0r10 ne tourne pas. 5.1r13 est donc retenu, comme partout.
- Options : `-size`, `-speed`, `-loop`, `-cpu=sh3` sont pires sur `dl_self_test` et sur l'objet principal.
  Sur `dl_ethaddr.c`, `-size` donne 73 octets à `dl_eeprom_read_ethaddr` (81 sans) mais 171 à sa voisine
  (120 sans) : `-fpu=single` seul est gardé. Aucun `@flags` différent dans le lot.

## Tableau des 30 fonctions `dl_*`

Écart : `tools/mw_compare.py`, la `near` remise en `@addr` dans une copie (`ctl.py`).

| Adresse | Fonction | Fichier | État |
|---|---|---|---|
| 8C3DBA34 | `dl_detect_gaps_bridge` | `dl_main.c` | MATCH |
| 8C3DBA74 | `dl_init` | `dl_main.c` | MATCH |
| 8C3DBB12 | `dl_terminate` | `dl_main.c` | near 3 (11 avant la forme `else if`, P9.1630) |
| 8C3DBBA6 | `dl_driver_info` | `dl_main.c` | MATCH |
| 8C3DBBC4 | `dl_access_type` | `dl_main.c` | MATCH |
| 8C3DBC0E | `dl_release_type` | `dl_main.c` | near 4 |
| 8C3DBC2C | `dl_send_pkt` | `dl_main.c` | MATCH |
| 8C3DBD7E | `dl_get_address` | `dl_main.c` | MATCH |
| 8C3DBDC6 | `dl_set_address` | `dl_main.c` | MATCH |
| 8C3DBE58 | `dl_interrupt_handler` | `dl_main.c` | near 8 |
| 8C3DBF70 | `dl_receive_frames` | `dl_main.c` | near 3 (pool) |
| 8C3DC03E | `dl_receive_frame` | `dl_main.c` | near 292 |
| 8C3DC1D4 | `dl_receive_reset` | `dl_main.c` | near 11 (pool) |
| 8C3DC21E | `dl_transmit_complete` | `dl_main.c` | near 142 (code identique, pool) |
| 8C3DC330 | `dl_g2_dma_copy` | `dl_main.c` | near 228 (233 avant) |
| 8C3DC488 | `dl_self_test` | `dl_diag.c` | near 463 |
| 8C3DCB88 | `dl_eeprom_read` | `dl_eeprom.c` | MATCH |
| 8C3DCBE8 | `dl_eeprom_write` | `dl_eeprom.c` | MATCH |
| 8C3DCC5A | `dl_eeprom_erase` | `dl_eeprom.c` | MATCH |
| 8C3DCCB2 | `dl_eeprom_erase_all` | `dl_eeprom.c` | MATCH |
| 8C3DCCFC | `dl_eeprom_write_enable` | `dl_eeprom.c` | MATCH |
| 8C3DCD3E | `dl_eeprom_write_disable` | `dl_eeprom.c` | MATCH |
| 8C3DCD7C | `dl_eeprom_read_bits` | `dl_eeprom.c` | MATCH |
| 8C3DCE04 | `dl_eeprom_send_bits` | `dl_eeprom.c` | MATCH |
| 8C3DCE80 | `dl_eeprom_wait_ready` | `dl_eeprom.c` | MATCH |
| 8C3DCEFC | `dl_eeprom_write_ethaddr` | `dl_ethaddr.c` | near 120 |
| 8C3DCFC0 | `dl_eeprom_read_ethaddr` | `dl_ethaddr.c` | near 81 |
| 8C3DD3F0 | `dl_configure` | `dl_card.c` | MATCH |
| 8C3DD40E | `dl_get_config` | `dl_card.c` | MATCH |
| 8C3DD4A0 | `dl_reset_card` | `dl_card.c` | MATCH |

Les objets :

- **Principal** 8C3DBA34-8C3DC488 (`dl_main.c`) : 15 fonctions, pool commun. `ETD_G2Read8` rend un `int`,
  `ETD_G2Write8` prend un `int` (P9.1622). Poignées en `long` (P9.1625).
- **`dl_self_test`** 8C3DC488-8C3DCB40 (`dl_diag.c`) : seule dans son objet, pool en fin. Notre objet fait
  1 728 octets, l'image 1 720.
- **EEPROM** 8C3DCB88-8C3DCEFC (`dl_eeprom.c`) : 9/9 (P9.1621, P9.1623).
- **Adresse Ethernet** 8C3DCEFC-8C3DD064 (`dl_ethaddr.c`) : 2 `near` (P9.1626).
- **Carte** 8C3DD064-8C3DD5D4 (`dl_card.c`) : 15 fonctions, trois pools. Seules les 3 `dl_*` sont étiquetées.
  Les 10 ETD_* qui passent et `fn_8C3DD424` portent `// ADDR nom : octets identiques, non etiquetee`.
  `ETD_DriverInit` : 30 octets (même taille ; ordre du prologue de la boucle, P9.1629). Formes trouvées :
  P9.1627 (`ETD_IsCardEnable`), P9.1628 et P9.1629 (`ETD_DriverInit`), lectures 16 bits par une locale `int`
  (`ETD_PciInit`, `ETD_CardInit`).

## Contre-épreuve

`dl_xfail_card.c` : `int i` au lieu de `unsigned long i` dans `dl_reset_card`. Écart mesuré : 1 octet
(`cmp/ge`). Les deux autres `dl_*` du fichier n'y sont pas étiquetées. Elle montre que `run_proofs.sh` lit
`sdksrc` et refuse une forme fausse.

## Impasses

- **Boucles en index** (P9.1626) : dans `dl_self_test` et `dl_eeprom_write_ethaddr`, l'image garde l'index, ne
  sort pas les invariants et garde 0 dans un registre. SHC réduit toujours en pointeur dans nos formes (`while`,
  `do`, types, ordre des déclarations, `register`). Seule une boucle `goto` donne l'index, avec le test en tête.
- **`dl_receive_frame`** : l'image relit `dl_ctrl` à chaque instruction, même juste après un test ; SHC le garde
  d'une instruction à la suivante. 38 formes (`len` en `short`, `long`, non signé ; ordre ; conditions). Sa taille
  règle la place du pool : `dl_receive_frames`, `dl_receive_reset` et `dl_transmit_complete` (156 octets à elles
  trois) en dépendent.
- **Registre de la valeur au second test** : `dl_terminate` et `dl_release_type` chargent la valeur dans r1 ou r3,
  l'image dans r2. 16 formes et `permute.py` sans mieux.
- **`dl_g2_dma_copy`** : `al` et `head` échangés (r12/r11) ; `rest - size` calculé deux fois dans l'image. Ordre
  des déclarations sans effet (150 variantes). `permute.py` trouve 119 avec `unsigned short` : sens changé, rejeté.
- **`dl_eeprom_write_ethaddr`** : `permute.py` trouve 107 avec `unsigned long ret` : le test `ret < 0` disparaît,
  rejeté.

## Fichiers modifiés

- `tools/run_proofs.sh`, `tools/coverage.py` (outillage ci-dessus).
- Nouveaux : `tests/mwshc/sdksrc/dl_main.c`, `dl_diag.c`, `dl_eeprom.c`, `dl_ethaddr.c`, `dl_card.c`,
  `dl_xfail_card.c`. Chaque fichier : `@hypothesis` en français, ligne « Phase 135 », `near` avec écart en tête.
- `docs/45-codegen-patterns.md` : P9.1620 à P9.1631 et 12 lignes d'index (plage du lot).
- Rien dans `symbols/`, ni dans `tools/external`.

## Points à trancher

- **Début de fonction absent de `symbols/functions.csv`** : 8C3DD424 (22 octets, entre `dl_get_config` et
  `ETD_IsCardEnable`). Il copie les 19 mots de `dl_ctrl+44` par `_quick_mvn` (copie de structure). Dans
  `dl_card.c` sous le nom de travail `fn_8C3DD424`, non étiqueté, octets identiques. À ajouter à `symbols/` ?
- **ETD_* de l'objet carte** : 10 fonctions ETD_* passent dans `dl_card.c` (MadisonInit, PciInit, CardInit,
  IsCardEnable, G2Read8/16/32, G2Write8/16/32). Elles relèvent du lot 2. L'objet doit rester un seul fichier
  (`bsr`, pools) : si le lot 2 les veut, étiqueter ici plutôt qu'un second fichier du même objet (sinon doublon
  d'adresse, P9.1420).
- **Le « code » à 8C3DD114** est le pool de fin de `ETD_PciInit` (littéraux), pas une fonction.
- **Prototypes par objet** (P9.1622) : `ETD_G2Write8` prend `int` dans l'objet principal, `unsigned char`
  ailleurs ; la définition (objet carte) prend `unsigned char`. Normal pour des sources séparées, mais à savoir.
- **`tools/function_bounds.py`** (`proof_starts`) ne lit pas `sdksrc`. Pas touché (hors mission) ; à étendre si
  les bornes doivent voir ces preuves.

## Plafonds

- Variantes écrites à la main, par fonction : toutes sous 100 (`dl_receive_frame` 38, `dl_self_test` environ 30,
  `ETD_DriverInit` environ 50, `dl_terminate` 16, les autres moins de 20).
- Balayages de script : ordre des déclarations de `dl_eeprom_write_ethaddr` 120, de `dl_g2_dma_copy` 150 plus
  10 ordres de calcul ; boucle de `ETD_DriverInit` 30 + 24. Tous sous 300.
- `permute.py` : `dl_eeprom_write_ethaddr` 2 + 9 min ; `ETD_DriverInit` 10 min ; `dl_receive_frame`,
  `dl_g2_dma_copy`, `dl_interrupt_handler` 3 000 essais (2 à 3 min) ; `dl_terminate` épuisé (23 essais) ;
  `dl_eeprom_write` MATCH en 95 essais (forme relue, gardée). Tous sous 30 min.
- Aucun dépassement.

## Auto-contrôle

20 fonctions tirées au hasard (graine 2026) parmi les 30 `dl_*` (`ctl.py`). Pour chacune, l'état du tableau est
remesuré : les `near` remises en `@addr` dans une copie, puis `tools/mw_compare.py`. **20/20 conformes**
(13 MATCH, 7 écarts égaux à ceux annoncés : 8, 3, 292, 142, 228, 463 et 120 octets). Tirage : 8C3DBA34, 8C3DBA74, 8C3DBBA6, 8C3DBD7E, 8C3DBE58, 8C3DBF70, 8C3DC03E,
8C3DC21E, 8C3DC330, 8C3DC488, 8C3DCB88, 8C3DCBE8, 8C3DCC5A, 8C3DCCB2, 8C3DCCFC, 8C3DCD7C, 8C3DCE80,
8C3DCEFC, 8C3DD3F0, 8C3DD4A0. Vérifications finales : `run_proofs.sh` sur tout le dépôt (1 416 fichiers,
0 échec), `check_proofs_symbols.py --check` et `-v` (0 contradiction), `coverage.py --no-append` (sortie non
gardée).
