# 111 — Globales, quatrième passe : variables du SDK par relocation, globales du jeu (phase 25, US3)

_2026-10-20. Tâche T004 de `specs/024-units-x2-globals-fields/tasks.md` (SC-002). Suite de
[13](13-globals.md), [27](27-globals.md) et [35](35-globals-2.md) : formats, méthode et contrôles
restent valables. Règle des dumps patchés : [84](84-newserv-patched-dumps.md),
[85](85-dumps-audit.md)._

## Résultat

| Mesure | Avant | Après |
|---|---|---|
| globales de `symbols/globals.csv` | 449 | **1 706** (+1 257) |
| — dont `sdk-reloc` (nouvelle provenance) | 0 | 1 214 |
| — dont `analysis` (jeu) | 354 | 397 (+43) |
| confiance des nouvelles | — | 1 257 `probable`, 0 `speculative` |
| jetons `DAT_8c…` de l'export | 45 248 (9 516 adresses) | **27 598** (7 838 adresses) |
| accès `DAT_` couverts | — | **39,0 %** (17 650 jetons) |
| `check_globals.py` | OK | **OK** (0 erreur) |
| `ApplyGlobals.java` | — | 1 706 appliquées, 0 ignorée, 0 échec |
| `ExportDecomp` (copie `build/ghidra-p25-3`) | 0 échec | **0 échec** (20 009 fonctions) |
| échantillon (graine 2026) | — | **20/20** |
| `check_proofs_symbols.py` | 0 contradiction | 0 contradiction |

SC-002 (≥ 500 nouvelles, ≥ 35 % des accès, contrôle vert, échantillon ≥ 18/20) : **atteint**.

Mesure de couverture : jetons `\bDAT_8c[0-9a-f]{6}` de `build/decomp/*.c` (référence de fin de
phase 24) contre l'export complet de la copie Ghidra après `ApplyGlobals.java`
(`build/p25-us3/decomp-final`, script `build/p25-us3/count.py`). Le chiffre de la spec (45 291)
compte aussi les commentaires ; l'écart est de 0,1 %.

## 1. Distribution des `DAT_` au départ

`build/p25-us3/zones.py build/decomp` (jetons hors `PTR_`/`_DAT_`) :

| Zone | Adresses | Accès | ≥ 5 fonctions | ≥ 20 accès | Après |
|---|---|---|---|---|---|
| système (< 8C010000) | 13 | 132 | 2 | 1 | 132 |
| texte, vtables du jeu | 9 | 31 | 3 | 0 | 31 |
| `.data` du jeu et des îlots (8C28FB30–8C34D000) | 4 061 | 6 238 | 69 | 15 | 6 084 |
| zone SDK, texte et données (8C34D000–8C418C84) | 540 | 2 334 | 41 | 14 | 858 |
| `.bss` du jeu et des îlots (8C419060–8C532A00) | 2 469 | 15 318 | 449 | 125 | 13 400 |
| `.bss` du SDK (8C532A00–8C5DDC20) | 2 418 | 21 178 | 470 | 188 | 7 076 |
| hors image | 6 | 17 | 1 | 0 | 17 |

- La frontière 8C532A00 vient des relocations : la première variable d'une bibliothèque de la zone
  SDK est `mwg_vcnt` (sofdec, 8C532A6C). Avant, le `.bss` du jeu, avec les îlots PPP/TCP.
- 4 785 adresses n'ont qu'un accès ; 27 en ont au moins 100.
- Écrivains (affectation `DAT_x = …` dans l'export) : 4 407 adresses sans écrivain visible,
  3 631 avec un seul, 1 870 avec plusieurs.
- **Les plus citées sont du SDK** : `DAT_8c5d6338` (841) = `rcdpi` du modem, `DAT_8c58d978`
  (663, statique Ninja sans symbole), `DAT_8c5dca14` = `pwork0`, `DAT_8c579bd4` = `_mp`,
  `DAT_8c58d168` = `_nj_motion_data_info_`. Le gain principal est donc là.

## 2. Méthode SDK : relocations des fonctions placées à l'octet

`symbols/sdk-matches.csv` place 4 470 fonctions du SDK à l'octet (relocations masquées). Les
bibliothèques ELF sont hors dépôt (`../misc/katana-sdk-r10.1`, `-r11b`, `-2.00j`, accord existant).
Leur pipeline ne les lit pas : seul le CSV versionné compte. La reconstruction reste identique
sans `../misc`.

1. **Relocations** (`build/p25-us3/relocs.py`) : pour chaque fonction placée, chaque
   `R_SH_DIR32` de sa plage. Le mot du pool, dans l'image, vaut `symbole + addend`. L'addend des
   objets Metrowerks est rangé **dans le mot relogé** ; le `r_addend` vaut 0 (docs/45 **P1.21**).
   14 237 relocations, 4 967 adresses. Sortie : `build/p25-us3/reloc-vars.csv`.
2. **Contre-épreuve** : les 24 globales `sdk-island`/`sdk-signature` déjà nommées sont retrouvées
   à la même adresse et sous le même nom, **0 désaccord** (4 autres viennent seulement de la
   méthode sémantique des îlots).
3. **Disposition des sections** (`sdkvars.py`, `expand.py`) : chaque cible nommée vote pour la base
   de sa section dans l'objet qui la définit (`base = adresse − décalage`). 829 groupes cohérents,
   6 incohérents (versions différentes : `adx_inis`, `mdmDDAL_`, `mwsfd`, `adx_fini`) ; 7 groupes
   se chevauchent. Les autres symboles d'un groupe cohérent sont placés par leur décalage. Les
   groupes incohérents ou chevauchants ne gardent que leurs cibles directes.
4. **Îlots SHC** (ppp, tcp, dns, mdmapi…) : builds plus récents que R10.1 (P1.11). Pas
   d'extension par disposition ; seulement les cibles directes ; étendue limitée aux accès vus.
   Le premier essai étendait `tcp_his_ip_addr` sur 191 octets (adresse impaire, 32 accès
   `._147_4_`) : faux, corrigé.
5. **Nom** : le symbole C (un `_` de moins), comme les lignes `sdk-island`. Noms rejetés :
   homonymes d'une fonction (1 197, ce sont des fonctions), d'une globale existante.
6. **Type** (`build_rows.py`, `choose_type`), d'après le code de l'image :
   - `profile.py` relève, pour chaque chargement `mov.l @(disp,pc)` d'une adresse de données, le
     premier accès par ce registre (`mov.b/w/l`, `@(disp,Rn)`, `fmov.s`) ; arrêt si le registre est
     réécrit ;
   - un seul accès au début, une seule largeur : scalaire `u8/u16/u32`, `f32` si `fmov` ;
   - accès réguliers à plusieurs décalages : tableau de cette largeur ;
   - types publics Ninja (`ninjaval.h`) : `_nj_view_matrix_`, `_nj_camera_matrix_`,
     `_nj_unit_matrix_` en `f32[16]`, `_nj_screen_` en `f32[5]`, `_nj_2d_clip_` en `f32[4]` ;
   - données constantes (identiques à la baserom dans les 23 dumps) : tableau de pointeurs si tous
     les mots non nuls sont en RAM (`sjuni_vtbl` : les 9 fonctions `SJUNI_*`), chaîne `char[n]`,
     flottants ;
   - `.data` variable : premier élément seulement (contrôle de constance de `check_globals.py`) ;
   - bloc sans accès par littéral : `u32[n]` si aligné. Les `u8[n]` coupaient les copies de mots
     en octets dans Ghidra (`buVmsCmd[0x10] = buVmsCmd[0x14]` ×4) ; `u32[n]` donne
     `buVmsCmd[4] = buVmsCmd[5]`.
7. **Exclusions** : adresse dans une fonction (552), aucune lecture (261), îlot sans largeur (110)
   ou hors ancre (20), instructions dans la plage (`pdVmsLcdBltAsm*`, 4, refus d'`ApplyGlobals`),
   tableau variable en `.data` (3), déjà nommée (28). Liste : `build/p25-us3/skipped-sdk.txt`.

Résultat : 1 214 globales `sdk-reloc`, toutes `probable`. 1 186 sont cibles directes d'une
relocation ; 28 sont placées par la disposition d'une section dont au moins deux cibles concordent.
Par bibliothèque : modem 516, ninja 228, sofdec 132, shinobi 115, cri_adxs 57, sg_mw 55,
tcp 32, sg_sd 25, libc (sh4nlfzn) 18, ppp 18, strt2 12, mdmapi 6. Par zone : 880 dans le `.bss`
du SDK, 285 dans la zone SDK (données et constantes), 29 dans le `.data` du jeu, 20 dans le `.bss`
du jeu (îlots).

**Pourquoi `probable` et pas `certain`** : la constitution demande deux indices indépendants (code
et valeur). Ici le code seul (octets identiques + relocation) fonde le nom ; la valeur du dump est
seulement compatible.

## 3. Globales du jeu (43, `analysis`, `probable`)

Prises parmi les plus citées, chacune par un écrivain et des lecteurs nommés (note du CSV) :

| Famille | Globales |
|---|---|
| sauvegardes VMU | `guild_card_file` (0x3314 octets : langue +0x3207, drapeaux d'événement +0x3214), `char_file_image` (0x16FC), `save_file_crypt` (`u32[58]`, état `PSOV2Encryption` de 0xE8 octets jusqu'à 8C4EC5E0), `save_crypt_key`, `save_crypt_key_copy`, `vmu_file_task_state`, `vmu_file_drive`, `guild_card_file_drive`, `char_file_vmu_buffer`, `guild_card_vmu_buffer`, `vmu_save_prompt_window` |
| quêtes | `quest_data`, `quest_data_slot1` (`TQuestData *`, rangées par les ctor selon `quest_slot`), `quest_random_enemies`, `quest_random_enemy_count` |
| caméra, lumières | `camera_flags`, `camera_mode`, `camera_ctrl_count`, `camera_view_matrix`, `light_specular`, `light_intensity`, `light_ambient` |
| objets uniques | `attack_probe` (`TObjEneDD_Damage *`), `dark_falz_type1` (`TBoss4Type1 *`), `TRaderMapCore_rel`, `TODoorAncient08_texlists`, `set_event_files` (`void *[18]`) |
| textes | `text_buffer` (`u8[256]`), `text_buffer_cursor`, `text_tag_out`, `shop_text_parser_out`, `font_palette` |
| divers | `boss2_tunnel_flags`, `item_list_counter`, `vmu_select_drive`, `quest_vmu_select_drive`, `com_card_window_flags`, `dhc_state`, `motion_player_current`, `title_menu_cursor`, `vm_player_state`, `lobby_disconnect_timer`, `object_tree_eval_cursor` |

Correction d'une impasse de [35] : 8C4EC020 (« TObject parent des fils de quête ») est
`quest_data`, le `TQuestData` de la quête principale. 8C4EC4E8/4EC (« fichiers VMU, champs
+0x3204… ») sont le fichier de cartes de guilde et l'image du fichier de personnage.

## 4. Contrôles

`tools/check_globals.py` (modifié, voir §6) :

```
[2] globals.csv: 1706 globales (certain 52, probable 1654, speculative 0), 0 erreurs de format
[3] 0 globales incoherentes
[3b] relations entre globales: 2459 verifications, 0 erreurs
[4] valeurs citees dans les notes: 2064 (1704 d'un dump vierge), 0 fausses
[7] 1706 globales: independant 1700, vierge 6, patche 0
[6] largeur des acces aux 1063 globales scalaires: 7160 acces, 0 globales en desaccord
check_globals: OK (0 erreurs)
```

Aucune nouvelle globale ne tient par un dump : toutes citent du code (`[7]` : indépendantes). Les
valeurs citées viennent de `pso-ram.bin` (vierge), plus un exemple non nul d'un autre dump.

Pipeline (`build/p25-us3/apply.sh`, copie vierge de `build/ghidra` restaurée à chaque essai) :
`ApplyGlobals: types: 1257 crees, 449 deja en place; 1706 appliques, 0 ignores` ;
`ExportDecomp: 20009 decompiled, 0 failed`. Motifs de lecture dans l'export : sous-accès
`x._N_M_` 1 694 → 1 731, `CONCAT` 1 456 → 1 456, `(int)&` 388 → 394.

## 5. Auto-contrôle : 20 globales tirées au hasard (graine 2026)

`random.Random(2026).sample` des 1 257 nouvelles lignes triées par adresse (`build/p25-us3/verify.py`).
Pour chacune : le mot du pool de la fonction citée vaut bien l'adresse, puis la largeur d'accès
ou le contenu est relu.

| Globale | Relecture | OK |
|---|---|---|
| 8C291360 `_ctype` `u8[256]` | littéral dans `_fmtin`, `_fmtout`, `strtol`, `SFH_AnlyNumElemPrv` ; usage `_ctype[c] & 7` | oui |
| 8C40BF9C `lsc_init_cnt` | `LSC_Finish` : `mov.l @r4,r2 ; add #-1` (compteur u32) | oui |
| 8C40C1D0 `sjuni_vtbl` `void *[12]` | littéral dans `SJUNI_Reset` ; mots 3..11 = `SJUNI_Destroy`…`SJUNI_EntryErrFunc` | oui |
| 8C40C8E8 `pdgKbdHandlerNo` | littéral dans `pdKbdExit`, `pdKbdGetData` ; mot | oui |
| 8C40CB18 `gkmCopyTransToPunchthrough` | `kmiCreateRegionArray` : `mov.l @r1,r2 ; tst` | oui |
| 8C40CBA8 `_nj_SVQCodeBookSize` `u32[7]` | `njCalcTextureSize(2)` : `mov.l @(r0,r14)` indexé | oui |
| 8C55FCA4 `mpvvlc_mbai_b_1` | littéral dans `mpvdec_DecBpicMb` et `mpvvlc_SetDflPtr` (pool après le code) | oui |
| 8C560B0C `sfadxt_a_sample` | littéral dans `sfadxt_ExcludeHdr` ; écriture mot | oui |
| 8C58C91C `_nj_start_vertex_tp` (`ninjaval.h` : `Uint32`) | `njFlipFrameBuffer` : `mov.l r3,@r0` | oui |
| 8C58D558 `_nj_palette_bpp_` | littéral dans `njGetPaletteMode`, `njLoadPaletteFile` ; 0x10 dans les dumps | oui |
| 8C5D54D9 `last_response` `u8` | littéral dans `_cmd_GET_STATUS__Fv`, `_cmd_SND_BRK__Fv` | oui |
| 8C5D58A2 `ret_cntr` `u8` | littéral dans `_line_monitor__Fv` | oui |
| 8C5D6439 `speed_bak` `u8` | littéral dans `_led_control__Fv`, `_update_PC_rx_cnt__Fv` | oui |
| 8C5D645A `MESS_CNT` `u16` | `_init_com_memory__Fv` : `mov.w r4,@r2` | oui |
| 8C5D6C6C `tx_dce_buffer_wptr` | 4 fonctions ; valeur 8C5D319F (pointeur dans le tampon) | oui |
| 8C5DCC24 `rm_frame_length` `u16` | `_clear_EC_ram__Fv`, `_decode_command__Fv` : `mov.w` | oui |
| 8C5DCC44 `timer_t401_run` `u8` | `_clear_EC_ram__Fv` : `mov.b r4,@r3` | oui |
| 8C5DCC65 `no_connect_possible` `u8` | littéral dans `_divide_t401__Fv`, `_ui__Fv` | oui |
| 8C5DCC97 `lapm_established` `u8` | littéral dans `_tx_flow_control__Fv` et dans le pool partagé de `_divide_t401__Fv` (8C3F7BE0) | oui |
| 8C5DCD09 `MD_IER_SHADDOW` `u8` | `_com_memory_interrupt__Fv` : `mov.b r3,@r13` | oui |

**20/20.** L'échantillon ne contient aucune globale du jeu (43 sur 1 257). Elles ont été relues
une à une à la saisie (écrivain + lecteurs dans la note).

## 6. Changements d'outils

`tools/check_globals.py` :
- provenance **`sdk-reloc`** ajoutée à `PROVENANCES` et à `EXTERNAL_PROV` (source externe : objets
  ELF du SDK) ;
- contrôle `[6]` : le balayage s'arrête quand le registre de l'adresse est réécrit (`mov Rm,Rn`,
  `mov #i,Rn`, `mov.x @…,Rn`, chargement PC-relatif). Sans cela, `last_digit_timer` (adresse
  passée en argument, puis `mov r9,r4 ; add #7,r4 ; mov.b @r4,r0`) était comptée en largeur 1.
  Sur l'ancien CSV : 2 517 accès, 0 désaccord, comme avant.

`ApplyGlobals.java`, `rebuild.sh` : inchangés.

## 7. Impasses et points ouverts

- **Statiques du SDK sans symbole** : `DAT_8c58d978` (663 accès, Ninja), `njdrawpolygon2d_ BSG+4`
  (229), `njdrawline2d_ BSG+4` (149), `njdebug_ BSG+0x40` (132), `gdfs_ DSG+0` (172), `njquad_`,
  `fm_` : placées à l'octet, mais l'objet ne garde pas leur nom (P1.15). Nom de rôle possible par
  lecture, préfixé par le membre.
- **Types publics hors de portée** : `ApplyGlobals.java` et `check_globals.py` ne lisent pas
  `sdk.h`. `NjsMatrix`, `NjsCamera`, `NjsScreen` sont donc écrits `f32[16]`, `f32[5]`… La caméra
  du jeu (8C47F984, `NJS_CAMERA`) et `_nj_motion_camera_` restent sans type exact (mélange
  `Angle`/flottants). Ajouter `sdk.h` à `LOOKUP` (ApplyGlobals) et à `HEADERS` (check_globals)
  permettrait de les typer.
- **Blocs `u8[n]`** : 313 globales gardent `u8` (largeurs mixtes, registres du modem, tampons).
  Quelques sous-accès `x._N_M_` en plus (+37).
- **Disposition étendue sur une seule base** : 28 globales placées sans relocation directe, chacune
  dans une section dont au moins deux cibles concordent. Une statique non citée par une fonction
  placée peut se cacher dans un bloc ; les îlots sont exclus pour cette raison.
- **Jeu** : nombreuses globales encore anonymes (`.bss` du jeu : 13 400 accès restants) :
  8C527F40 et 8C2EE530 (gardes de mode, sens non établi), table 8C30ED28 des `TCameraCtrl *`
  (dans `.data`, remplie à l'exécution : le contrôle de constance interdit le tableau),
  8C4809C0 (structure de transition de zone), 8C4EC608/60C (blocs VMU, rôles non séparés),
  8C4F4204/4208 (IME japonais `ask_*`).
- `light_specular` repose sur l'ordre des arguments de `njSetLightIntensity` (absent des en-têtes
  R10.1 trouvés) ; les deux suivantes sont confirmées par `njCnkSetSimpleLightIntensity`.

## Fichiers

- `symbols/globals.csv` : +1 257 lignes.
- `tools/check_globals.py` : provenance `sdk-reloc`, arrêt du contrôle `[6]`.
- `docs/45-codegen-patterns.md` : **P1.21** (observé), une ligne d'index.
- Travail non versionné : `build/p25-us3/` (`relocs.py`, `sdkvars.py`, `expand.py`, `gen.py`,
  `profile.py`, `build_rows.py`, `mk.py` + `game.txt`, `apply.sh`, `count.py`, `zones.py`,
  `verify.py`, exports `decomp-*`).
