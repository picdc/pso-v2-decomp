# 234 — Artifices des preuves, lot 4 (phase 130)

_Chantier de `specs/129-near-11/`, US3, lot 4. Sous-agent ; l'agent principal intègre. 2026-12-09._

But : retirer les artifices signalés des `@addr` (lectures mortes `&x;` et `(void)x;`, écritures mortes,
structures à un champ, aides qui rendent une constante, `volatile` hors matériel) et les remplacer par des formes
ordinaires qui gardent la correspondance. Aucune `@addr` perdue.

Fichiers exclus : ceux des lots 1 et 2, et les fichiers SHC qui portent une `// near` (lot 3).

Brouillon durable : `../scratch/p130/lot4/` (scripts `inventory.py`, `strip.py`,
`mk.py`, `try.sh` ; recensement `inventaire.tsv` ; formes essayées).

## Bilan

| Mesure | Valeur |
|---|---:|
| Artifices recensés dans les `@addr` du lot | **83** (SHC 16, mwshc 67) |
| Artifices retirés | **23** (SHC 7, mwshc 16) |
| Artifices gardés | **60** (dont les 3 compteurs `volatile` d'attente, admis) |
| Fonctions dont la preuve change | 18 (aucune `@addr` perdue) |
| Fichiers de preuve modifiés | 16 |
| `tools/run_proofs.sh` sur les fichiers touchés | 16 fichiers, 0 échec |
| `tools/check_proofs_symbols.py` | 0 contradiction |
| Patterns versés | P9.1520 à P9.1525, P8.2940 à P8.2942 |
| `permute.py` | 49 fonctions, 2 min 30 à 5 min chacune (au plus trois tours, 12 min 30 par fonction) ; sous le plafond de 30 min |
| Variantes écrites à la main | ~190 au total, au plus ~15 par fonction ; balayages : 93 (`caseD_f`), 100 (aide `entity_valid_pair`), 32 (`ssl_heap_free`), 12 (`tech_collect_targets_pvp`) |

Auto-contrôle (graine 2026) : 20 entrées du recensement tirées au hasard, relues dans le code (artifice présent
ou retiré, `@addr` présente) : **20/20** (trois signalées par le script parce que mon commentaire nomme l'ancien
artifice, relues à la main : justes).

Fichiers modifiés : `tests/mwshc/shc/` : `ask_candidates.c`, `ask_cmd.c`, `ask_sysdic.c`, `dricas_alloc.c`,
`dricas_fstream.c`, `dricas_heap.c`, `ppp_iphdr.c` ; `tests/mwshc/units/` : `TBoss1Dragon.cpp`, `TCameraCtrl.cpp`,
`TItemProUnit.cpp`, `TObjEneLappy.cpp`, `TObjTombstone.cpp`, `TObjWarpBoss_8C1E7C88.cpp`, `TPlayerBattleCtrl.cpp`,
`TTecPlayerInfluence.cpp`, `TWindowHelpItem.cpp` ; `docs/45-codegen-patterns.md` (plages P9.1520-P9.1525 et
P8.2940-P8.2942, index rapide).


## Méthode

1. Recensement par `scripts/inventory.py` : lignes de code (pas les commentaires) des fichiers du lot qui portent
   `&x;`, `(void)x;`, `if (0)`, une structure à un champ, un `volatile` local, une expression nue, ou un
   commentaire « morte », « artifice », « registres seulement ». Chaque ligne est rattachée à l'étiquette qui la
   précède ; les aides en ligne sont rattachées à la fonction qui les appelle (relu à la main). Faux positifs
   écartés : structures à deux champs ou plus (`argb`, `e { model, texlist }`, `CONTEXT`, `AT_*param`), lectures
   de registres matériels (`SCFRDR2;`), `errno` et registres `volatile`.
2. Mesure de la forme saine : `scripts/strip.py` retire l'artifice (structure remplacée par la locale simple) ;
   `tools/mw_compare.py` sur la copie.
3. Essais à la main (copie convertie P9.1460, ordre et portée des déclarations, `register`, tests joints,
   retour anticipé, copies dans des locales), puis `tools/permute.py` depuis la forme saine : 2 min 30 par
   fonction mwshc (`--jobs 1`, quatre en parallèle), 3 à 5 min par fonction SHC. Chaque résultat est réduit
   au seul changement utile et relu pour le sens.

## Recensement et résultat

« Saine » : écart mesuré sans l'artifice (octets, `tools/mw_compare.py`). « perm. » : meilleur écart de
`tools/permute.py` depuis la forme saine (2 min 30 mwshc, 3 à 5 min SHC ; second tour de 5 min sur les plus
proches). Les aides en ligne sont rattachées à la fonction qui les appelle.

### SHC (`tests/mwshc/shc/`)

| Fichier | Adresse | Fonction | Artifice | Saine | Résultat |
|---|---|---|---|---:|---|
| ask_candidates.c | 8C1F448C | ask_candidate_text_codes | `&out;` | 4 | **retiré** : `for (n = 0;;)` (P9.1524) |
| ask_cmd.c | 8C1F5C4E | caseD_f | `&n;` | 196 | **retiré** : `register` sur `dst`, `src`, `d` (P9.1525 ; balayage de 93 jeux) |
| ask_sysdic.c | 8C1F7FE4 | ask_dic_lookup_exact | `&k;` | 167 | **retiré** : `p = key; k = p;` (P9.1523, permute 2 essais) |
| dricas_alloc.c | 8C230194 | ssl_malloc | `&size;` | 26 | **retiré** : `unsigned int size` (P9.1520) |
| dricas_fstream.c | 8C239CF0 | fstream_select | `&s;` | 147 | **retiré** : `unsigned int s` passé à l'appel (P9.1520) |
| dricas_fstream.c | 8C239D96 | fstream_write | `&fd;` | 28 | gardé : copie `unsigned` 6 (ordre des deux rangements), 9 variantes, permute 3 + 4 min : 5 |
| dricas_heap.c | 8C239B7A | ssl_heap_free | `f = prev + 2` (écriture morte) | 13 | **retiré** : `f` lu dans le test, `prev + f->n` (P9.1521) |
| dricas_heap.c | 8C239B7A | ssl_heap_free | `e = prev + 1` (écriture morte) | 7 | gardé : 32 jeux d'usages de `e`/`f` (`e` lu : 7), permute 3 + 4 min : 7 |
| hitachi_libc_fmtin.c | 8C12D414 | fmtin_scan_float | deux `switch (in->f1) { default: … }` | 152 | gardé : `case 'L'` ajouté 202, `if/else` identiques 200, permute 3 min : 46 |
| ppp_iphdr.c | 8C1FC53C | PP_ntohip | `if (0) *bpp = bp;` | 7 | **retiré** : copie `raw = hp->fl_offs` avant `Htons(raw)` (P9.1522, permute 38 essais) |
| dricas_memfile.c | 8C232282 | ssl_castore_open | aide `fd_min()` qui rend 0 (P9.946) | 4 | gardé : `< 0L`, `0 >`, `<= -1` (change l'objet), tests de `mode` (6 formes), permute 3 + 4 min : 4 |
| dricas_random.c | 8C233BBC | ssl_random_digest | aide `digest_key_len()` qui rend 4 (P9.946) | 2 | gardé : `4`, `4L`, `sizeof(sha.digest[0])`, locale `n = 4`, ordre des locales (2 à 61), permute 3 + 4 min : 2. `digest_key()` n'est pas une constante (accesseur) |
| sh4scif.c | 8C23C114 | scif_open | `volatile Sint32 i` (attente) | 66 | gardé : attente matérielle admise (voir plus bas) |
| mdm_scif_isr.c | 8C2063AC | scif_set_baud_rate | `volatile int i` (attente) | 34 | gardé : idem |
| mdm_scif_hw.c | 8C206228 | mdm_scif_hw_init | `volatile int i` (attente) | 215 | gardé : idem |

Hors champ, signalé : `ask_sysdic.c` garde `&klen;` dans `ask_sysdic_lookup` 8C1F7D88, qui est une `// doublon`
(prouvée par NETSDK104), pas une `@addr`. Faux positifs écartés : `SCFRDR2;` (lecture de registre qui vide la file,
`scif_bri_handler`, `db_serial_isr_break`), `errno` et registres `volatile`, `extern struct { char text[24]; }`
(P9.885), structures de paramètres à un champ de l'API TCP (`AT_*param`, types d'interface, pas des locales).

### mwshc (`tests/mwshc/units/`)

| Fichier | Adresse | Fonction | Artifice | Saine | Résultat |
|---|---|---|---|---:|---|
| TBoss1Dragon.cpp | 8C06718C | pick_fireball_target | 2 structures à un champ (`s_m`, `s_j`) | 30 | **retirées** : `m` dans le `else`, `j` dans la boucle, `pa` en tête (P8.2940 ; permute 1 octet puis réduit) |
| TObjWarpBoss_8C1E7C88.cpp | 8C1EC938 | sub6x47_handler | 3 structures à un champ (`s_lv`, `s_idx`, `l2`) | 22 à 29 | **retirées** : ordre et portée des déclarations (P8.2940 ; permute 109 essais) |
| TTecPlayerInfluence.cpp | 8C0B6120 | tech_collect_targets_pvp | 2 structures à un champ (`l`, `l2`) | 10 à 17 | **retirées** : `n` dans le bloc, `b` dans la boucle, `i` en tête (P8.2940 ; permute, second tour) |
| TCameraCtrl.cpp | 8C0A207C | camera_cycle_target_player | `{ (void)pd; return; }` | 288 | **retiré** : zones 15 et 0 testées par `||` (P8.2941) |
| TPlayerBattleCtrl.cpp | 8C24D6DC | hot_eye_line_record_target | `{ (void)target; return; }` | 40 | **retiré** : un seul `if (… || … || …) return;` (P8.2941) |
| TObjTombstone.cpp | 8C252A1C | cmode_grave_rates_set | 2 × `{ (void)sum; return; }` | 98 / 39 | **retirés** : `if (!(tests) || sum > 1.0f) return;` par groupe (P8.2941) |
| TObjWarpBoss_8C1E7C88.cpp | 8C1E978C | sub6x3E_handler | `{ (void)m; return; }` | 143 | **retiré** : deux tests joints par `||` (P8.2941) |
| TObjEneLappy.cpp | 8C0516EC | on_death | `(void)phase;` | 82 | **retiré** : `return;` en fin de bloc, `if (phase != 5)` sans `else` (P8.2941) |
| TPlayerBattleCtrl.cpp | 8C24F1F8 | battle_compute_rankings | `(void)p->team_number;` | 6 | **retiré** : `long t = p->team_number;` (P8.2942 ; permute 75 essais) |
| TWindowHelpItem.cpp | 8C1D74F8 | show_mag_stats_page | `(void)l;` | 6 | **retiré** : copie `WindowPart *w = l;` au bloc `q[12]` (P8.2942 ; permute 158 essais) |
| TItemProUnit.cpp | 8C17BBBC | get_item_data | `(void)k;` | 0 | **retiré** : inutile (MATCH sans rien) |
| TItemProUnit.cpp | 8C17BAE0 | update_equipped | `(void)f;` | 5 | gardé : 6 formes (copies, test inversé) 5 à 24 ; permute 2 min 30 + 5 min : 5 |
| TNpcPlayer.cpp | 8C11133C | TNpcPlayer_send_attack | `(void)c->attack_b;` | 42 | gardé : 5 copies (2 au mieux, `long a = c->attack_a; if (c->attack_b != a)`) ; permute 2 tours : 2 |
| TItemLoad.cpp | 8C193D60 | TItemAfsReader::start | `(void)m_sectors;` | 5 | gardé : permute 2 tours : 5 |
| TObjEneGyaranzo.cpp | 8C108AF0 | constructeur | `(void)motion_table;` | 4 | gardé : ordre d'un littéral du réservoir ; permute 2 tours : 4 |
| TObjEneBm3FlyNest.cpp | 8C0596F8 | target_has_room | expression nue `child_count;` | 4 | gardé : permute 2 tours : 4 ; copie de `child_count` dans une locale non essayée (la boucle relit le champ après des appels : sens incertain) |
| TObjEneMe1Canadin.cpp | 8C093D80 | state_strafe | `(void)state_step; (void)attack_timer;` | 6 / 4 | gardé : permute 2 tours : 6 |
| TObjEneDf2Bringer.cpp | 8C0F491C | TObjEneDf2Bringer_load_assets | structure à un champ (`l.p`) | 20 | gardé : 13 placements de `p` (10 au mieux, déclaré juste avant la boucle) ; permute 2 tours : 10 |
| TCameraEditor.cpp | 8C0A46F0 | find_nearest_camera_set | structure à un champ (`l.end`) | 18 | gardé : 8 places de la déclaration, `const`, `register`, indice, compteur (18 à 202) ; permute 2 tours : 18 |
| TObjWarpBoss_8C1E7C88.cpp | 8C1EB5B0 | TObjPlayer::v78 | structure à un champ (`l.a`) | 15 | gardé : permute 2 tours : 15 |
| TObjWarpBoss_8C1E7C88.cpp | 8C1EAADC | player_phase_attack1_local_update | `(void)fl;` | 151 | gardé : `*fl & 1`, copie `f = *fl`, `== 0` (151 à 153) ; permute 2 tours : 15 |
| TObjWarpBoss_8C1E7C88.cpp | 8C1EBDB4 | player_phase_attack2_local_update | `(void)fl;` | 151 | gardé : même code que 8C1EAADC ; permute 2 tours : 15 |
| TOAttackableCol.cpp | 8C2630E4 | sub6x91_handler | `(void)o->hits_left;` | 16 | gardé : permute 2 tours : 16 |
| TOVS2Wall01.cpp | 8C25809C | sub6x86_handler | `(void)e->wall_hp;` | 16 | gardé : 10 formes (copies `long`/`short`, test inversé, `+ 0`) 16 à 382 ; permute 2 tours : 16 |
| TObjEnePackBase_8C0E3A94.cpp | 8C0E404C | update_idle | `(void)q->turn_speed;` | 26 | gardé : 4 copies (163 à 166) ; permute : 21 ; second tour 5 min : 21 |
| TObjEneSlimeOne.cpp | 8C0F88D0 | init_enemy_params | `(void)center.x;` | 20 | gardé : permute : 20 ; second tour 5 min : 20 |
| TObjEneSlimeOne.cpp | 8C0FB908 | TObjEneSlimeTailAttack (constructeur) | 2 × `(void)parent_slime;` | 18 / 24 | gardé : permute : 42 (les deux retirées) ; second tour 5 min : 42 |
| TObjGrass.cpp | 8C04CA48 | constructeur | `(void)entry_param6;` | 22 | gardé : permute : 22 ; second tour 5 min : 22 |
| TPhotonYoulla.cpp | 8C174C54 | constructeur | `(void)prev_motion;` | 23 | gardé : permute : 23 ; second tour 5 min : 23 |
| TWindowDuelResult.cpp | 8C259A58 | page1_build | `(void)a->flags;` | 24 | gardé : permute : 24 ; second tour 5 min : 19 |
| TBoss1Dragon.cpp | 8C065F80 | constructeur | `(void)motion_index;` | 24 | gardé : permute : 24 ; second tour 5 min : 24 |
| TObjEneBm3FlyNest.cpp | 8C057FDC | constructeur | `(void)pos.y; (void)motion_index;` | 28 / 28 | gardé : permute : 28 ; second tour 5 min : 28 |
| TObjEneSaver.cpp | 8C0BC898 | constructeur | 2 × `(void)motion_index;` | 28 / 34 | gardé : permute : 34 ; second tour 5 min : 34 |
| TObjEneShark.cpp | 8C0371E0 | constructeur | `(void)motion_table; (void)variant_params;` | 442 / 442 | gardé : permute : 34 ; second tour 5 min : 34 |
| TObjEneDarkGunner.cpp | 8C0790B4 | constructeur | `(void)motion_table; (void)motion_index;` | 31 / 6 | gardé : permute : 37 ; second tour 5 min : 37 |
| TBoss3VoloptHiraisin.cpp | 8C150810 | init | `(void)motion_table;` | 52 | gardé : permute : 40 ; second tour 5 min : 40 |
| TObjEneBeast.cpp | 8C0E54AC | constructeur | `(void)motion_table; (void)variant_params;` | 31 / 31 | gardé : permute : 51 (les deux retirées) |
| TObjEneMoja.cpp | 8C038448 | constructeur | `(void)motion_table; (void)motion_index; (void)variant_params;` | 52 / 6 / 412 | gardé : permute : 62 |
| TObjEneDimedian.cpp | 8C0E614C | constructeur | `(void)motion_table; (void)variant_params;` | 677 / 677 | gardé : permute : 434 |
| TEffFreeze.cpp | 8C178634 | constructeur | `(void)frozen_entity;` | 332 | gardé : permute : 286 |
| TOMineIcon01.cpp | 8C13DF34 | constructeur | `(void)mine_texlist;` | 51 | gardé : 3 formes (`phase = 0` déplacé, copie) 51 à 290 ; permute : 51 |
| TOMineIcon04.cpp | 8C13E7D0 | constructeur | `(void)mine_texlist;` | 51 | gardé : permute : 51 |
| TTcpSocket.cpp | 8C0105B4 | resolve_domain | `(void)c0;` | 218 | gardé : permute : 112 |
| lobby_sync_clock_from_rtc.cpp | 8C088000 | lobby_sync_clock_from_rtc | `(void)base;` | 228 | gardé : permute : 149 |
| TItemMag.cpp | 8C07E128 | mag_cast_support_technique | écriture morte `t.count = 0;` | 85 | gardé : 6 formes (`n + 1`, `++`, `+= 1`, ajout par `t.slots[t.count]`) 85 à 139 ; permute : 49 |
| TObjEneDD_ST_8C05C01C.cpp | 8C05C54C, 8C05C638 | aide `entity_valid_pair` | 2 structures à un champ | 39 / 42 | gardé : 100 jeux types × ordres (aucun MATCH), 5 formes (retours, bloc) : 23 au mieux |
| TObjHashiBase.cpp | 8C11A6C8, 8C11A8CC, 8C11AAF4 | constructeurs en ligne de `TObjHashi*` (dans `*_create`) | 3 × `(void)X_model->entry->object;` | 15 / 17 / 29 | gardé : 5 formes (pointeur `entry`, `model`, copie de l'objet, ordre) : 15 au mieux |
| TWindowChallengeResult.cpp | 8C259390 | aide `append_time` (dans le constructeur) | `(void)m; (void)s;` | 79 / 167 | gardé : 5 formes (ordre, `r - m * 60`, appels directs) : 105 au mieux |

Hors champ (pas des `@addr`) : structures et lectures mortes des `// near` `TNpcPlayer_choose_attack` 8C10DB58,
`TObjEneBalClawBody` 8C124EC4 (trois `(void)`) et `TObjEneNanoDrago` 8C0BFBC8 (deux `(void)`).

## Compteurs d'attente `volatile int i`

Les trois boucles `for (i = 0; i < 0x80000; i++) ;` (`scif_open`, `scif_set_baud_rate`, `mdm_scif_hw_init`) ne
passent pas sans `volatile` : la boucle vide disparaît (66, 34 et 215 octets). `&i;` à la place donne MATCH
(P8.2762) mais c'est lui-même un artifice. Aucune forme ordinaire sans `volatile` : je les garde comme attentes
matérielles admises. Une attente active par un compteur `volatile` est d'ailleurs l'idiome courant des pilotes.

## Patterns versés

- SHC : P9.1520 (copie `unsigned` d'un paramètre passée à l'appel), P9.1521 (écriture « morte » qui devient une
  lecture par le pointeur), P9.1522 (copie d'un champ au lieu de `if (0)`), P9.1523 (copie en deux temps d'un
  paramètre pointeur), P9.1524 (`for (n = 0;;)`), P9.1525 (`register` sur d'autres locales).
- mwshc : P8.2940 (locale de bloc au lieu d'une structure à un champ), P8.2941 (tests joints au lieu de
  `{ (void)x; return; }`), P8.2942 (copie d'un champ au lieu de `(void)p->f;`).
- Lignes ajoutées à l'index rapide pour chacun.

## Points à trancher

- `ask_sysdic.c` 8C1F7FE4 : `p = key; k = p;` est une copie ordinaire mais sans raison visible dans la source ;
  elle remplace un `&k;` signalé. À garder ainsi (règle : « copies dans des locales qui orientent les registres :
  formes ordinaires »).
- `TWindowHelpItem.cpp` 8C1D74F8 : la copie `WindowPart *w = l;` est dans le bloc `q[12]`, pas là où était la
  lecture morte (bloc `q[9]`) : même statut que ci-dessus.
- Les lectures `(void)motion_table;`, `(void)motion_index;`, `(void)variant_params;` des constructeurs d'ennemis
  (P8.2240, P8.2167 ; 16 constructeurs) restent : l'écart sans elles va de 4 à 677 octets et `permute.py` ne
  trouve rien. Leur place commune laisse penser à une aide en ligne de la classe de base qui relit le champ ;
  piste non vérifiée.

