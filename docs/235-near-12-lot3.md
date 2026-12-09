# 235 — Artifices restants, lot 3 (phase 131)

_Chantier de `specs/130-near-12/`, US3, lot 3. Sous-agent ; l'agent principal intègre. 2026-12-09._

But : chercher la cause commune des lectures mortes `(void)motion_table;`, `(void)motion_index;`,
`(void)variant_params;` des constructeurs d'ennemis (P8.2240, P8.2167), puis des autres artifices de
l'inventaire de la phase 130 (docs/234-near-11-lot4.md), et les retirer quand une forme ordinaire garde
l'octet. Aucune `@addr` perdue.

Brouillon durable : `../scratch/p131/lot3/` (scripts `v.sh`, `rl.sh`,
`repl.py`, `dd.sh`, `mkperm.py`, `runperm.sh` ; `inventaire.tsv`, `mesure_saine.tsv`, `files.txt`).

## Bilan

| Mesure | Valeur |
|---|---:|
| Artifices recensés dans les `@addr` du lot (hors faux positifs) | **44** |
| Artifices retirés | **5** (4 lectures mortes, 1 écriture morte) |
| Formes dénaturées remplacées sans artifice en moins | 1 (`TObjEneSaver` : double écriture de `dest`) |
| Fonctions dont la preuve change | 6 (aucune `@addr` perdue) |
| Fichiers de preuve modifiés | 6 |
| `tools/run_proofs.sh` sur les fichiers touchés | 6 fichiers, 0 échec |
| Patterns versés | P8.3000 à P8.3003 |
| `permute.py` | 20 fonctions, 5 min chacune (`--types` sur 16), 8 min sur 8C05C54C : aucun gain |
| Variantes écrites à la main | ~170 au total, au plus ~25 par fonction (Gyaranzo, Dragon, Saver : hypothèses de la cause commune) ; balayage de chaînes : 11 constructeurs, 9 fusions |

**Cause commune des lectures des constructeurs.** Il n'y a pas d'aide en ligne commune : mwshc déplie les aides
en ligne sans trace (setter, enveloppe de l'appel suivant, aide membre vide, wrapper de `set_motion` : écart
inchangé). Une lecture morte n'agit que comme nœud évalué puis jeté : `(void)(x != 0);`, `use(x);` (aide vide qui
prend le champ en argument), `x = x;` et, pour `motion_index`, `(void)this;` donnent le même octet. Deux causes
naturelles trouvées pour des voisines :

1. **Affectation chaînée C++** (P8.3003) : `prev_pos = move_origin = dest = pos;` au lieu de la double écriture
   `*d = *p; move_origin = *p; *d = *p; prev_pos = *p;`. En C++, `a = b` est une lvalue relue. Les lectures de
   `TOMineIcon01`, `TOMineIcon04`, `TObjGrass` et `init_enemy_params` (`TObjEneSlimeOne`) tombent.
2. **Constructeur en ligne d'un type local** (P8.3000) : l'écriture morte `t.count = 0;` de
   `mag_cast_support_technique` est le constructeur `TechTargets() { count = 0; }` déjà déclaré par
   `TTecReverser.cpp` et `TTecResta.cpp`.

Les 16 constructeurs à `motion_table`/`motion_index`/`variant_params` ont déjà la chaîne (ou n'ont pas de copie
de `pos`) : leurs lectures restent. L'effet dépend du bloc qui suit, pas du schéma commun : les frères prouvés
sans lecture (`TPhotonEstlla` 8C164C08, `TObjEneBm3Fly`, `TBoss2DeRolLe`) ont le même enchaînement.

Auto-contrôle (graine 2026) : 20/20 (voir la fin).

Fichiers modifiés : `tests/mwshc/units/TItemMag.cpp`, `TOMineIcon01.cpp`, `TOMineIcon04.cpp`, `TObjGrass.cpp`,
`TObjEneSlimeOne.cpp`, `TObjEneSaver.cpp` ; `docs/45-codegen-patterns.md` (P8.3000 à P8.3003, lignes du tableau
des artifices) ; ce document.

## Fichiers du lot

Fichiers de l'inventaire de la phase 130 qui portent encore un artifice, hors lots 1 et 2 et hors
`tests/mwshc/shc/` (`files.txt` du brouillon) : `lobby_sync_clock_from_rtc.cpp`, `TBoss1Dragon.cpp`,
`TBoss3VoloptHiraisin.cpp`, `TCameraCtrl.cpp`, `TCameraEditor.cpp`, `TCineCtrl.cpp`, `TDeadSpot.cpp`,
`TEffFreeze.cpp`, `TItemLoad.cpp`, `TItemMag.cpp`, `TItemProUnit.cpp`, `TItemWpnOnRocketPunch.cpp`,
`TItemWpnRocketPunch.cpp`, `TOAttackableCol.cpp`, `TObjCMAssignMenu.cpp`, `TObjEneBeast.cpp`,
`TObjEneBm3FlyNest.cpp`, `TObjEneDarkGunner.cpp`, `TObjEneDD_ST_8C05C01C.cpp`, `TObjEneDf2Bringer.cpp`,
`TObjEneDimedian.cpp`, `TObjEneGyaranzo.cpp`, `TObjEneLappy.cpp`, `TObjEneMe1Canadin.cpp`, `TObjEneMoja.cpp`,
`TObjEnePackBase_8C0E3A94.cpp`, `TObjEneSaver.cpp`, `TObjEneShark.cpp`, `TObjEneSlimeOne.cpp`, `TObjGrass.cpp`,
`TObjHashiBase.cpp`, `TObjTombstone.cpp`, `TOMineIcon01.cpp`, `TOMineIcon04.cpp`, `TOVS2Wall01.cpp`,
`TParticleAttract.cpp`, `TPhotonYoulla.cpp`, `TPlayerBattleCtrl.cpp`, `TTcpSocket.cpp`,
`TTecPlayerInfluence.cpp`, `TWindowChallengeResult.cpp`, `TWindowDuelResult.cpp`, `TWindowHelpItem.cpp`,
`vt8C271C98.cpp` (tous dans `tests/mwshc/units/`).

## Tableau par artifice

« Sans » : écart sans l'artifice (octets, `tools/mw_compare.py`), mesuré au début de la phase sur la forme de la
preuve. « perm. » : `tools/permute.py` 5 min depuis la forme saine (`--types` pour les constructeurs et sept
autres). Les écarts de la phase 130 non remesurés sont repris de docs/234-near-11-lot4.md (même source).

| Fichier | Adresse | Artifice | Résultat | Sans |
|---|---|---|---|---:|
| TItemMag.cpp | 8C07E128 | écriture morte `t.count = 0;` | **retiré** : constructeur en ligne `TechTargets() { count = 0; }` (P8.3000) | 85 |
| TOMineIcon01.cpp | 8C13DF34 | `(void)mine_texlist;` | **retiré** : `prev_pos = move_origin = dest = pos;` (P8.3003) | 51 |
| TOMineIcon04.cpp | 8C13E7D0 | `(void)mine_texlist;` | **retiré** : idem (P8.3003) | 51 |
| TObjGrass.cpp | 8C04CA48 | `(void)entry_param6;` | **retiré** : idem (P8.3003) | 22 |
| TObjEneSlimeOne.cpp | 8C0F88D0 | `(void)center.x;` | **retiré** : `prev_pos = spawn_pos = effect_pos = pos;` (P8.3003) | 20 |
| TObjEneSaver.cpp | 8C0BC898 | 2 × `(void)motion_index;` | gardés ; chaîne de `pos` appliquée (double écriture retirée) ; chaînes de zéros : 34 ; perm. 34 | 28 / 34 |
| TObjEneGyaranzo.cpp | 8C108AF0 | `(void)motion_table;` | gardé : 25 variantes (P8.3001), perm. 4 | 4 |
| TObjEneMoja.cpp | 8C038448 | `(void)motion_table; (void)motion_index; (void)variant_params;` | gardés : `(void)(x != 0)` équivalent ; setter, copie, `set_motion(this, motion_index = 0)` (498) ; perm. 62 | 52 / 6 / 412 |
| TObjEneBeast.cpp | 8C0E54AC | `(void)motion_table; (void)variant_params;` | gardés : chaîne inverse 765 ; perm. 51 | 31 / 31 |
| TObjEneDarkGunner.cpp | 8C0790B4 | `(void)motion_table; (void)motion_index;` | gardés : chaînes des quatre copies 592 à 742 ; perm. 37 | 31 / 6 |
| TObjEneShark.cpp | 8C0371E0 | `(void)motion_table; (void)variant_params;` | gardés : chaîne inverse 856 ; perm. 34 | 442 / 442 |
| TObjEneDimedian.cpp | 8C0E614C | `(void)motion_table; (void)variant_params;` | gardés : chaîne inverse 671 à 812 ; perm. de la phase 130 : 434 | 677 / 677 |
| TObjEneBm3FlyNest.cpp | 8C057FDC | `(void)pos.y; (void)motion_index;` | gardés : `center.y = pos.y; center.y += 20` (625), `20 + pos.y`, copie `y` (28) ; perm. 28 | 28 / 28 |
| TBoss1Dragon.cpp | 8C065F80 | `(void)motion_index;` | gardé : `(void)this;` équivalent ; aides en ligne (5 formes), prototypes (4), `set_motion(this, motion_index = 0)` (1 499) ; perm. 24 | 24 |
| TBoss3VoloptHiraisin.cpp | 8C150810 | `(void)motion_table;` | gardé : perm. 47 (sans retenir : forme non relue) | 52 |
| TPhotonYoulla.cpp | 8C174C54 | `(void)prev_motion;` | gardé : retour de `set_motion` (3 types) ; perm. 23 | 23 |
| TEffFreeze.cpp | 8C178634 | `(void)frozen_entity;` | gardé : `(frozen_entity = e)->entity_id`, `e->entity_id` (399) ; chaînes `scale`/`color` neutres | 332 |
| TObjEneSlimeOne.cpp | 8C0FB908 | 2 × `(void)parent_slime;` | gardés : `(parent_slime = owner)->…` (103), `owner->…` (283), doubles écritures de `motion_table`/`motion_list` fusionnées (277 à 280 ; elles sont dans l'image) | 18 / 24 |
| TObjHashiBase.cpp | 8C11A6C8 (8C11A8CC, 8C11AAF4) | 3 × `(void)X_model->entry->object;` | gardés : accesseurs `object(0)` (131), pointeur d'entrée (109), ordre inversé (17) | 15 / 17 / 29 |
| TItemProUnit.cpp | 8C17BAE0 | `(void)f;` | gardé : aide existante `raise(factor)` (5 et 18), `factor > s->factor` (5) ; perm. 5 | 5 |
| TItemLoad.cpp | 8C193D60 | `(void)m_sectors;` | gardé : aide en ligne `read(buf)` (3 formes), `char *` du tampon (5) ; perm. 5 | 5 |
| TOAttackableCol.cpp | 8C2630E4 | `(void)o->hits_left;` | gardé : `long *h = &o->hits_left` (14), copies et test inversé (16 à 221) ; perm. 16 | 16 |
| TOVS2Wall01.cpp | 8C25809C | `(void)e->wall_hp;` | gardé : perm. 16 | 16 |
| TObjEneBm3FlyNest.cpp | 8C0596F8 | expression `child_count;` | gardé : perm. 4 | 4 |
| TObjEneDD_ST_8C05C01C.cpp | 8C05C54C, 8C05C638 | 2 structures à un champ (aide `entity_valid_pair`) | gardées : aide imbriquée de l'unité 14, avec copie `TObjEnemy *t = target_entity;` 9 (P8.3002) ; perm. 8 min : 9 | 39 / 42 |
| TCameraEditor.cpp | 8C0A46F0 | structure à un champ `l.end` | gardée : indice comme la boucle voisine 8C0A4624 (170), locale `end` (18) | 18 |
| TObjEneDf2Bringer.cpp | 8C0F491C | structure à un champ `l.p` | gardée (non repris) | 20 |
| TObjEneMe1Canadin.cpp | 8C093D80 | `(void)state_step; (void)attack_timer;` | gardés (non repris) | 6 / 4 |
| TObjEnePackBase_8C0E3A94.cpp | 8C0E404C | `(void)q->turn_speed;` | gardé (non repris) | 26 |
| TWindowDuelResult.cpp | 8C259A58 | `(void)a->flags;` | gardé (non repris) | 24 |
| TWindowChallengeResult.cpp | 8C259390 | `(void)m; (void)s;` (aide `append_time`) | gardés : `m` et `s` calculés en tête (75), autres ordres (151, 224) | 79 / 167 |
| TTcpSocket.cpp | 8C0105B4 | `(void)c0;` | gardé (émet le `exts.b` de l'image, P8.2241 ; non repris) | 218 |
| lobby_sync_clock_from_rtc.cpp | 8C088000 | `(void)base;` | gardé (non repris) | 228 |

Faux positifs de l'inventaire (pas des artifices) : unions `argb` (`TCineCtrl`, `TObjCMAssignMenu`, `TParticleAttract`,
`vt8C271C98`), copies `ty`/`tz` de `TDeadSpot` 8C107B18 (copies ordinaires), commentaire de `TObjEneLappy`
8C0516EC (artifice retiré en phase 130).

Hors inventaire, signalés :

- `TItemWpnRocketPunch.cpp` 8C24AFB0 et `TItemWpnOnRocketPunch.cpp` 8C25D010 : structure à **deux** champs
  `struct { void *model, *texlist; } e;` (forme pour les registres, interdite pour une forme nouvelle). Sans elle,
  locales simples : 5 octets (r1/r3 permutés). Gardée ; à trancher.
- `TObjEneSlimeOne.cpp` 8C0F8BB0 et 8C0F8E48 : `(void)(f != 0);` sur un pointeur de fonction membre. Ce n'est pas
  une lecture sans code : l'image appelle `__ptmf_test` (8C18EC64) et jette le résultat. Sans elle : 253 et 58 ;
  `if (f) (this->*f)();` : 244 et 39. Gardée.
- Doubles écritures par pointeur `*d = *p; X = *p; *d = *p; Y = *p;` dans d'autres preuves (`TBoss4Type2`,
  `TBoss4Type3`, `TBoss4Uro`, `TObjEnePanarms`, `TObjEnePanBARA`, `TObjNpcBringer`, `TObjNpcLappy`,
  `TObjNpcMoja`, `TOCtrlDubchik`, `TOMine`, `TOTrapAncient01`, `TOTrapAncient02R`, et `TBoss4Type1`,
  `TObjEneDubchik` des lots 1 et 2) : la chaîne P8.3003 est la forme naturelle probable. Mesuré sur une copie :
  les 13 premiers restent identiques avec la chaîne (toutes leurs fonctions MATCH) ; `TObjEneDubchik` a une autre
  forme (`*pp = *p`). Hors de mon lot : non touchés.

## Hypothèses testées pour la cause commune (P8.3001)

Sur Gyaranzo (4 octets), Dragon (24), Saver (34), Moja (62), Youlla (23) :

| Hypothèse | Forme | Résultat |
|---|---|---|
| aide en ligne qui range le champ | `set_motion_table(t)`, avec ou sans `return motion_table = t` | inchangé |
| aide en ligne qui enveloppe l'appel suivant | `init_battle_params(s, a, r)`, `set_motion(k)`, `start_motion(0)` | inchangé ou pire (1 499) |
| aide membre vide ou statique vide | `noop();`, `snoop(this);` | inchangé |
| fonction membre au lieu d'`extern "C"` | `alloc_spheres(…)`, `set_motion(k)` (`@sym` mutilé) | inchangé |
| paramètre de l'aide inutilisé | `use(motion_table);` avec `void use(void *) {}` | **MATCH** (équivaut à `(void)x;`) |
| membres dans la classe de base | champs `+0x20` à `+0x118` déplacés dans `TObjEnemyCustom` | inchangé |
| sous-objet | paire `motion_table`/`motion_list` en structure | inchangé |
| types | `char *`, `long[]`, `&g[0]`, prototypes `TObject *`/`TObjEnemy *`, retour de `set_motion` | inchangé |
| copie dans une locale | `void *t = …; motion_table = t;`, `TObjEnemy *e = this;` | inchangé (propagée) |
| affectation dans l'argument | `set_motion(this, motion_index = 0)` | pire (366 à 1 499 : C++ relit le champ) |
| constructeur ou `operator=` de `Vec3f` | `Vec3f() {}`, `operator=` en ligne | pire (39, 621) |
| macro de vérification | `(void)(x != 0);`, `(void)(x >= 0);` | MATCH, mais indiscernable de `(void)x;` |
| chaînes d'affectations voisines | 11 constructeurs, toutes les paires `A = X; B = X|A;` | aucun gain |

## Impasses

- Les lectures des 16 constructeurs d'ennemis restent. Ce sont des départages de l'ordonnanceur : un nœud de
  plus avant le bloc suivant suffit. Aucune forme naturelle qui laisse ce nœud n'a été trouvée.
- `entity_valid_pair` : 9 octets au mieux sans les structures (deux variables permutées).

## Points à trancher

- Structure à deux champs de `TItemWpnRocketPunch.cpp` 8C24AFB0 et `TItemWpnOnRocketPunch.cpp` 8C25D010 (5 octets
  sans elle).
- Appliquer P8.3003 aux 13 autres preuves à double écriture (liste ci-dessus) : la chaîne y garde toutes les
  fonctions identiques (mesuré sur copie) ; remplacement mécanique hors de mon lot.
- `TObjEneSaver.cpp` : la chaîne remplace la double écriture mais les deux lectures restent.

## Plafonds

Au plus ~25 variantes écrites par fonction ; `permute.py` au plus 8 min par fonction ; balayage de chaînes : 9
fusions mesurées. Sous les plafonds.

## Auto-contrôle

20 lignes de `mesure_saine.tsv` tirées au hasard (graine 2026), relues dans le code : artifice présent ou retiré
comme le dit le tableau, `@addr` présente : **20/20**. `tools/run_proofs.sh` sur les six fichiers modifiés :
0 échec (190 fonctions identiques). `tools/check_proofs_symbols.py` : 0 contradiction.

