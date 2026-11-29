# Phase 75, lot 4 : finir TObjEneBm5Wolf et TObjEneBalClawClaw

Deux unités de la phase 74 à finir (spec `specs/074-units-88/`, consigne `docs/agents/common.txt`,
bilan précédent `docs/177-units-71-lot4.md`). Compilateur `r3ide`, `-O4`. Plage de patterns :
P8.880 à P8.899 (six pris). Aucune unité n'atteint `@unit` : les deux restent `@unit-partial`.

## Bilan

| Unité | Avant | Après | Fichier | État |
|---|---|---|---|---|
| `TObjEneBm5Wolf` (8C060B5C-8C065138) | 23/41 | 32/41 | `tests/mwshc/units/TObjEneBm5Wolf.cpp` (26 fonctions, +9) | `@unit-partial`, 5 quasi-correspondances (`// near`) |
| `TObjEneBalClawClaw` (8C124EC4-8C1290E4) | 37/57 | 51/57 | `tests/mwshc/units/TObjEneBalClawClaw.cpp` (44 fonctions, +14) | `@unit-partial`, 3 formes gardées (`// near`) |

Total : 23 fonctions nouvelles prouvées. `@confirms` ajoutés pour les 23 adresses.
`tools/run_proofs.sh` : 1 206 fichiers, 0 échec, 0 erreur (11 231 fonctions recompilées dans ce
worktree). `check_proofs_symbols.py -v` : 0 contradiction.
`symbols/proofs.csv` n'est pas mis à jour (agent principal). Le Chaos Bringer (P8.780) n'est pas
repris (marge épuisée).

## TObjEneBm5Wolf (+9)

Prouvées : `pick_circle_destination` 8C0614CC, `aim_pounce` 8C061700, `state_appear_leap` 8C061AEC,
`state_zigzag` 8C0641F0, `state_leader_death_debuff` 8C064520, `state_flinch` 8C0646CC,
`state_dying` 8C064930, `render` 8C064DA8, `render_edit_mode` 8C065138.

Faits établis :

- `aim_pounce` : `f_0020 & 1` lu non signé (`extu.w`) ; écart de ±7 par `+=` (P8.880).
- `state_flinch` : `switch` interne sur `resume_phase` (+0x394) dans l'ordre `11, 2, default` ;
  locales `v` puis `p` (P8.30) ; `prev_hp` (+0x35A) moins `current_hp` `< 20` (son 0x3001B).
- `state_leader_death_debuff` : `take_hit(leader, 0, DamageArg(12 puis 11, 1.0f))` sur `this` aux
  compteurs 30 et 40 ; recherche du meneur (`bm5wolf_find_leader`) appelée sans utiliser le résultat.
- `render` : normale du sol +0x170, angles dans une structure `{x, y, z}` (P8.884), `head_angle / 2`
  par `_l_divs` ; vue en ligne `is_in_view_online(dist 8C2900F8, r 8C2900F4, 20.0f)`.
- `render_edit_mode` : motion bornée par `entry_param4` (+0x37C, 0..18), image `entry_param5`
  (+0x380), trait de débogage vers le centre du meneur, sinon 50 au-dessus (`Vec3f t = center;
  t.y += 50.0f;`).
- `state_zigzag` : `switch (*mode)` (motif `cmp/eq #1 ; bf ; bra`), sonde `attack_colli`
  (`TObjColli` : `pos` +0x3C, `spheres` +0xDC, drapeaux de sphère +0x18 masque 0x700000),
  `csnVectorUnder(&p, &floor_hit (+0x94), 21)`.
- `state_dying` : table de sauts grâce à `case 1: break;` (P8.881), constante -10 écrite dans les
  deux branches (P8.882), motion 9 de la table (`mots[md[9].f_0004 * 2]`, vitesse `md[9].speed`).
- Champs nommés : `floor_normal` +0x170, `motion_frame_count` +0xFC, `motion_speed` +0x100,
  `prev_hp` +0x35A, `entry_param4/5` +0x37C/+0x380, `resume_phase` +0x394, `leap_start` +0x460,
  `arc_center` +0x46C ; `attack_colli` devient `TObjColli *` (le destructeur correspond toujours).

Quasi-correspondances gardées (`// near`) :

| Adresse | Fonction | Écart | Formes essayées |
|---|---|---|---|
| 8C060CF0 | constructeur | 2 points de planification (+ décalage) | `this` sur la pile. L'image charge l'adresse de `TObjMotion_set_motion` en r1 avant l'argument (créneau rempli) ; mwshc lit l'argument puis l'adresse en r0 (`nop`). Paramètre `short`/`long`, `(short)` : sans effet. Un `mov.l @r15,r4` avant le littéral 0x3E8 inversé. `permute.py` : 550 → 56 octets (formes artificielles, non reprises). |
| 8C062018 | `state_stare` | 27 octets | visée `atan2f` (P8.885). |
| 8C06219C | `state_howl` | 8 octets | visée (P8.885). |
| 8C0629F8 | `state_approach` | 8 octets | visée (P8.885) ; le reste correspond (table par `case 1:`, branche `>= 15.0f` d'abord). |
| 8C063E68 | `state_arc_run` | 27 octets | visée (P8.885) ; prologue avec `radius` morte (P8.883). |

Restent non écrites : `state_circle_target` 8C0623C8 (1152), `state_charge` 8C062D00 (942),
`state_stalk` 8C063214 (1492), `state_pounce` 8C063970 (952). Elles contiennent probablement la
même visée : lever P8.885 d'abord.

## TObjEneBalClawClaw (+14)

Prouvées. Corps (9) : destructeur 8C12513C, `run_task` 8C125298, `state_flinch` 8C125A20,
`state_dying` 8C125C34, `render` 8C126C90, `state_circle_target` 8C1275E0,
`state_return_to_spawn` 8C1277DC. Griffe : constructeur 8C127A20, `init` 8C127B00, `run_task`
8C127E54, `select_phase` 8C128150, `state_flinch` 8C128498, `state_attack` 8C1286AC, `render`
8C128A3C.

Faits établis :

- Constructeur 8C127A20 : base appelée par une surcharge `TObjEneBalClaw(TObject *, void *, long)`
  (même `@sym` 8C11DF98 que la forme à un paramètre de P8.803) ; corps `a` copié (`wave_id`,
  +0x2E, `spawn_pos`, `bob_phase`, `bob`, `y`).
- `run_task` (corps et griffe) : transition d'état écrite en clair (`substate = -1`, dispatch, puis
  `resume_state = state; substate = 0`) ; `center.y += y + bob` (P8.880).
- Prédicat « enragé » : tantôt l'aide inline (`subc`), tantôt `(flags & 0x1000000)` direct (sans
  `subc`) : à choisir d'après l'image dans chaque fonction (P8.800).
- `state_flinch` du corps : seuil `max_hp * pct / 100` (`balclaw_bp_movement[entry_param6]` +0x18,
  défaut 10), `target_id = killer_id` (+0x1B6) au passage enragé.
- `select_phase` de la griffe : bandes de distance +0x3A8 (1600, 400/10000, 6400) et bit 0x10000.
- `state_attack` de la griffe : `target_dist <= bp_attack[2]²` (+0x33C), puis slots de la cible
  +0x60 `can_take_hit`, +0x74 `apply_knockback(3.0)`, +0x68 `take_physical_damage(1.0)`.
- Rendus : fondu +0x3AC, slots +0x20 `begin`, +0x24 `end`, +0x28 `is_active` ; vue en ligne
  `(120, 400, 10)` pour la griffe, `(150, 400, 30)` pour le corps.
- `TObjEneBalClawClaw_launch_from_body` prend `long hp` (l'appelant étend par `exts.w` ; la preuve
  existante correspond toujours). `create` et `spawn_for_body` sont déplacés à leur place d'adresse
  (après `init`) : définis plus haut, ils étaient dépliés dans `set_form` (P4.35).
- Champs nommés : `texlist` +0x28, `model` +0x38, `angle_x/z` +0x60/+0x68, `set_entry` +0x84,
  `motion_state` +0xEC, `motion_frame` +0xF8, `motion_table/list` +0x110/+0x114, `stats` +0x184,
  `max_hp/max_tp` +0x198/+0x19A, `killer_id` +0x1B6, `tp` +0x332, `bp_attack` +0x33C,
  `prev_hp` +0x35A (ancien `max_hp`, renommé), `entry_param6` +0x384, `range_band` +0x3A8 ;
  corps : `effects[4]` +0x3F8.

Formes gardées (`// near`) :

| Adresse | Fonction | Écart | Formes essayées |
|---|---|---|---|
| 8C124EC4 | constructeur du corps | registres permutés (r11/r12/r13), un littéral de plus | `this` sur la pile ; forme d'après Ghidra seule. |
| 8C126A18 | `set_form` | 8 octets | test `flags & 0x40000` : drapeaux en r1, masque en r0 (image : l'inverse). `== 0`, `0x40000 & flags`, cast `long` : sans effet. Compteurs `n` puis `j`, `k` propre : réglé. `permute.py` 3 000 essais : 8 octets. |
| 8C1254F0 | `select_phase` du corps | 838 octets | écrite d'après Ghidra (deux `switch` successifs hors enragé) ; code 250 octets plus long que l'image : structure à reprendre. |

Restent non écrites : `state_attack` du corps 8C125E40 (1134), `state_rush_attack` 8C126464 (762),
`state_launch_claws` 8C126EB8 (852).

## permute.py

Trois lancements (`--jobs 2 --max-minutes 3`) :

- 8C060CF0 (constructeur du loup) : 550 → 56 octets après 3 001 essais ; formes à temporaires
  artificielles, non reprises.
- 8C126A18 (`set_form`) : 8 → 8 octets (3 000 essais).
- 8C062018 (`state_stare`, visée dépliée dans la fonction) : 27 → 5 octets (3 003 essais) avec
  `float z; z = …;` puis `float tx = e->target_ent->pos.x;` avant `atan2f(tx - x, …)`. Reste
  l'inversion fr0/fr1 de `pos.z + 0.0f` ; trois commutations essayées sans gain. La même forme dans
  l'aide inline ne change rien (27 octets) : indice que la source déplie la visée (macro ou copie).

## Patterns versés dans docs/45

- P8.880 `x += a + b` contre `x = a + b + x` (prouvé, 8C061700, 8C125298, 8C127E54).
- P8.881 `case 1: break;` en plus : table de sauts (prouvé, 8C064930).
- P8.882 Même constante écrite dans les deux branches : deux littéraux (prouvé, 8C064930).
- P8.883 Locale morte initialisée par un champ : chargement en tête, appel gardé (séquence
  reproduite, 8C063E68).
- P8.884 Angles dans une structure `{x, y, z}` : trou de 4 octets (prouvé, 8C064DA8).
- P8.885 Visée `atan2f` : ordre des chargements (observé, non résolu).

Lignes d'index ajoutées après P8.804. Aucun pattern contredit.

## Points à vérifier par l'agent principal

- Noms de globales choisis, absents de `symbols/globals.csv` ou différents : 8C3085B8 `bm5wolf_name`,
  8C3083AC `bm5wolf_spheres`, 8C308488 `bm5wolf_motion_table`, 8C308390 `bm5wolf_variant_params`,
  8C2900F4/F8 `bm5wolf_view_online_r/dist` (csv : `TObjEneRe7Berura_render_data_8C2900F4`, partagé
  avec le Chaos Bringer), 8C31DD80 `TObjEneBalClawClaw_name`, 8C31DCA4 `TObjEneBalClawBody_name`,
  8C31DCC8/8C31DB80 tables de motions, 8C31DD54/8C31DC78 sphères, 8C31DD38 et 8C31DC40 paramètres
  (`balclaw_form_params`, pas de 28 octets).
- Slots nommés sans autre indice : `TObjEnemyCustom` +0x38 `is_in_view_online`, +0x58
  `is_path_blocked`, +0x60 `can_take_hit` ; fondu +0x20/+0x24/+0x28.
- Champ +0x3F0 du corps : appelé `form` dans le fichier ; c'est un compteur de trames sans cible
  (incrémenté par `select_phase`, remis à 0 par `set_form`). À renommer.
- Les claws utilisent les fiches `balclaw_body_bp_*` (8C4EA440..48) et le corps `balclaw_bp_*`
  (8C4EA420..30) : les noms de docs/177 semblent inversés.
- Signature de `TObjEneBalClawClaw_launch_from_body` : `hp` passe de `short` à `long`.

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 23 preuves nouvelles (`random.seed(2026)`, `random.sample`) :
`mw_compare.py` rejoué (MATCH) et nom de `symbols/functions.csv` comparé au symbole de `@addr`
(constructeurs et destructeur : `_ctor`/`_dtor` contre `__ct__`/`__dt__`). Résultat : 20/20.

## Usage

Environ 330 appels d'outils pour le lot.
