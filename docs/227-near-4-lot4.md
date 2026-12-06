# 227 — Lot 4 (phase 123) : 25 `near` du jeu (mwshc), troisième passage

_Chantier de `specs/122-near-4/`. Sous-agent mwshc du lot 4, worktree `phase123-4`. 2026-12-06._

## Bilan

- **+3 fonctions du jeu prouvées** : 8C118EF0 `TAttackTrace_Polygon::run_task` (264 octets), 8C119140
  `TAttackTrace_Texture::run_task` (216 octets), 8C1ED880 `sub6x49_handler` (600 octets).
- **Une unité complète** : `TAttackTrace_Polygon.cpp` (14/14) passe de `@unit-partial` à `@unit`
  (`match_units.py --unit TAttackTrace_Polygon`). `TObjWarpBoss_8C1E7C88` reste partielle (8C1ED4DC).
- **Forme nouvelle** (P8.2580) : déclarer en tête de fonction des locales que la source plaçait dans des blocs.
  Les trois gains en viennent. Ni `permute.py` ni les essais des phases 105 à 122 ne l'avaient trouvée :
  `permute.py` ne déplace pas les déclarations en mwshc.
- **`near` restantes** : 22. Aucune n'a baissé.
- **Autres compilateurs** (`mars`, `r3`) : mesurés sur les 25. Aucun ne fait mieux que `r3ide` sur la fonction
  entière. 8C162400 : 128 avec `mars` ou `r3` contre 173, mais avec d'autres écarts (arguments de
  `njTranslate`) ; non retenu.
- **Aucun début de fonction nouveau** : les trois adresses sont dans `symbols/functions.csv`.
- **Pattern** (docs/45) : P8.2580 (prouvé trois fois), avec sa ligne d'index.

## Par `near`

Écart en octets, mesuré par `tools/mw_compare.py` sur une copie du fichier avec la seule `near` en `@addr`.
« Var. » : formes écrites une à une ; « Bal. » : formes produites par script (comptées à part) ; « Perm. » :
minutes de `permute.py` (`--jobs 4 --iters 1000000 --max-minutes 10`). « Saine » : « — » si le fichier n'avait
pas d'astuce (la forme du fichier est la forme saine) ; « non » si l'astuce est gardée. « Comp. » : écart avec
`r3ide` / `mars` / `r3`. Causes : registres, délai, ordre, constante, autre.

| Adresse | Nom | Écart | Var. | Bal. | Perm. | Saine | Comp. | Forme qui a marché, ou cause de l'impasse |
|---|---|---|---:|---:|---:|---|---|---|
| 8C118EF0 | `TAttackTrace_Polygon::run_task` | 8 → **0** | 0 | 117 | 0 | — | 8/8/8 | **MATCH** : `d`, `s` déclarés en tête, partagés par les deux boucles (P8.2580) |
| 8C119140 | `TAttackTrace_Texture::run_task` | 8 → **0** | 0 | 10 | 0 | — | 8/8/8 | **MATCH** : même forme (P8.2580) |
| 8C1ED880 | `sub6x49_handler` | 26 → **0** | 0 | 608 | 0 | — | 26/244/26 | **MATCH** : `c` et `s` (deux blocs) déclarés en tête, `q` avant `flags` (P8.2580) |
| 8C19547C | `sub6x60_handler` | 3 → 3 | 0 | 11 | 0 | — | 3/3/3 | registres (étage lu par la copie de `cmd`) ; `rt` en tête, ordres de `floor`/`area` : 3 |
| 8C0475C4 | `reset_all_status` | 4 → 4 | 0 | 14 | 0 | non | 4/380/380 | ordre (`mov.l 0x2EC` / `mov r4,r1`) ; `pm` à six places, `pm` réutilisé pour `status[4]` : 4 à 265 |
| 8C140734 | `state_request_textures` | 5 → 5 | 7 | 2 | 0 | non | 5/17/5 | registres (résultat du `new`) ; types de `bit` et `cls` (P8.2562), `cls` en tête : 5 |
| 8C0CE0CC | `TObjEneDubchik_load_assets` | 5 → 5 | 0 | 135 | 0 | — | 5/27/27 | registres ; `m` en tête, 120 ordres des déclarations : 5 |
| 8C168A54 | `TPhotonLine_spawn_photon_blast` | 5 → 5 | 0 | 148 | 10 | — | 5/5/5 | registres (r0/r1) ; `e`, `idx`, `n`, `i` en tête (128 ordres) : 5 |
| 8C21F124 | ctor `TObjPlayerEnding` | 6 → 6 | 0 | 4 | 10 | — | 6/24/24 | ordre (0xB0 chargé avant `pos`) ; `permute.py` 7 442 essais : 6 |
| 8C087E68 | `get_internet_time_beats` | 8 → 8 | 0 | 21 | 0 | — | 8/13/13 | registres (60 en r4) ; corps recopié, ordres des déclarations, sept formes du calcul : 8 à 33 |
| 8C043774 | ctor `TObjAction` | 14 → 14 | 0 | 0 | 0 | — | 14/18/18 | ordre (arguments de `__construct_array`, code du compilateur) ; relu |
| 8C173400 | `quest_script_create` | 15 → 15 | 0 | 32 | 1 | — | 15/55/21 | registres (données/taille r12/r13) ; 25 types des paramètres, 7 corps du constructeur : 15 à 489 |
| 8C1ED4DC | `sub6x33_handler` | 19 → 19 | 0 | 65 | 0 | — | 19/21/21 | autre (zéro de `active` par r1) ; `q`, `t`, `s` en tête (45 ordres) : 19 |
| 8C0DF510 | `draw_tail` | 19 → 19 | 0 | 20 | 0 | non | 19/226/226 | ordre ; 20 ordres des cinq structures locales : 19 |
| 8C1001B8 | `slime_anim_set` | 35 → 35 | 0 | 238 | 0 | non | 35/111/111 | ordre (P8.2540) ; `p`, `m` partagés par les deux branches, `i`, `q`, `e` en tête : 35 |
| 8C0BFBC8 | ctor `TObjEneNanoDrago` | 38 → 38 | 0 | 0 | 0 | non | 38/—/— | registres (`this` relu en r7 contre r9) ; `mars`, `r3` : relocation décalée ; relu |
| 8C0AF604 | `player_collect_technique_targets` | 39 → 39 | 1 | 127 | 20 | — | 39/855/39 | registres (`p` r12 contre r11, `techs` r11 contre r14) ; 30 remontées, 24 ordres : 39 ; `permute.py` : 34 (écarté) |
| 8C129310 | ctor `TContainerAncient01` | 41 → 41 | 0 | 14 | 0 | — | 41/52/52 | ordre (lecture de `effect_pos.y` avant la division) ; 12 formes de `r`, `r` en tête : 41 à 60 |
| 8C04B924 | `font_cache_render_glyph` | 41 → 41 | 0 | 86 | 0 | — | 41/159/66 | registres (`g`/`e` r9/r8 contre r8/r9) ; types de `g`, copies, `g` réutilisé pour `u`, portées : 41 à 153 |
| 8C21BE48 | ctor `TObjDFHorming` | 74 → 74 | 0 | 28 | 0 | — | 74/518/243 | délai (`jsr @r4 ; nop`, P8.162) ; locales en tête, ordre de l'image, argument de `njSqrt` : 74 ou 367 |
| 8C0E0E2C | `try_place_opposite_side` | 87 → 87 | 0 | 20 | 10 | — | 87/862/862 | ordre (`t.x` au délai du `jsr`) ; `+=`, `a + 0x8000` sous cinq formes : 87 ; `permute.py` : 33 (écarté) |
| 8C1C47C4 | `TObjRaderCol::run_task` | 114 → 114 | 0 | 0 | 0 | — | 114/114/114 | autre (`bra` mort de l'image) ; relu |
| 8C162400 | `TODoorMachine01::render` | 173 → 173 | 0 | 13 | 0 | — | 173/128/128 | délai (`jsr ; nop` du 3e panneau) ; `o` réutilisé, tableau lu avant `lit` : 173 à 266 |
| 8C168D64 | `TPhotonLine_apply_blast_to_targets` | 332 → 332 | 0 | 30 | 0 | — | 332/958/958 | autre (tests morts) ; `j`, `p`, `k` en tête : 332 à 382 |
| 8C0D1594 | `TObjEneRe7Berura_load_assets` | 740 → 740 | 0 | 30 | 0 | — | 740/744/744 | délai (`bra ; nop` d'entrée de boucle) ; `m`, `a`, `ob`, `mp` en tête : 740 |

## Formes qui ont marché

- **8C118EF0 et 8C119140** (P8.2580). Les deux `run_task` ont deux blocs : la copie des positions (si les deux
  alphas sont nuls) et le décalage des couleurs. Chaque bloc déclarait sa paire `d`/`s`. Déclarées une fois en
  tête (`PolyVtx *d; PolyVtx *s;`), elles servent aux deux boucles : `s` prend r13 et le pas r7, comme l'image.
  `s` déclaré avant `d` : 51. Le pas en variable (`long step = -2;`) reste nécessaire : `s -= 2` donne 239 et
  202. Avant : 96 ordres des déclarations du bloc et 11 formes de la boucle, sans effet (8).
- **8C1ED880** (P8.2580). Le balayage des remontées de locales de bloc (62 formes) fait tomber l'écart à 20 si
  `c` (pointeur de chaîne) et `s` (source des cibles) sont déclarés en tête, avant `cmd`. Puis un pas de
  recherche gloutonne sur l'ordre des sept déclarations (42 essais) : `q` avant `flags` donne MATCH. Réduction
  (480 formes : 4 jeux de remontées × 120 ordres des cinq locales) : les deux remontées sont nécessaires, et
  `q` doit précéder `flags`. Même sens : `c` et `s` sont affectés avant usage dans leur bloc.

## Impasses (essais de ce lot)

- **Ordre des déclarations seul** : sans effet sur 8C04B924 (56 ordres), 8C0AF604 (24), 8C0CE0CC (120),
  8C0DF510 (20), 8C21BE48 (20), 8C087E68 (6). C'est la portée qui compte (P8.2580), pas l'ordre seul.
- **Remontée des locales de bloc** sans gain : 8C168A54, 8C1001B8, 8C1ED4DC, 8C0AF604, 8C0D1594, 8C168D64,
  8C140734, 8C129310, 8C21BE48.
- **Types des paramètres** (P8.2562) : 8C140734 (`bit`, `cls`), 8C173400 (taille et données, 25), 8C04B924
  (`g`), 8C1ED880 (`flags`, 8 types, et la commande en paramètre typé) : sans gain.
- **Lecture par la globale** (P8.2560) : 8C162400 (tableau de textures lu avant `lit`) : sans effet. Les autres
  `near` n'ont pas de copie de globale dans une locale préservée.
- **`permute.py`** (depuis la forme du fichier, sans astuce) : 8C21F124 (7 442 essais) : 6 ; 8C0AF604 : 34 en
  passant `techs` par une copie déclarée dans le cas 7 et lue dans le cas 10 (non initialisée) : écarté ;
  8C0E0E2C : 33 en lisant `t.x` avant l'appel qui l'écrit : écarté ; 8C173400 arrêté après une minute (le corps
  n'a presque rien à muter : l'écart est dans le constructeur en ligne).
- **`permute.py` depuis les formes à locales remontées** (P8.2580) : 8C168A54 (4 647 essais) : 5 ; 8C0AF604
  (4 327 essais) : 34, encore par la copie non initialisée de `techs` (écarté). Copies valides de `techs` par cas : 39.

## Points à trancher

1. **8C1ED880** : la réduction a demandé 480 formes de script (balayage complet), en plus des 128 qui ont trouvé
   la forme. Le plafond de 300 balayages est dépassé (608).
2. **P8.2580** : la portée des déclarations change l'allocation en mwshc. Piste pour les autres lots : remonter
   les locales de bloc en tête, puis chercher l'ordre (script `greedy.py` du brouillon, un déplacement par tour).
3. **`permute.py`** : ajouter une mutation « remonter une locale de bloc en tête de fonction » pour mwshc
   (aujourd'hui réservée au bloc de tête en SHC).

## Écarts aux consignes

- Aucun pragma, aucun `volatile`, aucune option ni compilateur changé, aucune structure locale, aucune écriture ni
  lecture morte ajoutée.
- 8C1ED880 : 608 balayages (plafond 300), dont 480 pour la réduction. Les autres : 238 au plus.
- Une recherche `permute.py` (8C173400) a été arrêtée après une minute.
- Un `pkill -f` trop large a coupé mon propre shell (pas d'autre processus touché : vérifié par `pgrep`).

## Contrôles

- `tools/run_proofs.sh` sur les deux fichiers modifiés : 227 fonctions identiques, 0 échec.
- `tools/match_units.py --unit TAttackTrace_Polygon` : 14/14.
- `tools/run_proofs.sh` sur les 20 fichiers du lot : 601 fonctions identiques, 0 échec.
- `tools/check_proofs_symbols.py -v` : 0 contradiction.
- Auto-contrôle (graine 2026) : 20 lignes du tableau tirées au hasard, écarts remesurés sur les fichiers finaux :
  20/20 conformes.
- Notes `// near` : une ligne « Phase 123 » ajoutée sous chacune des 22 `near` restantes.
