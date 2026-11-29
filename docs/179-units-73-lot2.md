# Phase 76, lot 2 : TObjEnePanarms, TObjEneSlimeOne, TObjEneMe1Canadin

Sous-agent du lot 2 (worktree `../wt/p76-2`, branche `phase76-units-2`). Compilateur `r3ide`, `-O4`.
Aucune unité complétée : il manque le constructeur à Panarms, cinq fonctions à SlimeOne.

## 1. Bilan par unité

| Unité | Avant | Après | Nouvelles | Fichier |
|---|---|---|---|---|
| `TObjEnePanarms` (8C11ADA0-8C11D8E8) | 45/47 | **46/47** | 1 | `tests/mwshc/units/TObjEnePanarms.cpp` (reste `@unit-partial`) |
| `TObjEneSlimeOne` (8C0F7F3C-8C0FC328) | 8/79 | **74/79** | 66 | `tests/mwshc/units/TObjEneSlimeOne.cpp` (neuf, `@unit-partial`) |
| `TObjEneMe1Canadin` (8C090620-8C095390) | 13/56 | **23/56** | 10 | `tests/mwshc/units/TObjEneMe1Canadin.cpp` (neuf, `@unit-partial`) |

Total : 77 fonctions nouvelles.

### TObjEnePanarms

- Prouvée : `update_choose_action` 8C11C3D4 (1 444 octets, sept essais). Clés : locales `t`, `d2`, `d`
  dans l'ordre des adresses (P8.30) ; `long id` pour le résultat d'`enemy_find_nearest_in_range` ;
  `x *= -1` (P8.926) ; `if (f >= 14 && f <= 20) s = njSin(…); else s = 0;` ; `a = s * 1.5f` avant la
  copie de `pos` ; `--state_timer <= 0` et `stance_switch_count >= 3`. Le changement d'état est déplié
  six fois.
- Ajouts à la classe : `entity_id` +0x20, `set_index` +0x30, `model` +0x38, `effect_pos` +0x78,
  `motion_table`/`motion_list` +0x110/+0x114, `attribute_flags` +0x2BC, `velocity` +0x318, `target`
  +0x334, `prev_hp` +0x35A, `drop_rt_index` +0x38C ; `TObjEnemy` déclare les slots 12 à 88
  (`init_from_record` +0x168).
- Constructeur 8C11AEAC : impasse (§2), source gardée avec un commentaire `near`.

### TObjEneSlimeOne

- Quatre classes dans l'unité : `TObjEneSlime` (générateur), `TObjEneSlimeOne`,
  `TObjEneSlimeWaterBomb`, `TObjEneSlimeTailAttack`. Les huit fonctions déjà prouvées ailleurs
  (8C0F7F3C, 8C0F8024, 8C0F817C, 8C0F81C8, 8C0FB048, 8C0FB498, 8C0FBA5C, 8C0FC2BC) ne sont pas recopiées.
- Prouvées (66) : générateur (chargement, constructeur, tâche, rendu, emplacements, `spawn_child`,
  `split`), créations, deux constructeurs, destructeur, tâche, rendu, changement d'état, les 34
  fonctions d'état, traînée, ombre du corps, bombe (constructeur, création, tâche, rendu, coups), queue
  (création, coups, rendu, tracé, segment, ombres, rappel de nœud, copie des points).
- Clés : P8.920 (indice `s >= 0 ? s : s`, débloque toutes les entrées d'état), P8.921 (`(void)(f != 0)`),
  P8.922 (une seule aide inline), P8.923 (flottant en premier paramètre), P8.924, P8.925 ; branches
  inversées `if (njScalor(&d) <= 0.01f) {…} else njUnitVector(&d);` ; `spawn_child` et `split` rendent
  un `long` (`return c->state = 1;`) ; `crawl_wave_phase += -0x600` ; tables voisines déclarées comme
  globales distinctes (8C315FFC, 8C316004, 8C31600C, 8C316010, 8C316018, 8C316020, 8C316024,
  8C31602C, 8C316034, 8C316040 ; P8.97) ; échelles minimale et maximale en tableaux de trois flottants
  (8C2910E8, 8C2910F4) ; `Attack` = `{ long type; float power; }`.
- Restent (5, `near` dans le fichier) : 8C0F88D0, 8C0F9894, 8C0F9DA4, 8C0FB908, 8C0FBB18 (§2).

### TObjEneMe1Canadin

- Prouvées (10) : création 8C0907D8, libération 8C090820, `on_death` 8C090EC8, `update_center_point`
  8C090F10, `update_collision_spheres` 8C090F5C, `select_variant` 8C090FCC,
  `random_point_near_leader` 8C091030, `update_floor` 8C0910AC, `choose_attack` 8C09114C,
  `handle_orders` 8C091290.
- Clés : `canadin_work` 8C47A91C et sa deuxième case 8C47A920 sont deux symboles (`delete` de chacun,
  vptr à +8) ; slots 103/104 pour les sphères hautes et basses ; `if (hover_height < 30.0f)`.
- Restent (33) : 8C0910EC, 8C0911C4 (`near`, §2) ; non tentées : chargement 8C090620, constructeurs
  8C090878/8C090910, paramètres 8C0909E4, destructeur 8C090D64, tâche 8C090DF8, lueur 8C0912F8/8C09141C,
  8C091558, 8C09159C et tous les états longs (8C091708 à 8C095390).

## 2. Impasses et formes essayées

- **8C11AEAC** constructeur Panarms : taille exacte (1 048 octets), 72 octets d'écart. Restent le
  registre de l'adresse du modèle (r7 dans l'image, r4 ici) et l'ordonnancement de `center = pos` et
  des mises à zéro (P8.927). Essais : `return` anticipé sur `!bara1 || !bara2` (gagné), structure
  d'enregistrement alignée sur 4 (gagné), `velocity` z/y/x séparés, pointeur `Vec3f *c`, copie depuis
  `*p`, zéro en locale, `target = (void *)motion_index`. permute.py : 3 002 essais sans gain.
- **8C0F88D0** `init_enemy_params` : même impasse (P8.927), 34 octets.
- **8C0F9894** `update_search` : 9 octets, fr1/fr2 permutés dans `(njSin + 0.5f) * 0.5f * 0.25f`.
  Essais : locale `w`, pointeur `float *sp`, affectation non composée, `+=` séparé, `0.25f * (…)`, aide
  inline `slime_wave`. permute.py : 3 000 essais sans gain.
- **8C0F9DA4** `enter_chase` : 26 octets ; l'image charge 0x7FFFFFFF et 0x400 avant la conversion du
  hasard. Non creusé (`enter_wander`, même forme, est prouvé).
- **8C0FB908** constructeur de la queue : 42 octets, r3/r4 permutés au chargement du modèle. Essais :
  pointeur local pour les deux accès, déclaration séparée, index en ligne, `long k` déclaré avant.
- **8C0FBB18** tâche de la queue : 3 octets, r3/r4 dans le dépliage de `is_inactive` (P8.922). Essai :
  ordre des deux drapeaux inversé. permute.py : 2 445 essais sans gain.
- **8C0910EC** `approach_hover_height` : l'image relit `center_height` après chaque comparaison.
  Essais : pointeur local, champ direct, écart en locale.
- **8C0911C4** `find_alternate_target` : registres du compteur et du nombre, `0x3DC` hissé chez nous.
  Essais : compteur déclaré avant l'appel, variable de résultat, cible en locale.
- Écartée : `pkill` pour arrêter un permute.py fini en avance (refusé par le garde-fou ; les
  permute.py s'arrêtent seuls à 3 minutes).

## 3. Patterns versés dans docs/45

P8.920 à P8.927 (plage réservée P8.920-P8.939), avec lignes d'index :

- P8.920 indice de table d'états `t[s >= 0 ? s : s]` : `cmp/pz` mort (prouvé).
- P8.921 `(void)(f != 0);` : `__ptmf_test` dont le résultat est ignoré (prouvé).
- P8.922 aides inline : un seul niveau de dépliage, drapeaux à 1 puis 0 (prouvé).
- P8.923 argument flottant calculé en dernier : paramètre flottant en tête (prouvé, confirme P8.821).
- P8.924 copie de vecteur puis ajouts `m = *a; m.x += …` (prouvé).
- P8.925 bornes d'un intervalle en locales, haute puis basse (prouvé).
- P8.926 `x *= -1` : `mul.l` par -1 (prouvé).
- P8.927 copie `center = pos` suivie de mises à zéro (observé, non résolu).

Confirmés sans nouvel identifiant : P8.30 (ordre des locales), P8.97 (un symbole par élément de
table), P8.438 (expression morte gardée), P8.821, P8.842 (décrément avant le dernier appel :
8C0FA5E0), P3.5 (`this` sur la pile dans les constructeurs).

## 4. permute.py

| Fonction | Essais | Résultat |
|---|---|---|
| 8C11AEAC | 3 002 (173 s) | 72 octets, sans gain |
| 8C0F8E48 | arrêtée tôt | remplacée par la forme P8.920 trouvée à la main |
| 8C0F9894 | 3 000 (173 s) | 9 octets, sans gain |
| 8C0FBB18 | 2 445 (180 s) | sans gain |

## 5. Points à vérifier par l'agent principal

- Noms de méthodes repris des rôles de `functions.csv` ; `spawn_child` et `split` renvoient un
  `long` (1 si un enfant est créé) ; `has_live_child` renvoie 1 quand aucun emplacement n'est à l'état 1
  (le nom du rôle dit l'inverse : à relire).
- Signatures : `TObjEneSlimeTailAttack::draw_segment(float t, Vec3f *a, Vec3f *b)` (flottant en tête,
  P8.923) ; `TObjEneSlimeWaterBomb_create(parent, owner)` ; `TObjEneSlimeTailAttack_spawn(parent, pos,
  angle, owner)` ; slot 27 des ennemis `(source, valeur)`.
- Globales nouvelles (noms de position à relire) : `slime_shadow_index_table` 8C316004,
  `TObjEneSlimeWaterBomb_name` 8C31600C, `slime_bomb_movement_index` 8C316010, `slime_bomb_attack`
  8C316018, `TObjEneSlimeTailAttack_name` 8C316020, `slime_tail_model_index` 8C316024,
  `slime_tail_stats_index` 8C31602C, `slime_tail_tip_offset` 8C316034, `slime_tail_node_offset`
  8C316040, `slime_files` 8C315C68, `TObjEneSlime_name` 8C315C78, `slime_type_names` 8C315C7C,
  `slime_type_models` 8C315C84, `slime_strings` 8C31604C (format à +0x1EE), `slime_child_empty`
  8C2910E0, `TObjEneSlimeOne_name` 8C315C8C, `canadin_work_1` 8C47A920, `TObjEnePanarms_name`
  8C31C3A8, `panarms_spheres` 8C31C3AC, `panarms_node_defs` 8C31C738. La globale 8C315FFC
  (`TObjEneSlimeTailAttack_texlist_index_table`, `f32[18]`) couvre en fait plusieurs tables distinctes.
- Champs : `TObjEneSlime` copie d'enregistrement +0x390, `child_slot_count` +0x3D0, emplacements
  `{état ; enfant}` +0x3D4 ; `TObjEneSlimeTailAttack` points capturés +0x3AC (vue puis quatre nœuds).
- `symbols/proofs.csv` non mis à jour.

## 6. Usage

Environ 230 appels d'outils ; quatre lancements de permute.py.

## 7. Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 77 nouvelles (`random.seed(2026)`), recompilées et comparées au nom de
rôle de `functions.csv` : **20/20 MATCH**, 20/20 noms cohérents avec le rôle. Tirage : 8C0F8D04,
8C0FA4D0, 8C0FC2C8, 8C0FC328, 8C0F8B28, 8C0F9550, 8C0FB334, 8C0FC010, 8C0FB6A8, 8C0F9B6C, 8C0F7FA0,
8C0F8640, 8C0F8BB0, 8C0FA0F4, 8C0FB0DC, 8C0F83D0, 8C090FCC, 8C0907D8, 8C090F10, 8C0FB798.
Suite complète `tools/run_proofs.sh` : 1 211 fichiers, 0 échec ; `check_proofs_symbols.py -v` :
0 contradiction.
