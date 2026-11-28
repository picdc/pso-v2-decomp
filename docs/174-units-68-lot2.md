# Phase 71, lot 2 : TOAttackableCol, TPhotonLine, TWindowBase, TObjCMSprCharSelBG

**Point d'étape** (fin de séance) : 4 unités traitées, **+38 fonctions** prouvées, aucune unité
complétée. TOAttackableCol 33/34, TPhotonLine 20/23, TWindowBase 21/28, TObjCMSprCharSelBG 32/33
(fichier neuf). Patterns P8.525 à P8.539 ; P8.420 confirmé.

## Bilan par unité

| Unité | Avant | Ajoutées | Après | Fichier |
|---|---|---|---|---|
| TOAttackableCol | 31/34 | +2 | 33/34 | `tests/mwshc/units/TOAttackableCol.cpp` |
| TPhotonLine | 17/23 | +3 | 20/23 | `tests/mwshc/units/TPhotonLine.cpp` |
| TWindowBase | 17/28 | +4 | 21/28 | `tests/mwshc/units/TWindowBase.cpp` |
| TObjCMSprCharSelBG (neuve) | 3/33 | +29 | 32/33 | `tests/mwshc/units/TObjCMSprCharSelBG.cpp` |

Les trois destructeurs de l'unité neuve restent dans `dtors.cpp` (non recopiés).

## Fonctions ajoutées

- **TOAttackableCol** : `TObjHexLine::render` 8C26284C (deux paires de points en tableau, P8.525),
  `TObjHexLine::update` 8C2629C4 (indice `* 3` dans une variable, P8.526 ; `case` 2, 1, 0 ;
  tableaux locaux inversés ; compteurs déclarés en tête).
- **TPhotonLine** : `TPhotonLine::run_task` 8C168008 (borne relue, P8.528), constructeur
  `TPhotonLineBlast` 8C1685C4 (P8.529 : paramètre `long owner`, membres par `PlayerPhotonChain *`),
  destructeur 8C168860 (du premier coup). Nouveaux champs de `TPhotonLineBlast` : enfant +0x20,
  indice +0x24, état +0x28, nombre +0x2C, position +0x30, puissance +0x44, emplacements +0x64,
  niveaux +0x74, partenaires +0x84.
- **TWindowBase** : `update_opening` 8C0DB670 (`TWindowBase_update_open_close` ; nom de méthode
  changé pour ne pas recouvrir l'étiquette de `close`, P8.532), `animate_rect` 8C0DB794 (P8.531),
  `overlaps_rect` 8C0DC924 (P8.530), `TWindowCtrlMain_mark_overlapped_windows` 8C0DCBE8 (définie
  avant `next_overlapping`, P8.420 ; impasse de la phase 70 levée).
- **TObjCMSprCharSelBG** (neuve) : `TObjCMIcon::run_task`, `::render`, `chara_making_icon_remap_alt`,
  `chara_making_hints_show_list`, `_hint_show`, `_hints_hide_all`, `chara_making_load_sprites`
  (P8.534, P8.535), `_release_sprites`, `draw_sprite_scaled_x`, `chara_making_draw_sprite_opaque`,
  `draw_sprite_unit_scale` (P8.536), `chara_making_draw_sprite` (P8.539), `draw_polygon_8C195FEC`,
  `cm_draw_binary_readout`, `cm_draw_proportion_binary_readout` (P8.533),
  `TObjCMSprCharSelBG_create` (constructeur inline, P8.538), `::run_task` (P8.537), `::render`,
  `_draw_polygon`, `_draw_polygon_8C1967DC`, `_draw_sprite_strip`, `_draw_side_panels`,
  `_draw_opening_bar`, `TObjBGLifeGame_create`, `_clear_grid`, `_randomize`, `_step_generation`,
  `::run_task`, `::render`.

## Impasses et formes essayées

- 8C2630E4 `sub6x91_handler` (TOAttackableCol) : de 42 à **16 octets** par `void *data` puis
  `if (!data) return; Cmd6x91 *cmd = (Cmd6x91 *)data;` (P8.527). Reste : dans `case 0`, l'image lit
  `hits_left` (décalage 0x358 gardé dans r4) avant `cmd->hits` ; mwshc lit `cmd->hits` d'abord.
  Formes : `cmd->hits < o->hits_left`, `(long)` des deux côtés, différence `> 0`, pointeur
  `long *h`, copie `long h`, copie `unsigned short n`, `!(a <= b)`, méthode inline `clamp_hits`,
  déclarations de `o` et `cmd` en tête. Pragmas de diagnostic (`scheduling`, `peephole`,
  `opt_propagation` : aucun effet ; `opt_common_subs` : pire). permute.py : 16 octets, 3 353 essais.
- 8C168A54 `TPhotonLine_spawn_photon_blast` : écrit (machine à trois états, six classes de souffle
  dans l'ordre 2, 3, 4, 0, 1, 5 comme `photon_blast_start`), **5 octets** : r0 et r1 échangés dans le
  calcul de `first` et `more`. Formes : `idx` local, `n` local, `last` local, ordre des déclarations,
  opérandes inversés, déclarations en tête, ternaires. permute.py : 5 octets, 3 575 essais.
- **Non tentées** (taille) : TPhotonLine `apply_blast_to_targets` 8C168D64 (1 082) et
  `photon_chain_register_blast` 8C169254 (672) ; TWindowBase `draw_frame` 8C0DB938,
  `draw_frame_row` 8C0DBB64, `TWindowAddition_draw_frame` 8C0DBCF0 et `_row` 8C0DBFCC,
  `draw_frame_free_height` 8C0DC158 et `_row` 8C0DC354, `window_draw_cursor_quads` 8C0DC508 ;
  TObjCMSprCharSelBG `_draw_polygon_8C196CA4` (1 324 octets, tables gardées par un octet statique).

## tools/permute.py

| Adresse | Résultat |
|---|---|
| 8C2630E4 | 16 octets, rien (3 353 essais) |
| 8C168A54 | 5 octets, rien (3 575 essais) |
| 8C196664 | 213 → 114 octets (variante illisible) ; la forme exacte trouvée ensuite à la main (`float s` local, ordre des locaux, P8.167) |

Aucune correspondance de permute.py intégrée.

## Points à vérifier par l'agent principal

- Ordre du fichier contre les adresses (P8.420) : `TWindowCtrlMain_mark_overlapped_windows` est
  définie avant `next_overlapping`.
- Noms : `update_opening` (8C0DB670) diffère du nom des symboles (`TWindowBase_update_open_close`) :
  l'étiquette `close__11TWindowBaseFv` serait ambiguë. Les fonctions C de TObjCMSprCharSelBG portent
  les noms de `function-names.csv` ; `chara_making_draw_sprite` est étiquetée par son symbole exact
  (`_chara_making_draw_sprite`), idem `_TObjCMSprCharSelBG_draw_polygon`.
- Variables : `cm_proportion_readout_bits` est lu sur 7 entrées (globals.csv : `u32[3]`) ;
  `chara_proportion_cell` est une structure (cellule puis trois flottants). Les gardes
  `cm_*_readout_init` sont écrites en code (pas en `static` local).
- Troncatures voulues : `unsigned char c = (long)(…)` (8C1967DC) reproduit les `mov.b` de l'image ;
  `x -= -20.0f` (P8.533) reproduit un `fsub` d'une constante négative.
- Variable non initialisée reproduite : `m` de `TObjHexLine::update` si les trois directions sont
  bloquées (comme l'image) ; `kinds` et `slots` de `TPhotonLineBlast` sont remplis par le constructeur.

## Vérifications

- `tools/run_proofs.sh` sur chacun des quatre fichiers : tout correspond ; suite complète : 1 182
  fichiers, 0 échec (10 412 fonctions recompilées).
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction ouverte (les nouvelles preuves ne sont
  pas encore dans `proofs.csv`).

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 38 ajoutées, relues contre leur étiquette, leur nom dans
`symbols/functions.csv` et le résultat de `mw_compare` : **20/20 conformes** (8C0DC924, 8C195F18,
8C197330, 8C1975AC, 8C0DB794, 8C195D98, 8C196608, 8C19647C, 8C195EEC, 8C195EE0, 8C196B8C, 8C1961EC,
8C1963D0, 8C19692C, 8C195DB4, 8C19688C, 8C19742C, 8C197800, 8C26284C, 8C168008). Seules
différences de nom : méthodes C++ contre noms `Classe_methode` de la table, sans changement de
rôle.
