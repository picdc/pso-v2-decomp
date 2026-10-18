# 69 — Retour des preuves (3), appels indirects FPSCR et `(this, ...)` (phase 15, US3)

_2026-10-19. Chantier US3 de `specs/014-islands-fields-feedback/` (SC-003)._

Ce document fait suite à [43](43-proof-feedback.md), [56](56-proof-feedback-2.md) et
[62](62-fpscr-render.md). Trois objectifs : donner un statut aux contradictions preuve ↔ symboles
de [64](64-units-7.md) §6 et de [57](57-units-6.md) §7 ; supprimer les doubles branches FPSCR
laissées par les appels indirects ; réduire les prototypes `(this, ...)`. Aucune sortie n'est
éditée à la main. Les mesures de rendu sont faites sur la copie `build/ghidra-p15-3`, exportée
vers le scratchpad. `tools/rebuild.sh` complet n'a pas été lancé (consigne).

## Résultat

| Mesure | Avant | Après | Objectif |
|---|---:|---:|---|
| Contradictions de [64] §6 avec statut | 0 / 11 | **11 / 11** | 11 / 11 |
| … corrigées (générateur ou déjà juste, vérifié) | — | **10 / 11 = 91 %** | ≥ 80 % |
| … dont corrigées par un générateur de cette phase | — | 7 / 11 | — |
| Contradictions de [57] §7 restantes (4) avec statut | 0 / 4 | 4 / 4 (1 corrigée, 3 déjà justes) | — |
| Fonctions à doubles branches FPSCR | 608 | **20** | < 300 |
| Tests `cVarN == '\0'` | 3 866 | 303 | — |
| Fonctions avec `in_frN` / `in_drN` / `in_xdN` | 679 | 389 (0 nouvelle) | pas de régression |
| `njSqrt(...)` avec argument / `njSqrt(in_…)` | 89 / 0 | 89 / 0 | pas de régression |
| Prototypes `(this, ...)` | 1 200 | **551** | < 600 |
| `in_rN` dans l'export | 5 389 | 2 369 | — |
| Propositions de noms tirées des preuves | — | 101 | — |
| Débuts de fonctions ajoutés (`function-bounds.csv`) | — | 12 | — |

« Avant » est l'export de la copie au début du chantier (`build/ghidra-p15-3` = fin de phase 14,
identique à `build/decomp` : 608 fonctions doublées). On compte 1 200 `(this, ...)` et non 1 234
([62] §6) : le flot de la phase 14 avait déjà changé au dernier passage.

## 1. Contradictions preuve ↔ symboles

Statuts : **C** corrigée par un générateur de cette phase ; **D** déjà juste, vérifiée ce jour ;
**T** transmise à un autre chantier ; **E** écartée.

| # | Adresse | Contradiction | St. | Générateur / fichier | Vérification |
|---|---|---|---|---|---|
| 64-1 | 8C03D3C4 | `switch_flag_is_set_current_floor` : l'appelant passe un `long`, lit un octet ; `TSwitch.cpp` dit `long (unsigned short)` | D | `gen_types.py` (une `def` prime sur une `decl`, [56] §3) | `int f(u16 id)` ; l'appelée relaie r4 sans extension, `switch_flag_is_set` rend 0/1 sur 32 bits (`subc ; add #1`, 8C03D3E4). Le `extu.b` de l'appelant ne dit que sa déclaration locale |
| 64-2 | 8C11F8DC + 42 | `FUN_` : libération du modèle d'un PNJ ou d'un décor | C | `proof_signatures.py --name-fixes`, règle A | 43 noms `<Classe>_release_assets` (`TObjNpcMaleTall_release_assets`…) d'après `globals.csv` |
| 64-3 | 8C0756A4 + 16 | `FUN_` : contrôle « 0x1000 mots nuls depuis 8C004000 » | C | idem, règles B et C | 17 noms `check_low_memory_clear_<ADDR>` (corps identique au représentant) |
| 64-4 | 8C10BB48, 8C080DD4 | `FUN_` : libération de `TOBarrierEnergy01`, `TObjLazerFence` | C | idem, règle A | `TOBarrierEnergy01_release_assets`, `TObjLazerFence_release_assets` |
| 64-5 | 8C01BB78, 8C02CC68 | `FUN_` : constructeurs d'éléments de tableaux statiques | C | idem, lignes fixes `NAME_FIXES_MANUAL` | `LobbyPlayerData_ctor` (`rts` seul), `entry14_ctor_clear` (0 en +4, 0.0 en +8/+0xC/+0x10) |
| 64-6 | 8C28E284 | `PSOV2Encryption_ctor_wrap` est le `__sinit` de `TAdVmuSaveCheck` | C | idem, ligne fixe | `sinit_vmu_save_cipher` ; le nom `callgraph` passait devant `sinit_save_data_cipher` (`speculative`) |
| 64-7 | 8C0F2674 | `TOFenceAncientBase_ctor (this, parent)` | D | `proof_signatures.py` (phase 14) | export : `TOFenceAncientBase_ctor(TOFenceAncientBase *this,TObject *parent)` |
| 64-8 | 8C2146E0 | `TWindowDD` +0x8C entier, pas flottant ; +0x24 tableau | T | US2 : `tools/class_layouts.py` | voir §1.3 |
| 64-9 | 8C0A8D08 | `debug_menu_print_float_value` est une méthode à 5 paramètres | D | `proof_signatures.py` + `gen_types.py` | export : `(void *this,void *value,char *label,int row,int flags)` |
| 64-10 | 8C14E3B4 | `FUN_` : table d'UV de `pm_mdl_model` | C | `--name-fixes`, règle B | `create_uv_table_8C14E3B4` |
| 64-11 | 8C217F1C, 8C1DCB84 | `FUN_` : bits 4 et 2 de 8C480924 ; fermeture de fenêtre | C | `--name-fixes`, règle B | `clear_flag4_8C217F1C`, `close_window_8C1DCB84` |
| 57-a | 8C076E50 | le flottant est le premier paramètre | D | `proof_signatures.py` (phase 13) | export : `(void *this,f32 f,void *pos,int b)`, appels `(this,3.5,(void *)0x0,1)` |
| 57-b | 8C075040 | `weapon_draw_push_render_state` appelée sans `this` | C | `gen_types.py` (règle `decl` §1.2) | `void weapon_draw_push_render_state(void)` ; r4 jamais lu |
| 57-c | 8C17AB34 | méthode de `TItemWpnPArms` qui ne lit pas `this` | D | `gen_types.py` (phase 12) | `int rand_chance_70_percent(void)` |
| 57-d | 8C0B6DD8 | `TTecPlayerInfluence_ctor` : trois paramètres relayés | D | `proof_signatures.py` (phase 13) | export : `(this,TObjPlayer *a,void *b,void *c)` |

**Bilan.** Sur les 11 lignes de [64] : 7 C, 3 D, 1 T, soit **10/11 = 91 %** corrigées. Les noms
(64-2 à 64-6, 64-10, 64-11) passent par `build/p15-us3/analysis-name-fixes.csv`, à fusionner par
l'agent principal dans `symbols/analysis-names.csv` : c'est la voie prévue pour les noms
([43], [56]). Le fichier est produit par un générateur, et non écrit à la main. Avec [57] : 14/15.

### 1.1 Noms tirés des preuves (`tools/proof_signatures.py --name-fixes FICHIER`)

**Cause.** Une preuve à l'octet nomme la fonction (`// @addr 8C11F8DC _npc_male_tall_release_model`).
Mais aucun générateur ne reporte ce nom : `gen_types.py` remplace le nom de la preuve par le nom
courant (`FUN_8c11f8dc`), et `name_functions.py` ne lit pas les preuves. Les familles générées
portent en plus des noms d'étiquette (`npcrel22_8C0F1A60`), qui ne disent rien.

**Règle.** Pour une fonction encore `FUN_` dans `functions.csv`, sans ligne dans
`analysis-names.csv`, définie par une preuve :

- **A** : le corps ne touche que des globales nommées `<Classe>_<ressource>` dans `globals.csv`
  (`_model`, `_texlist`, `_tex`, `_rel`…), avec une seule `<Classe>`. Il les remet à 0 ou les
  libère : `<Classe>_release_assets`. Il leur affecte un résultat d'appel : `<Classe>_load_assets`.
  Les globales sont lues par adresse (`g_8C481020`, ou `// @sym`), jamais par nom affiché ;
- **B** : le nom de la preuve n'est pas une étiquette de famille (`[a-z]+N_<ADDR>`) : il est repris.
  Un nom décoré `f__14TItemEffShield` devient `TItemEffShield_f` ;
- **C** : membre de famille dont le corps (globales et adresses masquées) est celui d'une
  fonction nommée par B `<racine>_<ADDR>` : `<racine>_<son ADDR>`. Corps vides exclus (la règle
  donnait sinon `dt__11DF_…` à 46 talons vides) ;
- trois lignes fixes (`NAME_FIXES_MANUAL`) : 8C01BB78, 8C02CC68, 8C28E284. La preuve y lie
  l'adresse à un rôle, sans nom.

Un nom déjà pris n'est jamais proposé. **Résultat** : 101 propositions (67 A, 14 B, 17 C, 3 fixes).
31 d'entre elles ne viennent pas des contradictions listées, mais des mêmes règles : autres
familles `relz24`/`relmt48`/`reltex56`, et unités récentes de l'US4 (`TOSignCave01..03`,
`TOCapsuleMachine01`…). Le fichier change donc quand les preuves changent : il faut le régénérer
après l'intégration de l'US4. Une fois les noms appliqués, la règle ne propose plus rien (les
fonctions ne sont plus `FUN_`) : point fixe.

Règle A, impasse : le représentant `npc_nhw00_load_assets` (8C1A43B0) charge les fichiers
`npc_nhw00_*`, mais les range dans `npc_b00_rel` / `npc_b00_texlist`. La règle propose
`npc_b00_load_assets`, cohérent avec `npc_b00_release_assets`. Le nom des globales est à revoir
(US2).

### 1.2 `this` déclaré non lu (`tools/gen_types.py`)

Une **déclaration** de méthode tirée d'une preuve (`decl`, site d'appel prouvé) n'ajoutait que
des paramètres. Nouvelle règle : si la déclaration n'a que `this`, si la signature existante est
d'analyse et vide, si le flot de l'appelée ne lit **aucun** registre ni mot de pile, et si
l'appelée ne remplit aucun slot de vtable, alors `this` est retiré. La signature devient `(void)`
([45] P2.9). Cinq signatures changent : 8C075040, plus quatre talons vides (8C0ACC90
`TTecAnti_init_stub`, 8C26A67C, 8C26ADAC et 8C26ADB0 `TAdHunLicence_check_*_stub`). Dans les
cinq cas, r4 n'est jamais lu (`rts ; nop`, `rts ; mov #0,r0`, ou `mov.l lit,r0` en tête).

### 1.3 Transmis à l'US2 : `TWindowDD` +0x8C

`class_layouts.type_field()` type `f32` tout champ de 4 octets qu'un `fmov.s` touche (ligne
`if w == 4 and fp`). Or mwshc copie aussi des entiers par `fmov.s` ([45] P6.6). +0x8C reçoit
pourtant `0xFFFFFFC4`, `0xFFFFFFCE` et `0xFFFFFFFF` dans le constructeur : ce sont des NaN, pas
des flottants. Règle suggérée : si un champ reçoit une constante non nulle dont l'exposant vaut 0
(dénormal, petit entier) ou 0xFF (NaN), ou s'il porte une extension ou une cible `new`, il n'est
pas `f32`. Sont aussi concernés `TWindowDD` +0x68, +0x6C (`0x1`, `0x2`) et +0x90. `class_layouts.py`
appartient à l'US2 : rien n'est modifié ici.

## 2. Appels indirects : modèle `__mw_fpscr` par site (`tools/ghidra/ApplyIndirectFpscr.java`)

### 2.1 Méthode

Pour chaque fonction de modèle `__mw_fpscr` (hors exceptions de `fpscr-safety.csv`) :

1. retirer les surcharges d'un passage précédent (espace de noms `override` de la fonction) ;
2. décompiler la fonction, une fois, et relever les `CALLIND` qui restent dans la
   `HighFunction` (cible non constante) ;
3. poser sur chacun, hors SDK (8C34D000..8C420000), une surcharge de prototype
   (`HighFunctionDBUtil.writeOverride`, l'action « Override Signature » de Ghidra) :
   `undefined4 f(...)`, modèle `__mw_fpscr`.

Le prototype ne nomme aucun paramètre et il est variadique. Le décompilateur continue donc de
retrouver les arguments par essais, comme sans surcharge. Seul le modèle change, et avec lui les
bits SZ/PR/FR, qui deviennent « non affectés ». Journal : `ApplyIndirectFpscr: 3239 appels
indirects recoivent __mw_fpscr … dans 1707 fonctions; 62101 jsr resolus par le decompilateur
(appels directs, sans surcharge); 19 fonctions exclues …; 674 sites du SDK exclus; 0 echecs`. Le
script prend 2 min 43 s. Il est ajouté à `tools/rebuild.sh` après `ApplyFpscrConvention.java`.
Un second passage retire les 3 239 surcharges et les remet à l'identique.

### 2.2 Premier essai et piège : les `jsr @r0` directs

Le premier essai prenait pour « indirect » tout `jsr` sans référence vers une fonction. Mais chez
mwshc, tout appel est un `mov.l lit,r0 ; jsr @r0` ([45] P2.7, P4.13), que le décompilateur résout
lui-même. 1 878 de ces appels directs n'ont même pas de référence dans Ghidra. Sur eux, la
surcharge non verrouillée remplaçait le prototype verrouillé de l'appelée. Les paramètres et le
retour étaient perdus (`TObjEnemy_setup_collision_spheres(this,0x8c30890c,7)`), et
`extraout_*` passait de 1 925 à 3 325. Ce premier essai donnait 57 fonctions doublées. Le
second, qui excluait les `jsr` munis d'une référence, en laissait aussi 57. Ces 37 restantes
étaient des constructeurs : l'analyse suit la vtable qu'ils viennent d'écrire, et crée donc une
référence (`(this->obj).vtable[8]`), alors que le décompilateur garde un `CALLIND`. D'où la
méthode finale : décompiler une fois et ne surcharger que les `CALLIND` qui restent.

### 2.3 Mesures (copie `build/ghidra-p15-3`, `fpscr_render.py`, script de mesure du scratchpad)

| Mesure | Avant | Surcharges seules | Surcharges + §3 |
|---|---:|---:|---:|
| fonctions à doubles branches | 608 | 20 | **20** |
| tests `cVarN == '\0'` | 3 866 | 303 | 303 |
| fonctions avec `in_fr*`/`in_dr*`/`in_xd*` | 679 | 451 | 389 |
| … nouvelles | — | 0 | 0 |
| `extraout_*` | 1 925 | 914 | 914 |
| `extraout_fr0` | 0 | 2 | 2 |
| `CONCAT44` | 3 560 | 1 648 | 1 576 |
| `njSqrt(` avec argument / `njSqrt(in_…)` | 89 / 0 | 89 / 0 | 89 / 0 |
| `TWindowBase_set_priority(…, -20000.0)` (8C01B5CC) | absent (doublé) | présent | présent |
| fonctions dont le C change | — | 666 | 1 413 |

Les 20 restantes : 6 du cœur (8C048F80, 8C06C5D8, 8C06E1EC, 8C1885FC, 8C19D594, 8C1A1D3C) et
14 du SDK (8C35D804, 8C38BA5C, 8C3966xx, 8C39B294…, 8C3B5ACE…, 8C3CB67C…). Les sites du SDK sont
exclus par prudence (fibres, [62] §2). Les 6 du cœur n'ont pas été analysées une à une.

**Limite.** Le retour de la surcharge est verrouillé : `FunctionPrototype(FunctionSignature)` de
Ghidra fixe `outputlock = true`. Avec `undefined` (1 octet), chaque retour devenait
`undefined uVar; undefined3 extraout_var`. `undefined4` (r0) corrige les retours entiers. Une
méthode virtuelle qui rend un `float` montre alors `extraout_fr0` : 2 cas, tous deux dans
8C0BE3D4 (slot 26 qui rend un flottant passé au slot 29).

8C03C2E4, avant : 46 lignes, deux `cVarN`, `CONCAT44(…,in_fr3)`. Après :

```c
void death_drop_init_from_node1(int param_1,int param_2)
{
  undefined1 auStack_18 [4];
  float fStack_14;

  (**(code **)(*(int *)(param_2 + 0x18) + 0x138))(1,auStack_18);
  *(float *)(param_1 + 4) = (*(float *)(param_2 + 0x40) + 1.0) - fStack_14;
  return;
}
```

### 2.4 Pourquoi `evalCalledModel` déplaçait les flottants (question de [62] §5)

**Reproduit.** Un script de sonde (non versionné) pose `BasicCompilerSpec.evalCalledModel =
__mw_fpscr` par réflexion, puis décompile. Sur la copie actuelle, déjà munie des surcharges :
8C01DAF0 donne encore `njSqrt((f32)in_dr4)`, et 8C01B5CC `p = (f32)in_dr4`. Sans réflexion, on
obtient `njSqrt(fVar10 * fVar10 + x * x)` et `-20000.0`.

**Établi.**

- Le décompilateur n'utilise ce modèle qu'à deux endroits : `ActionDefaultParams`
  (`coreaction.cc`, pour les appels sans modèle) et `ActionStackPtrFlow::analyzeExtraPop`.
- Les appels indirects n'y sont pour rien : ils portent tous une surcharge, et la régression
  reste.
- Les appelées non verrouillées n'y sont pour rien non plus. Verrouiller les 7 674 fonctions de
  signature `DEFAULT` ne change rien.
- `njSqrt` a déjà le modèle `__mw_fpscr` (IMPORTED, verrouillé), et son site (8C01DBB8) porte une
  référence.

**Hypothèse (non prouvée).** Tout `jsr @r0` de mwshc entre dans l'analyse comme un `CALLIND` sans
modèle. `ActionDefaultParams` lui donne le modèle d'évaluation **avant** que la propagation de
constantes le résolve en appel direct. Avec `__mw_fpscr`, SZ = 0 reste connu dans ce premier
tour. L'écriture 32 bits de fr4 (0x214) est alors rapprochée de l'entrée `dr4` du modèle
(0x210..0x217, qui commence à fr5). Cet essai survit au redémarrage qui suit la résolution
(`in_dr4`, lu en fr5). Avec `__stdcall`, SZ est inconnu dans ce tour : les deux branches `fmov`
existent et l'essai se fait sur fr4. À vérifier en traçant `ParamActive` (outil de traçage du
décompilateur), ce qui n'a pas été fait. En pratique, la surcharge par site évite la question :
elle ne touche que les `CALLIND` qui restent après résolution.

## 3. `(this, ...)` restants (`tools/ghidra/this_only.py`, `ApplyTypes.java`)

**Règle étendue.** `this_only.py` liste maintenant aussi les méthodes dont **tous** les paramètres
sont connus par le flot de `infer_signatures.py` :

- entiers lus ⊆ r4..r7, flottants lus ⊆ fr4..fr11 ;
- mots de pile lus : aucun, ou exactement les n premiers (`@r15`, `@(4,r15)`… à l'entrée,
  [45] P2.1) ;
- aucun drapeau d'analyse. `jmp-indirect` est exclu : un `jmp @r0` est aussi le saut d'une table
  de `switch` ([45] P7.1), dont le flot ne suit pas les cas. Le contrôle n° 8 de l'auto-contrôle
  l'a montré sur 8C1E82AC, que la première version acceptait ;
- registre de paramètre encore intact à un appel sans paramètres connus (appel indirect, cible
  inconnue) : il doit être lu de toute façon ; sinon, posé par **tous** les sites d'appel directs
  (il est alors déclaré : 0 cas) ; sinon, posé par **aucun**, la fonction ne remplissant aucun
  slot de vtable (il est alors ignoré : 6 cas). Dans les autres cas, la fonction garde
  `(this, ...)`. « Posé » veut dire : ni une valeur tuée par un appel précédent, ni une valeur non
  initialisée, ni la valeur d'entrée du même registre chez l'appelant.

Colonnes : `address,int_read,float_read,note`. `int_read` vaut `r4/r5/r6`, puis `s0/s4` pour la
pile. `ApplyTypes.java` déclare `(this, undefined4 param_2.., float fparam_1..)`, non variadique,
en stockage dynamique. Un paramètre par registre, jusqu'au plus haut lu. Un registre plus bas,
jamais lu, est déclaré quand même : le stockage est positionnel. Une méthode qui était
`(this, ...)` lors d'un passage précédent est mise à jour. La liste r4 seul de la phase 14
(11 610 lignes) est inchangée (`--r4-only`).

| | Nombre |
|---|---:|
| lignes de `this-only.csv` | 18 598 (11 610 r4 seul + 6 988 complètes) |
| `(this, ...)` → déclarées (copie) | 649 sur 1 200 |
| … registres entiers seuls / avec flottants | 492 / 61 |
| … avec mots de pile | 62 |
| … `this` seul après relayés ignorés | 30 |
| `(this, ...)` restants | **551** |
| sites d'appel de ces 649 fonctions | 859 |
| … même nombre d'arguments | 654 |
| … un argument de plus (relayé sans code, [45] P2.12, ou registre lu) | 191, dont 12 montrent `in_*` |
| … un argument de moins (non lu par l'appelée) | 14 |

Les 14 arguments perdus ne sont pas lus par l'appelée. Exemples : `TEffFreeze_ctor` (8C178634)
reçoit `0x96` en r7, mais écrit r7 (`mov.l lit,r7`, 8C1786AE) avant toute lecture ; même chose
pour `TFogEditor_edit_slider` et le 3ᵉ argument `uVar6`. Les 191 sites qui gagnent un argument
montrent surtout des paramètres relayés, jusqu'ici invisibles : `TObjEnemy_ctor(this,ctrl)`,
`TWindowMenu_set_create_params(pos,n)`.

Les 551 restants se répartissent ainsi :

- 282 slots de vtable dont un registre intact atteint un appel indirect ;
- 210 fonctions marquées `jmp-indirect`, surtout des tables de `switch` ;
- 46 fonctions sans site d'appel direct (pointeurs de données, tables d'états) ;
- 3 dont les sites directs posent le registre seulement en partie ;
- 5 avec un autre drapeau, et 5 dont les mots de pile lus ne sont pas contigus.

Pour aller plus loin, il faudrait que le flot suive les tables de `switch`
(`tools/signatures/flow.py`, hors chantier). Pour les slots, il faudrait une règle commune aux
implémentations d'un même slot de la hiérarchie.

**Débuts de fonctions (`tools/function_bounds.py`, rendu de §3).** L'auto-contrôle a trouvé
8C1C3A3C, une enveloppe `mov.l lit,r0 ; jmp @r0 ; fldi1 fr4` suivie de son pool et de la fonction
cible 8C1C3A48. Ghidra les fond en une seule fonction de 180 octets. La règle `pool` écartait ce
`jmp`, pris pour un saut interne (cible proche, même corps). Nouvelle exception : un `jmp` dont
seuls le pool et le bourrage séparent le délai de la cible est un appel terminal vers la fonction
suivante ([45] P2.7). **12 débuts** ajoutés (9 `split`, 3 `create`) : 8C027AE4, 8C027D3C,
8C027D68, 8C027F48, 8C02A9F8, 8C04AB48, 8C06711C, 8C0871F4, 8C111378, 8C1BF1EC, 8C1C1D64,
8C1C3A48. Tous ont été relus : il y a un argument posé dans le délai (`mov #0,r5`, `add #60,r5`,
`exts.w r1,r5`…). Ils ne sont pas appliqués à la copie : ils prendront effet au prochain passage
complet.

## 4. Contrôles

| Contrôle | Résultat |
|---|---|
| `python3 tools/gen_types.py --check` (après régénération) | identique |
| `python3 tools/check_types.py` | OK (0 erreur) |
| `python3 tools/function_bounds.py --check` (après régénération) | OK (0 erreur) |
| `python3 tools/proof_signatures.py --check` | DIFFERENT : les preuves de l'US4 changent en parallèle. Les modifications de ce chantier ne touchent pas cette sortie (mode `--name-fixes` seul). À régénérer à l'intégration |
| `bash -n tools/rebuild.sh` | OK |
| `this_only.py` relancé deux fois | identique ; `--r4-only` = liste de la phase 14 |
| `ApplyIndirectFpscr.java` relancé | 3 239 retirées, 3 239 reposées, 0 échec |

## 5. Points pour l'agent principal

- Appliquer `build/p15-us3/analysis-name-fixes.csv` à `symbols/analysis-names.csv` (provenance
  `proof`, confiance `certain`), **après** régénération par
  `python3 tools/proof_signatures.py --name-fixes build/p15-us3/analysis-name-fixes.csv`, une fois
  les preuves de l'US4 intégrées.
- `symbols/signatures.csv` : 5 lignes changent (§1.2). `symbols/function-bounds.csv` : 12 lignes
  (§3). Les deux fichiers ont été régénérés ici.
- `tools/rebuild.sh` : `ApplyIndirectFpscr.java` est ajouté (environ 3 min de plus).
  `this_only.py` écrit le nouveau format, que `ApplyTypes.java` lit.
- Point fixe : `this-only.csv` dépend du flot du passage (comme en phase 14). Les 12 débuts
  changent `functions.csv`, puis le flot et `this-only.csv` au passage suivant.
- US2 : règle `f32` de `class_layouts.py` (§1.3).
- À vérifier après un passage complet : les 20 fonctions encore doublées, et un nouvel export pour
  l'effet des 12 débuts.

## 6. Fichiers

| Fichier | Changement |
|---|---|
| `tools/proof_signatures.py` | mode `--name-fixes` (règles A, B, C, lignes fixes) |
| `tools/gen_types.py` | `this` d'une déclaration non lu retiré (§1.2) ; `vtable_slot_targets()` |
| `tools/function_bounds.py` | appel terminal vers la fonction suivante (règle `pool`, §3) |
| `tools/ghidra/ApplyIndirectFpscr.java` | nouveau (§2) |
| `tools/ghidra/this_only.py` | paramètres complets du flot, pile, relayés (§3) |
| `tools/ghidra/ApplyTypes.java` | `(this, param_2.., fparam_1..)` d'après `this-only.csv` |
| `tools/rebuild.sh` | étape `ApplyIndirectFpscr.java`, commentaire de `this_only.py` |
| `symbols/signatures.csv`, `symbols/function-bounds.csv` | régénérés |
| `build/p15-us3/analysis-name-fixes.csv` | 101 propositions |
| `build/p15-us3/this-only.csv` | copie de la liste utilisée pour la mesure |
| `docs/45-codegen-patterns.md` | P6.1, P2.9, P2.7, P2.1, P7.1, index (ajouts) |

## Auto-contrôle (20 tirages, graine 2026)

Tirage : `random.Random(2026).sample` de 20 éléments sur 757. Le lot réunit 101 propositions de
noms, 5 signatures `(void)` et 651 méthodes de `this-only.csv` qui étaient `(this, ...)`. Chaque
élément est relu contre le désassemblage.

| # | Élément | Contrôle | Résultat |
|---|---|---|---|
| 1 | 8C01976C `r4/r5/r6` | `mov r6,r14`, `mov r5,r13`, `mov r4,r12` ; r7 écrit avant lecture (`mov.b @(r0,r4),r7`) | OK |
| 2 | 8C0DFA84 `r4/r5` | `mov r5,r14` ; fr4 écrit (`fmov @r0,fr4`) | OK |
| 3 | 8C17AFBC `r4/r5` | `mov r5,r14` ; r6, r7 écrits | OK |
| 4 | 8C198154 `r4/r5` | `shll2 r5` lit r5 ; puis `mov r15,r5` | OK |
| 5 | 8C21285C `r4/r5` | `mov r5,r13` ; r6 écrit (`mov r0,r6`) | OK |
| 6 | 8C26ADB0 `(void)` | `rts ; mov #0,r0` | OK |
| 7 | 8C091030 `r4/r5` | `mov r5,r14` | OK |
| 8 | 8C1D5AB0 `r4/r5` | `mov r5,r14` | OK |
| 9 | 8C1E16A0 `r4/r5` | `mov r5,r12` ; r6, r7 écrits | OK |
| 10 | 8C1B0030 `r4` (relayés ignorés) | aucune lecture de r5..r7 ni fr4.. avant le seul `jsr` | OK |
| 11 | 8C1327C0 `r4/r5/r6` | `mov r6,r13` ; r5 relayé à l'appel | OK |
| 12 | 8C1C3A3C `r4/r5/r6` | enveloppe `jmp` vers 8C1C3A48 avec `fldi1 fr4` ; r5, r6 lus par la cible fondue | OK, mais révèle le défaut de bornes corrigé au §3 |
| 13 | 8C1AAAC0 `r4..r7/s0/s4/s8` | `mov r7,r14`, `mov r6,r13`, `mov r5,r12`, `mov.l @(28,r15),r5` après 20 octets (4 registres et `add #-4`) : mot `s8` | OK |
| 14 | 8C263BE8 `r4..r7` | `mov r7,r14`, `mov r6,r13` | OK |
| 15 | 8C169568 `r4/r5/r6` | `mov r5,r10` ; `mov r6,r4` dans le délai du `jsr` | OK |
| 16 | 8C1CDCF4 `r4..r7/s0` | `mov.l @(12,r15),r0` après 12 octets empilés : mot `s0` ; r5..r7 non lus mais déclarés (stockage positionnel) | OK |
| 17 | 8C13E4E4 `r4/r5/r6` | `mov r6,r14` | OK |
| 18 | 8C0A3ED8 `r4..r7` | `mov r7,r14`, `mov r6,r13`, `mov r5,r12` | OK |
| 19 | nom 8C02CC68 `entry14_ctor_clear` | 0 en +4, `fldi0` écrit en +8/+0xC/+0x10, `rts ; mov r4,r0` | OK |
| 20 | 8C1DEA9C `r4/r5` | `mov.l @(48,r5),r0` ; r6, r7 écrits | OK |

**20/20 conformes.** Un premier tirage, fait avant la dernière version de `this_only.py`, avait
révélé deux défauts, corrigés depuis :

- 8C1E82AC, une table de `switch` acceptée à tort sous `jmp-indirect`, d'où l'exclusion de ce
  drapeau ;
- l'enveloppe 8C1C3A3C, d'où la règle d'appel terminal de `function_bounds.py`.
