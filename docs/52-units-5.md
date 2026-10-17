# 52 — Unités recompilées, cinquième série (phase 12, chantier US1)

_2026-10-18. Chantier US1 de `specs/011-units-fields-feedback/` (SC-001, recherche R1)._

Ce chantier prolonge [36](36-units-3.md), [40](40-units-4.md) et [49](49-slots-units.md). Il ajoute
des **unités de traduction complètes** (toutes les fonctions d'une unité de
`symbols/translation-units.csv` recompilées à l'octet) et des familles de fonctions. Il s'appuie
sur les trois compilateurs hors dépôt de [50](50-toolchain-search.md) : `mwshc` du 21 mars (défaut),
`mwshc` du 12 mai (`// @compiler r3`) et le plug-in IDE R3 du 2 juin (`// @compiler r3ide`). Les
patterns sont rangés dans [45](45-codegen-patterns.md).

## Bilan

```text
$ tools/run_proofs.sh | tail -3                      # les trois compilateurs presents
files: 424  as expected: 424  failed: 0  errors: 0
byte-identical functions: recompiled 3643, runtime library 44; counter-proofs failing as expected: 26
relocations of the passing proofs: 9704 of 10011 checked against the image (@sym), the rest masked
$ MWSHC_R3_DIR=/x MWSHC_R3IDE_PLUGIN=/x tools/run_proofs.sh | tail -3   # sans les builds R3 : code 0
files: 424  as expected: 373  failed: 0  errors: 0  skipped (no mwshc R3 / R3 IDE plug-in): 51
$ python3 tools/match_units.py --check | head -2     # code de retour 0
units: 961  complete: 337  partial: 510  untouched: 114
$ python3 tools/coverage.py --no-append | tail -3
matched          3628
matched_bytes_pct 9.03
units_complete   337
```

| | Fin de phase 11 | Après | SC-001 |
|---|---:|---:|---|
| Unités complètes (`match_units`) | 288 | **337** (+49, dont 43 de 2 fonctions ou plus) | ≥ 40 nouvelles : atteint |
| Part des octets du jeu recompilés | 7,75 % | **9,03 %** | > 9 % : atteint |
| Fonctions recompilées (suite) | 3 202 | **3 643** (+441) | |
| Fichiers de la suite | 412 | 424 | |
| Fichiers `// @compiler r3ide` | 15 | 47 | |
| Lignes de `symbols/proofs.csv` | 3 576 | 4 028 (+452) | |

Point « r3ide peut-il devenir le build unique ? » : **pas encore**. Avec le plug-in pour toute la
suite, trois fonctions (370 octets) n'ont toujours pas d'écriture qui convienne (§4). Le défaut
reste le build de mars.

## 1. Écritures prêtes de [50] §6 (appliquées)

| Unité | Changement | Résultat |
|---|---|---|
| `TODoorAncient01/03/04` | index du `render` écrit `door0N_tex[(f_0108 & 1) ? 1 : 0]`, `@compiler r3` → `r3ide` | 9/9 chacune avec le plug-in (comme avec mai) |
| `TSetEvtDestroy` | `run_task` : `if (!(event->flags & 8)) { event->flags \|= 8; …` sans copie locale du `short` ; `@compiler r3ide` | **18/18**, unité complète : `FUN_8c187d0c` (8C187D0C) correspond avec la source **inchangée** (l'accesseur inline `set_evt_script_read_u16`). La source expérimentale `build/p10-us1/v/d0c.cpp` (memcpy explicite + `long x = a`) échoue avec le plug-in |
| `TTecJelin` | `get_entity_by_id(unsigned short id)` (cas 6) ; `@compiler r3ide` | **10/10**, unité complète (8C0B3EA0) |
| `TItemObject` | `TParticleCtrl_set_owner_id(…, unsigned short)` + `r3ide` | 8C0E7650 correspond, **mais 8C0E7760** (`sub6x66_handler`) est perdu (allocation r9..r14 : 11 écritures et 3 types essayés, §4). Non appliqué : l'unité reste au build de mars, 13/14 |

## 2. Unités nouvelles

Compilateur : `r3ide` = plug-in du 2 juin ; `mars` = défaut.

| Unité | Fonctions | Octets | Compilateur | Fichier(s) |
|---|---:|---:|---|---|
| `TItemWpnBlade`, `TItemWpnChacram`, `TItemWpnRikoBlade`, `TItemWpnOnBlade` | 4 chacune | 220 | r3ide | `units/<unité>.cpp` : slot 52 `FUN_8c075a8c(owner, 48); FUN_8c077324(1); FUN_8c075a8c(owner, 35); FUN_8c077324(0);` (source de `build/p8-us1/blk/v1.cpp`, sans l'accesseur inline) |
| `TItemWpnSBeat` | 7 | 278 | r3ide | idem |
| `TItemWpnMachineGun`, `TItemWpnRikoMechGun`, `TItemWpnOnMachineGun`, `TItemWpnSamba`, `TItemWpnOnTwinGun` | 5 | 328 à 342 | r3ide | slot 52 : son `f_0142`, point du nœud 1 (ou 2) en `+0x234`, son 35, point en `+0x240` ; slot 49 (copie de celui de `TItemWpnMachineGun`, `FUN_8c24cb7c()` d'abord pour les `On*`) |
| `TItemWpnTessen` | 7 | 516 | r3ide | `units/TItemWpnTessen.cpp` (nouveau) : constructeur, slot 49 = celui de `TItemWpnSlicer`, angle et échelle en attaque/au repos, rotation/échelle au dessin d'un nœud |
| `TItemWpnUnknownMachineGun` (six armes « inconnues ») | 23 | 1 130 | r3ide | `units/TItemWpnUnknownMachineGun.cpp` (nouveau), jumelles des armes de base ; le slot 49 de la canne demande `long flag = cond ? 1 : 0` en `-O4` (P3.2) |
| `TItemProArmorParticle` | 9 | 712 | r3ide | `on_equip` 8C260B30 (cas 6) et `update_equipped` : paramètres u16 chez les appelées (P2.15) |
| `TTecJelin` / `TTecZarua` | 10 / 10 | 854 / 866 | r3ide | `units/TTecZarua.cpp` (nouveau) : copie de `TTecJelin` (technique 12, son 0x20017, particules 43 et 0x1FE) ; deux écarts : l'effet persistant se détruit après 45 images, et la seconde particule de `on_hit_target` reçoit… l'id posé sur la **première** (`q` réutilisé : défaut du jeu, reproduit) |
| `vt8C271C98` | 7 | 544 | r3ide | `units/vt8C271C98.cpp` (nouveau) : fondu d'écran à instance unique (8C480040), états 0..3, rendu = celui de `vt8C271D08` |
| `TSetEvtDestroy` | 11 | 878 | r3ide | §1 |
| `text_tags` | 19 | 1 004 | r3ide | `shop_message_show`, `_guild`, `text_tag_block_space` : source inchangée |
| `unit_8C19A48C` | 2 | 170 | r3ide | source de `build/p9-us1/v/lab.cpp` (`TextLabel::draw`, `::draw_text` en méthodes) |
| 23 PNJ (`TObjNpcMaleTall`, `…FemaleChild/Dwarf/Fat/Macho`, `…SoldierBase/Macho`, `…GovernorBase`, `…NurseBase`, `…SecretaryBase`, `…NHW00`…`HFW01`) | 2 à 9 | 256 à 924 | r3ide | `families_p12_r3ide.cpp` (créations, §3) ; destructeurs et chargements déjà prouvés |
| `TObjEneSlimeOne_8C0F7F3C` (`__sinit`), `TObjEnePanarms`, `TObjEnePanBARA`, `TBoss4Type1`, `TBoss4Type2` | 1 | 578 à 870 | r3ide | `sinit_<classe>.cpp` (§3) |
| `str_TItemCondition` | 1 | 8 | mars | `families_p12.cpp` (famille `clr8`) |

Unités presque complètes ajoutées en passant : `TAdPSOPlay` 10/11 (jumelle de `TAdHunLicence`,
`units/TAdPSOPlay.cpp`, il manque `build_convert_file_text`, §5), `TItemWpnLavisBlade` 4/5,
`TItemWpnSRed` 8/9, `TItemWpnTwinGun` 4/5 (slot 52 prouvé, il manque le slot 49).

## 3. Familles générées

**Créations de PNJ** (`python3 tools/match_candidates.py --emit-families
tests/mwshc/families_p12_r3ide.cpp --kinds npc212,npc206`) : 37 fonctions (23 de 212 octets,
14 de 206), 7 760 octets. Représentant `TObjNpcMaleTall_create` 8C11F8FC, écrit à la main :
`new TObjControl(tl_04)` puis constructeur **inline** (parent `TObjNpcMale` 8C11FA20,
`TObjNpcFemale` 8C1241E0 ou `TObjNpcForce` 8C1A4700 ; nom, taille 0x3D4, slot +0x168 avec
l'enregistrement, quatre copies de la position, objet et textures du modèle, `npc_setup_common`).
Il ne correspond qu'avec le plug-in, `#pragma inline_depth(2)` et deux pointeurs locaux déclarés
dans un ordre précis (P8.15). Variante 206 octets : objet = premier mot d'un fichier REL chargé,
textures = PVM (deux globales `npc_b00_rel`/`npc_b00_texlist`…). Chaque mot du pool est vérifié
par `@sym` (9 ou 10 relocations par fonction).

**Familles « de même forme »** (`python3 tools/match_siblings.py tests/mwshc/families_p12.cpp`,
outil nouveau) : une famille = un représentant **déjà prouvé** et un gabarit de source ; les membres
ont les mêmes instructions, aux immédiats 8 bits et au pool près ; chaque adresse du pool est
vérifiée par `@sym`. Fonctions nommées `<famille>_<adresse>` (indépendant de l'export).
`-cw_inline noauto` empêche l'inlining d'un membre appelé par un autre (P3.9). 340 fonctions :

| Famille | N | Représentant | Forme |
|---|---:|---|---|
| `tail6` | 132 | 8C011E9C | appel terminal sans toucher aux arguments |
| `clr8` | 56 | 8C0DE788 | `globale = k` |
| `retk` | 28 | 8C010510 | `return k` |
| `tailk6` | 18 | 8C03D1E0 | appel terminal avec une constante |
| `run24` | 13 | 8C0BA0AC | deux appels avec le même premier argument |
| `ctor34` | 9 | 8C106930 | constructeur nu (parent, vtable, nom, taille) |
| `two20` | 7 | 8C04C630 | deux appels sans argument |
| `dtor46r` | 7 | 8C11AC54 | destructeur vide d'une racine à vptr en +4 (delete = free9) |
| `render82`, `dtor74`, `dtor64w`, `create58`, `dtor56x` | 6 chacune | 8C1077F8, 8C186338, 8C259614, 8C221518, 8C03C798 | rendu d'objet de carte, destructeurs (tâche, sélecteur, fonction), création `new C(a, b, c)` |
| `create50`, `dtor72`, `create42`, `winrender52`, `winrun34`, `debug56`, `winrender46`, `create60h`, `shoot72`, `dtor84w2`, `dtor74c`, `dtor68c`, `shoot86` | 1 à 5 | — | voir l'en-tête du fichier |

**Tables d'états** (`python3 tools/match_sinit.py NOM -o tests/mwshc/sinit_NOM.cpp`, outil
nouveau) : un petit interpréteur SH-4 symbolique lit le `__sinit` de l'image et retrouve, pour
chaque état et chaque pointeur de membre, la constante copiée (ou `__ptmf_null`) ; l'outil écrit la
classe, la structure d'état et la table. Cinq `__sinit` correspondent avec le plug-in (3 456
octets, P4.18) : `TObjEneSlimeOne` 15 états, `TObjEnePanarms` 14, `TObjEnePanBARA` 17,
`TBoss4Type2` 14, `TBoss4Type1` 11. La table et `__ptmf_null` (8C292AE0) sont vérifiés par
`@sym` ; les constantes anonymes restent masquées.

## 4. r3ide comme build unique : mesure

`MWSHC_PLUGIN=<MW C-C++ SH.dll du 2 juin> tools/run_proofs.sh` (le plug-in pour **tous** les
fichiers, état final de la suite) :

| | Nombre |
|---|---:|
| Fichiers conformes | 416 / 424 |
| Contre-épreuves propres à mars qui correspondent (attendu) | 3 (`xfail_p8_u16_accessor`, `xfail_p10_o3_vs_o4`, `xfail_p11_case2_mars`) |
| Preuves en échec | 5 fichiers, 6 fonctions |
| Fonctions recompilées | 3 621 (les fonctions des 5 fichiers en échec ne sont pas comptées) |

Les fonctions perdues, retentées avec le plug-in :

| Fonction | Écart | Retenté | Issue |
|---|---|---|---|
| `TWindowSubGameEnd` ctor 8C198C54 et `run_task` 8C198DA8 | double `extu.w` de l'accesseur `get_state()` | `menu->state \|= 0x10;` et `unsigned short f = menu->state;` | **correspondent** avec le plug-in (pas avec mars). Fichier laissé au build de mars : il prouve P5.5 |
| `TItemProArmorParticle::update_equipped` 8C260BC8 | `extu.w` en double (u16 vers `long`) | paramètre `unsigned short player` chez l'appelée | **résolu**, fichier passé en `r3ide` (P2.15) |
| `TItemObject` `sub6x66_handler` 8C0E7760 | attribution r9..r14 (`cmd` en r9 au lieu de r14) | 11 écritures (copie ou non de `cmd`, ordre des locales, `while`, `continue`, `if` imbriqués, `< 4`, `unsigned`, pointeur local sur les ids) et 3 types du paramètre de `get_player_by_id` | bloqué |
| `TObjEneSlimeOne_draw_model_8C100470` | ordre des chargements (modèle avant l'objet) | 6 écritures (index en ligne, pointeur d'entrées après, index en locale, objet en locale, pointeur sur la table, modèle d'abord) : **le plug-in produit le même code pour les six** ; deux d'entre elles conviennent aussi au build de mars | bloqué |
| `load_texture_prs_pvm_large` 8C033D18 | `mul.l lit(0x800)` devenu `shll8 ; shll2 ; shll` | niveaux `-O1` à `-O4` | bloqué (P3.3) |

Conclusion : le plug-in de juin couvre tout sauf **8C0E7760, 8C100470 et 8C033D18**. Tant qu'elles
n'ont pas d'écriture, il ne peut pas remplacer le build de mars ; le choix par fichier reste la
règle. Ne pas changer le défaut.

## 5. Impasses

- **`TBoss4DarkFalz` (8C28EBF0, 1 278 octets) et `TBoss4Type3` (8C28F268, 1 056 octets)** : la
  source générée par `match_sinit.py` (12 et 17 états) suit l'image jusqu'aux dernières entrées,
  puis l'ordonnancement diverge ; l'image a un literal pool au milieu (`bra` par-dessus). Taille
  de tableau 12, 13, 16, 20 essayée ; mars et mai plus loin encore.
- **`TAdPSOPlay::build_convert_file_text` 8C266354** (300 octets) : `sprintf`/`strcat` dans un
  tampon de 0x200 ; l'image calcule `(i + 8) * 4` puis `@(r0,r1)`, mwshc replie le `+8` dans la
  base. Essayé : indice direct, tableau `char **` local, arithmétique de pointeur, accesseur
  inline, les trois compilateurs.
- **`TItemObject` 8C0E7760**, **8C100470**, **8C033D18** : §4.
- **`TItemEffLavis`-like `TItemShootModel_create`** (8C1AC300) : laissé hors de la famille
  `shoot86` (son constructeur 8C1AC368 est déjà la base d'une autre famille dans le même fichier :
  déclarations en conflit).
- **Familles non retenues** : `TODoorAncient08/09_load_assets` (chaînes du pool `@stringBase0` à
  d'autres décalages), `TItemWpnSpreadGun`/`UnknownSpreadGun_on_attack` (230 octets, jumelles sans
  représentant prouvé).
- **Sources expérimentales de `build/`** (26 fonctions non prouvées) rejouées avec les trois
  compilateurs : seules `lab.cpp`, `tt.cpp`, `slime.cpp` et `d0cbase.cpp` correspondent avec le
  plug-in (reprises ci-dessus) ; `fv.cpp`, `ss.cpp`, `pj.cpp`, `A.cpp`, `bp.cpp`, `try.cpp`,
  `hms.cpp`, `bf.cpp`, `lc.cpp`, `prA.cpp`, `rs.cpp`, `m2.cpp` restent en écart.

## 6. Noms d'unités périmés (corrigés)

24 fichiers déclaraient une unité dont le nom n'existe plus dans `symbols/translation-units.csv`
(renommages des phases 10 et 11 : `vt8C26C4C4` → `THeapMonitor`…) ; `match_units.py --check`
échouait déjà à la fin de la phase 11 (vérifié sur l'export de `HEAD`). La ligne `// @unit` porte
maintenant le nom courant, l'ancien est cité en commentaire. `TItemEffCane` couvre seulement la
moitié de son unité heuristique (8C1C592C-8C1C5F70, qui inclut `TItemEffBringer`) : il passe en
`@unit-partial`.

## 7. Contradictions preuve ↔ symboles (pour l'US4/US5)

| Symbole | Fichier | Ce que dit la preuve |
|---|---|---|
| 8C292AE0 | `symbols/globals.csv` (absent) | **`__ptmf_null`** (pointeur de membre nul de la bibliothèque, 12 octets nuls), vérifié par `@sym` dans 3 `sinit_*.cpp` |
| 8C1A4700 `TObjNpcForce_ctor` | `symbols/signatures.csv` : `(TObjNpcForce * this)` | reçoit aussi `TObject *ctrl` (r5) relayé sans code à `TObjNpcBase` (P2.12) : les 4 créations `TObjNpcHFW00/HFW01…` l'appellent avec r5 = la tâche de contrôle |
| 8C223B64 `TItemTimerEvent_ctor` | `signatures.csv` : `int a` | `unsigned short id` (P2.15) |
| 8C260C28 `TItemEffArmorParticle_create` | `signatures.csv` : `int player` | `unsigned short player` (P2.15) |
| 8C0C5064 `FUN_8c0c5064` | `functions.csv` | `screen_fade_get_state` : rend l'état du fondu unique (0 sans instance) |
| 8C16F3B0 `qop_A3_clr_qt_failure` | `functions.csv` | met la globale 8C4EB5E0 à **-1**, pas à 0 |
| 8C25F564 `TItemWpnUnknownClaw_draw_parts` | `functions.csv` | ne dessine rien : son 49 (`FUN_8c075a8c(owner, 49)`) en appel terminal |
| 8C0BB158 `TTecZarua_on_hit_target` | — | la seconde particule (0x1FE) n'est jamais rattachée au porteur : l'id est reposé sur la première |
| 8C266334 `TAdPSOPlay` (`goto_serial_register`) | — | met `save_converted_8C52A7B0` à **0** (1 chez `TAdHunLicence`) |

## 8. Patterns versés dans docs/45

- **P2.15** (nouveau) : champ u16 passé en argument ; avec le plug-in, l'extension dépend du type du
  paramètre de l'appelée (cas 6 du §9 prouvé).
- **P8.15** (nouveau) : copies répétées d'un même vecteur, adresses gardées dans deux pointeurs
  locaux déclarés dans un ordre précis (créations de PNJ).
- **P4.18** (complété) : tables d'états remplies par `__sinit`, prouvées avec le plug-in ;
  `__ptmf_null` 8C292AE0 ; DarkFalz et Type3 non résolus.
- **P3.3** (complété) : le plug-in propage aussi la constante 0x800 en décalages, à tous les niveaux.
- **P3.9** (complété) : familles générées et `-cw_inline noauto`.
- **P8.10** (complété) : `x = y = z = 1.0f` sur les champs d'un vecteur écrit de droite à gauche.
- **§9** : cas 6 prouvé, mesure du plug-in pour toute la suite, tableau des écarts mis à jour ;
  index rapide (3 lignes), §10 « Familles générées », tableau Bilan recompté (103 patterns).

## 9. Auto-contrôle (20 tirages, graine 2026)

Tirage `random.seed(2026); random.sample(…, 20)` parmi les 452 lignes ajoutées à
`symbols/proofs.csv` (lignes de `functions.csv`), puis relecture : correspondance et relocations
dans la sortie de `mw_compare.py`, désassemblage relu pour la forme.

| Adresse | Nom (functions.csv) | Fichier | Contrôle |
|---|---|---|---|
| 8C0911B8 | `TObjEneMe1Canadin_update_collisions` | families_p12 (`tail6`) | MATCH, 1/1 reloc ; appel terminal |
| 8C1595E8 | `FUN_8c1595e8` | families_p12 (`clr8`) | MATCH, 1/1 ; `g_8C4EB5F0 = 0` |
| 8C18C03C | `FUN_8c18c03c` | families_p12 (`clr8`) | MATCH, 1/1 |
| 8C195A70 | `FUN_8c195a70` | families_p12 (`clr8`) | MATCH, 1/1 |
| 8C1ED644 | `player_phase_photon_blast_check_interrupts` | families_p12 (`tail6`) | MATCH, 1/1 |
| 8C28E86C | `sinit_TBoss4Type1_state_handlers` | sinit_TBoss4Type1 | MATCH, 2/28 (table, `__ptmf_null`) |
| 8C078024 | `TItemWpnMachineGun_draw_parts` | units/TItemWpnMachineGun | MATCH, 2/2 |
| 8C100F08 | `snd_bgm_volume_restore` | families_p12 (`tailk6`) | MATCH, 1/1 ; `f(0)` : « restore » cohérent |
| 8C1C4DE8 | `TObjNpcHRM01_create` | families_p12_r3ide | MATCH, 10/10 |
| 8C1DAF44 | `TOBoss4Tower_render` | families_p12 (`render82`) | MATCH, 6/6 |
| 8C1A4DF0 | `TObjNpcNFM00_create` | families_p12_r3ide | MATCH, 10/10 |
| 8C16F3B0 | `qop_A3_clr_qt_failure` | families_p12 (`clr8`) | MATCH, 1/1 ; écrit -1 (§7) |
| 8C25E2AC | `TItemWpnOnTwinGun_draw_parts` | units/TItemWpnOnTwinGun | MATCH, 2/2 |
| 8C1B0DE4 | `TObjBoss2DustCtrl_ctor` | families_p12 (`ctor34`) | MATCH, 3/3 |
| 8C1A45E4 | `TObjNpcARW00_create` | families_p12_r3ide | MATCH, 10/10 |
| 8C266348 | `frontend_screen_goto_vt8C26D0DC_wrap` | families_p12 (`tail6`) | MATCH, 1/1 |
| 8C247480 | `TItemShootDorillArm_ctor` | families_p12 (`ctor34`) | MATCH, 3/3 |
| 8C25BBC0 | `thunk_FUN_8c21e0bc` | families_p12 (`tail6`) | MATCH, 1/1 |
| 8C2582A4 | `TOVS2Wall01_try_hit` | families_p12 (`retk`) | MATCH ; `rts ; mov #1,r0` relu |
| 8C17B3C0 | `TItemWpnSBeat_draw_parts` | units/TItemWpnSBeat | MATCH, 2/2 |

**20/20 conformes** (une remarque de nommage : 8C16F3B0, §7).

## 10. Fichiers touchés

- `tests/mwshc/` : nouveaux `families_p12.cpp`, `families_p12_r3ide.cpp`, `sinit_TObjEneSlimeOne.cpp`,
  `sinit_TObjEnePanarms.cpp`, `sinit_TObjEnePanBARA.cpp`, `sinit_TBoss4Type1.cpp`,
  `sinit_TBoss4Type2.cpp`, `units/TAdPSOPlay.cpp`, `units/TItemWpnTessen.cpp`,
  `units/TItemWpnUnknownMachineGun.cpp`, `units/TTecZarua.cpp`, `units/vt8C271C98.cpp` ; modifiés :
  les unités du §1 et du §2, `units/text_tags.cpp`, `units/unit_8C19A48C.cpp`,
  `units/TItemProArmorParticle.cpp`, et la ligne `@unit` des 24 fichiers du §6.
- `tools/match_candidates.py` (familles `npc212`, `npc206`), `tools/match_siblings.py` et
  `tools/match_sinit.py` (nouveaux).
- `symbols/proofs.csv` (+452 lignes), `docs/45-codegen-patterns.md`, ce document.
