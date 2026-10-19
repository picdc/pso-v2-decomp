# 89 — Cohérence preuves ↔ symboles (phase 20, US1)

_2026-10-19. Chantier US1 de `specs/019-consistency-signatures-units/` (SC-001)._

Ce document fait suite à [43](43-proof-feedback.md), [56](56-proof-feedback-2.md) et
[69](69-proof-feedback-3.md). Il contrôle toutes les fonctions prouvées à l'octet contre les
symboles, corrige les contradictions et ajoute un contrôle au pipeline. Les mesures portent sur
l'état du dépôt de fin de phase 19, plus les preuves que l'US3 ajoutait en parallèle (31
fonctions de plus à la date du contrôle). `tools/rebuild.sh` n'a pas été lancé.

## Résultat

| Mesure | Valeur |
|---|---:|
| Fonctions prouvées contrôlées (fin de phase 19) | **4 961 / 4 961** (+31 de l'US3 en cours : 4 992) |
| Fichiers `@unit` contrôlés | 536 |
| Contradictions bloquantes relevées | **11** (2 classe, 2 nom d'outil, 3 `this`, 4 frontières) |
| … corrigées (noms, `name_functions.py`, `translation_units.py`) | **11 / 11** |
| … nouvelle contradiction révélée par les corrections, justifiée | 1 (frontière 8C1F1A50) |
| Lignes « à relire » (rôles différents, non bloquants), relues une à une | 67 → 60 |
| Noms corrigés (`build/p20-us1/names.csv`) | 9 |
| Adresses débloquées par `name_functions.py` | 10 (+2 renommages de dédoublonnage) |
| Unités fusionnées par `translation_units.py` | 5 paires (4 frontières + 8C1F1A1C) |
| Auto-contrôle (20 tirages, graine 2026) | **20 / 20** |

Avec les noms de `names.csv` et les corrections d'outils simulés,
`check_proofs_symbols.py --check` rend 0 : une seule contradiction reste, justifiée dans
`symbols/proof-exceptions.csv`.

## 1. L'outil `tools/check_proofs_symbols.py`

Lecture seule, déterministe, sans Ghidra ni mwshc. Il lit les preuves qui passent (mêmes règles
que `match_units.py` et `coverage.py` : contre-épreuves, `@library` et fichiers en échec dans
`build/logs/00-proofs.log` exclus). Il contrôle chaque étiquette `// @addr ADDR symbole`.

| Contrôle | Contre | Catégories |
|---|---|---|
| `nom` | `symbols/functions.csv` | `identique`, `meme-role`, `preuve-generique`, `role-different` (à relire) ; bloquants : `nom-generique`, `classe` |
| `this` | `symbols/signatures.csv` | `ok`, `sans-objet` ; bloquant : `this` |
| `unite` | `symbols/translation-units.csv` | bloquants : `unite-absente`, `hors-unite`, `frontiere` |
| `proto` | `symbols/proof-signatures.csv` (`def`) | `ok` ; bloquant : `proto` |

Règles :

- **Démangling** : `meth__<n>Classe…`, `__ct`, `__dt`, `__nw`, `nom__F…`, `Classe::meth`, nom C
  (tiret bas initial retiré). Une classe `vt8CXXXXXX` prend le nom de sa vtable
  (`class-hierarchy.csv`, `analysis-classes.csv`).
- **Nom générique de preuve** : `__sinit`, `FUN_…`, slots `vNN` et `Classe_vNN`, étiquettes de
  famille (`tail6_<ADDR>`, `relnz28_…`, `retk_…`, `gap_…`). Seule la classe est alors comparée.
- **Même rôle** : un mot commun hors mots de classe, ou un groupe d'équivalence (ctor/init,
  dtor/destroy, create/alloc/malloc/new, render/draw, update/run/tick, clear/reset/zero,
  release/free). Les chiffres finaux sont ignorés (`ctor2`).
- **Classe** : bloquant si la classe de la preuve et le préfixe `Classe_` du nom appliqué sont
  deux classes connues sans parenté (ancêtres par `parent_vtable`).
- **`this`** : bloquant si la classe de la preuve et le type de `this` de `signatures.csv` sont
  sans parenté ; ou si la preuve est une fonction libre dont l'objet est une structure locale
  qui contredit l'en-tête de `TObject` alors que `signatures.csv` type `this` en classe dérivée
  de `TObject` ([45] P4.29). En-tête : pointeur en +0, +8..+0x18, 16 bits en +4/+6.
- **Prototype** : arité, présence de `this`, nombre de flottants. Une méthode et une fonction
  libre dont le premier paramètre est l'objet ont le même code (r4) : `this` ne compte que si
  l'arité diffère. Un `this` déclaré mais jamais lu (`lus=` sans 1) est retiré par
  `gen_types.py` ([56] §2) : ce n'est pas un écart.
- **Unité** : une unité et son initialiseur statique portent le même nom (lignes `sinit`
  ignorées). Une unité fusionnée par `translation_units.py` (§3) est reconnue par sa note
  (`fusionnée avec @unit …`). `frontiere` : deux lignes voisines, dont une prouvée, avec la
  même classe dominante (champ `Classe:n` de la note).
- **Exceptions** : `symbols/proof-exceptions.csv` (`address,check,justification` ; adresse de
  la première fonction pour une unité). Une exception sans contradiction est « périmée » et
  fait échouer `--check` : on ne garde pas une justification obsolète.

Usage : `python3 tools/check_proofs_symbols.py [-v] [--check] [--csv F] [--names F]
[--units F]`. `--names` superpose des noms en attente (format `analysis-names.csv`) ; une
signature dont le nom diffère est alors tenue pour « à régénérer ». `--units` lit un autre
`translation-units.csv` (essai).

**Premier passage et faux positifs.** La version initiale relevait 111 écarts de prototype :
96 fonctions libres `(Obj *o, …)` face à une méthode `(TProtocol *this, …)` de même arité, et
15 `this` non lus retirés par `gen_types.py` (8C17AB34, 8C26622C…). Les deux règles ci-dessus
les absorbent : 0 écart de prototype réel. Elle comptait aussi 345 « rôles différents », dont
266 slots `Classe_vNN` de `families_p9.cpp`, devenus génériques.

## 2. Contradictions et corrections

### 2.1 Noms (`build/p20-us1/names.csv`, 9 lignes)

| Adresse | Avant | Après | Contrôle | Indices |
|---|---|---|---|---|
| 8C03059C | `TEF_PvrWave_init_buffer` | `TPvrWaveTexture_set_source` | classe | méthode de la vtable 8C26C9D0 (`set_source__10vt8C26C9D0`) ; ctor 8C03056C, dtor 8C0305D8 voisins ; `this` déjà `TPvrWaveTexture` ; l'ancien préfixe était celui de l'appelant |
| 8C08079C | `TObjContainerBase_render_shadows_stub` | `TObjViewCulled_render_shadows_stub` | classe | `nothing__10vt8C26F888` (TObjViewCulled) ; appelée par `TObjContainerIdo_render_shadows` et `TObjBattery_render_shadows`, filles de TObjViewCulled. `map_objects.cpp` la lie par `@sym` à `TObjContainerBase` : erreur de la preuve d'appelant, sans effet sur les octets |
| 8C193188 | `TWindowBase_draw_texture` | `page_counter_draw` | this | `PageCounter` : octet +0, octet +1, flottant +4 ; appelée avec `this->page_selector` ([87] §6) |
| 8C1D6088 | `TWindowLockOn_item_size` | `lockon_text_part_width` | this | `LockOnList` : entier +0x10 ; l'appelant `TWindowLockOn_build_item` écrit le nombre d'étoiles en +0x10 de `*(text_part + 4)` puis efface le bit 2 de +0 |
| 8C1F1A1C | `TObjColli_update` | `TMaterialFadeAlphaSaved_step_alpha` | this, unité | objet : flottant +0 (`color_a`), entier +0x18 (`in_range`, écrit par 8C1F1A00) ; appelée sur `this+0x35C` et `this+0x124`, les sous-objets `TMaterialFadeAlphaSaved` de [86] §5 ; pas de 0.04 vers 0 ou −1 |
| 8C24B678 | `TItemWpnShuriken_set_scale_1_6` | `shuriken_grow` | this (relecture) | rappel de `TItemTimer_ctor(objet, f, 3)` sur le `TTecSlicer` créé par le slot 49 : échelle +0x6C..+0x74 = 1.6 |
| 8C25D7E8 | `TItemWpnOnShuriken_set_scale_1_6` | `onshuriken_grow` | this (relecture) | même rappel pour `TItemWpnOnShuriken` |
| 8C221500 | `memset_wrap_8C221500` | `text_buf_clear` | rôle | `memset(text_buf 8C516740, 0, sizeof)` ; nom de la preuve, `certain` pour passer devant l'enveloppe |
| 8C19A130 | `TWindowAddition_draw_texture` | `scroll_bar_draw` | cas connu, non prouvé | r4 = couple `scroll_range` (malloc9(8) : +0 largeur, +4 hauteur totale), r5 = état de fenêtre, r6 = `&scroll_x` ; flèche haute, flèche basse, curseur |

Les noms sans préfixe de classe (8C193188, 8C1D6088, 8C24B678, 8C25D7E8, 8C19A130) font tomber
le `this` déduit du préfixe au prochain passage d'`infer_signatures.py`. Aucun nom n'est déjà pris
(`functions.csv`, `analysis-names.csv`, `function-names.csv`, `method-names.csv`,
`sdk-analysis-names.csv`). Notes sans virgule. Pas de ligne SDK : aucune preuve ne touche la
zone SDK, `build/p20-us1/sdk-names.csv` n'est pas créé.

### 2.2 `tools/name_functions.py` (3 corrections générales)

1. **Entrée `speculative` de `method-names.csv`** (8C010768). `load_reserved_names()` mettait
   toute adresse de `method-names.csv` dans `method`, et `source_analysis()` sautait alors le
   nom d'analyse (« methode de method-names.csv »). Or `ApplyMethodNames.java` n'applique jamais
   une entrée `speculative` (commentaire seul). Correction : une entrée `speculative` n'entre ni
   dans `method` ni dans `foreign_addresses()`. Effet : **1 adresse** (8C010768
   `TSocket_get_read_ptr`) ; c'est la seule entrée `speculative` du fichier.
2. **Nom d'étiquette Ghidra** (`caseD_0`, `caseD_1`). Ghidra a créé 8C187DC4 et 8C187DC8 sur
   des étiquettes de `switch` ; ces noms ANALYSIS ne sont pas candidats (`GHIDRA_AUTO`), et le nom
   d'analyse était refusé (« nom Ghidra protégé »). Correction : un nom `GHIDRA_AUTO` de source
   ANALYSIS ne protège pas contre un nom d'analyse. Effet : **2 adresses**
   (`set_evt_script_op_nop`, `set_evt_script_op_end`).
3. **Enveloppe prouvée.** Un nom d'analyse `probable` ne remplaçait pas le nom `certain` d'une
   enveloppe de cible SDK (`memset_wrap`). Correction : pour une fonction de `proofs.csv`
   (corps entier recompilé), le nom d'analyse passe devant le nom `X_wrap`. Effet : **7
   adresses** (8C011EB4 `sys_heap_calloc`, 8C03D22C `floor_set_flags_clear`, 8C03D244
   `quest_set_flags_clear`, 8C03D47C `set_flags_export`, 8C03D49C `set_flags_import`, 8C2217FC
   `TItemDownLoad_alloc_buffer`, 8C22181C `TItemDownLoad_free_buffer`). Deux enveloppes non
   prouvées restent protégées (8C01C2B0, 8C0C6634).

Au total **10 adresses débloquées**. Effet de bord : le dédoublonnage rend leur nom court à deux
enveloppes (`memset_wrap_8C1503C0` → `memset_wrap`, `memcpy_wrap_8C1AA1A4` → `memcpy_wrap`).
Deux exécutions donnent le même fichier.

Reste hors preuves : 16 fonctions `caseD_*` de 8C1F5C4E à 8C1F663C (aucune preuve, aucun nom
d'analyse) ; la correction 2 leur ouvrira la voie dès qu'un nom sera établi.

## 3. Frontières d'unités (`tools/translation_units.py`)

**Cause.** Une unité prouvée (`@unit`) est un segment fixe, coupé des deux côtés. Quatre classes
avaient été prouvées en deux fichiers `@unit` voisins, d'où deux unités pour un seul source :

| Unité 1 | Unité 2 | Classe |
|---|---|---|
| `TOAirconCave02_8C1076A0` (8C1076A0..8C107728) | `TOAirconCave02` (8C10773C..8C10786C) | TOAirconCave02 |
| `vt8C2834DC` (8C1F18C4..8C1F199C) | `gap_8C1F1A00` (8C1F1A00) | TMaterialFadeAlphaSaved |
| `TItemWpnGyaranzo` (8C2545C4..8C2547E4) | `TItemWpnGyaranzo_8C25480C` (8C25480C) | TItemWpnGyaranzo |
| `unit_8C26BCDC` (8C26BCDC..8C26BD2C) | `TObjCMCheck` (8C26BD30..8C26BFF0) | TObjCMCheck |

**Essai.** Les deux sources de chaque paire, réunies dans un seul fichier (scratchpad, un seul
compilateur), se recompilent à l'octet : TOAirconCave02 3/3 (`r3ide`), TItemWpnGyaranzo 7/7
(`r3ide`), TObjCMCheck 7/7 (mars), vt8C2834DC + gap_8C1F1A00 + TObjColli 6/6 (mars). C'est
compatible avec une seule unité (pas une preuve : séparées, elles passent aussi).

**Règle ajoutée** (`fixed_segments`). Deux segments prouvés qui se touchent (aucune fonction
entre eux) et qu'un indice `class` ou `vtable` relie sont fusionnés. Exception : chacun a son
propre pool de chaînes (un pool par unité). Le nom retenu est celui qui égale la classe, sinon le
premier. La note dit `fusionnée avec @unit …`. `match_units.py --check` retrouve les unités
déclarées par leurs `@addr` : il reste vert.

**Effet** (simulé : noms de §2 appliqués à une copie de `functions.csv`, puis restauration) :
5 fusions. Les 4 paires, plus 8C1F1A1C : renommé en `TMaterialFadeAlphaSaved_step_alpha`, il
rejoint `vt8C2834DC` (8C1F18C4..8C1F1A1C). Le nombre d'unités complètes baisse de 5 ; les octets
recompilés ne changent pas. Le renommage de 8C19A130 réunit aussi deux unités heuristiques
`text_label_*` (8C19A088..8C19A47C).

**Exception justifiée** (`symbols/proof-exceptions.csv`) : 8C1F1A50. La ligne heuristique
`TMaterialFadeAlphaSaved` (8C1F1A50 `is_fading`, 8C1F1A5C `update_camera_range`) suit l'unité
prouvée de la même classe. Ces deux méthodes ne sont pas prouvées ; une unité prouvée ne s'étend
que sur des voisines prouvées. À lever par l'US3 : prouver 8C1F1A50 et 8C1F1A5C dans
`vt8C2834DC.cpp`. L'exception deviendra alors périmée et `--check` demandera de la retirer.

## 4. Lignes à relire (rôles différents, non bloquantes)

60 lignes après corrections. Toutes relues contre la preuve et le désassemblage. Groupes :

- **Nom appliqué plus précis** (46) : la preuve porte un nom de travail (`update`, `init`, `get`,
  `set_state`, `request_1..3`, `draw_8C0DB3A0`) ; le nom appliqué vient des appelants ou du
  corps (`TObjEneBm3FlyNest_copy_center_point`, `host_file_load`,
  `window_system_load_textures`, `TItemWpnOnRod_set_class_info`…). Pas de contradiction.
- **Même rôle, autre vocabulaire** (9) : `Zero3::Zero3` / `vec3_clear`, `lock` /
  `item_lock_count_increment`, `close_windows` / `collect_choice`, `beep` / `tick`,
  `reference_visual` / `get_saved_record`…
- **Nom de preuve inversé** (2) : 8C0FC3A8 `fade_out_prepare` / `enemy_fade_start_in` et
  8C0FC3E8 `fade_in_prepare` / `enemy_fade_start_out`. Les appelants tranchent pour le nom
  appliqué : 8C0FC3A8 sert aux états d'apparition (`TObjEneSaver_state_appear`…), 8C0FC3E8 aux
  états de mort. La preuve nommait d'après la couleur de départ (0.0 ou 1.0).
- **Nom externe protégé** (1) : 8C0E75E0 `TItemObj_vfunc84` (USER_DEFINED) ; la preuve dit
  `store_item_data`. Le nom ne peut pas être changé par le pipeline ; à corriger à la source de
  l'étiquette.
- **Corrections de §2** gardant un nom différent de la preuve (2) : 8C08079C (`nothing`),
  8C1D6088 (`_TWindowLockOn_item_size`, nom de la preuve elle-même fautif).

Les 1 740 « preuve générique » ne disent rien du rôle. Parmi elles, 23 fonctions restent `FUN_`
(nom de preuve `_FUN_…` aussi) : rien à reprendre.

## 5. Impasses

- La règle `frontiere` ne voit que la classe dominante de la note. Une unité scindée sans
  classe commune (fonctions libres) échappe au contrôle.
- Le contrôle `this` par l'en-tête de `TObject` ne lit que le **premier** membre de la
  structure locale. `TecSlicer` (pas de 0x6C) n'est pas vu : 8C24B678 et 8C25D7E8 ont été
  trouvés à la relecture des 67 structures locales face à un `this` typé.
- Les preuves anciennes gardent des `@sym` faux (`map_objects.cpp` : `TObjContainerBase::
  render_shadows_8C08079C`). Sans effet sur les octets ; non modifiés (fichiers de l'US3).
- 8C0E75E0 : nom USER_DEFINED, hors pipeline.

## 6. Points pour l'agent principal

1. Fusionner `build/p20-us1/names.csv` (9 lignes) dans `symbols/analysis-names.csv` par adresse.
   Les lignes 8C24B678, 8C25D7E8, 8C1D6088, 8C1F1A1C, 8C08079C, 8C03059C remplacent des noms
   d'analyse existants.
2. Brancher `python3 tools/check_proofs_symbols.py --check` dans `tools/rebuild.sh` **après**
   `translation_units.py` et `gen_types.py` (il lit `functions.csv`, `signatures.csv`,
   `translation-units.csv`, `proof-signatures.csv`). Il échoue tant que les noms ne sont pas
   appliqués : c'est attendu au premier passage ; il doit être vert au point fixe.
3. `symbols/proof-exceptions.csv` (1 ligne) est nouveau et versionné.
4. Le nombre d'unités complètes baisse de 5 (fusions §3) ; pourcentage d'octets inchangé.
5. L'US3 peut lever l'exception 8C1F1A50 (§3).

## 7. Fichiers

| Fichier | Changement |
|---|---|
| `tools/check_proofs_symbols.py` | nouveau (§1) |
| `tools/name_functions.py` | trois corrections (§2.2) |
| `tools/translation_units.py` | fusion des unités prouvées voisines (§3) |
| `symbols/proof-exceptions.csv` | nouveau (1 exception) |
| `build/p20-us1/names.csv` | 9 noms |
| `docs/45-codegen-patterns.md` | P4.29, index rapide, deux lignes de « Pièges récurrents » |

## Auto-contrôle (20 tirages, graine 2026)

Tirage : `random.Random(2026).sample` de 20 verdicts `nom` sur les 4 992 fonctions (état
corrigé simulé). Chaque verdict est relu contre la preuve, `class-hierarchy.csv` et le
désassemblage.

| # | Adresse | Verdict | Contrôle | Résultat |
|---|---|---|---|---|
| 1 | 8C0A3238 | identique | `__ct__13TCameraEditor` / `TCameraEditor_ctor` | OK |
| 2 | 8C179F4C | preuve-générique | `v52` ; slot 52 de la vtable 8C27C6D0 (TItemWpnDelsabre) = 8C179F4C | OK |
| 3 | 8C247AC4 | identique | ctor `TItemWpnDragonClaw` | OK |
| 4 | 8C249C80 | identique | ctor `TItemWpnNyoibou` | OK |
| 5 | 8C08DE60 | identique | `group_set_editor_is_selected` | OK |
| 6 | 8C1180A8 | identique | `TFogEditor_load_entry_params` | OK |
| 7 | 8C26B4E0 | identique | `TObjDeadListWin_create` | OK |
| 8 | 8C25C5A0 | identique | dtor `TItemWpnOnHarisen` | OK |
| 9 | 8C1CFAE4 | identique | `__dt__10vt8C281E40` ; 1er littéral = 8C281E40 = TORockCaveBL01 | OK |
| 10 | 8C25F970 | identique | ctor `TItemWpnUnknownRifle` | OK |
| 11 | 8C259500 | identique | dtor `TWindowChallengeResult` | OK |
| 12 | 8C245564 | identique | `TItemWpnBerlaCanon_create_shot_model` | OK |
| 13 | 8C263DD0 | preuve-générique | `empty4b_…` ; `rts ; nop` ; nom `…_stub` | OK |
| 14 | 8C1EC6F0 | preuve-générique | `_FUN_8c1ec6f0` ; `rts ; nop` | OK |
| 15 | 8C124240 | identique | `__dt__10vt8C2768A8` ; littéral 8C2768A8 = TObjNpcFemale | OK |
| 16 | 8C0111CC | identique | `TObject_render_shadows` ; slot 3 des vtables 8C26F888/8C26FAD8 | OK |
| 17 | 8C07C780 | identique | `TBoss1DragonEffTail_render` | OK |
| 18 | 8C098A14 | identique | `__dt__10vt8C270CC4` ; littéral 8C270CC4 = TObjCMAssignMenu | OK |
| 19 | 8C165A90 | preuve-générique | `tail6_…` ; `mov.l lit(8C0C798C),r0 ; jmp @r0` vers `enemy_tint_proxy_init` | OK |
| 20 | 8C08BA78 | identique | dtor `TObjEZBoneRotPlayer` | OK |

**20/20 conformes.** Le tirage ne contient aucune contradiction : elles sont rares (11 sur
4 992). Elles ont toutes été relues à part (§2, §3).
