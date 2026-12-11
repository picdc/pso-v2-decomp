# 240 — Phase 136 : sources C de `sdk_text`, second passage

_Chantier de `specs/135-sdksrc-2/`. Quatre sous-agents Opus, un worktree chacun, fichiers disjoints.
Lot 1 : Sofdec ; lot 2 : Shinobi (gdfs, syExtChk, syDds, syG2) ; lot 3 : réseau (`dl_*`, TCP) ; lot 4 :
symboles et bornes. 2026-12-11._

## Bilan

- **`sdk_src` : 72 → 125** fonctions de `sdk_text` prouvées par une source C (SHC 5.1r13).
  - Lot 1 : l'objet `mwsfd` est écrit en entier ; `mwsfd.c` passe de 7 à 68 fonctions identiques
    (`-fpu=single -macsave=0 -size`). 25 des 34 fonctions de `sdk_equiv` de Sofdec passent en C.
  - Lot 2 : 9 fonctions (`sg_exck.c` 4, nouveau `gdfs.c` 5). L'objet gdfs de l'image est une version plus
    récente que le membre r11b.
  - Lot 3 : 9 `@addr` neuves (`ETD_DriverInit`, `dl_receive_frames`, nouveau `tcp.c` 3, `tcp_disp.c` 4).
  - Intégration : 5 étiquettes sur des débuts neufs (`dl_get_stats`, `syExtChkModemCountry`,
    `syExtChkModemSpeed`, `syDds_8C3FFF36`, `syDds_8C3FFF42`), déjà justes en octets.
- **`sdk_equiv` : 51 → 16**. Les fonctions prouvées en C en sortent ; `.equiv` régénérés. La contre-épreuve
  `mwlSfdSleepDecSvr` est retirée : elle est prouvée en C.
- **Symboles** (lot 4 et intégration) : `proof_starts` lit `sdksrc/`. Sept débuts de fonction ajoutés
  (20 087 fonctions). `globals.csv` : +29, −1, 6 renommées vers les noms du kit ; `mwply_sfd_work_sizes`
  tranchée en dix globales (P8.3180). Les `@sym` des preuves suivent les nouveaux noms.
- **Comptes** : 20 087 fonctions (20 080 avant). Jeu **13 886** (98,84 %), 1 174 unités, inchangé. SHC
  **1 157/1 188** (92,50 %). `sdk_matched` **4 756/4 924** (96,76 % ; sept débuts neufs dans `sdk_text`).
  `sdk_equiv` **16** (0,27 %). `sdk_src` **125** (1,45 % des octets). `handwritten_asm` 2.
- **Contrôles** : 1 427 fichiers de preuve, 0 échec ; 0 contradiction ; point fixe dès la passe 1 ; aucun
  type de retour changé. `tools/phase_passes.sh` rend désormais le code de la dernière passe : une première
  série avait rc=1 (note de globale sans valeur de dump) sans que le script le signale.
- **Patterns de docs/45** : P9.1680 à P9.1692, P9.1700 à P9.1705, P9.1720 à P9.1725, P9.1730 à P9.1736,
  P8.3180.

## Par lot

| Lot | Document | Champ | Résultat | Patterns |
|---|---|---|---|---|
| 1 | [240-lot1](240-sdksrc-2-lot1.md) | Sofdec (`mwsfd`, `mwsfdsub`) | 68 identiques dans `mwsfd.c` ; 25 sorties de `sdk_equiv` | P9.1680 à P9.1692 |
| 2 | [240-lot2](240-sdksrc-2-lot2.md) | Shinobi | 9 ; 15 `near` mesurées | P9.1700 à P9.1705 |
| 3 | [240-lot3](240-sdksrc-2-lot3.md) | `dl_*`, TCP | 9 `@addr` neuves | P9.1720 à P9.1736 |
| 4 | [240-lot4](240-sdksrc-2-lot4.md) | symboles, bornes | 6 débuts, +28 globales | P8.3180 |

## Leçons

- **Écrire l'objet entier** rend le plus : la taille exacte de chaque fonction place les `bsr` et les pools
  des voisines. `mwsfd` : de 7 à 68 d'un coup.
- **Une `near` à la bonne taille libère ses voisines**, même si ses propres octets restent faux
  (`gdFsGetStatG` → `gdFsReadWG` ; `dl_receive_frame` → `dl_receive_frames`).
- **Options par objet** : `-macsave=0` (Sofdec, gdfs, `tcp.c`) et `-size` (Sofdec) se lisent sur l'image.
- **Tableau ou mots distincts** : SHC atteint un tableau par une seule base ; une entrée de pool par mot
  voisin désigne des variables distinctes (P8.3180).

## Décisions du coordinateur

- `volatile` admis sur les variables d'interruption : `dl_rx_frame_state` (remise sous interruption),
  `now_work`, `f_svr`, `gdchn_wait` (lues par le rappel de vsync `gdfs_server_handler`).
- `G2_STAT` écrit sans `volatile` (`st = G2_STAT; G2_STAT = st | M;`) : forme ordinaire. `volatile` est
  permis sur un registre matériel, pas obligé ; la forme de l'image est sans.
- `syDdsSetAppDir` : `volatile int i` reste refusée (`near` 6).
- `memset` aux arguments inversés de `mwPlyCreateSofdec` : gardé, signalé (bogue de l'image).
- `mwPlySfdDestroy` rend `void` ; `d` non signée dans `mwl_DebugDispCb` (compteur qui reboucle).
- Artifices signalés : `long rsv[2]` jamais lu (`mwSfdStartMem`, `mwSfdStartSj`) ; `if (tp->t_timer[0]) ;`
  dans `tcp_update_rto` (macro vidée). Lectures mortes admises avec commentaire.
- `gdFsGetStatG` : l'ordre des écritures inverse de l'image donne la taille juste. Ce n'est pas un artifice ;
  la fonction reste `near`.
- Débuts ajoutés à l'intégration : 8C34F458 `mwPlyGetNumDropFrm` (le lot 4 ne l'avait pas). Globale
  `mwsfd_alphplt` (8C532ECC). `mwl_dfno_skip_cnt` (8C40B634) n'est pas versée : elle tombe dans
  `mwl_chk_dfno_state[3]`.
- Objets en `@unit-partial`, comme en phase 135.

## Restes et pistes

- **Sofdec** : `mwPlySetMat`, `mwPlyCreateSofdec` (taille juste, registres), `mwPlySetAlphTbl` (taille
  juste), tête de `mwsfdsub` (`bps / 8` gardé en r14).
- **gdfs** : `gdfs_mount_disc` (794 octets au lieu de 818) décale tout ; `gdFsGetStatG` 180.
- **`sg_exck`, `syG2`** : registres seulement (P9.1662). `syG2Write` 45.
- **Réseau** : `dl_receive_frame` (second nom de `dl_ctrl` refusé), `TCP_Rawsend` (taille juste).
- **Noms de travail de gdfs** (au moins 11) à verser dans `globals.csv` ; `gdfs_dds` est une structure.
- **Signature** de `mwPlyGetDispZ` : rend un flottant (fr0), l'analyse dit `void`.
