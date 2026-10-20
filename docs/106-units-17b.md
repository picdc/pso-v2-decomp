# 106 — Unités recompilées, lot 17b (phase 24, US2 : 8C150000–8C28FFFF)

Phase 24, chantier US2 (spec `023-units-x2-signatures-fields-3`, critère SC-001). Ce lot couvre la
seconde moitié du jeu. Ce document garde la chronologie, les recettes et les impasses. La synthèse
des patterns est dans [45](45-codegen-patterns.md) :
- ajoutés : P7.29, P8.33 ;
- complétés : P3.9, P5.6, P6.14, P7.26, P8.10 ;
- §9 : six écarts nouveaux (aucun blocage ancien levé) ;
- index rapide : 2 lignes.

## 1. Bilan

| Mesure | Avant (fin de phase 23) | Après (US1 + US2, état du 20 octobre) | Part de l'US2 |
|---|---:|---:|---:|
| Fonctions recompilées à l'octet | 6 005 | 6 500 | **+362** |
| Octets du jeu recompilés (`coverage.py --no-append`) | 22,59 % | **25,28 %** | **+28 980 octets** (objectif ≥ 18 000) |
| Unités complètes nouvelles | — | 789 au total | **+23** (objectif ≥ 20) |
| Unités partielles nouvelles | — | — | 4 |

L'objectif commun SC-001 (≥ 24,5 %) est atteint. La mesure « après » inclut le travail de l'US1
en cours au moment de la mesure.

Lignes ajoutées dans `symbols/proofs.csv` : 362, une par fonction nouvelle.
- Chaque hypothèse suit la forme « unite … recompilee (phase 24, docs/106-units-17b.md, <build>) ;
  relocations verifiees par @sym ».
- Les lignes sont insérées à leur adresse. Aucune autre ligne n'est touchée.

Fichiers non touchés :
- `symbols/translation-units.csv` n'est pas régénéré.
- Aucun outil `tools/match_*.py` n'est modifié.
- Aucun téléchargement. La copie Ghidra `build/ghidra-p24-2` n'a pas servi.

Commandes de fin :

```text
tools/run_proofs.sh (mes 27 fichiers)    -> files: 27  as expected: 27  failed: 0
                                            recompiled 362
python3 tools/match_units.py --check     -> 0
python3 tools/coverage.py --no-append    -> matched 6500, matched_bytes_pct 25.28, units_complete 789
python3 tools/check_proofs_symbols.py -v -> 1 contradiction ouverte venant de ce lot (§7) :
                                            8C1F20BC, signatures.csv fausse
```

## 2. Méthode

1. Classement des unités de la plage par octets restants. Priorité aux unités non tentées
   (`untouched` ou une ou deux fonctions prouvées par les familles).
2. Source écrite d'après le désassemblage DC (`sh-elf-objdump` sur `build/baserom.bin`) et le C
   exporté (`build/decomp`).
   - Classes de base reprises des unités voisines prouvées (`TOKeyCol`, `TOLightMachine01`,
     `TItemProArmor`, `TWindowPartSprite`, `TItemShootBasyoSen2`).
3. Itérations :
   - diff aligné par adresse ;
   - variantes de texte essayées en lot (permutations des déclarations, place d'une affectation) ;
   - les trois builds (mars, `r3`, `r3ide`) sur chaque fichier.
4. Un fichier par unité de `symbols/translation-units.csv`. Une fonction bloquée est laissée en
   commentaire « (non prouve) » sous `@unit-partial`.

## 3. Unités

| Fichier (`tests/mwshc/units/`) | Première adresse nouvelle | Fonctions | Octets | Build |
|---|---|---:|---:|---|
| `gap_8C164128.cpp` | 8C164128 | 5 | 430 | mars |
| `quest_opcodes.cpp` (partielle) | 8C16C6F0 | 255 | 11 142 | r3ide |
| `TObjVoloptBeam.cpp` | 8C177260 | 3 | 640 | r3ide |
| `TItemWpnOriginalShot.cpp` | 8C17A6FC | 3 | 510 | r3ide |
| `TWindowPartModel.cpp` | 8C17C0A0 | 2 | 466 | r3ide |
| `TItemEffArmor.cpp` | 8C18AAD0 | 3 | 648 | r3ide |
| `TBoss1DragonColli_C.cpp` (partielle) | 8C19900C | 2 | 286 | r3ide |
| `TOBind.cpp` | 8C1B08A4 | 4 | 528 | r3ide |
| `TItemAttacker.cpp` | 8C1C6D94 | 4 | 502 | r3ide |
| `TOSparkMachine01.cpp` | 8C1C7030 | 4 | 594 | r3ide |
| `item_8C1C82B0.cpp` | 8C1C82B0 | 4 | 738 | mars, `inline_depth(2)` |
| `TORockCave.cpp` | 8C1CE370 | 2 | 294 | mars |
| `vt8C2823C4.cpp` (partielle) | 8C1D5DEC | 1 | 48 | r3ide |
| `TWindowComCard.cpp` (partielle) | 8C1F1FEC | 3 | 390 | r3ide |
| `TWindowGetComCard.cpp` | 8C209810 | 3 | 754 | r3ide |
| `TWindowDD_WS_String.cpp` | 8C215D98 | 7 | 520 | mars |
| `TWindowSetLevelUp.cpp` | 8C226D40 | 3 | 694 | mars |
| `TObjDFDemo2.cpp` | 8C228634 | 4 | 732 | r3ide |
| `TObjDFDemo1.cpp` | 8C228AAC | 5 | 1 586 | r3ide |
| `TObjDFDemo0.cpp` | 8C2292FC | 4 | 1 290 | r3ide |
| `TObjDFDemo3.cpp` | 8C229A18 | 4 | 888 | r3ide |
| `TObjDFDemo4.cpp` | 8C229F2C | 5 | 1 306 | r3ide |
| `TObjDFDemo5.cpp` | 8C22A64C | 6 | 1 324 | r3ide |
| `TItemWpnFast.cpp` | 8C247DCC | 8 | 558 | r3ide |
| `TItemProShieldModel.cpp` | 8C26060C | 8 | 696 | r3ide, `inline_depth(4)` |
| `TOSwitchItem.cpp` | 8C261450 | 5 | 714 | r3ide |
| `TOSwitchTimer.cpp` | 8C266504 | 5 | 702 | r3ide |

`quest_opcodes` passe de 95 à 350 fonctions prouvées sur 400 (12 314 octets sur 21 620).

## 4. Recettes notables

Les détails sont dans les hypothèses des fichiers.

- **Machine de quête** (`quest_opcodes.cpp`) :
  - les décodeurs lisent leurs arguments par des fonctions inline (`quest_arg_byte`, `_word`,
    `_long`) ; elles donnent les locales et les `extu.w` de l'image (P8.12) ;
  - un handler qui reçoit un octet sans extension prend un paramètre `char` ;
  - le pool de chaînes 8C324628 est reproduit par un tableau `quest_string_pool_order` dans l'ordre
    de l'image, avec `@sym 8C324628 @stringBase0` (P1.7) ;
  - `switch (i) { case 0: case 1: … }` garde deux tests ; `i == 0 || i == 1` devient une
    comparaison non signée.
- **`while (c) { …; break; }` (P7.29)** : test placé en bas dans `TObjDFDemo2::run_task`.
- **Effets de la démo de Dark Falz** (`TObjDFDemo0` à `5`) :
  - `p = &particles[1]` réaffecté en fin de boucle, `for (r = &particles[3], i = 0; …)` ;
  - accesseur inline `at(i) { return &pairs[i]; }` pour l'adresse `base + i * k`.
- **`switch` à un cas avec `default` (P7.26)** : `TOSparkMachine01` (`render`, `update_spark`).
- **Tableau de pointeurs parcouru (P8.33)** : `(*p)->` relu à chaque usage dans
  `TOSwitchItem::run_task` ; ordre des déclarations `long n; T **p; long i;`.
- **Boucle `!= 3` à pointeur (P8.33)** : `TOSwitchTimer` ; `switch_id = param & 0xFFFF;` donne
  l'`extu.w` avant l'écriture du u16 (un transtypage `(unsigned short)` ne le donne pas).
- **Struct de sous-commande de 12 octets** : `Subcommand6x93` complétée par un remplissage
  (`char _pad[3]`) pour retrouver la trame de 24 octets de deux locales.
- **Affectation en chaîne de champs (P8.10)** : échelles de `TItemWpnFast`, statistiques de
  `TWindowSetLevelUp` (constructeur inline de structure).
- **Paramètre `unsigned char` (P5.6)** : `item_texture_request(…, type - 39, …)` dans
  `TItemProShieldModel::activate`.
- **`#pragma inline_depth(4)` (P3.9)** : destructeur de `TItemProShieldModel2` (trois vptr).
- **Valeur flottante rendue (P6.14)** : `vec3_normalize_safe` rend la longueur dans fr0
  (`TWindowPartModel::draw`).
- **Localité `p = s` avant le test** : `HitSphere *s = e->spheres;` garde la table des sphères dans
  r14 (`TItemWpnFast_create_effect`).
- **Accesseur inline de table (P8.28)** : `bml_object(m, i)` corrige l'échange de registres du
  constructeur de `TOBind`.
- **`r3ide` lève des écarts d'ordonnancement** sans autre changement : `TWindowPartModel::draw`
  (`fmov @(r0,r15)`), `TItemProShieldModel::draw_on_node`.

## 5. Blocages

### Levés

Aucun blocage du §9 n'est levé : les unités du lot n'avaient pas été tentées.

### Restants

Ils sont ajoutés au §9 de [45](45-codegen-patterns.md).

- **`qop_50_message` 8C16D6E8 et `qop_5C_mesend` 8C16DB88** : boucle sur les entités, registres
  r1/r3/r5 permutés.
- **`qop_F8B3_write1` 8C1727CC et `qop_F8B4_write2` 8C1727E0** (16 octets chacun) : l'image étend la
  valeur dans un autre registre avant l'écriture.
- **`quest_text_expand_tag` 8C172D80** : -1 gardé dans r1 par mwshc, rechargé par l'image.
- **Constructeur de `TBoss1DragonColli_C` 8C198E88** : `0x20003` chargé avant la copie du rayon
  (deux instructions).
- **`TWindowComCard_create_for_guild_card` 8C1F1F30** : carte et fenêtre dans r13/r14 permutés.
- **`vt8C2823C4::draw` 8C1D5E64** : adresse de la table 8C294960 chargée avant le seuil de dix
  (19 octets ; 24 ordres de déclaration, trois places de l'affectation, trois builds).
- **Handlers non écrits de `quest_opcodes`** (45 fonctions, non tentées) : 8C16D7F4 `qop_51_list`,
  8C16DD28 `qop_DF_npc_param`, 8C16DEDC `qop_7C_npc_crppk`, 8C16DF98 `npc_spawn_all`, 8C16E0EC
  `qop_CE_npc_crptalk_id`, 8C16E24C `qop_66_npc_crp`, 8C16E2F8 `qop_7F_npc_crp_id`, 8C16E408
  `qop_84_cam_pan`, 8C16E4D8 `qop_A8_pl_walk`, 8C16E584 `qop_C0_particle`, 8C16E5EC
  `qop_CD_particle_id`, 8C16E674 `qop_6D_p_move`, 8C16E6F4 `qop_69_p_hpstat`, 8C16E770
  `qop_6A_p_dead`, 8C16E818 `qop_76_p_setpos`, 8C16EA8C `qop_8C_at_coords_call`, 8C16EB4C
  `qop_8D_at_coords_talk`, 8C16EC0C `qop_8E_col_npcin`, 8C16ECCC `qop_8F_col_npcinr`, 8C16EDA0
  `qop_94_set_obj_param`, 8C16EE78 `qop_97_col_plinaw`, 8C16F1B8 `qop_79_npc_talk_pl`, 8C16F2E8
  `qop_E2_pcam_param`, 8C16F444 `qop_B3_item_create`, 8C16F4F8 `qop_B4_item_create2`, 8C16F61C
  `qop_B5_item_delete`, 8C16F7BC `qop_B6_item_delete2`, 8C16F97C `qop_B7_item_check`, 8C16FA44
  `qop_D1_pl_chk_item2`, 8C16FE74 `qop_F1_leti_fixed_camera`, 8C16FF24 `qop_DE_item_detect_bank`,
  8C170824 `qop_F83A_set_shrink_cam1`, 8C1708B8 `qop_F83B_set_shrink_cam2`, 8C170E88
  `qop_F863_get_mag_levels`, 8C171060 `qop_F883_get_player_proximity`, 8C171104
  `qop_F869_check_rank_time`, 8C1711C0 `qop_F86A_item_create_cmode`, 8C171530
  `qop_F87A_get_chara_class`, 8C1719A0 `qop_F88A_get_player_status`, 8C171BB0 `qop_F88B_send_mail`,
  8C171D14 `qop_F88F_set_cmode_grave_rates`, 8C171E3C `qop_F801_set_chat_callback`, 8C172388
  `qop_F8A6_set_symbol_chat_collision`, 8C1725C0 `qop_F8AB_get_ba_record`, 8C172808
  `qop_F8B6_check_for_hacking`.

## 6. Impasses

- `vt8C2823C4::draw` : variables de la seconde rangée dans un bloc propre (24 ordres), pointeur de
  table partagé avec la première rangée, accès direct `icon_uv[0].x` (pire, 170 octets).
- `TWindowComCard_create_for_guild_card` : ordre des déclarations, affectation dans le test.
- `TItemProShieldModel::activate` : `(long)type - 39`, locale, ordre ; seul le type du paramètre
  (`unsigned char`) donne l'image.

## 7. Points pour l'agent principal

- **Contradiction ouverte de `check_proofs_symbols`** (8C1F20BC `TWindowComCard_set_card_text`) :
  la preuve est juste, `symbols/signatures.csv` est faux. Les trois appelants passent `&w->parts`
  (`add #44,r14 ; mov r14,r4` dans 8C1F2094) ; la fonction lit `parts->list` en +4. Le premier
  paramètre n'est pas `TWindowComCard *this` mais `WindowParts *` (this + 0x2C). À corriger dans
  `signatures.csv` (US3) ou à justifier dans `symbols/proof-exceptions.csv` (hors de mes fichiers).
- **`vec3_normalize_safe` 8C04209C** : `signatures.csv` dit `void` (preuve de définition). L'appel
  de `TWindowPartModel::draw` utilise fr0 après le retour : la fonction rend la longueur (`f32`,
  comme l'analyse d'avant). La définition prouvée en `void` est sans doute compilée à l'identique.
- **`switch_flag_is_set_current_floor` 8C03D3C4** : déclarée `unsigned char` dans
  `TOSwitchTimer.cpp` (l'appelant fait `extu.b` sur le résultat). `signatures.csv` dit `int`
  (définition) : non contradictoire pour l'outil, à revoir.
- **`TItemWpnFast_on_draw_node` 8C247F10** n'est dans aucune vtable : c'est un rappel de dessin de
  nœud, déclaré `extern "C"` (paramètre : l'arme).
- **`TItemWpnFast::v49`** (`on_attack` 8C247ECC) commence par un test de `this` : `if (this) new
  TItemTimer(…)` correspond. La forme d'origine est inconnue.
- **Noms proposés** (non appliqués ; aucun `@addr` ne renomme une fonction) :
  - globales sans nom citées par `@sym` : 8C4F3964 `TORockCave_liwa_model` (second TBinModel,
    `bm_fe_obj_rb*_liwa.bml`) ; 8C294960 `icon_row_uv_table` (trois paires UV) ; 8C480900
    `icon_row_texlist` ; 8C341A1C `TWindowDD_WS_String_def` ;
  - pointeurs de nom de classe : 8C33477C `TOSparkMachine01_name`, 8C34CDD0 `TOSwitchItem_name`,
    8C34D2F8 `TOSwitchTimer_name`, 8C3474D0 `TItemWpnFast_name`, 8C3474D4 `TItemShootFast_name`,
    8C34CCE0 `TItemProShieldModel_name`, 8C34CCC0 `TItemProShieldModel2_name` ;
  - le rappel de minuterie de `TItemAttacker` porte dans la source le nom appliqué
    `TItemAttacker_timer_callback` (8C1C6EB8).
- Aucun fichier suivi de `tests/mwshc` n'est modifié : les 27 fichiers du lot sont nouveaux.

## 8. Échantillon de contrôle (graine 2026)

`random.seed(2026); random.sample(lignes de proofs.csv citant ce document, 20)`. Chaque fonction est
recomparée par `mw_compare.py` : 20/20 MATCH.

| Adresse | Fonction | Fichier | Résultat |
|---|---|---|---|
| 8C16D2F8 | qop_2E_jmp_ne | quest_opcodes.cpp | MATCH |
| 8C17069C | qop_F82B_unlock_door2 | quest_opcodes.cpp | MATCH |
| 8C172C68 | text_tag_team_name | quest_opcodes.cpp | MATCH |
| 8C177420 | TObjVoloptBeam_run_task | TObjVoloptBeam.cpp | MATCH |
| 8C22A880 | TObjDFDemo5_dtor | TObjDFDemo5.cpp | MATCH |
| 8C16D170 | qop_28_jmp | quest_opcodes.cpp | MATCH |
| 8C16FB60 | qop_C6_masterkey_off | quest_opcodes.cpp | MATCH |
| 8C226E3C | TWindowSetLevelUp_build_message | TWindowSetLevelUp.cpp | MATCH |
| 8C229478 | TObjDFDemo0_dtor | TObjDFDemo0.cpp | MATCH |
| 8C1C732C | TOSparkMachine01_update_spark | TOSparkMachine01.cpp | MATCH |
| 8C171CC0 | qop_F88C_get_game_version | quest_opcodes.cpp | MATCH |
| 8C1F2094 | TWindowComCard_show_mail | TWindowComCard.cpp | MATCH |
| 8C1C7020 | TItemAttacker_run_task | TItemAttacker.cpp | MATCH |
| 8C172A70 | text_tag_time | quest_opcodes.cpp | MATCH |
| 8C215F2C | TWindowDD_WS_String_set_text | TWindowDD_WS_String.cpp | MATCH |
| 8C1720A4 | qop_F89A_get_random | quest_opcodes.cpp | MATCH |
| 8C16FCC0 | qop_BA_set_qt_exit | quest_opcodes.cpp | MATCH |
| 8C164158 | quest_unequip_item | gap_8C164128.cpp | MATCH |
| 8C228D6C | TObjDFDemo1_run_task | TObjDFDemo1.cpp | MATCH |
| 8C16D028 | qop_1B_subi | quest_opcodes.cpp | MATCH |

## 9. Fichiers touchés

- Créés, dans `tests/mwshc/units/` (27) : `gap_8C164128.cpp`, `quest_opcodes.cpp`,
  `TObjVoloptBeam.cpp`, `TItemWpnOriginalShot.cpp`, `TWindowPartModel.cpp`, `TItemEffArmor.cpp`,
  `TBoss1DragonColli_C.cpp`, `TOBind.cpp`, `TItemAttacker.cpp`, `TOSparkMachine01.cpp`,
  `item_8C1C82B0.cpp`, `TORockCave.cpp`, `vt8C2823C4.cpp`, `TWindowComCard.cpp`,
  `TWindowGetComCard.cpp`, `TWindowDD_WS_String.cpp`, `TWindowSetLevelUp.cpp`, `TObjDFDemo0.cpp`,
  `TObjDFDemo1.cpp`, `TObjDFDemo2.cpp`, `TObjDFDemo3.cpp`, `TObjDFDemo4.cpp`, `TObjDFDemo5.cpp`,
  `TItemWpnFast.cpp`, `TItemProShieldModel.cpp`, `TOSwitchItem.cpp`, `TOSwitchTimer.cpp`.
- Modifiés dans `tests/mwshc` : aucun.
- Autres : `symbols/proofs.csv` (362 ajouts), `docs/45-codegen-patterns.md` (ajouts),
  `docs/106-units-17b.md` (nouveau).
