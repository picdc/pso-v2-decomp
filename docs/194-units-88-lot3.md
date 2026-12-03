# Phase 91, lot 3 : grosses fonctions jamais tentées (12 unités)

Spec : `specs/090-target-1/`. Brief : grosses fonctions (plus de 200 octets) jamais tentées sur
douze unités. Consigne de l'utilisateur : seulement ce qui rend, pas de reprise d'impasse.

## 1. Bilan

8 fonctions prouvées, 5 286 octets (tailles de `mw_compare.py`, pool compris). Une quasi-correspondance
nouvelle (8C0A207C, 4 octets). Aucune unité complète.

| Unité | Prouvées | Octets | Near | Non tentées |
|---|---|---|---|---|
| TCameraCtrl | 8C0A0ED0, 8C0A1084, 8C0A126C, 8C0A17AC | 2 132 | 8C0A207C | - |
| TBoss2Tentacle | 8C14269C, 8C143070 | 1 060 | - | 8C1428C4 ; 8C142410 (near ancien) |
| TWindowKeyBoardHard | 8C1E103C | 860 | - | 8C1E0A30 |
| TAdDialing | 8C0EB428 | 1 234 | - | 8C0EB8FC, 8C0EAA9C (anciens) |
| TWindowDD | - | - | - | 8C20AD64, 8C20BFE0, 8C20C89C |
| TWindowFukidasi | - | - | - | 8C0DF510, 8C0E0E2C, 8C0E078C |
| TItemWeapon | - | - | - | 8C076948, 8C076E50, 8C077880, 8C076A54 |
| TObjCMAssignMenu | - | - | - | 8C099360, 8C09A294 |
| TPhotonLine | - | - | - | 8C168D64, 8C169254 |
| TCMCharacter | - | - | - | 8C09C04C, 8C09C2F8 |
| TBoss4Type1 | - | - | - | 8C1B3BAC, 8C1B46CC |
| TWindowKeyBoardBase | - | - | - | 8C1E1FD4, 8C1E1938, 8C1E1B68, 8C1E23AC |

Le brief se trompe sur deux points. Plusieurs fonctions ont déjà une forme écrite : 8C076948 et
8C076E50 (impasses de la phase 73), 8C077880 (premier jet de la phase 74), 8C0DF510 et 8C0E0E2C
(docs/157), 8C09A294 (14 octets, P8.740), 8C142410, 8C0EB8FC, 8C0EAA9C, et les quatre de
TWindowKeyBoardBase (premiers jets de docs/176). Elles ne sont pas reprises (consigne). Certaines
tailles sont fausses : 8C1E103C fait 860 octets (brief : 462), 8C20AD64 fait 1 228 octets (brief : 540).

## 2. Par unité

### TCameraCtrl (`tests/mwshc/units/TCameraCtrl.cpp`)

- 8C0A0ED0 `camera_apply_behavior_goal` (436) : copie de l'œil et de la visée du mode vers le but
  du contrôleur ; si le mode est forcé (bits 4 ou 8), copie aussi vers la position courante. Champ
  +0xB4 nommé `fov` (angle de vue ; bit 0x40 posé s'il change). Premier jet juste.
- 8C0A1084 `TCameraModeBase::apply_view` (480) : vecteur visée - œil, garde contre la longueur nulle,
  angles (`camera_dir_to_angles` 8C0A5138), `njTranslateCameraPosition` par différence, visée plus
  décalage de tremblement, puis écran et clipping si le bit 0x200 est posé. Premier jet juste.
- 8C0A126C `TCameraModePlayer::check_occlusion` (628) : dans la plage de l'unité. Deux réglages :
  la cible relue à chaque usage sauf pour la vitesse, prise par deux pointeurs (P8.1820) ; vecteurs
  de pile déclarés `dir, from, d, a, b` (P8.1620). Constantes 0.25, 13.0 et 2.0.
- 8C0A17AC constructeur de `TCameraCtrl` (588) : `this` en pile (P3.5), onze modes créés par la
  table `camera_mode_factories` (8C30ED54). Trois écritures au même champ +0x80 (P8.1824). Le champ
  +0x8C est un entier : `view_block` réduit à 9 flottants et `f_008C` ajouté.
- 8C0A207C `camera_cycle_target_player` : near, 4 octets de moins (P8.1825). Le reste est juste :
  `camera_set_target_player` déplié, prédicat inline du type de joueur (`cmp/eq ; movt`, P7.31),
  locales `p, n, idx` dans l'ordre des registres.

### TBoss2Tentacle (`tests/mwshc/units/TBoss2Tentacle.cpp`)

- 8C143070 `render` (516) : `switch (state)` à table (cas 0 ; 1, 4, 5 ; 2 ; 3). Le cas 3 recopie
  positions et angles des nœuds dans le modèle 8C4EA9AC avant `njCnkSimpleDrawObject`. Champs
  +0x144..+0x14C regroupés en `Vec3 base_pos`. Premier jet juste.
- 8C14269C `compute_segments` (544) : parabole des nœuds, angles relatifs par `atan2f`, longueurs
  par `njSqrt`, puis mélange avec la pose de repos. Trois réglages : `long j = i + 2;` (P8.1821),
  `6.283184f` (P8.1030), `dy * dy + dx * dx` (P8.840).
- 8C1428BC `update_stub` : déjà prouvée dans `families_p9.cpp`, définie ici sans `@addr`.
- 8C1428C4 `run_task` (1 440) : non tentée (budget).

### TWindowKeyBoardHard (`tests/mwshc/units/TWindowKeyBoardHard.cpp`)

- 8C1E103C `keycode_to_char` (860) : `switch` sur la langue du clavier (octet +14 de 8C42D7EC). Trois
  réglages : blocs dans l'ordre `case 1, 7, 5, 4, 3, default` (P8.1625) ; `k <= 29` (`cmp/hs` avec
  29) ; locales `shift, f, m` déclarées puis `f` initialisée (registres r1/r3) ; fin
  `if (base->input_flags & 1) { … return 2/0; } return 1;`. 18 tables d'octets ou de mots
  déclarées (dont 8C2FD9A8 = `text_input_dakuten_table + 0x38`, sous un nom local).
- 8C1E0A30 `dispatch_special_key` : non tentée. Elle remplit une table statique locale de plus de
  vingt pointeurs de membres (garde de statique) : il faudrait déclarer et nommer toutes les méthodes
  visées. Coût élevé, gain incertain.

### TAdDialing (`tests/mwshc/units/TAdDialing.cpp`)

- 8C0EB428 `online_connect_error_dialog` (1 234) : boucle d'attente de l'erreur de connexion
  (lecteur GD, textes d'erreur 8 à 11, trois quadrilatères, touches de sortie). Trois réglages :
  `Quad q[3]` (P8.1823), `switch (gdFsGetDrvStat())` pour 6, 7, 9 (P8.1801), sorties par `break` et
  `return 0;` après la boucle (P8.1822). Déclarée aussi dans `game_mode_online.cpp` (sans corps).

### Unités sans essai

- TWindowDD 8C20AD64 (1 228 octets réels) : switch de langue, cinq fichiers, allocations, puis calculs
  flottants des barres ; une dizaine de globales 8C515D18..8C515D24 à déclarer. Non tentée (budget).
  8C20BFE0 et 8C20C89C (1 782 et 3 068) : non tentées.
- TItemWeapon 8C076A54 `fire_shot` (840) : vecteurs de pile, cible touchée, paquet d'attaque. Non
  tentée (budget).
- TPhotonLine 8C169254 : tableaux de pile de 16 mots, aide inline `get_blast_type` appelée deux fois
  par terme. Non tentée. 8C168D64 : non tentée.
- TCMCharacter 8C09C04C et 8C09C2F8 : conversions de bits flottant ↔ entier par aides inline (P6.10),
  pointeurs de liste de sommets. Non tentées.
- TBoss4Type1 8C1B3BAC (constructeur, plus de 1 100 octets réels) et 8C1B46CC : copies de vecteurs
  de pile, recherches de cases dépliées. Non tentées.
- TObjCMAssignMenu 8C099360 (1 426), TWindowFukidasi 8C0E078C (1 390, même schéma que 8C0E0E2C qui
  est une impasse) : non tentées.

## 3. Patterns versés dans docs/45

- P8.1820 : deux pointeurs sur des sous-vecteurs, un `add` par composante (prouvé).
- P8.1821 : `long j = i + 2;` garde `add #2 ; mul.l` (prouvé).
- P8.1822 : boucle infinie quittée par `break`, `return 0;` commun après la boucle (prouvé).
- P8.1823 : quadrilatères locaux en tableau, adresses hissées (prouvé).
- P8.1824 : constructeur à `this` en pile, écritures répétées gardées (prouvé).
- P8.1825 : dernier test de zone en `tst ; bf ; bra fin` (observé, non résolu).

Confirmés sans nouvel identifiant : P8.1620 (pile), P8.1625 (ordre des blocs), P8.1801 (`switch` à
`cmp/eq ; bt`), P8.1030 (2π), P7.31 (prédicat inline), P3.5 (`this` en pile).

## 4. permute.py

Un appel : 8C0A207C, `--jobs 2 --max-minutes 3`, 3 000 essais en 162 s, meilleur écart 176 octets
(le score compte les octets décalés). Aucune correspondance.

## 5. Points à vérifier par l'agent principal

- 8C0A126C est une méthode de `TCameraModePlayer` prouvée dans `TCameraCtrl.cpp` (plage de l'unité).
  `TCameraModePlayer.cpp` la déclare seulement (`@sym`) : pas de doublon d'`@addr`.
- `TCameraCtrl` : `view_block` passe de 10 à 9 flottants et `f_008C` (entier) est ajouté ; champ
  +0xB4 nommé `fov`. À reporter dans les layouts si l'agent principal les régénère.
- `TBoss2Tentacle` : `_pad_0144`, `f_0148`, `_pad_014C` remplacés par `Vec3 base_pos` (+0x144,
  argument de `njTranslateEx` dans `render` ; `base_pos.y` lu par `compute_segments`).
- Noms locaux nouveaux sans entrée dans symbols/globals.csv : 8C30ED04 (`camera_occlusion_axis_body`),
  8C2FD9A8 (`kbh_jp_table`), 8C2FE26C / 8C2FE2D2 / 8C2FE338 (`kbh_table_lang7_*`). 8C30ECF8 s'appelle
  `TCameraModePlayer_check_occlusion_zero_vec3` dans symbols (nom local `camera_occlusion_axis_view`).
- symbols/proofs.csv non mis à jour (consigne).

## 6. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : 1 324 fichiers, 0 échec, 0 erreur ; 13 976
  fonctions recompilées à l'octet.
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction (13 935 fonctions prouvées).

## 7. Auto-contrôle (graine 2026)

20 lignes `@sym` / `@addr` tirées au hasard (`random.seed(2026)`, `random.sample`) parmi les 59
ajoutées, relues contre symbols/functions.csv, symbols/globals.csv et les relocations vérifiées par
`mw_compare.py`. Résultat : 20/20 cohérentes. 18 portent le nom de symbols ou son nom court
(`njRotateY` pour `r11.libninja.a._njRotateY`, `check_occlusion__17TCameraModePlayerFv` pour
`TCameraModePlayer_check_occlusion`, `__ct__11TCameraCtrlFP7TObject` pour `TCameraCtrl_ctor`,
`update_stub` pour `TBoss2Tentacle_update_stub`). Une (8C30ED04) n'a pas d'entrée dans globals.csv :
son adresse est vérifiée par la relocation de 8C0A126C (13/13). Aucune erreur trouvée.
