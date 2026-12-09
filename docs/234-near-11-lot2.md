# 234 — Lot 2 (phase 130) : `near` du jeu à écart moyen, suite

_Chantier de `specs/129-near-11/`, US1, lot 2. Worktree `phase130-2` (base 739fdb25). 13 fichiers, 20 `near`.
2026-12-09._

## Bilan

- **Aucune fonction gagnée.** Aucun écart ne baisse avec une forme admissible. Toutes les `near` gardent leur
  mesure de la phase 129 ; chaque bloc `near` porte une ligne « Phase 130 ».
- **Constructeurs de `TObjPlayerBase`** (8C01E920, 8C01EF50, 8C01F4F0), attaqués cette fois par la disposition des
  membres (63 formes). Cause trouvée en partie (P8.2920) : `warp.delay` est le premier champ de `PcWarp` ; pour ce
  champ seul, mwshc relit `this` avant le littéral de décalage. Avec `PcZero3 from` en tête de `PcWarp` (`delay` au
  décalage 0xC, mêmes adresses, même ordre des rangements), toute la suite (`scale`, `npc`, appel de `PcSpawnList`)
  devient identique à l'image, mais le bloc `z`, `y`, `x`, `angle_y` change de registres : 34 octets au lieu de 28.
  Aucune disposition ne garde les deux moitiés. Forme non gardée.
- **8C0258B0** : la coupure de `frame` en deux registres (fr3 puis fr15) se lève (P8.2921) en écrivant
  `float ft = f - t0; float r = ft * v;` dans `lerp4` : `frame` reste en fr15 et le `fmul` range dans `f - t0`, comme
  l'image. Mais la différence `v` passe après la conversion de `t0` : 72 octets au lieu de 32. Non gardé.
- **8C05F2A0** : `*dir(i) = *dir(puff_count); *age_at(i) = *age_at(puff_count);` redonne l'ordre de l'image (copie de
  `dirs` puis de `ages`, `puff_count` relu avant chaque copie), mais les registres de toute la boucle changent : 95
  au lieu de 64. Non gardé.
- **8C162400** : `permute.py` (avec et sans `--types`) trouve 35 octets (52 avant) en passant `lit` en `unsigned
  short` ou `unsigned char`. Le diff montre six `extu.w`/`extu.b` absents de l'image : forme fausse, rejetée
  (P8.2922).
- **8C026984** : aide `sub6x70_items_init` dupliquée en brouillon (8C023F3C gardée identique à chaque essai) :
  13 formes de la boucle et du compte : 198 ou plus.
- **Patterns** : P8.2920, P8.2921, P8.2922 (observés). Plage P8.2920 à P8.2939.
- **Preuves** : `tools/run_proofs.sh` sur les 13 fichiers : voir « Contrôles ».

## Méthode

- Scripts dans `../scratch/p130/lot2/` (hors dépôt) : `meas.py` (mesure d'une
  `near`, corrigé pour les chemins relatifs), `real.py` (diff filtré), `sweep.py` (balayage de remplacements
  décrits dans un fichier `v_*.py`, écarts de plusieurs adresses à la fois), `mk.py` (écrit une variante),
  `queue.sh` (file de `permute.py`), `addline.py` (ligne « Phase 130 » dans un bloc `near`).
- Pour chaque fonction : lecture de l'écart filtré, une hypothèse, un balayage court, puis `permute.py` (`--jobs 2`,
  8 à 15 min) depuis une forme différente du fichier ou avec `--types` (non essayé en phase 129 sur ces fonctions).
- La machine était très chargée (charge 25 à 38 sur 16 cœurs, autres agents) : les recherches font 3 000 à 4 000
  essais en 8 minutes.

## Tableau

| Adresse | Fonction | Avant | Après | Variantes | Point de départ de `permute.py` (durée, graine) : résultat | Cause restante |
|---|---|---:|---:|---:|---|---|
| 8C01E920 | ctor `TObjPlayerBase` (id, type, data) | 28 | 28 | 63 (communes aux trois) | — (le corps ne porte pas l'écart) | `this` de `warp.delay` relu avant le littéral (P8.2920) |
| 8C01EF50 | ctor `TObjPlayerBase` (données 6x70) | 28 | 28 | (idem) | — | idem |
| 8C01F4F0 | ctor `TObjPlayerBase` (VisualConfig) | 28 | 28 | (idem) | — | idem |
| 8C026984 | `player_data_6x70_init` | 198 | 198 | 13 | boucle de l'aide écrite sur place, 268 (5 min, 3003) : 249 | délai du `bra` d'entrée rempli (P8.2086) |
| 8C0258B0 | `player_motion_root_step_velocity` | 32 | 32 | ~200 (script) | forme `ft` de `lerp4`, 72 (8 min, 3201, 1 629 essais) : 72 ; fichier `--types` (8 min, 319) : 32 | destination du `fmul` et `frame` coupé (P8.2921) |
| 8C162400 | `TODoorMachine01::render` | 52 | 52 | 34 | fichier `--types` (8 min, 311) : 35 ; `s` lu après `lit3` (8 min, 3202) : 35 ; les deux par `unsigned` (rejeté) | troisième panneau : tableau chargé avant le `subc` |
| 8C21BE48 | ctor `TObjDFHorming` | 51 | 51 | 0 (relu) | fichier `--types` (8 min, 312) : 51 | registres des quatre copies |
| 8C05F2A0 | `TObjEneRe2Flower_EffSmoke::run_task` | 64 | 64 | 17 | copies `dirs` puis `ages` sans `k`, 95 (4 + 8 min, 3004 et 3205) : 95 | registres des bases 0xB28/0x8D0, ordre des copies |
| 8C1B4E78 | `TBoss4Type1::add_radar_markers` | 46 | 46 | 0 (relu) | fichier `--types` (8 min, 313) : 46 | `&pos` du troisième marqueur en r11 |
| 8C226054 | `TWindowMessageLog::scroll_to_current` | 43 | 43 | 8 | fichier `--types` (8 min, 314) : 43 | ordre des soustractions et du réservoir |
| 8C129310 | ctor `TContainerAncient01` | 41 | 41 | 0 (relu) | fichier `--types` (8 min, 315) : 41 | copie de `pos` mêlée aux constantes |
| 8C0AF604 | `player_collect_technique_targets` | 39 | 39 | 4 | fichier `--types` (8 min, 316) : 39 | `p`, `techs`, `i` permutés |
| 8C09C04C | `chara_proportion_blend_vertices` | 35 | 35 | 0 | fichier `--types` (8 min, 317) : 35 | `d` et `s1` permutés |
| 8C1001B8 | `slime_anim_set` | 35 | 35 | 0 | fichier `--types` (8 min, 318) : 35 | adresse du modèle en r1 |
| 8C173400 | `quest_script_create` | 15 | 15 | 7 | fichier et `char *d` : 0 essai (rien à muter) ; locales par cas, 487 (8 min, 3203) : 120 ; `n` par cas, 116 (6 min, 3204) : 116 | `data` et `size` permutés (r12/r13) |
| 8C043774 | ctor `TObjAction` | 14 | 14 | 7 | fichier `--types` (8 min, 3111) : 14 | littéral 0x2C0 en tête (P8.2720) |
| 8C105264 | `load_rel_file` | 19 | 19 | 1 | sortie anticipée, 129 (9 min, 3001) : 129 | taille et objet permutés (r13/r14) |
| 8C0475C4 | `TObjAction::reset_all_status` | 4 | 4 | 6 | — | `mov.l 0x2EC` et `mov r4,r1` inversés (P8.2680) |

## Par fonction

### Constructeurs de `TObjPlayerBase` (28 chacun)

- **Écart lu** : après le rangement de `warp.angle_y`, l'image charge `0x5D8` puis relit `this` ; mwshc relit `this`
  d'abord. Tout le reste (`scale`, `npc`, arguments de `PcSpawnList`) en découle : `r0` pris par l'adresse de
  `scale.x` ici, gardé pour `0x5F8` dans l'image, puis r8 utilisé.
- **Formes d'écriture** (sans effet, 28) : `delay = angle_y = 0` (390, ordre changé), stores séparés (44),
  pointeur sur `delay`, `this->`, aides `clear()`, `set()`, `clear_target()`, listes d'initialisation, constructeurs
  à argument (`scale(1.0f)`, `npc(0xFFFF)`, `scale(1,1,1)`), `PcLeader`, `PcF1` (557), `float one`, tableau `v[3]`.
- **Dispositions** : `PcZero3 from` en tête de `PcWarp` (et `warp_from` retiré) : 34 ; `PcWarp : PcZero3` : 34 ;
  `PcWarp() : from()` : 34 ; corps variés avec `from` en tête : 34 à 36 ; `PcWPos` en membre : 102 à 131 ;
  deux niveaux (`PcWarpAll`, `PcWarp2`) : 98 ; `PcWarp : PcInvincible` : 82 à 94 ; `PcFlags delay` : 128 à 891.
  Avec `from` en tête, le relu de `this` vient après un littéral et la suite devient identique : la place de
  `delay` dans sa structure en ligne est la cause (P8.2920). Le bloc `z`, `y`, `x`, `angle_y` change alors de
  registres. Brouillon : `player_ctor_from_in.cpp`.

### 8C0258B0 (32)

- `lerp4` avec `float ft = f - t0; float r = ft * v;` : `frame` en fr15 de bout en bout, `fmul` dans `ft` : les deux
  causes notées depuis la phase 104 tombent, mais `v` est calculée après `t0` (l'image charge ses opérandes avant
  la conversion de `t0`) : 72. Balayages : 120 ordres de paramètres (seul le premier compte : `d` en tête 72), 6
  ordres de locales écrites sur place (188, tous égaux), corps à copies (`w = v`, 143), `b - a` dans l'aide (104).
  `permute.py` depuis cette forme : 72.

### 8C162400 (52)

- `permute.py --types` : 35 par `unsigned short lit`, `s` déclaré à part et l'ordre de la phase 128 au quatrième
  panneau. Réduction (16 combinaisons) : il faut les trois ; mais le type ajoute six `extu.w` (`extu.b` avec
  `unsigned char`) que l'image n'a pas. `int`, `long`, `unsigned long` : 173. Rejeté (P8.2922). La recherche
  depuis `s` lu après `lit3` retrouve le même type.

### 8C05F2A0 (64)

- L'image copie `dirs` puis `ages` et relit `puff_count` avant chaque copie. `*dir(i) = *dir(puff_count);
  *age_at(i) = *age_at(puff_count);` reproduit cela (95) ; tableaux directs, alias, `k` partiel : 95 à 432.

### 8C026984 (198)

- Aide `sub6x70_items_init2` (copie de l'aide, appelée par cette seule fonction ; 8C023F3C reste identique à chaque
  mesure). Formes : même aide 198, référence 198, indexation `b->e[i]` 393, tableau `a` 126 (autre code), compte
  après la boucle 279, `long i` dans le `for` 198, `while` 198, `do` 184, compte rangé par l'appelant 198, pointeur
  sur le compte 198, aide sur le tableau 264. Le délai du `bra` reste rempli par `mov r0,r13`.

### 8C173400 (15)

- `permute.py` ne mute rien dans ce corps (que des `return new`). Formes à locales par cas : `d` et `n` 487,
  `n` puis `d` 495, `d` seul 141, `n` seul 116, `TObject *t` 495. Recherches depuis 487 et 116 : 120 et 116.

### Autres

- 8C105264 : départ par sortie anticipée (129) sans issue. 8C043774 : 7 formes de la boucle de `status`
  (pointeur 552, élément 550, ordre 25, `j < 5` 15, `this->` 14). 8C0475C4 : 6 formes de `status[4]` (4 à 104).
  8C0AF604 : déclarations (39 à 50). 8C226054 : 8 formes (43 à 74). Les autres : `--types` seulement.

## Formes acceptées et leur sens

- Aucune forme acceptée cette phase. Les fichiers ne changent que par les lignes de commentaire « Phase 130 ».

## Impasses

- **Constructeurs de `TObjPlayerBase`** : P8.2920. 63 formes ; toutes les formes d'écriture des membres (chaînes,
  aides, listes d'initialisation, constructeurs à argument, pointeurs, `this->`) donnent 28 ; seules les
  dispositions changent le code, et aucune ne donne mieux que 28.
- **Délai du `bra` d'entrée vide** (8C026984, P8.2086) : la copie `mov r0,r13` du décalage 0x13C reste dans le délai.
- **Registres permutés** (8C105264, 8C173400, 8C09C04C, 8C0AF604, 8C1001B8, 8C1B4E78, 8C129310, 8C21BE48,
  8C226054) : `permute.py --types` et les formes nouvelles reviennent à l'écart du fichier ou au-dessus.
- **8C173400** : `permute.py` ne trouve rien à muter dans le corps (« mutations épuisées » après 0 essai, depuis le
  fichier et depuis la forme `char *d` partagée). Seules des formes à locales par cas lui donnent prise (116 à 495).
- **8C043774, 8C0475C4** : P8.2720 et P8.2680 tiennent (14 formes de la boucle de `status` et de `status[4]`).
- **Formes rejetées** : `unsigned short lit` / `unsigned char lit` (8C162400, 35, `extu` en trop) ;
  `ly + (lh - cy)` (8C226054, 40, autre arrondi flottant) ; `PcZero3 from` dans `PcWarp` (34, plus haut que 28).

## Dépassements

- **8C0258B0** : environ 200 variantes par script (balayages : 9, 48, 11, 8, 120, 6, 5) ; sous le plafond de 300 par
  balayage, mais au-dessus de 100 variantes au total pour la fonction. `permute.py` 16 min.
- **Constructeurs** : 63 formes communes aux trois (sous 100). 8C162400 : 34 réductions ; `permute.py` 16 min.
- **8C05F2A0** : `permute.py` 12 min. 8C173400 : 14 min. 8C105264 : 9 min. Les autres : 8 min.
- Aucune recherche au-delà de 30 minutes par fonction.

## Patterns versés

- P8.2920 : premier champ d'un membre construit en ligne : `this` relu avant le littéral (constructeurs de
  `TObjPlayerBase`).
- P8.2921 : interpolation en ligne : `f - t0` passé en argument devient la destination du `fmul` (8C0258B0).
- P8.2922 : écart en baisse par un type plus étroit : lire les extensions avant de garder (8C162400).

## Contrôles

- `tools/run_proofs.sh` sur les 13 fichiers touchés : 13/13 conformes, 0 échec, 0 erreur (628 fonctions identiques).
- Mesures finales : inchangées (8C162400 52 et 8C01E920 28 remesurés après les commentaires).
- Aucun début de fonction nouveau ; `symbols/` non touché.
- Brouillon durable : `../scratch/p130/lot2/` (scripts, `v_*.py`, formes de
  départ, copie de ce document).

### Auto-contrôle (20 éléments, graine 2026)

Tirage `random.Random(2026).sample` sur les 18 fonctions et les 3 patterns ; chaque fonction remesurée
(`mw_compare.py`) et sa ligne « Phase 130 » cherchée ; chaque pattern cherché dans docs/45.

| # | Élément | Attendu | Mesuré | Ligne Phase 130 |
|---|---|---|---|---|
| 1 | 8C105264 | 19 | 19 | oui |
| 2 | 8C21BE48 | 51 | 51 | oui |
| 3 | 8C09C04C | 35 | 35 | oui |
| 4 | P8.2920 | index et section | 2 occurrences | — |
| 5 | P8.2922 | index et section | 2 occurrences | — |
| 6 | 8C0258B0 | 32 | 32 | oui |
| 7 | 8C129310 | 41 | 41 | oui |
| 8 | 8C162400 | 52 | 52 | oui |
| 9 | 8C226054 | 43 | 43 | oui |
| 10 | 8C026984 | 198 | 198 | oui |
| 11 | 8C01F4F0 | 28 | 28 | oui |
| 12 | 8C1B4E78 | 46 | 46 | oui |
| 13 | 8C05F2A0 | 64 | 64 | oui |
| 14 | 8C0AF604 | 39 | 39 | oui |
| 15 | P8.2921 | index et section | 2 occurrences | — |
| 16 | 8C01E920 | 28 | 28 | oui |
| 17 | 8C1001B8 | 35 | 35 | oui |
| 18 | 8C043774 | 14 | 14 | oui |
| 19 | 8C173400 | 15 | 15 | oui |
| 20 | 8C0475C4 | 4 | 4 | oui |

20/20 conformes.
