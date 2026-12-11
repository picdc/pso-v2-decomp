# 241 — Sources C du SDK (`sdk_src`), lot 3 : pilote `dl_*` et TCP (phase 137)

_Chantier de `specs/136-sdksrc-3/`, US3, lot 3. Worktree `wt/p137-3`, branche `phase137-3`. Sous-agent ;
l'agent principal intègre. 2026-12-11. Brouillon durable : `../scratch/p137/lot3/`
(meilleures formes, copie de ce document)._

## Bilan

| Mesure | Valeur |
|---|---:|
| Fonctions passées en `@addr` | **4** (`dl_terminate`, `dl_release_type`, `dl_receive_reset`, `dl_transmit_complete`) |
| `near` rapprochées | 5 : `dl_self_test` 457 → 21, `dl_receive_frame` 245 → 143, `dl_eeprom_write_ethaddr` 120 → 80, `dl_g2_dma_copy` 68 → 15, `dl_eeprom_read_ethaddr` 71 → 63 |
| `near` inchangées | 3 : `dl_interrupt_handler` 7, `TCP_Rawsend` 240, `TCP_Drop` 2 |
| Octets d'écart des 12 cibles | 1 361 → 571 |
| `dl_main.c` | 12/15 fonctions identiques (8 au lancement) |
| `run_proofs.sh` (tout le dépôt) | 1 427 fichiers, 0 échec, 0 erreur (31 contre-épreuves échouent comme prévu) |
| `check_proofs_symbols.py --check` | 0 contradiction |
| Patterns versés | P9.1780 à P9.1785 (6 sections, 5 lignes d'index) |
| Auto-contrôle | 20/20 |

Lecture d'ensemble :

- **Vue entière de `dl_ctrl`** (P9.1780). L'image lit `dl_ctrl` dans `dl_receive_frame` comme un entier
  converti en pointeur. La phase 136 l'avait vu, mais seul un second nom donnait le motif. Ici, une locale
  `unsigned long *pc = (unsigned long *)&dl_ctrl;` et `((DL_CTRL *)*pc)->` le donnent avec le même symbole.
  `dl_receive_frames` lit `dl_ctrl` par la même case de pool (C08C) : il n'y a qu'un symbole, donc la vue
  entière était locale à la fonction. Le pool de `dl_receive_frame` tombe alors en C154 comme dans l'image :
  `dl_receive_reset` et `dl_transmit_complete` passent, `dl_g2_dma_copy` tombe à 15.
- **Boucles en `goto`** (P9.1781). SHC réduit en pointeur les boucles `for` courtes sur un tableau. L'image
  garde l'index. Écrites en `goto`, ces boucles ne sont plus reconnues : `dl_eeprom_write_ethaddr` et
  `dl_self_test` se rapprochent.
- **`dl_self_test`** : 457 → 21 octets par trois formes ordinaires (P9.1781, P9.1782, P9.1784).
- **Sortie commune par `goto`** (P9.1783) : `dl_terminate` et `dl_release_type` passent.

## Objets et fichiers

| Fichier | Objet (image) | Fonctions | Avant | Après |
|---|---|---:|---:|---:|
| `tests/mwshc/sdksrc/dl_main.c` | 8C3DBA34–8C3DC488 | 15 | 8 | 12 |
| `tests/mwshc/sdksrc/dl_diag.c` | 8C3DC488 | 1 | 0 | 0 (`near` 21) |
| `tests/mwshc/sdksrc/dl_ethaddr.c` | 8C3DCEFC–8C3DD064 | 2 | 0 | 0 (`near` 80 et 63) |
| `tests/mwshc/sdksrc/tcp.c` | membre `tcp`, 8C3D5DC4–8C3D6EF4 | 15 | 3 étiquetées | inchangé (commentaires seuls) |
| `tests/mwshc/sdksrc/dl_card.c`, `dl_xfail_card.c`, `tcp_disp.c` | — | — | — | non touchés |

## Compilateur et options

- **SHC 5.1r13**, `@flags -fpu=single` (`tcp.c` : `-fpu=single -macsave=0`). Aucun `@flags` changé.
- `dl_ethaddr.c` : 5.0r31, 5.0r32 et 5.1r01 donnent 96/63 sur la forme de la phase 136 ; 5.1r03 : 160/128.
  `-size` refait la première boucle de l'image mais donne 92 avec la forme retenue. `-debug`, `-goptimize`,
  `-noloop` : sans effet. Gardé : 5.1r13 sans option (P9.1785).

## Tableau par fonction

Écart : `tools/mw_compare.py`, chaque `near` remise en `@addr` dans une copie.

| Adresse | Nom | Écart avant | Écart après | Gardé | Forme |
|---|---|---:|---:|---|---|
| 8C3DBB12 | dl_terminate | 3 | **0** | `@addr` | `if (a) goto busy; if (b) { busy: return -2; }` (P9.1783) |
| 8C3DBC0E | dl_release_type | 4 | **0** | `@addr` | `goto ok` vers le `return 0` du second bloc (P9.1783) |
| 8C3DC1D4 | dl_receive_reset | 11 | **0** | `@addr` | aucun changement : pool de `dl_receive_frame` en C154 (P9.1780) |
| 8C3DC21E | dl_transmit_complete | 142 | **0** | `@addr` | idem |
| 8C3DC488 | dl_self_test | 457 | 21 | `near` | P9.1781, P9.1782, P9.1784 |
| 8C3DC03E | dl_receive_frame | 245 | 143 | `near` | vue entière de `dl_ctrl` (P9.1780) ; `register void *buf` ; en-tête `struct { unsigned short w[7]; }` |
| 8C3DCEFC | dl_eeprom_write_ethaddr | 120 | 80 | `near` | boucle de comparaison en `goto` ; `unsigned char ea = i + 7;` (P9.1781) |
| 8C3DC330 | dl_g2_dma_copy | 68 | 15 | `near` | aucun changement : pool (P9.1780) |
| 8C3DCFC0 | dl_eeprom_read_ethaddr | 71 | 63 | `near` | aucun changement : taille de la voisine |
| 8C3DBE58 | dl_interrupt_handler | 7 | 7 | `near` | — |
| 8C3D6320 | TCP_Rawsend | 240 | 240 | `near` | — |
| 8C3D6E28 | TCP_Drop | 2 | 2 | `near` | — |

## Détail

- **`dl_receive_frame`** (143). Tête et queue justes ; même taille (406 octets avec le pool) et même place du
  pool que l'image. Restent, au milieu : l'image relit le type de trame en pile à chaque test
  (`mov.w @(12,r15),r0`), nous gardons l'adresse `&eh.w[6]` dans r4 ; zéro et `buf` en r5/r4 (r6/r5 ici) ;
  premier appel par r0.
  - En-tête en champ (`struct { … unsigned short type; }`) : la lecture `@(12,r15)` est juste mais la valeur est
    gardée en registre, et la fonction raccourcit de 2 octets (234). Union, casts du test, pointeur sur le
    champ : 234 à 405.
  - `register void *buf` : h0 en r12, h1 en r11 comme l'image (145 → 143). La classe `register` change la
    priorité d'allocation de SHC (déjà vu en P9.1730).
- **`dl_self_test`** (21). Trois changements, tous de forme ordinaire :
  1. une seule variable `unsigned short w` pour les trois lectures d'état et `rx.status` (`s` supprimée)
     (P9.1782) ;
  2. les deux boucles de copie de `ea` en `goto`, test en haut (P9.1781) ;
  3. `if (ret < 0) return 0xFFFF0015;` séparé de la comparaison de l'adresse (P9.1784).

  Restent trois échanges r2/r3 et `p` dans r12 (r13 dans l'image) dans la dernière boucle.
- **`dl_eeprom_write_ethaddr`** (80). La boucle de comparaison en `goto` (test en bas) garde l'index et
  partage 0 entre `wide` et les deux `i` comme l'image. `unsigned char ea = i + 7;` dans la première boucle
  garde `i + 7` pour les deux appels. Restent : `addr` en r9 (r11 dans l'image), la première boucle sort
  l'adresse des appels et la constante 3, que l'image recharge à chaque tour. `do`/`while` : 143 et 147.
- **`dl_eeprom_read_ethaddr`** (63). Gain par la taille de la voisine. `addr[i * 2 + 1]` donne la copie de
  `addr` de l'image mais range `addr` en pile (73).
- **`dl_g2_dma_copy`** (15). Rotation r8/r9/r10 seule (image : rest, src, dst).

## Impasses

- `dl_receive_frame` : relecture du type en pile à chaque test. ~80 formes cette phase (structure des tests,
  `switch`, `&&`, union, champ, casts, pointeur local), permute 25 min : 143 au mieux.
- `dl_g2_dma_copy` (15) : ordres de déclaration, `register` (41 à 54), `rest != size` (213 à 279), paramètre
  réutilisé (`len`), `head >> 2` (230) ; permute 10 min.
- `dl_interrupt_handler` (7) : adresse de `ETD_G2Write16` en r9 et masque 0x807F en r10 dans l'image (échangés
  ici). 14 formes (`!`, ordre et types des déclarations, `register`, `while`, `goto`, `link_up =` direct) :
  7 au mieux ; permute 15 min (12 867 essais) : 7.
- `TCP_Rawsend` (240) : balayage de 154 jeux de `register` (tous les sous-ensembles à une ou deux bascules
  sur 17 locales) : la forme actuelle reste la meilleure (273 au mieux pour les autres).
- `TCP_Drop` (2) : `err` relu dans r2 (r3 dans l'image). 6 formes (`> 2`, `(char)`, `(void)`, test inversé,
  affectation dans le test) : 2 à 111 ; permute 10 min (8 998 essais) : 2.
- `dl_self_test` : `dl_eeprom_read_ethaddr(ea) < 0` sans `ret` : 178 ; trois `if` séparés : 27 ; variable
  différente pour la dernière boucle (`n`, `st`, `v`) : 21 ; permute 20 min (21 462 essais) : 21.

## Fichiers modifiés

- `tests/mwshc/sdksrc/dl_main.c` : `dl_receive_frame` (vue entière, `register`), `dl_terminate` et
  `dl_release_type` (`goto`), quatre `@addr` neuves, commentaires `near` à jour.
- `tests/mwshc/sdksrc/dl_diag.c` : `dl_self_test`.
- `tests/mwshc/sdksrc/dl_ethaddr.c` : `dl_eeprom_write_ethaddr` ; commentaire de `dl_eeprom_read_ethaddr`.
- `docs/45-codegen-patterns.md` : P9.1780 à P9.1785 (6 sections, 5 lignes d'index, une ligne de phase).
- `docs/241-sdksrc-3-lot3.md` (ce document ; copie dans le brouillon durable).

## Points à trancher

1. **Vue entière de `dl_ctrl`** (`unsigned long *pc = (unsigned long *)&dl_ctrl;` puis `((DL_CTRL *)*pc)->`).
   Même symbole, même sens ; c'est un jeu de types sur la lecture d'un pointeur. Il remplace le second nom
   refusé en phase 136 et fait passer deux fonctions. À confirmer comme forme.
2. **`register void *buf`** dans `dl_receive_frame` (`near`) : classe de stockage ordinaire, change la priorité
   d'allocation (2 octets).
3. **Boucles et sorties en `goto`** (`dl_ethaddr.c`, `dl_diag.c`, `dl_terminate`, `dl_release_type`) : C
   ordinaire, même sens ; deux `@addr` en dépendent.
4. **`sdk_src`** : les quatre `@addr` neuves ne sont dans aucun `equiv_*.equiv` ; elles comptent dès la
   régénération à l'intégration.
5. Aucun `@flags` changé ; aucun `volatile` ajouté.

## Plafonds

| Fonction | Variantes écrites | Permute | Balayage |
|---|---:|---|---|
| dl_receive_frame | ~80 (phase 137) | 10 + 15 min | — |
| dl_self_test | ~30 | 20 min | 26 (variables des lectures d'état) |
| dl_eeprom_write/read_ethaddr | ~30 | — | 5 versions de SHC |
| dl_g2_dma_copy | ~25 | 10 min | — |
| dl_interrupt_handler | 14 | 15 min | — |
| dl_terminate, dl_release_type | 9 et 10 | — | — |
| TCP_Drop | 14 | 10 min | — |
| TCP_Rawsend | — | — | 154 (jeux de `register`) |

Aucun dépassement.

## Débuts et noms manquants

- Aucun nouveau début de fonction. 8C3DD424 (`fn_8C3DD424`) reste absent de `symbols/functions.csv`.
- Aucun nom nouveau.

## Auto-contrôle (graine 2026)

Tirage de 20 étiquettes (`@addr` et `near`) parmi 43 dans `dl_main`, `dl_card`, `dl_diag`, `dl_ethaddr`, `tcp`
et `tcp_disp`, `random.seed(2026)` puis `random.sample`. Mesure par `mw_compare.py` sur une copie où chaque
`near` devient `@addr`. Attendu : 0 pour une `@addr`, l'écart du tableau pour une `near`.

| # | Fichier | Étiquette | Fonction | Mesure | Conforme |
|---:|---|---|---|---:|---|
| 1 | dl_main | @addr 8C3DBD7E | dl_get_address | 0 | oui |
| 2 | dl_card | @addr 8C3DD40E | dl_get_config | 0 | oui |
| 3 | dl_ethaddr | near 8C3DCFC0 | dl_eeprom_read_ethaddr | 63 | oui |
| 4 | tcp_disp | @addr 8C3D7504 | TcpIntervalTimerTaskFunc | 0 | oui |
| 5 | dl_main | @addr 8C3DBC2C | dl_send_pkt | 0 | oui |
| 6 | dl_main | near 8C3DC330 | dl_g2_dma_copy | 15 | oui |
| 7 | tcp | @addr 8C3D6A66 | tcp_update_rto | 0 | oui |
| 8 | dl_card | @addr 8C3DD530 | ETD_G2Read32 | 0 | oui |
| 9 | dl_ethaddr | near 8C3DCEFC | dl_eeprom_write_ethaddr | 80 | oui |
| 10 | dl_card | @addr 8C3DD578 | ETD_G2Write16 | 0 | oui |
| 11 | dl_card | @addr 8C3DD064 | ETD_MadisonInit | 0 | oui |
| 12 | dl_main | @addr 8C3DBA34 | dl_detect_gaps_bridge | 0 | oui |
| 13 | dl_card | @addr 8C3DD3F0 | dl_configure | 0 | oui |
| 14 | dl_main | @addr 8C3DBB12 | dl_terminate | 0 | oui |
| 15 | dl_main | @addr 8C3DBBA6 | dl_driver_info | 0 | oui |
| 16 | dl_main | near 8C3DBE58 | dl_interrupt_handler | 7 | oui |
| 17 | tcp | @addr 8C3D6BB6 | TCP_TimerExpire | 0 | oui |
| 18 | tcp | @addr 8C3D6004 | TCP_TcbDelete | 0 | oui |
| 19 | tcp | near 8C3D6E28 | TCP_Drop | 2 | oui |
| 20 | tcp | near 8C3D6320 | TCP_Rawsend | 240 | oui |

Résultat : 20/20.
