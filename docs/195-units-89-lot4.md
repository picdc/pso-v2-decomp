# Phase 92, lot 4 : fonctions du jeu jamais tentées

Mission : 19 fonctions (~10,5 Ko) dont l'adresse n'apparaissait dans aucun fichier de `tests/mwshc/`.
Choix « ciblé » : pas de reprise d'impasse. Ordre : de la plus petite à la plus grande.

## 1. Bilan

- **9 fonctions prouvées** (1 400 octets), 2 quasi-correspondances (`near`, 1 328 octets).
- 6 fonctions passées : déjà déclarées impasse ou hors de portée par un document.
- 2 fonctions non tentées (usage) : 8C121E6C (1 514) et 8C048F80 (4 566).
- `tools/run_proofs.sh` : 1 335 fichiers, 0 échec ; `check_proofs_symbols.py -v` : 0 contradiction.

| Unité | Fichier | Fonction | Octets | Résultat |
|---|---|---|---|---|
| TOMineIcon02 | `units/TOMineIcon02.cpp` (nouveau, partielle) | 8C13E4B8 `spawn_explosion_particles` | 30 | prouvée |
| TOMineIcon03 | `units/TOMineIcon03.cpp` (nouveau, partielle) | 8C13E7A4 `spawn_explosion_particles` | 30 | prouvée |
| darkfalz | `units/darkfalz.cpp` (nouveau, partielle) | 8C1B39D0 `darkfalz_spawn_tenchu_furu` | 44 | prouvée |
| gap_8C26B124 | `units/gap_8C26B124.cpp` (nouveau, partielle) | 8C26B1F8 `tails_tail_wave_vertex` | 88 | prouvée |
| TOMineIcon04 | `units/TOMineIcon04.cpp` (nouveau, partielle) | 8C13EA90 `play_explosion_se` | 108 | prouvée |
| TObjEneMe1CanadinLeader | `units/TObjEneMe1CanadinLeader.cpp` | 8C0966F0 `state_dead` | 174 | prouvée |
| TCameraCtrl | `units/TCameraCtrl.cpp` | 8C0A19F8 `run_task` | 176 | prouvée |
| TCharaMaking | `units/TCharaMaking.cpp` | 8C034B20 `player_model_build_texture_names` | 332 | prouvée |
| unit_8C0C3A68 | `units/unit_8C0C3A68.cpp` | 8C0C428C `motion_key_interp_vec3_catmull_rom` | 418 | prouvée |
| TCMCharacter | `units/TCMCharacter.cpp` | 8C09C04C `chara_proportion_blend_vertices` | 648 | near |
| TFogCtrl | `units/TFogCtrl.cpp` | 8C121AFC `run_task` | 680 | near |

Aucune unité n'est devenue complète. Les cinq nouveaux fichiers sont `@unit-partial` (constructeurs,
destructeurs et `create` des icônes de mine déjà prouvés ailleurs).

## 2. Notes par fonction

- **Icônes de mine 02/03** : deux appels identiques `TParticleCtrl_spawn_once(&pos, 0x8E / 0x8D)` ;
  la constante (> 127) vient du pool et se recharge pour le second appel.
- **TOMineIcon04::play_explosion_se** : comme `TOMine::play_explosion_se`. La table de sauts a 16
  entrées : il faut `case 0:` et un `case 15: break;` vide (P7.25).
- **darkfalz_spawn_tenchu_furu** : `for (i = 0; i < 64; i++, pos++)`. Avec `pos++` dans le corps,
  les deux incréments sont inversés (P8.89).
- **tails_tail_wave_vertex** : `t = (z - -1.0f) / -7.0f` (fsub de la constante négative) ; forme
  directe, correspondance au premier essai.
- **CanadinLeader::state_dead** (slot 117) : ordre des cas 4, 3 (avec 1 et 2), 0, 5. Sans les cas
  vides 1 à 3, mwshc fait une chaîne `cmp/eq` au lieu de la table (P7.25). Le slot 114 rend un
  `long` (`has_no_members`). Champs ajoutés à `TObjEneDD_ST` : `texlist` +0x28, `entity_flags` +0x34.
  8C0129F4 est appelé sous son nom de `functions.csv` ; rien n'est tiré des dumps.
- **TCameraCtrl::run_task** : `cycle_target_player` (8C0A207C) et `reset_request_if_unlocked`
  (8C0A23AC) reçoivent `this` sans le lire (P2.52). Ces fonctions sont définies dans le fichier en
  `extern "C"` sans paramètre : je les déclare en plus comme méthodes, reliées par `@sym`. Le bloc
  mort sur la pile vient d'un tableau `Vec3f v[2]` (P8.1880).
- **player_model_build_texture_names** : pointeur local `d = s + 7` dans le bloc du test (P8.1882),
  `switch` pour les lettres testées, `for (…; i++, src++, t++)`. J'ai ajouté trois `short` à
  `VisualConfig` (+0x38, +0x3A, +0x3C), sans les nommer.
- **Catmull-Rom** : `float dt[2] = {1.0f, 1.0f}` est copié du gabarit 8C311A14. Les coefficients
  sont écrits dans l'ordre c0 à c3 (c'est l'ordre du pool). Il faut deux soustractions de types
  différents (P8.1881). J'ai changé l'étiquette de 8C0C40B8 en `_motion_key_interp_vec3` : le nom
  court désignait aussi `_motion_key_interp_vec3_catmull_rom` dans `mw_compare.py`.

## 3. Quasi-correspondances

- **8C09C04C `chara_proportion_blend_vertices`** : mw_compare signale un écart de 561 octets à
  partir de +0x14. Le prologue correspond (`e = lists[0]` avant la boucle vide de 3 tours), la
  structure aussi. Les registres des quatre curseurs sont tournés : dans l'image, d est en r9, s1
  en r12, s2 en r11 et s3 en r10. L'image garde aussi le type de sommet sur la pile (P8.1883).
  Formes essayées : aide inline à pointeur de sortie, deux ordres de déclaration, `rem = kind`
  avant la boucle intérieure, ordre des affectations des curseurs.
- **8C121AFC `TFogCtrl::run_task`** : le code compilé fait 764 octets, contre 880 dans l'image.
  L'image vide les pools après chaque `bra` de sortie de cas (P8.1385, P8.1540) ; une aide inline
  pour la table poussée ne déclenche rien. Hors pools, deux différences seulement : au mode 2, prev
  et transition sont en r6/r4 dans l'image (r7/r5 ici), et une lecture de couleur est avancée.
  `inv` déclaré avant `t` règle fr14/fr15.

## 4. Fonctions passées

- 8C0CD1A0 `SoloM::run_task`, 8C0CCD04 `Belt::run_task`, 8C0CCEE4 `Belt::render`, 8C0CCB60
  `mound_belt_scroll_uv` : impasses de docs/173 §3 (rappelées par docs/194).
- 8C0516EC `TObjEneLappy::on_death` : impasse P8.469 (docs/173, docs/174, docs/175).
- 8C04A718 `receive_player_attack_tail` : fragment sans prologue, « non compilable seul »
  (docs/185, docs/187, docs/188, docs/189).
- Non tentées (usage) : 8C121E6C `fog_entry_animate` (1 514 octets, même unité que la near de
  TFogCtrl, pools probables) et 8C048F80 `TObjAction_receive_player_attack` (4 566 octets ; avec sa
  queue 8C04A718, plus de 4,6 Ko).

## 5. permute.py

Un appel (`--jobs 2 --max-minutes 3`, sous `timeout`) sur 8C09C04C : 3 002 essais, meilleur écart
16 octets. La variante n'est pas naturelle : compteurs `_t` qui cassent les boucles. Seule piste
retenue : `cnt` en `short`, non confirmée. Le processus est terminé.

## 6. Patterns versés dans docs/45

- P8.1880 : écritures mortes gardées dans le premier élément d'un tableau local dont le second
  élément sort par adresse (prouvé).
- P8.1881 : écart u32 converti en flottant puis testé signé, deux soustractions ; gabarit `.data`
  d'un tableau local ; ordre du pool flottant (prouvé).
- P8.1882 : octet lu puis réécrit, pointeur local dans le bloc du test (prouvé).
- P8.1883 : résultat d'un `switch` gardé sur la pile (observé, non résolu).
- Confirmations : P7.25 (8C13EA90, 8C0966F0), P8.89 (8C1B39D0, 8C034B20), P2.52 (8C0A19F8).

## 7. Points à vérifier par l'agent principal

- `@sym 8C0A207C TCameraCtrl::cycle_target_player` et `@sym 8C0A23AC TCameraCtrl::reset_request_if_unlocked` :
  ce sont des alias de fonctions prouvées sous un nom C. Le contrôle ne signale aucune
  contradiction, mais ces deux noms ne doivent pas remonter dans les symboles.
- Nouveau global de preuve `chara_proportion` (8C47BB44, structure) : il recouvre
  `chara_proportion_cell`, `chara_proportion_weights` et `cm_eval_list_ptrs` de `globals.csv`
  (une seule base, P8.297). Ce symbole ne sert qu'à la near.
- `TObjEneMe1CanadinLeader.cpp` : la ligne `@hypothesis` donne encore la plage 8C0954C0-8C09679E.
- `symbols/proofs.csv` n'est pas mis à jour (consigne).

## 8. Auto-contrôle (graine 2026)

J'ai dressé une liste de 27 affirmations vérifiables de ce lot et j'en ai tiré 20 (graine 2026).
Chacune a été relue contre le code : mw_compare sur 8 fichiers, absence d'`@addr` sur les deux near,
octets 8C311A14 = (1.0, 1.0), table de sauts de 8C13EA90 bornée à 15, globale 8C4E92C8 lue puis
incrémentée. **Résultat : 20/20 conformes.**
