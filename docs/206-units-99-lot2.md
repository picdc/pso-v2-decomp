# Phase 102, lot 2 : `near` du jeu et recettes CodeWarrior

Spec : `specs/101-cw-1/`. Cible : les 50 `near` du jeu de 14 fichiers d'unités (lot 2). Compilateur
`r3ide`, `-O4`, sans pragma `opt_*`. Recettes : celles de l'autre décompilation de PSO Ver.2
(docs/205, CW01 à CW22), idées seules, ni code ni nom repris. Aucun fait tiré des dumps.

## Bilan

**8 `near` passent en `@addr`** (1 368 octets de section) ; deux autres se rapprochent
(8C06718C : 55 → 10 ; 8C24D2AC : 73 → 21). Aucune unité ne devient complète.

| Fichier | `near` avant | levées | reste |
|---|---|---|---|
| `TCameraCtrl.cpp` | 4 | 3 (8C0A24A8, 8C0A25E0, 8C0A207C) | 1 |
| `TPlayerBattleCtrl.cpp` | 4 | 2 (8C24D7A8, 8C24D6DC) | 2 |
| `TObjTombstone.cpp` | 3 | 1 (8C252A1C) | 2 |
| `TObjEneMe1Canadin.cpp` | 3 | 1 (8C0911C4) | 2 |
| `action_palette.cpp` | 2 | 1 (8C1AD360) | 1 |
| 9 autres fichiers | 34 | 0 | 34 |

`mw_compare.py` sur les fichiers modifiés : TCameraCtrl 43/43, TPlayerBattleCtrl 53/53,
TObjTombstone 83/83, TObjEneMe1Canadin 41/41, action_palette 8/8 (avec les nouvelles `@addr`).

## Tableau des `near` (écart réel recompilé au début du lot)

L'écart de la phase 94 du brief est remplacé par l'écart mesuré (`mw_compare.py`, `near` changée en
`@addr` dans une copie). « — » : pas d'essai nouveau dans ce lot (impasse documentée deux fois ou plus).

| Adresse | Fonction | Avant | Après | Recette essayée |
|---|---|---|---|---|
| 8C1AD360 | `action_palette_assign_photon_blast` | 12 | **MATCH** | CW17 : pointeur de page avancé (P8.2040) |
| 8C0911C4 | `find_alternate_target` | 71 | **MATCH** | CW22 : résultat en locale, `break`, un `return` (P8.2041) |
| 8C24D7A8 | `battle_target_chain_returns_to` | 138 | **MATCH** | `for (;;)` + `break`, compteur interne propre (P8.2042) |
| 8C0A24A8 | `camera_set_mode` | 58 | **MATCH** | aide déroulée, rangement dans les deux branches (P8.2043) |
| 8C0A25E0 | `camera_push_override_mode` | 58 | **MATCH** | idem (P8.2043) |
| 8C252A1C | `cmode_grave_rates_set` | 113 | **MATCH** | éléments relus (P8.2046) + `{ (void)sum; return; }` (P8.2045) |
| 8C24D6DC | `hot_eye_line_record_target` | 31 | **MATCH** | CW22 puis `{ (void)target; return; }` (P8.2045) |
| 8C0A207C | `camera_cycle_target_player` | 288 | **MATCH** | `{ (void)pd; return; }` (P8.2045) |
| 8C06718C | `pick_fireball_target` | 55 | 10 | ordre des déclarations (P8.2044), CW01 `&found` |
| 8C24D2AC | `TObjHotEyeLine::update` | 73 | 21 | locales propres + CW17 `HitWord *h` (P8.2047) |
| 8C047558 | `cure_paralysis` | 6 | 6 | CW17, CW19, `volatile`, écriture morte |
| 8C0470C8, 8C045A00, 8C0460C8, 8C045D34, 8C0475C4 | fneg/float (P8.1121) | 6, 10, 12, 13, 26 | = | — (même cause que 8C047558) |
| 8C043774 | `TObjAction` (ctor) | 14 | 14 | analyse seule (ordre du pool, P8.1125 voisin) |
| 8C047288 | `apply_attack_status` | 18 | 18 | — (même cause que 8C0473EC) |
| 8C0473EC | `apply_defense_status` | 17 | 17 | CW03 `const`, CW18 bloc, CW17, ternaire |
| 8C0477B8 | `take_physical_damage` | 155 | 155 | — |
| 8C048F80 | `receive_player_attack` | 28 | 28 | — |
| 8C04A994 | `enemy_find_nearest_in_range` | 203 | 203 | — |
| 8C1E7C88 | `TObjWarpBoss_load_assets` | 58 | 58 | CW18, CW01 `**home`, locale `w` |
| 8C1EAADC | `player_phase_attack1_local_update` | 114 | 114 | — |
| 8C1EC938 | `sub6x47_handler` | 33 | 33 | — (CW18 déjà épuisé : 72 ordres en phase 96) |
| 8C1ECC64 | `player_phase_technique_update` | 55 | 55 | lecture seule |
| 8C1ED4DC | `sub6x33_handler` | 32 | 32 | CW03 zéro nommé, CW17, CW20 |
| 8C1ED880 | `sub6x49_handler` | 26 | 26 | — (72 ordres déjà essayés, P8.1805) |
| 8C060CF0 | `TObjEneBm5Wolf` (ctor) | 550 | 550 | locale d'indice, CW01, CW17 |
| 8C062018, 8C063E68 | visée `atan2f` (P8.885) | 27, 27 | = | — |
| 8C06219C, 8C0629F8 | visée `atan2f` (P8.885) | 8, 8 | = | — (P8.1787 : dix formes déjà) |
| 8C0A163C | `request_when_player_near` | 272 | 272 | lecture seule (un registre conservé de plus) |
| 8C24FC54 | `battle_send_score_6x7D` | 230 | 230 | — |
| 8C251E78 | `drop_item` | 230 | 230 | CW03 `-1` nommé, huit écritures de `count - 1` |
| 8C252058 | `build_text_lines` | 217 | 217 | `d >>= 8` (ordre des décalages juste), CW20 |
| 8C0931C0 | `state_chase` | 12 | 12 | — (P8.1803) |
| 8C093D80 | `state_strafe` | 6 | 6 | CW18 (initialisation, décalage nommé), CW01, CW19 |
| 8C065928 | `TBoss1Dragon_load_assets` | 169 | 169 | lecture seule (pool au milieu) |
| 8C065F80 | `TBoss1Dragon` (ctor) | 24 | 24 | lecture seule |
| 8C1ACF0C | `action_palette_entry_can_use_now` | 386 | 386 | `(void)p` devant chaque `return` |
| 8C2630E4 | `sub6x91_handler` | 16 | 16 | CW03, CW18 décalage nommé, CW17, cast |
| 8C0D9708 | `LockOn_select_targets_from_candidates` | 217 | 217 | CW21 copie du curseur, CW01 `**home` |
| 8C0BC898 | `TObjEneSaver` (ctor) | 34 | 34 | — |
| 8C15F3D0 | `TObjEnePanBARA::update_wait` | 585 | 585 | — (P8.1805) |
| 8C0C901C | `init_enemy_params` (Re4Sorcerer) | 21 | 21 | CW18 blocs, copies, écritures mortes `if (0) g = v` |

Écarts « 9999 » du brief : take_physical_damage 155, Bm5Wolf ctor 550, Wolf stare/arc 27,
howl/approach 8, caméra 272/288/58/58, HotEyeLine 73, record_target 31, score 230, drop_item 230,
Canadin 71, LockOn 217, WarpBoss 58/114/33/55/32. 8C252058 : 217 (la valeur 29 du brief est celle
d'une variante de permute.py non reprise).

## Bilan recette par recette

- **CW17** (pointeur local de bloc vers un champ) : 1 levée (8C1AD360), 1 gain partiel (8C24D2AC).
  Sans effet sur 8C047558, 8C2630E4, 8C1ED4DC, 8C0473EC (souvent pire).
- **CW22** (`if (valide) {…}`, un seul point de sortie) : sous la forme « résultat en locale +
  `break` », 1 levée (8C0911C4) ; la boucle `for (;;)` + `break` (8C24D7A8) en est voisine.
  Sous la forme `if (…) {…} else return;`, sans effet (8C24D6DC, 8C0A207C).
- **CW18** (ordre des déclarations, décalage nommé dans le bloc) : 1 gain partiel (8C06718C, places
  en pile). Sans effet sur 8C093D80, 8C1E7C88, 8C0C901C, 8C2630E4, 8C0473EC.
- **CW01/CW21** (adresse prise dans un bloc) : aucun gain ; `&x;` ne change rien, `T **home = &x`
  met la variable en pile et casse la fonction (258 à 341 octets).
- **CW03** (constante nommée) : aucun gain (la propagation des constantes l'efface : 8C251E78,
  8C1ED4DC, 8C2630E4).
- **CW19** (barrière de cast) : aucun gain (8C047558, 8C093D80 : pire).
- **CW20** (`(unsigned char)` explicite) : aucun gain (8C1ED4DC).
- **CW12, CW14, CW15, CW10** : aucune `near` du lot ne s'y prêtait (pas de prototype mixte, pas
  de cast d'adresse ni de `* 8` en cause).
- **Écritures mortes** `if (0) g = 1;` / `if (0) g = v;` : supprimées avant l'allocation, sans
  effet (8C0C901C, 8C047558).
- **Nouveau, hors recettes** : `{ (void)v; return; }` (P8.2045) : 3 levées. L'instruction `(void)`
  sur une variable non constante garde le bloc de retour jusqu'à la pose des branchements. Elle est
  sans sémantique : traitée comme une écriture morte admise (décision du 2026-12-04) et signalée
  par un commentaire dans chaque source. `(void)0`, `v;` sans cast ou une locale constante ne
  marchent pas.
- **Nouveau** : affectation écrite dans les deux branches (P8.2043), 2 levées ; éléments relus
  au lieu de locales flottantes (P8.2046).

## permute.py

Deux lancements (`--jobs 2 --max-minutes 3`, sous `timeout 240`) : 8C06718C (forme à 10 octets,
1 650 essais) : 10 ; 8C24D2AC (forme à 21 octets, 1 718 essais) : 21.

## Impasses

- fneg/float de TObjAction (P8.1121) : aucune recette ne touche l'ordre `fneg`/`lds` (docs/205
  le disait déjà).
- Rotations de registres conservés (P8.1805 : 8C1EC938, 8C1ED880, 8C15F3D0, 8C0D9708, 8C0C901C,
  8C1E7C88) : CW18 et CW21 sans effet.
- 8C251E78 : `mov #-1,r0 ; add r0,r4` introuvable (toute constante nommée est propagée).
- 8C252058 : l'ordre `shlr8 ; shlr16` est retrouvé par `d >>= 8; mon = d >> 16;`, mais
  l'`exts.b` en place (et le `mov r14,r0` qui suit) manque : code plus court de 2 octets, pool décalé.
- 8C1ACF0C : les pools vidés après chaque sortie restent introuvables.

## Points à vérifier

- P8.2045 est un artefact : à confirmer comme admis par l'agent principal (même règle que les
  écritures mortes). Les trois sources le signalent par un commentaire `// (void) : voir l en-tete`.
- `symbols/proofs.csv` n'est pas mis à jour (consigne) : 8 lignes à ajouter (8C1AD360, 8C0911C4,
  8C24D7A8, 8C0A24A8, 8C0A25E0, 8C252A1C, 8C24D6DC, 8C0A207C).
- Les camera_* (8C0A24A8, 8C0A25E0) déroulent l'aide `camera_activate_mode` (8C0A1D28, prouvée à
  part) : la source ne l'appelle plus.

## Auto-contrôle (graine 2026)

20 marques `near`/`@addr` tirées au hasard (`random.seed(2026)`) parmi les 848 des 14 fichiers,
relues contre la sortie de `mw_compare.py` : voir le résultat ci-dessous.

Résultat : **20/20 conformes** : les 19 `@addr` tirées (8C1E9AA4, 8C065004, 8C0907D8, 8C090FCC,
8C262D14, 8C1E903C, 8C1EEC94, 8C06BB8C, 8C07220C, 8C065F08, 8C251B5C, 8C0C9BA4, 8C067574, 8C065698,
8C15ED10, 8C0C9544, 8C253B88, 8C160F10, 8C0C9260) donnent MATCH ; la `near` 8C15F3D0 reste à
585 octets, comme le tableau l'indique. Suite complète : `tools/run_proofs.sh` 1 364 fichiers,
0 échec ; `check_proofs_symbols.py -v` : 0 contradiction.
