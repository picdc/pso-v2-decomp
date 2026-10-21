# 121 — Rôles des champs, suite (phase 30, US2)

_2026-10-21. Chantier US2 de `specs/029-units-fields-16/` (SC-002). Aucune copie Ghidra :
export versionné `build/decomp`, image et désassemblage seulement._

**Point d'étape : SC-002 non atteint.** +239 champs pour un objectif de 400. Le réservoir est
épuisé (§ 1) : il ne restait que 785 champs anonymes, dont 333 écrits sans lecteur et 102 jamais
accédés dans le code. Le reste du lot est vérifié et intégrable tel quel.

Suite de [115](115-field-roles-14.md). Même méthode : lecture du code, fusion comme source
`analysis` par (classe, décalage), confiance `probable`, note citant fonctions et adresses.
Outils non versionnés repris de `build/p27-us2/` dans `build/p30-us2/` (chemins réécrits ;
`fu.py` tolère l'absence de `scan.pkl`). Nouveaux : `quad.py` (blocs `NjsQuadTexture` passés
par adresse depuis un objet → composantes anonymes), `genquad.py` (lignes des 8 composantes),
`rd.py` (champs anonymes lus au moins une fois).

| Fichier | Rôle | Écrit |
|---|---|---|
| `symbols/analysis-fields.csv` | 6 000 → **6 239** lignes (+239) | `build/p30-us2/mk.py` depuis `lot01..03.txt` |
| `symbols/field-names.csv`, `class-fields.csv`, `types/classes.h` | régénérés, format inchangé | **générés** |
| `tools/field_names.py`, `tools/class_layouts.py` | **inchangés** | — |
| `docs/45-codegen-patterns.md` | inchangé (aucun pattern de code nouveau) | — |

## Résultat

| Mesure | Avant (HEAD eb0b598) | Après |
|---|---|---|
| champs nommés (`field-names.csv`) | 6 440 | **6 679** (+239) |
| `class-fields.csv` | 7 246 champs ; 6 461 nommés | 7 246 champs ; **6 700** nommés |
| noms perdus / changés ; types changés | — | **0 / 0 ; 0** |
| `class_layouts.py --check` | 0 erreur | **0 erreur** (77 928 assertions ; redéfinitions 0) |
| `check_types.py` / `check_globals.py` | OK / OK | **OK / OK** |
| `check_proofs_symbols.py` | 0 | **0 contradiction** |
| point fixe `field_names.py` + `class_layouts.py` | — | **1er tour** (md5 identiques au 2e tour) |
| indépendance de l'export | — | **identique à l'octet** (327 accès réécrits dans 42 fonctions) |

SC-002 : **+239 (objectif ≥ 400, non atteint)** ; 18 classes ; auto-contrôle **20/20** (§ 5).
Aucune ligne ne repose sur les dumps RAM ; aucun nom `pointee-type` remplacé ; aucun nom existant
changé.

## 1. Réservoir restant (pourquoi 400 n'est pas atteignable honnêtement)

Au départ : 7 246 champs dans `class-fields.csv`, **785 anonymes** sans nom `pointee-type`. Les
247 champs `pointee-type` ne comptent pas (les renommer ne fait pas monter le total). Une ligne
`analysis` ne peut nommer qu'un champ qui existe déjà (`src_analysis` écarte les autres).

| Catégorie (avant ce lot) | Champs |
|---|---:|
| quads de menus et positions associées (impasse [104] / [108]) | 224 |
| écrits seulement (ctor, `reset`, remise à 0), hors quads | 333 |
| jamais accédés dans l'export (`TProtocol` 66 et `TMapCsnCtrl` 13 : pointeurs vus seulement dans les dumps, `dumps-patched`) | 102 |
| lus au moins une fois, hors quads | 126 |

Après ce lot : **546 anonymes** ; parmi eux, environ 110 lus, presque tous en impasse (§ 4).
Nommer 160 champs de plus demanderait de nommer des champs écrits sans lecteur, ce que la règle
interdit (précédent : `TDisplayTest` +0x261 retiré en [115]).

## 2. Quads de menus (impasse de [104] et [108] reprise) — 208 lignes

Chaque bloc est un `NJS_QUAD_TEXTURE` (`x1 y1 x2 y2 u1 v1 u2 v2`, `symbols/types/sdk.h`, API
Katana R10.1) dont l'adresse est passée à `njDrawQuadTexture`, ou indexé comme tel. Les
composantes reçoivent `<rôle>_x1` … `<rôle>_v2`, comme les quads déjà nommés d'autres écrans
(`choice0_x1`, `frame_left_x1`, `top_quad0_x1`, `quad1_x1`). `quad.py` liste les blocs ; seuls
ceux dont les 8 composantes étaient anonymes sont pris.

| Classe | Blocs | Rôles |
|---|---:|---|
| `TDisplayTest` | 18 | `button_lit` / `button` (+0x20 / +0x40 : bouton choisi ou non, x/y réécrits par `display_test_draw` 8C1A5EDC pour chaque choix) ; `choiceN_lit` / `choiceN` (+0x60..+0x100 : libellé dessiné si `cursor == N` ou non) ; `static_quad0..2` (+0x120..+0x160, texture 10) ; `countdown_quad0..4` (+0x180..+0x200 : tableau de 5 indexé par `test_frames / 30` dans `TDisplayTest_draw_sprite` 8C1A63D4) ; `window_quad0/1` (+0x220 / +0x240, profondeur de `message_window`) |
| `TAdTitle` | 3 | `logo_left` / `logo_mid` / `logo_right` (x 0..256 / 256..512 / 512..639 au ctor 8C199BF0 ; `TAdTitle_render` 8C199F98) |
| `TAdVMSelect` | 2 | `card` / `card_lit` : gabarits (uv identiques à ceux de `TAdVMSelect_render` 8C19B3FC) ; `render` relit seulement `card_x1/y1` comme origine de la grille |
| `TAdVMPlayer` | 1 | `icon` (32×32, `draw_texture_8C1C3FAC`) |
| `TAdVmuSpace`, `TAdIspNotFound` | 1 + 1 | `banner` (192;376..448;404) |

Lignes associées (lot 2, 16) : `TDisplayTest.countdown_scale_x/y` (+0x268 / +0x26C, facteur
appliqué au quad du compte à rebours), `TAdTitle.zoom_center_x/y` et `zoom_scale_x/y`
(+0x8C..+0x98, zoom de sortie du logo dans `TAdTitle_run_task` 8C199DB8), `TAdVMPlayer`
`name_text_x/y`, `level_text_*`, `type_text_*`, `id_text_*`, `time_text_*` (+0x200..+0x224,
positions de `TAdVMPlayer_layout_name_window` 8C1C3CA0 relues par `draw_polygon_8C1C3D90` en face
des libellés `Level` / `Type` / `ID` / `Time` de 8C334424..8C334432).

Composantes écrites seulement par le ctor : elles font partie d'un bloc passé entier à
`njDrawQuadTexture`, donc lues par la bibliothèque (`njDrawQuadTexture` 8C397FDE lit les 8 mots).
Seul `TAdVMSelect.card_lit` est un gabarit jamais dessiné (note explicite).

## 3. Autres champs (lot 3, 15)

| Champ | Indice |
|---|---|
| `TItemAttacker` +0x24 `attack_type`, +0x34 `attack_power` | `AttackInfo` rempli par `TItemWeapon_fire_shot` 8C076A54 (`player_attack_get_type`, `attack_power_table[]`) ; `resolve_hit` 8C1C6ED0 les passe en r7 / fr4 à `TItem::apply_hit` (vtable +0xF0, preuve `tests/mwshc/units/TItemAttacker.cpp`) |
| `TTecSlicer` +0x118 `attack_type`, +0x11C `attack_power` | mêmes sources dans `TItemWpnSlicer_on_attack` 8C07859C ; `TTecSlicer_hit_target` 8C13804C : `exts.w` → r7, `fmov @r3,fr4` (désassemblage 8C138092..8C1380B0) vers vtable +0xF0 |
| `TObjEneDf2Bringer_Eff_Laser` +0x108 `attack_power` | `HitInfo.power` de l'`AttackDesc` passé à `attack_probe_hit_targets` (8C104A34) |
| `TObjBoss1Crater` +0x100 `attack_kind` | 1, ou 0x13 en Ultimate (8C07C890) ; `HitInfo.kind` (8C07CACC) |
| `TObjEneRe2Flower_Bomb` +0x11C `probe_push` | `ProbeFlags.push` du couple +0x11C / `hit_target_mask` +0x120 (8C05ED1C) |
| `TPhotonLine` +0x360 `effect_scale` | paramètre `scale` de `photon_effect_list_add` (8C168008) |
| `TObjGrass` +0x3B4 `jump_distance` | distance cible + rayon + 30, au moins 100 (8C04E804) |
| `TObjRaderCol` +0xA0 `check_delay` | décrémenté tant que ≥ 4, sinon test de distance (8C1C47C4) |
| `TBoss1DragonEffTail` +0xEC `node_points` | `o` du ctor ; milieu de o+0x24 et o+0x78, boucle de 17 points (8C07C57C) |
| `TBoss2PhotonPad` +0x20 `bullet_origin` | passé en arg4 de `TBoss2PhotonBullet_ctor` qui en lit x/y/z |
| `TTecGiZonde` +0x152 `target_sphere` | indice de sphère (×0x2C, +0x1C) des enregistrements de 8 octets de `targets` |
| `TWindowDD_WS_String` +0x68 `draw_mode` | 5e argument du ctor ; modes 1 et 3 ; passé à `draw_texture` |
| `TObjEneMe3Shinowa` +0x3F0 `orbit_slot` | tirage 0..4 du vrai Shinowa transmis aux mirages ; ×0x3333 = cinquième de tour (8C0D6D04) |

Ligne écartée au contrôle : `TObjEneRe4Sorcerer` +0x418 `material_fade` (nom déjà pris par le
vptr +0x42C de l'objet incorporé, [108]).

## 4. Impasses

- **`TCameraCtrl` +0x24..+0x64** : `TCameraCtrl_apply_behavior_goal` 8C0A0ED0 est appelée par
  `TCameraCtrl_update_behaviour` avec l'objet de mode actif (`8C30ED28[camera_mode]`), pas avec
  `camera_ctrl` ; ses lectures +0x40..+0x60 ne disent rien de `TCameraCtrl`. La copie de
  `camera_behaviour_submit_request` reste sans lecteur côté `TCameraCtrl`. Le nom de la fonction
  (préfixe de classe) est à revoir par le chantier des signatures (docs/45 P4.29).
- **`TAttackTrace` +0x30 / +0x38 / +0x40 / +0x50** : tableaux de points de deux filles
  (`_Polygon` pas 0x20, `_Texture` pas 0x30) superposés dans la base ; union de fait.
- **`TNpcPlayer` +0x70 / +0x72 / +0x74** : compteurs de répliques selon des bits de
  `leader_ctrl` +0x90 dont le sens n'est pas établi (le bit 1 de +0x8C est « en mouvement »,
  pas le bit 2 de +0x90).
- **`TItemMag` +0x220**, **`TObjEnePanarmsAtkColli` +0x3A8**, **`TObjDFHorming` +0x37C** :
  valeurs passées à des slots virtuels dont le rôle varie selon la classe appelée.
- **`TShopJudgmentItemWindow` +0x4C** : recopié dans `judged_item_id` par trois gestionnaires ;
  aucun écrivain visible.
- **`TObjResultWin` +0x134** : seconde durée affichée sous `language_text[0xb][0x150]` ;
  libellé non lu, écrivain non visible.
- **Objets enfants jamais affectés** (`TAdFlashRegClear` +0x28 / +0x2C, `TAdGuildCardLoad` +0x28,
  `TAdPSOConv` +0x2C, `TAdServerNotice` +0x2C, `TVmuFileTaskWait` +0x20 / +0x24,
  `TObjCity_Season_*` +0xEC / +0xF0) : détruits par le dtor mais jamais écrits non nuls.
- Reconduits de [108] / [115] : rôles variables selon l'état (Dragon, loup, De Rol Le, Berura,
  Bm3Fly, Shinowa +0x430), `TObjBase` +0x24, `TObjMoja` +0x3A4, `TOKeyGenericSw` +0x120..+0x12C.
- **`TProtocol` (66) et `TMapCsnCtrl` (13)** : pointeurs vus seulement dans les dumps patchés,
  aucun accès dans le code : rien à nommer sans indice de code.

## 5. Vérifications

```text
sh build/p30-us2/regen.sh                 # rows 239 bad 0
python3 build/p30-us2/vrf.py              # ok 239 (chaque note cite une fonction qui accède au champ)
python3 build/p30-us2/mk.py               # 6239 lignes, 239 ajoutées
python3 tools/field_names.py && python3 tools/class_layouts.py   # x2 : md5 identiques
python3 tools/class_layouts.py --check    # 77 928 assertions, 0 erreur ; redéfinitions 0
python3 tools/check_types.py              # OK
python3 tools/check_globals.py            # OK
python3 tools/check_proofs_symbols.py     # 0 contradiction
python3 build/p30-us2/rename_export.py    # copie : 327 accès réécrits dans 42 fonctions
python3 tools/field_names.py --decomp build/p30-us2/decomp-named --out build/p30-us2/fn-indep.csv
cmp build/p30-us2/fn-indep.csv symbols/field-names.csv   # identique
```

## 6. Auto-contrôle

`random.seed(2026); random.sample(dec1, 20)` sur les 239 lignes, relues contre l'export et le
ctor : **20/20 conformes**. Le tirage tombe surtout sur les quads (poids 208/239).

| Champ | Verdict |
|---|---|
| `TDisplayTest` +0x98 `choice0_u2` | ✔ bloc +0x80 +0x18 ; 8C1A5EDC dessine +0x80 si `cursor != 0` |
| `TDisplayTest` +0x164 `static_quad2_y1` | ✔ bloc +0x160 +4 ; texture 10 |
| `TDisplayTest` +0x220 `window_quad0_x1` | ✔ `njDrawQuadTexture(&+0x220, -1/(depth+0.1495))` |
| `TDisplayTest` +0x22C `window_quad0_y2` | ✔ bloc +0x220 +0xC |
| `TAdTitle` +0x80 `logo_right_v1` | ✔ bloc +0x6C +0x14 = 0.65625 au ctor |
| `TAdVMPlayer` +0x218 `id_text_x` | ✔ 458 ; valeur +0x1AE dessinée à (`+0x218`, `+0x21C`) |
| `TDisplayTest` +0x88 `choice0_x2` | ✔ bloc +0x80 +8 |
| `TTecSlicer` +0x118 `attack_type` | ✔ `exts.w` → r7 de vtable +0xF0 ; source `player_attack_get_type` (8C07859C) |
| `TDisplayTest` +0x104 `choice2_y1` | ✔ bloc +0x100 +4 ; dessiné si `cursor != 2` |
| `TObjBoss1Crater` +0x100 `attack_kind` | ✔ 1 / 0x13 ; `uStack_28` = `HitInfo.kind` |
| `TAdTitle` +0x50 `logo_mid_y1` | ✔ bloc +0x4C +4 = 34.0 |
| `TAdTitle` +0x68 `logo_mid_v2` | ✔ bloc +0x4C +0x1C = 0.65625 |
| `TDisplayTest` +0x258 `window_quad1_u2` | ✔ bloc +0x240 +0x18 |
| `TDisplayTest` +0x1CC `countdown_quad2_y2` | ✔ bloc +0x1C0 = (&+0x180)[2·8] ; +0xC |
| `TAdIspNotFound` +0x30 `banner_x1` | ✔ 192.0 ; `njDrawQuadTexture(&+0x30, 0.1)` |
| `TAdTitle` +0x34 `logo_left_x2` | ✔ 256.0 |
| `TDisplayTest` +0x250 `window_quad1_u1` | ✔ bloc +0x240 +0x10 |
| `TAdVMPlayer` +0x204 `name_text_y` | ✔ 256 ; base des lignes +20 |
| `TAdVMPlayer` +0x1EC `icon_y2` | ✔ 289.0 (257 + 32) |
| `TAdVmuSpace` +0x48 `banner_u2` | ✔ 1.0 ; bloc +0x30 +0x18 |

**Noms fragiles** : `TAdVMSelect.card_lit_*` (gabarit jamais dessiné), `TObjRaderCol.check_delay`
(valeur initiale 3 : le décompte ne s'exerce que si une autre écriture le porte à 4 ou plus),
`TBoss1DragonEffTail.node_points` (structure pointée non typée).

(`build/p30-us2/` n'est pas versionné ; `analysis-fields.csv` est la source de vérité.)
