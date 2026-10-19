# 93 — Unités recompilées, lot 14 (phase 21, US1)

Phase 21, chantier US1 (spec `020-units-states-vtables-fields`, critère SC-001). Ce document garde la
chronologie, les recettes et les impasses. La synthèse des patterns est dans
[45](45-codegen-patterns.md) (P2.26, P3.16, P4.32, P4.33, P7.20, P7.21, P7.22, P8.26 ajoutés ; P4.25
prouvé ; §9 mis à jour).

## 1. Bilan

| Mesure | Avant (phase 20) | Après | Écart |
|---|---:|---:|---:|
| Fonctions recompilées à l'octet | 5 114 | 5 317 | +203 |
| Octets du jeu recompilés (`coverage.py --no-append`) | 17,47 % (314 062 / 1 797 822) | **18,69 %** (335 924) | +21 862 octets (objectif ≥ 18,5 %) |
| Unités complètes, trous compris (`match_units.status(gaps=True)`) | 699 | 729 | **+30** (objectif ≥ 30) |
| Unités complètes sans les trous (`units_complete`) | 637 | 642 | +5 |
| Fichiers de preuve (`run_proofs.sh`) | 706 | 751 | +45 nouveaux, 3 modifiés |

Les trous complétés ne comptent dans `units_complete` qu'après régénération de
`symbols/translation-units.csv` (non lancée, consigne).

Commandes de fin (toutes vertes) :

```text
tools/run_proofs.sh                    -> files: 751  as expected: 751  failed: 0  errors: 0
                                          byte-identical functions: recompiled 5317
python3 tools/match_units.py --check   -> 0
python3 tools/coverage.py --no-append  -> matched 5317, matched_bytes_pct 18.69
python3 tools/check_proofs_symbols.py -v -> 1 contradiction ouverte, antérieure (voir §5)
```

Les 203 fonctions ont chacune une ligne dans `symbols/proofs.csv` (hypothèse « unité … recompilée
(phase 21, docs/93-units-14.md, build) ; relocations vérifiées par @sym »), plus une ligne
`class-hierarchy.csv` pour `TPacket` (vtable 8C270DF8, parent `TUdpSocket` 8C26C434). Lignes insérées
à leur adresse.

## 2. Méthode

1. Classement des unités non prouvées (trous compris) par octets restants ; reprise des blocages des
   lots 12 et 13 ; recherche de fonctions de même forme qu'une fonction prouvée (comparaison des
   opcodes, sans registres ni immédiats) : rendus de photons, destructeurs de fenêtres, ouvertures de
   fenêtre de meseta, `TMainTask::render`, `quest_destroy_threads`.
2. Source écrite d'après le désassemblage DC et l'export Ghidra ; relocations vérifiées par `@sym`.
3. Comparaison par une distance d'édition sur les suites d'instructions, pools exclus (les mots du
   pool sont repérés en suivant les `mov.l @(disp,pc)` et `mova` dans l'ordre du code), puis vue
   alignée par adresse (`objdump -z`, sinon les tables de sauts relogées à zéro sont repliées).
   Scripts de travail hors dépôt (scratchpad) : diff de séquence, permutation de déclarations,
   variantes par remplacement de texte.
4. Trois builds essayés au premier écart d'ordonnancement (`r3ide` lève souvent un écart de pool ou
   d'ordre des chargements ; `r3` les doubles `extu`).

Builds retenus : plug-in R3 du 2 juin pour `TAdVmuSaveCheck`, `TAdVMSelect`, `TAdQuestVM`, les rendus
de photons, `gap_8C05BE44`, `shortcut`, `TQuestThread` ; build du 12 mai pour `entity_8C054510` et
`gap_8C013620` ; build de mars pour le reste. `char_options` est une unité en `-O2` (P3.16).

## 3. Unités ajoutées

### 3.1 Complètes (30)

| Unité (fichier) | Fonctions nouvelles | Nature, point notable |
|---|---:|---|
| `TAdVmuSaveCheck` | 3 (59/59) | classe : `run_task` 8C1838D8 (3 272 octets, neuf `switch` sur des résultats d'appel, P7.20), `char_file_save_to_vmu` 8C18055C (P7.20), `vmu_begin_save_guild_card_file` 8C1813EC (P2.26) |
| `choice` | 5 | trou : paires {critère, valeur}, constructeur à `__construct_array` |
| `vec3` | 5 | trou : distances, longueur d'un vecteur, noms de textures |
| `window_ctrl` | 6 | trou : délais du contrôleur de fenêtres (P7.22) |
| `symbol_chat_8C21FABC` | 5 | trou : son, capture, nom, envoi 6x07 (structure copiée par `dt`) |
| `entity_8C054510` | 5 | trou : entité touchable, sphères (accesseur `unsigned short`, build du 12 mai) |
| `photon_chain_icon` | 5 | trou : icônes d'état, `switch` vers une valeur (P7.21) |
| `gap_8C0329D8` | 5 | trou : blocs de la carte, salle la plus proche |
| `player_get` | 9 | trou : tables de statistiques par classe, 6x75 |
| `TPacket` | 5 | classe : file de sous-commandes, constructeur `TUdpSocket` inline |
| `char_options` | 10 | trou : options du personnage, unité en `-O2` (P3.16) |
| `gap_8C01018C` | 5 | trou : lecteurs VMU, sauvegardes datées (`switch` en boucle, P7.20) |
| `camera_fade` (`TObjEneGyaranzo_8C178520.cpp`) | 6 | trou : fondu de caméra ; le fichier existant passe de `@unit-partial gap_8C178484` à `@unit camera_fade` |
| `str_TWeaponRandom` | 13 | unité : armes de boutique, sac de tirages inline (`Bag`), tranches de niveau |
| `gap_8C104FB4` | 9 | trou : UV des sprites, trame d'attente, chargements de fichiers |
| `gap_8C05BE44` | 8 | trou : séquences, caméra, lumière, niveau de technique |
| `gap_8C036B84` | 6 | trou : envoi des sous-commandes 6x |
| `gap_8C0DDD50` | 6 | trou : nom d'état simple, particule de palette, messages |
| `camera_8C0A3010` | 5 | trou : matrice de vue, écrans |
| `symbol_chat_8C21F6A8` | 7 | trou : messages sauvegardés par défaut (P8.26) |
| `entity_8C052350` | 5 | trou : sol sous l'entité, sphères (`new[]`, `delete[]`) |
| `page_selector` | 4 | trou : objets au sol, sélecteur de pages |
| `unit_8C21D604` | 2 | unité : `TQuestListOnline` à héritage multiple (P4.32) |
| `quest_list_online_dtor_adjustor_thunk` | 1 | trou : ajusteur `@4@__dt` 8C21E17C (P4.25, P4.32) |
| `chara_making_class` | 3 | trou : choix de classe de la création de personnage |
| `str_SetDataTableOnUlti_rel` | 3 | unité : table de pose, pool de chaînes dans l'ordre |
| `shortcut` | 3 | trou : icônes de raccourci, largeur (conversion non signée, P6.9) |
| `gap_8C013620` | 7 | trou : tables {init, libération}, film, bits de flottants (build du 12 mai) |
| `window` | 6 | trou : découpage d'un quad par la fenêtre |
| `hunter_guild` | 5 | trou : comptoir des chasseurs selon la séquence |

### 3.2 Partielles et preuves isolées

| Fichier | Prouvé | Manque |
|---|---|---|
| `units/TAdVMSelect.cpp` | 7 (10/11 de l'unité) : textures, constructeur, `run_task` (tableaux locaux initialisés, `switch`), rendu, curseur | `vmu_drive_select_move_cursor` 8C19B5C8 (§4.2) |
| `units/TAdQuestVM.cpp` | 6 (8/9) : copie de `TAdVMSelect` (offsets décalés, bandeaux, deux lignes `TAdDrawLineCtrl`) | 8C23AF30 (même écart) |
| `units/TPhoton{Mylla,Leilla,Golla,Youlla,Farlla,Estlla,Pilla}.cpp` | 15 : rendus (ordres du rappel et du nettoyage propres à chaque classe), chargements, `run_task` de Youlla, `mark_overlapping_enemies` de Farlla et Pilla | constructeurs, autres `run_task` |
| `units/TQuestThread.cpp` | `quest_destroy_threads` 8C173EAC | 40 fonctions |
| `units/TWindowSubTechnique.cpp`, `TWindowSubEquip.cpp`, `TWindowReturnCity.cpp` | 4 destructeurs (P4.33) | autres méthodes |
| `units/TShopEquipmentSequence.cpp`, `TMedicalCenterSequence.cpp`, `TShopEquipmentGearSequence.cpp`, `TShopItemTecSequence.cpp` | 4 `open_meseta_window` | autres méthodes |
| `tobject_size.cpp` | `TMainTask::render` 8C0337CC | — |

## 4. Blocages

### 4.1 Levés

| Cible | Recette |
|---|---|
| `TAdVmuSaveCheck::run_task` 8C1838D8 | chaque test d'un résultat d'appel suivi d'un literal pool est un `switch` (`case 0` / `default`) (P7.20) |
| `char_file_save_to_vmu` 8C18055C | `switch (get_current_sequence()) { case 16: … default: … }` (P7.20) |
| `vmu_begin_save_guild_card_file` 8C1813EC | `return r = 0xFFFF0000;` et `if (… != -1) g = r; else return r;` (P2.26) |
| `TQuestListOnline` (8C21D604, 8C21D694, ajusteur 8C21E17C) | première base de 4 octets sans virtuel, `TShopWindowBase` en +4, vptr propre en +0x30 (P4.32) |

Autres recettes du lot : `table[(long)(i + k)]` (P8.26), `if (c) return 1; return 0;` (P7.22),
unité en `-O2` (P3.16), destructeur dérivé directement de `TObject` (P4.33), `switch` vers une
valeur avec un seul `return` (P7.21), ordre des opérandes des comparaisons (`q->x2 < w->ix1`,
`id == p->id`), pointeur posé puis avancé (`t++, n--`), déclarations permutées pour les registres,
types `long` contre `unsigned short` des paramètres de l'appelée (extensions).

### 4.2 Restants

| Cible | Écart |
|---|---|
| `vmu_drive_select_move_cursor` (`TAdVMSelect` 8C19B5C8, `TAdQuestVM` 8C23AF30) | mode 1 : l'élément de la liste est rangé sur la pile et le curseur gardé en r12 dans l'image, l'inverse chez mwshc (distance 14 ; permutations, inline, types, trois builds) |
| constructeur de `TPhotonYoulla` 8C174C54 | après `TObjMotion_set_motion`, `this` relu dans r3 et pool chargé plus tôt (distance 7) |
| `TObjNewFloorWin::run_task` 8C25E710 | `bra ; nop` mort toujours absent (étiquette, `break`, `return`, `else {}`, trois builds) |
| `camera_build_view_matrix` 8C042144 | non tenté (angle non initialisé sur un chemin) |

Ces cas sont aussi au §9 de [45](45-codegen-patterns.md). Les essais ratés ne sont pas versionnés
(les sources partielles gardent la fonction en commentaire « (non prouvé) »).

## 5. Contrôle preuves ↔ symboles

`python3 tools/check_proofs_symbols.py -v` : 5 317 fonctions, une seule contradiction ouverte,
antérieure au lot et hors de ses fichiers (`unite-absente` 8C251688 : `@unit
TEffStarLight2D_PadTest` de `vt8C2883EC.cpp` sans ligne dans `translation-units.csv`, sans doute un
renommage de l'US3 à reporter). Les 61 « à relire » (rôle différent) sont inchangés. Aucun nom
`Classe_methode` nouveau n'est imposé : les fonctions libres gardent leurs noms de `functions.csv`.

## 6. Auto-contrôle (20 fonctions, graine 2026)

Tirage : `random.seed(2026); random.sample(lignes, 20)` sur les 203 lignes `symbols/functions.csv`
ajoutées à `symbols/proofs.csv` ; chaque fichier est recompilé (`tools/mw_compare.py`) et la ligne de
l'adresse doit dire `MATCH`.

| Adresse | Nom | Fichier | Résultat |
|---|---|---|---|
| 8C0523F4 | `entity_alloc_collision_spheres` | `entity_8C052350.cpp` | MATCH (2/2) |
| 8C104FB4 | `sprite_set_uv_from_pixels` | `gap_8C104FB4.cpp` | MATCH (0/0) |
| 8C18BE6C | `shop_special_level_bracket` | `str_TWeaponRandom.cpp` | MATCH (0/0) |
| 8C19307C | `window_page_counter_init` | `page_selector.cpp` | MATCH (0/0) |
| 8C209CF0 | `char_options_get_bits_13_15` | `char_options.cpp` | MATCH (1/1) |
| 8C03F3FC | `vec3_dist_xz` | `vec3.cpp` | MATCH (1/1) |
| 8C09F3C4 | `set_data_table_reload` | `str_SetDataTableOnUlti_rel.cpp` | MATCH (7/8) |
| 8C1A8D1C | `TWindowSubTechnique_dtor` | `TWindowSubTechnique.cpp` | MATCH (5/5) |
| 8C209C20 | `char_options_update_bits` | `char_options.cpp` | MATCH (1/1) |
| 8C19EBE4 | `shortcut_icon_uv_entry` | `shortcut.cpp` | MATCH (1/1) |
| 8C178490 | `camera_fade_update` | `TObjEneGyaranzo_8C178520.cpp` | MATCH (0/0) |
| 8C25EB40 | `choice_list_lookup_value` | `choice.cpp` | MATCH (0/0) |
| 8C1A765C | `player_get_tp_factor` | `player_get.cpp` | MATCH (2/2) |
| 8C19B810 | `set_current_vmu_drive` | `TAdVMSelect.cpp` | MATCH (1/1) |
| 8C23A300 | `vm_quest_drive_select_load_textures` | `TAdQuestVM.cpp` | MATCH (3/4) |
| 8C25EB00 | `choice_values_find` | `choice.cpp` | MATCH (0/0) |
| 8C25BA98 | `hunter_guild_seq_create` | `hunter_guild.cpp` | MATCH (9/9) |
| 8C18BCCC | `shop_item_count_for_level` | `str_TWeaponRandom.cpp` | MATCH (0/0) |
| 8C23AF24 | `vm_quest_drive_select_get_cursor` | `TAdQuestVM.cpp` | MATCH (1/1) |
| 8C25BB50 | `FUN_8c25bb50` | `hunter_guild.cpp` | MATCH (5/5) |

Résultat : **20/20** à l'octet. Relecture des rôles : les noms décrivent le code relu ; `FUN_8c25bb50`
(état du comptoir des chasseurs, 0..3) et `FUN_8c25ba38` (comptoir occupé) restent sans nom de rôle.

## 7. Points pour l'agent principal

1. Régénérer `symbols/translation-units.csv` et la couverture (`tools/rebuild.sh`) : 30 unités
   complètes de plus (trous compris), `units_complete` attendu vers 642 + 25 trous (à confirmer).
2. `TObjEneGyaranzo_8C178520.cpp` porte maintenant `@unit camera_fade` (nom actuel du trou) et les six
   fonctions `camera_fade_*` ; `tobject_size.cpp` gagne `TMainTask::render` et ses `@sym`.
3. `quest_list_online_dtor_adjustor_thunk.cpp` reprend la classe de `unit_8C21D604.cpp` (unités non
   voisines) : le compilateur émet l'ajusteur avec la classe.
4. Noms proposés (non appliqués) : 8C25BB50 `hunter_guild_get_counter_state`, 8C25BA38
   `hunter_guild_is_busy`, 8C21E754 `status_icon_set_value`, 8C21E7BC `status_glyph_for_state`.
5. Destructeurs de `TWindowSubTechnique`, `TWindowSubEquip`, `TWindowReturnCity`, `TWindowSubOption` :
   appel direct de `~TObject` malgré le parent 8C26CAA4 de `class-hierarchy.csv` (P4.33) ; le parent
   intermédiaire n'a pas de destructeur propre.
6. `symbols/coverage-history.csv` : une ligne ajoutée par erreur (`coverage.py --help`), retirée
   (`git checkout`) ; fichier inchangé.
7. Aucun téléchargement, aucun commit.

## 8. Fichiers touchés

- `tests/mwshc/units/` : 45 fichiers nouveaux ; `TAdVmuSaveCheck.cpp` (unité complète),
  `TObjEneGyaranzo_8C178520.cpp` modifiés ; `tests/mwshc/tobject_size.cpp` modifié.
- `symbols/proofs.csv` : 204 lignes (203 fonctions, 1 ligne `class-hierarchy.csv`), insérées à leur
  adresse.
- `docs/45-codegen-patterns.md` : P2.26, P3.16, P4.32, P4.33, P7.20, P7.21, P7.22, P8.26 ; P4.25
  complété ; sept lignes d'index ; §9 (quatre blocages levés, trois écarts nouveaux) ; note de bilan.
- `docs/93-units-14.md` : ce document.
