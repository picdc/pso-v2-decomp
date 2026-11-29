# Phase 77, lot 2 : TObjEneRe4Bit (neuve), TObjEneMe1Canadin (suite)

Spec : `specs/076-units-92/`. Sources écrites d'après le désassemblage DC, sans script headless.
Compilateur `r3ide`, `-O4`.

## 1. Bilan par unité

| Unité | Avant | Après | Gain | Fichier |
|---|---|---|---|---|
| `TObjEneRe4Bit` (8C0C7B40-8C0CB5C4) | 23/84 | **83/84** | 60 | `tests/mwshc/units/TObjEneRe4Bit.cpp` (neuf, `@unit-partial`) |
| `TObjEneMe1Canadin` (8C090620-8C095390) | 23/56 | **47/56** | 24 | `tests/mwshc/units/TObjEneMe1Canadin.cpp` (suite) |

Total : 84 fonctions prouvées. `symbols/proofs.csv` n'est pas mis à jour (consigne).

### TObjEneRe4Bit

- L'unité contient deux unités de traduction : le bit (`TObjEneRe4Bit`, vtable 8C271DF0, 0x42C
  octets) et le sorcier (`TObjEneRe4Sorcerer`, vtable 8C271FB8, 0x4B8 octets). Chacune a sa réserve de
  chaînes (8C3120F8 et 8C31221C).
- Bit (31) : création ×2, constructeur, paramètres, destructeur, tâche, `on_death`, `on_hit`, sphères,
  disponibilité, accesseurs, demandes de technique / d'apparition / de disparition, tangibilité,
  `reset_to_anchor`, fondu, aiguillage, six états, rendu.
- Sorcier (29) : `load_params`, chargement et libération, constructeur, destructeur, tâche, `on_hit`,
  centre, sol (×2), `pick_visible_target`, `move_with_bits`, `make_intangible_with_bits`, ancres des
  bits, `cast_technique`, aiguillage, les dix états, rappel de nœud, rendu, rendu d'édition.
- Seule reste `init_enemy_params` 8C0C901C (`near`, §2).
- Disposition du fichier : sorcier d'abord (ordre des adresses), bit ensuite (P8.1001) ;
  `#pragma inline_depth(2)` des états du sorcier jusqu'à la fin de sa section (P8.1002).

### TObjEneMe1Canadin

- Nouvelles (24) : chargement 8C090620, constructeurs 8C090878 et 8C090910, destructeur 8C090D64,
  tâche 8C090DF8, `approach_hover_height` 8C0910EC (ancienne impasse levée, P8.1003), lueur
  8C0912F8 et 8C09141C, `canadin_discharge_strike` 8C091558, aiguillage 8C09159C, états
  `start` 8C091708, `appear` 8C0917E8, `idle` 8C091964, `v116` 8C091F84, `return_to_spawn` 8C094224,
  `ram_attack` 8C0946AC, `dying` 8C094940, `move_to_point` 8C094A88, `dead` 8C094CB4,
  `phase_debug_motion_cycle` 8C094DA8, `hover_bob` 8C094E30, rappel de nœud 8C094F18,
  `update_edit_mode` 8C095314, `render_edit_mode` 8C095390.
- Restent (9) : `init_enemy_params` 8C0909E4 (588 octets, non tentée), états longs 8C091B34,
  8C092138, 8C0927F4, 8C0931C0, 8C093D80, 8C0943E8, 8C094FCC (non tentés), `find_alternate_target`
  8C0911C4 (impasse connue, non reprise).
- Réglages : `#pragma auto_inline off` / `reset` autour d'`approach_hover_height`, copie `inline`
  pour `state_ram_attack` (P8.1004) ; réserve de chaînes reconstituée par une fonction sans `@addr`
  (`canadin_pool_prefix`, P1.7) pour le décalage 0x148.

## 2. Impasses et formes essayées

- **8C0C901C** `TObjEneRe4Sorcerer::init_enemy_params` : 21 octets. L'image calcule l'identifiant et
  le numéro des deux bits dans r6/r7, puis les copie dans r12 (id2) et r13 (k2) avant l'appel ; ici k
  va directement dans r12. Essais : `f_0020 + 2` contre `id + 1`, `id++`, ordre des locales et des
  incréments, `short b` commun. permute.py : 3 000 essais sans gain. Recherche ciblée : 756 variantes
  (types `long`/`short`/`unsigned short`, 7 formes, 3 ordres) ; meilleur 21 octets
  (`unsigned short id`, P8.1006).

## 3. Patterns versés dans docs/45

P8.1000 à P8.1007 (plage P8.1000-P8.1019), avec lignes d'index :

- P8.1000 boucle sur les enfants : appeler la méthode courte dépliée (prouvé).
- P8.1001 deux unités dans un fichier : l'unité appelée définie après (prouvé).
- P8.1002 compteur de reciblage inline : une sortie et `inline_depth(2)` (prouvé).
- P8.1003 champ lu avant l'écriture d'un drapeau, relu après la comparaison (prouvé ; lève 8C0910EC).
- P8.1004 aide dépliée chez un seul appelant : copie `inline` (prouvé, réglage).
- P8.1005 locales d'un second bloc en registres croissants (prouvé ; nuance P8.406).
- P8.1006 identifiant `f + 1` en `unsigned short` (observé, `near`).
- P8.1007 branche courte d'abord sous une condition niée (prouvé).

Confirmés sans nouvel identifiant : P7.13 (ordre des `case` : 4, 3, 0, 5 dans presque tous les
états), P8.420 (ordre des définitions), P1.7 (réserve de chaînes, deux fois), P8.962, P7.5 (copie de
structure `StrikeDef`), P3.10 (`max_hp / 4` par `__l_divs`).

## 4. permute.py

| Fonction | Essais | Résultat |
|---|---|---|
| 8C0C901C | 3 001 (160 s) | 21 octets, sans gain |

Plus une recherche ciblée par script (756 compilations, §2).

## 5. Points à vérifier par l'agent principal

- Noms de méthodes provisoires : `v116`/`v115`/`v117` (slots 115-117 de la Canadine),
  `state_dead` (8C094CB4), `check_floor` (slot 107), `check_orders` (slot 113), `TargetSlot` /
  `TargetList` (+0x434 du sorcier), `StrikeDef`. Globales nommées ici sans entrée dans
  `globals.csv` : `re4_bit_spheres` 8C3120C4, `re4_bit_variant_params` 8C3120A8, `re4_bit_shadow_size`
  8C3120F4, `sorcerer_bml_desc` 8C312188, `sorcerer_spheres` 8C31212C, `sorcerer_motions` 8C312198,
  `sorcerer_variant_params` 8C312110, `sorcerer_scroll_uv_state` 8C480508 (le CSV y met
  `mound_belt_scroll_uv_state`), `canadin_uv_state` 8C47A934, `canadin_work_2..5` 8C47A924-930,
  `canadin_strike_def` 8C290518, `canadin_ram_def` 8C29052C, `canadin_blink_patterns` 8C30C4A8.
- `check_proofs_symbols` : 0 contradiction ; aucun « À RELIRE » nouveau de ce lot
  (8C091F84 renommé `v116`).
- Le réglage P8.1004 (copie inline) est un artifice : la vraie source d'origine reste à trouver.
- `TObjEneRe4Sorcerer_load_params` est dans l'unité du bit (8C0C7B40) mais porte le nom du sorcier.

## 6. Vérifications

- `tools/run_proofs.sh` : 1 218 fichiers, 0 échec, 0 erreur.
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction.

## 7. Auto-contrôle (graine 2026)

20 fonctions tirées au hasard parmi les 94 `@addr` des deux fichiers, recompilées et comparées au
nom de `symbols/functions.csv` : **20/20 MATCH**, nom cohérent pour 20/20 (`select_variant` pour
`canadin_select_variant`, rôle identique).
