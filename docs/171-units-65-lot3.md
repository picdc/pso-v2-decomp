# 171 — Phase 68, lot 3 : unités sans fichier d'unité

**Point d'étape (fin de lot)** : six fichiers d'unités créés, **71 fonctions prouvées à l'octet**,
**3 unités complétées** (`scroll`, `TOChatSensor`, `TOSensor`). Suite complète : 1 098 fichiers,
0 échec. `check_proofs_symbols` : 0 contradiction. Rien n'est commité.

Branche `phase68-units-3`, worktree `wt/p68-3`. Compilateur : `// @compiler r3ide` pour les six
fichiers (aucun essai de `mars` ou `r3` n'a été nécessaire).

## Résultats par unité

| Unité | Avant | Ajoutées | Après | Fichier |
|---|---|---|---|---|
| `scroll` | 2/3 | 1 | **3/3** (complète) | `tests/mwshc/units/scroll.cpp` |
| `TOChatSensor` | 5/20 | 15 | **20/20** (complète) | `tests/mwshc/units/TOChatSensor.cpp` |
| `TOSensor` | 9/20 | 11 | **20/20** (complète) | `tests/mwshc/units/TOSensor.cpp` |
| `TObjEneDD_ST_8C05C01C` | 2/24 | 20 | 22/24 | `tests/mwshc/units/TObjEneDD_ST_8C05C01C.cpp` |
| `TWindowSubCustomEquip` | 2/21 | 15 | 17/21 | `tests/mwshc/units/TWindowSubCustomEquip.cpp` |
| `str_csnVector` | 9/21 | 9 | 18/21 | `tests/mwshc/units/str_csnVector.cpp` |

Total : +71 fonctions, environ 12 000 octets de code.

- **`scroll`** : `scroll_bar_draw` (8C19A130). Il fallait calculer l'abscisse avant la profondeur
  (P8.265).
- **`TOChatSensor`** : capteur de discussion, son dossier `TOChatSensorFolder` et la barre de
  téléchargement `TDLGraph` (constructeurs, tâches, rendus, mots clés, envoi 6x93, fil de quête).
  Les constructeurs inline sont évités en définissant `TDLGraph::TDLGraph` après son appelant
  (P3.9). `dl_graph_show_progress` suit P7.10 (`if (a || b) return;`). Le rendu suit P8.266.
- **`TOSensor`** : base `TOSensor` (déclenchement, envoi 6x05, sons par zone) et
  `TOSensorAncient01` (constructeur, actifs, rendu, montée, lueur pulsée). Le constructeur de
  `TOSensor` est entouré de `#pragma auto_inline off` / `reset` pour rester un appel. Les deux
  `switch` de sons déclarent les cas vides 0..2 et 11..15 (table de 16 entrées).
- **`TObjEneDD_ST_8C05C01C`** : constructeur (celui de `TObjEneDD` est inline dans la classe),
  cible (identifiant, entité, point, direction), recherche et vérification périodiques, rotation,
  quatre déplacements avec sol, mise à jour. Il faut `#pragma inline_depth(4)` (P8.274).
- **`TWindowSubCustomEquip`** : constructeur, tâche, rendu, validation, sélecteur, parties sur le
  cercle, emplacements, palette, curseur, index. Les accesseurs inline `row()` et `get_icon()`
  sont nécessaires (P8.267). Les déclarations viennent de `TWindowSubCustomSelect.cpp`.
- **`str_csnVector`** : `csnVector`, `csnVecterUnder`, `csnVectorUnder`, `csnLookAt`, les quatre
  collectes de cellules et le test point / segment en XZ.
  - Le pool de chaînes 8C2EDDB0 contient `"csnVectorAll()"`, qu'aucune fonction de l'image
    n'utilise. Une fonction de remplacement **sans `@addr`** (`csn_vector_all_pool_slot`) garde
    sa place, et les déplacements dans le pool (`add #27`, `add #44`) sont vérifiés par
    `@sym @stringBase0`. **À valider par l'agent principal** : on peut aussi retirer cette
    fonction, `@sym @stringBase0` et les déplacements resteraient alors masqués.

## Impasses (formes conservées sans `@addr`)

| Fonction | Écart | Formes essayées |
|---|---|---|
| 8C05C54C `TObjEneDD_ST::check_target_visible` | 9 octets : dans la branche sans test de vue, les drapeaux des deux tests inline sont dans r11 / r12 au lieu de r12 / r11 | 8 : `entity_valid` en deux niveaux ou en un, ordres de déclaration `ok` / `alive`, locale `t` à l'entrée ou dans la branche, accesseur membre `target_valid()`, profondeurs 2 / 3 / 4 |
| 8C05C638 `check_target_visible_or_any` | 9 octets, même écart (corps de la précédente inliné) | suit la précédente |
| 8C198244 `TWindowSubCustomEquip::assign_palette_slot` | 6 octets : type de l'entrée et type de l'objet dans r3 / r1 au lieu de r1 / r3 | 5 : sans cast, `(unsigned short)` à gauche ou à droite, accesseur `get_type()`, locale |
| 8C19804C `place_part_triplet` | 12 octets : les alphas des deux parties sont dans r3 / r0 au lieu de r0 / r3 avant le `mul.l` | 7 : ordre des opérandes, casts `unsigned char` / `unsigned long`, accesseur `alpha()` dans les deux sens ; ordre des déclarations `i` / `c` / `p` / `q` corrigé au passage |

Fonctions non tentées (taille et temps) :

- `TObjEneDD_ST` : aucune (seulement les deux impasses).
- `TWindowSubCustomEquip` : `handle_input` (8C197BA8, 406 octets) et
  `action_palette_clear_matching_entries` (8C198330, 368 octets).
- `str_csnVector` : les trois tests de polygones `csn_lookat_test_cell_polys` (8C011744, 476),
  `csn_vector_test_cell_polys` (8C011960, 492) et `csn_under_test_cell_polys` (8C011B94, 586). Ce
  sont des produits vectoriels sur des triangles, avec des sorties en globales 8C4800A0..8C480128.

## Patterns versés dans docs/45

**P8.265 à P8.274** (dix patterns, tous prouvés), ajoutés à l'index rapide et en fin de section 8 :

- P8.265 : ordre des affectations et des déclarations des flottants conservés ;
- P8.266 : argument flottant calculé dans une variable avant l'appel ;
- P8.267 : accesseurs inline de ligne et de champ ;
- P8.268 : facteur commun nommé (`t *= k`) ;
- P8.269 : `case N: default:` ;
- P8.270 : `(a - b) & 0xFFFF` contre un cast en `unsigned short` ;
- P8.271 : inline booléen, drapeau contre `r0` matérialisé ;
- P8.272 : paramètre pointeur utilisé comme curseur ;
- P8.273 : `!(++n < K)` ;
- P8.274 : `#pragma inline_depth(4)` pour des inline booléens imbriqués.

Les identifiants P8.275 à P8.279 sont restés libres. Déjà décrits ailleurs, donc pas repris :

- `>= 2` contre `> 1` (P8.64) ;
- `if (a || b) return;` (P7.10) ;
- définition après l'appelant pour éviter l'inlining (P3.9) ;
- côté de la comparaison flottante (P8.51), ici `c->r * c->r >= d` ;
- `switch (u16)` ressorti en `unsigned short` (comme dans `TOSwitchTimer`).

## Enseignements

- Le plug-in `r3ide` a suffi partout. Les 71 fonctions prouvées l'ont été avec trois formes ou moins
  chacune, sauf les quatre impasses.
- **Ordre des affectations** : pour des flottants conservés, changer l'ordre des affectations ou
  celui des déclarations est le premier levier (P8.265). Les deux ne sont pas interchangeables.
- **Unités regroupant deux fichiers d'origine** : `TOSensor` et `TOChatSensor` ont chacune deux
  pools de chaînes (TOSensor 8C3220BC et TOSensorAncient01 8C3220EC ; TOChatSensor 8C34D490 et
  TDLGraph 8C34D4EC). Les noms et chaînes du second pool sont déclarés `extern`, avec un
  déplacement dans un tableau de chaînes (`sensor_ancient01_strings + 86`,
  `dl_graph_strings + 9`). Le code correspond, et les déplacements restent vérifiés.

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 71 (`random.seed(2026)`), recompilées une à une, et nom de
`functions.csv` relu : **20/20 identiques**, noms conformes au rôle. Fonctions tirées :

- 8C011214, 8C011308, 8C0113BC, 8C01154C, 8C011E10 ;
- 8C05C130, 8C05C438, 8C05C500, 8C05C518 ;
- 8C15CCF8 ;
- 8C197A7C, 8C197B58, 8C197E64, 8C197F50 ;
- 8C19A130 ;
- 8C268F60, 8C268FF4, 8C26905C, 8C269354, 8C2694C8.

Aucune des 71 adresses n'est en double avec un `@addr` d'un fichier partagé.

## Points à vérifier par l'agent principal

- `proofs.csv` : 71 lignes à ajouter (6 fichiers).
- Les fonctions sont des méthodes (`Classe::méthode`) aux noms tirés de `functions.csv` (préfixes
  retirés). Pour `TObjEneDD_ST`, les quatre `enemy_turn_and_move_*` sont écrites comme méthodes
  `turn_and_move_*` de `TObjEneDD_ST` (`this` est bien l'ennemi). `check_proofs_symbols` pourrait
  les classer « même rôle ».
- La fonction de remplacement de `str_csnVector.cpp` (voir plus haut).
- docs/45 : dix sections nouvelles juste avant « ## 9. Limites connues », et dix lignes d'index
  après celle de P8.223.
