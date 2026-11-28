# Phase 70, lot 5 : TLightCnkEasy, loaders, TLobbyGoal

## Point d'étape (fin de lot)

- **96 fonctions ajoutées**, à l'octet, `r3ide`, sans pragma, dans trois fichiers neufs.
- `TLightCnkEasy` : +53, **unité complète** (69/69).
- `loaders` : +23, 25/28. Restent les trois grosses fonctions (8C03D6A4, 8C03D954, 8C03E670).
- `TLobbyGoal` : +20, 23/28. Restent le constructeur, le but, le rendu et le glissement du ballon,
  et `TLobbyBall::run_task` (quasi-correspondance de 4 octets).
- Suite complète : 1 164 fichiers, 0 échec ; `check_proofs_symbols` : 0 contradiction.

## 1. Fichiers

- `tests/mwshc/units/TLightCnkEasy.cpp` (`@unit`) : listes de lumières, lumières d'entité, paramètres
  de zone `area_light` (structure de 0x44 octets en 8C428D80), classes `TLightNinja`,
  `TLightCnkEasy`, `TLightCnkSimple`, `TLightCnkEasyMulti`, `TLightCnkMulti`, `TLightDirect` (base
  `TLightBase` à constructeur inline), `TLightListClear`, lumières multiples `multi_light_*`. Les
  fonctions d'application reçoivent la lumière en r4 : fonctions C à un pointeur, noms appliqués
  gardés.
- `tests/mwshc/units/loaders.cpp` (`@unit-partial`) : chargeur `TBinModel` (structure C de 0x440
  octets), tampon temporaire partagé, noms de fichiers. Le pool de chaînes 8C2FAB34 commence par
  `"TBinModel"` (variable `TBinModel_name`). Les trois grosses fonctions sont écrites sans `@addr`
  pour garder l'ordre du pool.
- `tests/mwshc/units/TLobbyGoal.cpp` (`@unit-partial`) : état partagé du ballon (8C527F20),
  horloge `TAreaClock`, fusées, buts, ombre du ballon, chargement des jouets. Les données
  8C346510-8C34653C (liste des modèles, archive `biri_ball.bml`) sont écrites dans le fichier ;
  `lobby_ball_pool_prefix` réserve les chaînes `"\tC4Goal"`, `"Go!"`, `"Good Bye"` des fonctions du
  ballon non écrites (hypothèse, comme les réserves des phases 68 et 69).

## 2. Patterns versés dans docs/45

P8.480 à P8.487 :

- P8.480 sous-tableau d'une structure globale lu par un pointeur local déclaré dans un bloc ;
- P8.481 `switch` contre `if`/`else` : constantes hissées ou non hors d'une boucle ;
- P8.482 écritures mortes dans une structure locale gardées par mwshc ;
- P8.483 inline à deux paramètres : arguments évalués avant le corps ;
- P8.484 `return g(…)` dans une branche ;
- P8.485 `x++;` puis `if (x == k)` ;
- P8.486 chaîne `if`/`else` terminée par `else if (k)` ;
- P8.487 deux sorties dans une même structure locale, en haut de trame.

Rappels utiles déjà connus : ordre des déclarations des locales (P8.30), affectation en chaîne
écrite en ordre inverse (P8.47, `sc.z = sc.y = sc.x = …` dans 8C241CC0), variable neuve pour une
seconde boucle (8C013C58, 8C03DF84), `if (n >= N) return;` plutôt qu'un bloc `if (n < N)`.

## 3. Impasses

- **8C03D6A4** `TBinModel_load_file_list` (594 octets) : 170 octets d'écart. L'allocation des
  registres conservés diffère dès le prologue (image : `m` en r13, `flags` en r10, `files` en r9 ;
  mwshc : `files` en r13). Formes essayées : variables de boucle séparées pour les boucles de requêtes
  (178 octets). Trop loin pour `permute.py`.
- **8C03D954** `TBinModel_load_bml` (1 110 octets) et **8C03E670** `LoadBmlExec` (1 434 octets,
  `switch` à table de 12 entrées) : premier jet seulement, ~1 000 et ~1 900 octets d'écart.
- **8C241354** `TLobbyBall::run_task` : 4 octets. mwshc charge le littéral 0x36C dans r12 avant le
  `jsr _l_mods` ; l'image le charge dans r0 après. Formes : `long i = 0;` ou `i = 0;` séparé, boucle
  `for (;;)` à deux `break` (qui a réglé le reste). `permute.py` (3 067 essais, 3 min) : rien (mesure
  à 218 octets à cause du décalage).
- Non commencées : 8C240D7C (constructeur du ballon), 8C241040 (but), 8C24154C (rendu), 8C241A2C
  (glissement).

## 4. Points à vérifier par l'agent principal

- `loaders` : `TBinModel` est une structure C ; ses fonctions restent des fonctions C (pas de
  `this`). `TBinModel_release` est déclarée avec `short del` (le test `exts.w`).
- Globales posées par `@sym` absentes ou à affiner dans `globals.csv` : `area_light` (8C428D80,
  structure de 0x44 octets ; `globals.csv` y découpe des flottants séparés), `lobby_ball_sync`
  (8C527F20, structure ; `globals.csv` a `lobby_ball_sync_pos` etc.), `lobby_ball_scores` (8C527EC0),
  `lobby_ball_params` (8C527ECC, structure de 0x54 octets), `lobby_rocket_rot` (8C34659C),
  `shadow_tex_anim` (8C34653C), `bml_texname_8C477820`, `bml_texname_8C47783C`,
  `default_load_file_name` (8C317010).
- `lobby_ball_sync.pending` et `goal_flags` sont des `short` signés (`exts.w`) ;
  `lobby_ball_sync.missile_sound` un `char` signé.
- `TLobbyGoalRocket` : constructeur inline (dans `TLobbyGoal::update`), signature supposée
  `(parent, pos, lifetime, team, three)`.

## 5. Vérifications

- `tools/run_proofs.sh` sur les trois fichiers : 3 fichiers, 0 échec, 96 fonctions.
- Suite complète : 1 164 fichiers, 0 échec (10 006 fonctions recompilées).
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction, aucune ligne « à relire » pour les
  trois fichiers.

## 6. Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 96 `@addr`, relues contre `symbols/functions.csv` (adresse, nom,
taille) et le désassemblage : **20/20 conformes**.
