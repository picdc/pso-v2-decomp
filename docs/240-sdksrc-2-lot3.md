# 240 — Sources C du SDK (`sdk_src`), lot 3 : pile réseau TCP et pilote `dl_*` (phase 136)

_Chantier de `specs/135-sdksrc-2/`, US3, lot 3. Worktree `wt/p136-3`, branche `phase136-3`. Sous-agent ;
l'agent principal intègre. 2026-12-11. Brouillon durable : `../scratch/p136/lot3/`
(`formes/` : meilleures formes ; `patterns-P9.1720-1725.md` ; `tcp/` : travail TCP)._

## Bilan

| Mesure | Valeur |
|---|---:|
| Pilote `dl` : fonctions passées en `@addr` | **2** (`ETD_DriverInit`, `dl_receive_frames`) |
| Pilote `dl` : `near` rapprochées | 5 (`dl_receive_frame` 292 → 245, `dl_g2_dma_copy` 228 → 68, `dl_eeprom_read_ethaddr` 81 → 71, `dl_self_test` 463 → 457, `dl_interrupt_handler` 8 → 7) |
| TCP | **7** `@addr` neuves (`tcp.c` 3, `tcp_disp.c` 4) ; `TCP_Rawsend` à taille juste (`near` 240), `TCP_Drop` `near` 2 |
| `sdk_src` (`coverage.py --no-append`) | **77/4917** (72 au lancement) ; 81 attendu après régénération de `equiv_katana_tcp.equiv` (point 4) |
| Contre-épreuve `dl_xfail_card.c` | échoue comme prévu (resynchronisée sur `dl_card.c`, toujours un seul écart) |
| `run_proofs.sh` (tout le dépôt) | 1 426 fichiers, 0 échec, 0 erreur (31 contre-épreuves échouent comme prévu) |
| `check_proofs_symbols.py --check` | 0 contradiction |
| Patterns versés | P9.1720 à P9.1725 (pilote) ; P9.1730 à P9.1736 (TCP, 7 sections, 7 lignes d'index) |
| Auto-contrôle | 20/20 |

Lecture d'ensemble :

- La variable d'état de réception `dl_rx_frame_state` (8C5D1A20) est remise à 0 sous interruption ;
  `dl_self_test` attend cette remise. `volatile` est donc admis (P9.1645). Il fait passer `ETD_DriverInit` avec
  une seconde forme (P9.1721) et rapproche trois autres fonctions.
- `dl_receive_frame` a maintenant la taille de l'image (406 octets avec le pool). Sa voisine
  `dl_receive_frames` passe : son `bsr` et son pool suivaient cette taille.
- `dl_receive_reset` (11) et `dl_transmit_complete` (142) restent : l'image vide le pool de
  `dl_receive_frame` au milieu de la fonction (C154), le nôtre est en fin d'objet.

## Objets et fichiers

| Fichier | Objet (image) | Fonctions | Avant | Après |
|---|---|---:|---:|---:|
| `tests/mwshc/sdksrc/dl_main.c` | 8C3DBA34–8C3DC488 | 15 | 7 | 8 |
| `tests/mwshc/sdksrc/dl_card.c` | 8C3DD064–8C3DD5C0 | 14 | 13 | 14 |
| `tests/mwshc/sdksrc/dl_diag.c` | 8C3DC488 | 1 | 0 | 0 |
| `tests/mwshc/sdksrc/dl_ethaddr.c` | 8C3DCEFC–8C3DD064 | 2 | 0 | 0 |
| `tests/mwshc/sdksrc/dl_xfail_card.c` | contre-épreuve de `dl_card.c` | 1 | échec attendu | échec attendu |
| `tests/mwshc/sdksrc/tcp.c` (neuf) | membre `tcp` de `tcp.lib`, 8C3D5DC4–8C3D6EF4 | 15 | — | 3 étiquetées (12 autres identiques déjà dans `sdk_matched`, non étiquetées) |
| `tests/mwshc/sdksrc/tcp_disp.c` | objet de 8C3D7474 à AT_disp | 5 | 1 | 5 |

## Compilateur et options

- **SHC 5.1r13**, `@flags -fpu=single`, comme le lot 1 de la phase 135. Aucun `@flags` changé.
- Essayé sur `dl_main.c` sans gain : 5.0r10 (tourne sans `-fpu` : 0/15 et 2/2 pires), `-debug`, `-speed`,
  `-size`, `-inline`, `-noinline`, `-loop`, `-macsave=0`, `-rtnext`, `-pic=1`, `-lang=cpp` (`extern "C"` :
  mêmes octets que C).
- `tcp.c` : **`@flags -fpu=single -macsave=0`**. L'image ne sauve pas MACL autour des multiplications ;
  avec `-fpu=single` seul, `TCP_ComeSynListen`, `tcp_update_rto`, `TCP_Timer`, `TCP_TimerExpire` et la suite
  tombent (22 à 528 octets). 5.1r03 à 5.1r13 : mêmes octets. `tcp_disp.c` garde `-fpu=single`.

## Tableau par fonction

Écart : `tools/mw_compare.py`, la `near` remise en `@addr` dans une copie. Indicateur avant : aucune des
fonctions `dl_*` n'était dans `sdk_equiv` ; une `near` de `sdksrc` ne compte nulle part.

| Adresse | Nom | Indicateur avant | Écart avant | Écart après | Gardé |
|---|---|---|---:|---:|---|
| 8C3DD16C | ETD_DriverInit | aucun (`near` 30) | 30 | 0 | `@addr` (P9.1720, P9.1721) |
| 8C3DBF70 | dl_receive_frames | aucun (`near` 3) | 3 | 0 | `@addr` (taille de `dl_receive_frame`) |
| 8C3DC03E | dl_receive_frame | aucun | 292 | 245 | `near` ; `pc = &dl_ctrl` (P9.1724) |
| 8C3DC330 | dl_g2_dma_copy | aucun | 228 | 68 | `near` ; P9.1725 |
| 8C3DCFC0 | dl_eeprom_read_ethaddr | aucun | 81 | 71 | `near` ; P9.1722 |
| 8C3DC488 | dl_self_test | aucun | 463 | 457 | `near` ; état `volatile` |
| 8C3DBE58 | dl_interrupt_handler | aucun | 8 | 7 | `near` ; état `volatile` |
| 8C3DC1D4 | dl_receive_reset | aucun | 11 | 11 | `near` (pool) |
| 8C3DC21E | dl_transmit_complete | aucun | 142 | 142 | `near` (pool au milieu) |
| 8C3DBB12 | dl_terminate | aucun | 3 | 3 | `near` |
| 8C3DBC0E | dl_release_type | aucun | 4 | 4 | `near` |
| 8C3DCEFC | dl_eeprom_write_ethaddr | aucun | 120 | 120 | `near` (P9.1626) |
| 8C3D6004 | TCP_TcbDelete | `sdk_equiv` | non tentée | 0 | `@addr` (`bsr` justes par la taille de `TCP_Rawsend`) |
| 8C3D6320 | TCP_Rawsend | aucun | 1 652 (jamais tentée) | 240, taille juste (1 862) | `near` |
| 8C3D6A66 | tcp_update_rto | `sdk_equiv` (`@static`) | non tentée | 0 | `@addr` |
| 8C3D6BB6 | TCP_TimerExpire | `sdk_equiv` | non tentée | 0 | `@addr` |
| 8C3D6E28 | TCP_Drop | `sdk_equiv` | non tentée | 2 | `near` (err relu dans r2, r3 dans l'image) |
| 8C3D7474 | AT_apiCall | `sdk_equiv` | 1 | 0 | `@addr` |
| 8C3D7504 | TcpIntervalTimerTaskFunc | aucun | 244 | 0 | `@addr` (P9.1735, P9.1736) |
| 8C3D7696 | AT_init | aucun | 1 | 0 | `@addr` |
| 8C3D76F2 | AT_disp | aucun | 48 | 0 | `@addr` |
| 8C3D5E24 | TCP_Dooptions | `sdk_matched` | 30 | 8 | non étiquetée (déjà prouvée) |
| 8C3D5EF8 | TCP_ComeSynListen | `sdk_matched` | 224 contre 226 | 13, taille juste | non étiquetée (déjà prouvée) |
| 8C3D6164 | TCP_SendDirect | `sdk_matched` | — | 171 | non étiquetée (déjà prouvée) |

## Détail du pilote

- **`ETD_DriverInit`** : 30 → 5 octets avec l'état `volatile` (l'écriture de l'état ne descend plus après la
  préparation de la boucle). Les 5 derniers : la constante 0x4980 se charge avant le pointeur si
  `case 0:` a son propre `break` (P9.1721). Permute (2 min) restait à 5.
- **`dl_receive_frame`** : forme `DL_CTRL **pc = &dl_ctrl;` et `(*pc)->` partout ; l'état -1 passe en
  `else` du test `!= -1` (même sens). 245 octets, taille juste. Restent : registres zéro et `buf` échangés
  (r5/r4), premier appel par r0 dans l'image, pool vidé en C154 dans l'image.
  - Diagnostic : l'image relit `dl_ctrl` comme une globale entière convertie en pointeur (motif
    `mov r3,r1 ; mov.w @(r0,r1)`, aucune reprise d'un bloc à l'autre). Un second nom entier à la même adresse
    donne 184 octets et la tête exacte : refusé (deux noms pour une adresse). Le même nom en entier, ou une
    union, casse `dl_send_pkt` et les autres (P9.1723).
  - `eh` en `volatile` (artifice, refusé) : 222 ; permute dessus : 211.
- **`dl_g2_dma_copy`** : `rest -= size` dans `if (rest - size != 0)` reproduit la différence calculée deux fois
  (P9.1725) ; `g2 = head + src`. 68 octets : rotation r8/r9/r10 et pool (l'image a deux entrées de
  `dl_transmit_complete` en tête, donc dépend encore de `dl_receive_frame`).
- **`dl_eeprom_read_ethaddr`** : `addr[i * 2]` puis `addr[i + i + 1]` garde `addr` en r12 (71). Le même
  changement dans `dl_eeprom_write_ethaddr` l'empire (122 à 165) : non repris.
- **`dl_self_test`** : seul l'état `volatile` agit (457). Le reste est l'impasse des boucles (P9.1626) : boucles
  sur `ea` réduites en pointeur ici, en index dans l'image.

## Impasses

- `dl_type_handlers` et `dat_8c5d198c` (8C5D1988, 8C5D198C) en tableau `long [2]` : tout l'objet change (une
  seule entrée de pool), 0/15.
- `dl_release_type` : 5 formes de plus (comparaison inversée, `else if`, sortie commune, `ret`) : 7 à 34 octets
  contre 4.
- `dl_interrupt_handler` : 7 formes (`while`, masque local, `int st`, `!`, `else`, ordre des déclarations) et
  permute 12 min : 7 au mieux.
- `dl_receive_frame` : cast pointeur vers pointeur, aller-retour `(unsigned long)`, `+ 0`, `do { } while (0)`,
  écriture morte `if (0) st = 0;` (coupe la reprise mais change d'autres registres), versions et options :
  rien ne donne le motif de l'image sans second nom.
- `TCP_Rawsend` (240) : registres sauvés dans un autre ordre (image : tp r11, len r13, 6 en r12) et cases de
  pile. 64 sous-ensembles de `register`, ~60 formes, permute ~26 min : 212 seulement par des copies
  temporaires artificielles (`_t = tp->snd_una`), refusé.
- `TCP_Drop` (2) : ~30 formes (types, casts, ordre) et permute 5 min sans gain.

## Fichiers modifiés

- `tests/mwshc/sdksrc/dl_main.c`, `dl_card.c`, `dl_diag.c`, `dl_ethaddr.c`, `dl_xfail_card.c`.
- `docs/45-codegen-patterns.md` : P9.1720 à P9.1725 (6 sections, 6 lignes d'index).
- `tests/mwshc/sdksrc/tcp.c` (neuf) et `tcp_disp.c` (fourche TCP du lot) ; P9.1730 à P9.1736 dans docs/45.
- `docs/240-sdksrc-2-lot3.md` (ce document ; copie dans le brouillon durable).

## Points à trancher

1. **`volatile` sur `dl_rx_frame_state`** : admis par P9.1645 (variable mise à jour sous interruption ;
   `dl_self_test` attend sa remise à 0). Posé dans les quatre fichiers qui la déclarent (`dl_main.c`,
   `dl_card.c`, `dl_diag.c`, `dl_xfail_card.c`), avec commentaire. À confirmer.
2. **`ETD_DriverInit` étiquetée** dans `dl_card.c` : fonction ETD_ (lot 2 en phase 135), mais citée dans la
   mission du lot 3. Étiquetée comme ses voisines ETD_ (« objet partagé avec le lot 2 »).
3. **`dl_receive_frame`** : la seule forme exacte connue passe par un second nom entier de `dl_ctrl`
   (refusé). Piste : un en-tête d'origine où cette fonction voit `dl_ctrl` comme entier.
4. **`sdk_equiv` à régénérer** : `TCP_TcbDelete`, `TCP_TimerExpire`, `tcp_update_rto` et `AT_apiCall` sont
   prouvées en C mais restent dans `tests/mwshc/sdk/equiv_katana_tcp.equiv` (hors de mon lot). Tant qu'elles y
   sont, `sdk_src` ne les compte pas (77 au lieu de 81). `TCP_Drop` reste `near` : elle garde sa ligne `@equiv`.
5. **`-macsave=0` sur `tcp.c`** : seul `@flags` changé, justifié ci-dessus.
6. **`@unit` pour `tcp.c`** : absent, comme `dl_card.c`. Tout l'objet est dans le fichier.
7. **`fin = flags & 1;`** (`TCP_Rawsend`) sert au premier test FIN ; le second garde `flags & 1` (11 octets de
   moins, même sens).
8. **`TCP_QUE`** : déclaré `unsigned long w[256]` (type u32[256] de `globals.csv`), commenté « contenu non décrit ».
9. **Artifices signalés** (`tcp.c`) : `if (tp->t_timer[0]) ;` dans `tcp_update_rto` (macro de panique vidée,
   dans une `@addr`), chaîne de statistiques vide et `if (opt) ;` dans `TCP_Rawsend` (`near`). Lectures mortes
   admises avec commentaire ; à confirmer.

## Plafonds

- `dl_receive_frame` : ~60 variantes écrites cette phase, permute 2 × 10 min (artifice `eh` dans la base,
  résultats relus). `dl_g2_dma_copy` : ~15 variantes, permute ~12 min. `dl_interrupt_handler` : 7 et 12 min.
  `ETD_DriverInit` : 9 et 2 min. Balayages : ordre des déclarations et des instructions de `dl_g2_dma_copy`
  (10 ordres valides) et de `dl_receive_frame` (moins de 300). Aucun dépassement.
- TCP (fourche du lot) : formes écrites ~60 (`TCP_Rawsend`), 30 (`TCP_TimerExpire`, `TCP_Drop`), 15 à 40
  ailleurs ; permute `TCP_Rawsend` ~26 min en trois lancements, `TCP_Drop` 5 min ; balayages sous 300.
  Aucun dépassement.

## Débuts et noms manquants

- Aucun nouveau début de fonction. 8C3DD424 (`fn_8C3DD424`, phase 135) reste absent de `symbols/functions.csv`.
- Aucun nom de travail nouveau dans le pilote.
- `tcp.c` : tous les débuts dans `symbols/functions.csv`, toutes les `@sym` dans `globals.csv`.
- `tcp_disp.c` : noms de travail absents de `globals.csv`, inchangés : `tcp_disp_api_table`, `tcp_disp_dbg_fmt`,
  `tcp_disp_file`.

## Auto-contrôle (graine 2026)

Tirage de 20 étiquettes (`@addr` et `near`) parmi les six fichiers, `random.seed(2026)`, mesure par
`mw_compare.py` sur une copie où chaque `near` devient `@addr`. Attendu : 0 pour une `@addr`, l'écart du
tableau pour une `near`.

| # | Fichier | Étiquette | Fonction | Mesure | Conforme |
|---:|---|---|---|---:|---|
| 1 | dl_main | @addr 8C3DBD7E | dl_get_address | 0 | oui |
| 2 | dl_card | @addr 8C3DD40E | dl_get_config | 0 | oui |
| 3 | tcp | @addr 8C3D6004 | TCP_TcbDelete | 0 | oui |
| 4 | tcp_disp | @addr 8C3D7504 | TcpIntervalTimerTaskFunc | 0 | oui |
| 5 | dl_main | @addr 8C3DBC2C | dl_send_pkt | 0 | oui |
| 6 | dl_main | near 8C3DC330 | dl_g2_dma_copy | 68 | oui |
| 7 | tcp | @addr 8C3D6BB6 | TCP_TimerExpire | 0 | oui |
| 8 | dl_card | @addr 8C3DD554 | ETD_G2Write8 | 0 | oui |
| 9 | dl_ethaddr | near 8C3DCFC0 | dl_eeprom_read_ethaddr | 71 | oui |
| 10 | dl_card | @addr 8C3DD59C | ETD_G2Write32 | 0 | oui |
| 11 | dl_card | @addr 8C3DD064 | ETD_MadisonInit | 0 | oui |
| 12 | dl_main | @addr 8C3DBA34 | dl_detect_gaps_bridge | 0 | oui |
| 13 | dl_card | @addr 8C3DD3F0 | dl_configure | 0 | oui |
| 14 | dl_main | near 8C3DBB12 | dl_terminate | 3 | oui |
| 15 | dl_main | @addr 8C3DBBA6 | dl_driver_info | 0 | oui |
| 16 | dl_main | near 8C3DBE58 | dl_interrupt_handler | 7 | oui |
| 17 | dl_card | @addr 8C3DD578 | ETD_G2Write16 | 0 | oui |
| 18 | tcp | near 8C3D6E28 | TCP_Drop | 2 | oui |
| 19 | dl_ethaddr | near 8C3DCEFC | dl_eeprom_write_ethaddr | 120 | oui |
| 20 | dl_card | @addr 8C3DD43A | ETD_IsCardEnable | 0 | oui |

Résultat : 20/20.
