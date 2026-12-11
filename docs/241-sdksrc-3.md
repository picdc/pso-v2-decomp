# 241 — Phase 137 : derniers `near` de `sdk_text` en source C ; symboles

_Chantier de `specs/136-sdksrc-3/`. Quatre sous-agents Opus, un worktree chacun, fichiers disjoints.
Lot 1 : Sofdec ; lot 2 : gdfs ; lot 3 : pilote `dl_*` et TCP ; lot 4 : reste de Shinobi et symboles.
2026-12-11. Dernière phase sur `sdk_text`._

## Bilan

- **Cibles** : les 43 fonctions de `sdk_text` hors `sdk_matched` et `sdk_src`, toutes déjà en `near`.
  **12 passent** ; 31 restent, avec un écart mesuré et une cause nommée.
  - Lot 1 (Sofdec) : 6 sur 16. La tête de `mwsfdsub` compile à l'identique (`bps / 8` écrit à chaque usage,
    P9.1741) ; `mwPlySfdCreate` prend sa taille exacte et libère `mwPlySfdDestroy`. Écart des 16 : 850 → 264.
  - Lot 2 (gdfs) : 2 sur 9. `gdfs_mount_disc` a sa taille exacte (818 octets) : l'aval de l'objet se
    replace. `gdfs_server_handler` et `gdFsExecServerG` passent.
  - Lot 3 (réseau) : 4 sur 12. Le pool de `dl_receive_frame` tombe en C154 comme dans l'image :
    `dl_receive_reset` et `dl_transmit_complete` passent ; `dl_terminate`, `dl_release_type` par `goto`.
    Écart des 12 : 1 361 → 571 (`dl_self_test` 457 → 21).
  - Lot 4 (Shinobi) : 0 sur 6. Le membre SYSROF du kit R10.1 a la même fin que l'image pour
    `syG2DmaSetPrm` (P9.1800) : l'écart vient de la source ou d'un SHC absent.
- **`sdk_src` : 125 → 137**, **`sdk_equiv` : 16 → 12** (les fonctions prouvées en C en sortent).
- **Symboles** :
  - 11 globales de gdfs versées (disposition par les relocations du membre r11b, P8.3200) ; trois conflits
    tranchés (`gdfs_dds` est une structure ; `gdfs_da_play_args` était trois globales).
  - `mwl_chk_dfno_state` u32[3] tranchée en trois mots (`mwl_dfno_skip_cnt`, `mwl_sfd_init_mark`) :
    une entrée de pool par mot dans deux preuves identiques.
  - 8C3870E4 renommée `syExtChkConnect` (nom du kit, même place et mêmes codes de retour).
  - Signatures manuelles à retour flottant (`f32`, fr0) : `mwPlyGetDispZ`, `ADXAMP_GetFrmLen`,
    `ADXAMP_GetFrmPrd`, `wave_difftime` (P8.3201).
- **Comptes** : 20 087 fonctions ; `matched` 13 886 ; `units_complete` 1 174 ; `shc_matched` 1 157/1 188 (92,50 %) ;
  `sdk_matched` 4 756/4 924 (96,76 %) ; `sdk_equiv` 12 (0,24 %) ; `sdk_src` 137 (1,67 %) ; `handwritten_asm` 2.
- **Contrôles** : 1 427 preuves, 0 échec ; `sdk_equiv --check` OK ; 0 contradiction ; point fixe à la passe 2
  (md5 `04e224ff…`, rc=0 ; la passe 1 porte le renommage `syExtChkConnect`) ; types de retour : 4 changés,
  tous vers `f32` (signatures manuelles et `mwPlyGetDispZ`), aucun recul vers `void`.
- **Patterns de docs/45** : P9.1740 à P9.1751, P9.1760 à P9.1765, P9.1780 à P9.1785, P9.1800, P9.1801,
  P8.3200, P8.3201.

## Par lot

| Lot | Document | Champ | Résultat | Patterns |
|---|---|---|---|---|
| 1 | [241-lot1](241-sdksrc-3-lot1.md) | Sofdec | 6/16 ; écart 850 → 264 | P9.1740 à P9.1751 |
| 2 | [241-lot2](241-sdksrc-3-lot2.md) | gdfs | 2/9 ; `gdfs_mount_disc` à 818 octets | P9.1760 à P9.1765 |
| 3 | [241-lot3](241-sdksrc-3-lot3.md) | `dl_*`, TCP | 4/12 ; écart 1 361 → 571 | P9.1780 à P9.1785 |
| 4 | [241-lot4](241-sdksrc-3-lot4.md) | Shinobi, symboles | 0/6 ; 11 globales, signature | P9.1800, P9.1801, P8.3200, P8.3201 |

## Leçons

- **Taille d'abord** : une fonction remise à sa taille exacte replace pools et `bsr` de l'objet, même si
  ses propres octets restent faux (`gdfs_mount_disc`, `mwPlySfdCreate`, `dl_receive_frame`).
- **Le reste de pool compte** autant que la taille : des copies locales le déplacent (P9.1762).
- **`goto`** : une boucle écrite en `goto` n'est plus réduite en pointeur par SHC (P9.1781).
- **Registres r2/r3** : la cause dominante des restes ; aucun balayage n'en vient à bout.

## Décisions du coordinateur

- **Vue entière de `dl_ctrl`** dans `dl_receive_frame` (`unsigned long *pc = (unsigned long *)&dl_ctrl`) :
  admise comme artifice signalé (commentaire), à relire. Elle place le pool et fait passer deux voisines ;
  la fonction elle-même reste `near`.
- Boucles et sorties en `goto`, `register` sur un pointeur, copies locales (`dcf`, `p`, `buf`, `d`) : formes
  ordinaires, même sens.
- `gdFsGetStatG` : ordre inverse de deux écritures indépendantes, forme ordinaire (P9.1764).
- `mwPlySetMat` reste `near`, sans exception : aucune version de SHC ne donne le code de l'image depuis une
  source saine (P9.1750).
- `mwMngError` déclaré sans prototype dans `mwsfdsub.c` et variadique dans `mwsfd.c` : chacun suit l'image.
- Dépassement noté : `permute.py` environ 40 minutes sur `mwPlySfdCreate` (lot 1, plafond 30). Le dernier
  lancer sur `mwPlyCreateSofdec` finit sans gain (140).

## Restes et pistes

- **Sofdec** : `mwPlySetMat`, `mwPlySetFastHalfpel`, `mwPlySetAudioSw` (cadre de pile que SHC ne reproduit
  pas) entretiennent une cascade d'écarts de 1 à 4 octets ; `mwPlyCreateSofdec` (registres).
- **gdfs** : `gdfs_mount_disc` (trame 40 contre 32), `gdFsGetStatG`, registres de `gdFsOpen*`.
- **Réseau** : `dl_receive_frame` 143, `TCP_Rawsend` 240 (taille exacte), registres.
- **Shinobi** : six `near` de registres ; `syDdsSetAppDir` exige une relecture que seule `volatile` donne.
- **Outil** : `proof_signatures.py` ne lit pas les `.c` SHC ; les signatures prouvées par `sdksrc/` passent
  donc par `MANUAL_SIGNATURES`.
