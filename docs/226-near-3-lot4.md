# 226 — Lot 4 (phase 122) : 26 `near` du jeu (mwshc), depuis la forme saine

_Chantier de `specs/121-near-3/`. Sous-agent mwshc du lot 4, worktree `phase122-4`. 2026-12-06._

## Bilan

- **+3 fonctions du jeu prouvées** : 8C09BB50 `TCMCharacter::state_update_parts` (264 octets),
  8C107B18 constructeur de `TDeadSpot` (1 340 octets), 8C016340 `TLobby_make_team_handle_input` (184 octets).
- **Deux unités complètes** : `TDeadSpot.cpp` (38/38) et `TLobby.cpp` (108/108) passent de `@unit-partial`
  à `@unit` (`match_units.py --unit`). `TCMCharacter` reste partielle (8C09C04C).
- **Forme saine** : elle a servi à 8C09BB50 (`long s`, l'arithmétique de l'image, puis P8.2560). Pour
  8C107B18 et 8C016340, le fichier n'avait pas d'astuce : la forme du fichier était déjà la forme saine.
  Lancée depuis la forme saine, `permute.py` n'a rien rendu d'utile sur 8C10DB58, 8C1188F0 et 8C0DF510.
- **`near` restantes** : 23. Une a baissé sans passer : 8C1ED4DC (32 → 19, pointeur sur la case, forme ordinaire).
- **Aucun début de fonction nouveau** : les trois adresses sont dans `symbols/functions.csv`.
- **Patterns** (docs/45) : P8.2560 (prouvé deux fois), P8.2561 (prouvé), P8.2562 (prouvé), avec leurs
  lignes d'index.

## Par `near`

Écart en octets, mesuré par `tools/mw_compare.py` sur une copie du fichier avec la seule `near` en `@addr`.
« Var. » : formes écrites une à une ; « Bal. » : formes produites par script (comptées à part) ;
« Perm. » : minutes de `permute.py` (`--jobs 4 --iters 1000000 --max-minutes 10`). « Saine » : la recherche
est partie de la forme sans astuce (oui), le fichier n'en avait pas (—), ou non.

| Adresse | Nom | Écart | Var. | Bal. | Perm. | Saine | Forme qui a marché, ou cause de l'impasse |
|---|---|---|---:|---:|---:|---|---|
| 8C09BB50 | `TCMCharacter::state_update_parts` | 11 → **0** | 2 | 0 | 0 | oui | **MATCH** : `long s` (forme saine, 13) puis `o` lu par la globale avant `v = chara_making_visual` (P8.2560) |
| 8C107B18 | ctor `TDeadSpot` | 64 → **0** | 0 | 9 | 6 | — | **MATCH** : copies `ty = ay`, `tz = az` au début du 3e bloc, `ty *= s` au dernier (P8.2561), réduit depuis `permute.py` |
| 8C016340 | `TLobby_make_team_handle_input` | 29 → **0** | 2 | 96 | 6 | — | **MATCH** : champ `difficulty` signé, paramètre `diff` en `long` (9, P8.2562), puis `battle` par la globale avant `w` (P8.2560) |
| 8C140734 | `state_request_textures` | 5 → 5 | 0 | 0 | 0 | non | registres (résultat du `new` r10 contre r12) ; forme saine déjà permutée en phase 121 |
| 8C0CE0CC | `TObjEneDubchik_load_assets` | 5 → 5 | 0 | 0 | 0 | — | registres (premier `new` en r13 contre r14) |
| 8C10ECC4 | `npc_ctrl_update_low_hp_flags` | 6 → 6 | 1 | 10 | 0 | — | registres (`fr1`/`fr2`, P8.2424) |
| 8C10DB58 | `TNpcPlayer_choose_attack` | 6 → 6 | 1 | 0 | 10 | oui | registres (`fr1`/`fr2`) ; forme saine sans structure : 10 ; `permute.py` : 10 |
| 8C0CC604 | `boss1_mound_mesh_build` | 6 → 6 | 0 | 12 | 10 | — | registres (`w`/`nv` r8/r11) ; `permute.py` : 6 |
| 8C21F124 | ctor `TObjPlayerEnding` | 6 → 6 | 1 | 3 | 0 | oui | ordre (constante 0xB0 chargée avant la copie) ; sans `pl` : 189 |
| 8C118EF0 | `TAttackTrace_Polygon::run_task` | 8 → 8 | 0 | 0 | 0 | — | registres (source et pas) ; relu, pas de forme nouvelle |
| 8C119140 | `TAttackTrace_Texture::run_task` | 8 → 8 | 0 | 7 | 10 | — | registres (source r6 contre r14, pas r14 contre r6) ; `permute.py` : 8 |
| 8C087E68 | `get_internet_time_beats` | 8 → 8 | 1 | 15 | 0 | — | registres (60 en r4 contre r3, corps de `frames` déplié) ; `permute.py` : mutations épuisées au départ |
| 8C09C04C | `chara_proportion_blend_vertices` | 35 → 35 | 0 | 18 | 10 | — | registres (`d` r12 contre r9) ; `permute.py` : 4 en rendant la boucle vide infinie (écarté) |
| 8C1188F0 | `LoadPvmFileTls` | 12 → 12 | 1 | 0 | 10 | oui | registres (premier octet du compte r3 contre r0) ; forme saine `n = h.count` : 95 ; `permute.py` : 71 |
| 8C173400 | `quest_script_create` | 15 → 15 | 0 | 0 | 0 | — | registres (`data`/`size` r13/r12) |
| 8C0DF510 | `draw_tail` | 19 → 19 | 1 | 0 | 10 | oui | ordre (`@r2` contre `@(r0,r15)`) ; forme saine : 143 ; `permute.py` : 16 en changeant l'arrondi (écarté) |
| 8C1ED880 | `sub6x49_handler` | 26 → 26 | 0 | 4 | 10 | — | registres (commande r11 contre r13, drapeaux r13 contre r11) ; `permute.py` : 26 |
| 8C1ED4DC | `sub6x33_handler` | 32 → **19** | 6 | 4 | 10 | — | autre (zéro de `active` par `mov #0,r1 ; mov r1,r0`) ; gain : `f_0004` écrit par un pointeur sur la case, tiré de `permute.py` |
| 8C0BFBC8 | ctor `TObjEneNanoDrago` | 38 → 38 | 4 | 4 | 0 | oui | registres (`this` relu en r9 contre r7) ; sans les lectures mortes : 513 (réservoir dupliqué) |
| 8C226054 | `TWindowMessageLog::scroll_to_current` | 39 → 39 | 0 | 0 | 0 | — | ordre (lectures flottantes) ; relu |
| 8C0AF604 | `player_collect_technique_targets` | 39 → 39 | 0 | 4 | 0 | — | registres (`techs` r11 contre r14) |
| 8C1B4E78 | `TBoss4Type1::add_radar_markers` | 46 → 46 | 0 | 0 | 0 | — | registres et ordre (copies de `pos`) ; relu |
| 8C21BE48 | ctor `TObjDFHorming` | 74 → 74 | 1 | 5 | 10 | oui | délai (`jsr @r4 ; nop`, P8.162) ; ordre des copies de l'image (spawn, prev_pos, spawn, center) : 367 |
| 8C0E0E2C | `try_place_opposite_side` | 87 → 87 | 0 | 15 | 0 | — | ordre (`t.x` rangé au délai du `jsr`) |
| 8C162400 | `TODoorMachine01::render` | 173 → 173 | 0 | 0 | 0 | — | ordre (tableau du 3e panneau) ; relu |
| 8C0D1594 | `TObjEneRe7Berura_load_assets` | 740 → 740 | 0 | 0 | 0 | — | délai (`bra ; nop` d'entrée de boucle, P8.2086) ; relu |

Écarts « avant » mesurés au début du lot. Trois notes du code étaient périmées : 8C107B18 annonçait 415
(mesuré 64), 8C0DF510 143 (19), 8C0E0E2C 236 (87). 8C0D1594 : 740 octets comptés pour un seul écart réel
(2 octets puis réservoir décalé).

## Formes qui ont marché

- **8C09BB50** (P8.2560). Forme saine : `long s = v->part_index[3] + 1;` donne l'arithmétique de l'image
  (`exts.w` puis `add #1`), avec `v` et `o` échangés (13 octets ; le `short s` gardé jusqu'ici, trouvé par
  `permute.py` en phase 102, ne valait que 11). Puis `o = parts[chara_making_visual->part_index[3]].b;`
  avant `v = chara_making_visual;`. mwshc fusionne les deux lectures de la globale (aucun appel entre
  elles) : le code garde une seule lecture, mais `o` prend r14 et `v` r13. Réduction : `short s` avec `o`
  d'abord : 4 ; `long s` seul : 13. Même sens.
- **8C107B18** (P8.2561). `permute.py` depuis la forme du fichier (4 723 essais, 351 s) : copies de `ay` et
  `az` dans des temporaires utilisées au dernier bloc. Réduit : les deux copies sont nécessaires (une seule :
  64), posées au début du troisième bloc (juste avant le dernier : 64 ; à la déclaration : 851). Les
  autres mutations de l'outil (`4 > i`, `bad != 0`) sont retirées. Même sens : `ty` et `tz` valent `ay` et
  `az` ; seule la copie est un artifice, signalé par un commentaire.
- **8C016340** (P8.2562 puis P8.2560). Balayage des types (36 combinaisons : champ, locale, paramètre) : le
  champ `difficulty` en `signed char` et le paramètre `diff` de `send_create_game` plus large qu'un octet
  donnent la structure de l'image (`mov.b` sans `extu.b`, `extu.b r1,r7` au délai de l'appel) : 9 octets,
  registres seuls. `TWindowMakeTeam.cpp` déclare déjà ce champ en `signed char`. Puis `battle` calculé par
  la globale avant `w = lobby_make_team_window` : fenêtre en r4, mode en r5. Réduction : champ non signé :
  33 à 113 ; paramètre `unsigned char` : 66 ; `long`, `int`, `short`, `unsigned long`, `unsigned short`
  passent tous. `long` est gardé (comme `battle`, `challenge`, `episode`).

## Impasses (essais de ce lot)

- **Forme saine sans gain** : 8C10DB58 (sans structure à un champ : 10 ; `permute.py` : 10), 8C1188F0
  (`n = h.count` : 95 ; `permute.py` : 71), 8C0DF510 (`depth` lu dans l'appel : 143 ; `permute.py` : 16 en
  écrivant `sin * ts * 12` au lieu de `(sin * 12) * ts`, arrondi changé, écarté), 8C21F124 (sans `pl` :
  189 ; l'image calcule bien `p + 0xAC` puis `+ 8`), 8C0BFBC8 (sans les deux lectures mortes : 513 ; une
  seule : 513 ou 517 ; elles fixent le réservoir de constantes, pas seulement les registres).
- **P8.2560 essayé ailleurs** : 8C0CC604 (`w = vl` à sept places, curseurs des deux boucles échangés, `h`
  par `m`), 8C09C04C (`d` sans `e`, `d` après `s1`, `d` en dernier), 8C1ED880 (copie `cmd = arg` après
  le premier usage, quatre places), 8C0AF604 (`techs` tiré de `pp` avant la copie `p`, quatre formes),
  8C119140 (`s` puis `d` par l'indice, trois formes) : sans gain.
- **8C10ECC4** : quotient avec la conversion de `max_tp` relue pour `mx` : registres justes, mais
  `max_tp` converti le premier (l'expression commune passe devant) ; cinq formes du quotient `q` : 6.
- **8C087E68** : forme P8.2461 dans `frames` (`frames` reste prouvée, `beats` à 8) ; corps de `frames` recopié
  dans `beats` sous six formes du calcul et deux du retour : 8 ou 33 ; trois formes de `beats` : 8.
- **8C21BE48** : l'image copie `spawn`, `prev_pos`, `spawn`, puis `center` avant `njSqrt`. Cet ordre donne le
  bon code des copies mais garde `jsr @r3` avec la constante au délai (367) ; `permute.py` depuis cet ordre
  revient à la copie de `spawn` après l'appel (74).
- **8C09C04C** : compteur de la boucle vide pris à `k`, `j`, `n`, `cnt`, `rem`, `kind`, `int`, sept formes de la
  boucle (`while`, `!=`, `<=`…) : 35 à 617. `permute.py` : 4 en n'incrémentant plus le compteur (boucle
  infinie, écarté).
- **8C1ED4DC** : boucle d'un tour, `t.count` comme indice, `active = t.count - t.count` : 32 à 212.
- **8C0E0E2C** : aide `add_polar(p, r, a)` sous trois formes, pointeur sur `t.x`, déclarations et angle `b`
  comme `try_place_around_owner` : 87 ou pire.

## Points à trancher

1. **8C016340 et `TProtocol.cpp`** : la preuve de l'appelé 8C02F374 déclare `unsigned char diff` ; `TLobby.cpp`
   déclare maintenant `long diff`. Essayé au brouillon : 8C02F374 passe aussi avec `long`, `int`, `short`,
   `unsigned long`, `unsigned short` (son code ne dépend pas de ce type). Proposition : aligner `TProtocol.cpp`
   sur `long` (fichier hors de mon lot, non modifié). Le nom décoré de l'appel change (`...PCcPCclll`), la
   relocation est vérifiée par `@sym TProtocol::send_create_game` (préfixe), sans effet.
2. **8C107B18** : copies `ty`/`tz` qui n'orientent que les registres, signalées par un commentaire. Ce n'est
   ni une écriture morte ni une structure : à accepter ou non.
3. **8C016340** : le champ `difficulty` de la copie locale de `TWindowMakeTeam` passe en `signed char`
   (cohérent avec `TWindowMakeTeam.cpp`) ; toutes les fonctions de `TLobby.cpp` restent justes.

## Écarts aux consignes

- Aucun pragma, aucun `volatile`, aucune option de compilation changée, aucune structure à deux champs.
- 8C016340 : 96 balayages de script (sous le plafond de 300). Les autres : 18 au plus.
- Une recherche `permute.py` (8C016340, 7 octets) a été arrêtée après ~6 minutes : la forme passait à la main.

## Contrôles

- `tools/run_proofs.sh` (suite complète) : 1 380 fichiers, 0 échec, 15 028 fonctions identiques.
- `tools/check_proofs_symbols.py -v` : 0 contradiction.
- `tools/match_units.py --unit` : TDeadSpot 38/38, TLobby 108/108, TCMCharacter 30/31.
- Auto-contrôle (graine 2026) : 20 lignes du tableau tirées au hasard, écarts remesurés sur les fichiers
  finaux : 20/20 conformes (8C1ED4DC remesuré avant son gain ; 19 après).
- `permute.py` : 13 recherches, environ 115 minutes en tout, deux au plus en parallèle ; aucun processus laissé.
