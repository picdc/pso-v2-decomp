# 83 — Rôles des champs, suite (phase 18, chantier US4)

_2026-10-19. Chantier US4 de `specs/017-editors-classes-sdk-fields/` (SC-004). Copie Ghidra réservée :
`build/ghidra-p18-4` (non utilisée : tout le travail se fait sur l'export versionné)._

Suite de [76](76-field-roles-7.md). Même méthode : lecture du code, fusion comme source
`analysis`, clé de classe = nom de l'export, résolution par vtable pour les clés `vt8C…`.

| Fichier | Rôle | Écrit |
|---|---|---|
| `symbols/analysis-fields.csv` | 2 908 → **3 399** lignes (+491) | à la main, assemblé par `build/p18-us4/mk.py` |
| `symbols/field-names.csv`, `class-fields.csv`, `types/classes.h` | régénérés, format inchangé | **générés** |
| `tools/field_names.py`, `tools/class_layouts.py` | inchangés | — |
| `docs/45-codegen-patterns.md` | inchangé (aucun pattern de code nouveau) | — |

## Résultat

| Mesure | Avant (HEAD) | Après |
|---|---|---|
| lignes `analysis` nouvelles | — | **491** |
| champs nommés (`field-names.csv`) | 3 330 | **3 820** |
| noms changés | — | **0** |
| `class-fields.csv` | 7 042 champs | 7 042 champs ; **3 833** nommés |
| `class_layouts.py --check` | 0 erreur | **0 erreur** (75 407 assertions) |
| `check_types.py` | — | 52 erreurs, **toutes** dues aux 10 vtables renommées par l'US3 (§ 5) |

SC-004 : **+491 champs (objectif ≥ 400)** ; auto-contrôle **20/20** (§ 6) ; point fixe au
deuxième tour ; indépendance vérifiée (§ 5).

Écart 3 820 − 3 330 = 490 : +491 lignes de ce lot, +14 lignes `analysis` existantes reclassées
sous les nouveaux noms de l'US3 (`TAdIspPassword`…), −15 lignes `pointee-type` de ces mêmes
classes, absentes tant que l'export garde les noms `vt8C…` (§ 5).

## 1. Méthode

Outils non versionnés repris de `build/p17-us1/` dans `build/p18-us4/` (chemins changés) :
`rank.py`, `clsx.py`, `show.py`, `body.sh`, `add.py`, `chk.py`, `mk.py`, `rename_export.py`.
Nouveau : `quad.py` produit les 8 lignes d'un `NJS_QUAD_TEXTURE` logé dans l'objet (x1, y1, x2,
y2, u1, v1, u2, v2) ; il cite l'appel `njDrawQuadTexture(&f_XXXX)` et l'écriture du
constructeur. `dec0.csv` reprend `analysis-fields.csv` de départ ; `dec1.csv` porte le lot.

Règles inchangées : pas de nom vague seul, nom unique le long des ancêtres et descendants
(`chk.py`), largeur compatible, confiance `probable`, note citant fonctions et adresses.

**Aucune ligne ne repose sur les dumps RAM** (consigne de l'utilisateur : 22 des 23 dumps
portent des patchs newserv). Toutes les notes citent du code.

## 2. Classes traitées (14)

| Famille | Lignes | Contenu |
|---|---:|---|
| écrans frontaux | 302 | `TAdDifficultySelect` 84 (4 lignes de choix, cadre en 3 parties et sa variante, `cursor_index`, `max_difficulty`, `decided`, `leave_timer`) ; `TAdNetModeSelect` 68 (même gabarit, 2 choix, `input_result`) ; `TAdDialing` 54 (bandeau en 3 parties et son resserrement de fermeture, bandes basses, icône, `ppp_state`) ; `TAdGuideButton` 48 et `TAdQuestVM` 48 (icônes, 4 vignettes de haut d'écran, cartes de la VM) |
| fin du jeu | 53 | `TEndingScene` : 6 quads (fonds A / B en 2 parties, images 300×300), `scene_state`, `state_timer`, `pose_index`, `picture_index`, `fps` (30 ou 25) |
| tracé de ligne | 39 | `TAdDrawLineTask` : départ / arrivée (x, y, z, couleur), vitesse, largeur, pas par image (position et 4 octets de couleur), normale, 4 sommets de `njDrawPolygon` |
| radar | 35 | `TRaderMapCore` : `NJS_SPRITE` de la boussole et ses deux `NJS_TEXANIM`, `zoom_level`, `zoom_speed`, `marker_size`, modèles de marqueurs, `startup_delay` |
| boss | 46 | `TBoss2DeRolLe` 42 (deux structures `trapezoid_motion` complètes, couloirs de nage, points de segments, son de nage, lueur, rayon laser), `TBoss1Dragon` 4 (`turn_sign`, `circle_angle`, `sector_fill_count`, `hit_attack_type`) |
| ennemis, joueur, caméra | 16 | `TObjEnePanBARA` (point d'ombre au sol), `TObjEneBm3Fly` (cercle et attaques), `TObjPlayer` (`invincible_timer`, `telepipe_owner_id`, `draw_y_offset`, historique des positions), `TCameraModePlayer.look_y_bias` |

Les quads et sprites forment 364 lignes (74 %). Leurs rôles sont lus au dessin (ordre des
appels, conditions, coordonnées), pas devinés. Les classes de jeu demandées (états nommés en
phase 17) ont surtout des champs partagés entre états (§ 4) ; elles donnent 62 lignes (De Rol Le, Dragon, Pan Arms, Bm3Fly, joueur, caméra).

### Structure `trapezoid_motion` (De Rol Le)

`trapezoid_motion_plan` (8C143438) et `trapezoid_motion_step` (8C1434C4) lisent : +0 état,
+4 accélération, +8 décélération, +0xC vitesse maximale, +0x10 vitesse, +0x14 distance,
+0x18 distance parcourue, +0x1C point de freinage. Les deux instances `swim_motion` (+0x684)
et `sink_motion` (+0x6A4) sont nommées champ par champ (`swim_accel` … `sink_brake_point`) ;
`sink_speed` (+0x6B4) existait déjà et concorde.

## 3. Noms `pointee-type` remplacés

Aucun. Un essai (`TBoss4Type3` +0x524 `attack_trace_2`, à la place de `attack_trace_polygon`)
a été retiré : le type `pointee-type` n'était pas recalculé de la même façon avec l'export
renommé (§ 5).

## 4. Impasses

- **Champs partagés entre états** : `TBoss2DeRolLe` +0x700..+0x728 et +0x6C4 (chaque état y
  range autre chose : drapeau de fin, origine, sens) ; +0x714 (angle ou pointeur selon l'état) ;
  `TBoss1Dragon` +0x83C (vitesse angulaire du cercle, base d'angle du vol…), +0x82C / +0x830
  (déjà en [76]) ; `TObjEneBm3Fly` +0x3FC (seuil de distance en cercle, autre usage à la mort).
- **`TBoss2DeRolLe` +0x628..+0x634** : quatre flottants à 1.0 copiés dans des globales
  (8C4EAE80..8C) qu'aucun code ne relit. Rôle inconnu.
- **Dragon** : +0x604..+0x60C, +0x668 / +0x66C (copies écrites, jamais relues) ; +0x718
  (objet appelé par +0x18 / +0x20 / +0x28, type inconnu) ; tableau de 12 rayons de secteurs à
  +0x6C4 hors de la disposition (`field_0x6c4`).
- **`TObjPlayer` +0x350** : mot de drapeaux (92 accès, bits sans lien entre eux). Laissé.
- **`TBoss4Type1/3`** : champs d'actions aléatoires empaquetés dans `send_dark_falz_actions`
  (+0x3A8..+0x3C0) ; sens de chaque champ non établi.
- **`TObjEneMe1Canadin` +0x434..+0x480** : quatre groupes de 6 mots écrits au dessin ; structure
  non identifiée.
- **`TObjEneRe7Berura` +0x3E0 / +0x3E4** : couleurs copiées dans des globales du dessin ; rôle
  exact non lu.
- **`TRaderMapCore` +0x140..+0x14C** (640, 480, 544, 128) : écrits au constructeur, jamais lus.
- **`TAdDifficultySelect` +0x2C** (résultat de la saisie) n'existe pas dans la disposition
  (`field_0x2c`) : non nommé.

## 5. Vérifications

```text
python3 build/p18-us4/chk.py                 # rows 491 bad 0
python3 build/p18-us4/mk.py                  # 3399 lignes
python3 tools/field_names.py && python3 tools/class_layouts.py   # x2, md5 identiques
python3 tools/class_layouts.py --check       # 75 407 assertions, 0 erreur ; redéfinitions 0
python3 tools/check_types.py                 # 52 erreurs : types vt8C26C9FC ... vt8C28D358
```

**`check_types.py`** : les 52 erreurs sont des « type inconnu 'vt8C…' » dans les signatures des
10 classes renommées par l'US3 (commit aef9a34). Les signatures gardent les noms `vt8C…`
jusqu'à la reconstruction ; aucune ne touche ce lot.

**Point fixe et sorties précédentes** : `field_names.py` lit `class-fields.csv` produit au tour
précédent. Une ligne `analysis` sans type qui remplace un `pointee-type` peut donc changer le
point fixe (cas `TBoss4Type3` +0x524, retiré). Le point fixe final est obtenu en repartant des
sorties de HEAD ; deux tours donnent les mêmes md5.

**Indépendance vis-à-vis de l'export** : `rename_export.py` réécrit, dans une copie de
`build/decomp`, les accès `this->f_XXXX` avec les noms nouveaux (505 noms, 1 023 accès dans
72 fonctions) ; `field_names.py --decomp` sur cette copie donne un fichier **identique à
l'octet** à `symbols/field-names.csv`.

**Aucun nom perdu** parmi les clés de HEAD, sauf 15 lignes `pointee-type` des classes
renommées par l'US3 (`vt8C28458C` 5, `vt8C284570` 4, `vt8C2829B8` 3, `vt8C282894` 2,
`vt8C28D358` 1) : leur source est l'export, qui porte encore les anciens noms.

## 6. Auto-contrôle

20 lignes tirées par `random.seed(2026); random.sample(lignes, 20)` sur `dec1.csv` (491
lignes), relues contre l'export : **20/20 conformes**.

| Classe | Champ | Verdict |
|---|---|---|
| `TAdDifficultySelect` +0x6C | `choice1_u2` | ✔ 8C0EC750 = 1.0 ; quad +0x54 dessiné par 8C0ECEF8 |
| `TAdNetModeSelect` +0xC0 | `frame_right_y1` | ✔ ctor = 180 ; 8C0EC32C l'écrit (curseur × 93 + 180) |
| `TAdGuideButton` +0x38 | `first_icon_v1` | ✔ = 0.4453125 ; quad +0x24 |
| `TObjEneBm3Fly` +0x45C | `attack_count` | ✔ 8C0563B8 : `+= 1` à l'image 9 ; `< 4` relance |
| `TAdGuideButton` +0x4C | `second_icon_x2` | ✔ = 357 ; quad +0x44 dessiné si le second texte existe |
| `TAdQuestVM` +0x9C | `top_quad1_v2` | ✔ = 0.390625 ; `njDrawQuadTexture(&f_0080; 0.5)` |
| `TObjEnePanBARA` +0x3C0 | `shadow_pos_x` | ✔ 8C15EA6C : `entity_find_floor(this; &f_03C0; …)` puis `njTranslateEx` |
| `TAdDifficultySelect` +0x4C | `choice0_u2` | ✔ = 1.0 ; quad +0x34 |
| `TRaderMapCore` +0x94 | `startup_delay` | ✔ ctor = 3 ; 8C10195C `-= 1` |
| `TAdDifficultySelect` +0x124 | `alt_frame_mid_u1` | ✔ = 0.7109375 ; v 0.21875..0.4375 |
| `TRaderMapCore` +0x168 | `marker_model_2` | ✔ `models[1].object` ; dessiné par 8C102468 |
| `TAdQuestVM` +0x3C | `card_v2` | ✔ = 0.671875 ; même v2 que la carte dessinée |
| `TAdQuestVM` +0x68 | `top_quad0_x2` | ✔ = 220 (148 + 72) |
| `TAdGuideButton` +0xA4 | `top_quad2_x1` | ✔ = 246 |
| `TAdDialing` +0x90 | `banner_right_y1` | ✔ = 34 |
| `TEndingScene` +0x6C | `back_a_edge_u2` | ✔ = 0.1953125 (bord x 0..100) |
| `TAdGuideButton` +0xC8 | `top_quad3_y1` | ✔ = 150 |
| `TAdGuideButton` +0x94 | `top_quad1_u1` | ✔ = 0.0 |
| `TEndingScene` +0xE4 | `picture_b_u1` | ✔ = 0.0 ; texture `picture_index * 2 + 3` |
| `TAdDrawLineTask` +0x74 | `v0_color` | ✔ ctor : `= start_color` ; `njDrawPolygon(&f_0068; 4; 1)` |

L'échantillon reflète la part des quads (14 / 20). **Noms fragiles**, à relire en priorité :

- `TBoss2DeRolLe.segment_points` : tableau de points (pas 0xC) dont le premier est le milieu des
  points de nœuds 0 et 9 ; « segment » du corps déduit des éclaboussures ;
- `TBoss2DeRolLe.near_point_b_*` : point rapproché de la caméra, rôle exact de la source
  (+0x4F0) inconnu ;
- `TAdGuideButton.top_quad0..3` et `TAdQuestVM.top_quad0..3` : vignettes de haut d'écran au rôle
  non lu (mêmes coordonnées de texture dans les deux classes) ;
- `TAdQuestVM.card_sel_*` : écrit au constructeur seulement ;
- `TObjPlayer.draw_y_offset` : seul lecteur, le dessin du corps ;
- `TEndingScene.fps` : 25 si `display_test_is_active() == 1` (supposé 50 Hz).

## Commandes

```bash
python3 build/p18-us4/rank.py
python3 build/p18-us4/clsx.py TBoss2DeRolLe 3
python3 build/p18-us4/quad.py TAdDialing 4C banner_left "8C0EACBC render: ..."
python3 build/p18-us4/add.py build/p18-us4/dec1.csv < lot.txt
python3 build/p18-us4/chk.py && python3 build/p18-us4/mk.py
python3 tools/field_names.py && python3 tools/class_layouts.py && python3 tools/class_layouts.py --check
```

(`build/p18-us4/` n'est pas versionné ; `analysis-fields.csv` est la source de vérité.)
