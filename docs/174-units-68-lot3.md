# Phase 71 — lot 3 : TObjEnePackBase, TWindowSubComCard, TObjCMMainMenu (reprises), TObjEneRe2Flower (neuve)

## Point d'étape (fin du lot)

- Lot terminé pour cette séance. **+37 fonctions** prouvées à l'octet, sans pragma `opt_*`.
- `TObjCMMainMenu` **complétée** (36/36, en-tête passé à `// @unit`).
- Suite complète : 1 182 fichiers, 0 échec. `check_proofs_symbols` : 0 contradiction.
- Patterns versés dans docs/45 : P8.540 à P8.546, confirmation ajoutée à P8.420.

## 1. Unités

| Unité | Avant | Ajoutées | Après | Fichier |
|---|---|---|---|---|
| `TObjCMMainMenu` [REPRISE] | 24/36 | 12 | **36/36 (complète)** | `tests/mwshc/units/TObjCMMainMenu.cpp` |
| `TObjEnePackBase_8C0E3A94` [REPRISE] | 28/31 | 1 | 29/31 | `tests/mwshc/units/TObjEnePackBase_8C0E3A94.cpp` |
| `TWindowSubComCard` [REPRISE] | 32/34 | 0 | 32/34 | `tests/mwshc/units/TWindowSubComCard.cpp` |
| `TObjEneRe2Flower` [NEUVE] | 6/38 | 24 | 30/38 | `tests/mwshc/units/TObjEneRe2Flower.cpp` (créé) |

Fonctions prouvées :

- **TObjCMMainMenu** : caméra 8C096C58 `update_from_pad`, 8C096E44 `update_mode_by_screen`
  (deux `switch`), 8C0971D4 `approach_angles` ; menu 8C0973BC constructeur, 8C0975A0 `run_task`
  (table statique de pointeurs de membres, P8.543), 8C097A8C `render`, 8C097BCC
  `draw_confirm_popup`, 8C097DE8 `draw_background`, 8C097EF0 `draw_name_prompt` (P8.540,
  P8.541), 8C0981E4 `draw_frame_sprites` (prédicat inline `cm_making_in_progress`, P7.31),
  8C0983D0 `draw_name`, 8C0984DC `draw_entries` (un compteur par boucle).
- **TObjEnePackBase** : 8C0E4930 `update_chase`. La clé : prototype
  `entity_follow_point(void *e, float step, Vec3f p, long speed)` (P8.545).
- **TObjEneRe2Flower** : 8C05CC54 `load_assets` (pool de chaînes `@stringBase0` 8C2FF1A8),
  8C05CD14 `release_assets`, 8C05D06C destructeur (membre `TMaterialFadeAdditive` en +0x410),
  8C05D0E8 `run_task`, 8C05D19C `run_phase`, 8C05D294 `on_death`, 8C05D2B8 `on_hit`, 8C05D2FC,
  8C05D340, 8C05D374, 8C05D3A4 `find_curse_target`, 8C05D43C, états 8C05D450, 8C05D48C,
  8C05D5A4, 8C05DDDC `state_cast_curse`, 8C05DF90, 8C05E104, 8C05E2B0, 8C05E2D0, 8C05E6B0,
  8C05E6C8 `node_callback`, 8C05EA28 `render_edit_mode`, 8C05EFB4 `TObjEneRe2Flower_Bomb::render`.

## 2. Enseignements

- **Ordre des corps d'un `switch`** (P8.544) : les cas s'écrivent dans l'ordre des corps de l'image
  (4, 3, 0, 5 pour tous les états de la fleur). Les cas vides 1 et 2 donnent la table de sauts.
- **Prototype par l'ordre de préparation** (P8.545) : une impasse de la phase 70 (23 octets,
  3 017 essais de `permute.py`) tombe en changeant l'ordre des paramètres d'une fonction appelée.
- **Déclarations au milieu du bloc** (P8.543) : la garde d'une table statique locale se place là
  où la table est déclarée.
- **Constantes à un ulp près** (P8.542) : écrire le littéral exact de l'image.
- **P8.420 confirmé** : une méthode à une adresse plus basse que son appelant doit être définie
  après lui pour rester appelée (`find_curse_target`).

## 3. Impasses (formes conservées sans `@addr`)

| Adresse | Fonction | Écart | Essais |
|---|---|---|---|
| 8C1D49F4 | `TWindowSubComCard::show_search_result_info` | 149 octets : l'image garde `&user_search_current` en r14 | correspond **seulement** sous `#pragma opt_propagation off` (P8.326, P8.546) ; sans pragma : pointeur, référence, paramètre d'un inline, déclaration en tête, `register`, affectation avant ou après `text_buffer_reset` |
| 8C0E5360 | `TObjEnePackBase::update_near_target_flag` | 18 octets (r1 / r3 échangés) | masque en locale (deux ordres), opérandes de `|` inversés, inline à référence, sans copie locale, branches inversées ; pragmas `opt_*` testés pour diagnostic : aucun ne corrige ; `permute.py` 3 104 essais, aucun gain |
| 8C0E404C | `TObjEnePackBase::update_idle` | 68 octets dans le premier essai de pas (registre de 65536.0, place de `fldi0`) | `y = x = 0` chaîné, zéro en locale, ordre x/y inversé, angle calculé après les zéros (deux formes) |
| 8C1D2C04 | `TWindowSubComCard` (3 418 octets) | non tentée (taille) | — |

Le passage de `TWindowSubComCard.cpp` aux chaînes littérales (`"No Player"`, `"No Data"`, `"\n"`,
avec `// @sym 8C3353E4 @stringBase0` et la fonction de remplacement `sub_com_card_pool_prefix`
pour `"TWindowSubComCard"` et `""`) garde les 27 preuves du fichier.

Non tentées dans `TObjEneRe2Flower` (taille) : 8C05CD44 constructeur (562), 8C05D6A8 (562),
8C05D96C (446), 8C05DBC0 (418), 8C05E400 (532), 8C05E738 rendu (568), 8C05EB1C constructeur de la
bombe (302), 8C05ED1C (528).

## 4. `tools/permute.py`

- 8C097EF0 (316 octets au départ) : 1 280 essais, 211 au mieux, variantes à troncature
  (`unsigned char`) : rien d'intégré. La forme exacte est venue à la main (P8.540, P8.541).
- 8C0E5360 (18 octets) : 3 104 essais en 3 minutes, aucun gain.

## 5. Points à vérifier par l'agent principal

- **Variable non initialisée reproduite** : `render_edit_mode` 8C05EA28 lit `t0` et `t1` sans les
  écrire si le drapeau 0x400 change entre les deux tests (comme l'image ; même cas qu'en phase 70).
- **Fonctions de remplacement sans `@addr`** : `sub_com_card_pool_prefix` (`TWindowSubComCard.cpp`)
  et `re2flower_pool_prefix` (`TObjEneRe2Flower.cpp`) gardent les chaînes en tête de leur réserve.
- **Noms posés par `@addr`** (P4.29) : méthodes `TObjEneRe2Flower::*` (nom de classe tiré de
  `functions.csv`), `TObjCMCamera::approach_angles` (paramètres `(orbit, élévation, rayon,
  hauteur)`), `TObjCMMainMenu::draw_*`.
- **Globales `@sym` absentes de `globals.csv`** : `cm_main_menu_screen` 8C47A950,
  `cm_main_menu_sets` 8C30C954, `cm_main_menu_height_names` 8C30CA98, `re2flower_files` 8C2FF0FC,
  `re2flower_shadow_offset` 8C2FF19C, `re2flower_curse_damage` 8C290100.
- **Signature** : `entity_follow_point` 8C045368 a l'ordre `(e, float step, Vec3f p, long speed)`.
- `TObjEnePackBase` garde un `@sym 8C0E4930 TObjEnePackBase::update_chase` à côté du nouvel `@addr` :
  sans effet sur les preuves.

## 6. Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 37 nouvelles (`random.seed(2026)`) et recompilées : 20/20 `MATCH`
(8C05CC54, 8C05CD14, 8C05D06C, 8C05D19C, 8C05D294, 8C05D2B8, 8C05D2FC, 8C05D43C, 8C05D450,
8C05D5A4, 8C05DDDC, 8C05DF90, 8C05E2B0, 8C05E2D0, 8C05E6C8, 8C05EFB4, 8C096C58, 8C0971D4,
8C097BCC, 8C097DE8). Aucune ne repose sur un pragma ni sur une troncature.
