# 228 — Lot 3 (phase 124) : 25 `near` du jeu (mwshc), quatrième passage

_Chantier de `specs/123-near-5/`. Sous-agent mwshc du lot 3, worktree `phase124-3` (base 060a5e56). 18 fichiers,
25 `near`. 2026-12-06._

## Bilan

- **Aucune fonction gagnée.** Les 25 `near` restent `near`.
- **Une `near` baisse** : 8C196CA4 `TObjCMSprCharSelBG_draw_polygon_8C196CA4`, 1 058 → **535** octets, et la
  taille devient exacte (1 612 octets). Forme : `Vec2f sz2;` déclaré dans le bloc `if (o->fade_y > 0.2f)` qui
  seul l'utilise (descente de portée, l'inverse de P8.2580). Gardée dans le fichier ; les 29 `@addr` du fichier
  restent justes.
- **Piste nouvelle : descendre les déclarations** (script `lower.py`) : une déclaration de tête descend dans le
  plus petit bloc qui contient tous ses usages, une à la fois puis toutes. Sur les 25 `near` : 7 fonctions
  ont une déclaration à descendre (29 formes) ; seule 8C196CA4 baisse. Pattern **P8.2660** (observé).
- **Niveaux** `-O3` et `-O2` remesurés sur les 25 (sur une copie, la `near` seule en `@addr`) : aucune baisse. `-O3` égal
  partout sauf 8C124EC4 (20), 8C0DF510 (50) et 8C1001B8 (78) ; `-O2` bien pire (égal pour 8C10ECC4, 8C0E0E2C,
  8C1C47C4). Pas de changement d'`@flags`.
- **Remontée P8.2580** : déjà balayée par les lots 4 et 5 de la phase 123 sur toutes ces `near` (sans gain) ;
  ici `permute.py` part des formes remontées (non fait jusque-là, sauf 8C168A54 et 8C0AF604).
- **`permute.py`** : 12 recherches (127 minutes, deux au plus en parallèle), dont 8 depuis des formes nouvelles
  (locales remontées, blocs symétriques, forme à 535 de 8C196CA4). Aucune correspondance. Cinq « baisses »
  changent le sens ou la taille et sont écartées : 8C196CA4 (252), 8C121E6C (198), 8C026984 (65, taille fausse),
  8C09C04C (4), 8C0DF510 (16).

## Tableau

Écart en octets (`tools/mw_compare.py`, relogements masqués), mesuré sur une copie avec la seule `near` en
`@addr`. « Var. » : formes écrites une à une. « Bal. » : formes produites par script (niveaux `-O3`/`-O2`,
descentes de `lower.py`, glouton), comptées à part. « Perm. » : minutes de `permute.py` (`--jobs 2 --iters
1000000 --max-minutes 10 --seed 1243`). « Saine » : « déjà » si le fichier n'a pas d'astuce ; « non » si
l'astuce reste (lecture morte, structure à un champ). « Rem. » : remontée P8.2580 (« 123 » : faite en phase
123 ; « perm » : `permute.py` lancé depuis la forme remontée). « Niv. » : `-O3` / `-O2`.

| Adresse | Nom | Écart avant → après | Var. | Bal. | Perm. | Saine | Rem. | Niv. `-O3`/`-O2` | Forme qui a marché, ou cause de l'impasse |
|---|---|---|---:|---:|---:|---|---|---|---|
| 8C19547C | `sub6x60_handler` | 3 → 3 | 0 | 2 | 10 | déjà | 123 | 3 / 141 | ordre (étage lu par la copie de `cmd` avant `add #20`) ; `permute.py` 7 895 essais : 3 |
| 8C124EC4 | ctor `TObjEneBalClawBody` | 4 → 4 | 0 | 2 | 0 | non (P8.2307) | — (pas de locale) | 20 / 540 | ordre (lecture de `hp` et littéral 0x324) ; 4 recherches `permute.py` de 10 min avant (rien de neuf à muter) |
| 8C1D5E64 | `vt8C2823C4::draw` | 4 → 4 | 10 | 5 | 17 | déjà | 123, perm | 4 / 480 | registres (`buv` r13 contre r11) ; formes remontée et à blocs symétriques : 4 (5 890 et 8 651 essais) |
| 8C168A54 | `TPhotonLine_spawn_photon_blast` | 5 → 5 | 4 | 2 | 0 | déjà | 123, perm (123) | 5 / 690 | registres (r0/r1 de `first` et `n`) ; `idx`/`n` en blocs : 5 à 34 |
| 8C10ECC4 | `npc_ctrl_update_low_hp_flags` | 6 → 6 | 7 | 2 | 0 | déjà | 123 | 6 / 6 | registres (fr1/fr2, P8.2424) ; blocs, `hp` réutilisé, `tp = tp / mx`, pointeur `pl` : 6 |
| 8C10DB58 | `TNpcPlayer_choose_attack` | 6 → 6 | 2 | 5 | 10 | non (P8.2340) | 123, perm | 6 / 390 | registres (fr1/fr2, P8.2424) ; forme saine remontée : 10 ; `permute.py` depuis elle (5 085 essais) : 10 |
| 8C0CC604 | `boss1_mound_mesh_build` | 6 → 6 | 8 | 2 | 10 | déjà | 123, perm | 6 / 933 | registres (`w`/`nv` r8/r11) ; dernier bloc remonté ou redécoupé : 6 ou 12 ; `permute.py` (7 085 essais) : 6 |
| 8C0D46F4 | `TObjEneMe3Shinowa_load_assets` | 6 → 6 | 3 | 2 | 0 | déjà | 123 | 6 / 928 | délai (`mov r0,r13` avant `tst`, P8.1745) ; `zero`/`off` et `mo` déplacés : 6 |
| 8C19804C | `TWindowSubCustomEquip::place_part_triplet` | 8 → 8 | 1 | 2 | 10 | déjà | 123, perm | 8 / 257 | registres (`c->color` r3 contre r0) ; `permute.py` depuis `p`, `q`, `a` en tête (7 493 essais) : 8 |
| 8C173400 | `quest_script_create` | 15 → 15 | 0 | 2 | 0 | déjà | — (pas de locale) | 15 / 524 | registres (données/taille du constructeur en ligne) ; non repris |
| 8C0DF510 | `TWindowFukidasi::draw_tail` | 19 → 19 | 14 | 2 | 10 | non (`depth` lu tôt) | 123 | 50 / 50 | ordre ; déclarations avant le `return`, flottants en tête, blocs : 19 ; `permute.py` : 16 en échangeant deux facteurs flottants (arrondi changé, écarté) |
| 8C01E920, 8C01EF50, 8C01F4F0 | ctors `TObjPlayerBase` | 28 → 28 | 0 | 2 | 0 | déjà | — | 1 027 / — | ordre (rangements de +0x5D8 à +0x5F8) ; remesuré (étiquettes `__ct__14TObjPlayerBase…`) |
| 8C0258B0 | `player_motion_root_step_velocity` | 32 → 32 | 0 | 2 | 10 | déjà | 123 | 32 / 245 | registres (destination du `fmul`) ; `permute.py` (3 215 essais) : 32 |
| 8C09C04C | `chara_proportion_blend_vertices` | 35 → 35 | 4 | 7 | 10 | déjà | 123, perm | 35 / 605 | registres (`d`/`s1` r12/r9 échangés) ; descentes `cnt` (53), `rem`, `j`, `kind` : 35 ; compteur de la boucle vide en bloc : 35 ; `permute.py` depuis `x2`, `x3` en tête (7 540 essais) : 4 en rendant la boucle vide infinie (sens changé, écarté, comme en phases 121 et 122) |
| 8C1001B8 | `slime_anim_set` | 35 → 35 | 1 | 2 | 10 | non (P8.2240) | 123, perm | 78 / 469 | ordre (P8.2540) ; `permute.py` depuis toutes les locales de bloc en tête (8 329 essais) : 35 |
| 8C0AF604 | `player_collect_technique_targets` | 39 → 39 | 5 | 2 | 0 | déjà | 123, perm (123) | 39 / 811 | registres ; `i`, `j` descendus (cas, `if (f)`, `techs`) : 39 à 96 |
| 8C0E0E2C | `TWindowFukidasi::try_place_opposite_side` | 87 → 87 | 4 | 2 | 0 | déjà | — | 87 / 87 | ordre (`t.x` au délai du `jsr`) ; `r`, `dx`, `dy`, `a` en tête : 87 |
| 8C1C47C4 | `TObjRaderCol::run_task` | 114 → 114 | 20 | 3 | 0 | déjà | — | 114 / 114 | autre (`bra ; nop` mort de l'image) ; `case 1: break;` : 4 octets mais `cmp/eq #1` (connu) ; `while` : 107 |
| 8C026984 | `player_data_6x70_init` | 194 → 194 | 5 | 2 | 10 | déjà | perm | 194 / 311 | délai (`bra ; nop` de la boucle de l'aide) ; `e` de l'aide en tête : 194 ; `permute.py` (3 390 essais) : 65 en avançant `f_0004` avant l'aide, mais 384 octets contre 380 (écarté) |
| 8C121E6C | `fog_entry_animate` | 286 → 286 | 3 | 5 | 10 | déjà | 123 | 286 / 1 749 | registres flottants ; descentes `hi2`, `from2` : 343 à 352 ; `permute.py` (7 542 essais) : 198, mais `step` lu avant d'être affecté, `(char)0x100` et taille fausse (1 686 contre 1 682) : écarté |
| 8C168D64 | `TPhotonLine_apply_blast_to_targets` | 332 → 332 | 0 | 5 | 0 | non (aide `photon_debug`) | 123 | 332 / 1 153 | autre (tests morts `mov #0,r0 ; tst r0,r0`) ; descente de `info` : 332 |
| 8C0D1594 | `TObjEneRe7Berura_load_assets` | 740 → 740 | 0 | 2 | 0 | déjà | 123 | 740 / 931 | délai (`bra ; nop` d'entrée de boucle) |
| 8C196CA4 | `TObjCMSprCharSelBG_draw_polygon_8C196CA4` | 1 058 → **535** | 39 | 32 | 10 | déjà | 123 | 1 058 / 1 096 | **baisse** : `sz2` dans son bloc, taille exacte (P8.2660) ; reste la pile (+0 pour `sz2`) ; `permute.py` (6 767 essais) : 252 en écrivant `pos2.x = a + e` avant l'appel 83 (sens changé, écarté) ; réduit au valide : 532 |
| **Total** | 25 `near` | **0 gagnée, 1 en baisse** | **130** | | **127** | | | | |

## Ce qui a marché (partiellement) : 8C196CA4 (P8.2660)

- Le fichier avait la pile exacte (structures `Vec2f` en tête, l'ordre inverse des déclarations donne la pile
  de bas en haut), mais 4 octets de trop : au rangement de `s3.x` (+0), mwshc écrit `mov #0,r2 ; add r15,r2 ;
  fmov fr5,@r2`, l'image `mov #0,r0 ; fmov fr5,@(r0,r15)` (et l'alignement suit).
- `sz2` déclaré dans son bloc : 1 612 octets, 535 octets d'écart. Mais une locale de bloc prend le bas de la
  pile (+0) : les autres structures montent de 8 (`s1` +16 au lieu de +8, etc.). Ce n'est donc pas encore la
  forme de l'image.
- Glouton sur les descentes (19 formes) : `sz2` seul est le meilleur ; `sz` 660, `pos2` 563, les autres
  1 058 à 1 076. `s3` et `sz2` dans le même bloc : 1 069 (`s3` déclaré après) ou 535 (`s3` avant, `sz2` en bas).
  Descendre aussi `d`, `p`, `sz3`, `s4` dans le bloc `fade_y > 0.4f` : 1 076.
- `s3` : rangements séparés (`s3.y` puis `s3.x`, ou l'inverse), `s3.y = s3.x`, copie de l'un dans l'autre,
  pointeur, aide en ligne `cm_sprite1` (quatre corps) : 1 058 à 1 063. L'image place `mov r15,r5` entre les deux
  rangements ; mwshc calcule les deux adresses avant.

## Impasses de ce lot (essais nouveaux)

- **8C1D5E64** : bloc symétrique pour `x`, `y`, `z`, `y2` (comme le second), `uv` et `buv` dans leurs blocs : 4 ;
  une `QuadTex q` par bloc : 348 ; compteur par bloc : 351. Dans l'image, `buv` reprend r11 (le `&icon_uv[1]`
  sorti de la première boucle) ; ici r13 (le compteur de la première boucle).
- **8C10ECC4** : `tp`/`mx` dans un bloc, l'un dans l'autre, `hp` réutilisé (avec ou sans bloc) : 6.
- **8C0CC604** : déclarations du dernier bloc (`w`, `nv`, `h`, `s`) remontées en tête, descendues dans un
  sous-bloc des deux dernières boucles, ou déclarées à l'affectation : 6 ou 12.
- **8C0DF510** : déclarations des structures avant le `if (...) return;`, flottants déclarés en tête (avec ou
  sans la lecture de `depth` déplacée) : 19 ou 143.
- **8C168A54** : `idx` et `n` dans un bloc, imbriqués dans les deux sens, `first` à part : 5, 31 ou 34.
- **8C1C47C4** : `if`/`else` avec `break` ou `return`, `for (;;)` avec `break`, `while (!caché)`, `switch` avec
  `default` avant ou après : 114 à 118 ; `while` : 107 (taille exacte, test en tête). Le `bra ; nop` mort de
  l'image reste absent.
- **8C0E0E2C** : `r`, `dx`, `dy`, `a` déclarés en tête (deux places) : 87.
- **8C0AF604** : `i`, `j` descendus dans les cas 7 et 10 à 16 (96), à trois autres places (39 ou 90).
- **Descentes de `lower.py`** sans gain : 8C09C04C (`cnt` 53, `rem`, `j`, `kind`, toutes : 35), 8C10DB58
  (`kind`, `near_` : 6), 8C121E6C (343 à 352), 8C168D64 (`info` : 332 ; `e` ne compile pas), 8C1C47C4 (`p` :
  114), 8C1D5E64 (4).

## Points à trancher

1. **8C196CA4** : forme gardée dans le fichier (535 octets, taille exacte) alors que la pile s'écarte de l'image
   (+0 pour `sz2`). Le compte d'octets baisse surtout parce que la taille est juste (moins de décalage). À
   garder ou non comme meilleure `near`.
2. **P8.2660** : la place en pile d'une locale de bloc (bas de la pile) est une règle utile pour les autres lots
   (structures locales, écarts de taille de 2 ou 4 octets).

## Écarts aux consignes

- Aucun pragma, aucun `volatile`, aucune structure à un champ ni écriture morte ajoutée ; aucun `@flags` ni
  compilateur changé.
- Essais sur des copies au brouillon. Dans les fichiers : la forme de 8C196CA4 et une ligne « Phase 124 » sous
  chaque `near`.
- `permute.py` : 8C1D5E64 a reçu 17 minutes (plafond 10) : la seconde recherche, partie d'une autre forme, a été
  arrêtée à 7 minutes quand je m'en suis aperçu. Les autres : 10 minutes au plus.
- Balayages de script : 32 au plus par fonction (8C196CA4), sous le plafond de 300. Variantes écrites : 39 au
  plus (8C196CA4), sous le plafond de 100.
- Pas d'auto-contrôle à 20 éléments : aucun nom ni symbole produit ; les mesures viennent des journaux du
  brouillon (`/tmp/essai/p124/scratch-3/`).

## Contrôles

- `tools/run_proofs.sh` sur les 18 fichiers : 18 attendus, 0 échec, 784 fonctions justes (784 à la base).
- `tools/check_proofs_symbols.py` : 0 contradiction.
- Les 25 écarts du tableau remesurés sur les fichiers finaux (copie avec la seule `near` en `@addr`) : conformes
  (les trois constructeurs avec les étiquettes `__ct__14TObjPlayerBase…` : 28).
- Aucune unité complétée ; aucun début de fonction nouveau ; `symbols/` non touché.
- Aucun processus laissé en arrière-plan.
