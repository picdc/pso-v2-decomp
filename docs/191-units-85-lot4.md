# Phase 88, lot 4 : TWindowDD, TObjEnePanBARA, TWindowBase, TWindowKeyBoardSoft (fonctions jamais tentées)

Sous-agent du lot 4 (spec `specs/087-mix-5/`). Aucun script headless, aucune copie Ghidra.
Patterns : P8.1720 à P8.1722. `symbols/proofs.csv` non modifié (intégration par l'agent principal).

## 1. Bilan par unité

| Unité | Avant | Après | Prouvées (octets réels) | Near nouvelles |
|---|---|---|---|---|
| TWindowBase | 21/28 | **28/28 (`@unit`)** | 7 (3 640) | 0 |
| TWindowKeyBoardSoft | 15/20 | 16/20 | 1 (780) | 0 |
| TWindowDD | 76/92 | 78/92 | 2 (2 132) | 1 (`open_list`, 78 octets) |
| TObjEnePanBARA | 54/56 | 54/56 | 0 | 1 (constructeur, 21 octets) |
| TObjEneMe1Canadin, TBoss2DeRolLe, loaders | — | inchangées | 0 | 0 |

Total : 10 fonctions, 6 552 octets.

### TWindowBase (`tests/mwshc/units/TWindowBase.cpp`, devenue `@unit`)

- 8C0DB938 `draw_frame` (556) et 8C0DBB64 `draw_frame_row` (396) : cadre en trois bandes. La hauteur
  est arrondie au multiple de 4. Le contexte de dessin (`WindowRectInfo`) donne le centre de mise à
  l'échelle en +0x20/+0x24, les échelles en +0x28/+0x2C, la profondeur en +0x34.
- 8C0DBCF0 `TWindowAddition::draw_frame` (732) et 8C0DBFCC `_row` (396) : texture à 1/128, plus
  une colonne de cases de 20 en 20 entre `y` (+0x14) et `clip_y1` (+0x44), découpée par
  `window_clip_and_scale_rect`. Profondeur décalée de 0.0299.
- 8C0DC158 `draw_frame_free_height` (508) et 8C0DC354 `_row` (436).
- 8C0DC508 `window_draw_cursor_quads` (616) : trois quads de surbrillance, coins copiés de
  8C312E70 (`CursorUV`, inactif puis actif), mode additif puis alpha.
- Les fonctions de cadre sont définies après leurs appelants (appel par `jsr`). L'ordre des
  flottants suit P8.1720.

### TWindowKeyBoardSoft

- 8C1DF508 `update` (780) : répétition 8C01D844 (bit 2 des drapeaux) ou 8C01D858. Le pas du
  curseur dépend du type de case (`switch` à 8 cas listés, P8.1102). Avec le bit 0x40, il appelle
  plutôt `key_right` / `key_left` / `conversion_next` / `conversion_prev`. Correspondance au premier
  essai.

### TWindowDD

- 8C210FF0 constructeur (1 328) : messages vidés, barre, deux listes, trois titres, aperçu,
  sélecteur. `build_text` est déplié (switch de langue). Il fallait deux changements :
  `TWindowDD_WS_String_create` déclaré `(hidden, shown, float w, char *text, long mode)` (P8.821 :
  la largeur est évaluée avant le texte ; les 5 appels sont réécrits), et l'ordre
  `hidden.x ; hidden.y ; shown.x ; shown.y = hidden.y` pour le deuxième titre.
- 8C2138CC `return_to_parent_list` (804) : P8.1104 pour le décrément du nombre de mots, la locale
  de la chaîne de titre déclarée en tête (même registre r14 que la liste), et l'indice de bulle
  passé à une aide inline (P8.1721).
- `rect_anim_frames` (+0x58) remonte de `TWindowDD_WS_Word` dans `TWindowBase` (forme locale) ;
  le remplissage de `TWindowInputNumber` est ajusté. `ListDef` : mot de titre `short` en +0x04.

### TObjEnePanBARA

- Les champs +0x30, +0x38, +0x78, +0x110, +0x114, +0x2BC, +0x318, +0x334, +0x35A, +0x36C et +0x38C
  sont repris de TObjEnePanarms.cpp. Les slots 72 à 88 de TObjEnemy (`init_from_record`) sont
  déclarés.
- Les statiques locales de `update_dying` sont renumérotées en `window$663` / `init$664` (P8.1684 :
  après les ajouts, mw_compare ne vérifiait plus que 7 relocations sur 9). Les numéros ont été relus
  avec `sh-elf-nm`.

## 2. Impasses (near, sans `@addr`)

| Adresse | Fonction | Écart | Formes essayées |
|---|---|---|---|
| 8C15E12C | `TObjEnePanBARA` constructeur | 21 octets, taille exacte (1 160) | Seuls r12 et r14 sont permutés au chargement du modèle. Essais : locales en tête, aide inline de l'entrée (pire, 1 058) ; permute.py 3 min : 21 |
| 8C213130 | `TWindowDD::open_list` | 78 octets, taille exacte (1 700) | r12 et r13 sont permutés (entrée ouverte et fenêtre). Essais : 4 ordres de déclaration, fenêtre du premier bloc séparée ; `>= 8` (forme gardée) ; permute.py 3 min : 78 |

Non tentées, faute d'usage : `build_text_jp/en/es/de/fr`, dont les corps (2,2 à 4,6 Ko) ont une
grammaire propre à chaque langue (tailles différentes, pas une seule forme pour les cinq) ;
`data_load`, `WS_Func_render`, `WS_String_draw_texture` (elle déplie `layout_hslice`, déjà near) ;
Canadin `state_discharge_attack` / `state_chase` ; DeRolLe constructeur ; PanBARA `update_wait`
(1 916 réels, nombreux prédicats inline) ; KeyBoardSoft `draw_keys` 8C1DEBB0 et
`update_cursor` 8C1DF814.
Near connues, non reprises : 8C1E0158 et 8C1E01F8 (docs/173), loaders 8C03D6A4, 8C03D954 et
8C03E670 (docs/173), DeRolLe 8C144FA8, 8C145068, 8C1452E0 et 8C145718 (docs/182),
`update_player_words` (docs/181).

## 3. permute.py

| Cible | Départ | Meilleur | Remarque |
|---|---|---|---|
| 8C15E12C | 21 | 21 | 2 732 essais |
| 8C213130 | 78 | 78 | 2 260 essais |

## 4. Points à vérifier par l'agent principal

- `TWindowDD_WS_String_create` est déclaré avec la largeur en troisième position. C'est seulement un
  ordre d'évaluation (registres séparés), mais la signature de docs/143 garde l'ordre ABI.
- Les noms locaux de preuve sont absents de globals.csv : 8C322398 `TObjEnePanBARA_name`, 8C2ECB88
  à 8C2ECBBC (titres), 8C2ECB7C/80/84 (champs y, w, h de `word_select_right_rect`), 8C312E70
  utilisé en `CursorUV` (globals.csv : `window_cursor_quad_const`, f32).
- `TWindowAddition` est déclarée comme fille de `TWindowBase` (même rectangle +0x48) d'après les
  appelants 8C1Dxxxx et 8C19xxxx. P4.29 : à confirmer par sa vtable.
- `TWindowBase::draw_frame_free_height` est rattachée à TWindowBase sur la foi de Ghidra (deux
  appelants d'autres classes).
- `TWindowBase` devient `@unit` (28/28, avec 2 fonctions prouvées ailleurs, d'après le compte de la
  mission).

## 5. Fichiers modifiés

`tests/mwshc/units/TWindowBase.cpp`, `TWindowKeyBoardSoft.cpp`, `TWindowDD.cpp`,
`TObjEnePanBARA.cpp`, `docs/45-codegen-patterns.md` (P8.1720 à P8.1722 et index),
`docs/191-units-85-lot4.md`.

## 6. Auto-contrôle (graine 2026)

Tirage de 20 lignes `@addr` / `@sym` nouvelles dans les quatre fichiers. Chacune a été relue contre
le code compilé : les 10 fonctions sont MATCH, et toutes les relocations sont vérifiées (aucune
masquée de plus qu'avant, comparaison avec HEAD fonction par fonction). Résultat : 20/20 conformes.
16 des 20 adresses figurent dans functions.csv ou globals.csv. Les 4 autres sont des noms locaux de
preuve (8C2ECB98, 8C2ECB84, 8C2ECB8C, 8C322398), signalés au §4.
