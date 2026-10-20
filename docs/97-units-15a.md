# 97 — Unités recompilées, lot 15a (phase 22, US1 : 8C010000–8C14FFFF)

Phase 22, chantier US1 (spec `021-units-x2-signatures-fields`, critère SC-001), première moitié du jeu.
Ce document garde la chronologie, les recettes et les impasses. La synthèse des patterns est dans
[45](45-codegen-patterns.md) : P2.31, P2.32, P5.14, P7.25, P8.28, P8.29, P8.30 ajoutés ; §9 (cinq
écarts nouveaux, un levé) ; index rapide (7 lignes).

## 1. Bilan

| Mesure | Avant (phase 21) | Après (US1 + US2) | Part de l'US1 |
|---|---:|---:|---:|
| Fonctions recompilées à l'octet | 5 317 | 5 575 | **+132** |
| Octets du jeu recompilés (`coverage.py --no-append`) | 18,69 % | **20,55 %** | **+16 602 octets** (objectif ≥ 16 000) |
| Unités complètes (trous compris) | — | — | **+25** (objectif ≥ 25) |
| Unités partielles nouvelles ou étendues | — | — | 5 |

Commandes de fin :

```text
tools/run_proofs.sh                      -> files: 800  as expected: 800  failed: 0  errors: 0
                                            byte-identical functions: recompiled 5575 (US2 compris)
python3 tools/match_units.py --check     -> 0 (aucune unité déclarée incomplète)
python3 tools/coverage.py --no-append    -> matched 5575, matched_bytes_pct 20.55
python3 tools/check_proofs_symbols.py -v -> 0 contradiction ; aucun fichier de l'US1 « à relire »
```

Les 132 fonctions ont chacune une ligne dans `symbols/proofs.csv` (hypothèse « unite … recompilee
(phase 22, docs/97-units-15a.md, <build>) ; relocations verifiees par @sym »), insérées à leur adresse.
`symbols/translation-units.csv` n'est pas régénéré (consigne).

## 2. Méthode

1. Classement des unités non prouvées de la plage par fonctions et octets restants (script de
   travail), en écartant les blocages connus du §9 de [45](45-codegen-patterns.md).
2. Source écrite d'après le désassemblage DC et l'export Ghidra ; classes de base reprises des unités
   voisines prouvées (`TObjMesBase`, `TOKey`, `TODecorBase`, `vt8C270F84`, `vt8C272C8C`/`vt8C275580`,
   `TObjBase`) ; relocations vérifiées par `@sym` (gabarits de tableaux locaux `@N`, statiques
   `last$N`/`init$N`).
3. Comparaison par distance d'édition sur les suites d'instructions (pools exclus), permutations
   automatiques des déclarations ou des instructions (`perm.py`), variantes par remplacement de texte
   (`var.py`), et les trois builds (`try3.sh`) à chaque écart. Scripts de travail hors dépôt
   (scratchpad).

Builds retenus : plug-in R3 du 2 juin (`r3ide`) pour 19 fichiers, build de mars pour les 11 autres ; le
build du 12 mai n'a été nécessaire nulle part.

## 3. Unités ajoutées

### 3.1 Complètes (25)

| Unité (fichier) | Fonctions | Octets | Build | Nature, point notable |
|---|---:|---:|---|---|
| `gap_8C0A0658` | 5 | 478 | mars | aides d'effets ; bornes `CLAMP` (P3.12) ; prototype de `vec3_step_toward` (P2.31) |
| `camera` (`camera_8C0A5048.cpp`) | 4 | 422 | r3ide | suivi de camera ; ternaire `a = s > d ? a : f()` |
| `unit_8C0C72F0` | 6 | 568 | r3ide | table des points des noeuds (classe sans nom, vptr en +8 après deux mots) |
| `gap_8C09EFA4` | 5 | 668 | r3ide | poses de l'étage ; récursion dépliée une fois dans la fonction définie après |
| `window_text` | 4 | 552 | r3ide | texte des fenêtres ; `long ch = *s` (P5.14) |
| `entity` | 6 | 644 | mars | liste triée des entités ; constante à gauche `-1 < hi` (P5.8) |
| `TObjBoss2Tunnel` | 4 | 602 | mars | profil trapézoïdal ; `v2 = v * v; v /= a` (registre du quotient) |
| `TMotorcycle` | 5 | 392 | r3ide | décor `TObjMesBase`, constructeur inline |
| `TObjComputer` | 5 | 482 | mars | décor `TObjMesBase` ; `if (m) … else { flag; return; }` dans le constructeur |
| `TODecorBase` | 6 | 546 | 3 builds | base des décors animés (premier essai) |
| `TODoorBase` | 8 | 996 | mars | base des portes ; tables de zones (P7.25) |
| `TOKeyAncient01` | 6 | 668 | r3ide | interrupteur ; constructeur hors ligne (P3.5) |
| `TOKeyAncient02` | 6 | 936 | r3ide | interrupteur à globe ; constructeur levé par un accesseur inline (P8.28) |
| `TOKeyGenericSw` | 6 | 800 | r3ide | interrupteur à lumière, deux TBinModel |
| `TORainbowCave01` | 6 | 660 | r3ide | `switch` sur un ternaire (P7.25) |
| `TObjBoss1Rock` | 5 | 658 | r3ide | dérive directement de `TObject` (P4.33) ; prédicat `<=` matérialisé |
| `TEneEffHamon` | 4 | 480 | r3ide | onde ; sauvegarde de l'état de rendu ; accesseur inline (P8.28) |
| `TAdOptions` | 3 | 546 | r3ide | écran d'options ; gabarits `@33`…`@45`, chute de `case` (P7.25), `(long)(r + 35)` (P8.26) |
| `TEnemyLookat` | 4 | 552 | r3ide | caméra de débogage ; ordre du pool (P8.30), `MAX` (P3.12) |
| `TCameraModePad` | 5 | 558 | r3ide | caméra à la manette ; lectures avant écritures (P8.29) |
| `TObjParticle` | 4 | 568 | 3 builds | émetteur posé ; garde finale sans effet (P7.15) |
| `TWindowPartSmallText` | 2 | 546 | r3ide | nombre en petite police ; paramètre `long` + transtypage (P2.32) |
| `TWindowPartSprite` | 3 | 674 | r3ide | sprite d'interface |
| `TBreakUpMdl` | 5 | 828 | r3ide | modèle en éclats ; gabarit `@47` |
| `TWindowBase_8C0E8A24` | 1 | 234 | r3ide | contour progressif ; ordre des locaux sur la pile (P8.30) |
| **Total** | **118** | **15 058** | | |

### 3.2 Partielles

| Fichier | Prouvé | Manque |
|---|---|---|
| `units/slime_anim.cpp` | init, fin, avance (3, 198 octets ; statiques `last$49`, `init$50`, `last$67`, `init$68`) | `slime_anim_set` 8C1001B8 (§4.2) |
| `units/TWindowAddition.cpp` | 2 constructeurs, init, animation (4, 414 octets ; P8.29) | `get_draw_rect` 8C1196B0 (§4.2) |
| `units/TObjEnemy_8C0F7EA4.cpp` | `color_fade_set_target` 8C0F7BF8 (242 octets ; P8.30) ; le fichier passe de `@unit-partial gap_8C0F7BF8` à `@unit-partial color_fade` | `color_fade_step_rgb` 8C0F7CF0 (§4.2) |
| `units/TMovie.cpp` | constructeur, tâche, destructeur Sofdec (3, 654 octets) | `render_shadows` 8C08B4C4 (§4.2) |
| `units/small_font.cpp` (`unit_8C087468`) | init, caractère, largeur (3, 36 octets) | quad, rect, largeur d'un texte, écriture (§4.2) |

## 4. Blocages

### 4.1 Levés

| Cible | Recette |
|---|---|
| constructeur de `TOKeyAncient02` 8C1141C4 et `ene_eff_hamon_init_textures` 8C07D0E8 (r3/r4 permutés) | accesseur inline `bml_object(m, i)` (P8.28) |
| `vec3_follow_within_distance` 8C0A07DC (ordre `r6` / `fr4`) | prototype `vec3_step_toward(from, to, step, out)` (P2.31) |
| `window_text_measure` 8C0E268C | `long ch = *s` (P5.14), `c <<= 8; c |= …`, paramètres `unsigned short`, déclarations flottantes permutées |
| `TODoorBase` 8C0EF1B0..8C0EF4A0 | cas vides énumérés pour la table depuis 0 (P7.25) |
| `TWindowAddition::animate_rect` 8C11972C | `cur[i] += (target[i] - cur[i]) / (float)steps` (P8.29) |
| `color_fade_set_target` 8C0F7BF8 | `Bgra tc; Bgra cc;` déclarés en tête, `tc = *(Bgra *)&argb` (P8.30) |
| `TWindowBase_draw_outline_segments` 8C0E8A24 | ordre des déclarations des locaux, `x` et `y` calculés avant d'être rangés |

Autres recettes : chaînes d'affectation rangées de droite à gauche (`scale.x = scale.y = scale.z`
écrit z d'abord) ; `TMotorcycle` : `is_in_view(400, 20)` (les flottants du pool dans l'ordre des
arguments) ; `TCameraModePad` : déclarations `d` avant `b` ; `TWindowPartSmallText` : `small = f & 4 ?
1 : 0` (une seule matérialisation) ; `get_player_by_id(long)` dans `entity.cpp` (aucune extension).

### 4.2 Restants

| Cible | Écart |
|---|---|
| `slime_anim_set` 8C1001B8 (434 octets) | cas 7..8 et 9+ : l'image garde les adresses des sous-structures dans r11..r14 ; mwshc en garde trois (distance 133 ; sous-structures de 16 octets, accesseur inline, ordres des déclarations) |
| `TWindowAddition::get_draw_rect` 8C1196B0 | l'image n'entrelace pas les six écritures et garde le rectangle dans r0 ; mwshc prend r12/r13 (distance 50 ; formes `-=`/`=`, retour `void`/pointeur, `-O2`/`-O3`) |
| `small_font_glyph_quad`/`_rect`/`_text_width`/`_draw_string` (8C08747C…), `status_window_draw_number` 8C087800 | même famille : l'image calcule dans r0..r7, mwshc prend r13/r14 et charge la table après l'appel ; non versionnés sauf les trois fonctions courtes |
| `color_fade_step_rgb` 8C0F7CF0 | retour `0xFF00 \| (unsigned char)(long)r` : littéral chargé avant l'`extu.b` dans l'image (distance 2, huit écritures, trois builds) |
| `TMovie::render_shadows` 8C08B4C4 | millisecondes et minutes partagent r13 dans l'image (distance 13 ; permutations, trois builds) |
| `TCameraPan` (874 octets), `TPhotonLaser` (base `TObjAction_8C043774`), `TWindowPartTexture::draw` (682), `unit_8C0CD8EC` (bandes d'UV), `TQuadSprite*_render`, `TEndingCtrl` | examinés, non tentés (taille ou bases non modélisées) |
| `is_edit_mode` 8C03D67C | relu : `return mode != 4` derrière un drapeau, deux `rts` ([78](78-units-10.md)) ; non retenté |

Ces cas sont aussi au §9 de [45](45-codegen-patterns.md). Les sources partielles gardent la fonction
compilée sans `@addr`, avec un commentaire « (non prouve) ».

## 5. Contrôle preuves ↔ symboles

`python3 tools/check_proofs_symbols.py -v` : 5 575 fonctions, 0 contradiction ; aucune ligne « à
relire » ne vient des fichiers de l'US1. Les noms `@addr` suivent `symbols/functions.csv` ; les classes
nommées par la hiérarchie (`TOKeyAncient01`, `TODoorBase`…) ou, faute de nom, par le rôle
(`NodePointTable` vtable 8C271DE4, structures `TunnelProfile`, `ColorFade`, `SlimeAnim`).

## 6. Auto-contrôle (20 fonctions, graine 2026)

Tirage : `random.seed(2026); random.sample(lignes, 20)` sur les 132 lignes de `symbols/proofs.csv`
qui citent ce document ; chaque fichier est recompilé (`tools/mw_compare.py`) et la ligne de l'adresse
doit dire `MATCH`.

| Adresse | Nom | Fichier | Résultat |
|---|---|---|---|
| 8C086288 | `TObjComputer_render` | `TObjComputer.cpp` | MATCH (1/1) |
| 8C0EA4AC | `TAdOptions_dtor` | `TAdOptions.cpp` | MATCH (5/5) |
| 8C130AA4 | `TOKeyGenericSw_release_assets` | `TOKeyGenericSw.cpp` | MATCH (6/6) |
| 8C130BDC | `TOKeyGenericSw_render` | `TOKeyGenericSw.cpp` | MATCH (11/11) |
| 8C080C78 | `TMotorcycle_render` | `TMotorcycle.cpp` | MATCH (6/6) |
| 8C0A0D98 | `TCameraModePad_create` | `TCameraModePad.cpp` | MATCH (5/5) |
| 8C114464 | `TOKeyAncient02_update_on` | `TOKeyAncient02.cpp` | MATCH (0/0) |
| 8C11F810 | `TORainbowCave01_local_player_near` | `TORainbowCave01.cpp` | MATCH (3/3) |
| 8C11496C | `TOKeyAncient01_release_assets` | `TOKeyAncient01.cpp` | MATCH (6/6) |
| 8C0A51B0 | `camera_smooth_step_vec3` | `camera_8C0A5048.cpp` | MATCH (1/1) |
| 8C042EB4 | `TObjBoss2Tunnel_profile_init` | `TObjBoss2Tunnel.cpp` | MATCH (1/1) |
| 8C0809DC | `TObjParticle_dtor` | `TObjParticle.cpp` | MATCH (5/5) |
| 8C08605C | `TObjComputer_ctor` | `TObjComputer.cpp` | MATCH (8/8) |
| 8C0E1FE0 | `TWindowPartSmallText_ctor` | `TWindowPartSmallText.cpp` | MATCH (2/2) |
| 8C080B9C | `TMotorcycle_create` | `TMotorcycle.cpp` | MATCH (11/11) |
| 8C114A4C | `TOKeyAncient01_render` | `TOKeyAncient01.cpp` | MATCH (9/9) |
| 8C043088 | `TObjBoss2Tunnel_profile_get_distance` | `TObjBoss2Tunnel.cpp` | MATCH (0/0) |
| 8C0EA3EC | `TAdOptions_ctor` | `TAdOptions.cpp` | MATCH (11/11) |
| 8C0A0B58 | `TCameraModePad_activate` | `TCameraModePad.cpp` | MATCH (2/2) |
| 8C104C78 | `TWindowPartSprite_ctor` | `TWindowPartSprite.cpp` | MATCH (2/2) |

Résultat : **20/20** à l'octet. Relecture des rôles : les noms de `functions.csv` décrivent le code
relu (rendu, création, libération, profil de vitesse, caméra) ; aucune contradiction.

## 7. Points pour l'agent principal

1. Régénérer `symbols/translation-units.csv` et la couverture (`tools/rebuild.sh`) : 25 unités
   complètes de plus ; `TObjEnemy_8C0F7EA4.cpp` déclare maintenant `@unit-partial color_fade` (nom
   actuel de l'ancien trou `gap_8C0F7BF8`).
2. Signature à corriger (US3) : `vec3_step_toward` 8C0C553C est `(float *from, float *to, float step,
   float *out)` (P2.31) ; `symbols/signatures.csv` porte `(from, to, out, step)`.
3. Prototypes vus : `get_player_by_id` reçoit un `long` (aucune extension), `sjis_to_glyph_index` et
   `font_prepare_glyph_quad` un `long` transtypé par l'appelant (P2.32), `small_font_map_char` rend son
   argument ; `TObjBoss1Rock` (deux constructeurs, `init(pos, vel, big)`), `TBreakUpMdl` (constructeur à
   six paramètres), `TMovie` (parent, fichier, rappel), `TWindowAddition` (deux constructeurs de
   `TWindowBase` distincts, 8C0DB534 et 8C0DB570).
4. Champs vus (US4) : `TOKey` +0xE8..+0xF4 (image, nombre d'images, pas, motion de `TODecorBase`),
   `TODoorBase` +0x100/+0x104/+0x108 (interrupteur, mode, drapeaux), `TCameraModePad` +0x30/+0x34
   (angles X/Y), +0x70 (manette), +0x74 (distance), `TBreakUpMdl` +0x3C (paramètres de 28 octets).
5. `TAdOptions.cpp` déclare le constructeur de `TAdTitle` `(TObject *parent, long mode)` (unité de
   l'US2) ; seule la relocation 8C199BF0 est vérifiée.
6. Aucun outil `tools/match_*.py` modifié ; aucun téléchargement ; aucun commit. Le commit da3fe96
   (« phase 22 US2 ») contient déjà 27 fichiers de l'US1 (26 identiques à leur version finale, `TObjEnemy_8C0F7EA4.cpp` compris) (dont
   `TAdOptions.cpp`, `TBreakUpMdl.cpp`… ) ; restent à intégrer : `TBreakUpMdl.cpp` (ligne `@sym 8C31208C @47`),
   `TMovie.cpp`, `TWindowBase_8C0E8A24.cpp`, `small_font.cpp`, les 132 lignes de `symbols/proofs.csv`,
   `docs/45` et ce document.
7. `docs/45` : une ligne vide séparait deux lignes du tableau du §9 (après `TObjNewFloorWin`, ajout
   d'un autre chantier) ; retirée pour garder le tableau d'un seul tenant.

## 8. Fichiers touchés

- `tests/mwshc/units/` : 29 fichiers nouveaux (`gap_8C0A0658`, `camera_8C0A5048`, `unit_8C0C72F0`,
  `gap_8C09EFA4`, `window_text`, `entity`, `TObjBoss2Tunnel`, `TMotorcycle`, `TObjComputer`,
  `TODecorBase`, `TODoorBase`, `TOKeyAncient01`, `TOKeyAncient02`, `TOKeyGenericSw`, `TORainbowCave01`,
  `TObjBoss1Rock`, `TEneEffHamon`, `TAdOptions`, `TEnemyLookat`, `TCameraModePad`, `TObjParticle`,
  `TWindowPartSmallText`, `TWindowPartSprite`, `TBreakUpMdl`, `TWindowBase_8C0E8A24`, `slime_anim`,
  `TWindowAddition`, `TMovie`, `small_font`) ; `TObjEnemy_8C0F7EA4.cpp` modifié.
- `symbols/proofs.csv` : 132 lignes ajoutées à leur adresse.
- `docs/45-codegen-patterns.md` : P2.31, P2.32, P5.14, P7.25, P8.28, P8.29, P8.30 ; index rapide ;
  §9 ; note de bilan.
- `docs/97-units-15a.md` : ce document.
