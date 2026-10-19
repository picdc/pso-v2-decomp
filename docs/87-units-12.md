# 87 — Unités recompilées, lot 12 (phase 19, US3)

Phase 19, chantier US3 (spec `018-dumps-audit-roots-units`, critère SC-003). Ce document garde la
chronologie, les recettes et les impasses. La synthèse des patterns est dans
[45](45-codegen-patterns.md) (P3.14, P6.13, P7.18, P8.24, P8.25 ajoutés ; P1.7 et P4.18 complétés ;
§9).

## 1. Bilan

| Mesure | Avant (phase 18) | Après | Écart |
|---|---:|---:|---:|
| Fonctions recompilées à l'octet | 4 870 | 4 961 | +91 |
| Octets du jeu recompilés | 15,17 % (272 818) | **16,01 %** (287 748 / 1 797 822) | +14 930 octets (objectif ≥ 16 %) |
| Unités complètes (`match_units.py`, avant régénération) | 564 | 579 | +15 |
| Unités complètes nouvelles, trous compris (avant régénération) | — | **56** | 15 unités, 33 trous, 8 `__sinit` sans unité (`gap;sinit`) |
| Fichiers de preuve | 615 | 672 | +57 nouveaux, 2 modifiés |

Les 56 lignes complètes nouvelles de `symbols/translation-units.csv` (calcul : unités dont toutes les
fonctions sont prouvées, trous compris) comptent 15 unités (dont 6 lignes `sinit=` d'unités), 33 trous
(`gap;…`, unités d'une ou deux fonctions, souvent nommées d'après leur contenu) et 8 `__sinit` sans
unité. Les trous ne deviennent des unités qu'après régénération (`tools/rebuild.sh`, non lancé,
consigne) : total attendu d'environ 579 + 33 = 612 unités complètes, à confirmer (§8). Hors `__sinit`
sans unité, le lot ajoute donc environ **48 unités** (objectif ≥ 30).

Commandes de fin (toutes vertes) :

```text
tools/run_proofs.sh      -> files: 672  as expected: 672  failed: 0  errors: 0
                            byte-identical functions: recompiled 4961
python3 tools/match_units.py --check   -> 0
python3 tools/coverage.py --no-append   -> matched 4961, matched_bytes_pct 16.01, units_complete 579
```

Les 91 fonctions ont chacune une ligne dans `symbols/proofs.csv` (hypothèse « unité … recompilée
(phase 19, docs/87-units-12.md, build) ; relocations vérifiées par @sym »). Provenance : source écrite
d'après le désassemblage DC et l'export Ghidra (`build/decomp`). Confiance : preuve à l'octet.
Vérification : `python3 tools/mw_compare.py <fichier>`.

## 2. Méthode

1. Liste des unités à une ou deux fonctions manquantes (trous compris), triée par taille ; les
   blocages connus (§9 de [45](45-codegen-patterns.md), [73](73-units-9.md), [78](78-units-10.md),
   [80](80-units-11.md)) écartés.
2. Les `__sinit` restants (zone 8C28D…–8C28FB…), dont les tables d'états de `TBoss4Type3` et
   `TBoss4DarkFalz` (correction de `tools/match_sinit.py`, P4.18).
3. Les unités entières d'éditeurs de débogage (`TEditor`, `TPlyPKEditor`, `TQuestScriptChecker`,
   `TGroupEditor`, champs d'édition de `TCameraEditor`) : code simple, plug-in R3.
4. Pour chaque fonction : désassemblage, export Ghidra, source, puis `mw_compare` avec les trois builds
   (script `try3`). Variantes par remplacement de texte (script de variantes) et permutations des
   déclarations ; diff par séquence d'instructions pour ignorer les décalages de pool.
5. Une fonction qui résiste après une dizaine d'essais est écartée (fichier hors dépôt) ou laissée sans
   `@addr` dans un fichier `@unit-partial`.
6. Les fichiers `@unit-partial` existants ont été recompilés avec les trois builds, fonctions
   commentées réactivées : aucun nouveau déblocage hors `TSceneSora`.

## 3. Unités ajoutées

### 3.1 Complètes

| Unité (fichier) | Build | Fonctions | Point notable |
|---|---|---:|---|
| `TEditor` | r3ide | 7 (+ dtor et talons déjà prouvés) | constructeur à `this` sur la pile ; caméra libre (pointeur `&pad_system.pads[port]` pour l'amplitude et l'angle seulement) ; ordre de déclaration `long k, i, c, dg;` |
| `TQuestScriptChecker` | r3ide | 11 | champ d'édition `TDebugEditInt` (`delete` virtuel), pool de chaînes, pages de 15 registres (`r++` avant `row++`) |
| `TPlyPKEditor` | r3ide | 6 | données (listes de valeurs, menu 8C2ED810) déclarées dans l'ordre du pool (P1.7) ; boucle de longueur `for (n = 0; n < 100; n++) if (!*p) break;` ; `char cur, n` pour le menu |
| `TGroupEditor` | r3ide | 5 | repère bloc/monde (matrice 8C411000), destruction récursive dans une liste de tâches |
| `TCameraEditor_8C1AEAA4` | r3ide | 2 | même corps que `print_float`/`print_int` de `TParticleEditor`, manette paramétrée et Ctrl |
| `TSceneSora` (modifié) | r3ide | +1 (`load_assets`) | ancien cas 3 de [31](31-units-2.md) : plug-in R3 et `char *files[2]` suivi de `char *f0` |
| `TWindowBase_8C193188` | r3ide | 1 | compteur de pages « n/m » (deux flèches, `njSetTexture` d'un pointeur global) |
| `unit_8C22F230` (`offline_quest_apply_unlock_rules.cpp`) | mars | 1 | règles de déblocage hors ligne |
| `rel_holders_delete` (`rel_holder_relocate.cpp`) | mars | 2 | table de relocation REL ; `t = (u16 *)(hdr->table_off + (long)p)`, déclarations permutées |
| `set_event_action`, `remap_enemy`, `vec3_normalize` (r3ide), `gap_8C01D728` | mars | 2 chacune | retour anticipé (P7.18) ; paramètre `short` sans extension |
| `subcommand_handlers_8C04AFBC` | r3ide | 1 | sous-commande 6x9A : accesseurs inline `short` (test de signe pour les PV seulement) |
| `palette_help_build_text` | r3ide | 1 | `switch` dense à cas vides (table de sauts), indice `(long)(v + k)` (P8.25) |
| `object_tree_count_nodes` | r3ide | 1 | récursion dépliée par `#pragma inline_depth(2)` (P3.14) |
| `show_message_window`, `shop_params_init_once`, `bag_warn_should_show`, `info_text_line_set_text`, `door_play_open_se`, `volopt_spawn_phase_object_groups`, `password_entry_check_cancel`, `action_palette_set_layout_position`, `dl_graph_set_progress`, `tech_projectile_check_hits_ex`, `volopt_cage_shot_hit_players`, `game_mode_32_init`, `gap_8C1F17E0` | mars | 1 chacune | premier ou deuxième essai ; `hit(src, a, Damage)` à structure par valeur (r7 libre), `TObject *t` affecté dans la condition |
| `players_clear_telepipes`, `player_spawn_armor_effect`, `gap_8C15A670`, `window_text_measure_number`, `password_entry_state_open_input`, `gap_8C218544` | r3ide | 1 chacune | `state` u16 du menu (P5.11) ; `strcmp` inline de `TCameraEditor` ; branche longue d'abord |
| trous `gap_8C1B0898`, `gap_8C1DE070`, `gap_8C26A67C`, `gap_8C1F1A00`, `gap_8C0E910C`, `gap_8C1925EC` | mars | 1 chacun | `long is3 = s == 3; if (is3 != 1)` ; slot +0x14 = indice 3 |

### 3.2 `__sinit`

| `__sinit` | Unité | Build | Recette |
|---|---|---|---|
| 8C28FA3C | `user_search_result_ctor` | mars | deux tableaux `__construct_array` |
| 8C28FAE4 | `player_sonar` | mars | deux vues copiées d'une globale (temporaire sur la pile à `-O4`) |
| 8C28DB28 | `unit_8C10BEB8` | mars | **blocage de la phase 14 levé** : sous-objet groupé (P8.24) |
| 8C28E2A0 | `TObjWarpLobby` | r3ide | dix modèles de l'expert copiés de structures |
| 8C28F840 | `TWindowDD_WS_ScrollBar` | r3ide | dix-sept flottants : une globale par adresse |
| 8C28F268, 8C28EBF0 | `TBoss4Type3`, sans unité | r3ide | **blocage des phases 12-18 levé** : `match_sinit.py` s'arrêtait au pool central (P4.18) |
| 8C28D5C4 | sans unité | r3ide | menu de création (`CMMainMenu`, ajouté à `match_sinit.py`) |
| 8C28D3DC, 8C28D6DC, 8C28D6FC, 8C28DACC, 8C28DAE0, 8C28E270 | sans unité | mars | constructeurs inline (corps, pas liste d'initialisation, pour 8C28D6DC), globales copiées, racine des porteurs REL |

Toutes les zones `__sinit` de `translation-units.csv` sont désormais prouvées.

### 3.3 Partielles et preuves isolées

| Fichier | Prouvé | Manque |
|---|---|---|
| `units/visual_config_code.cpp` (`@unit-partial`) | 8C09AE74, 8C09AE9C, 8C09AF58 | encodage 8C09AF10, vérification 8C09AFD0 |
| `units/gap_8C09EE10.cpp` (`@unit-partial`) | 8C09EE80 | 8C09EE10 |
| `tech_projectile_check_hits.cpp` | 8C0BA490 (unité partielle `TTecBarta_8C0B9A94`) | — |

## 4. Choix du compilateur

- Plug-in R3 du 2 juin (`r3ide`) : éditeurs, la plupart des `__sinit` à copies multiples, et une
  dizaine de fonctions isolées qui échouent avec mars (ordre des chargements, `extu.w`, flottants).
- Build de mars : les fonctions d'une ou deux pièces simples (la plupart correspondent aussi avec R3).

## 5. Blocages

### 5.1 Levés

| Fonction | Recette |
|---|---|
| `__sinit` de `unit_8C10BEB8` 8C28DB28 (phase 14) | sous-objet groupé `struct { ActionPalette a, b; } pals;` (P8.24) |
| `__sinit` de `TBoss4Type3` 8C28F268 et de `TBoss4DarkFalz` 8C28EBF0 | `match_sinit.py` : émulation jusqu'à la fonction suivante, arrêt après le `rts` (16 états pour DarkFalz au lieu de 12) |
| `TSceneSora::load_assets` 8C09F48C (cas 3 de [31](31-units-2.md)) | plug-in R3 et `char *files[2]; char *f0;` |

### 5.2 Restants (sources hors dépôt, scratchpad `blocked/`)

| Fonction | Octets | Écart | Essais |
|---|---:|---|---|
| `visual_config_encode_color_code` 8C09AF10, `visual_config_verify_color_code` 8C09AFD0 | 72 + 346 | couleur 5:5:5 : l'image garde la couleur dans r4 et calcule `b << 8` d'abord ; `(short)(c >> 16)` donne deux `exts.w` | une douzaine d'écritures (temporaires, inline, `unsigned`, ordre des `|`) |
| `particle_types_init` 8C04086C | 142 | registres fr0/fr1 (zéro et pas 0.25) permutés | 24 + 120 ordres de déclaration |
| `lobby_sync_clock_from_rtc` 8C088000 | 216 | l'heure RTC n'est pas calculée en premier ; chiffres lus par pointeur | inline `digits2`, `unsigned long`, R3 |
| `game_mode_offline_init` 8C0E7AB4 | 292 | trois remises à zéro de globales non réordonnées (`mov.l lit,r0 ; mov.l r5,@r0`) | chaîne, `volatile`, ordre |
| `lobby_player_tag_text` 8C23CB64 | 310 | registres r11..r14 (mode, joueur, donnée, identifiant) | 24 ordres de déclaration, conditions combinées |
| barre de défilement 8C19A130 | 492 | troisième quad : `y + 14 + 24` réassocié par mwshc | 36 ordres, temporaires |
| `apply_set_flags_snapshot` 8C09EE10 | 96 | pointeur source r14 / compteur r5 (image : l'inverse) | 24 ordres, trois formes de boucle |
| `is_edit_mode` 8C03D67C (phase 17) | 30 | deux `rts` | ternaire en plus des essais de [78](78-units-10.md) |
| `prs_decompress` 8C078B28 | 148 | assembleur (`rotcl`, `dt`) | non tenté |
| `TObjFogCollision`, `TFootprint`, `nj_chunk_read_with_pof0` | — | non tentés jusqu'au bout (pools au milieu, variable non initialisée réutilisée) | — |

## 6. Contradictions entre preuves et symboles

- 8C0A8D08 / 8C0A8ED8 (signalé en [80](80-units-11.md) §6) : lignes de `symbols/proofs.csv` corrigées
  (`TParticleEditor_print_float` / `_print_int`, méthodes à `this` non lu ; `proof_signatures` les
  reprendra au rebuild).
- 8C193188 `TWindowBase_draw_texture` : le premier paramètre n'est pas une fenêtre mais un petit objet
  « compteur de pages » (page +0, nombre +1, glissement flottant +4) ; preuve sous le nom
  `page_counter_draw`. Nom non reporté.
- 8C19A130 `TWindowAddition_draw_texture` (non prouvée) : barre de défilement (total +4 de l'objet).
- 8C1F1A00 : méthode de `vt8C2834DC` appelée par son constructeur ; la ligne `gap_8C1F1A00` la sépare
  de l'unité `vt8C2834DC` (frontière probablement fausse, à revoir à la régénération).
- 8C04AFBC `sub6x9A_handler` : les effets appelés (slots +0x8C/+0x90) reçoivent la quantité positive
  pour le joueur local et négative sinon (troisième argument absent de l'export Ghidra).

## 7. Auto-contrôle (20 fonctions, graine 2026)

Tirage `random.seed(2026); random.sample(lignes phase 19 de proofs.csv, 20)`, puis recompilation du
fichier et lecture de la ligne `mw_compare`.

| Adresse | Fonction (`functions.csv`) | Fichier | Build | Résultat |
|---|---|---|---|---|
| 8C1AEAA4 | TCameraEditor_edit_float_field | TCameraEditor_8C1AEAA4 | r3ide | MATCH (8/8 relocations) |
| 8C1A7ECC | TQuestScriptChecker_load_from_evload | TQuestScriptChecker | r3ide | MATCH (6/6) |
| 8C26A67C | FUN_8c26a67c | gap_8C26A67C | mars | MATCH (2/2) |
| 8C1DBF5C | info_text_line_set_text | info_text_line_set_text | mars | MATCH (5/5) |
| 8C0BA564 | tech_projectile_check_hits_ex | tech_projectile_check_hits_ex | mars | MATCH (3/3) |
| 8C28FA3C | sinit_user_search_results | sinit_user_search_result_ctor | mars | MATCH (5/5) |
| 8C0BBE88 | TGroupEditor_count_blocks | TGroupEditor | r3ide | MATCH (1/1) |
| 8C259BC8 | remap_enemy_effect_se | remap_enemy | mars | MATCH (1/1) |
| 8C1A0B3C | shop_params_init_once | shop_params_init_once | mars | MATCH (4/4) |
| 8C18AA14 | player_spawn_armor_effect | player_spawn_armor_effect | r3ide | MATCH (6/6) |
| 8C01D728 | get_entity_room_id | gap_8C01D728 | mars | MATCH (1/1) |
| 8C1051C8 | rel_holder_relocate | rel_holder_relocate | mars | MATCH (0/0) |
| 8C26B9C0 | password_entry_state_open_input | password_entry_state_open_input | r3ide | MATCH (16/16) |
| 8C1F1A00 | FUN_8c1f1a00 | gap_8C1F1A00 | mars | MATCH (0/0) |
| 8C259B68 | remap_enemy_se_id | remap_enemy | mars | MATCH (2/2) |
| 8C0E910C | FUN_8c0e910c | gap_8C0E910C | mars | MATCH (0/0) |
| 8C23FE30 | TPlyPKEditor_ctor | TPlyPKEditor | r3ide | MATCH (5/5) |
| 8C28D5C4 | sinit_chara_making_menu_handlers | sinit_CMMainMenu | r3ide | MATCH (1/11 ; constantes anonymes masquées) |
| 8C1875A8 | set_event_action_destroy | set_event_action | mars | MATCH (6/6) |
| 8C28E270 | FUN_8c28e270 | sinit_gap_8C28E270 | mars | MATCH (2/2) |

Résultat : **20/20** à l'octet. Les noms de l'échantillon décrivent le code relu ; aucune
contradiction dans l'échantillon (celles du §6 sont hors tirage).

## 8. Points pour l'agent principal

1. Régénérer `symbols/translation-units.csv` et la couverture (`tools/rebuild.sh`) : les 33 trous
   complétés deviennent des segments prouvés ; vérifier le total (environ 612 unités complètes) et
   le pourcentage (16,01 % ; marge de 96 octets au-dessus de 16 %).
2. `tools/match_sinit.py` modifié (table `SPAN`, arrêt après le `rts`, entrée `CMMainMenu`) ; les cinq
   anciens `sinit_*.cpp` générés restent identiques (vérifié).
3. Fichiers `@unit-partial` de ce lot : `visual_config_code` (2 fonctions), `gap_8C09EE10` (1) ;
   `TTecBarta_8C0B9A94.cpp` : seule la note de l'en-tête change.
4. Plusieurs fichiers déclarent des données d'unité (`const char *…`, tableaux) pour reconstituer le
   pool de chaînes (`TPlyPKEditor.cpp`, `TQuestScriptChecker.cpp`, `gap_8C218544.cpp`) : ne pas
   réordonner ces déclarations.
5. Aucun téléchargement. Aucun commit.

## 9. Fichiers touchés

- `tests/mwshc/units/` : 42 nouveaux fichiers ; `TSceneSora.cpp` (unité complète, plug-in R3) et
  `TTecBarta_8C0B9A94.cpp` (note) modifiés.
- `tests/mwshc/` : 14 `sinit_*.cpp` et `tech_projectile_check_hits.cpp`.
- `tools/match_sinit.py` : intervalle d'émulation des `__sinit` à pool central, table `CMMainMenu`.
- `symbols/proofs.csv` : 91 lignes ajoutées en fin de fichier, 2 lignes corrigées (8C0A8D08, 8C0A8ED8).
- `docs/45-codegen-patterns.md` : P3.14, P6.13, P7.18, P8.24, P8.25 ; P1.7, P4.18 complétés ; index
  rapide (5 lignes) ; §9 (trois blocages levés, huit écarts nouveaux) ; note de bilan.
- `docs/87-units-12.md` : ce document.
