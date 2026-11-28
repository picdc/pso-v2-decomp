# Phase 71, lot 1 : TItemLoad, TObjEneLappy, TWindowKeyBoardSoft (reprises), TBoss4Uro (neuve)

## Point d'étape (fin du lot)

- **TBoss4Uro** (neuve) : `tests/mwshc/units/TBoss4Uro.cpp` créé, **+28 fonctions**, unité
  **complète (32/32)**, en-tête `// @unit`.
- **TItemLoad** : +1 fonction (8C194428), **37/38**. Reste 8C193D60 (5 octets).
- **TObjEneLappy** : +5 fonctions (8C050480, 8C050700, 8C0509C4, 8C050D10, 8C05122C), **29/31**.
  Restent le constructeur 8C04FE4C (776 octets, non tenté) et `on_death` 8C0516EC (P8.469).
- **TWindowKeyBoardSoft** : 15/20, rien de neuf (8C1E01F8 essayé ; trois grosses non tentées).
- Total : **+34 fonctions**, 1 unité complétée. Patterns : P8.510 à P8.515 dans docs/45 (et
  P8.423 mis à jour).
- Suite complète : 1 182 fichiers, 0 échec (10 408 fonctions recompilées).
  `check_proofs_symbols -v` : 0 contradiction ; seules lignes « à relire » des fichiers du lot :
  `load_prs_file` et `prs_file_free` (déjà connues, P8.422).

## TBoss4Uro (8C1BB63C-8C1BD3B0)

- Trois classes : `TBoss4Zako` (vtable 8C280894, 0x3E0 octets), ses filles `TBoss4Uro` (8C280728,
  0x3EC) et `TBoss4Bishi` (8C2805BC, 0x3E0). Base `TObjEnemy` (constructeur 8C012008, destructeur
  8C0120F4, `init_from_record` au slot 88).
- Tables d'états : statiques locales de pointeurs de membres (P4.17), avec des entrées nulles pour
  `TBoss4Uro` (`{0, 0, follow, sink, drop}`) et `TBoss4Bishi` (`{rise, 0, fly_straight, sink, 0}`).
- Ordre du fichier = ordre des adresses. Il explique seul les appels et les dépliages : le
  destructeur de `TBoss4Zako` est déplié dans ceux des filles ; `TBoss4Bishi::notify_parent_killed`
  (8C1BCFB0) est appelé par `on_death` (défini avant) mais déplié dans `run_task` et
  `state_fly_straight` (définis après) ; `darkfalz_zako_touch_attack` reste appelé (trop gros).
- Formes notables :
  - `if ((pos.y += k) > 6.0f)` : la comparaison sur la valeur rangée, sans relecture (P8.511).
  - `long id = target_player_id; if (id == 0xFFFF)` (8C1BC9D4) : la copie locale fixe les registres
    de la comparaison et garde 0xFFFF pour la branche `else` (trouvé par `tools/permute.py`, 708
    essais, puis simplifié à la main ; P8.512).
  - `if (a || b) return;` pour `bf suite ; bra fin ; nop` (P7.10 confirmé, 8C1BC2E8, deux fois).
  - Constructeur de `TBoss4Zako` : `short` lu une fois et passé à deux inlines `(short i, …)`
    (chargement et rangement de `map_enemy_states`) ; pointeurs locaux `e = &effect_pos` puis
    `p = &pos` pour les copies de position ; `if ((particle_ctrl = create()) != 0)` (P8.513).
  - Appel virtuel au slot 25 du joueur : `take_touch_hit(src, 0, HitInfo h)` (structure de 8 octets
    par valeur sur la pile ; le `0` de r6 est un argument).
  - Comparaisons flottantes : l'opérande de gauche est chargé en premier (`pos.x < t.x`, 8C1BC0B8).

## TItemLoad (reprise)

- **8C194428** `TItemTextureRequest::run_task` : MATCH avec un accesseur inline
  `void *object(long i) { return m_objects[i]; }` de `TItemModelAfs` (P8.510). Les essais de la
  phase 70 (locale, pointeur, 3 127 essais de `permute.py`) ne le trouvaient pas.
- **8C193D60** `start` (5 octets, P8.423) : essayés sans succès ici : pointeur `void **p =
  &item_texture_buffer`, locales `n` et `buf`, locale pour `m_adxf`, sortie `if (!m_adxf) return`,
  valeur de retour gardée, accesseurs inline `sectors()`, `adxf()`, `read(buf)`, `tb()`, fonction
  statique inline `ra(r, buf)` (67 octets). Reste en impasse.

## TObjEneLappy (reprise)

- Écrites d'après le désassemblage (l'export Ghidra omet des branches) : `run_task` 8C050480
  (`switch` à table de sauts, `get_entity_by_id(unsigned short)` pour un seul `extu.w`),
  `search_target` 8C050700 (P8.514), `state_idle` 8C0509C4 (deux `switch` imbriqués avec cas qui
  tombent ; P8.515), `state_chase` 8C050D10 (fuite d'abord, puis `switch` ; tirage
  `if (r >= 0.5f) k = -0x4000; else k = 0x4000;`), `state_attack_peck` 8C05122C (appels
  virtuels aux slots 22, 24, 27 et 67 de la cible).
- Champs posés : `entity_id` +0x20, `spawn_pos` +0x54, `effect_pos` +0x78, `action_frames`
  +0x180, `stats` +0x184, `variant_params` +0x36C (`{rayon, vitesse, virage}`), `idle_timer`
  +0x39A, `wander_distance_left` +0x3A8, `dust_countdown` +0x3B2, +0x3B4, +0x3B8.

- **8C0516EC** `on_death` (`bra fin ; nop`, P8.469) : essayés sans succès : inline statique pour la
  branche « déjà annoncé » avec `return`, `switch (lappy_flags & 4)`, `goto done`, `do { … break; }
  while (0)`, `switch (phase)` à un cas.
- Non tenté : le constructeur 8C04FE4C (776 octets ; `this` sur la pile, P3.5).

## TWindowKeyBoardSoft (reprise)

- **8C1E01F8** `find_shift_key_cell` (r5/r7) : essayés : `col` déclaré dans la boucle externe,
  indice recalculé (120 octets), `kbl` déclaré après, accesseur inline `key(p, i)`. Reste à 6 octets.
- Non tentées : 8C1DEBB0 (1140), 8C1DF508 (650), 8C1DF814 (1636).

## permute.py

- 8C1BC9D4 : MATCH en 708 essais (sans pragma ; variante simplifiée à la main avant intégration).
- 8C1BC2E8 : rien en 3 685 essais (meilleur 101 octets) ; résolu ensuite à la main (P7.10).

## Auto-contrôle (graine 2026)

- 20 fonctions tirées parmi les 34 `@addr` du lot : toutes MATCH dans la suite complète, nom et
  taille cohérents avec `functions.csv` (`TBoss4Zako_ctor` 770, `TObjEneLappy_search_target` 436,
  etc.) : **20/20**.

## Points à vérifier

- Noms de méthodes posés par les `@addr` (P4.29) : `darkfalz_zako_touch_attack` reste une fonction
  C ; `TBoss4Bishi::notify_parent_killed` est une méthode propre à la fille (corps différent de
  celui de `TBoss4Zako`).
- Globales posées par `@sym` : `TBoss4Zako_name` 8C333748, `TBoss4Uro_name` 8C3337E4,
  `TBoss4Bishi_name` 8C333848, `TBoss4Bishi_move_velocity_table` 8C33384C (quatre paires
  `{x, z}` et non `u32[2]`), `TObjEneLappy_search_target_zero_const` 8C2FE9BC (un `Vec3f`).
- Prototypes locaux à l'ordre différent des autres unités (P8.515) : `entity_wander_around_home`.
