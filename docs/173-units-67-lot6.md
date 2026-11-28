# Phase 70 — lot 6 : unités sans fichier d'unité

Point d'étape : **lot terminé** (reprise après une limite d'usage). Trois fichiers d'unité créés,
**76 fonctions** prouvées à l'octet, **1 unité complétée** (`TObjContainerBase`). Suite complète :
1 164 fichiers, 0 échec. `check_proofs_symbols` : 0 contradiction.

Plage P8 du lot : P8.495 à P8.497 utilisés (P8.498 à P8.509 libres) ; P8.326 complété.
Compilateur : plug-in R3 (`// @compiler r3ide`) pour les trois fichiers. Aucun fichier partagé modifié.

## Bilan par unité

| Unité | Avant | Ajoutées | Après | Fichier |
|---|---|---|---|---|
| `TObjEnePackBase_8C0E3A94` | 9/31 | 19 | 28/31 | `tests/mwshc/units/TObjEnePackBase_8C0E3A94.cpp` |
| `TObjContainerBase` | 25/62 | 37 | **62/62** | `tests/mwshc/units/TObjContainerBase.cpp` |
| `TWindowHelpItem` | 2/39 | 20 | 22/39 | `tests/mwshc/units/TWindowHelpItem.cpp` |

`TObjContainerBase` porte `// @unit` ; les deux autres gardent `// @unit-partial`.

## Faits marquants

- **TObjEnePackBase** (base des loups, requins, Dimedian ; vtable 8C272D20, 99 slots) : machine à
  états `phase` +0x30A appelée par `run_task` (fonctions non virtuelles 1 à 8). Presque chaque test
  de `phase` ou `phase_step` à un seul cas est un `switch` (P8.381), y compris imbriqué (`ai_idle`).
  `blocked_frames` +0x3A8 est non signé (correction 2^32 du `float`), `dest_move_frames` +0x17C
  signé. `search_target` : pointeur de groupe par un inline `parent_or_null()` (`tst ; bt ; bra`).
  `update_hit` : la branche `!entity_is_view_blocked` d'abord. `update_death` : `motion_frame < k`
  (opérandes dans cet ordre).
- **TObjContainerBase** (caisses, base 8C270240 et cinq filles) : réserve de chaînes 8C30B2F0 ; les
  neuf noms de fichiers des tables de modèles sont gardés en tête par une fonction de remplacement
  sans `@addr` (`container_base_pool_prefix`, comme en phase 69). Les noms de classes sont des
  variables (`static const char *` pour les filles) placées dans l'ordre du pool ; le nom
  `TObjContainerAbeItem` (8C30B1B8) n'est lu par aucun code (la création utilise le nom de base,
  P4.22). Créations : `new` avec constructeur en ligne (`this` sur la pile, P3.5). Chaque classe a
  ses deux modèles d'éclats `TObjChip` (0x4C octets, 8C30AFE8…8C30B2A4). Le fondu
  `TMaterialFadeAlphaSaved` (+0x35C) a son vptr en +0x14 (slots 6 et 7 autour du dessin).
- **TWindowHelpItem** : `#pragma auto_inline off` en tête de fichier (sinon `select_shown_item`
  est dépliée dans ses appelants ; réglage d'inlining de fichier, P4.35). Gestionnaire de page par
  pointeur de membre (`page_handler = 0` → copie de `__ptmf_null` ; `= &TWindowHelpItem::f` → copie
  d'une constante de 12 octets, 8C335BA8… ; appel `(this->*page_handler)()`, P4.15). Les parties de
  fenêtre sont lues dans des locales avant les écritures. Structure de statistiques locale à
  constructeur en ligne (`s0 = s1 = … = 0`, P8.76). `update_armor_stats` : P8.496.

## Impasses (formes conservées sans `@addr`)

- `TObjEnePackBase::update_idle` 8C0E404C (1 118 octets) : 16 octets d'écart dans le premier calcul
  d'angle (registre de 65536.0, place de `fldi0`). Essais : inline à booléen (P8.495, +32 octets),
  essais en clair (taille juste), angle calculé après les zéros, variable d'angle hoistée.
  `permute.py` : 3 263 essais, aucun gain.
- `TObjEnePackBase::update_chase` 8C0E4930 : 23 octets (ordre de préparation de la copie de `p` et
  de `return_step` avant `entity_follow_point`). Essais : distance avant le rayon, ordre des
  paramètres, locale en tête. `permute.py` : 3 017 essais, aucun gain.
- `TObjEnePackBase::update_near_target_flag` 8C0E5360 : 18 octets (r1/r3 échangés). Essais :
  `switch` (taille juste), copie locale des drapeaux, ordre des branches, locales par cas.
  `permute.py` : 3 503 essais, aucun gain.
- `TWindowHelpItem::set_equipped_item` 8C1D63AC et `set_item` 8C1D6438 : 8 octets (l'image compare
  l'identifiant à -1 par un registre et range le champ dans le délai). Essais : `unsigned long`,
  affectation dans la condition. `permute.py` (8C1D63AC) : 3 113 essais, aucun gain.
- `TWindowHelpItem::mag_lines_done` 8C1D79D4 (27 octets) et `compare_item_is_equipped` 8C1D7E7C
  (2 octets) : `permute.py` trouve une correspondance **seulement** sous `#pragma opt_propagation
  off` (P8.326) ; les formes sans pragma essayées (copies des drapeaux, pointeur de tableau local)
  restent à l'écart ; le pragma en tête de fichier casse cinq autres fonctions. Non retenues.
- `TWindowHelpItem::show_mag_photon_blast_page` 8C1D7A7C : l'image calcule `(slot + 1) << 2` sans
  replier la constante dans la base (forme proche, 159 octets décalés ; trois formes essayées).
- Non tentées (`TWindowHelpItem`) : `refresh` 8C1D64CC (558), pages de statistiques d'arme,
  d'armure, d'attributs, de résistances et de mag (8C1D6794, 6934, 6B88, 6CFC, 6EE8, 70FC, 7278,
  74F8, 7704, 78A4), disque de technique 8C1D7BFC.

## permute.py

Six lancements (`--jobs 2`, 3 minutes) : 8C0E5360, 8C0E404C, 8C0E4930, 8C1D63AC sans gain ;
8C1D79D4 et 8C1D7E7C : MATCH avec `opt_propagation off` seulement (non intégrés). Un lancement sur
8C1D7A7C (159 octets) a été arrêté (hors seuil de 30 octets).

## Points à vérifier par l'agent principal

- Noms : `TObjEnePackBase_update_8C0E4708` (approche, phase 2), `_update_8C0E4FD4` (touché,
  phase 7), `_update_8C0E4DD8` (attaque, phase 5), `_update_8C0E5224` (mort, phase 8) ;
  `TObjEnePackBase_update` 8C0E404C est l'attente (phase 1). Noms de test proposés :
  `update_move`, `update_hit`, `update_attack`, `update_death`, `update_idle`.
- Globales posées par `@sym` absentes de `globals.csv` : `container_hako_files` 8C30AF7C,
  `container_abecon_files` 8C30AFA4, `container_spheres` 8C30AFB4, modèles d'éclats 8C30AFE8,
  8C30B034, 8C30B084, 8C30B0D0, 8C30B120, 8C30B16C, 8C30B1BC, 8C30B208, 8C30B258, 8C30B2A4, noms
  8C30AFE0, 8C30AFE4, 8C30B080, 8C30B11C, 8C30B1B8, 8C30B254 ; `help_item_*_parts` 8C335474,
  8C335818, 8C335934, 8C335A44 ; `TWindowHelpItem_window_def` 8C335A68.
- `help_item_page_descriptor_table` (8C335BA8, `u32[37]`) est une suite de constantes de pointeurs
  de membres (13 triplets `{0, -1, f}`), pas une table.
- Le fichier de `TObjContainerBase` contient la fonction de remplacement `container_base_pool_prefix`
  et celui de `TWindowHelpItem` `help_item_pool_prefix` (sans `@addr`).

## Vérifications

- `tools/run_proofs.sh` : 1 164 fichiers, 1 164 conformes, 0 échec.
- `python3 tools/check_proofs_symbols.py -v` : 9 951 fonctions prouvées, 0 contradiction ; aucune
  ligne « À RELIRE » pour les trois fichiers.
- **Auto-contrôle** (graine 2026, 20 fonctions tirées parmi les 76) : 20/20 à l'octet (suite) ; 18/20
  ont le même nom que `symbols/functions.csv`, 2 ont un nom de position (8C0E4708, 8C0E4FD4, voir
  ci-dessus).
