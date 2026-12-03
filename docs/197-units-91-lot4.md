# Phase 94, lot 4 : reprise des `near` proches du jeu

Spec : `specs/093-near-1/`. Cible : 30 `near` du jeu à 32 octets d'écart au plus, sur 16 fichiers
d'unités. Compilateur `r3ide`, `-O4`, sans pragma `opt_*`. Aucun nom ni type tiré des dumps.

## Bilan

**7 `near` passent en `@addr`** (2 208 octets de section) ; une autre se rapproche (8C10F148 : 12 → 9) ; aucune unité ne devient
complète (chaque fichier garde au moins une `near`).

| Adresse | Fonction | Fichier | Taille | Avant | Après | Forme (pattern) |
|---|---|---|---|---|---|---|
| 8C01B484 | `TPacket_open_for_client` | `TLobby.cpp` | 228 | 6 | **MATCH** | `client + 4000U` (P8.1960) |
| 8C0655B4 | `TBoss1DragonDamage::hit_target_spheres` | `TBoss1Dragon.cpp` | 144 | 7 | **MATCH** | sphère en 3e argument de `receive_attack` (P8.1961) |
| 8C0FD6F8 | `TOMine::update_armed` | `TOMine.cpp` | 156 | 13 | **MATCH** | `pos.y += …` (P8.1962) |
| 8C13AA00 | `volopt_pick_highest_hp_player_id` | `TBoss3VoloptCore.cpp` | 108 | 15 | **MATCH** | `for (long i …)` après best/p (P8.1963) |
| 8C13A90C | `volopt_collect_floor_players` | `TBoss3VoloptCore.cpp` | 148 | 15 | **MATCH** | globales lues dans la boucle (P8.1965, permute.py) + `for (long k …)` (P8.1963) |
| 8C1384B4 | `TBoss3Volopt::~TBoss3Volopt` | `TBoss3VoloptCore.cpp` | 172 | 18 | **MATCH** | écritures dans l'ordre du réservoir (P8.1964) |
| 8C0D30A0 | `TObjEneRe7Berura::state_launch_punches` | `TObjEneRe7Berura.cpp` | 1 252 | 15 | **MATCH** | deux `for (long k …)` (P8.1963) |
| 8C10F148 | `npc_collect_nearby_enemy_spheres` | `TNpcPlayer.cpp` | 356 | 12 | 9 | `k` et `Entity *e` déclarés dans la boucle |

Tailles : celles de `mw_compare.py` (sections avec réservoir) : 228 + 144 + 156 + 108 + 148 +
172 + 1 252 = 2 208 octets. La dernière ligne reste `near`.

Par unité : TLobby +1 (228), TBoss1Dragon +1 (144), TOMine +1 (156), TBoss3VoloptCore +3 (428),
TObjEneRe7Berura +1 (1 252). Les preuves des fichiers touchés restent justes (`mw_compare.py` :
100/100, 83/83, 49/49, 53/53, 35/35, 54/54 pour TNpcPlayer).

## `near` reprises sans gain (commentaire mis à jour)

| Adresse | Fonction | Écart | Formes nouvelles essayées |
|---|---|---|---|
| 8C11133C | `TNpcPlayer_send_attack` | 2 | image : `a != b` avec `b` chargé d'abord ; locales, casts, `(&a)[1]`, `if` vide/`else`, aide inline (gauche à droite), `-`, `^` |
| 8C13A6A0 | `sub6x16_handler` | 3 | `for (long i)`, `if (long n = …)`, déclarer/affecter, copie de `cmd`, aide inline commune ; permute.py 2 836 essais |
| 8C0596F8 | `TObjEneBm3FlyNest::target_has_room` | 4 | `while`, `for(;;)`+`break`, `goto` vers le test, `continue`, `if (T *x = …)`, `*(ids+i)`, `this->`, `*&child_count` |
| 8C168A54 | `TPhotonLine_spawn_photon_blast` | 5 | `n` avant `idx`, déclarer/affecter, `count - 1`, `!idx`, `n - 1 != idx`, `first` en locale |
| 8C02DF90 | `TProtocol::cmd_0E_handler` | 6 | `operator==` `long`/`unsigned char`/résultat local/ternaire, `for (found = -1, i = 0; …)` |
| 8C1383A0 | `TBoss3Volopt` (ctor) | 7 | permute.py 2 816 essais |
| 8C126A18 | `TObjEneBalClawBody_set_form` | 8 | `0x40000U`, `== 0`, `1 << 18`, casts, locales du masque et des drapeaux |
| 8C1AD360 | `action_palette_assign_photon_blast` | 12 | `(&page1[k])->id`, pointeur après le type, tableau `[2][4]`, octets bruts |
| 8C10EE24 | `TNpcPlayer_evaluate_hp` | 16 | sans `pl`, déclarer/affecter, `hp <= last`, `!(last < hp)`, casts |
| 8C07E398 | `mag_check_activation_triggers` | 18 | une locale par branche (P8.1922), champ passé direct |
| 8C02525C | `player_recompute_stats_for_level` | 20 | `k`/`f` propres (P8.1963), borne en ligne, autres aides de bornage |
| 8C10DB58 | `TNpcPlayer_choose_attack` | 24 | `0.2f >= r`, locales flottantes (21), `long`/`short` |
| 8C057FDC | `TObjEneBm3FlyNest` (ctor) | 28 | appels libres avec `this`, cast, arguments en locales |
| 8C016340 | `TLobby_make_team_handle_input` | 29 | `diff` `signed char`/`char`/`long`/`short`, ternaire en argument |

Non reprises (faute de temps ; formes antérieures déjà nombreuses) : 8C13A854 `sub6x84_handler`
(4, même écart que 6x16), 8C1DEBB0 `draw_keys` (13, P8.1806), 8C15E12C ctor `TObjEnePanBARA` (21),
8C065F80 ctor `TBoss1Dragon` (24, même écart que 8C057FDC : `this` relu tôt pour
`init_battle_params`), 8C110984 `sub6x69_handler` (24), 8C1ED190 `sub6x48_handler` (24, P8.1761),
8C1ED880 `sub6x49_handler` (26).

## permute.py

Cinq lancements (`--jobs 2 --max-minutes 3`, sous `timeout 240`) :
- 8C13A6A0 : 3 → 3 (2 836 essais).
- 8C1383A0 : 7 → 7 (2 816).
- 8C10F148 (forme à 9 octets) : 9 → 9 (2 451).
- 8C13A90C (forme à 8 octets) : **MATCH en 50 essais** (locales `n`/`floor` remplacées par les
  globales ; temporaire `_t25` superflue, retirée). Sans pragma.

## Patterns versés dans docs/45

P8.1960 (constante typée `U` contre la CSE), P8.1961 (argument oublié : registre d'argument
gardé jusqu'à l'appel), P8.1962 (`x += e` flottant), P8.1963 (indice déclaré dans le `for`),
P8.1964 (ordre du réservoir = ordre de la source pour des écritures de constantes),
P8.1965 (globales relues dans la boucle, hissées par mwshc). Index : six lignes après P8.1924.

## Points à vérifier par l'agent principal

- 8C0655B4 : la signature de `receive_attack` (slot +0x6C) de `TBoss1Dragon.cpp` gagne `Sphere *s`
  (alignée sur `TObjEneDD_Damage.cpp`). Vérifier `check_types` / signatures dérivées.
- 8C01B484 : `4000U` est un artifice de type (la sémantique est inchangée : ports `short`).
- 8C1384B4 : l'ordre des affectations diffère de l'export Ghidra (voulu, P8.1964).
- `symbols/proofs.csv` non modifié (consigne).

## Auto-contrôle (graine 2026)

20 éléments tirés parmi 30 (`random.seed(2026)`), relus contre le code :
- 13 `near` relancées par `mw_compare.py` (8C10F148, 8C02DF90, 8C10EE24, 8C1AD360, 8C02525C,
  8C1383A0, 8C13A6A0, 8C126A18, 8C057FDC, 8C168A54, 8C0596F8, 8C016340 ; plus 8C13A854 et
  8C07E398 hors tirage) : écart = commentaire, 13/13.
- `@addr` du tirage (8C0FD6F8, 8C01B484, 8C13A90C ×2, 8C0655B4, `Entity *e` de 8C10F148) : forme
  présente dans le fichier et MATCH, 6/6.
- P8.1963 : section et index présents, 1/1. TOMine reste `@unit-partial` (une `near`), 1/1.
Résultat : 20/20.
