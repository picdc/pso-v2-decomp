# 170 (lot 4) — Unités partielles, phase 67, sous-agent du worktree units-4

Phase 67 (spec `specs/066-units-72/`). Lot de 20 unités partielles à petits manques. Travail non
commité ; l'agent principal intègre `proofs.csv`.

## 1. Bilan

Six fonctions ajoutées, cinq unités complétées.

| Unité | Avant | Après | Fonction(s) ajoutée(s) | Recette |
|---|---|---|---|---|
| `TWindowSubSymbolChat` | 25/26 | 26/26 | 8C1D2760 `set_corner_object_at_cursor` | accesseurs inline `px()`/`py()` lus dans des locales `short` (P8.220) |
| `TOLightMachine01` | 6/8 | 8/8 | 8C1C05A8 constructeur, 8C1C0780 `load_assets` | `bml_object`/`bml_texlist` (P8.168) et passage du fichier en `r3ide` (P8.221) |
| `TObjNpcMoja` | 4/5 | 5/5 | 8C177EC0 constructeur | même recette (P8.221) |
| `unit_8C179728` | 13/14 | 14/14 | 8C179A10 `battle_param_load` | fonction inline `battle_param_copy`, `dst` déclaré avant `d`, `r3ide` (P8.222) |
| `TAdNetModeSelect` | 13/14 | 14/14 | 8C0EC5E8 `net_mode_select_draw_description` | prototype `draw_text_at_depth(x, y, s, color, z)` (P8.223, cas de P8.166) |

Avancée sans preuve : `str_prime_prs` 8C23D98C passe de 65 à 22 octets d'écart avec
`long u = c; if (...) u -= 32; c = u;` (noté dans le fichier).

Changer de compilateur s'est montré rentable. Trois des cinq unités complétées passent seulement
en `r3ide`, et les autres fonctions de leur fichier restent exactes.

## 2. Impasses (formes essayées pendant cette passe)

- `TObjEneBeast` 8C0E54AC (constructeur, 51 octets) : compilateur r3 (pire), setter inline de
  `variant_params` (pointeur, puis indice). P8.173 n'est pas en cause : aucun argument flottant.
- `str_prime_prs` 8C23D98C : paramètre `long`/`int`/`short` et copie `char`, toupper inline,
  `long u` puis `c = u` (22 octets), puis `char d = u`, cast `(char)u`, recherche inline. Compilateurs
  r3 et r3ide : sans changement.
- `TItemWpnRocketPunch` 8C24AFB0 (et son jumeau `…ON` 8C25D010, non retenté) : sans locales,
  `tl` après `left`, `tl` chargé dans les deux branches, accesseurs `tex()` et `mdl(left)` (3 formes).
  r1/r3 restent échangés.
- `TWindowMenuInfomation` 8C1DC788 : accesseurs `rect_h()`, `cur()`, `half_inner()`, locales
  `h`/`c`, pointeurs `&scroll_y` et `&rect_height`, compilateurs r3 et mars.
- `TItemObjMoonAtomizer` 8C259210 : accesseur sur une dérivée locale de `LockOnTarget`, fonction
  libre inline, locale `short`/`unsigned short`, comparaison inversée, r3 et r3ide.
- `gap_8C09EE10` 8C09EE10 : trois compilateurs, compteur unique, `src++` séparé, indice `src[n]`.
- `TWindowComCard` 8C1F1F30 : `return new` direct, affectation dans le test, globale relue, et le
  build de mars. Carte et fenêtre restent échangées entre r13 et r14.
- `TWindowSubShortCutList` 8C21CE58 : `cur` avant `first`, pointeur `sel`, `page / 4` en
  argument, r3 et mars.
- `TCameraEditor` 8C0A46F0 : `strcmp("", nom)`, test sans `!= 0`, `end = &e[n]` hors du `for`,
  r3 et mars.
- `TWindowChoiceSetting` 8C260590 : fonctions inline `scroll_toward` (pointeur, référence),
  pointeur local, cible locale, r3 et mars.
- `TWindowMessageLog` 8C226054 : accesseurs `line_y(k)`/`line_bottom(k)` (3 formes), r3 et mars.
- `TOKurage` 8C1232B4 : accesseurs P8.168 (avec indice, sans indice, membres). Sans
  `#pragma inline_depth(2)`, le constructeur n'est plus déplié ; avec le pragma, 41 octets d'écart.
- `TBoss1DragonColli_C` 8C198E88 : ordre des paramètres avec le flottant en tête (l'appelant ne
  correspond plus), `step` supprimé, ordre `step, z`, `flags` en tête de boucle.
- `TPhotonYoulla` 8C174C54 : r3 (16 octets, mais deux autres fonctions cassent), mars, locale
  `ci`, `prev_motion = motion_index`.

## 3. Patterns versés dans docs/45

- P8.220 : un champ court lu par un accesseur inline dans une locale est lu plus tôt.
- P8.221 : P8.168 marche avec le plug-in `r3ide`. La note « sans effet » de P8.168 est corrigée
  pour `TObjNpcMoja` et `TOLightMachine01`. Piège noté : `inline_depth` dans un constructeur
  déplié.
- P8.222 : une fonction inline de copie donne `(tampon + K) + d * taille`.
- P8.223 : le prototype de `draw_text_at_depth` (cas de P8.166).

## 4. Fichiers modifiés

`tests/mwshc/units/` : `TWindowSubSymbolChat.cpp`, `TOLightMachine01.cpp`, `TObjNpcMoja.cpp`,
`unit_8C179728.cpp`, `TAdNetModeSelect.cpp`, `str_prime_prs.cpp` (commentaire seul) ;
`docs/45-codegen-patterns.md` ; ce document.

## 5. Vérifications

- `tools/run_proofs.sh` (suite complète) : 1092 fichiers, 0 échec, 8 693 fonctions identiques.
- `tools/check_proofs_symbols.py` : 0 contradiction.
- Auto-contrôle (graine 2026) : 20 éléments tirés sur 25, relus contre le code (correspondance
  mw_compare des six fonctions, en-têtes `@unit`, `@compiler`, recettes, `@confirms`, entrées de
  docs/45). Résultat : 20/20.

## 6. À vérifier par l'agent principal

- Ajouter à `symbols/proofs.csv` les six adresses : 8C1D2760, 8C1C05A8, 8C1C0780, 8C177EC0,
  8C179A10 et 8C0EC5E8.
- `TOLightMachine01.cpp`, `TObjNpcMoja.cpp` et `unit_8C179728.cpp` passent de mars à `r3ide`.
- `TObjNpcBringer` 8C1781A0 (hors lot) a le même symptôme que `TObjNpcMoja`. La recette P8.221
  vaut d'être essayée.
- Retenter P8.221 sur les autres impasses P8.168 des fichiers compilés en mars : `TObjHashiBase`,
  `TObjGoalWarpAncient`, `TODoorVoShip`, `TOExplosiveMachine`.
