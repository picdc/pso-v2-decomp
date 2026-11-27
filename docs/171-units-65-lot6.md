# Phase 68 — lot 6 : unités sans fichier d'unité

Point d'étape : **lot terminé**. Six fichiers d'unité créés, 100 fonctions prouvées à l'octet,
2 unités complétées (`TAdDrawLineCtrl`, `TOCtrlDubchik`). Suite complète : 1 098 fichiers, 0 échec.
`check_proofs_symbols` : 0 contradiction.

Plage P8 du lot : P8.310 à P8.324. Compilateur : plug-in R3 (`// @compiler r3ide`) pour les six
fichiers. Aucun fichier partagé modifié.

## Bilan par unité

| Unité | Avant | Ajoutées | Après | Fichier |
|---|---|---|---|---|
| `TItemProUnit` | 2/15 | 11 | 13/15 | `tests/mwshc/units/TItemProUnit.cpp` |
| `TAdDrawLineCtrl` | 2/14 | 12 | **14/14** | `tests/mwshc/units/TAdDrawLineCtrl.cpp` |
| `TOCtrlDubchik` | 7/23 | 16 | **23/23** | `tests/mwshc/units/TOCtrlDubchik.cpp` |
| `TItemShootGun` | 5/24 | 18 | 23/24 | `tests/mwshc/units/TItemShootGun.cpp` |
| `TWindowDD_WS_Word` | 2/26 | 23 | 25/26 | `tests/mwshc/units/TWindowDD_WS_Word.cpp` |
| `TDeadSpot` | 16/38 | 20 | 36/38 | `tests/mwshc/units/TDeadSpot.cpp` |

Les deux unités complètes portent `// @unit` ; les quatre autres gardent `// @unit-partial`.

## Faits marquants

- **TItemProUnit** : la plage contient aussi les fonctions `dp_program_*` (8C17BC80..8C17BD80),
  écrites en `extern "C"` dans le même fichier. Leurs chaînes (« NarowBand », « maigo.bin », « .. »,
  « PSO ») sont lues par base 8C325208 + décalage : l'ordre des littéraux du fichier le reproduit.
  Les niveaux de technique passent par une méthode inline de la sous-structure (P8.310).
- **TAdDrawLineCtrl** : `new` dans une fonction inline n'inline plus `operator new` (P3.9) ; la
  fabrique des tâches est donc écrite dans la boucle de `spawn_line_tasks`.
- **TOCtrlDubchik** : la chaîne « MISS » est à +60 du pool de chaînes de l'unité ; définir les
  tables du modèle (`fs_obj_zombie_con.nj`, `bm_fs_obj_zombie_con.bml`) et le nom de la classe dans
  le fichier suffit à retrouver ce décalage. La comparaison de nom passe par un inline booléen
  (`movt`, P3.1). Les deux pointeurs `Vec3f *d = &dest; Vec3f *p = &pos;` fixent les registres du
  constructeur (dans cet ordre).
- **TItemShootGun** : constructeur `TItemShootModel` inline défini après sa fabrique (P8.312) ;
  destructeurs à trois niveaux avec `#pragma inline_depth(2)` (P4.24, complété) ; l'état tenu de
  l'arme est en +0xE4 (u16, comparé à 2).
- **TWindowDD_WS_Word** : fonctions définies dans l'ordre de l'image ; mwshc déplie seul celles qui
  précèdent leur appelant (`needs_scroll` dans `can_scroll`, `reset_cursor` dans `set_list`). Le
  déplacement du curseur passe par une méthode inline `move_cursor(d)` (P8.311) ; `switch` sur le
  résultat de `can_scroll` (P7.20).
- **TDeadSpot** : les fabriques `TDeadPtcl_create_with_particle` et `TRadPtcl_create_with_particle`
  sont écrites avant les constructeurs (P8.312) ; `TDeadPtcl` déplie le constructeur de `TRadPtcl`.
- Lecture de `mw_compare --diff` : les zéros relogés du pool compilé sont résumés en `...` par
  objdump et décalent les lignes ; comparer les suites d'instructions (P8.313).

## Impasses (formes conservées sans `@addr`)

- `TItemProUnit::update_equipped` (8C17BAE0, 38 octets) : fr0 et fr1 permutés (facteur de
  l'objet contre facteur du porteur). Essais : `*f < factor` direct, pointeur de sous-structure,
  `factor > s->factor`, local `cur`, local `f = factor` avant ou après le pointeur, méthode inline
  `raise(v)` (deux sens), accesseur inline `get_factor()`. Compilateurs `r3` et `mars` : pires.
- `TItemProUnit::get_item_data` (8C17BBBC, 64 octets) : l'image étend le résultat du slot 30
  (`exts.w`) avant `- 9`. Essais : slot `short` (aucune extension), `(short)v30()`, local `short`,
  `(short)(v30()) - (short)9`, inline `set_data_level(data, short)` : mwshc supprime toujours
  l'extension.
- `TItemShootParticle::set_particle` (8C1AC5D4, 78 octets) : `this`, `id` et le pointeur
  d'emplacement en r14/r12/r13 au lieu de r12/r13/r14. Essais : retours anticipés ou variable de
  résultat, test `variant >= 2`, sans pointeur local, pointeur déclaré en tête, fonction libre
  `extern "C"`.
- `TDeadSpot_Dark` constructeur (8C1081E4, 180 octets) : forme la plus proche avec une méthode
  inline `init_vertices(max_size)` (la taille arrive en fr4 comme dans l'image) ; restent fr1/fr3
  (centre x et z) permutés. Essais : local `m` en tête ou en dernier, `max_size` relu, pointeur,
  ordre des locales inversé, centre relu dans la boucle, produits séparés.
- Non tentées (taille) : `TDeadSpot` constructeur (8C107B18, 1 184 octets) et
  `TWindowDD_WS_Word::draw_texture` (8C216920, 812 octets, nombreux temporaires flottants sur la
  pile).

## docs/45

- Ajoutés : P8.310 (méthode inline d'une sous-structure), P8.311 (`x += -x` → `sub rN,rN`),
  P8.312 (fabrique qui appelle un constructeur que d'autres déplient), P8.313 (lecture de
  `--diff`, observé).
- Complété : P4.24 (trois niveaux de destructeurs, phase 68).

## Usage

Environ 230 appels d'outils, en une seule session (pas de mesure de jetons disponible dans le
sous-agent).

## Auto-contrôle (graine 2026)

20 fonctions tirées au hasard parmi les 100 `@addr` du lot, recompilées et comparées à l'image :
20/20 identiques à l'octet (`draw_line_task_release`, `~TItemShoot`, `get_cursor_word`,
`get_list_id`, `TRadPtcl` constructeur, `TAdDrawLine_set_depth`, `phase_rise_b`, `deactivate`,
`render` de `TWindowDD_WS_Word`, `reload_list`, `TItemShootModelRotZ` constructeur, `mark_focused`,
`free_list`, `spawn_explosion_particles`, `TAttackTrace_Polygon_create`, `TBreakUpMdl_create`,
`get_scroll`, `enemy_play_warp_in_effect`, `activate`, `~TItemShootGun`). Plages des en-têtes
`@hypothesis` relues contre le lot (quatre corrigées à la fin).
