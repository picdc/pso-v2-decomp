# 210 — Unités (phase 106), lot 1 : `near` du jeu

_Sous-agent mwshc du lot 1, worktree `phase106-1`. 55 fonctions `near` et une jamais écrite. La structure
relue sur l'image, puis les formes des phases 104 et 105. 2026-12-04._

## Bilan

- **22 fonctions** recompilées à l'identique sur 56 : 21 `near` levées et `status_window_draw_number`, écrite.
- **34 `near`** restent. Cinq ont un écart réduit : 8C118EF0, 8C129310, 8C0427E4, 8C04B924, 8C09ED28.
- **Patterns** : P8.2260 à P8.2271 (12). P8.2272 à P8.2279 ne sont pas utilisés.
- **Unités** : onze passent de `@unit-partial` à `@unit`, une est créée (`status_window_draw_number.cpp`).
- `tools/run_proofs.sh` (worktree) : 1 377 fichiers, 0 échec, 14 691 fonctions identiques, 30 contre-épreuves.
  `check_proofs_symbols.py -v` : **1 contradiction ouverte** dans le worktree, 8C19A560. `text.cpp` la prouve, mais
  `symbols/translation-units.csv` la range encore à part. Ce fichier généré n'a pas été modifié. Régénéré par
  `tools/translation_units.py` dans une copie hors dépôt, il donne 0 contradiction.

## Par fonction

Écarts en octets. L'écart « avant » est remesuré dans ce lot : il peut différer de celui de l'ancien commentaire.

| Fichier | Fonction | Avant | Après | Forme, ou formes essayées |
|---|---|---:|---:|---|
| `TObjPlayer_8C01E5C0.cpp` | 8C01E920 | 28 | 28 | 65 formes, dont les lectures mortes (P8.2240) et les copies en chaine dans les constructeurs des membres, permute.py 2 168 essais. leader en short : 26, mais la constante change. |
| `TObjPlayer_8C01E5C0.cpp` | 8C01EF50 | 28 | 28 | même cause que 8C01E920 |
| `TObjPlayer_8C01E5C0.cpp` | 8C01F4F0 | 28 | 28 | même cause que 8C01E920 |
| `TObjPlayer_8C01E5C0.cpp` | 8C021164 | 178 | 0 | `switch`, puis `x = x & 0xFFFFFFFD` (P8.2267) |
| `TObjPlayer_8C01E5C0.cpp` | 8C023F3C | 5 | 5 | 10 formes. |
| `TObjPlayer_8C01E5C0.cpp` | 8C0258B0 | 32 | 32 | x = x op y au lieu de x op= y. |
| `TObjPlayer_8C01E5C0.cpp` | 8C026984 | 186 | 186 | 32 formes (types de i, écritures mortes). |
| `TObjPlayer_8C01E5C0.cpp` | 8C02B2D8 | 1045 | 0 | aide inline à indice, ordre des locales (P8.2268) |
| `str_TArmorRandom.cpp` | 8C18F490 | 6 | 0 | remplissage en place, compteur partagé (P8.2260) |
| `str_TArmorRandom.cpp` | 8C18F654 | 6 | 0 | idem (P8.2260) |
| `str_TArmorRandom.cpp` | 8C18F814 | 6 | 0 | idem (P8.2260) |
| `gap_8C0422CC.cpp` | 8C042630 | 322 | 0 | `*o++` final, cumul copié (P8.2265, P8.2271) |
| `gap_8C0422CC.cpp` | 8C0427E4 | 29 | 20 | count et e déclarés en tête, *count++ = 0x118. Reste : r9 et r11 échangés, r9 et r12 échangés. Une quarantaine de formes, permute.py 3 697 essais. |
| `TNECFontEORFunction.cpp` | 8C04B924 | 49 | 41 | v = e->v >> 1, locales déclarées à l'usage. 33 formes, permute.py 3 429 essais. |
| `TNECFontEORFunction.cpp` | 8C04BC38 | 230 | 0 | paramètre modifié en place (P8.2269) |
| `TItemMag.cpp` | 8C07E128 | 57 | 0 | écriture morte dans une structure (P8.2266) |
| `TItemMag.cpp` | 8C07E398 | 18 | 18 | kind repris pour area, hp, max_hp ou mask : 18 à 558. |
| `TCMCharacter.cpp` | 8C09BB50 | 11 | 11 | v, o ou les deux dans une structure locale (P8.2263). |
| `TCMCharacter.cpp` | 8C09C04C | 53 | 53 | 53 octets mesurés. Relecture seule, aucune forme nouvelle. |
| `TAttackTrace_Polygon.cpp` | 8C118EF0 | 65 | 8 | taille exacte : fade_alpha en deux instructions (a = ... ; a -= 32), pas dans une variable, locales en tête. Reste s (image r13) et step (r7) échangés, comme 8C119140. 40 formes, permute.py 3 907 essais. |
| `TAttackTrace_Polygon.cpp` | 8C119140 | 8 | 8 | 12 formes, dont la structure locale (P8.2263). |
| `TObjGoalWarpAncient.cpp` | 8C157EA8 | 132 | 0 | accesseurs de modèle, `inline_depth(4)` (P8.2245) |
| `TObjGoalWarpAncient.cpp` | 8C157FA8 | 205 | 0 | idem (P8.2245) |
| `subcommand_handlers_8C1951DC.cpp` | 8C19547C | 3 | 3 | 12 formes. |
| `subcommand_handlers_8C1951DC.cpp` | 8C1957F4 | 3 | 3 | 11 formes. |
| `TLobby.cpp` | 8C016340 | 29 | 29 | relecture seule, aucune forme nouvelle. |
| `loaders.cpp` | 8C03D954 | 14 | 14 | hdr en champ d'une structure locale (P8.2263) ; e : 35 ; align : 423. |
| `TObjEneRe2Flower_EffSmoke.cpp` | 8C05F2A0 | 102 | 102 | permute.py 3 664 essais. |
| `TWindowSubStatus_8C087974.cpp` | 8C087E68 | 8 | 8 | 19 formes. t = (t + d.minute) * 60 écrit en place : 5, get_internet_time_frames intacte. |
| `TGroupEnemySetEditor.cpp` | 8C0902EC | 57 | 0 | forme de `TGroupSetEditor::find_nearest` (P8.2249) |
| `unit_8C09ED28.cpp` | 8C09ED28 | 19 | 14 | n réutilisé (n = 0 après num_objects). Reste r3 et r4 échangés. 35 formes, permute.py 6 323 essais. |
| `TTecCtrl.cpp` | 8C0AF604 | 39 | 39 | permute.py 34 (2 973 essais), avec une copie de techs posee dans une seule branche (non retenu). |
| `TObjEneNanoDrago.cpp` | 8C0BFBC8 | 38 | 38 | 28 formes, dont les lectures mortes après model et texlist. |
| `TObjEneDubchik.cpp` | 8C0CE0CC | 5 | 5 | mo ou root en champ d'une structure locale (P8.2263) ; i : 673. |
| `TLockOnCursor.cpp` | 8C0DA074 | 2 | 2 | 20 formes, dont slot lu en non signe. |
| `TObjEneDf2Bringer.cpp` | 8C0F491C | 10 | 10 | n en champ d'une structure locale (P8.2263) ; i : 582. |
| `TRelFileHolder.cpp` | 8C105264 | 19 | 19 | 40 formes, dont la structure locale (P8.2263). permute.py : 6 avec short size et des copies (change le code, non retenu). |
| `str_LoadPvmFileTls_s_load_er.cpp` | 8C1188F0 | 12 | 12 | 18 formes, permute.py 3 872 essais. |
| `TContainerAncient01.cpp` | 8C129310 | 60 | 41 | accesseurs inline du modèle, r /= 2.0f sur une locale. 56 formes, dont les lectures mortes, permute.py 3 677 essais. |
| `TOMineIcon04.cpp` | 8C13E7D0 | 51 | 0 | lecture morte (P8.2240) |
| `TBoss3VoloptMonitor.cpp` | 8C1516EC | 5 | 0 | accesseur inline d'objet (P8.2245) |
| `quest_opcodes.cpp` | 8C172388 | 75 | 0 | post-incrément final (P8.2265) |
| `TObjBoss2RaftSplash.cpp` | 8C185E2C | 9 | 0 | constante dans l'expression d'usage (P8.2264) |
| `str_TItemCondition.cpp` | 8C192F3C | 5 | 0 | borne relue dans la table (P8.2262) |
| `TWindowSubCustomEquip.cpp` | 8C19804C | 8 | 8 | relecture seule, aucune forme nouvelle. |
| `text.cpp` | 8C19A560 | 11 | 0 | prototype : flottant avant l'entier (P8.2215) |
| `TBoss4Type1.cpp` | 8C1B4E78 | 46 | 46 | x = x op y au lieu de x op= y. |
| `TObjRaderCol.cpp` | 8C1C47C4 | 90 | 90 | 50 formes. while (is_hidden) return; : 18. case 1: break; case 0: : 4, avec un cmp/eq #1 en trop (non retenu). permute.py 45 (3 859 essais). |
| `TWindowComCard.cpp` | 8C1F1F30 | 9 | 0 | global testé, puis copié (P8.2261) |
| `TObjDFHorming.cpp` | 8C21BE48 | 367 | 367 | 46 formes (njSqrt, prototypes, lectures et écritures mortes). short r : 134, mais avec un exts.w en trop qui ne fait que realigner le code (non retenu). permute.py 114 (3 722 essais), par une variable non initialisee. |
| `TWindowMessageInfomation.cpp` | 8C226054 | 39 | 39 | 32 formes, permute.py 3 559 essais. |
| `TChallenge.cpp` | 8C243FBC | 9 | 9 | 9 octets mesurés. Sans gain : old ou k dans une structure locale (P8.2263) ; bad : 21 ; id : 298. |
| `TOVS2Wall01.cpp` | 8C25809C | 16 | 0 | lecture morte (P8.2240) |
| `TItemWpnOnRocketPunch.cpp` | 8C25D010 | 5 | 0 | structure locale (P8.2263) |
| `gap_8C26B124.cpp` | 8C26B124 | 3 | 0 | `((long)p[1] >> 16) & 0xFFFF` (P8.2023) |
| `status_window_draw_number.cpp` | 8C087800 | jamais écrite | 0 | affectation dans l'indice (P8.2270) |

## Impasses

- **Constructeurs de `TObjPlayer`** (8C01E920, 8C01EF50, 8C01F4F0) : même début, même écart de 28 octets.
  L'image lit l'adresse +0x5D8 avant `this`. 65 formes ne changent pas cet ordre.
- **8C21BE48** : l'image laisse vide le délai de l'appel à `njSqrt`. Aucune forme naturelle ne le fait.
- **8C1C47C4** : l'image a un second `bra fin ; nop`, jamais exécuté. Les formes proches changent le test.
- **Registres échangés seulement** : 8C118EF0, 8C119140, 8C023F3C, 8C09BB50, 8C0CE0CC, 8C0F491C, 8C105264,
  8C09ED28. La structure locale (P8.2263) ne les lève pas là où elle a été essayée.

## Points à vérifier

- Relancer `tools/translation_units.py` à la clôture (fait par `tools/rebuild.sh`), puis `check_proofs_symbols.py`.
- `TItemWpnRocketPunch.cpp` 8C24AFB0 (autre lot) est le jumeau de 8C25D010 : essayer P8.2263.
- `text.cpp` : l'ordre des paramètres de 8C19A624 change (flottant avant l'entier). Les autres prototypes du
  dépôt n'ont pas été revus.
- `status_window_draw_number` : `digits` est `unsigned short` ; `TWindowSubStatus_8C087974.cpp` le déclare
  `long`.
- Les lectures et écritures mortes (8C13E7D0, 8C25809C, 8C07E128) sont signalées par un commentaire. Elles
  imitent un effet de la source d'origine, qui reste inconnue.

## Écarts aux consignes

- 8C01E920 : 65 formes, et 8C129310 : 56, au lieu d'une cinquantaine. Les dernières viennent des pistes du
  lot 3 (P8.2307, P8.2308).
- Les patterns n'ont pas de ligne « Ghidra » : la sortie de Ghidra n'a pas été consultée.

## Auto-contrôle (graine 2026)

20 fonctions du brief tirées au hasard (`random.seed(2026)`, `random.sample`), recompilées et comparées à
l'image : **20/20 conformes** au tableau. 7 identiques : 8C02B2D8, 8C25D010, 8C172388, 8C04BC38, 8C13E7D0,
8C07E128 et 8C087800. 13 écarts confirmés : 8C119140, 8C0BFBC8, 8C026984, 8C129310, 8C0F491C,
8C03D954, 8C105264, 8C1B4E78, 8C0AF604, 8C1188F0, 8C087E68, 8C01E920, 8C0258B0.
