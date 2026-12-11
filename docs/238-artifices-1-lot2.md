# 238 — Phase 134, lot 2 (US2) : `near` du jeu avec les formes nouvelles

_Chantier de `specs/133-artifices-1/` (US2). Worktree `phase134-2`. 2026-12-11. Brouillon durable :
`pso/scratch/p134/lot2/` (notes, scripts `nr.py`, `tryv.py`, `dif.py`, lignes « Phase 134 », auto-contrôle)._

## Bilan

- **1 `near` passe** : 8C19804C (`TWindowSubCustomEquip::place_part_triplet`, 8 octets) par une affectation à une
  locale non relue dans l'expression (`(cc = c->color) & 0xFF`). C'est une écriture morte signalée, de la famille
  P8.3100 (nouveau pattern P8.3140). Aucune aide P8.3080 gardée.
- **27 `near` restent**, toutes à leur écart d'avant. Aucune famille ne rapproche une autre `near`.
- **Jeu** : +1 fonction recompilée (13 884 → 13 885 si l'agent principal intègre). Artifices : +1 écriture morte
  signalée (P8.3100 / P8.3140).
- **Variantes** : environ 220 écrites, toutes sous le plafond de 100 par fonction (au plus 22, 8C206E48).
  `permute.py` : 1 passe de 4 minutes (8C0BFBC8, 3 000 essais). Aucun balayage de script.
- **Contrôles** : `tools/run_proofs.sh` sur les 26 fichiers : 26/26, 605 fonctions identiques, aucune `@addr`
  tombée. `check_proofs_symbols.py` : 0 contradiction. 8C19804C est déjà dans `symbols/functions.csv`
  (`TWindowSubCustomEquip_place_part_triplet`).
- **Patterns de docs/45** : P8.3140 (prouvé), P8.3141 (diagnostic). Deux lignes d'index rapide.

## Méthode

Pour chaque `near`, du plus petit écart au plus grand : lecture de `mw_compare.py --diff` (script `dif.py`),
hypothèse nommée (quelle valeur est lue ou rangée à un autre moment), puis les familles qui s'appliquent :

- **P8.3080** : aide en ligne qui range le champ, le relit et le rend ;
- **P8.3100** : affectation à une locale dans la condition, l'argument ou une sous-expression ;
- **P8.3101** : locale réutilisée pour la valeur suivante ;
- **P8.3102** : copie chaînée (`x2 = champ; x = x2;`).

Mesure unique de `mw_compare.py` (script `nr.py` du lot 1 de la phase 133, qui pose une `@addr` provisoire).

## Tableau par `near`

| `near` | Fichier | Écart avant | Hypothèse | Familles essayées (variantes) | Meilleur écart | Gardé |
|---|---|---|---|---|---|---|
| 8C19547C `sub6x60_handler` | subcommand_handlers_8C1951DC | 3 | étage lu par la copie de `cmd` avant `add #20` | 3100, 3101, 3102 (11) | 3 | non |
| 8C1D5E64 `vt8C2823C4::draw` | vt8C2823C4 | 4 | `buv` en r13 (r11 dans l'image) | 3100, 3101, 3102 (6) | 4 | non |
| 8C215664 `TWindowDD_WS_Func::render` | TWindowDD | 4 | `i = 0` et 0xFF000000 permutés | 3100, 3101, 3102 (4) | 4 | non |
| 8C140734 `state_request_textures` | TObjCMLoadPlDataReq | 5 | résultat du `new` r10, liste r12 (inverse dans l'image) | 3080, 3100, 3102 (9) | 5 | non |
| 8C0CE0CC `TObjEneDubchik_load_assets` | TObjEneDubchik | 5 | `NodePointTable` en r13 (r14 dans l'image) | 3100, 3101, 3102 (5) | 5 | non |
| 8C0D46F4 `TObjEneMe3Shinowa_load_assets` | TObjEneMe3Shinowa | 6 | copie du résultat du `new` dans le délai du `bt.s` | 3100, 3101, 3102 (5) | 6 | non |
| 8C168A54 `TPhotonLine_spawn_photon_blast` | TPhotonLine | 5 | `count` en r1 et `movt` en r0 (inverse) | 3100, 3101, 3102 (11) | 5 | non |
| 8C21F124 ctor `TObjPlayerEnding` | TObjPlayerEnding | 6 | 0xB0 (`rot_y`) chargé avant les lectures de `pos` | 3080, 3100, 3102 (8) | 6 | non |
| 8C02DF90 `cmd_0E_handler` | TProtocol | 6 | `found` et drapeau de `operator==` permutés | 3100, 3102 (7) | 6 | non |
| 8C087E68 `get_internet_time_beats` | TWindowSubStatus_8C087974 | 8 | constante 60 en r4 (r3) dans le corps déplié de `frames` | 3100, 3101, 3102 (4) | 8 (5 en cassant `frames`) | non |
| **8C19804C `place_part_triplet`** | TWindowSubCustomEquip | 8 | seconde lecture de `c->color` en r3 (r0 dans l'image) | 3100 (2), 3102 (2), formes ordinaires (6) | **MATCH** | **oui** (P8.3140) |
| 8C173400 `quest_script_create` | TQuestThread | 15 | taille et données permutées (r12/r13) dans le constructeur en ligne | 3100, 3101, 3102 (10) | 15 | non |
| 8C1C47C4 `TObjRaderCol::run_task` | TObjRaderCol | 18 | flot de contrôle (deux `bra` morts) | sans objet (0) | 18 | non |
| 8C105264 `load_rel_file` | TRelFileHolder | 19 | objet et taille permutés (r13/r14) | 3080, 3100, 3102 (11) | 19 | non |
| 8C0DF510 `draw_tail` | TWindowFukidasi | 19 | `depth` lu après le rangement de `p[2].y` | 3100, 3101, 3102 (11) | 19 | non |
| 8C0BFBC8 ctor `TObjEneNanoDrago` | TObjEneNanoDrago | 27 | `k = entry_param6` lu après `entry_param7` dans l'image | 3080, 3100, 3101, 3102 (19) ; permute 4 min | 27 | non |
| 8C0E0E2C `try_place_opposite_side` | TWindowFukidasi | 35 | 0x8000 chargé tôt (forme des divisions simples) | 3100, 3101 (5) | 35 | non |
| 8C0AF604 `player_collect_technique_targets` | TTecCtrl | 39 | `techs` r11 (r14), `p` et indices | 3100, 3102 (5) | 39 | non |
| 8C129310 ctor `TContainerAncient01` | TContainerAncient01 | 41 | copie `effect_pos = pos` et `r / 2` (`y` lu avant le `fdiv`) | 3080, 3100, 3101, 3102 (20) | 41 | non |
| 8C226054 `scroll_to_current` | TWindowMessageInfomation | 43 | lignes r6/r1, ordre des lectures flottantes | 3100, 3101, 3102 (11) | 43 | non |
| 8C168D64 `TPhotonLine_apply_blast_to_targets` | TPhotonLine | 44 | drapeau mort (P8.2860) | sans objet (0) | 44 | non |
| 8C21BE48 ctor `TObjDFHorming` | TObjDFHorming | 51 | registres des quatre copies, pointeur `c` | 3100, 3101, 3102 (5) | 51 | non |
| 8C162400 `TODoorMachine01::render` | TODoorMachine01 | 52 | adresse du tableau chargée avant l'indice | 3100, 3101, 3102 (10) | 52 | non |
| 8C121E6C `fog_entry_animate` | TFogCtrl | 58 | `n` et `hi` permutés | 3100, 3101, 3102 (4) | 58 | non |
| 8C05F2A0 `TObjEneRe2Flower_EffSmoke::run_task` | TObjEneRe2Flower_EffSmoke | 64 | copies `dirs` / `ages`, `puff_count` relu | 3100, 3101, 3102 (6) | 64 | non |
| 8C206E48 `word_filter_apply` | gap_8C206CE0 | 114 | l'image relit `banned_word_mask[i]` | 3080, 3100, 3101, 3102 (22) | 114 | non |
| 8C196CA4 `draw_polygon_8C196CA4` | TObjCMSprCharSelBG | 505 | pile, littéraux, r11/r12 de la boucle des textes | 3100, 3101, 3102 (4) | 505 | non |
| 8C0D1594 `TObjEneRe7Berura_load_assets` | TObjEneRe7Berura | 740 (2 réels) | délai du `bra` d'entrée de boucle | sans objet (0) | 740 | non |

Le détail des variantes et de leurs mesures est dans la ligne « Phase 134 » de chaque bloc `near`.

## Le gain : 8C19804C

- **Écart** : `q->tint = c->color;` puis `a = (unsigned char)(long)((float)(unsigned long)((unsigned char)(c->color &
  0xFF) * (p->color & 0xFF)) * 0.003921569f);`. L'image relit `c->color` dans r0 et `p->color` dans r3. mwshc fait
  l'inverse (8 octets, environ 80 formes depuis la phase 105).
- **Forme** : `unsigned long cc;` puis `((cc = c->color) & 0xFF)`. `cc` n'est pas relue : commentaire « affectation
  dans l'expression, variable non relue (P8.3100, P8.3140) ».
- **Contre-essais** : même affectation sur `p->color` : 8 ; `cc` locale ordinaire ou copies chaînées : 8 ; `cc` relue
  ensuite : 57 ; `(q->tint = c->color) & 0xFF` : 93 ; `unsigned char ca = c->color;` : 91.
- **Réduction** : un seul changement (la déclaration et l'affectation). Aucune forme sans écriture morte trouvée.

## Cas demandés

- **8C0BFBC8** (`TObjEneNanoDrago`, 27). L'ordre naturel (`entry_param7 = rec->param7;` puis `k = entry_param6;`)
  donne 38. Dans l'image, `this` est relu dans r9 et sert à lire `k` puis à ranger `model` ; mwshc prend r7 et garde
  0x384 moins longtemps. Copies chaînées de `k`, de `param7`, de `rec` ou du modèle : 27 à 586. `k` dans l'indice,
  `param7` dans l'expression de `k` : 38. `k` réutilisé pour `param7` : 592. Aides `set_p6`, `set_p7`, `set_model`
  (P8.3080) : 569 à 586 ; `get_p6()` : 38. Sans `k` : 675. `permute.py` depuis l'ordre naturel (3 000 essais) :
  27, en retrouvant la forme du fichier (`k` lu avant `entry_param7`). Reste `near`.
- **8C129310** (`TContainerAncient01`, 41, P8.3060). Le bloc modèle est déjà celui de l'image dans la forme du
  fichier. Il ne reste que la fin : l'image copie `pos` par r4/r3 sans y remonter `mova` ni le littéral des sphères,
  puis lit `effect_pos.y` avant le `fdiv`. Aides `set_model`, `set_texlist` : 219 à 229. `o` dans l'affectation du
  modèle : 42. Copie par aide (`set_effect`) : 41 ; `lift(r)` : 51. `r` ou `y` dans l'expression : 50, 51.
  Chaînes (`o`, `m`, `pos`, `y`) : 41 à 196. `(effect_pos = pos).y +=` : 60. Reste `near` (P8.3060 tient).

## Impasses

- **Familles sans objet** : 8C1C47C4 (deux `bra` morts), 8C0D1594 (délai d'un `bra` vide), 8C168D64 (drapeau mort,
  P8.2860). Aucune valeur n'y est lue ou rangée à un autre moment.
- **Affectation morte isolée** : `lh = h2 = lines[prev]->h;` (instruction à part) est retirée par mwshc et ne change
  rien. P8.3100 n'agit que dans une condition, un argument ou une sous-expression.
- **Aides P8.3080 hors des constructeurs d'ennemis** : elles déplacent beaucoup de code (219 à 586 octets sur
  8C129310 et 8C0BFBC8, 336 dans le constructeur en ligne de 8C140734). Elles ne servent qu'à la place d'une
  lecture morte réelle.
- **8C206E48** : l'image relit l'adresse et l'octet de `banned_word_mask[i]` après le test de `out`. Aides de lecture
  ou d'écriture, pointeurs sur `buf`, `out` ou le masque, affectations à une locale : mwshc réutilise toujours la
  première lecture (114).

## Points à trancher

- **8C19804C** : l'écriture morte signalée (P8.3100) est-elle admise comme pour 8C17BAE0, 8C0105B4 et 8C193D60 ?
  Je l'ai gardée en `@addr` avec son commentaire. Sans elle : 8.
- L'ancien en-tête de la `near` est gardé comme « ancienne near 8C19804C » pour l'historique ; à retirer si la
  convention préfère un bloc court.

## Plafonds

- Variantes écrites : au plus 22 par fonction (plafond 100). `permute.py` : 4 minutes sur 8C0BFBC8 (plafond 30).
  Aucun dépassement.

## Fichiers modifiés

- `tests/mwshc/units/` : les 26 fichiers du lot (ligne « Phase 134 » dans chaque bloc `near` ;
  `TWindowSubCustomEquip.cpp` : preuve de 8C19804C).
- `docs/45-codegen-patterns.md` : P8.3140, P8.3141 et deux lignes d'index rapide.
- `docs/238-artifices-1-lot2.md` (ce document).

## Auto-contrôle

20 `near` tirées au hasard (graine 2026, `random.sample` sur les 28 adresses du tableau), remesurées par
`mw_compare.py` après toutes les modifications, avec la présence de la ligne « Phase 134 » ou de l'`@addr` :
**20/20 conformes** (écart du tableau égal à la mesure, bloc à jour). Liste dans
`pso/scratch/p134/lot2/autocontrole.txt`.
