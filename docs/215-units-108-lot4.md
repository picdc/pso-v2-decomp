# Phase 111, lot 4 : 21 `near` du jeu (mwshc)

Mission : reprendre 21 `near` du jeu avec les formes récentes (structure à un champ, lectures mortes,
aide qui rend une constante, signé puis non signé, une locale par branche, résultats en arguments,
compilateur r3ide). Plafond : 100 variantes par fonction et 10 minutes de `permute.py`.

## Bilan

- **5 fonctions passent** (`@addr`), 16 restent `near`. Deux unités deviennent complètes :
  `gap_8C09EE10` et `unit_8C09ED28`.
- Une `near` gardée se rapproche : 8C0475C4 passe de 47 à 4 octets (aides recopiées à plat, P8.2341).
- Patterns : P8.2420 à P8.2424 dans docs/45, avec leurs lignes d'index.
- 448 variantes compilées en tout, en deux passes (181, puis 267 à la reprise demandée par l'agent
  principal), plus trois `permute.py` (8C124EC4, 8C09A294, 8C129310).

| Adresse | Fonction | Avant | Après | Variantes | Forme ou constat |
|---|---|---|---|---|---|
| 8C126A18 | `TObjEneBalClawBody_set_form` | 4 | **0** | 23 | masque `m = 0x40000` réutilisé pour le test et le `|=` (P8.2420) |
| 8C09EE10 | `apply_set_flags_snapshot` | 7 | **0** | 8 | `o->flags = *src; src++;` dans la première boucle, locales initialisées (P8.2421) |
| 8C09ED28 | `build_set_flags_snapshot` | 14 | **0** | 2 | `*out = …; out++;` dans les deux boucles (P8.2421) |
| 8C19962C | `draw_palette_icons` | 9 | **0** | 4 | `icon`, `type`, `a` déclarés sans valeur avant la boucle (P8.2422) |
| 8C1D74F8 | `show_mag_stats_page` | 4 | **0** | 30 | `g` déclaré après `b`, `n` après `c` (P8.2422) ; `(void)l` gardé (sans : 6) |
| 8C124EC4 | ctor `TObjEneBalClawBody` | 4 | 4 | 54 + permute (3 001 essais) | ordre de la lecture de `hp` et du littéral `0x324` ; sans `(void)hp` : 259 ; pragmas `opt_*` en diagnostic : aucun ne donne 0 |
| 8C168A54 | `spawn_photon_blast` | 5 | 5 | 30 | `r0`/`r1` de `first` et `n` permutés ; locales sans valeur, structures, r3 et mars : 5 |
| 8C10DB58 | `choose_attack` | 6 | 6 | 32 | `fr1`/`fr2` (P8.2424) ; r3 et mars : 33 |
| 8C10ECC4 | `npc_ctrl_update_low_hp_flags` | 6 | 6 | 54 | même écart (P8.2424) ; champs vérifiés, division juste |
| 8C02DF90 | `cmd_0E_handler` | 6 | 6 | 32 | `found` et le résultat de `==` échangés (r5/r6) ; r3 : 18, mars : 134 |
| 8C09A294 | `TObjCMProportion::render` | 14 | 14 | 45 + permute | 0 seulement avec `opt_common_subs off` (P8.2423) ; casts `(int)` sur les indices (P8.2381) : 14 |
| 8C1D5E64 | `vt8C2823C4::draw` | 19 | 19 | 23 | `buv` avant le test : 39 à 45 ; `uv` réutilisé : 19 ou 39 |
| 8C121E6C | `fog_entry_animate` | 290 | 290 | 1 | `hi` avant `n` : 300 |
| 8C016340 | `TLobby_make_team_handle_input` | 29 | 29 | 23 | `short diff` et `long battle` : 26 (non gardé, déjà vu en phase 107) |
| 8C129310 | ctor `TContainerAncient01` | 41 | 41 | 21 + permute (8 729 essais, 9 min) | copie de `pos` et chargements du rayon entrelacés ; `y` lu après le `fdiv` ; permute : 41 |
| 8C1ED880 | `sub6x49_handler` | 26 | 26 | 31 | la commande reste en `r11` (image : `r13`), drapeaux à l'inverse |
| 8C168D64 | `TPhotonLine_apply_blast_to_targets` | 332 | 332 | 3 | test de l'aide replié (582 à 844) |
| 8C043774 | ctor `TObjAction` | 14 | 14 | 2 | ordre des arguments de `__construct_array` ; r3 et mars : 18 |
| 8C0475C4 | `reset_all_status` | 47 | **4** (gardé, `near`) | 25 | aides recopiées à plat (P8.2341), pointeur `pm`, `(void)cur_dfp` ; reste `mov.l 0x2EC` / `mov r4,r1` |
| 8C1ED4DC | `sub6x33_handler` | 32 | 32 | 5 | aide qui rend 0 (P9.946), cinq types : 32 |
| 8C196CA4 | sélection de personnage | 1 058 | 1 058 | 0 | non reprise |

Les formes essayées sont aussi notées dans le commentaire `near` de chaque fonction.

## Reprise (demandée par l'agent principal)

- Priorités 1 à 3 : au moins 30 variantes pour 8C124EC4, 8C168A54, 8C02DF90, 8C10DB58 et 8C10ECC4, avec
  les formes P8.2420 à P8.2422 et le cast `(int)` du lot 2 (P8.2381). Aucune ne passe.
- 8C10ECC4 : +0x332 est `tp` et +0x19A `max_tp` (mêmes décalages que `hp`/`max_hp` à +0x330/+0x198).
  La variante `q = tp / mx` calcule bien `tp / max_tp` : pas de bug du compilateur. Le point à vérifier
  du premier rapport est levé.
- 8C09A294 : le cast `(int)` n'a pas de prise ici (indices constants). `2.0f + x`, locales, écritures
  séparées : 14.
- Priorité 4 : 8C1D5E64, 8C1ED880, 8C016340 et 8C129310 réécrites par morceaux, plus de 20 variantes
  chacune : sans gain.
- Priorité 5 : 8C043774 (14), 8C0475C4 (47) et 8C1ED4DC (32) mesurées. 8C0475C4 descend à 4 octets avec
  la forme à plat de la phase 104, gardée cette fois. 8C196CA4 mesurée (1 058), non reprise.

## Formes qui ont marché

- Une constante gardée dans une locale et réutilisée plus loin change l'opérande destination du `and`.
- `*p = v; p++;` au lieu de `*p++ = v;` change le rang du pointeur et du compteur.
- Une locale déclarée sans valeur, plus haut, puis affectée là où elle sert : le rang suit la déclaration.

## Sans effet ici

- Structure à un champ (8C126A18, 8C10ECC4, 8C10DB58, 8C1D5E64).
- r3ide, mars et r3 sur 8C10ECC4 : même écart.
- Aide qui rend une constante (8C168D64) : le test est replié.

## Impasses

- 8C09A294 : l'écart vient d'une mise en commun d'expressions. Seul le pragma interdit la lève.
- 8C10DB58 et 8C10ECC4 : mettre `mx` en premier rend les registres de `fdiv` justes, mais inverse
  l'ordre des conversions.
- 8C124EC4 : les lectures mortes `(void)hp` sont nécessaires. Il reste l'ordre d'une lecture face à un
  littéral (permute : 4 au mieux).

## Points à vérifier

- `TWindowSubCustomSelect.cpp` n'a pas de ligne `@unit`. `TWindowHelpItem.cpp` n'a plus de `near`, mais
  reste `@unit-partial` : voir si l'unité est complète.
- `gap_8C09EE10.cpp` et `unit_8C09ED28.cpp` passent de `@unit-partial` à `@unit`.
- 8C10ECC4 : vérifié à la reprise (+0x332 = `tp`) ; la division est juste.
- 8C0475C4 garde désormais une copie à plat de `undo_atk_status` et `undo_def_status` : si ces aides
  changent, la copie ne suit pas.
- 8C09A294 a été réécrite à neuf : même écart (14), autres preuves du fichier justes.

## Auto-contrôle

Tirage de 20 fonctions parmi les 771 des fichiers touchés (`random.seed(2026)`), compilées par
`tools/mw_compare.py` : 20 sur 20 justes (8C01A408, 8C195EC0, 8C1EE0EC, 8C1EE4D4, 8C02E608, 8C019154,
8C046BE8, 8C168224, 8C02DAC4, 8C1EFFA0, 8C1E9A24, 8C1F0874, 8C1EF8B4, 8C1D7A10, 8C1ED474, 8C09EDC8,
8C1F1250, 8C1EA734, 8C046460, 8C12947C). Les 16 fichiers touchés sont justes en entier. Tirage refait après la reprise : même liste, 20 sur 20.
