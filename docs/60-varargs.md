# 60 — Fonctions variadiques dans Ghidra (phase 13, US4)

_2026-10-18. Chantier SC-004 : déclarer les variadiques pour que le C exporté montre les bons
arguments aux sites d'appel._

## Résumé

- **14 variadiques** déclarées dans `symbols/signatures.csv`, notation ` | ...` en fin de liste :
  3 par une preuve mwshc (`njPrint`, `sprintf`, `debug_printf_stub_8C011EF8`), 6 par le `va_start`
  de leur corps, 5 bouts vides du jeu par leurs appelants.
- `ApplyTypes.java` leur pose le **stockage de CodeWarrior** : dernier paramètre nommé en
  `Stack[0x0]`, les autres au modèle par défaut, fonction marquée variadique.
- Le format réapparaît : `njPrint` passe de 189 à 237 appels sur 319 avec format visible, et de 122
  à 7 appels tronqués. Sur 311 couples appelant/appelée mesurés, 1 351 arguments montrés sur 1 458
  attendus (1 249 avant).
- **Impasse principale** : dans les fonctions qui poussent un flottant (`fmov frN,@-r15`), Ghidra
  ne reprend pas les arguments variables. Seul le format revient. Cause liée à P6.1 (FPSCR).
- `python3 tools/gen_types.py --check` : identique ; `python3 tools/check_types.py` : 0 erreur.

## 1. Le problème

Chez CodeWarrior, le **dernier paramètre nommé** d'une variadique passe sur la pile, comme les
arguments variables ([45](45-codegen-patterns.md) P2.2). Un flottant variable part sur 4 octets,
sans promotion (P2.11) :

```text
8c0ba3c8: fmov   @r0,fr0          ! this->tech_power
8c0ba3ca: fmov   fr0,@-r15        ! argument variable : @(4,r15) à l'entrée de njPrint
8c0ba3ce: mov.l  r0,@-r15         ! format : @r15 à l'entrée (dernier paramètre nommé)
8c0ba3d0: mov.l  lit(0x1e0014),r4 ! loc : r4
8c0ba3d4: jsr    @r0              ! njPrint
8c0ba3d8: add    #8,r15
```

Le modèle SH-4 de Ghidra (`__stdcall` de `SuperH4_le.cspec`) range les paramètres dans r4..r7
puis sur la pile. Avec `void njPrint(int loc, char *fmt, ...)`, il attend `fmt` dans **r5**. Les
phases 10 à 12 ont donc écarté les prototypes variadiques ([43](43-proof-feedback.md),
[48](48-typed-pointers-2.md), [56](56-proof-feedback-2.md)). Sans signature, Ghidra devine les
paramètres à chaque appel : il perd souvent le format (`njPrint(0x1e0014)` ; le format devient une
écriture `pfVar[-1] = (f32)s_SPEED____f_8c311324`).

## 2. La convention, des deux côtés

| Côté | Ce qu'on lit | Exemple |
|---|---|---|
| Appelant | les arguments variables puis le format poussés par `mov.l rN,@-r15` (`fmov` pour un flottant), les paramètres nommés précédents dans r4…, `add #4k,r15` après l'appel | 8C0BA3C8 ci-dessus ; `dbPrint(1, fmt, …)` 8C1FC2B8 : `mov #1,r4` dans le délai |
| Appelée | le format lu en `@r15` de l'entrée, `ap` = `&fmt + 4` (P2.16) | `njPrint` 8C399EC0 lit `fmt` en `@(0x88,r15)` après un cadre de 0x88 octets |

- **SHC aussi.** Les variadiques du SDK et de la bibliothèque C (forme SHC du `va_start`, P2.16)
  suivent la même règle. Leurs appelants SHC aussi (8C35EE7C, 8C360EA2 : format poussé dans le
  délai du `jsr`).
- **Exception.** 8C35F62C (SDK) appelle `LSC_CallErrFunc` avec le format dans r4. C'est un appel
  sans prototype dans la source du SDK. L'appelée lit alors un mot de pile quelconque. Après la
  phase 13, Ghidra montre `LSC_CallErrFunc(in_stack_ffffffd8)` à cet endroit : c'est le
  comportement réel du binaire. 4 appels sont concernés (8C35F570, 8C35F618).
- **Paramètre nommé flottant.** Jamais observé. `ApplyTypes.java` refuse ce cas et laisse alors
  le modèle par défaut (message `variadique … laissee au modele par defaut`).

## 3. Identification (`tools/gen_types.py`, `variadic_signatures`)

Trois sources, par force décroissante. Toutes lisent l'image par adresse (littéral + `jsr`), jamais
par nom.

| Source | Règle | Provenance / confiance |
|---|---|---|
| A. Preuve | prototype `...` de `symbols/proof-signatures.csv` (déclaration d'un fichier `tests/mwshc` relié par `@sym`) | `proof` / `probable` (`certain` si `def`) |
| B. `va_start` | dans les 24 premières instructions : `mov r15,rA` ou `add r15,rA`, `mov #3,rB`, `tst rA,rB ; bt` (P2.16). Registres nommés : ceux que l'appelée lit (flot de `build/signatures/flow.pkl`). Dernier nommé : `char * fmt` si plus de la moitié des sites poussent une chaîne en tête de pile | `analysis` / `probable` |
| C. Bout vide | corps `rts ; nop` dans le cœur ; **tous** les sites poussent au moins un mot et laissent une chaîne en tête de pile | `analysis` / `probable` |

Les paramètres nommés en registre sans signature existante prennent `int` si toutes les valeurs
trouvées aux sites sont des constantes hors de la RAM, sinon `void *`. Le retour vaut `int` si r0
au `rts` vient d'un appel qui pose lui-même r0 (flot de données), sinon `void`.

| Adresse | Signature | Source | Sites | Format en tête de pile |
|---|---|---|---:|---:|
| 8C011EF0 | `void debug_printf_stub_8C011EF0(char * fmt, ...)` | C | 12 | 12 |
| 8C011EF4 | `void debug_printf_stub_8C011EF4(char * fmt, ...)` | C | 4 | 4 |
| 8C011EF8 | `void debug_printf_stub_8C011EF8(char * fmt, ...)` | A (`units/vt8C26C4C4.cpp`) | 1 | 1 |
| 8C03F2C4 | `void debug_printf(char * fmt, ...)` | C | 71 | 71 |
| 8C03F2C8 | `void bml_debug_printf_stub(char * fmt, ...)` | C | 2 | 2 |
| 8C12B3D4 | `int sscanf(void * arg1, char * fmt, ...)` | B (8C12B3E2) | 10 | 10 |
| 8C12B410 | `int sprintf(char * s, char * fmt, ...)` | A (`units/TAdPSOPlay.cpp`) | 157 | 123 |
| 8C23C6FA | `void dbPrint(int arg1, char * fmt, ...)` | B (8C23C726) | 53 | 50 |
| 8C35F354 | `void LSC_CallErrFunc(char * fmt, ...)` | B (8C35F360) | 22 | 21 |
| 8C36152A | `void mwRnaErrCallFunc(char * fmt, ...)` | B (8C361536) | 50 | 49 |
| 8C36264C | `void _mwMngError(char * fmt, ...)` | B (8C362666) | 20 | 17 |
| 8C37D5AC | `void _mpdrv_dpf(char * fmt, ...)` | B (8C37D5C4) | 26 | 26 |
| 8C380CD0 | `void _vmsfs_dpf(int arg1, ...)` | B (8C380CDC) | 0 | 0 |
| 8C399EC0 | `void njPrint(int loc, char * fmt, ...)` | A (`units/TObjEnvSound.cpp`) | 314 | 302 |

Notes :

- Les trois libellés de bibliothèque (`r11.libsg_mwa64.a._mwMngError`…) ne sont pas des
  identifiants C. La signature prend leur dernier composant (`_mwMngError`). `ApplyTypes.java` ne
  renomme jamais une fonction `USER_DEFINED` : leur nom Ghidra ne change pas.
- Les sites sans chaîne en tête de pile ont un format calculé (registre, table) : `sprintf(buf,
  language_text[0x24][0x10], …)` 8C019F50.
- Écartés par C, à raison : `debug_print_stub` 8C011EFC (41 appels sur 43 sans mot poussé, le
  tampon dans r4 : `debug_print_stub(acStack_6c)` 8C036524), les
  bouts de dessin 8C0C57DC et 8C0C57EC (pas de chaîne), 8C011E80, 8C011E98, 8C01D1E4, 8C1FE392.
- Aucune fonction mwshc du jeu ne contient de `va_start` (forme mwshc `and #3,r0 ; tst r0,r0` sur
  une adresse de pile : 0 occurrence). Les variadiques du cœur sont des bouts vides de traces de
  débogage, compilés sans corps.
- `TCameraModeDemo_render_shadows(this, ...)` et les autres « `(this,...)` » de `build/decomp`
  (3 091 fonctions) ne sont **pas** des variadiques. C'est l'artifice de l'étape 3
  d'`ApplyTypes.java` pour les méthodes sans prototype (les registres suivants restent visibles).
  Leur stockage reste celui du modèle par défaut. La règle de stockage ne s'y applique pas : elle ne
  concerne que les lignes de `signatures.csv` qui finissent par `...`.

## 4. Représentation et contrôles

- **`symbols/signatures.csv`** : la liste des paramètres finit par ` | ...`
  (`void njPrint(int loc | char * fmt | ...)`). La note dit la source, l'adresse du `va_start` et
  les comptes de sites. Pas de fichier `symbols/varargs.csv` : la notation suffit et garde une
  seule source de vérité.
- **`tools/gen_types.py`** : `proof_signatures()` laisse les prototypes `...` à
  `variadic_signatures()`, appelée juste après. Une variadique remplace la signature existante de son
  adresse (son arité ne peut pas être juste : il y manque le paramètre nommé sur la pile).
  `--check` : identique.
- **`tools/check_types.py`** : `...` n'est pas un type. Le dernier paramètre nommé ne compte pas
  dans les registres déclarés (règle « déclarés ≥ lus ») : il est sur la pile. 0 erreur.

## 5. Ghidra (`tools/ghidra/ApplyTypes.java`)

| Essai | Résultat | Retenu |
|---|---|---|
| Signature `...` + modèle par défaut + `setVarArgs(true)` | `fmt` dans r5 : `sprintf(buf,(char *)texlist,fmt,name)` (8C033D18), `sprintf(acStack_6c,in_r5,fmt,1)` (8C036524) | non : pire que rien |
| Stockage personnalisé : nommés au modèle par défaut, dernier nommé en `Stack[0x0]`, `setVarArgs(true)` | format au bon rang, arguments variables repris en `Stack[0x4]…` quand la fonction ne pousse pas de flottant | **oui** |
| Modèles d'appel ajoutés au programme (`SpecExtension`, `__mwshc_va0..2` : N registres puis la pile, sans registre flottant) | identique au stockage personnalisé, sans `custom storage` | non : modifie la spécification du compilateur du programme pour le même résultat |
| Modèle avec `FPSCR_SZ`, `FPSCR_PR`, `FPSCR_FR` conservés par l'appel, posé sur les 19 561 fonctions | les doubles branches `cVar = '\0'` (P6.1) disparaissent ; `njPrint` : format visible 298/319 | hors chantier : proposé à l'agent principal (§8) |

Mise en œuvre : après `ApplyFunctionSignatureCmd`, si la définition est variadique,
`applyMwVarargs()` relit le stockage du modèle et réécrit la liste avec
`FunctionUpdateType.CUSTOM_STORAGE`. Le dernier paramètre prend le mot de pile qui suit les nommés
déjà sur la pile. Sur une copie déjà typée, le stockage personnalisé est d'abord levé : deux
passages donnent le même résultat (vérifié sur `build/ghidra-p13-5`). Journal :
`ApplyTypes: variadiques (…): 14 stockages mwshc poses, 0 laissees au modele par defaut`.

L'appelée elle-même se lit bien, avec ou sans signature : `vsprintf(acStack_84,fmt,
&stack0x00000004); njPrintC(loc,acStack_84);`.

## 6. Mesures

Copie `build/ghidra-p13-5`, `-readOnly`. « Avant » : état de la phase 12 (variadiques sans
signature, paramètres devinés par Ghidra). « Après » : `ApplyTypes.java` avec le
`signatures.csv` complet (8 504 lignes, 0 échec). Tous les appelants des 14 fonctions sont
décompilés (405 fonctions).

| Appelée | Appels | Format visible avant → après | Appels tronqués avant → après |
|---|---:|---:|---:|
| `njPrint` | 319 | 189 → 237 | 122 → 7 |
| `sprintf` | 159 | 117 → 122 | 8 → 2 |
| `debug_printf` | 71 | 70 → 71 | 1 → 0 |
| `debug_printf_stub_8C011EF0` | 12 | 7 → 10 | 5 → 0 |
| `LSC_CallErrFunc` | 25 | 25 → 21 | 0 → 0 |
| `dbPrint`, `sscanf`, `mwRnaErrCallFunc`, autres bouts | 179 | inchangé | 0 → 0 |

Contre la vérité de l'image (mots poussés + registres nommés, par couple appelant/appelée, 311
couples dont le nombre d'appels décompilés égale celui de l'image) : 1 458 arguments attendus,
1 249 montrés avant, **1 351** après. 241 couples exacts (233 avant). La baisse de
`LSC_CallErrFunc` (25 → 21) est l'exception du §2 : Ghidra montre désormais ce que lit l'appelée.

Les types s'améliorent aussi : `char acStack_6c[104]` au lieu de `undefined1 auStack_6c[104]`
pour les tampons de `sprintf` ; casts `(uint)` explicites des arguments variables étroits.

## 7. Trois exemples avant / après

**1. `vt8C271724_v06` (8C0BA3BC), `njPrint`** (prouvé, `units/TTecBarta_8C0B9A94.cpp`).

```c
/* avant */                                   /* après */
afStack_c[0] = this->tech_power;              uStack_10 = CONCAT44(this->tech_power,s_POWER____f_8c311300);
njPrint(0x1e0014);                            njPrint(0x1e0014,s_POWER____f_8c311300);
afStack_c[0] = (f32)this->tech_tp_cost;       uStack_10 = CONCAT44(this->tech_tp_cost,s_USE_TP____d_8c31130c);
njPrint(0x1e0015);                            njPrint(0x1e0015,s_USE_TP____d_8c31130c);
```

Le format revient. L'argument variable reste dans la moitié haute du `CONCAT44` (impasse §8).
Source prouvée : `njPrint(0x1e0014, "POWER  : %f", tech_power);`.

**2. `TCameraModeDemo_render_shadows` (8C0A5680), `debug_printf_stub_8C011EF0`** (bout vide,
source C).

```c
/* avant (build/decomp) */                              /* après */
uStack_10 = CONCAT44(s______________________8c30f0d0,   debug_printf_stub_8C011EF0(s______________________8c30f0d0);
                     (undefined4)uStack_10);            debug_printf_stub_8C011EF0(s_FRAME_DNMB____3f_8c30f0e5);
debug_printf_stub_8C011EF0();                           debug_printf_stub_8C011EF0(s_FRAME_NMB____3d_8c30f0f7);
uStack_10 = (ulonglong)CONCAT14(this->f_009C,
                     s_FRAME_DNMB____3f_8c30f0e5);
debug_printf_stub_8C011EF0();
```

Cinq appels sans argument deviennent cinq appels avec leur format. Les deux arguments variables
octets (`f_009C`, `f_009D`) et les flottants (`camera_frame`…) restent perdus (impasse §8).

**3. `load_texture_prs_pvm_large` (8C033D18), `sprintf`** (prouvé, `units/unit_8C033D18.cpp`).

```c
/* signature ... posée au modèle par défaut (ce que le CSV aurait donné) */
sprintf(s_f256_hyouji_prs_8c460260,(char *)texlist,s__s_prs_8c2f4528,name);
/* stockage mwshc (phase 13) */
sprintf(s_f256_hyouji_prs_8c460260,s__s_prs_8c2f4528,name);
```

`texlist` est le r5 vivant de l'appelant, pas un argument. C'est la raison pour laquelle les phases
10 à 12 avaient écarté les variadiques. Avec le stockage mwshc, la signature typée est posée sans
ce défaut. Source prouvée : `sprintf(file, "%s.prs", name);`.

## 8. Impasses et propositions

- **Arguments variables après un flottant poussé.** Il manque encore des arguments dans 33 couples
  appelant/appelée. Les plus gros (8C08BF48, 8C08E520, 8C0BA3BC, 8C117590, 8C134A2C) poussent un
  flottant : Ghidra n'y reprend aucun argument variable, entier ou flottant. Il fusionne les deux mots poussés en une variable de 8 octets (`CONCAT44`). Les mêmes
  appels dans une fonction qui ne pousse pas de flottant (8C011F00) marchent. Ni le stockage personnalisé ni un modèle d'appel
  ajouté n'y changent rien. Supprimer les variables locales de la base non plus (8C0BA3BC n'en a
  aucune).
- **Proposition FPSCR (P6.1, hors de ce chantier).** Un modèle d'appel où `FPSCR_SZ`,
  `FPSCR_PR` et `FPSCR_FR` sont conservés par l'appel supprime les doubles branches `cVar = '\0'`
  de 8C0BA3BC. Le corps devient six `njPrint(loc, fmt)` lisibles. Recette testée
  (`SpecExtension.addReplaceCompilerSpecExtension` + `setCallingConvention` sur toutes les
  fonctions) : `njPrint` 298/319 formats visibles. Le cœur ne contient aucun `fschg` (P6.1), mais il
  faut vérifier que chaque fonction du SDK qui en contient restaure le mode avant de rendre la main.
  À décider par l'agent principal : la mesure porte sur 3 123 fonctions.
- **Types des paramètres nommés sans preuve.** `sscanf(void * arg1, …)`, `dbPrint(int arg1, …)` :
  types déduits des sites, noms neutres. `_vmsfs_dpf` n'a aucun site lu (appels par `bsr`) : son
  paramètre reste `int arg1`.
- **Appels par `bsr` (SHC).** Les sites ne sont lus que par littéral + `jsr`. Les `bsr` du SDK ne
  sont pas comptés, ce qui ne change rien aux signatures.
- **Couples non mesurés.** 71 couples ont un nombre d'appels décompilés différent de l'image
  (plusieurs appels sur une ligne, `add #k,r15` différé du SHC, noms à point non retrouvés dans le
  texte). Les mêmes 71 avant et après.

## 9. Essai mwshc de `va_start` (non versionné)

```c
// @addr 8C399EC0 njPrint
// @flags -O4
typedef char *va_list;
#define va_start(ap,param) (void)((ap)=(int)\
((char *) &(param)+sizeof(param))%4u?\
(char *) &(param)+sizeof(param)+(4u-(sizeof(param)%4u)):\
(char *) &(param)+sizeof(param))
int vsprintf(char *buf, const char *fmt, va_list ap);
void njPrintC(long loc, const char *s);
void njPrint(long loc, const char *fmt, ...)
{
    char buf[128];
    va_list ap;
    va_start(ap, fmt);
    vsprintf(buf, fmt, ap);
    njPrintC(loc, buf);
}
```

`python3 tools/mw_compare.py --diff` : 0/1 MATCH. mwshc produit `mov r6,r1 ; add #4,r1 ; mov r1,r0 ;
and #3,r0 ; tst r0,r0 ; bt`, l'image `mov #3,r5 ; add r15,r0 ; add #4,r0 ; tst r0,r5 ; bt`, un
`mov.w` de littéral et un `bsr` : c'est du SHC (P1.1, P2.16).

## 10. Auto-contrôle

20 sites d'appel tirés au hasard (graine 2026) parmi les 742 lus par `variadic_signatures`, relus
au désassemblage (`sh-elf-objdump`, 14 octets avant le `jsr`) :

| Résultat | Sites |
|---|---:|
| Format (dernier nommé) poussé en dernier sur la pile, registres nommés conformes à la signature | **20 / 20** |
| … dont format pris dans le délai du `jsr` (SHC : 8C35F25E, 8C360EA0, 8C34E2C6, 8C35EE7E, 8C360B18) | 5 |
| Valeur du format non résolue par l'outil (8C361E60 : registre r10 ; 8C059C66 : `add r1,r3`, corrigé depuis) | 2 |

Sites relus : 8C081A22, 8C1053FA, 8C1FF2A4, 8C206C9A, 8C361E60, 8C059C66, 8C08F38C, 8C35F25E,
8C360EA0, 8C26491C, 8C19E024, 8C34E2C6, 8C25B598, 8C1FC2C2, 8C35EE7E, 8C1AED26, 8C0A41DC,
8C011F4E, 8C360B18, 8C03E4B2.

## Fichiers

| Fichier | Changement |
|---|---|
| `tools/gen_types.py` | `variadic_signatures()` (sources A, B, C), lecture des sites d'appel ; `proof_signatures()` lui laisse les `...` |
| `tools/check_types.py` | `...` accepté ; le dernier paramètre nommé d'une variadique ne compte pas dans les registres |
| `tools/ghidra/ApplyTypes.java` | `applyMwVarargs()` : stockage CodeWarrior des variadiques |
| `symbols/signatures.csv` | +14 lignes variadiques (8 504 lignes) |
| `docs/45-codegen-patterns.md` | P2.2 complété (appelée, SHC, exception, Ghidra), P2.16 nouveau, ligne d'index |
