# Phase 68 — lot 4 des unités sans fichier d'unité

**Point d'étape** : terminé. 95 fonctions prouvées à l'octet (r3ide), 2 unités complétées
(`TObjChallengeRetry`, `TItemEquipBase_8C209D30`), 3 avancées, `scif` en impasse (SHC).
Suite complète : 1 097 fichiers, 0 échec ; `check_proofs_symbols` : 0 contradiction.
Usage : environ 150 appels d'outils ; jetons non mesurés par le sous-agent.

| Unité | Avant | Ajoutées | Après |
|---|---|---|---|
| scif | 1/6 | 0 | 1/6 (impasse SHC) |
| TObjChallengeRetry | 2/22 | 20 | **22/22** |
| str_npcplayerchar_dat | 2/19 | 16 | 18/19 |
| TItemEquipBase_8C209D30 | 2/16 | 14 | **16/16** |
| TObjLight | 2/16 | 13 | 15/16 |
| TWindowMenuIconLine | 8/42 | 32 | 40/42 |

## scif (8C2063AC-8C2066CC)

- Impasse : les cinq fonctions SCIF sont compilées par **SHC**, pas par mwshc. Indices : pool
  partagé par deux fonctions (celui de `scif_set_baud_rate` 8C2063AC est rangé après
  `scif_rxi_handler`, en 8C206494) et `mov.w @(disp,pc)` (`0xFF0F` en 8C206490), absent de mwshc
  (docs/45 P1.5). C'est la fin de l'îlot SHC `access_ppp_tcp` (8C1F30F8-8C20631A, P1.11).
- Forme essayée (r3ide) : `set_imask(15)` de `Sh4.h` (`stc sr ; and ; or #240 ; ldc`) et
  registres `volatile`. Le code est proche, mais le pool ne peut pas suivre.
- Aucun fichier créé.

## TObjChallengeRetry (8C269BD0-8C26A47E) : complète, 22/22

- Fichier `tests/mwshc/units/TObjChallengeRetry.cpp` (r3ide), +20 fonctions.
- Les aides 8C26A050..8C26A174 (`local_player_is_leader`, `challenge_retry_*_hold*`,
  `hud_show_after_event`) reçoivent `this` dans r4 (`mov r14,r4` avant chaque `jsr`) sans s'en
  servir : ce sont des méthodes non virtuelles de `TObjChallengeRetry`. `challenge_retry_available`
  est libre. Les noms appliqués restent des noms C (à relire par l'agent principal).
- Formes utiles : `long held = (flags & 1) ? 1 : 0; if (!held)` (P3.2) ; `if (a || b) return;`
  (P7.10) ; `switch` sur `cmode_get_retry_state()` (P7.20) ; `--n <= 0` donne `cmp/pl` ;
  `if (a != 0 || b <= 1) return 0; return 1;` range le `return 0` avant ; `if (v == 2) { … } else
  { …; return; }` pour placer le cas court en tête ; constructeur inline de `TBgmVolOfs` (champs et
  appel dans le constructeur) ; chaîne `"lose.adx"` à base+19 : la chaîne du nom est définie dans le
  fichier (`const char *TObjChallengeRetry_name = "TObjChallengeRetry"`).

## str_npcplayerchar_dat (8C111378-8C111BBC) : 18/19

- Fichier `tests/mwshc/units/str_npcplayerchar_dat.cpp` (r3ide), +16 fonctions.
- La chaîne `"%s"` de `npc_text_set` est à base+29 : le fichier définit d'abord
  `npc_player_char_file = "npcplayerchar.dat"` et `TNpcPlayer_name = "TNpcPlayer"`.
- Sous-commandes : un seul `Sub3D` (0x3D/1, +4 = +6 = 0) sert de base à `Sub3E` (0x3E/6) et aux
  coups 0x43..0x45 (taille 2). Les champs à -1 sont des `short` (`mov #-1`), pas des `u16`
  (littéral 0xFFFF).
- Drapeau 0x100000 : `long f = 0;` juste après `get_player_by_id` et avant `if (p)` met le
  `mov #0` dans le délai du `bt.s` ; déclaré avant l'appel il prend un registre sauvegardé.
- Angle `atan2f(…) * 65536 / 6.283184` : calculé dans une locale, puis `s.id`, `s.pos`, `s.angle`
  dans cet ordre (le `sts fpul` passe par r3).
- Impasse 8C111378 `npc_player_send_attack_combo_step` (618 octets) : tout est identique sauf la
  boucle de la liste de cibles (`owner+0x754+0x30`, comptage puis `{id, f_0002}`). L'image range
  l'id par `mov.w r0,@(4,r4)` avec r4 = l + 4i, puis `add #4,r4` et `@(2,r4)`. Formes essayées :
  `l->e[i].x` (fonction libre et méthode : bases induites l+4/l+6), `p = &l->e[i]` (meilleure :
  `add #4` avant la première écriture), `e[i].id` puis `p->f_0002`, boucle écrite dans la fonction
  avec `long i` global à la fonction, union `e[i + 1]` sur le compteur. La meilleure forme est
  gardée sans `@addr`. Le `0x754 + 0x30` non replié vient d'un accesseur inline (`get_block()`).

## TItemEquipBase_8C209D30 (8C209D30-8C20A8EC) : complète, 16/16

- Fichier `tests/mwshc/units/TItemEquipBase_8C209D30.cpp` (r3ide), +14 fonctions.
- Slots (vtable 8C283678) : 18 `set_equip_slot`, 19 `equip`, 20 `unequip`, 21 `apply_bonuses`,
  22 `remove_bonuses`, 23 `refresh_bonuses`, 24 `v24`, 25 `subtract_bonuses`, 27 `discard`,
  42 `on_equip`, 44 `activate`, 45 `deactivate`. `clear_bonus_tables` et
  `stat_subtract_if_positive` sont des méthodes non virtuelles (this dans r4).
- Formes utiles :
  - chaque test de drapeau passe par un accesseur inline `(equip_flags & m) ? 1 : 0` : `subc`,
    et un registre sauvegardé par test (r8, r10..r14 dans `equip`) ;
  - `+0x760` du joueur = champ +0xC du sous-objet +0x754 lu par accesseur inline (`0x754` puis
    `@(12,r1)`, non replié) ;
  - résistances : structure dont `dfp` (long) est à +0x1C, écrite par `@(28,rN)` ; un
    `*(long *)(r + 14)` donne un `add #28` ;
  - `player_add_stat_*`, `player_add_*_materials`, `entity_set_hp_clamped` prennent un `short` :
    pas d'`exts.w` à l'appel, même pour `-bonus` ;
  - `r = player_add_stat_x(owner, b); stat_subtract_if_positive(&b, r);` : avec l'appel imbriqué
    dans l'argument, l'adresse `&b` est calculée avant et gardée dans r12.

## TObjLight (8C0ED5AC-8C0EE398) : 15/16

- Fichier `tests/mwshc/units/TObjLight.cpp` (r3ide), +13 fonctions : `TTitleScreen` (constructeur,
  destructeur, `read_input`, `run_task`, `render`), les six fonctions des modes titre et création
  de personnage, constructeur et destructeur de `TObjLight`.
- L'unité regroupe deux sources : les chaînes du titre (réserve 8C3146CC, `"title.adx"` à
  +0xFD) sont suivies des données de `TObjLight` (8C3147D8 nom, 8C3147DC vecteur `{0, 0, -1}`).
- Formes utiles : champ +0x20 avant le curseur (+0x24) ; `if (cursor >= 3)` (`cmp/ge` sur 3) ;
  `switch` imbriqué dans `run_task` ; `if (!(x < 10000.0f)) { … } else { … }` place la branche
  `else` après le `bt` comme l'image ; boucles de `run_task` : `LightTarget *e; long i;
  LightTarget *p; long n;` déclarés ensemble donnent i/e = r12/r13 puis n/p = r13/r12 ;
  `light_list_add_from_object` prend un `long` (`extu.w` du champ u16).
- Impasse 8C0EDDEC `TObjLight::run_task` (1 066 octets) : 27 octets d'écart dans
  `light_radius = (short)(radius_spin_param >> 16) * 5.0f` (l'image fait `shlr16 r1 ; mova ;
  exts.w r1,r1`, mwshc charge 5.0 d'abord et étend dans r0). Formes essayées : cast direct,
  `5.0f * …`, locale `short`, locale `float`, locale `long`, `(short)(unsigned short)`,
  `spin_speed` d'abord (pire). Meilleure forme gardée sans `@addr`.

## TWindowMenuIconLine (8C1CD2A4-8C1CE2D4) : 40/42

- Fichier `tests/mwshc/units/TWindowMenuIconLine.cpp` (r3ide), +32 fonctions, écrit à partir de
  `TWindowMenuInfomation.cpp` (classe sœur : mêmes tâche, rendu, curseur, validation).
- Différences avec la sœur : le rendu appelle `TWindowBase::draw_frame` (8C0DB938) ; `init` ne
  fixe pas la priorité ; les ajouts testent `!(count >= capacity)` (forme de families_p13.cpp) ;
  `create_scroll_range` a un tableau local de deux flottants ; `set_cursor` boucle par
  `while (!(flags & 1)) { if (v <= 0) break; v--; }` ; `restore_cursor` relit l'entrée dans une
  locale ; `update_scroll_range` lit `item_count` avant d'écrire la largeur ; `scroll_to_cursor` :
  cas `rect_anim_frames == 0` d'abord ; locaux `a` puis `b` pour `shortcut_get_icon` ;
  `add_game_entry` : trois `char` empilés.
- `icon_line_add_trap_entry` : sonar en +0x750, pièges en +0x74C du joueur ; le texte
  `language_text[11][i + 0x135]` n'est pas replié par l'image : accesseur inline à indice
  `unsigned long` (P8.280, corrige P8.191).
- Impasses :
  - 8C1CD728 `scroll_to_cursor` (10 octets) : adresses +0x44/+0x54/+0x7C dans r5/r3/r1 dans
    l'image, r3/r1/r5 chez mwshc. Formes : ordre des deux branches (gagne 50 octets), affectation
    `scroll_y = … + scroll_y`, pointeur `float *sy`, locale `d`, `y + …` en tête.
  - 8C1CD80C `center_scroll_on_cursor` (13 octets) : même impasse que
    `TWindowMenuInfomation::animate_scroll` (13 formes en phase 26) ; non retentée.

## Patterns versés dans docs/45

- P8.280 indice non signé d'un accesseur inline : `(i + k) * 4` non replié (prouvé) ; P8.191
  corrigé en conséquence.
- P8.281 aides non virtuelles qui ignorent `this` (`mov r14,r4` avant `jsr`).
- P8.282 drapeau `long f = 0;` entre l'appel et le test (`mov #0` dans le délai du `bt.s`).
- P8.283 appel imbriqué dans un argument : passer le résultat par une locale.
- P8.284 tests de drapeaux par accesseur inline `(f & m) ? 1 : 0` (un `subc` par test).
- P1.11 complété : fin de l'îlot SHC (unité `scif`).

## Points à vérifier par l'agent principal

- `TObjChallengeRetry` : cinq fonctions nommées en C dans `functions.csv`
  (`local_player_is_leader`, `challenge_retry_hold_local_player`,
  `challenge_retry_lock_windows_and_hold`, `challenge_retry_hide_hud_and_hold`,
  `hud_show_after_event`) sont prouvées comme méthodes de la classe (this dans r4, inutilisé).
  Le contrôle `proto` de `check_proofs_symbols` pourra signaler l'arité après la passe.
- Les noms `@sym` choisis pour les données (`TObjLight_down` 8C3147DC, `icon_line_def` 8C334CE0,
  `icon_line_create_params` 8C334CD4, `challenge_retry_*` 8C34D554..8C34D570) ne sont pas dans
  `globals.csv` sous ces noms ; ils ne servent qu'à vérifier les relocations.
- `TObjLight` regroupe deux sources (titre et lumière) : la coupure d'unité pourrait être revue.

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 95 prouvées (`random.sample`, graine 2026) et recompilées par
`tools/mw_compare.py` : 20/20 identiques à l'octet, et le symbole de chaque preuve correspond au
nom appliqué dans `symbols/functions.csv` (même classe et même rôle). Adresses tirées : 8C26A2D0,
8C20A0DC, 8C1CD348, 8C1CD514, 8C1CDCB4, 8C26A1F8, 8C1119A0, 8C1CDA6C, 8C1CDBF4, 8C1CD8DC,
8C0ED7F0, 8C1CD954, 8C1CD874, 8C1CE25C, 8C0EDD9C, 8C1CDA00, 8C0ED9F4, 8C111A6C, 8C269C08, 8C1CDB6C.
