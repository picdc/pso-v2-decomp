# Phase 91, lot 4 : grosses fonctions jamais tentées (12 unités)

Sous-agent du lot 4 (spec `specs/090-target-1/`, patterns P8.1840 à P8.1859). Liste du brief :
fonctions de plus de 200 octets jamais tentées, sur 12 unités. Choix de l'utilisateur : seulement ce
qui rend, sans reprise d'impasse. Bilan final.

## 1. Bilan

| Unité | `@addr` avant | après | Fonctions ajoutées (taille de functions.csv) | Octets |
|---|---|---|---|---|
| TPhotonGolla | 1 | 5 | 8C14E418 ctor (620), 8C14E7B0 `run_task` (338), 8C14EACC `acquire_target` (470), 8C14ED04 `spawn_concentrate` (420) | 1 848 |
| TObjEneMe1CanadinLeader | 6 | 9 | 8C095850 `spawn_members` (446), 8C096238 `v115` (638), 8C09655C `v116` (304) | 1 388 |
| TTecPlayerInfluence | 23 | 26 | 8C0B5E58 `tech_collect_enemy_hits` (514), 8C0B68B4 `TLightFlash::run_task` (356), 8C0B6DD8 ctor (398) | 1 268 |
| str_csnVector | 9 | 11 | 8C011744 `csn_lookat_test_cell_polys` (476), 8C011960 `csn_vector_test_cell_polys` (492) | 968 |
| item | 20 | 21 | 8C1CA244 `item_data_from_set_entry` (506) | 506 |
| TObjBoss1MokoHill_SoloM | 13 | 14 | 8C0CC454 `cnk_grid_strip_build` = constructeur `MoundWBuff` (418) | 418 |
| TPlyItem | 49 | 50 | 8C16B8C0 `item_drop_find_colliding_object` (204) | 204 |
| TObjEneBalClawClaw, TBoss4Type2, TObjEneDf2Bringer, TObjEneGyaranzo, gap_8C0422CC | — | inchangées | non tentées ou déjà tentées (§3) | 0 |

Total : **15 fonctions, 6 600 octets** (tailles de functions.csv). Une near nouvelle : 8C0B5BAC.
**TPhotonGolla devient complète** : `@unit` (le destructeur 8C14E73C et `clear_color` 8C14EF14 sont
prouvés dans les fichiers de familles ; `match_units.py --check` rend 0).

`tools/run_proofs.sh` : voir §6. `check_proofs_symbols.py -v` : 0 contradiction.

## 2. Par unité

### TPhotonGolla (`tests/mwshc/units/TPhotonGolla.cpp`) : complète

Classe refaite sur le modèle de `TPhotonMylla` (base `TPhotonBlastBase`, `begin_scene` slot 15).
- **8C14E418** constructeur : MATCH du premier coup (même plan que celui de Mylla : sphères de
  collision 8C3210C8, banque des photon blasts +0x48/+0x4C, arc-en-ciel, `goula2.adx`/`goula.adx`,
  nom et chaînes en fin de fichier comme Mylla).
- **8C14E7B0** `run_task` : MATCH du premier coup (cercle magique à l'image 50, concentrations aux
  images 80 à 116).
- **8C14ED04** `spawn_concentrate` : locales de pile dans l'ordre inverse (P8.167/P8.366 : le
  descripteur `ConcShot` déclaré en dernier, en `@(0,r15)`) ; diviseur de `rand()` 32768.0 (pas
  32767). Descripteur copié de 8C3210F8 (nommé `photon_golla_concentrate_shot`, sans ligne de
  globales).
- **8C14EACC** `acquire_target` : `if (target_ent) {…} else target_ent = e;` (P8.1840) ; deux
  `njInnerProduct` au résultat ignoré avant le test du cône (appels gardés tels quels).

### TObjEneMe1CanadinLeader

Numérotation des virtuelles du fichier décalée de deux (vN = slot N−2) : `v104` est le slot 102
(+0x1A0). Les slots 115 et 116 sont déclarés `v115(long)`/`v116(long)` (anciens `v115`/`v116`
renommés `slot113`/`slot114`), `check_floor` remplace `v109`.
- **8C09655C** `v116` : copie de `TObjEneMe1Canadin::v116` (8C091F84) ; MATCH après la correction
  des numéros de slots.
- **8C096238** `v115` : `switch` externe sans `case 1/2` (sinon table de sauts) ; `long d; long i;`
  pour le compteur et le délai ; seconde boucle sur un `long j` neuf (P8.79/P8.367) ; MATCH.
- **8C095850** `spawn_members` : un seul `Vec3f` en tête (P8.1843) ; `long b = part++; unsigned short
  d = id++;` avant le `new` (P8.535) ; drapeaux par méthodes inline `set_outer_fighter` /
  `set_inner_fighter` (P8.138) ; `id` en `unsigned short`, locales `id, part, angle, q, i`.

### TTecPlayerInfluence

- **8C0B68B4** `TLightFlash::run_task` : MATCH après `if (duration < frame_count)` (ordre des
  chargements).
- **8C0B6DD8** constructeur : base `TEffect` (8C0A03BC), copie du constructeur prouvé de
  `TTecTargetPointBase` ; MATCH. `TObjColli` reçoit son constructeur (8C052214) et sa taille 0xE4.
- **8C0B5E58** `tech_collect_enemy_hits` : pointeur local `Vec3f *q = &t->prev_pos` ; compteur de la
  remise à zéro et compteur de la boucle principale distincts (`for (long k …)` / `for (long i …)`) ;
  MATCH. Classe `TTecProjectile` (pos +0x24, +0x58, +0x7C, collision +0x144, rayon +0x148).
- **8C0B5BAC** `tech_collect_entity_hits` : **near** (sans `@addr`), voir §4.

### str_csnVector

- **8C011744** `csn_lookat_test_cell_polys` et **8C011960** `csn_vector_test_cell_polys` : test
  rayon-triangle (polygones de 0x44 octets : sommets +0, +0xC, +0x18, normale +0x24, masque +0x40),
  sortie par `((CsnQuery *)&csn_query_hit)->out`. Registres : locales `nrm, p, out, i, q` dans cet
  ordre (deux essais). La seconde garde le plus petit paramètre (départ 2.0) ; MATCH du premier coup.

### item

- **8C1CA244** `item_data_from_set_entry` : copie dépliée d'`ItemData_clear` (P8.1842) ; champs de
  l'entrée en `long` et masques `& 0xFF` (P8.1841) ; `mag_stats_to_item_data` déplié par mwshc ;
  MATCH au troisième essai. Objets : aucun nom ni type tiré des dumps.

### TObjBoss1MokoHill_SoloM

- **8C0CC454** : constructeur `MoundWBuff(nx, ny, count, hdr)` (rend `this`, appelé après `new` par
  `boss1_mound_mesh_build`) ; champ `object` détaillé (objet Chunk : evalflags 23, modèle = &vlist,
  échelle 1). Ordre `long k = 0; long j;` pour les registres ; MATCH. Nom `@addr`
  `__ct__10MoundWBuffFlllPs` contre `cnk_grid_strip_build` dans functions.csv (§5).

### TPlyItem

- **8C16B8C0** `item_drop_find_colliding_object` : sur le modèle d'`entity_spheres_collide`
  (unit_8C0524FC.cpp) ; `n = entity_count;` avant la boucle (un essai) ; deux `SphereSet` par
  valeur (`collision_sphere_list_test(*set, s)`). Objets : rien tiré des dumps.

## 3. Non tentées

- Déjà tentées (pas de reprise, choix de l'utilisateur) : 8C1C9FDC `srank_weapon_build` (docs/172),
  8C0CCEE4 `Belt::render`, 8C0CCD04 `Belt::run_task`, 8C0CD1A0 `SoloM::run_task` (docs/173),
  8C0B6120 `tech_collect_targets_pvp` (near), 8C169FA0 et 8C16B320 (TPlyItem, docs/179), 8C108AF0
  (Gyaranzo, docs/175), 8C042CAC (docs/144), 8C042630 (docs/149).
- Taille réelle bien plus grande que celle du brief : 8C095C8C `update_orders` (302 annoncés ; table
  de sauts jusqu'à 8C096226, ~1 450 octets), 8C1B2FE4 `update_tenchu_furu` (le code continue après
  8C1B3236).
- Laissées faute d'usage (aucun essai) : 8C011B94 `csn_under_test_cell_polys` (586, produits 2D
  dépliés, drapeaux 4/8/16), 8C1C9C98 `item_decode_v2_data` (534, aides de type v2 dépliées),
  8C0CC604 `boss1_mound_mesh_build` (936), 8C16B9B4, les trois états de TObjEneBalClawBody, le
  constructeur et `update_beam` de TBoss4Type2, les deux états de TObjEneDf2Bringer, 8C10A294,
  8C1C9980, 8C1C93B8, 8C0427E4.

## 4. Impasse : 8C0B5BAC `tech_collect_entity_hits` (near)

Même corps que 8C0B5E58 pour la capsule ; puis lanceur joueur : toutes les entités sauf lui,
touchées et portant 0x20000000 ou 0x10000000 ; sinon les quatre joueurs portant 0x10000000.
L'image garde `p.x` dans fr15 à travers `njScalor` et met la distance de la zone en fr14 ; mwshc relit
`p.x` sur la pile et met la distance en fr15. Écart : 592 octets selon mw_compare (tout le reste
glisse). Formes essayées : corps de 8C0B5E58 ; copie `float x = p.x;` après la distance ; `float x;`
déclaré avant la distance. permute.py (3 min, 2 jobs, 3 001 essais) : meilleur score 118 (405 au
départ), seulement avec `#pragma scheduling off` et des échanges d'instructions : ne compte pas.
Pattern P8.1844 (observé, non résolu).

## 5. Points à vérifier par l'agent principal

- `check_proofs_symbols.py` signale « À RELIRE » 8C0CC454 : preuve `__ct__10MoundWBuffFlllPs`,
  nom appliqué `cnk_grid_strip_build`. La fonction rend `this` et suit un `new` aux trois appels :
  un renommage en `MoundWBuff_ctor` (ou garder le nom libre) est à décider.
- TObjEneMe1CanadinLeader : les numéros vN du fichier valent slot N−2 ; les rappels
  `TObjEneMe1CanadinLeader_v115/v116` (functions.csv) correspondent bien aux slots 115/116 (+0x1D4,
  +0x1D8), confirmés par l'identité avec `TObjEneMe1Canadin::v116`.
- Noms de globales posés sans ligne de globals.csv (dans les `@sym` seulement) :
  `photon_golla_concentrate_shot` 8C3210F8, `photon_golla_motions` 8C3210A8,
  `photon_golla_spheres` 8C3210C8, `TPhotonGolla_name` 8C3210F4, `csn_hit_point_color` 8C311A98.
- symbols/proofs.csv non mis à jour (consigne).

## 6. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : 1 324 fichiers, 0 échec, 0 erreur ; 13 983 fonctions recompilées identiques.
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction (0 ouverte), une ligne « À RELIRE »
  nouvelle (8C0CC454, §5).
- `python3 tools/match_units.py --check` : rend 0 (TPhotonGolla déclarée complète).

## 7. Patterns versés dans docs/45

- **P8.1840** `if (x) {…} else x = e;` en fin de corps de boucle (pas `continue`).
- **P8.1841** champ `long` signé découpé en octets : masques `& 0xFF` explicites.
- **P8.1842** paires d'octets mises à zéro : `d->b[i * 2 + 6]`, bases hissées.
- **P8.1843** un seul `Vec3f` pour deux boucles.
- **P8.1844** coordonnée gardée dans fr15 à travers un appel (observé, non résolu).
- Confirmés sans nouvel identifiant : P8.79/P8.367 (second compteur), P8.138 (méthode inline à deux
  écritures), P8.535 (arguments du `new` copiés avant l'allocation), P8.167/P8.366 (pile en ordre
  inverse), P8.1203 non nécessaire ici.

## 8. Auto-contrôle (graine 2026)

Trente éléments numérotés (1 à 15 : les quinze fonctions dans l'ordre du §1 ; 16 à 30 : constantes et
faits cités). `random.seed(2026); random.sample(range(1, 31), 20)` tire 1, 2, 4, 8, 10, 11, 12, 14,
15, 16, 17, 18, 19, 20, 21, 23, 25, 26, 28, 30.

| N° | Élément | Contrôle | Résultat |
|---|---|---|---|
| 1 | 8C14E418 MATCH | mw_compare TPhotonGolla.cpp | ok |
| 2 | 8C14E7B0 MATCH | idem | ok |
| 4 | 8C14ED04 MATCH | idem | ok |
| 8 | 8C09655C MATCH | mw_compare TObjEneMe1CanadinLeader.cpp | ok |
| 10 | 8C0B68B4 MATCH | mw_compare TTecPlayerInfluence.cpp | ok |
| 11 | 8C0B6DD8 MATCH | idem | ok |
| 12 | 8C011744 MATCH | mw_compare str_csnVector.cpp | ok |
| 14 | 8C1CA244 MATCH | mw_compare item.cpp | ok |
| 15 | 8C0CC454 MATCH | mw_compare TObjBoss1MokoHill_SoloM.cpp | ok |
| 16 | diviseur 32768.0 en 8C14EEE8 | lecture de la baserom | ok |
| 17 | 0.1 en 8C0B6A30 | idem | ok |
| 18 | 3.0, 90.0, 0.2, 10.0 du constructeur TTec | idem | ok |
| 19 | ±1e-7 en 8C011930/8C011938 | idem | ok |
| 20 | 25.0 (hauteur de v115) en 8C096544 | idem | ok |
| 21 | rayon 40.0 en 8C095A20 | idem | ok |
| 23 | durée 150 (0x96) du cercle du constructeur Golla | idem (8C14E724) | ok |
| 25 | near 8C0B5BAC : 592 octets | mw_compare (forme gardée, `@addr` remis en essai) | ok |
| 26 | 0 contradiction | check_proofs_symbols.py -v | ok |
| 28 | cône ±0x1555 et 0.65 de 8C14EACC | baserom (8C14ECBC, 8C14ECF4) | ok |
| 30 | table de sauts de 8C1CA244 (2F0, 380, 39E, 338, 36E) | baserom 8C1CA2DC | ok |

Résultat : 20/20 conformes.
