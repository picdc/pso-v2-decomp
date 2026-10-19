# 86 — Classes hors `TObject` : dispositions, `this` typé, champs (phase 19, US2)

_2026-10-19. Suite de [82](82-classes-slots-4.md) §3 et [76](76-field-roles-7.md) §4._

## 1. Constat de départ

`tools/class_layouts.py` ne disposait que la famille `TObject`. Les 28 classes des racines hors
`TObject` (`TMaterialFade` et 4 filles, `TWindowPart` et 12 filles dont `vt8C2823C4`,
`TDebugEditInt/Hex/Float`, `TPvrWaveTexture`, `TItemAfsReader` et 2 filles, `exception`,
`bad_alloc`, `bad_exception`) n'avaient aucune structure dans `classes.h`. Leurs méthodes
gardaient `void *this` : 0 `this` typé sur 99 signatures.

## 2. Règle appliquée

Dans `tools/class_layouts.py` :

- **familles disposées** (`Hierarchy.is_laid_out`) : la famille `TObject`, plus les familles
  dont la racine a un constructeur ou un destructeur dans le code. Les 4 vtables orphelines de la
  RAM (8C2EC9B8, 8C4033F4, 8C4037CC, 8C58DB20) restent hors champ ;
- **vptr** : décalage calculé comme `tools/class_hierarchy.py` (installeurs de `vtables.csv`).
  +0x0 (`exception`), +0x4 (`TWindowPart`), +0x8 (`TDebugEdit*`), +0x14 (`TMaterialFade`,
  `TItemAfsReader`), +0x20 (`TPvrWaveTexture`) ;
- **racine hors `TObject`** : base de 0 octet, pas de `TObject obj`, champ
  `void **vtable` à son décalage (`certain`) ; les données avant le vptr appartiennent à la racine ;
- **en-tête `TObject`** : la règle « accès sous +0x20 écartés » ne vaut que pour la famille
  `TObject`. Hors `TObject`, seuls les accès au mot du vptr sont écartés (60 accès) ;
- **taille** : `+0x1E` n'est lu comme `sizeof` que pour `TObject`. Aucune classe hors `TObject`
  n'a de taille d'allocation : toutes les structures sont **ouvertes**, bornées par les accès ;
- **méthodes** : la famille `TObject` passe d'abord ; une fonction tenue par les deux familles
  resterait côté `TObject` (aucun cas aujourd'hui).

Dans `tools/signatures/pointers.py` : `isa(x, 'TObject')`, `lca` et `shape_type` excluent les
classes hors `TObject` (`self.outside`). `shape_type` (R8 de [77]) ne propose plus ces classes :
leurs petits champs dès +0x0 collent à n'importe quelle structure. Premier essai sans ce garde :
`njDrawD8`, `njCnkDirectGlobalOpaque` et `player_material_reset_color` lus comme
`TWindowPartSprite *` (faux). Dans `tools/field_names.py` : la chaîne `-` d'une racine hors
`TObject` est vide, et `load_method_classes` accepte ces familles.

**Non-régression** : avec `is_laid_out = is_tobject` (familles coupées), `class-fields.csv` et
`classes.h` sont identiques à la sortie complète pour toutes les classes `TObject` ; la sortie
complète n'ajoute que les 24 niveaux hors `TObject`. Aucune fonction n'est revendiquée par les
deux familles.

## 3. Résultats

| Mesure | Avant | Après |
|---|---|---|
| structures de `classes.h` | 1 114 | 1 142 (+28, toutes ouvertes) |
| lignes de `class-fields.csv` hors `TObject` | 0 | 112 (dont 6 `vtable`) |
| `this` typé (méthodes des 28 classes, `signatures.csv`) | 0 / 99 | 98 / 104 |
| autres pointeurs typés vers ces classes | 0 | 2 (`color_fade_step_rgb`, `material_fade_compute_color`) |
| champs nommés (`analysis-fields.csv`) | 0 | 80 (78 probables, 2 spéculatifs) |

Point fixe : une seconde passe de `infer_signatures.py` ne change rien pour ces classes.
`class_layouts.py --check` (75 720 assertions gcc), `check_types.py`, `gen_types.py --check` : verts.

**Correction** : `TPvrWaveTexture_update` (8C0306F0) était déclarée `TEF_PvrWave *this`. C'est le
slot 1 de la vtable 8C26C9D0 ; Ghidra lisait `this->obj.next` (+0xC, la texlist) et
`this->wave_buffer` (+0x20, en fait le vptr). Elle prend maintenant `TPvrWaveTexture *`.

**Rendu Ghidra** (copie `build/ghidra-p19-2`, `ApplyTypes`) : `TMaterialFade_fade_out` lit
`this->color_a = fVar1 - this->fade_step` ; `TWindowPartText_update` lit
`this->reveal_count = this->reveal_count + this->reveal_speed`.

## 4. Champs nommés

- `TMaterialFade` : `color_a/r/g/b` (+0x0..+0xC, le `NjsArgb` passé à `njSetConstantMaterial(this)`
  par 8C114E1C), `fade_step` (+0x10) ; `fade_level` (+0x18) de `TMaterialFadeColorAlpha` et de
  `TMaterialFadeAdditive` (deux sœurs).
- `TWindowPart` : `part_flags` (+0x0). `TWindowPartBlank` : `pos_x`, `pos_y`, `width`,
  `height` (spéculatif). `TWindowPartText` : `depth`, `reveal_count`, `text` (`char *`),
  `text_color`, `reveal_speed`. `TWindowPartSmallText` : `depth`, `text_color`, `number`.
  `TWindowPartRollingNumber` : `rolling_value`, `target_value`, `roll_step`.
  `TWindowPartTexture` : `depth`, `pos_x`, `pos_y`, `bar_max_length`, `bar_color`, `bar_length`,
  `max_value`, `value`. `TWindowPartGauge` : `shown_value`, `refresh_delay`, `base_color`,
  `gain_color`, `loss_color`. `TWindowPartSprite` : 12 champs (position, taille, profondeur,
  `u1/v1/u2/v2`, `color`, `texlist_ref`, `texture_index`). `TWindowPartInfoLine`,
  `TWindowPartNumber`, `TWindowPartModel`, `vt8C2823C4`, `TWindowPartShortcut` (`text`).
- `TDebugEditInt/Hex/Float` : `cursor`, `value_ptr` (`s32 *`, `u32 *`, `f32 *`), `digit_count`,
  `point_pos` (Float).
- `TPvrWaveTexture` : `texlist`, `phase`. `TItemAfsReader` : `data_buffer`, `adxf`,
  `reader_flags` (spéculatif).

Indice commun aux parties de fenêtre : le `draw` ajoute `c+0x10` / `c+0x14` (origine de la
fenêtre) à la position et calcule `z = -1/(c+0x34 + depth*0.299)`.

## 5. Indice pour l'US4 : `proximity_fade_*` sont des méthodes de `TMaterialFadeAlphaSaved`

- 8C1F1A00 (`proximity_fade_init`) est appelée par `TMaterialFadeAlphaSaved_ctor` (8C1F18C4) sur
  `this`, juste après l'installation de la vtable 8C2834DC, et par deux constructeurs sur
  `this+0x124` / `this+0x35C` (objet inclus). Elle écrit +0x18 = 1, +0x1C = 300.0, puis appelle le
  slot +0x14 (`hide`) par le vptr +0x14 (P4.28). Même forme que `camera_fade_init` (8C178484)
  pour `TMaterialFadeAlpha` (+0x18 = 1, slot +0x10 `show`).
- 8C1F1A50 rend `color_a < 0` (+0x0 de `TMaterialFade`).
- 8C1F1A5C range dans +0x18 (entier 0 / 1, lu `1.4013e-45` par Ghidra, P7.8) le test « œil de
  `camera_ctrl` à moins de +0x1C » et rend `color_a > -1.0` (comme `is_visible`).
- Noms proposés (non appliqués) : `TMaterialFadeAlphaSaved_init_proximity`,
  `TMaterialFadeAlphaSaved_is_fading`, `TMaterialFadeAlphaSaved_update_camera_range` ; et
  `TMaterialFadeAlpha_init` pour 8C178484. Avec ce préfixe, `named_methods` les rattache à la
  classe : +0x18 (`in_range`, s32) et +0x1C (`range`, f32) entrent dans la disposition.

## 6. Impasses

- **6 `this` restent `void *`** : `TWindowPart_draw`, `TWindowPartBlank_draw`,
  `TWindowPartTexture_dtor`, `TWindowPartSmallText_dtor` (corps vides : aucun flot), et
  `TMaterialFade_begin_material` / `_end_material` (8C114E1C passe `this` à
  `njSetConstantMaterial(NjsArgb *)` : conflit de type, docs/48 §5).
- **23 méthodes sans signature** (synth les rejette : arités de slot différentes) : les `draw`
  à deux paramètres, `TWindowPartGauge_update`, `TWindowPartTexture_update*`, les
  `fade_out/fade_in/is_visible` de `TMaterialFadeAdditive`, `TMaterialFade_dtor`, les
  méthodes de `exception` (`__dt__`, `what__`). Leur `this` vient de l'étape `this-only` de
  `ApplyTypes` quand le flot le permet.
- **`TWindowPartGauge` +0x30..+0x5C** : couleur cible, courante et pas RGB du fondu
  (`color_fade_step_rgb` 8C0F7CF0). La fonction n'est pas une méthode : ces octets ne sont pas
  des champs de la disposition, et `analysis-fields.csv` ne crée pas de champ.
- **Bases absentes de l'inventaire** : `TDebugEdit*` dérivent d'une base abstraite
  (`vt8C26D21C`, P4.12) qui porte +0x0..+0x8 ; `TItemAfsReader_dtor` installe une autre vtable
  (8C27DD44) en +0x14 : base inline non répertoriée. Les dispositions mettent ces octets dans la
  racine connue.
- **Chaînes en ligne** : `TDebugEditInt` +0x14 et `TDebugEditFloat` +0xC sont des tampons
  `char` dont seule l'adresse sert ; pas de champ (taille inconnue).
- **`TWindowPartModel_draw`** : Ghidra y place `this` en `param_2` ; seuls `depth` (spéculatif),
  `pos_x`, `pos_y` nommés. `TWindowPartShortcut` +0x1C/+0x1D (icônes, `'-'` = aucune), +0x24..+0x34 :
  laissés.
- Aucune valeur de dump n'a servi (les instances des dumps sont repérées par le vptr +0x18).

## 7. Auto-contrôle (graine 2026)

20 éléments tirés parmi les 180 produits (80 champs, 100 pointeurs typés), relus contre le
désassemblage ou l'export : 20/20 conformes (`height` reste spéculatif, cohérent avec sa
confiance). Tirage : `TWindowPartGauge.gain_color`, `TPvrWaveTexture_dtor`,
`TMaterialFadeColorAlpha_is_visible`, `TWindowPartRollingNumber_update`,
`TWindowPartShortcut_update`, `TWindowPartBlank.height`, `TWindowPartSprite.u1`,
`TMaterialFadeAlpha_ctor`, `TItemAfsReader_dtor` (vptr `mov.l r0,@(20,r13)`, 8C193CFC),
`TMaterialFade_ctor` (8C114D40), `TWindowPart_update`, `TMaterialFade_fade_out`,
`TMaterialFadeAdditive_hide`, `TMaterialFadeColorAlpha_fade_out`, `TWindowPartBlank_ctor2`,
`TWindowPartText_dtor`, `TWindowPartSprite.color` (`njSetQuadTexture(texture_index, color)`),
`TDebugEditFloat.cursor`, `TWindowPartModel_dtor`, `TPvrWaveTexture.texlist`.
