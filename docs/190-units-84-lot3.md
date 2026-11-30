# Phase 87, lot 3 : TBoss1Dragon, TBoss2DeRolLe, TWindowDD, TObjEneMe1Canadin

Fonctions jamais tentées (brief du lot 3), écrites depuis le désassemblage quand l'export Ghidra
est illisible. Fichiers : `tests/mwshc/units/TBoss1Dragon.cpp`, `TBoss2DeRolLe.cpp`,
`TWindowDD.cpp`, `TObjEneMe1Canadin.cpp` (toujours `@unit-partial`). Patterns : P8.1660 à P8.1666
(docs/45). `symbols/proofs.csv` n'est pas mis à jour (consigne).

## Bilan

| Unité | Avant | Après | Nouvelles (octets réels) | Near |
|---|---|---|---|---|
| TBoss1Dragon | 98/104 | **100/104** | 2 (5 320) | constructeur 8C065F80 (24 octets, inchangé) |
| TBoss2DeRolLe | 89/96 | **90/96** | 1 (2 792) | — (constructeur non tenté) |
| TWindowDD | 75/92 | **76/92** | 1 (1 024) | `word_select_append_word` 8C20BA4C (839 octets) |
| TObjEneMe1Canadin | 51/56 | **52/56** | 1 (1 724) | — |

Total : 5 fonctions, 10 860 octets. Les tailles de functions.csv sont trop courtes pour
8C212BC0 (762 annoncés, 1 024 réels) et 8C092138 (1 296 contre 1 724).

## Fonctions prouvées

- `TBoss1Dragon::state_emerge` 8C06E1EC (2 384). Attente de 100 frames, saut balistique vers
  `boss1_dragon_target_point` (durée `15 / g + racine de 2h / g`, P8.1660), cratère, particules,
  secousse, choc (`landing_hit` sans copie : descripteur `boss1_dragon_emerge_attack` 8C2901BC,
  `attack_collider_hit2` et `dragon_part_reload_battle_params` dépliés), retombée, 50 frames puis
  `send_actions(25)` / `send_actions(8)` dépliés. `if (d <= 100.0f)` (P8.456), `body_world_y >
  target.y` (P8.1586), `motion_root_y()` appelée pour rien (valeur perdue, comme dans l'image).
- `TBoss1Dragon::state_fly_to_dive_point` 8C06C5D8 (2 936). Virage en deux phases sans le signe
  (corps de `turn_profile_init` recopié sans `turn_sign`), `turn_profile_step()` déplié, saut
  (vitesse verticale 13, `boss1_dragon_dive_accel` puis `boss1_dragon_dive_gravity` 8C2901B8),
  plongée quand la bouche passe sous `target.y - 50`, entrée sous terre : cratère, choc, un rocher
  `TObjBoss1Rock` (0x58 octets, 8C07CC74) par frame. Huit pointeurs en tête dans l'ordre des
  registres ; `v0` avant `vz` (r11/r10). Code des cas dans l'ordre 4, 2, 11, 9, 7, 6, 0, 5 ;
  pile conforme à P8.1462 (locales du cas 0 en haut, paquets dépliés dessous).
- `TObjBoss2Tunnel::run_task` 8C14BFE8 (2 792). Textures, roulis (`/ 2`, `* 2 / 3` par
  `__l_divs`, P3.10), décalage latéral (profil `TObjBoss2TunnelPart`, méthodes 8C042EB4, 8C043034,
  8C043108), défilement (accélération, croisière avec poussière `TObjBoss2Dust` et porte
  `TBoss2TunnelDoorOpen` à constructeur inline, freinage), éclairs de brouillard, couleur de
  lumière interpolée. Cinq réglages : aide `tunnel_spinning` à locales `long` (P8.1661), `case 4:`
  vide pour la table (P8.1624), cas de freinage `ft <= 0.0f` d'abord et champs directs,
  `(x & ~4) >> 1 << 1` (P8.1663), remplissage recopié (P8.1666), couleur alternée à 8C320E98
  (P8.1664), `table[step] <= frames` (P8.1586).
- `TWindowDD::run_task` 8C212BC0 (1 024). Placée avant `close_all_windows` (appelées par `jsr`,
  P8.640) ; `switch (ws_result)` avec `case 1:` écrit avant `case 0:` (P8.1625) ; aides
  `finish_message` et `cancel_pressed` réutilisées ; `get_scroll` 8C216218 et le champ
  `rect_anim_frames` (+0x58) ajoutés à `TWindowDD_WS_Word`.
- `TObjEneMe1Canadin::state_follow_target` 8C092138 (1 724). Ordre du meneur (bit 4 ; 0x200 :
  clignotement 1, sinon pose 5 et clignotement 3 ; Ghidra inverse les deux branches), lueur
  `canadin_leader_glow_color` 8C290508 et `pack_color_inline`. Aide inline `hover_check` pour trois
  sites ; le quatrième (hauteur au hasard) utilise un `Vec3f p` déclaré en tête : la pile de
  l'image (36 pour lui, puis 24, 12, 0 pour les dépliages) le montre (P8.1462).

## Near et impasses

- `TBoss1Dragon::TBoss1Dragon` 8C065F80 (essai borné) : aide `inline` sur `TObjEneDD_ST *` et
  indices `(&slot)[0]` : 24 octets, inchangé. La même suite d'arguments correspond dans les états
  (fonction `extern "C"` dépliée après le pragma) ; le constructeur est avant le pragma.
- `word_select_append_word` 8C20BA4C (`near`, 1 108 octets contre 1 136, 839 d'écart). Structure
  trouvée (`switch` 0/5, 1, 2, 3/4, défaut sans copie, copie finale hors du `if`), boucle `J`/`j`
  correcte (P8.1665), placée avant `word_select_get_number_kind` (sinon dépliée). Reste : l'image
  garde les `if (s)` de `word_select_text_append` sur le tampon et sur " Lv." (chaîne du pool du
  fichier à +97), mwshc les replie (P8.1662). Essayé : pointeur local, `&buf[0]`, `buf + 0`,
  `(char *)(void *)buf` (709 octets).
- `state_emerge` : `d / (k + njSqrt(x))`, `float t = k` sans `+=`, `15.0f / g + …`, littéral double,
  aide à paramètres : constante rechargée après l'appel (P8.1660).
- Tunnel : `||` (deux branches), `f & a | f & b` et aide `unsigned long` (repliés en `& 0x3000`),
  `if (x) {} else {…}`, `== 0` ; `&= ~4; &= ~1` (relecture) ; trois ordres de déclarations du
  remplissage avant `long i, j, n, idx;`.

## Non tentées (restes)

- TBoss2DeRolLe : constructeur 8C143A54 (2 596 ; six classes filles construites, profils et listes).
- TWindowDD : `build_text_es/de/fr` (~4,3 Ko chacune, corps non décompilés par Ghidra), `jp`,
  `en`, `TWindowDD_ctor`, `open_list`, `return_to_parent_list`, `data_load`, `WS_Func_render`,
  `WS_String_draw_texture`, `update_player_words`.
- TObjEneMe1Canadin : `state_discharge_attack` 8C0927F4 (2 508 réels), `state_chase` 8C0931C0
  (3 008 réels).

## permute.py

Aucun appel : les écarts ont été levés à la main par variantes (2 à 7 compilations par point).

## Points à vérifier (agent principal)

1. `symbols/proofs.csv` : 5 adresses nouvelles (8C06C5D8, 8C06E1EC, 8C14BFE8, 8C212BC0, 8C092138).
2. Globales sans ligne dans `symbols/globals.csv` : `boss1_dragon_emerge_attack` 8C2901BC
   (AttackDesc : type, puissance 10, rayon 25, paramètres), `boss1_dragon_dive_gravity` 8C2901B8,
   `boss2_tunnel_color_alt` 8C320E98 (globals.csv donne `boss2_tunnel_colors` f32[8][4] : la
   preuve exige un symbole propre pour la huitième entrée), `word_select_strings` 8C341914 (pool de
   chaînes du fichier ; `str_sp_lv_dot` 8C341975 en est l'élément +97).
3. 8C042EB4, 8C043034, 8C043108 (`TObjBoss2Tunnel_profile_*` dans functions.csv) : `this` est le
   sous-objet +0x6C (`TObjBoss2TunnelPart`), pas le tunnel (P4.29). Le nom de classe est à revoir.
4. Classes et membres déclarés : `TObjBoss1Rock` (ctor 8C07CC74, 0x58 octets, parent, position,
   vitesse), `TObjBoss2Dust` (ctor 8C1B0F50, 0x34 octets), `TBoss2TunnelDoorOpen` (constructeur
   inline : `frame_count` et `door_offset` à 0), `TWindowDD_WS_Word::get_scroll` 8C216218,
   `rect_anim_frames` +0x58, `TWindowDD::run_task` slot 1.
5. Rôles des champs du dragon dans la plongée : +0x848 vitesse horizontale, +0x84C vitesse initiale,
   +0x850 vitesse verticale, +0x854 freinage, +0x870 choc fait, +0x840 vitesse de vrille (noms
   actuels `travel_dist`, `travel_radius`, `f_0850`, `f_0854`, `f_0870`, `target_angle`).
6. `state_emerge` réutilise +0x848 comme vitesse verticale et +0x84C comme décélération.

## Auto-contrôle (graine 2026)

25 affirmations vérifiables (correspondances, valeurs de pool, symboles, états des fichiers),
20 tirées par `random.seed(2026)` puis `random.sample`, relues contre l'image et les sources par
script : **20/20** conformes.
