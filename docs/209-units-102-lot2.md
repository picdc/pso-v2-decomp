# 209 : unités 102, lot 2 (phase 105)

Le lot compte 113 fonctions du jeu sans preuve, soit 51 810 octets.

| État | Fonctions | Octets |
|---|---:|---:|
| Prouvées à l'octet (`@addr`) | 69 | 34 988 |
| Proches (`near`) | 41 | 16 540 |
| Non abordées | 3 | 282 |

Écrire à neuf une fonction jamais tentée a été le plus rentable. Beaucoup sont exactes en un à cinq essais.
Les fonctions déjà proches résistent davantage.

## 1. Fonctions prouvées

| Fichier | Adresses | Octets | Forme | Pattern |
|---|---|---:|---|---|
| `TWindowMenu` | 8C157B48, 8C1575F4 | 166 | entier dans une locale ; défilement en deux affectations composées | P8.2224, P8.2225 |
| `TWindowChoiceSetting` | 8C260590 | 108 | même défilement | P8.2225 |
| `TPlyOnCountOver` | 8C03C350, 8C03BF1C | 190 | `r3ide` ; champs en `short` signé | - |
| `PSOV2Encryption` | 8C0382E8, 8C038364 | 216 | `size /= 256` | P8.2220 |
| `str_TToolRandom` | 8C1900FC, 8C1901C0, 8C190350 | 858 | `row *= t->n`, `b *= n` | P8.2221 |
| `TTecCtrl` | 8C0AECD4, 8C0AF9C4 | 3274 | accesseur `get_techs()` ; agrégats locaux par `case` | P8.2222, P8.2239 |
| `TItem` | 8C0735E4, 8C073B98, 8C073F88, 8C0740BC, 8C075220, 8C075310 | 1340 | indice dans une locale ; littéral `UL` ; taille en mots ; `out != 0` | P8.2223, P8.2224 |
| `TLockOnCursor` | 8C0D8FA4, 8C0D91E8, 8C0D98CC, 8C0DA538 | 1608 | constructeurs inline des membres ; destructeur vide de la base du membre ; pointeur d'élément | P8.2230, P8.2233, P8.2234 |
| `TFogEditor` | 8C116FBC, 8C1181FC | 1048 | incrément par `unsigned long *` ; ordre des déclarations | P8.2238, P8.2228 |
| `TObjGrass` | 8C04DDAC | 230 | champs lus, puis élevés au carré | P8.2224 |
| `TWindowSubCustomEquip` | 8C197BA8, 8C198244, 8C198330 | 980 | accesseur `get_type()` ; compteur en `signed char` | P8.2227 |
| `str_TItemCondition` | 8C192AC0 | 252 | globale relue | P8.2227 |
| `TBoss2DeRolLe` | 8C143A54, 8C144FA8, 8C145068, 8C1452E0, 8C145718 | 2690 | `short id` ; paramètre réaffecté ; compteur par boucle ; couleur par `\|=` | P8.2228, P8.2229, P8.2231, P8.2232 |
| `TObjEnemy_8C0F7EA4` | 8C0F7CF0 | 422 | couleur par `\|=` | P8.2231 |
| `TAdTitle` | 8C199DB8, 8C199F98 | 586 | flottants en tête du prototype ; quad 3 calculé depuis le quad 2, comme l'image | - |
| `TAdDialing` | 8C0EAA9C, 8C0EB8FC | 686 | même calcul ; `a = id; a += n - m` | P8.2229 |
| `TItemWeapon` | 8C076948, 8C076A54, 8C076E50, 8C077880 | 2202 | aide `hit_power` ; `l = h` ; locales en tête | - |
| `subcommand_handlers_8C1853C4` | 8C1853C4, 8C185740 | 536 | méthode `clear()` ; `id &= 0xC000; return id == 0` | P8.2226 |
| `vt8C283468` | 8C1E73E4, 8C1E764C | 592 | `char` vers `long`, puis `& 0xFF` | P8.2232 |
| `TOHealGeneral` | 8C1A08B4 | 212 | `id != (none = 0xFFFF)` | - |
| `TEffStarLight2D` | 8C251500 | 358 | locales déclarées entre les écritures | - |
| `TWindowStatus` | 8C0E30D0 | 280 | `dz` calculé en premier | - |
| `TItemWpnDoubleCanon` | 8C247790 | 650 | formes de `spawn_attacker_at_target` ; `count()` à deux `return` | - |
| `motion_point_table_get_frame (nouveau)` | 8C119558 | 76 | indice `n`, puis pointeur `p` | P8.2230 |
| `particle_types_init (nouveau)` | 8C04086C | 142 | ordre `u, w, v` | P8.2228 |
| `game_mode_offline_init (nouveau)` | 8C0E7AB4 | 292 | second argument oublié | P8.2236 |
| `TCMCharacter` | 8C09BFB8, 8C09C2F8 | 1210 | voisins lus avant le test ; `fcmp/eq` mort | P8.2224, P8.2235 |
| `darkfalz` | 8C1B37EC, 8C1B3A04 | 680 | ordre des déclarations | P8.2228 |
| `TPlyItem` | 8C16B9B4 | 594 | premier essai | - |
| `TPhotonLine` | 8C169254 | 672 | tableaux locaux à constructeur inline | P8.2233 |
| `TWindowKeyBoardHard` | 8C1E0A30 | 1050 | `k = table[k]` ; bascule d'un bit | P8.2229, P8.2239 |
| `TBoss3VoloptCore` | 8C138A4C, 8C138F2C | 2536 | poids cumulés ; `return !(flags & X)` | P8.2226, P8.2237 |
| `TObjEneDubchik` | 8C0CF0A8, 8C0CF9A8 | 2036 | distances dans des locales | P8.2224 |
| `TObjEneDf2Bringer` | 8C0F601C, 8C0F6A24 | 2128 | pointeurs locaux vers les compteurs | P8.2230 |
| `TWindowDD_WS_Word` | 8C216920 | 812 | `(v++)->y = a;` | P8.2237 |
| `TObjAction_8C043774` | 8C047E80 | 3276 | aides de `receive_player_attack` ; test d'intervalle non signé ; quatre essais | P8.2226 |

Dix-neuf fichiers passent de partiel à complet (`@unit`). Les trois fichiers nouveaux et `darkfalz` le sont aussi.

## 2. Fonctions proches

L'écart est en octets, pool compris. Les formes essayées sont dans la note `near` de chaque fonction.

| Adresse | Nom | Taille | Écart | Remarque |
|---|---|---:|---:|---|
| 8C0AF604 | `player_collect_technique_targets` | 674 | 39 | permute.py : 34. Registres et copie du lanceur |
| 8C01E920 | `TObjPlayer_ctor` | 1028 | 28 | taille exacte, environ 45 formes. Ordonnancement entre les rangements |
| 8C01EF50 | `TObjPlayer_ctor2` | 950 | 28 | taille exacte, même début |
| 8C01F4F0 | `TObjPlayer_ctor3` | 872 | 28 | taille exacte, 13 formes |
| 8C0DA074 | `LockOn_update_palette_entries` | 234 | 2 | `exts.w r8,r5` contre `mov r8,r5` |
| 8C168D64 | `TPhotonLine_apply_blast_to_targets` | 1082 | 332 | taille exacte, 58 formes ; permute.py : 76. Deux tests morts |
| 8C169FA0 | `item_list_collect_equipped_recursive` | 328 | 4 | r10/r11 permutés |
| 8C16B320 | `TPlyItem_build_sort_array` | 606 | 31 | taille exacte ; permute.py sans gain |
| 8C196CA4 | `TObjCMSprCharSelBG_draw_polygon_8C196CA4` | 1324 | 1 006 | 69 instructions, environ 33 formes |
| 8C19804C | `TWindowSubCustomEquip_place_part_triplet` | 238 | 8 | taille exacte, registres |
| 8C04CA48 | `TObjGrass_ctor` | 636 | 22 | taille exacte, environ 15 formes ; permute.py sans gain |
| 8C0371E0 | `TObjEneShark_ctor` | 768 | 72 | taille exacte, 8 formes |
| 8C0E614C | `TObjEneDimedian_ctor` | 764 | 606 | une instruction de plus, même cause que 8C0371E0 |
| 8C185814 | `sub6x3B_handler` | 100 | 8 | taille exacte, registres |
| 8C111378 | `npc_player_send_attack_combo_step` | 618 | 81 | taille exacte, ordre dans `target_list_set` |
| 8C23AF30 | `vmu_drive_select_move_cursor_8C23AF30` | 496 | 218 | 14 instructions, registres du mode 1 |
| 8C1188F0 | `LoadPvmFileTls` | 494 | 12 | taille exacte, registres |
| 8C21BE48 | `TObjDFHorming_ctor` | 492 | 367 | taille exacte, `nop` dans le délai de l'appel à `njSqrt` |
| 8C118EF0 | `TAttackTrace_Polygon_run_task` | 254 | 65 | pas -32 sorti trop tôt de la boucle |
| 8C119140 | `TAttackTrace_Texture_run_task` | 208 | 8 | permute.py sans gain |
| 8C1C13E0 | `TObjCityAirCar_Ctrl_run_task` | 450 | 6 | r en fr15 au lieu de fr2 ; permute.py interrompu |
| 8C05F2A0 | `TObjEneRe2Flower_EffSmoke_run_task` | 438 | 102 | taille exacte ; permute.py interrompu |
| 8C13DF34 | `TOMineIcon01_ctor` | 418 | 51 | taille exacte, fichier nouveau |
| 8C13E7D0 | `TOMineIcon04_ctor` | 418 | 51 | taille exacte ; permute.py sans gain |
| 8C157EA8 | `TObjMapWarpAncient_create` | 184 | 132 | premier déplacement chargé trop tôt |
| 8C157FA8 | `TObjGoalWarpAncient_ctor` | 226 | 205 | même écart |
| 8C1AF994 | `TODoorVoShip_ctor` | 390 | 337 | même écart ; 5 formes |
| 8C192F3C | `floor_item_send_destroy_oldest_6x63` | 136 | 5 | r11/r13 ; permute.py sans gain |
| 8C157674 | `TWindowMenu_skip_disabled_items` | 126 | 126 | r11 sauvé en trop, environ 25 formes |
| 8C1579C0 | `TWindowMenu_disable_item` | 32 | 21 | taille exacte, environ 25 formes |
| 8C120550 | `TObjNpcBase_ctor` | 308 | 12 | taille exacte, registres |
| 8C22F498 | `mp_add` | 152 | 45 | SHC, taille exacte |
| 8C22F530 | `mp_add_word` | 86 | 4 octets de moins | SHC, 82 octets contre 86, environ 130 formes |
| 8C079460 | `TObjEneDarkGunner_load_assets` | 196 | 6 | r1/r3 ; permute.py sans gain |
| 8C08B4C4 | `TMovie_render_shadows` | 172 | 163 | ordre des calculs à relire |
| 8C07E128 | `mag_cast_support_technique` | 170 | 57 | 6 instructions, environ 22 formes |
| 8C17A2FC | `TItemWpnHand_on_attack` | 140 | 143 | une instruction d'écart |
| 8C193D60 | `item_texture_reader_start` | 118 | 5 | permute.py sans gain |
| 8C09EE10 | `apply_set_flags_snapshot` | 96 | 7 | permute.py sans gain |
| 8C24AFB0 | `TItemShootRocketPunch_ctor` | 80 | 5 | r1/r3 |
| 8C23FCA0 | `strnchr` | 38 | 0 (pool) | SHC, `near` antérieure dans `shc/ntinf_inf.c` |

## 3. Fonctions non abordées

- **8C078B28 `prs_decompress`** : `rotcl` sur le bit de contrôle. Aucune source C ne le rend. C'est de
  l'assembleur écrit à la main.
- **8C010000 `program_entry_start`** : entrée du programme, en assembleur.
- **8C04A718 (TObjAction)** : fragment déjà compris dans `receive_player_attack` 8C048F80.

## 4. Impasses communes

- **Premier déplacement de champ chargé trop tôt** : 8C157EA8, 8C157FA8, 8C1AF994. Un accesseur, une
  locale et une affectation en chaîne ne changent rien ou raccourcissent le code.
- **Littéraux 0x356 à 0x35A des constructeurs d'ennemis** : 8C04CA48, 8C0371E0, 8C0E614C. L'ordre de
  chargement diffère. Une seule forme résoudrait sans doute les trois.
- **Début des constructeurs de TObjPlayer** : 8C01E920, 8C01EF50, 8C01F4F0. Même écart de 28 octets.
- **Deux registres permutés** : 8C169FA0, 8C192F3C, 8C193D60, 8C079460, 8C24AFB0. `permute.py` n'a rien
  donné sur 8C192F3C, 8C193D60 et 8C079460.

## 5. Écarts aux consignes

- **Limite de 50 variantes dépassée** sur 8C22F530 (environ 130) et 8C168D64 (58).
- **`permute.py` interrompu** sur 8C1C13E0 et 8C05F2A0. La recherche n'a pas été relancée.

## 6. Points à vérifier

- `proofs.csv` : 69 lignes à générer. `translation-units.csv` est à régénérer pour les unités complètes.
- **8C22F498 et 8C22F530** sont du code SHC. Elles sont dans `tests/mwshc/shc/dricas_bn_add.c`, et plus
  dans `offline_quest.cpp`.
- **Passage en `r3ide`** de plusieurs fichiers. Leurs autres fonctions restent prouvées.
- **P8.596** est marqué « observé ». P8.2234 en donne la forme. La ligne existante n'a pas été modifiée.
- **8C047E80** : l'image teste `entity_id <= 0x1000 && entity_id > 0x4000`, toujours faux. La source garde
  ce test. Ce n'est pas une erreur de transcription.
- **8C199F98 et 8C0EAA9C** : le troisième quad est calculé depuis le deuxième. L'image le fait aussi.
- Les noms de membres des classes ajoutées (`TObjPlayerBase`, `LockOnPalBase`) sont des hypothèses.

## 7. Contrôles et auto-contrôle (graine 2026)

- `tools/run_proofs.sh` (worktree) : 1 369 fichiers, 0 échec, 0 erreur ; 14 501 fonctions recompilées à
  l'octet ; 30 contre-épreuves en échec attendu.
- `check_proofs_symbols.py -v` : 14 431 fonctions prouvées, 0 contradiction.
- Tirage : 20 adresses parmi les 113 du brief triées (`random.seed(2026)`, `random.sample`). Chaque étiquette
  est comparée à l'écart recompilé.
  - `@addr`, 0 octet d'écart : 8C0735E4, 8C145068, 8C1452E0, 8C1900FC, 8C04DDAC, 8C1853C4, 8C1E0A30,
    8C157B48, 8C199DB8, 8C1B3A04, 8C143A54.
  - `near`, écart conforme : 8C0DA074 (2), 8C24AFB0 (5), 8C08B4C4 (163), 8C16B320 (31), 8C157EA8 (132),
    8C1188F0 (12), 8C168D64 (332), 8C23AF30 (218), 8C1C13E0 (6).
  - **20/20 conformes.**
