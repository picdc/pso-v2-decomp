# Phase 24 — US1 : unités de la première moitié (8C010000–8C14FFFF)

Spécification : `specs/023-units-x2-signatures-fields-3/` (US1). Copie Ghidra : `build/ghidra-p24-1`.
Plage : 8C010000–8C14FFFF ; US2 travaille en parallèle sur 8C150000–8C28FFFF
([106](106-units-17b.md)).

## 1. Bilan

| | Valeur |
|---|---:|
| Fonctions nouvellement prouvées (lignes `symbols/proofs.csv`, phase 24, ce document) | 148 |
| Octets nouvellement prouvés | 20 260 |
| Unités complètes nouvelles dans la plage | 20 |
| Unités partielles nouvelles | 2 (`TAttackTrace_Polygon` 12/14, `TRelFileHolder` 8/10) |
| `coverage.py --no-append` (US1 et US2 réunis) | 6515 fonctions, 25,32 % des octets, 789 unités complètes |

Objectifs de la spécification : ≥ +18 000 octets et ≥ 20 unités dans la plage (atteints) ;
objectif commun ≥ 24,5 % (atteint, 25,32 %).

## 2. Méthode

- Désassemblage annoté de chaque unité de `symbols/translation-units.csv`, source écrite à la main,
  comparée par `tools/mw_compare.py` avec les trois builds (`mars`, `r3`, `r3ide`) ; le build
  retenu est celui qui correspond (le plug-in R3 `r3ide` dans 18 fichiers sur 22).
- Écarts de registres : recherche systématique des permutations de déclarations et d'affectations
  (scripts de variantes ; jusqu'à 480 compilations par fonction). Les cas résolus ainsi sont
  rattachés à P8.7, P8.32 et aux nouveaux patterns (§5).
- Aucun nom appliqué n'est modifié ; les fonctions déjà prouvées ailleurs gardent leur preuve
  (aucun `@addr` en double : l'enveloppe 8C10573C reste prouvée par `families_p12.cpp`).

## 3. Unités

| Fichier (`tests/mwshc/units/`) | Build | Unité | Fonctions nouvelles | Octets | Recette principale |
|---|---|---|---:|---:|---|
| `unit_8C0CD8EC.cpp` | r3ide | complète | 7 | 928 | récursion gardée par `#pragma inline_depth(0)` ; `long size = (unsigned short)*p++` (`extu.w` au chargement) |
| `TObjBoss1Crater.cpp` | r3ide | complète | 9 | 948 | `receive_attack(attacker, HitInfo, Sphere *)` : sphère de la boucle allouée dans r6 (P2.41) |
| `TObjEneNanoDragoBeam.cpp` | r3ide | complète | 5 | 962 | 2π exact `6.28318405f` ; `x++` puis test (P8.22) |
| `TObjEneNanoDragoLaser.cpp` | r3ide | complète | 2 | 892 | `local_slot == (unsigned long)u16` : double `extu.w` |
| `TPhotonLaser.cpp` | r3ide | complète | 3 | 640 | ordre des opérandes de `fcmp` (`pos.y < e->pos.y`) |
| `TObjGyaranzoMine.cpp` | r3ide | complète | 5 | 1 258 | flottant en tête du prototype (`snap_to_floor(float, Vec3f *)`, P2.31) |
| `TObjGyaranzoMissile.cpp` | r3ide | complète | 4 | 1 026 | ordre des locales (P8.7) |
| `TEffClitical.cpp` | r3ide | complète | 11 | 1 158 | `case 0:` qui tombe dans `case 1: break;` ; indice calculé avant les écritures |
| `TObjNpcTown.cpp` | r3ide | complète | 6 | 846 | `entity_apply_gravity_and_land(e, float, long)` (P2.31) |
| `TObjEneDD_Damage.cpp` | r3ide | complète | 17 | 1 230 | `long down = t->state == 2; if (!down)` (`movt`, P7.31) |
| `TObjDubParts.cpp` | r3ide | complète | 4 | 1 108 | `pos = home = *p` relit le paramètre ; MAX à appel double ; `float d = f(); if (!(r * r > d))` |
| `TObjEneBalClaw.cpp` | r3ide | complète | 9 | 1 028 | paramètres `short` de l'appelée sans extension (P2.20) ; accesseur `bml_object` (P8.28) ; compteur propre à chaque boucle |
| `TObjCGrass.cpp` | r3ide | complète | 6 | 1 194 | `__l_mods` (`frame_counter % count`) |
| `TQuadSpriteCol.cpp` | mars | complète | 1 | 514 | écritures « mortes » = champs d'une structure dont l'adresse est passée (`QuadTex`) |
| `TQuadSpriteNormal.cpp` | mars | complète | 6 | 1 794 | `switch` non signé (`cmp/hi`) |
| `TQuadSpriteSclColRot.cpp` | r3ide | complète | 1 | 710 | premier essai |
| `TKeyBoardControl.cpp` | mars | complète | 16 | 818 | premier essai, trois builds |
| `unit_8C042144.cpp` | r3ide | complète | 2 | 328 | `float l; float h;` déclarés dans cet ordre ; somme `dy * dy + h * h` |
| `unit_8C0DDF9C.cpp` | r3ide | complète | 17 | 1 512 | `== 0` (P7.30), prédicats inline (P7.31), paramètre réutilisé (P8.34), `owner == w->owner` (P5.16), flottant en dernier (P2.31) |
| `unit_8C08233C.cpp` (modifié) | mars | complète (était partielle) | 1 | 54 | nom dans une locale, suivant lu avant le test (blocage de [36](36-units-3.md) levé) |
| `TAttackTrace_Polygon.cpp` | r3ide | partielle 12/14 | 9 | 628 | — |
| `TRelFileHolder.cpp` | r3ide | partielle 8/10 | 7 | 684 | copie de la taille après l'appel (P8.35) ; variables partagées (P8.32) |

Total : 148 fonctions, 20 260 octets. Toutes les lignes de `symbols/proofs.csv` portent
« phase 24, docs/105-units-17a.md, build » dans l'hypothèse.

## 4. Recettes détaillées

- **`unit_8C0DDF9C`** (bulles de dialogue de `window_ctrl`) : `window_ctrl_get_message_speaker`
  ne correspond qu'avec `if (window_ctrl == 0) return 0xFFFF; else return …;` ; avec `!window_ctrl`
  le cas non nul passe devant (P7.30). `speech_bubble_get_owner_anchor` : `entity_is_kind2(e) ||
  entity_is_kind1(e)` (deux inline `return e->kind == k;`) donne les deux `movt` (P7.31).
  `on_recv_chat_message` : `text = window_ctrl->str_after_tab(text);` (P8.34) ; `str_after_tab` est
  une méthode de `TWindowCtrl` (r4 = `window_ctrl` jamais écrit pour elle). Constructeur de
  `TWindowFukidasi` : `(owner, anchor, float)` (le flottant est chargé en premier, P2.31).
  `bubble_owner_dist_sq_to_player` : `float dx, dy, dz;` puis `dz` affecté en premier (recherche
  sur 108 variantes).
- **`TRelFileHolder`** : `word_select_data_file_load` et `load_pr2_pr3` relisent la taille rendue
  par pointeur dans le délai de `heap_alloc` : `unsigned long n = size;` juste après l'appel
  (P8.35). `MallocLoadFilePrc` : un seul pointeur pour le tampon temporaire et le résultat, un seul
  pour l'en-tête et le fichier chiffré (P8.32). La relocation en ligne reprend
  `vt8C270D90::relocate` avec les locales `t, p, n, i, f` (ordre trouvé par recherche) ; elle
  donne `load_rel_file_into` à l'octet.
- **`unit_8C08233C`** : `find_door_key_by_id` correspond avec `o, cur, name, first` déclarés dans cet
  ordre, `name = TOKey_name` en locale et `o = o->m_next;` écrit avant `long k = cur->m_name == name;`.
- **`unit_8C042144`** : `RAD_TO_ANG(r) = (long)(r * 65536.0f / 6.28318405f)` (littéral 0x40C90FD8).

## 5. Patterns ajoutés à [45](45-codegen-patterns.md)

P2.41 (local alloué dans un registre d'argument), P5.16 (égalité paramètre étroit / champ :
opérande de gauche étendu d'abord), P7.30 (`== 0` contre `!` pour l'ordre des blocs), P7.31
(prédicat inline à une comparaison : `movt`), P8.34 (paramètre réutilisé pour le résultat d'un
appel), P8.35 (copie d'une locale de pile juste après l'appel qui la remplit) ; compléments de P2.31,
P8.7, P8.32 et §9 (lignes de la phase 24 US1).

## 6. Blocages

Levés : `find_door_key_by_id` 8C082360 ([36](36-units-3.md), [80](80-units-11.md)).

Restants (essayés dans cette phase) :

| Fonction | Écart |
|---|---|
| `TAttackTrace_Polygon::run_task` 8C118EF0 | décalage des couleurs : l'image garde les deux pointeurs dans r13/r14 et le pas −32 dans un registre (distance 65) |
| `TAttackTrace_Texture::run_task` 8C119140 | avec un pas en variable (`long step = -2`), seuls le pointeur source et le pas restent permutés (distance 8) |
| `load_rel_file` 8C105264 | taille dans r13 et porteur dans r14 dans l'image, l'inverse chez mwshc (480 variantes de déclarations, fonction inline, `register`) |
| `MallocLoadFilePrc` 8C1054A0 | taille du fichier r11 et résultat r12 dans l'image, l'inverse chez mwshc (24 ordres, conditions inversées) |
| constructeurs de `TOMineIcon01..04` 8C13DF34… | retentés : les copies de position correspondent avec `Vec3f *d = &dest; Vec3f *p = &pos;` ; la constante 0 de la phase est toujours sortie en tête du bloc du modèle (r14 pris pour `this` ; aides inline, étiquette, `-O3`, trois builds) |
| `visual_config_encode_color_code` 8C09AF10 | retenté : la couleur reste dans r7 au lieu de r4 (`v` mort) ; 72 ordres de déclarations |
| `motion_point_table_get_frame` 8C119558 | retenté : produit `i * pas * 12` dans le registre du pas dans l'image (36 écritures) |

## 7. Vérifications

- `tools/run_proofs.sh` : 890 fichiers conformes, 0 échec ; 6515 fonctions à l'octet.
- `python3 tools/match_units.py --check` : code de retour 0.
- `python3 tools/check_proofs_symbols.py -v` : une contradiction ouverte (8C1F20BC,
  `TWindowComCard.cpp`, plage US2) ; aucune ligne « à relire » ni contradiction issue des fichiers
  de ce document.
- `python3 tools/coverage.py --no-append` : 6515 fonctions, 25,32 % des octets, 789 unités complètes.

### Auto-contrôle (20 lignes tirées avec la graine 2026 parmi les 148)

| Adresse | Nom appliqué | Fichier | Résultat |
|---|---|---|---|
| 8C03C7E4 | `TObjNpcTown_load_assets` | `TObjNpcTown.cpp` | MATCH, nom conforme |
| 8C03C868 | `TObjNpcTown_run_task` | `TObjNpcTown.cpp` | MATCH, nom conforme |
| 8C05204C | `TKeyBoardControl_is_entered` | `TKeyBoardControl.cpp` | MATCH, nom conforme |
| 8C0520E4 | `TKeyBoardControl_set_hard_position` | `TKeyBoardControl.cpp` | MATCH, nom conforme |
| 8C052110 | `TKeyBoardControl_set_soft_position` | `TKeyBoardControl.cpp` | MATCH, nom conforme |
| 8C052154 | `TKeyBoardControl_set_priority` | `TKeyBoardControl.cpp` | MATCH, nom conforme |
| 8C052174 | `TKeyBoardControl_resume` | `TKeyBoardControl.cpp` | MATCH, nom conforme |
| 8C0A05D4 | `effect_texname_swap_out` | `TEffClitical.cpp` | MATCH, nom conforme |
| 8C0C6E18 | `TObjEneNanoDragoBeam_ctor` | `TObjEneNanoDragoBeam.cpp` | MATCH, nom conforme |
| 8C0DDF9C | `speech_bubble_show_symbol_chat` | `unit_8C0DDF9C.cpp` | MATCH, nom conforme |
| 8C0DE28C | `speech_bubble_get_screen_slot_pos` | `unit_8C0DDF9C.cpp` | MATCH, nom conforme |
| 8C0F3CE0 | `int_list_dtor` | `TObjEneDD_Damage.cpp` | MATCH, nom conforme |
| 8C1053C0 | `load_pr2_pr3` | `TRelFileHolder.cpp` | MATCH, nom conforme |
| 8C1056E8 | `rel_file_release` | `TRelFileHolder.cpp` | MATCH, nom conforme |
| 8C112678 | `TObjGyaranzoMissile_render` | `TObjGyaranzoMissile.cpp` | MATCH, nom conforme |
| 8C118D2C | `TAttackTrace_Polygon_ctor` | `TAttackTrace_Polygon.cpp` | MATCH, nom conforme |
| 8C118EDC | `TAttackTrace_Polygon_set_params` | `TAttackTrace_Polygon.cpp` | MATCH, nom conforme |
| 8C11E2B4 | `TObjEneBalClaw_update` | `TObjEneBalClaw.cpp` | MATCH, nom conforme |
| 8C11E3C8 | `TObjEneBalClaw_draw_shadow` | `TObjEneBalClaw.cpp` | MATCH, nom conforme |
| 8C14F9D4 | `TPhotonLaser_dtor` | `TPhotonLaser.cpp` | MATCH, nom conforme |

20/20 conformes (fonction à l'octet dans le fichier cité, nom de `symbols/functions.csv` identique).

## 8. Points pour l'agent principal

- **Prototypes établis par les preuves** (à reporter dans les signatures) :
  `entity_apply_gravity_and_land(e, float dy, long a)` 8C04A798 (flottant avant l'entier) ;
  `cnk_scroll_uv_by_texture_id(short *, short, short, short)` 8C0344F0 ; slot +0x6C
  `receive_attack(TObject *attacker, HitInfo hit, Sphere *s)` (troisième argument : la sphère
  touchée, ou 0) ; constructeur `TWindowFukidasi(this, unsigned short owner, void *anchor, float
  height)` 8C0DEB98 ; `TKeyBoardControl(this, TObject *parent, long, long, unsigned char mode)`
  8C051DF4 ; `str_after_tab` 8C0DE670 est une méthode (`this` = `window_ctrl`, chaîne en r5).
- **Noms génériques utilisés (non renommés, propositions)** : `FUN_8c068078` → `boss1_crater_attack_power`
  (rend `*(float *)(*(8C47941C) + 4) * 0.666`, puissance du coup de `TObjBoss1Crater`) ;
  `FUN_8c39ebd4` / `FUN_8c39ec04` → `nj_vertex_state_mode2` / `nj_vertex_state_mode0` (écrivent 2
  ou 0 en +0x3C du contexte de sommets Kamui 8C58CFDC puis `kmProcessVertexRenderState` et
  `kmSetVertexRenderState` ; mode de rendu probable, champ à confirmer dans les en-têtes Kamui).
- `tools/match_*.py` : non modifiés.

## 9. Fichiers

Créés dans `tests/mwshc/units/` : `TAttackTrace_Polygon.cpp`, `TEffClitical.cpp`,
`TKeyBoardControl.cpp`, `TObjBoss1Crater.cpp`, `TObjCGrass.cpp`, `TObjDubParts.cpp`,
`TObjEneBalClaw.cpp`, `TObjEneDD_Damage.cpp`, `TObjEneNanoDragoBeam.cpp`,
`TObjEneNanoDragoLaser.cpp`, `TObjGyaranzoMine.cpp`, `TObjGyaranzoMissile.cpp`, `TObjNpcTown.cpp`,
`TPhotonLaser.cpp`, `TQuadSpriteCol.cpp`, `TQuadSpriteNormal.cpp`, `TQuadSpriteSclColRot.cpp`,
`TRelFileHolder.cpp`, `unit_8C042144.cpp`, `unit_8C0CD8EC.cpp`, `unit_8C0DDF9C.cpp`.

Modifié : `tests/mwshc/units/unit_8C08233C.cpp`.

Autres : `symbols/proofs.csv` (148 lignes ajoutées à leur adresse), `docs/45-codegen-patterns.md`
(ajouts), ce document.
