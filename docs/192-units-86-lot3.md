# Phase 89, lot 3 : TObjEneMe3Shinowa, TObjEneDarkGunner, TObjEneBm5Wolf

Lot repris après une pause d'usage. Trois unités sur six avancent. TTecCtrl, TObjEneRe2Flower et
TLockOnCursor ne sont pas reprises (voir « Non tentées »).

## Bilan

| Unité | Avant | Après | Octets prouvés (tailles réelles, pool compris) |
|---|---|---|---|
| `TObjEneMe3Shinowa` | 72/78 | 77/78 | 6 060 |
| `TObjEneDarkGunner` | 25/34 | 32/34 | 5 608 |
| `TObjEneBm5Wolf` | 32/41 | 33/41 | 1 272 |
| `TTecCtrl` | 8/11 | 8/11 | non reprise |
| `TObjEneRe2Flower` | 35/38 | 35/38 | non tentée |
| `TLockOnCursor` | 29/36 | 29/36 | non tentée |

+13 fonctions, 12 940 octets. Aucune unité complétée. Une quasi-correspondance nouvelle
(8C0D46F4, 6 octets).

## TObjEneMe3Shinowa (8C0D46F4-8C0D8E14)

Prouvées (5) :

- 8C0D690C `state_back_hop` : saut arrière, `find_target(200.0f)` (slot 109), sondage
  `probe_collision(angle + 0x8000, 80.0f)`. Sortie en trois voies : prédicat inline `is_param1_low()`
  et `(mirage_flag & 0x20000) || !is_param1_low()` (P8.1744). Slots 97 `set_invincible` et 98
  `clear_invincible` nommés (comme `TBoss1Dragon.cpp`).
- 8C0D593C `state_jump` : aide inline `root_point_y()` (point racine du modèle :
  `njSetCnkCurrentMotion`, deux `njCnkMotionTransform`, `njCalcPoint`). Trois dépliages, trois
  `Vec3f` en pile. Premier essai.
- 8C0D6D04 `state_orbit_target` : orbite d'un mirage, copies de `pos`/`center` sauvées puis rendues,
  `find_floor` (slot 19), deux `TParticleCtrl` (0x115, 0x116). La division de l'angle de départ
  passe par une aide inline (P8.1740).
- 8C0D6028 `state_slash` : `switch` sur le compteur (table de 5 cas), glissade `csnVecterUnder`, trace
  d'attaque par `shinowa_mpt_c`. Registres réglés en déclarant puis en initialisant (P8.1741).
  Constante 12.8571434f (0x414DB6DC) ; `land_on_floor` rend un `long`.
- 8C0D7B70 `render_edit_mode` : libellés MIRAGE:/TEX: par `shinowa_strings + 0x14F…` (base du pool
  8C312C04, P8.1682), textures 3..5 échangées en Ultimate, image figée de la motion choisie
  (`entry_param3`, `entry_param4`). Pointeurs locaux des tables (P8.1743), `njPrint` variadique
  (P8.1748), boucle des couleurs sur une seconde variable `j`.

Quasi-correspondance :

- 8C0D46F4 `load_assets` : 1 072 octets, 6 octets d'écart. Tout correspond sauf la copie du résultat
  de `syMalloc_wrap(12)` (NodePointTable) : l'image fait `mov r0,r13` avant `tst r0,r0 ; bt`, mwshc
  la met dans le créneau de `bt.s` (P8.1745). Formes essayées : `new` direct ou via une locale,
  `operator new` à locale, allocation explicite puis appel C, `(float)` explicite. Réglages
  retenus : `ShinowaMove *mv` local, `shinowa_capture_state = 0` avant le point, motion lue avant le
  pas, locales `o`/`m2` pour le second bloc, constructeur `NodePointTable(o, motion, frame)`.
  `permute.py` : 2 846 essais, 6 octets.

Membres ajoutés au fichier : `entry_param3` (+0x378), `entry_param4` (+0x37C), `NjObject`
complété, `TexName`, `MotionPointTable` (sous l'allocateur `syMalloc_wrap`), slots 19, 97, 98, 109.

## TObjEneDarkGunner (8C0790B4-8C07B5C0)

Le fichier modélise maintenant l'ennemi en classe : `TObjEneDarkGunner : TObjEnemyCustom :
TObject` (base de 0x20 octets, P8.1746) et le fondu en classe `DgFade` à vptr +0x14. Les 17
fonctions déjà prouvées restent identiques.

Prouvées (7) :

- 8C0793B4 destructeur : sphères libérées, quatre éclairs et deux particules marqués à détruire
  (`m_flags |= 1`), puis destructeurs du fondu et de la base.
- 8C07A538 `state_flinch` : vitesse bornée (`njScalor`), recul amorti ×0.95, `entity_is_view_blocked`.
  Premier essai.
- 8C07B34C `pick_move_direction` : `csnVector` vers l'avant, angle de rebond, puis 15 essais de
  direction par pas de 0x1000 (`njCalcVector`) jusqu'à un sol (`entity_find_floor`).
- 8C07A860 `render` : lueur du corps (`fabsf(njSin) × -0.25`), fondu, visibilité des éclairs
  (+0x344), ombre. `shadow = 1` placé avant `njPushMatrixEx` (P8.1747).
- 8C079B88 `state_move` : table de 8 cas, ondes `dark_gunner_spawn_hamon_ripples`, vitesse décroissante
  bornée à 0.5. Masque `0xFFFBFFFF` (P8.1742) ; comparaison `!(move_dist < fparam[1])`.
- 8C07A020 `state_cast_thunder` : quatre `TeneFakeTecThunderEff` (0x34C octets), rayon
  `TObjEneDarkGunnerBeam` (0x10C) vers la cible. Premier essai.
- 8C079610 `run_task` : défilement UV, slots 41/42/45/48/49/50/51/69/70/71 de la base, particules
  du corps et de la pièce, changement de phase, hauteur des ondes bornée à 0..10.

Champs nommés dans le fichier (non versés dans `symbols/`) : `effect_pos` +0x78, `colli` +0xDC
(`height` +4, `flags` +0x18, `radius` +0x28), `motion_state` +0xEC, `motion_frame` +0xF8, `accel`
+0x134, `shape` +0x184, `velocity` +0x318, `target` +0x334, `target_id` +0x354, `move_steps`
+0x3B4, `thunder_frames` +0x3B6, `flinch_frames` +0x3BA, `move_speed` +0x3BC, `move_dist` +0x3C0,
`move_angle` +0x3C4, `wall_turn_frames` +0x3C8, `thunder_count` +0x3CC, `effects[4]` +0x40C,
`effect_a` +0x41C, `effect_b` +0x420, `glow_phase` +0x440. Globale `dark_gunner_uv_frame` 8C47A5A8.

Restes : constructeur 8C0790B4 (non tenté) ; `load_assets` 8C079460, quasi-correspondance connue
(docs/184), non reprise.

## TObjEneBm5Wolf (8C060B5C-8C065138)

- 8C063970 `state_pounce` : bond (sans visée `atan2f`), hauteur parabolique `d² × k + 20 + base -
  pos.y`, morsure (slots 22, 24, 27 nommés `can_be_hit`, `take_hit_k`, `take_damage(src, k)`),
  renversement en Ultimate. Premier essai.

Impasse : P8.885 (visée `atan2f`, x de la cible avant z) n'est pas levée. `state_charge`
(8C062D00), `state_stalk` (8C063214) et `state_circle_target` (8C0623C8) contiennent cette visée :
non écrites. Essai nouveau : une aide inline `atan2_zx(float b, float a) { return atan2f(a, b); }`
donne bien l'ordre d'évaluation de l'image (x d'abord) mais passe les arguments dans l'ordre de
l'aide (fr4 = z) : 4 octets, sémantique fausse, non retenue (voir « Points à vérifier »).

## Non tentées

- `TTecCtrl` : 8C0AECD4 et 8C0AF604 portent déjà des formes « non prouvé » (registres r12/r14).
  Trois ordres de déclaration et une copie du paramètre essayés sur 8C0AECD4 : 104 octets au mieux,
  inchangé. 8C0AF9C4 non écrite.
- `TObjEneRe2Flower` (8C05CD44, 8C05D6A8, 8C05E738) et `TLockOnCursor` (8C0DA570, 8C0D98CC, 8C0D8FA4) :
  non tentées (fin du lot).

## permute.py

| Fonction | Essais | Résultat |
|---|---:|---|
| 8C0D46F4 `TObjEneMe3Shinowa_load_assets` | 2 846 | 6 octets (aucun gain) |

## Patterns versés dans docs/45

P8.1740 (division dans une aide inline), P8.1741 (déclarer puis initialiser), P8.1742 (masque
non signé), P8.1743 (bases de tables en locales), P8.1744 (prédicat flottant inline et `||`),
P8.1745 (`new` à vptr, observé non résolu), P8.1746 (ennemi en classe pour le destructeur),
P8.1747 (initialisation dans le créneau d'un appel), P8.1748 (variadique : paramètre nommé sur la
pile).

## Points à vérifier par l'agent principal

- `dark_gunner_cache_move_param` prend maintenant `TObjEneDarkGunner *g` (inutilisé) : `run_task` lui
  passe `g` (`mov r14,r4` dans le créneau). Le code de 8C07B334 est inchangé.
- `TObjEneBm5Wolf::take_damage` est déclaré `(src, float k)` (aucun autre appelant dans le
  fichier ; r6 n'est pas posé à l'appel de 8C063970).
- `NodePointTable` est déclaré `(NjObject *, void *motion, float frame)` dans
  `TObjEneMe3Shinowa.cpp`, alors que `TObjEneGyaranzo.cpp` le déclare `(o, float, motion)` ; même ABI.
- Aide inline à paramètres flottants permutés (Wolf, P8.885) : mwshc semble lier les arguments par
  position au lieu des noms. À confirmer sur un test isolé avant d'en faire un pattern.
- `symbols/proofs.csv` n'est pas mis à jour (consigne).

## Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : 1 311 fichiers, 0 échec, 13 905 fonctions recompilées identiques.
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction (13 864 fonctions prouvées).

## Auto-contrôle (graine 2026)

20 éléments tirés (`random.seed(2026)` sur 34 : 13 fonctions, 1 quasi-correspondance, 13 champs,
7 patterns), relus contre le code : 7 fonctions (8C07A538, 8C0793B4, 8C0D690C, 8C0D6D04,
8C0D6028, 8C0D7B70 : MATCH par `mw_compare.py` ; 8C0D46F4 : `// near`, 6 octets), 8 champs
(`target_id` +0x354, `thunder_count` +0x3CC, `move_angle` +0x3C4, `thunder_frames` +0x3B6,
`entry_param3` +0x378, `motion_state` +0xEC, `shape` +0x184, `velocity` +0x318 : chacun lu par une
fonction prouvée à ce décalage), 5 patterns (P8.1740, P8.1741, P8.1742, P8.1743, P8.1748 : forme
présente dans le fichier cité). 20/20 conformes.
