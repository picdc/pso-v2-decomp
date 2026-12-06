# 228 — Lot 1 (phase 124) : `permute.py` remonte les locales de bloc

_Chantier de `specs/123-near-5/`, US1. Sous-agent outilleur du lot 1, worktree `phase124-1`. 2026-12-06._

## Bilan

- **Outil** : `tools/permute.py` remonte une locale de bloc en tête de fonction (mwshc et SHC), la redescend,
  déplace les déclarations de tête (mwshc), et commence par toutes les remontées d'un nom, de deux noms, de tous.
  `--no-scope` rend la recherche d'avant. Aide du script et docs/223 mises à jour.
- **Test** : les trois preuves P8.2580 du lot 4 (phase 123) sont retrouvées depuis leur forme d'avant :
  8C118EF0 (51 s), 8C119140 (1 s), 8C1ED880 (4 s). 8C1ED880 n'a besoin que de `s` en tête et de `q` avant
  `flags` (la remontée de `c` est inutile) : précision versée dans P8.2580 (docs/45).
- **Balayage du jeu** : 44 `near`, 4 minutes chacune (3 pour quatre reprises), 65 411 essais.
  **Aucun gain recevable.** Dix baisses, toutes écartées à la relecture (sens changé, taille fausse ou
  réservoir décalé). 32 des 44 fonctions avaient des locales à remonter : aucune ne baisse par la portée.
- **Balayage SHC** : 24 `near` SHC qui ont une locale à remonter ou à descendre, 3 minutes chacune (41 976 essais).
  Trois baisses saines (correctifs, aucune MATCH) : 8C1F8D4C 177 → 88, 8C239A76 17 → 12, 8C237968 7 → 5.
  Trois baisses écartées. Aucune des trois ne vient d'une mutation de portée (réduction P8.2461).
- **Correctifs** : `scratchpad/p124/lot1-patches/` : `8C1F8D4C.diff` (`ask_sysdic.c`), `8C239A76.diff`
  (`dricas_wave_keyword.c`), `8C237968.diff` (`dricas_ssl_io.c`). Diff unifiés contre la base 060a5e56 ;
  `patch --dry-run -p1` passe ; `mw_compare.py` sur chaque fichier corrigé : toutes les `@addr` gardées.
- **Pattern** : aucun nouveau (plage P8.2620 à P8.2639 non utilisée) ; P8.2580 précisé.
- Fichiers du worktree modifiés : `tools/permute.py`, `docs/223-shc-8-tools.md`, `docs/45-codegen-patterns.md`
  (P8.2580), ce document. Aucun fichier de `tests/` touché.

## La mutation

Dans `tools/permute.py`, trois mutations nouvelles et un départ systématique. Actives par défaut, pour mwshc
et SHC. `--no-scope` rend la recherche de la phase 123 (les autres mutations ne changent pas).

- **`m_hoist_decl`** (P8.2580) : une déclaration de bloc interne (corps de `if`, de boucle, de `case`, bloc
  nu), un `for (T i = …)` ou une déclaration au milieu du corps remonte au bloc de tête. Place au hasard
  dans ce bloc. L'initialiseur reste en place comme affectation (`T x = e;` → `x = e;`) ; sans initialiseur,
  la ligne disparaît. Une fois sur deux, les homonymes des autres blocs suivent : une seule locale partagée,
  comme `d` et `s` de 8C118EF0.
- **`m_sink_decl`** (inverse) : une déclaration de tête sans initialiseur descend dans le plus petit bloc
  qui contient tous ses usages. En C++, une fois sur deux, elle fusionne avec la première affectation
  (`x = e;` → `T x = e;`).
- **`m_decl_move`** (mwshc) : déplace une déclaration de tête sans initialiseur. Les déclarations
  initialisées gardent leur ordre (leurs effets restent dans l'ordre). SHC garde `m_decl_order` (phase 119).
- **Départ** (`scope_seeds`) : avant les pas au hasard, l'outil essaie chaque nom remonté avec ses
  homonymes, chaque paire de noms et tous les noms ensemble (80 variantes au plus). Sans ce départ,
  8C118EF0 restait à 8 octets après 3 minutes : il faut quatre remontées d'un coup, sans gain
  intermédiaire.

### Garde-fous de sens

- Portées calculées sur le corps, commentaires et chaînes masqués. Chaque usage d'un nom est relié à la
  déclaration la plus proche qui le couvre (`.x`, `->x`, `::x` ne comptent pas).
- Refus si un usage du nom n'est relié à aucune locale (paramètre, membre, globale) : la remontée le
  masquerait. Refus si un homonyme englobe le bloc.
- Refus pour `static`, `const`, `extern`, tableau initialisé, agrégat (`= { … }`).
- Fusion avec une locale de tête du même nom : même type, sans initialiseur, déclarée avant. Ensuite,
  chaque usage doit tomber dans un bloc enfant du corps qui écrit la variable avant de la lire
  (affectation en tête d'instruction, au niveau du bloc, pas sous un `if` sans accolades). Aucune valeur ne
  passe d'un bloc à l'autre.
- Boucles : l'affectation reste à sa place, donc elle se refait à chaque tour, comme l'initialisation.
- Descente : seulement si le bloc écrit la variable avant de la lire (même règle).
- SHC (C89) : l'affectation passe après les autres déclarations du bloc ; refus si l'une d'elles est
  initialisée.
- Limite : une classe à constructeur déclarée sans argument (`T x;`) verrait son constructeur avancé.
  Aucun cas dans les `near` balayées ; à relire si un résultat en contient.

## Test sur les trois preuves du lot 4 (phase 123)

Formes d'avant tirées de `git show 81bf7380:…`, copies dans le brouillon, `--jobs 2 --max-minutes 10`.

| Adresse | Départ | Résultat | Forme trouvée |
|---|---:|---|---|
| 8C118EF0 `TAttackTrace_Polygon::run_task` | 8 | **MATCH**, 702 essais, 51 s | `PolyVtx *d; PolyVtx *s;` en tête, les deux paires de bloc fusionnées : la forme gagnante du lot 4, ligne pour ligne |
| 8C119140 `TAttackTrace_Texture::run_task` | 8 | **MATCH**, 12 essais, 1 s | même forme (`TexVtx`) |
| 8C1ED880 `sub6x49_handler` | 26 | **MATCH**, 32 essais, 4 s | `IdPair *s` en tête (après `p`), `flags` après `q` ; plus un `!p` → `p == 0` sans effet |

Contrôle : chaque `match.cpp` repassé par `mw_compare.py` sur le fichier entier (10/10 pour chaque
`run_task` de la copie d'avant, 216/216 pour 8C1ED880). 8C1ED880 réduit à la main (P8.2461) : sans `p == 0` : MATCH ; avec `flags` avant `q` : 20.
La remontée de `c` (lot 4) n'est donc pas nécessaire. Note ajoutée à P8.2580 dans docs/45.

Avant le départ systématique, 8C118EF0 restait à 8 après 3 minutes (2 jobs) : d'où `scope_seeds`.

## Balayage des `near` du jeu

44 `near` du jeu (liste du plan, plus petits écarts d'abord ; la colonne d'écart de la liste coupe les nombres
à espace, l'écart « avant » ci-dessous est celui que mesure `permute.py`). Copies dans le brouillon, fichiers
du worktree intacts. `--jobs 1 --max-minutes 4` (quatre fonctions à la fois : plafond de 4 jobs), puis
3 minutes pour quatre reprises. « Formes de portée » : nombre de départs `scope_seeds` (0 : aucune locale de
bloc à remonter). Chaque baisse est relue ; la taille est contrôlée par `mw_compare.py`.

- 8C105264 et les trois constructeurs 8C01E920, 8C01EF50, 8C01F4F0 : symbole de la ligne `// near` faux pour
  `mw_compare.py` (nom C, pas le nom ELF) ou définition partagée ; repris avec `_load_rel_file` et les noms
  décorés `___ct__14TObjPlayerBase…` (3 minutes chacun).
- 32 des 44 fonctions ont au moins une locale à remonter.

| Adresse | Symbole | Écart avant → meilleur | Min. | Formes de portée | Gain | Sens relu |
|---|---|---|---:|---:|---|---|
| 8C196CA4 | `TObjCMSprCharSelBG_draw_polygon_8C196CA4` | 1058 → 425 | 4 | 67 | non | non : `short _t230 = d.y` tronque un flottant ; `pos2.x = e` avant l'appel qui lit `pos2` ; écarté (1473 essais) |
| 8C19547C | `sub6x60_handler` | 3 → 3 | 4 | 1 | non | — : aucune baisse (1782 essais) |
| 8C0475C4 | `reset_all_status__10TObjActionFv` | 4 → 4 | 4 | 1 | non | — : aucune baisse (925 essais) |
| 8C124EC4 | `__ct__18TObjEneBalClawBodyFPvPvPv` | 4 → 4 | 4 | 0 | non | — : aucune baisse (1351 essais) |
| 8C1D5E64 | `draw__10vt8C2823C4` | 4 → 4 | 4 | 1 | non | — : aucune baisse (2030 essais) |
| 8C215664 | `render__17TWindowDD_WS_Func` | 4 → 4 | 4 | 16 | non | — : aucune baisse (752 essais) |
| 8C0CE0CC | `_TObjEneDubchik_load_assets` | 5 → 5 | 4 | 1 | non | — : aucune baisse (1570 essais) |
| 8C140734 | `state_request_textures__19TObjCMLoadPlDataReqFv` | 5 → 5 | 4 | 1 | non | — : aucune baisse (1926 essais) |
| 8C168A54 | `TPhotonLine_spawn_photon_blast` | 5 → 5 | 4 | 11 | non | — : aucune baisse (1519 essais) |
| 8C02DF90 | `cmd_0E_handler__9TProtocolFP12StartGamePkt` | 6 → 6 | 4 | 0 | non | — : aucune baisse (1365 essais) |
| 8C0CC604 | `boss1_mound_mesh_build` | 6 → 6 | 4 | 80 | non | — : aucune baisse (1562 essais) |
| 8C10DB58 | `TNpcPlayer_choose_attack` | 6 → 6 | 4 | 11 | non | — : aucune baisse (1179 essais) |
| 8C10ECC4 | `npc_ctrl_update_low_hp_flags` | 6 → 6 | 4 | 3 | non | — : aucune baisse (1212 essais) |
| 8C21F124 | `__ct__16TObjPlayerEnding` | 6 → 6 | 4 | 1 | non | — : aucune baisse (1846 essais) |
| 8C087E68 | `get_internet_time_beats` | 8 → 8 | 0 | 0 | non | — : corps d'une seule expression, aucune mutation applicable (épuisé en 1 s) (0 essais) |
| 8C19804C | `_place_part_triplet__21TWindowSubCustomEquipFl` | 8 → 8 | 4 | 7 | non | — : aucune baisse (1738 essais) |
| 8C120550 | `___ct__11TObjNpcBaseFP7TObject` | 10 → 10 | 4 | 0 | non | — : aucune baisse (1708 essais) |
| 8C1188F0 | `_LoadPvmFileTls` | 12 → 12 | 4 | 3 | non | — : aucune baisse (1945 essais) |
| 8C043774 | `__ct__10TObjActionFP7TObject` | 14 → 14 | 4 | 0 | non | — : aucune baisse (974 essais) |
| 8C173400 | `_quest_script_create` | 15 → 15 | 4 | 0 | non | — : aucune baisse (1439 essais) |
| 8C105264 | `_load_rel_file` | 19 → 19 | 3 | 0 | non | — : aucune baisse (1526 essais) |
| 8C01E920 | `___ct__14TObjPlayerBaseFP7TObjectUlUlPUc` | 28 → 28 | 3 | 3 | non | — : aucune baisse (620 essais) |
| 8C09C04C | `chara_proportion_blend_vertices` | 35 → 35 | 4 | 3 | non | — : aucune baisse (1604 essais) |
| 8C1001B8 | `slime_anim_set` | 35 → 35 | 4 | 22 | non | — : aucune baisse (1940 essais) |
| 8C0AF604 | `_player_collect_technique_targets` | 39 → 34 | 4 | 16 | non | non : copie `_t45` de `techs` déclarée dans un cas, lue non initialisée dans un autre (comme phase 123) ; écarté (1525 essais) |
| 8C226054 | `scroll_to_current__17TWindowMessageLog` | 39 → 39 | 4 | 11 | non | — : aucune baisse (1827 essais) |
| 8C04B924 | `font_cache_render_glyph` | 41 → 40 | 4 | 22 | non | non : retire `(unsigned short)` de `g - 0x20` ; l'image a `add #-32 ; extu.w` ; écarté (1804 essais) |
| 8C129310 | `__ct__19TContainerAncient01` | 41 → 41 | 4 | 1 | non | — : aucune baisse (1818 essais) |
| 8C1B4E78 | `add_radar_markers__11TBoss4Type1Fv` | 46 → 46 | 4 | 16 | non | — : aucune baisse (1429 essais) |
| 8C21BE48 | `___ct__13TObjDFHormingFP7TObjectP5Vec3fUs` | 74 → 74 | 4 | 16 | non | — : aucune baisse (1820 essais) |
| 8C05F2A0 | `_run_task__25TObjEneRe2Flower_EffSmokeFv` | 102 → 102 | 4 | 7 | non | — : aucune baisse (1810 essais) |
| 8C1C47C4 | `run_task__12TObjRaderCol` | 114 → 67 | 4 | 0 | non | non : `m_flags \|= 1` devient une copie morte (écriture perdue) ; rayon flottant casté en `long` ; écarté (2075 essais) |
| 8C206E48 | `word_filter_apply` | 114 → 109 | 4 | 0 | non | non : `pos + i > 0` devient `pos + 0 < i` ; écarté (2031 essais) |
| 8C0DF510 | `draw_tail` | 19 → 19 | 4 | 80 | non | — : aucune baisse (1610 essais) |
| 8C0E0E2C | `try_place_opposite_side` | 87 → 87 | 4 | 11 | non | — : aucune baisse (1580 essais) |
| 8C121E6C | `fog_entry_animate` | 286 → 230 | 4 | 80 | non | non : `from < (unsigned long)0` (toujours faux), `(char)from`, `hi--` sur une copie ; remontées seules (80 formes) : 286 ; écarté (1762 essais) |
| 8C168D64 | `TPhotonLine_apply_blast_to_targets` | 332 → 76 | 4 | 11 | non | non : `_t662++` (la boucle n'avance plus) ; `info.amount = …` sous le `if (!e)` sans accolades (le `continue` devient inconditionnel) ; écarté (1727 essais) |
| 8C0258B0 | `_player_motion_root_step_velocity` | 32 → 32 | 4 | 1 | non | — : aucune baisse (739 essais) |
| 8C026984 | `_player_data_6x70_init` | 194 → 121 | 4 | 0 | non | non : sens sain (rangements indépendants permutés, `short i`, copie du tableau), mais 384 octets contre 380 (taille fausse, comme phase 122) ; écarté (754 essais) |
| 8C0D1594 | `_TObjEneRe7Berura_load_assets` | 740 → 351 | 4 | 11 | non | non : écart de réservoir décalé (le vrai écart est le délai du `bra`) ; deux appels permutés, copie de `i` non initialisé ; écarté (1621 essais) |
| 8C0D46F4 | `_TObjEneMe3Shinowa_load_assets` | 6 → 6 | 4 | 37 | non | — : aucune baisse (1539 essais) |
| 8C162400 | `render` | 173 → 76 | 4 | 7 | non | non : `draw_model(_t326, …)` avant `_t326 = o->sibling` (non initialisé), un `njCnkSimpleDrawModel` en moins ; écarté (2084 essais) |
| 8C01EF50 | `___ct__14TObjPlayerBaseFP7TObjectPUs` | 28 → 28 | 3 | 0 | non | — : aucune baisse (945 essais) |
| 8C01F4F0 | `___ct__14TObjPlayerBaseFP7TObjectP12VisualConfig` | 28 → 28 | 3 | 0 | non | — : aucune baisse (925 essais) |


## Balayage des `near` SHC

Liste du plan (60 `near` SHC) : 24 ont une locale de bloc à remonter (3) ou une déclaration de tête à
descendre (21) ; elles seules sont balayées (3 minutes, `--jobs 1`, quatre à la fois). Colonne « Remontées /
descentes » : départs `scope_seeds`, et si `m_sink_decl` s'applique.

| Adresse | Symbole | Écart avant → meilleur | Min. | Remontées / descentes | Gain | Sens relu |
|---|---|---|---:|---|---|---|
| 8C237098 | `ssl3_mac_sha` | 1 → 1 | 3 | 11 / non | non | — : aucune baisse (1490 essais) |
| 8C1F3CF8 | `ask_phrase_candidates` | 2 → 2 | 3 | 0 / oui | non | — : aucune baisse (1596 essais) |
| 8C2048D4 | `mdmOpen` | 2 → 2 | 3 | 0 / oui | non | — : aucune baisse (1638 essais) |
| 8C1F80A2 | `ask_sysdic_lookup_exact` | 5 → 5 | 3 | 0 / oui | non | — : aucune baisse (1331 essais) |
| 8C1F79E4 | `ask_codes_to_sjis` | 6 → 6 | 3 | 0 / oui | non | — : aucune baisse (1860 essais) |
| 8C1F9DD4 | `ask_seg_find_phrases` | 6 → 6 | 3 | 0 / oui | non | — : aucune baisse (1485 essais) |
| 8C1F5E2C | `caseD_14` | 7 → 7 | 3 | 0 / oui | non | — : aucune baisse (1639 essais) |
| 8C1F9674 | `ask_analyze` | 7 → 7 | 3 | 0 / oui | non | — : aucune baisse (1452 essais) |
| 8C22F498 | `mp_add` | 26 → 26 | 3 | 0 / oui | non | — : aucune baisse (2087 essais) |
| 8C22FD9C | `ssl_bn_mul` | 27 → 27 | 3 | 0 / oui | non | — : aucune baisse (2089 essais) |
| 8C1F7D88 | `ask_sysdic_lookup` | 33 → 33 | 3 | 0 / oui | non | — : aucune baisse (1419 essais) |
| 8C1F49BE | `ask_reading_to_codes` | 36 → 36 | 3 | 0 / oui | non | — : aucune baisse (1943 essais) |
| 8C1F91A8 | `comkan_henkan` | 68 → 68 | 3 | 0 / oui | non | — : aucune baisse (1827 essais) |
| 8C1F46FC | `ask_reading_to_form` | 92 → 92 | 3 | 0 / oui | non | — : aucune baisse (1918 essais) |
| 8C234BAC | `ssl_send_client_hello` | 103 → 35 | 3 | 0 / oui | non | non : `*p++ = 1` passe avant `lenp = p++` (octets écrits ailleurs), `signed char len`, `(char)i` ; écarté (1610 essais) |
| 8C239A76 | `wave_strstr_nocase_substring` | 17 → 12 | 3 | 0 / oui | oui (partiel) | **oui** : `c` sans `register` et copie `k = c` avant la comparaison (les deux ensemble ; seuls : 93 et 27) ; même sens ; correctif `8C239A76.diff` ; `dricas_miniwave.c` a déjà 7 octets pour ce code (2132 essais) |
| 8C23859C | `UA_Query` | 137 → 137 | 3 | 0 / oui | non | — : aucune baisse (1971 essais) |
| 8C1F8D4C | `ask_number_format` | 177 → 88 | 3 | 0 / oui | oui (partiel) | **oui** : copie `k` de `t` pour le premier cas, `k` seul dans le second ; `kind`/`f2`/`f4` rangés avant `p` ; taille exacte 386 ; correctif `8C1F8D4C.diff` (1552 essais) |
| 8C232ACC | `des_set_key` | 192 → 102 | 3 | 0 / oui | non | non : `_t758 = c` en `unsigned char` tronque la moitié de clé (28 bits) passée à `des_pc2` ; écarté (1868 essais) |
| 8C234E86 | `ssl3_get_server_certificate` | 256 → 44 | 3 | 11 / non | non | non : `if (…) _t471 = r; return _t471;` (le `return` devient inconditionnel) ; écarté (1858 essais) |
| 8C1FB948 | `dhc_parse_ack` | 21 → 21 | 3 | 0 / oui | non | — : aucune baisse (1687 essais) |
| 8C201A6E | `pp_ipcp_check` | 2 → 2 | 3 | 1 / non | non | — : aucune baisse (1755 essais) |
| 8C237968 | `ssl_read_data` | 7 → 5 | 3 | 0 / oui | oui (partiel) | **oui** : ordre des déclarations, copie `k = s->nread`, `total = total + n` ; même forme à 5 que les phases 119 à 123 (non versée alors) ; correctif `8C237968.diff` (2195 essais) |
| 8C238FEA | `waveMail_convert_to_internal` | 2 → 2 | 3 | 0 / oui | non | — : aucune baisse (1574 essais) |

Les trois correctifs restent des `near` (aucun MATCH). 8C237968 : la forme à 5 octets est celle que les phases
119 à 123 ont trouvée et non versée ; elle revient ici. 8C239A76 : le même code a 7 octets dans
`dricas_miniwave.c` (phase 119) ; le correctif ne vaut que pour la copie de `dricas_wave_keyword.c`.


## Points à trancher

1. **Correctifs partiels** : les trois baissent l'écart sans MATCH. À verser ou non (8C237968 : les phases 119
   à 123 ont préféré ne pas verser la forme à 5). Tous les trois sont de sens sûr (copies dans des locales,
   ordre de déclarations, rangements indépendants permutés).
2. **Rendement de la mutation** : elle retrouve les trois preuves P8.2580, mais ne fait rien passer d'autre sur
   les 44 `near` du jeu. P8.2580 semble rare ; le lot 4 avait déjà essayé la remontée à la main sur la plupart.
3. **Bruit de `permute.py`** : sur les grosses `near` (8C196CA4, 8C0D1594, 8C162400, 8C168D64), les baisses
   fortes viennent de formes fausses (copie non initialisée, `if` sans accolades, boucle qui n'avance plus,
   troncature). Les garde-fous de la phase 124 ne couvrent que les mutations de portée ; `m_hoist` (temporaire
   placée avant la ligne, parfois sous un `if` sans accolades) et `m_increment` sur une temporaire restent
   dangereux. Piste : refuser une temporaire insérée après un `if (…)` / `else` sans accolades.
4. **Symboles des lignes `// near`** : 8C105264 (`load_rel_file`) et les constructeurs 8C01E920, 8C01EF50,
   8C01F4F0 portent un nom que `mw_compare.py` ne retrouve pas (nom C au lieu du nom ELF `_load_rel_file`,
   `___ct__14TObjPlayerBase…`). À corriger dans les notes pour les outils.
5. **Plafond** : 4 minutes par fonction au lieu de 10 (temps du lot). Les départs `scope_seeds` passent dans
   les premières secondes ; le reste est la recherche de la phase 123.

## Contrôles

- Contre-épreuve de l'outil : les trois `match.cpp` du test repassés par `mw_compare.py` sur le fichier entier
  (10/10, 10/10, 216/216).
- `--no-scope` : aide vérifiée ; il retire les seules mutations nouvelles et les départs.
- Correctifs : `patch --dry-run -p1` sur le worktree ; `mw_compare.py` sur chaque fichier corrigé
  (28/28, 2/2, 2/2, comme avant) ; écart remesuré sur la `near` seule en `@addr` (88, 12, 5) ; taille
  exacte pour 8C1F8D4C (386).
- Aucun processus laissé : balayages finis par `--max-minutes`.
- **Auto-contrôle** (graine 2026) : 20 lignes du tableau du jeu tirées au hasard, écart « avant » remesuré sur
  le fichier du worktree : **20/20 conformes**.
