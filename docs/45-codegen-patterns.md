# 45 — Patterns de code de `mwshc` 2.4 (guide de référence)

_2026-10-17. Synthèse des recettes et des contre-épreuves des phases 3 à 9._

Ce guide décrit le code SH-4 que produit **Metrowerks CodeWarrior for Dreamcast, `mwshc` 2.4**
(Engineering Build du 21 mars 2000), le compilateur du cœur de PSO Ver.2 USA
([07](07-compiler.md), [11](11-mwshc-verification.md)). Il se lit dans les deux sens :

- **désassemblage → source** : « je vois cette séquence, quelle construction l'a produite ? »
  Commencez par l'[index rapide](#index-rapide) ;
- **source → désassemblage** : « j'écris ceci, que produit mwshc ? » Parcourez les sections par
  thème.

Il sert aux agents du projet, et à quiconque décompile un autre jeu Dreamcast compilé par
CodeWarrior. Les documents [14](14-proofs.md), [24](24-matching.md), [28](28-units.md),
[31](31-units-2.md) et [36](36-units-3.md) **restent la chronologie** : ils disent quand et
comment chaque recette a été trouvée, avec ses impasses. Ce guide en est la **synthèse**, rangée
par thème. En cas de désaccord, la preuve à l'octet fait foi, puis ce guide, puis les documents
de phase.

## Conventions

Chaque pattern porte un identifiant (`P2.4`), puis les rubriques suivantes : séquence SH-4,
idiome source, variantes et pièges, niveau d'optimisation, lecture dans Ghidra, et **preuve**.
La preuve prend l'une des formes suivantes :

| Statut | Sens |
|---|---|
| **Prouvé** `fichier` | une fonction de `tests/mwshc/` qui utilise ce pattern se recompile à l'octet (relocations vérifiées par `@sym`) |
| **Contre-épreuve** `xfail_*.cpp` | la même source, avec le seul changement décrit, **échoue** comme attendu (`tools/run_proofs.sh`) |
| **Essai** | compilation d'essai non versionnée, faite pour ce guide ; la source est donnée et se rejoue avec `tools/mwshc.sh` |
| **Observé** | lu au désassemblage de l'image (adresses citées), sans recompilation à l'octet |

Les adresses sont celles de l'image USA (`build/baserom.bin`, base `8C000000`). Les extraits
viennent de :

```bash
sh-elf-objdump -D -b binary -m sh4 -EL --adjust-vma=0x8C000000 \
  --start-address=0x8C0E76D4 --stop-address=0x8C0E7714 build/baserom.bin
```

Dans les extraits, `lit(X)` désigne un mot du literal pool qui vaut `X`. Pour voir ce que mwshc
produit d'une source, à côté de l'image : `python3 tools/mw_compare.py --diff FICHIER` (colonne de
gauche : mwshc, colonne de droite : image). État de la suite au moment de la rédaction :
`tools/run_proofs.sh` → 347 fichiers conformes, 2 882 fonctions recompilées, 44 fonctions de
runtime, 19 contre-épreuves.

Les niveaux d'optimisation sont notés `-O2` à `-O4`. Les drapeaux de base de `mw_compare.py`
sont : `-proc SH4 -endian little -mw_fp hardware -Cpp_exceptions off -O2`, plus `-lang c++`.
Chaque fichier ajoute son niveau par `// @flags`.

## Index rapide

| Symptôme dans le désassemblage | Section |
|---|---|
| `mov.l r14,@-r15 ; mov.l r13,@-r15 … sts.l pr,@-r15` (ordre décroissant, `pr` en dernier) | [P1.2](#p12-prologue) |
| `fmov fr15,@-r15` **avant** les `mov.l rN,@-r15` | [P1.2](#p12-prologue), [P6.7](#p67-registres-flottants-sauvegardés) |
| aucune instruction `mov.w @(disp,pc)` ; constantes 16 bits chargées par `mov.l` | [P1.5](#p15-literal-pools-et-constantes) |
| `.word 0x0000` entre `rts ; slot` et la fonction suivante | [P1.6](#p16-alignement-des-fonctions) |
| `mov.l lit(base),rN ; add #k,rN` puis appel avec une chaîne | [P1.7](#p17-pool-de-chaînes-stringbase0) |
| `bsr`, `tst #imm,r0`, `fschg`, `braf`, division en `r1/r0`, début de fonction ≡ 2 mod 4 | [P1.1](#p11-mwshc-ou-shc-) : c'est du SHC (SDK, îlots), pas du mwshc |
| `ocbp`/`ocbi`, ou `clrt ; bf` sans comparaison (corps Ghidra vide malgré la taille) | [P1.9](#p19-assembleur-à-la-main-dans-le-cœur--ocbp-clrt--bf) : assembleur, pas de source C |
| fonction d'îlot SHC égale à une fonction du SDK sauf un `mov.l @(disp,pc)` ou un `bsr` | [P1.11](#p111-îlots-shc--bibliothèques-recompilées-décalées) : build plus récent de la bibliothèque |
| talons `bra f ; nop` consécutifs dans un îlot (8C238F5C..8C238F68, 8C238FD6) | [P1.11](#p111-îlots-shc--bibliothèques-recompilées-décalées) : nommer par la cible du `bra`, jamais par le pool qui suit |
| SHC : `bsr f ; mov.l rN,@r15` (argument rangé dans le délai) puis `mov.l @r15,r0` avant `rts` | [P1.12](#p112-shc--argument-rangé-dans-le-délai-dun-bsr-et-rendu-en-r0) : la fonction rend cet argument ; Ghidra peut afficher un autre paramètre |
| suite de fonctions SHC identiques `mov #k,r3 ; mov.l r3,@r14 ; mov.l r4,@(4,r14)… ; jsr @r2 ; mov r14,r4` | [P1.13](#p113-îlots-shc--talons-de-commande-vers-un-dispatcheur) : API par codes de commande ; nommer chaque talon par le `case k` du dispatcheur |
| « vtable » du SDK dont l'adresse sert de base à une écriture (`mov.l lit(V),r3 ; mov.l r2,@r3`) | [P1.14](#p114-assembleur-du-sdk--variables-dans-le-texte-prises-pour-des-vtables) : variable de l'assembleur, pas une vtable |
| `FUN_` SHC dans une section du SDK placée à l'octet, sans symbole à son adresse (souvent dans une table de données) | [P1.15](#p115-sdk--fonctions-statiques-sans-symbole-dune-section-placée-exactement) : statique ; nom de rôle préfixé par le membre |
| `memcpy(8CExxxxx, bloc du texte, taille)` puis `jmp` vers la destination ; `FUN_` sans référence dans le bloc | [P1.16](#p116-charge-utile-recopiée-puis-exécutée-ailleurs--fausses-fonctions-dans-le-texte) : charge utile, pas des fonctions à cette adresse |
| `FUN_` SHC au déplacement exact d'un symbole de sa section, même taille, une constante ou des lignes de `dbPrint` différentes | [P1.17](#p117-sdk--fonction-publique-modifiée-au-même-déplacement-de-sa-section) : le symbole, dans une version retouchée |
| `FUN_` de 24 octets du runtime C++ (8C18D360..8C18EF84) : `mov.l @r0,r0 ; jsr @r0 ; mov r15,r14` sur une variable de gestionnaire | [P1.18](#p118-runtime-msl--les-statiques-gardent-leur-nom-dans-lobjet-elf) : `terminate`/`unexpected` et leurs statiques, nommés par la bibliothèque |
| Ghidra : `cVarN = '\0'` dans un talon `mov.l lit,r0 ; jmp @r0` (thunk) dont le corps affiché est celui de la cible | [P2.7](#p27-appel-terminal) : saut terminal resté `COMPUTED_JUMP`, à passer en `CALL_RETURN` |
| `lds rN,fpul ; fsca fpul,dr0` (mot `F0FD`) ou `fsrra` (`Fn7D`) dans le cœur | [P6.8](#p68-instructions-spéciales) : intrinsèques `__fsca`/`__fsrra` |
| `mov.l @(24,r4),r0 ; mov.l @(off,r0),r0 ; jsr @r0` | [P4.13](#p413-appel-virtuel) |
| `exts.w r5,rN ; cmp/pl rN ; bf` puis `jsr heap_free` | [P4.8](#p48-destructeur) |
| `mov #1,r5` dans le délai d'un `jsr` vers le slot +8 de la vtable | [P4.10](#p410-delete-p-sur-une-classe-à-destructeur-virtuel) |
| `jsr THeap::heap_alloc` avec `r5 = lit(taille)`, `tst r0,r0`, appel du constructeur | [P4.4](#p44-new-t-et-fonctions-create) |
| `mov.w r0,@(30,rN)` (écriture en +0x1E) dans un constructeur | [P4.3](#p43-le-champ-size-0x1e) |
| `mov.l r4,@r15` puis relectures `mov.l @r15,rN` dans un constructeur | [P3.5](#p35-this-sur-la-pile-dans-un-constructeur) |
| `mov.l lit(fn),r0 ; jmp @r0 ; <arg>` | [P2.7](#p27-appel-terminal) |
| même saut, `fn` = l'adresse juste après le pool (enveloppe à argument par défaut) | [P2.7](#p27-appel-terminal) : deux fonctions |
| `movt rN ; tst rN,rN ; bt` | [P3.1](#p31-prédicat-matérialisé-movt) |
| `tst r0,r0 ; subc r1,r1 ; add #1,r1 ; tst r1,r1 ; bt` | [P3.2](#p32-prédicat-matérialisé-subc) |
| `mov #4,r0 ; mul.l r0,rN ; sts macl,rN` (index de tableau) | [P3.3](#p33-index-de-tableau--shll2-ou-mull) |
| `shlr rN ; shll rN` (efface le bit 0) | [P3.4](#p34-x--1--shlr--shll-ou-constante-sortie) |
| `jsr __l_divs` / `__l_mods` avec `mov #8,r5` | [P3.10](#p310-réduction-de-force-faible) |
| `exts.w`/`extu.w`/`extu.b` répétés, ou absents, autour d'un appel | [P2.4](#p24-extension-des-short-et-des-char), [P5.5](#p55-double-extuw--accesseur-inline), [P5.6](#p56-octet-non-signé-promu) |
| `cmp/hs`/`cmp/hi` contre `cmp/ge`/`cmp/gt` | [P5.1](#p51-signé-ou-non-signé) |
| `mov #-1,rN ; mov.w rN,@…` contre `mov.l lit(0xFFFF)` | [P5.3](#p53-short--1-contre-unsigned-short--0xffff) |
| `cmp/gt` là où l'on attend `<=` | [P5.8](#p58-forme-de-la-borne) |
| `mova lit,r0 ; fmov @r0,frN` | [P6.2](#p62-constantes-flottantes) |
| `mov r4,r1 ; add #d,r1 ; fmov @r1,frN` (pas de déplacement) | [P6.3](#p63-champs-flottants--pas-de-déplacement) |
| `lds rN,fpul ; float fpul,frN` / `ftrc frN,fpul ; sts fpul,rN` | [P6.4](#p64-conversions) |
| `float fpul,frN ; fcmp/gt frN,fr0(0.0) ; bf` puis `fadd` de `0x4F800000` (2^32) | [P6.9](#p69-conversion-unsigned-long--float) |
| `fmov frN,@-r15 ; mov.l rM,@-r15 ; jsr njPrint ; add #8,r15` (flottant variadique) | [P2.11](#p211-flottant-en-argument-variable--4-octets-sans-promotion) |
| `mov #3,rB ; tst rA,rB ; bt` (rA = r15 + k) en tête de fonction ; ou format poussé en `@-r15` avant le `jsr`, r4 libre | [P2.16](#p216-va_start--test-dalignement-de-ladresse-du-premier-argument-variable), [P2.2](#p22-variadiques) (variadique) |
| `add #-8,r15 ; mov.l rA,@r15 ; mov.l rB,@(4,r15) ; jsr ; mov #k,r6` (structure par valeur) | [P2.13](#p213-petite-structure-passée-par-valeur--copiée-sur-la-pile-r6-reste-libre) |
| Ghidra : appel à un seul argument `f(&this->f_X)` là où l'appelé en prend deux ; `add r0,r4` avant le `jsr` | [P2.14](#p214-premier-argument-this--k-calculé-dans-r4--ghidra-lomet) |
| Ghidra : `cVarN = '\0'` puis `if (cVarN == '\0') … CONCAT44 … else … *(double *)` dans le cœur | [P6.1](#p61-fpscr-et-fschg) (correction ; phase 14 : reste après un appel indirect) |
| `sts fpscr,rN ; and lit(0xFFE7FFFF),rN ; lds rN,fpscr`, ou `fschg`/`frchg` en paires, ou `sts.l fpscr,@-r15` … `lds.l @r15+,fpscr` | [P6.11](#p611-shc--mode-du-fpu-changé-puis-rendu) : SHC, mode rendu (sauf `double` de la bibliothèque C) |
| `mova table,r0 ; mov.l @(r0,r1),r0 ; jmp @r0` suivi de mots `8C……` | [P7.1](#p71-switch-dense--table-de-sauts) |
| table de sauts dont chaque cas est `mov.l @(24,r4),r0 ; mov.l lit(off+4k),r2 ; add r0,r2 ; jsr` (phase → slot) | [P4.13](#p413-appel-virtuel) |
| `add rK,r4 ; mov.l @(20,r4),r0 ; mov.l @(off,r0),r0 ; jsr` ; Ghidra : `(**(code **)((int)this->f_XXXX + off))()` sur un champ `void *` | [P4.13](#p413-appel-virtuel) (objet membre, vptr hors +0x18) |
| suite de `cmp/eq #k,r0 ; bt` | [P7.2](#p72-switch-creux-ou-court--suite-de-comparaisons) |
| Ghidra : `case 1.4013e-45:` / `= 1.4013e-45` sans instruction flottante | [P7.8](#p78-switch-sur-un-int-signé-que-ghidra-croit-flottant) |
| `bra test` en tête de fonction, test en bas avec `bt/bf` en arrière | [P7.4](#p74-boucles--rotation-et-faux-débuts) |
| boucle `dt rN ; … bf.s` qui copie des mots | [P7.5](#p75-copie-de-structure--boucle-dt) |
| `jsr __ptmf_scall` (8C18EC4C) avec `r0` = adresse d'un triplet | [P4.15](#p415-pointeurs-de-membres-__ptmf_) |
| octet global testé puis copie de mots vers `.data`, puis mise à 1 | [P4.17](#p417-statique-locale-initialisée-au-premier-passage) |
| `jsr __construct_array` (8C18E5AC) | [P4.7](#p47-tableaux-dobjets--__construct_array) |
| `jsr __nwa` (8C18E3B4) / `__dla` (8C18E370) | [P4.6](#p46-new-et-delete) |
| `xor` d'un champ avec sa propre adresse | [P8.5](#p85-valeur-xor-sa-propre-adresse-count_xor) |
| `and #imm,r0 ; tst r0,r0` | [P8.6](#p86-drapeaux-et-champs-de-bits) |
| `mov.l lit(&g),rN` puis `@(4,rN)`, `@(8,rN)`… sans littéral pour g+4, g+8 | [P8.8](#p88-une-base-et-des-déplacements--une-globale-structurée) |
| `tst rN ; bf L ; bra fin ; mov #0,r0` puis `L:` (cas nul placé avant le cas non nul) | [P7.9](#p79-if--else-avec-deux-return--ordre-des-blocs) |
| `bra fin ; nop` vers un `mov #-1,r0` partagé, au lieu de `bra ; mov #-1,r0` | [P7.10](#p710-break-ou-return-vers-une-sortie-commune) |
| `cmp/pl ; bt` puis `tst ; bt`, puis bornes `cmp/gt`/`cmp/ge` et suite de `cmp/eq` | [P7.11](#p711-switch-mêlant-un-cas-isolé-et-un-intervalle) |
| octet de garde testé **après** un appel, puis appel `__ptmf_scall` | [P4.17](#p417-statique-locale-initialisée-au-premier-passage) |
| `fcmp/gt` contre 0 puis `fadd` d'une constante 4294967296.0 après `float fpul` | [P6.4](#p64-conversions) |
| `extu.w r0,r0 ; mov r0,r4` avant un appel (et non `extu.w r0,r4`) | [P8.12](#p812-extension-dun-u16-rendu-par-une-fonction-inline) |
| `add #0,r0` juste après un `jsr` qui rend un pointeur | [P8.14](#p814-add-0r0-après-un-appel--premier-élément-pris-par-un-accesseur-inline) |
| Ghidra : `return 0xXXXXXXXX;` (constante) alors que le désassemblage teste un champ d'une globale de `.data` | [P8.16](#p816-globale-initialisée-de-data-lue-comme-une-constante-par-ghidra) |
| deux `mov #0,r0` distincts en fin de `switch` (fonction qui rend toujours 0) | [P7.10](#p710-break-ou-return-vers-une-sortie-commune) |
| un argument fini dans le délai du `jsr` que mwshc ne reproduit pas | [§9](#9-limites-connues) |
| vtable chargée par un seul `mov.l`, dans le destructeur ; aucun constructeur | [P4.21](#p421-classe-jamais-construite--vtable-installée-par-le-seul-destructeur) |
| `const char *` de `.data` vers une chaîne `T…`, lu par aucun code | [P4.22](#p422-variables-de-nom-dans-lordre-du-source-variables-orphelines) |
| `mov #44` ou `mov #52 ; mul.l` sur l'état, `add #k`, puis `__ptmf_test`/`__ptmf_scall` ; chaîne en tête d'entrée | [P4.23](#p423-table-détats-à-noms-de-débogage-structures-de-pointeurs-de-membres) |
| `bra` dont la cible est sa propre adresse, `nop` dans le délai | [P7.12](#p712-boucle-sans-fin--bra-vers-lui-même) |
| `bf suite ; rts ; nop` puis des écritures (bloc après la sortie, fonction feuille) | [P7.7](#p77-queues-de-fonction-et-sorties) (`goto`) |
| `bf fin ; bt suite ; bra fin ; nop` (deux tests avant une sortie) | [P7.10](#p710-break-ou-return-vers-une-sortie-commune) (`if (a \|\| b) return;`) |
| `extu.w rN,rN` dans le délai d'un `jsr`, u16 chargé directement dans rN | [§9](#9-limites-connues) cas 6 |
| `jsr operator new` là où l'on attend `THeap::heap_alloc` inline | [P3.9](#p39-inlining) (`inline_depth(2)`) |
| `mov.w @(r0,rB),rN ; extu.w rN,rN` (un seul) avant un appel, ou `extu.w` dans le délai : u16 passé à l'appelée | [P2.15](#p215-champ-u16-passé-en-argument--le-type-du-paramètre-de-lappelée-plug-in-r3) |
| `add #60,r3` puis quatre copies de 3 mots depuis `@r3`, une destination gardée en r1 (constructeur inline) | [P8.15](#p815-copies-répétées-dun-même-vecteur--adresses-gardées-dans-des-pointeurs-locaux) |
| `__sinit` de 600 à 1 300 octets : copies de triplets vers une table, `mov.l lit(8C292AE0)` (`__ptmf_null`) | [P4.18](#p418-initialiseurs-statiques-__sinit_) (tables d'états, `tools/match_sinit.py`) |
| octets non désassemblés après `rts ; slot` + pool, dont l'adresse est un mot de `.data` (table `{init, run, release}`, fiche d'éditeur) | [P1.10](#p110-fonctions-atteintes-seulement-par-une-table-de-données) |
| cibles des `bt` d'un `switch` court dans un ordre différent de celui des `cmp/eq` | [P7.13](#p713-switch-court--lordre-des-case-du-source-fixe-lordre-des-blocs) |
| `bt` vers un `bra fin ; mov #0,r0` placé avant le dernier appel (sortie nulle anticipée) | [P7.14](#p714-if-a--b-return-0--le-retour-nul-placé-en-tête) |
| chargement vers r4..r7 dans le délai d'un `bt.s`, argument utilisé seulement dans la branche | [P8.17](#p817-argument-chargé-dans-le-délai-dun-bts--lu-avant-le-test) |
| `cmp/eq #N,r0 ; bf` en test de boucle (compteur) | [P7.4](#p74-boucles--rotation-et-faux-débuts) (borne `!=`) |
| `mov rThis,r4` avant le second appel d'une fonction qui ne lit pas r4 | [P2.9](#p29-paramètres-non-lus-et-arité) (méthode) |
| `mov rN,r0` (copie d'un paramètre) juste avant `rts`, non relu | [P2.42](#p242-mov-rnr0-paramètre-ou-paramètre--k-juste-avant-rts--la-fonction-rend-son-paramètre) (`return dst;`) |
| r0 d'un `jsr @rN` sur un chemin, `mov #0,r0` sur l'autre, lu par les appelants | [P2.43](#p243-jsr-rn-appel-indirect-fusionné-avec-mov-0r0-avant-rts--valeur-de-lappel-ou-0) |
| fr0 relu après sa dernière écriture (ou venu d'un appelé non `f32`) sur chaque chemin vers `rts` | [P2.44](#p244-fr0-écrit-puis-relu-avant-rts-ou-jamais-écrit--pas-de-retour-float) (pas de `float`) |
| `fschg` / `frchg` puis `fmov` de paires ou de la banque XF | [P2.45](#p245-fschg--frchg--paires-et-banques-lectures-de-fr4fr11-sans-paramètre) (flottants fantômes) |
| rN écrit juste avant le `jsr` (ou dans son délai) et relu par rien avant l'appel, à chaque site, appelée qui ne lit pas rN | [P2.46](#p246-registre-décriture-morte-avant-chaque-jsr--argument-non-lu) (argument non lu) |
| r0 relu (`tst #k,r0`, `@(r0,Rn)`, `mov.l r0,@…`) après sa dernière écriture, sur chaque chemin vers `rts` | [P2.5](#p25-valeur-de-retour-r0-de-travail-booléens) (`void`) |
| registre suivant le dernier paramètre lu, jamais écrit par les appelants (leur propre rN) | [P2.9](#p29-paramètres-non-lus-et-arité) (arité) |
| `add #-4,r15 ; mov.l r4,@r15 ; … fmov @(r0,r15),fr0` ou `fmov fr4,@r2 ; mov.l @r15,r0` (bits float ↔ entier) | [P6.10](#p610-bits-dun-float-relus-comme-entier-et-linverse--passage-par-la-pile) |
| fonction terminée par `cmp/ge … ; rts ; nop` sans écriture de r0 (test dont personne ne lit T) | [P7.15](#p715-garde-finale-sans-effet--les-comparaisons-restent-sans-movt-ni-écriture-de-r0) |
| destructeur : deux écritures du vptr de suite, chacune après un `tst this,this`, puis l'appel d'un destructeur avec `mov #0,r5` | [P4.24](#p424-destructeurs-parents-vides-sur-deux-niveaux--pragma-inline_depth2) (`#pragma inline_depth(2)`) |
| `mov.w @(r0,rN),r0 ; extu.w r0,r0 ; or #k,r0` puis `mov.w` (bits d'un champ u16) | [P5.11](#p511-x--k-sur-un-champ-unsigned-short--extuw-avec-les-builds-r3) : builds R3 |
| prologue où seule la place d'un `mov r5,rN` (avant ou après `sts.l pr`) diffère | [P2.17](#p217-paramètre-pointeur--son-type-fixe-le-moment-de-sa-copie-dans-le-prologue) (paramètre typé, pas converti) |
| `tst r14,r14 ; bt` (this) juste avant un `heap_alloc` | [P4.4](#p44-new-t-et-fonctions-create) (`if (this) new T(this, …)`) |
| fonction de 12 octets `add #-4,r4 ; mov.l lit(f),r0 ; jmp @r0 ; nop` présente seulement dans une vtable | [P4.25](#p425-ajusteur-de-this-dune-base-secondaire--add--kr4--jmp) (héritage multiple) |
| `jsr heap_alloc ; mov #k,r5 ; tst r0,r0 ; bt.s ; mov r0,r14` puis `mov r0,r4` pour le constructeur (un seul registre) | [P4.26](#p426-new-de-placement-après-heap_alloc--un-seul-registre-pour-lobjet) (`::new (p) T`) |
| table de sauts dont plusieurs cas appellent la même fonction avec `mov r6,r5` puis `mov #k,r6` / `mov #k,r7` (constantes différentes) | [P4.27](#p427-répartiteur-de-phases--un-gestionnaire-partagé-par-plusieurs-phases-avec-une-constante) (état paramétré) |
| constructeur : vtable écrite en `@(d,r14)` puis `mov.l @(d,r4),r0 ; mov.l @(k,r0),r0 ; jsr` (vptr relu) | [P4.28](#p428-constructeur-qui-appelle-un-virtuel--appel-indirect-par-la-vtable-quil-vient-dinstaller) (virtuel appelé dans le constructeur) |
| `mov #-1,r7` entre deux `mov.l rN,@-r15` d'arguments | [P2.18](#p218-paramètre-unsigned-long-qui-reçoit--1--constante-propre-chargée-après-le-premier-push) |
| `exts.b r0,r0`/`extu.w r0,r0` juste après un `jsr`, à tous les sites qui lisent r0 | [P2.19](#p219-valeur-rendue-étendue-par-lappelant--la-fonction-rend-un-char-ou-un-short) (retour étroit) |
| `mov.w @…,r5` (ou `mov.b`) sans extension jusqu'au `jsr`, à tous les sites | [P2.20](#p220-argument-chargé-par-movbmovw-et-passé-sans-extension--paramètre-étroit) (paramètre étroit) |
| `tst #1,r0 ; movt r0 ; cmp/eq #1,r0 ; bt` | [P5.12](#p512-f--1--1--tst--movt--cmpeq-1) (`!(f & 1) == 1`) |
| `fcmp/gt ; bf affecte ; bra suite ; nop` (minimum ou maximum) | [P3.12](#p312-macro-ou-fonction-inline--le-registre-du-résultat-change) (macro `MIN`) |
| `mova lit(254.0) ; fmov ; ftrc` (constante convertie à l'exécution) | [P6.12](#p612-constante-convertie-en-entier-à-lexécution--ftrc-dun-littéral-2540) (facteur en variable locale) |
| `mov.l @gvar,rN ; add rK,rN ; mov.l rX,@(r0,rN)` avec `rK = lit(K)` (tableau d'un objet, `+K` avant l'indice) | [P8.19](#p819-tableau-dun-objet-adressé-par-décalage-brut--base--k--i4) (décalage brut) |
| octet de garde testé, puis `mov #0 ; mov.l @sel ; mov #1 ; mov.b @garde` | [P4.17](#p417-statique-locale-initialisée-au-premier-passage) (`static long sel = 0;`) |
| `cmp/pz ; bt` puis `mov #0 ; bra range`, ensuite `cmp/gt ; bf ; bra range ; nop ; mov` (bornes) | [P3.12](#p312-macro-ou-fonction-inline--le-registre-du-résultat-change) (ternaire imbriqué `CLAMP`) |
| copie d'un gabarit `@N` sur la pile au milieu de la fonction, juste avant son premier usage | [P8.21](#p821-tableau-local-initialisé--la-copie-du-gabarit-se-fait-à-la-déclaration) (déclaration tardive) |
| `tst rN ; bf court` en tête d'un `if` à deux branches : branche courte d'abord | [P7.17](#p717-branche-courte-placée-en-tête--condition-inversée-et--0) (condition inversée) |
| `jsr` vers sa propre adresse seulement aux feuilles de deux niveaux de tests emboîtés | [P3.14](#p314-fonction-récursive-dépliée-deux-fois-par-le-compilateur--pragma-inline_depth2) (récursion dépliée) |
| `ftrc ; sts fpul,r0 ; extu.b r0,rN` (octet tiré d'un flottant) | [P6.13](#p613-flottant-converti-en-octet--unsigned-charlongf-garde-lextub) |
| `tst r1,r1 ; bt L ; bra fin ; nop` après un prédicat matérialisé | [P7.18](#p718-retour-anticipé-sur-un-booléen--if-b-return-x-return-k) (retour anticipé) |
| `mov.l lit(k),r4 ; mov.l lit(&g),r0 ; add r0,r4` (déplacement avant l'adresse) | [P8.24](#p824-membre-dun-sous-objet-dune-globale--le-déplacement-chargé-avant-ladresse) (sous-objet) |
| `add #k,r0 ; shll2 r0` sur un indice u16 étendu | [P8.25](#p825-indice-longu16--k--add-k-avant-shll2-pas-add-4k-sur-la-base) |
| `mov.l lit(T),rN ; add #k,rN ; mov.w @(r0,rN)` (indice × taille dans r0) ; globale Ghidra en `T + k` | [P8.23](#p823-champ-dun-tableau-global-de-structures--litt--add-k-avant-lindice-globale-décalée-de-k) (`T[i].champ`, base `T`) |
| appel avec `this + k` ou `@(k,this)` en r4 ; l'appelée lit un flottant ou un octet en `@r4` ; Ghidra : `(this->obj).up = (TObject *)n` | [P4.29](#p429-fonction-sur-un-sous-objet-ou-une-petite-structure--le-préfixe-de-classe-de-lappelant-trompe) (pas un `TClasse *`) |
| Ghidra : `param_1[1].champ` dans un `FUN_` de `run_phase` ; littéraux de pool au-delà de la base | [P4.30](#p430-gestionnaire-de-phase-sans-nom--param_11champ--this--sizeofbase--champ) (champ de la fille) |
| `mov.l @(20,r4),r0 ; mov.l @(24,r0),r0 ; jsr @r0 ; tst r0,r0` sur un membre (+0x404…) à chaque image | [P4.31](#p431-fondu-dapparition-ou-de-disparition--slot-de-tmaterialfade-appelé-à-chaque-image) (fondu : état d'apparition / disparition) |
| slot de vtable dont les implémentations lisent r4 seul ou r4..r5 ; souche `rts ; fldi0 fr0` dans la famille | [P2.22](#p222-méthode-virtuelle--larité-est-celle-du-slot-pas-celle-que-lit-la-surcharge) (arité et retour du slot) |
| `rts ; mov.l @(r0,r1),r0` (chargement dans le délai, sans appelant qui lise r0) | [P2.23](#p223-movl-drmr0-juste-avant-rts-non-relu--la-valeur-rendue) (valeur rendue) |
| un chemin `tst r0,r0 … rts`, les autres `jsr f` puis `rts` sans toucher r0 | [P2.24](#p224-r0-relu-sur-un-chemin-r0-dun-appel-sur-les-autres--fonction-void) (`void`) |
| `mov r14,r0 ; rts` où r14 tient le résultat d'un `jsr` (fabrique `create`) | [P2.27](#p227-mov-rnr0-juste-avant-rts-rn--résultat-dun-appel-gardé--la-valeur-rendue) (valeur rendue) |
| `mov r4,r13` en prologue sans relecture ; `add r5,r0` ; `tst r5,r5` seul usage d'un paramètre | [P2.28](#p228-paramètre-lu-sans-usage-qui-le-type--recopie-morte-addition-test-dégalité) (paramètre déclaré) |
| `mov.l r5,@(d,r4)` seul usage de r5 | [P2.29](#p229-paramètre-seulement-rangé-en-mémoire-mot--arité-sûre-type-inconnu) (paramètre, type inconnu) |
| `sts.l pr,@-r15` en tête puis `mov.l lit(f),r0 ; jsr`, r4 non écrit | [P2.25](#p225-paramètre-transmis-tel-quel-à-lappelée--le-littéral-chargé-après-stsl-pr) (paramètre transmis) |
| corps d'une fonction hors ligne recopié ailleurs avec d'autres registres, `jsr` vers elle dans d'autres fonctions | [P3.15](#p315-pragma-auto_inline-off-et-fonctions-inline-explicites--corps-dupliqué) |
| r0/r1 permutés seulement, pointé de 32 bits | [P5.13](#p513-pointé-int--contre-long---les-registres-changent) (`int *`) |
| `jsr malloc ; tst r0,r0` sans branche, puis `mov.l r0,@global` | [P7.19](#p719-tst-r0r0-mort-après-une-allocation--expression-conditionnelle-ignorée) |
| `tst r0,r0 ; bt L ; bra M ; nop` puis un literal pool, après un appel (un `bf` suffirait) | [P7.20](#p720-switch-sur-le-résultat-dun-appel--bt-vers-case-0-bra-vers-default-pool-entre-les-deux) (`switch` sur le résultat) |
| table de sauts à `rts ; mov #k,r0`, défaut `mov #d,r0 ; rts ; nop` | [P7.21](#p721-switch-vers-une-valeur--r--k-break-et-un-seul-return) |
| `cmp/ge ; rts ; movt r0` (booléen dans le délai) | [P7.22](#p722-booléen-rendu--if-c-return-1-return-0-contre-return-c) |
| `rts ; mov #k,r0` anticipé puis `rts ; shlr8 r0` (calcul final dans le délai), indices par `shll2` | [P3.16](#p316-unité-en--o2--dernier-rts-rempli-après-un-retour-anticipé-indice-par-shll2) (`-O2`) |
| deux vtables écrites (V en +0x30, V+8 en +0x1C), constructeur de base sur `this + 4` | [P4.32](#p432-héritage-multiple-première-base-sans-virtuel--vptr-propre-après-les-bases-ajusteur-4) |
| destructeur : un seul vptr puis `jsr TObject::~TObject` malgré un parent intermédiaire | [P4.33](#p433-destructeur-qui-appelle-directement-tobject--la-source-dérive-de-tobject) |
| `add rK,r3` (k en registre) avant `shll2` d'un indice long | [P8.26](#p826-indice-longi--k-avec-i-long--même-effet-que-p825) |

| chaîne du pool placée avant une chaîne d'une fonction antérieure, code recopié dans plusieurs fonctions sans copie hors ligne | [P1.19](#p119-fonction-hors-ligne-absente-de-limage--dépliée-partout-éliminée-à-lédition-des-liens) |
| `mov.l @r15,r4 ; mov.l @(k,r4),r0` (this relu dans r4) puis `jsr f ; nop`, f sans paramètre | [P2.30](#p230-appel-à-une-fonction-sans-paramètre-avec-this-dans-r4--relecture-de-this-dans-r4) |
| `and #k,r0 ; tst r0,r0` suivi d'aucune branche | [P7.23](#p723-test-mort-au-milieu--and-k--tst-sans-branche-if-f--k-r--valeur-déjà-là) |
| `bra M ; mov #1,r0` deux fois puis `mov #0,r0 ; M: tst r0,r0` | [P7.24](#p724-booléen-dune-méthode-inline-à-retours-multiples--bra-m--mov-1r0-puis-mov-0r0--m-tst-r0) |
| argument lu dans le délai du `jsr` d'un autre argument, gardé dans r8..r14 | [P8.27](#p827-argument-lu-avant-lappel-qui-donne-largument-suivant--movl-kr1r14-dans-le-délai) |
| `fmov fr0,fr4` placé entre deux chargements d'arguments entiers (`r6` avant `fr4`) | [P2.31](#p231-ordre-dévaluation-des-arguments--la-place-du-flottant-dans-le-prototype) (rang du flottant) |
| `extu.b r0,r4` avant un `jsr` sur un argument calculé | [P2.32](#p232-paramètre-étroit--le-transtypage-explicite-nétend-quavec-un-paramètre-long) (paramètre `long` + transtypage) |
| `mov #k,r4 ; … ; mov r4,r0 ; jsr @r1` (r4 relu avant l'appel, jamais posé pour lui) | [P2.33](#p233-registre--fixé--à-lappel-mais-jamais-écrit-pour-lui--pas-un-argument) (pas un argument) |
| `mov r4,r14` en prologue puis `mov r14,r5 ; jsr` | [P2.34](#p234-paramètre-transmis-dans-un-autre-registre-dargument--lecture-explicite) (paramètre) |
| `rts ; nop` seul dans un slot de vtable | [P2.35](#p235-corps-vide-rts--nop-dans-une-famille-de-méthodes-virtuelles--slot-void) (slot `void`) |
| r5..r7 non touchés avant `mov.l @(24,r4),r0 ; mov.l @(off,r0),r0 ; jsr @r0` | [P2.37](#p237-registre-laissé-tel-quel-à-un-appel-virtuel--larité-du-slot-décide) (arité du slot) |
| `jsr g ; … ; rts` sans réécrire r0, aucun appelant ne lit r0 | [P2.38](#p238-return-g-contre-g--mêmes-octets-lecture-minimale-void) (`void`, indécidable) |
| r0 calculé juste avant `rts`, non relu | [P2.39](#p239-valeur-calculée-dans-r0-et-non-relue-avant-rts--la-valeur-rendue) (valeur rendue) |
| `jsr @r0 ; add #k,r4` | [P2.40](#p240-add-kr4-dans-le-délai-du-jsr--pointeur-intérieur-pas-this) (membre, pas `this`) |
| `mov.b @r0,r1 ; exts.b r1,r1 ; tst` puis `extu.b r1,r4` | [P5.14](#p514-long-ch--s--movb--extsb-rnrn-puis-extub) (`long ch = *s`) |
| table de sauts de 16..18 entrées vers presque toutes la sortie | [P7.25](#p725-switch--table-depuis-0-et-cas-énumérés-switch-sur-un-ternaire-chute-dans-le-cas-suivant) (cas vides énumérés) |
| r3/r4 permutés sur `g = m->entry[k].object` | [P8.28](#p828-accesseur-inline-dune-table--les-registres-de-ladresse-et-du-résultat-séchangent) (accesseur inline) |
| membre relu juste avant le `fadd` final | [P8.29](#p829-a--e-relit-a-après-le-calcul-de-e--x--e--a-le-garde) (`a += e`) |
| trame de pile décalée de 4..8 octets, locaux mal placés | [P8.30](#p830-locaux-sur-la-pile--le-premier-déclaré-est-à-ladresse-la-plus-haute) (ordre des déclarations) |
| `lit(@stringBase0) ; add #k` rechargé à chaque tour d'une boucle | [P1.20](#p120-chaîne-littérale-contre-extern-char--k--recalcul-dans-la-boucle-ou-registre-sauvegardé) (littéral dans l'appel) |
| relocation `RELA` du SDK à `r_addend` nul, cible `BSG+k` | [P1.21](#p121-objets-elf-du-sdk--addend-rangé-dans-la-section-données-du-fichier-par-symbole-de-section) (addend dans le mot ; variable du fichier) |
| paramètre copié tard, pas au prologue | [P2.36](#p236-paramètre-recopié-dans-une-variable-locale--la-copie-du-prologue-change-de-place) (`long size = len;`) |
| constructeur de base déplié par le plug-in R3, appelé dans l'image | [P3.17](#p317--cw_inline-noauto--le-constructeur-de-base-défini-dans-le-même-fichier-reste-appelé) (`-cw_inline noauto`) |
| `cmp/eq #k ; bt L ; bra fin ; nop` | [P7.26](#p726-switch-à-un-seul-cas--cmpeq-k--bt-l--bra-fin--nop) (`switch` à un cas) |
| inline de somme des étages : r5/r6 permutés dans une feuille | [P7.27](#p727-inline-à-résultat-unique-ifelse-puis-un-return-contre-retour-anticipé) (forme du retour) |
| `mul.l` par 4 gardé là où `x*4` donnerait `shll2` (plug-in R3) | [P5.15](#p515-idx--x-idx--4--le-plug-in-garde-mull) (`idx *= 4`) |
| deux registres conservés permutés (compte puis objet alloué) | [P8.32](#p832-variable-réutilisée--sa-durée-de-vie-fixe-lordre-des-registres-conservés) (variable réutilisée) |
| `cmp/ge r1,r0 ; bt fin` contre `cmp/gt r0,r1 ; bf fin` | [P7.28](#p728-borne-écrite-ii--k-contre-i--k--sens-de-la-comparaison) (`!(i >= k)`) |
| fonction courte appelée dans l'image, dépliée par mwshc | [P4.35](#p435-pragma-auto_inline-off--garder-une-fonction-appelée) (`auto_inline off`) |
| `bra test` en tête, corps terminé par `bra fin ; nop`, test en bas d'une « boucle » d'un tour | [P7.29](#p729-while-c---break--test-placé-en-bas-sortie-par-bra-fin--nop) (`while … break`) |
| tableau de pointeurs parcouru, `mov.l @rP,r4` répété avant chaque accès | [P8.33](#p833-parcours-dun-tableau-de-pointeurs--pointeur-qui-avance-élément-relu-à-chaque-usage) (`(*p)->`) |
| argument passé dans r5..r7 sans `mov`, le registre étant celui d'une locale de boucle | [P2.41](#p241-locale-allouée-dans-un-registre-dargument--argument-sans-mov) (vrai argument) |
| `extu.w` du paramètre avant la lecture du champ dans une égalité | [P5.16](#p516-égalité-entre-un-paramètre-étroit-et-un-champ--lopérande-de-gauche-est-étendu-dabord) (`owner == w->owner`) |
| `tst ; bf L ; mov.l lit,r0 ; rts` (cas nul en premier) sur une globale testée | [P7.30](#p730-p--0-contre-p--lordre-des-blocs-dun-if--else-à-deux-return) (`== 0` et `else`) |
| `cmp/eq ; movt rN ; tst rN,rN` pour chaque terme d'un `\|\|` | [P7.31](#p731-prédicat-inline-à-une-comparaison--movt-puis-tst) (prédicat inline) |
| résultat d'un appel rangé dans le registre conservé d'un paramètre mort | [P8.34](#p834-paramètre-réutilisé-pour-le-résultat-dun-appel--un-registre-conservé-partagé) (`text = f(text)`) |
| `mov.l @r15,rN` dans le délai du `jsr` suivant l'appel qui a rempli `@r15` | [P8.35](#p835-copie-dune-locale-de-pile-juste-après-lappel-qui-la-remplit) (`n = size`) |
| `mov.l lit(tab),r4 ; … ; add r0,r4` (base dans le registre d'argument, produit ajouté au délai) | [P8.36](#p836-p--base-p--i--base-dans-le-registre-dargument-produit-ajouté-ensuite) (`p = tab; p += i;`) |
| `(s + i * 4)` puis `add #k` ou `@(r0,rN)` avec r0 = k : déplacement du tableau après l'indice | [P8.37](#p837-tableau-membre-indexé--limage-ajoute-lindice-à-la-base-puis-le-déplacement-du-tableau) |
| copie de structure par `mov.l @r3+` contre `mov.b @r3+` | [P8.38](#p838-structure-de-caractères--copie-octet-par-octet--un-mot-dans-la-structure-rend-la-copie-par-mots) |
| `add #44,r3 ; add #8,r3` non replié | [P8.39](#p839-champ-dun-élément-de-tableau-de-structures--add-k1--add-k2-non-replié) |
| fonction dépliée avec des registres permutés, la même seule correspond | [P4.36](#p436-fonction-dépliée-automatiquement--ses-registres-dépendent-de-sa-forme-pas-de-son-code-seul) |
| boucle de caractères : test `tst` du caractère après le compteur, octet relu | [P7.32](#p732-boucle--tant-que---tests-séparés-par-break-contre-condition-composée) |
| `switch` en chaîne `cmp/eq` : bloc du `default` juste après les comparaisons | [P7.33](#p733-switch-en-chaîne--le-default-écrit-en-premier) |
| `cmp/eq #1 ; bt L1 ; bra Ldef ; nop ; bra fin ; nop` (bloc mort avant le cas 1) | [P7.34](#p734-case-0-return--bloc-mort-bra-fin-dans-la-chaîne) |
| flottant relu en mémoire après le calcul de la borne (`fmov @r0` puis `fcmp/gt`) | [P8.40](#p840-borne-calculée-puis-n--x--le-membre-est-relu-après-la-borne) |
| adresse de l'appelé chargée après les arguments, objet après la motion | [P8.41](#p841-appel-enveloppé-dans-une-fonction-inline--ordre-dévaluation-des-arguments) |
| `fadd ; fmov fr1,@r1 ; fcmp/gt` sans relecture après l'écriture | [P8.42](#p842-p--k--c--valeur-de-laffectation-sans-relecture) |
| deux masques `& ~3` : constante `0xFFFFFFFC` puis `shlr2 ; shll2` | [P8.43](#p843-même-masque-répété--constante-puis-décalages) |
| minimum : `cmp/gt rC,rS ; bf X ; bra fin ; nop ; X: mov rS,rN` (pas de `mov` dans le délai) | [P7.35](#p735-minimum-par-ternaire--bra-fin--nop) |
| `add #1,r0` puis `shll2` pour `t[i + 1]` (au lieu d'un `add #4` sur la base) | [P8.44](#p844-indice-unsigned-longi--1--le-1-reste-avant-le-décalage) |
| `mov.w @(r0,r14),r4 ; extu.w r4,r4 ; extu.w r4,r3 ; cmp/hi r3,r1` puis appel avec r4 | [P8.45](#p845-paramètre-unsigned-short--extuw-dans-le-registre-dargument) |
| `shlr16 ; exts.w ; extu.w` (mot haut d'un paramètre) | [P8.46](#p846-mot-haut-signé--unsigned-shortshortx--16-avec-long-x) |
| quatre `fmov fr1,@rN` aux adresses décroissantes (+0xAC, +0xA8, +0xA4, +0xA0) | [P8.47](#p847-affectation-en-chaîne--écritures-en-ordre-inverse) |
| même masque `and` refait sur la même valeur, registres d'une fonction longue décalés | [P8.48](#p848-sous-expression-répétée-plutôt-quune-variable) |
| deux boucles jumelles (branches d'un `if`) : compteur et constante échangés entre r11 et r12 | [P8.49](#p849-une-variable-de-boucle-par-branche) |
| deux boucles enchaînées (joueurs puis ennemis) : la seconde incrémente le registre de la borne de la première | [P8.50](#p850-seconde-boucle-sur-le-compteur-de-la-première--for-i--n-i--end-i) |
| `fcmp/gt fr1,fr0` (lecture dans fr1, borne `1 - d` dans fr0) | [P8.51](#p851-côté-de-la-comparaison-flottante--a--10f---d-et-10f---d--a) |
| `exts.b ; cmp/gt rX,r0(8) ; bt fin` pour une correction modulo 8 | [P8.52](#p852-octet-signé-borné--x--8-plutôt-que-x--8) |
| adresse `table + i * 8` calculée avant un `jsr` et gardée dans un registre sauvegardé | [P8.53](#p853-pointeur-sur-lentrée-dune-table-pris-avant-un-appel) |
| `extu.b r11,r0 ; tst r0,r0 ; bf.s corps ; add #-1,r11` | [P8.54](#p854-compteur-unsigned-char-décrémenté-dans-le-test--while-c--) |
| même `+=` produit, `fadd` dans un ordre différent selon la branche | [P8.55](#p855-x--a--b-dans-les-deux-branches-dun-if--ordre-de-fadd-différent) |
| même fonction appelée avec `extu.w` dans le délai à un endroit et `mov.w` seul ailleurs, dans la même unité | [P8.56](#p856-deux-prototypes-pour-un-même-appelé--surcharge-c-à-la-même-adresse) |
| adresse d'une locale de pile recalculée (`mov r15,rN ; add #k,rN`) à chaque usage au lieu d'un registre conservé | [P8.57](#p857-locale-initialisée-à-sa-déclaration--adresse-recalculée) |
| `ftrc ; sts fpul,r3 ; mov.l r3,@(4,r15) ; mov.l @(4,r15),r3 ; add r1,r3 ; mov.l r3,@r15 ; mov.l r14,@(4,r15)` | [P8.58](#p858-champ-dune-structure-locale-servant-de-temporaire) |
| attaque `{type, puissance}` par valeur : puissance écrite en +4 avant le type en +0 | [P8.59](#p859-ordre-des-écritures-dune-structure-passée-par-valeur) |
| champ relu (`mov.l @(r0,r4)`) dans le corps d'une boucle alors que la condition vient de le charger | [P8.60](#p860-champ-relu-dans-le-corps-dune-boucle--lecture-sous-un-autre-type) |
| littéral flottant à un ulp du décimal court (0x40CF5C2A au lieu de 0x40CF5C29) | [P8.61](#p861-littéral-flottant-à-un-ulp--écrire-la-valeur-exacte) |
| deux structures locales remplies avant deux appels : écritures entrelacées, `this + k` pris tôt | [P8.62](#p862-structure-locale-remplie-par-un-constructeur-inline) |
| `create` à constructeur inline : `jsr` vers un constructeur de structure membre au lieu de `__construct_array` | [P8.63](#p863-constructeur-inline-dans-create--membre-structure-à-constructeur-non-déplié) |
| `mov #1,r0 ; cmp/ge rI,r0` (borne 1 dans un registre) au lieu de `cmp/pl` | [P8.64](#p864-longj--1-contre-j--0) |
| deux tests d'un `&&` : `tst ; bf suite ; bra commun ; nop` vers un `return 0` partagé en fin de corps | [P8.65](#p865-if-a--b----else-return-0--bloc-de-retour-partagé) |
| `DAT_x = k; DAT_x+4 = …; DAT_x+5 = …;` puis `f(&DAT_x)` : un littéral de pool par champ | [P8.66](#p866-structure-statique--un-littéral-du-pool-par-champ-une-globale-dat_-par-champ-dans-ghidra) : une seule statique ; la typer sur toute son étendue |
| `jsr __l_divs` une fois, résultat gardé et multiplié plus bas ; base globale chargée avant le `jsr` | [P8.67](#p867-division-par-une-constante-écrite-deux-fois--un-seul-__l_divs-résultat-gardé) (`level / 5` répété, sans locale) |
| `add #40,rN ; add #4,rN` (ou `add r0,rN ; add #4,rN`) avant un `tst` ou un `mov.w @rN` | [P8.68](#p868-membre-du-premier-élément-dun-tableau-membre--deux-add-au-lieu-dun) (accesseur inline ou pointeur intermédiaire) |
| `add #1,r1 ; exts.w r1,r0 ; cmp/hi r0,r3 ; bt boucle` (compteur `short` contre une borne sans signe) | [P8.69](#p869-indice-short-comparé-à-sizeof--extsw--cmphi) |
| `fldi0 fr1 ; fcmp/gt fr2,fr1 ; bt B`, bloc « positif » en séquence | [P8.70](#p870-if-x--00f-a-else-b--le-cas-vrai-dabord-fcmpgt-x0--bt-b) (`x >= 0.0f`) |
| quatre `fdiv` par 256 qui relisent le quad après `u2 = u1 + w` | [P8.71](#p871-coordonnées-de-texture-calculées-en-place-puis-divisées) |
| `fmul lit(0x4F7F0000)` puis conversion non signée et `or 0xFFFFFF`, sans `shll16 ; shll8` | [P8.72](#p872-couleur-argb-dun-alpha-flottant--alpha--42781900800f) |
| `mov.b @rS,r4` puis `jsr` sans `exts.b` dans le délai | [P2.47](#p247-caractère-passé-tel-quel--movb-rsr4-sans-extsb-avant-le-jsr) (paramètre `char`) |
| `mov.l @(r0,r4),r0 ; tst r0,r0 ; rts ; nop` (test sans usage) | [P7.36](#p736-if-champ-return-en-fin-de-fonction--tst-sans-branche-avant-rts) (`if (!x) return;`) |
| `mov #3 ; cmp/gt rX,r1` là où le source de référence écrit `<= 2` | [P7.37](#p737-x--k-contre-x--k--1--la-constante-comparée-se-lit-dans-limage) |
| registre conservé testé sans écriture sur un chemin (Ghidra `unaff_rN`) | [P8.73](#p873-locale-lue-sans-écriture-sur-un-chemin--le-registre-conservé-garde-sa-valeur-dentrée) (locale non initialisée) |
| `extu.w r4,r4 ; shll8 r4 ; … ; or r0,r4` après un test qui consomme l'`extu.w` | [P8.74](#p874-ch--8-ch--b-contre-ch--ch--8--b-sur-un-unsigned-short) |
| `mov r1,r0 ; add #k,r0 ; fmov …,@r0` depuis une copie de r15 faite avant un `if` | [P8.75](#p875-pointeur-sur-un-tableau-local-affecté-avant-un-if--adresses-calculées-depuis-un-registre) |
| `mov #0,r4` avant `mov #40,r0` pour trois `mov.b r4,@(r0,r3)` successifs | [P8.76](#p876-octets-mis-à-zéro-en-chaîne--la-constante-nulle-sort-avant-lindex) (`r = g = b = 0`) |
| `mov.l @(0xDC,rE),r5 ; … ; add r3,r5 ; add #28,r5` (index puis champ) | [P8.77](#p877-élément-de-tableau-pointé-puis-champ--lindex-avant-le-décalage-du-champ) (`s = &t[i]; s->pos`) |
| `mov.w @…,r1 ; extu.w r1,r4` avant `jsr` pour un champ `unsigned short` | [P2.48](#p248-champ-16-bits-passé-à-un-paramètre-long--extuw-ou-extsw-avant-le-jsr) (paramètre `long`) |
| constructeur : `bra fin ; mov.l @r15,r0` (this relu dans le délai) après un `or` sur les drapeaux | [P7.38](#p738-return-anticipé-dans-un-constructeur--bra-vers-lépilogue-this-relu-dans-le-délai) |
| deux écritures nulles du même champ, la première juste après la vtable | [P4.37](#p437-champ-initialisé-dans-la-liste-et-dans-le-corps--deux-écritures) (`m(0)` puis `m = 0`) |
| `local[3] = (f32)DAT_x; local_c = 0; local_8 = 0;` : premier mot lu, les autres en constantes | [P8.78](#p878-vecteur-local-initialisé-par-une-constante-de-data--un-seul-dat_-dans-ghidra) (vecteur local `= {0, 0, -100}` copié de `.data`) |
| `mov.l @(k,r15),r0` avant l'épilogue, atteint par plusieurs `bra` ; paramètre gardé en registre | [P3.18](#p318-valeur-rendue-à-sortie-unique--la-variable-reste-en-pile-les-paramètres-en-registres) (sortie unique) |
| `cmp/gt` + `cmp/pz` avant une table de sauts sur un champ typé `unsigned long` | [P5.17](#p517-switch-sur-un-champ-unsigned-long--cmphi--seul-long-f-donne-cmpgt) (`switch (*(long *)&f)`) |
| deux temporaires flottants permutés (fr4/fr6) malgré tous les ordres de déclaration | [P6.15](#p615-expression-flottante-rendue-par-une-fonction-inline--autre-coloriage-des-registres-fr) (inline qui rend l'expression) |
| compteur et constante hissée permutés dans une seconde boucle | [P8.79](#p879-deux-boucles-successives--un-second-compteur-et-la-place-des-déclarations-de-pointeurs) (compteur `j` distinct) |
| `mov.w @…,r5 ; extu.w r5,r5 ; mov.l @g,r1 ; extu.w r5,r0 ; cmp/eq r0,r1` puis `jsr` avec r5 | [P2.49](#p249-paramètre-unsigned-short-de-lappelée--largument-étendu-une-fois-la-comparaison-une-seconde) (paramètre `unsigned short` de l'appelée) |
| `cmp/eq #-1,r0` puis `mov #-1,r12` pour la boucle suivante (constante non partagée) | [P5.18](#p518-deux--1-voisins--une-même-écriture-partage-le-registre) (seconde écriture `(long)0xFFFFFFFF`) |
| `ftrc ; sts fpul,rX ; mov.l rX,@(r0,rY)` : this (relu de la pile) et valeur permutés | [P6.16](#p616-conversion-flottant--entier-rangée-dans-un-champ--la-locale-entière-fixe-les-registres) (locale `long`) |
| `fadd ; fmov fr1,@r1 ; fmov @r0,fr0 ; fcmp/gt` sans relecture du champ | [P6.17](#p617-if-f--k--c--la-valeur-calculée-comparée-sans-relecture) (`if ((f += k) >= c)`) |
| `jsr f ; nop ; bra L ; nop ; bra fin ; nop ; L:` (branche morte après un appel) | [P7.39](#p739-return-dans-la-branche-else--bra--nop-morts) (`if (x) f(); else return;`) |
| prédicat inline : `bt L0 ; … bt L0 ; bra fin ; mov #1,r0 ; L0: mov #0,r0` | [P7.40](#p740-prédicat-inline-à-deux-bornes--if-a--b-return-1-return-0) |
| registres conservés tournés entre deux branches symétriques (`if/else` aux mêmes boucles) | [P8.80](#p880-deux-branches-symétriques--déclarer-dabord-les-variables-de-la-seconde) |
| temporaires (r1/r3/r4/r5) d'invariants hissés avant une boucle permutés | [P8.81](#p881-invariants-de-boucle--lordre-des-affectations-fixe-les-temporaires) (ordre des affectations) |
| sauvegarde de drapeaux globaux : la globale modifiée écrite en dernier | [P8.82](#p882-sauvegarde-et-modification-dune-globale--copie-locale-écriture-en-dernier) |
| `PTR_DAT_T[i * 2]` et `*(int *)(&DAT_T+4 + i * 8)` dans la même fonction | [P8.83](#p883-table-pointeur-nombre-indexée--ptr_dat_-sur-le-pointeur-dat_-sur-le-nombre) (table `{liste, nombre}`) |
| `DAT_x._0_4_` et `DAT_x._4_4_` écrits par deux fonctions sans rapport | [P8.84](#p884-deux-globales-voisines-lues-comme-une-seule-de-8-octets--dat_x_4_4_) (deux statiques voisines) |
| `&DAT_B`, `&DAT_B+0x20`, `&DAT_B+0x40`… passés à la même fonction (un littéral B puis `add #k,r4`) | [P8.97](#p897-éléments-dun-tableau-à-indice-constant--un-dat_-par-élément) (tableau de structures à indice constant) |
| `def` lu par un `switch (*d)` qui avance `d` d'une taille par type | [P8.98](#p898-définition-de-longueur-variable-lue-par-un-switch--borne-calculée-sur-les-tailles-par-type) (borne d'une définition variable) |
| `fmov …,fr4` chargé entre deux arguments entiers d'un appel | [P2.51](#p251-place-du-flottant-dans-le-prototype--ordre-de-chargement-des-arguments) (place du flottant dans le prototype) |
| `tst r0,r0 ; bt L ; bra fin ; nop ; L:` parmi des retours anticipés | [P7.42](#p742-garde-switch-x--case-0-break-default-return---tst--bt-l--bra-fin--nop) (`switch` garde) |
| `fcmp/gt ; bt L1 ; bra M ; fldi0` puis `fcmp/gt ; bt L2 ; bra M ; fldi1` | [P7.43](#p743-rampe-flottante-bornée--tests-négatifs-if-d--a--else-if-b--d-) (rampe bornée) |
| `subc r14,r14 ; add #1,r14 ; mov r14,r0` en fin de chaîne de `return k;` | [P7.44](#p744-dernier-retour-booléen-après-des-return-k--passer-par-une-locale) (locale booléenne) |
| base d'un tableau local hissée (`mov r15,rN ; add #k,rN`) après les constantes de la boucle | [P8.85](#p885-tableau-dune-structure-locale-initialisé-par-son-constructeur-inline--base-hissée) (constructeur inline) |
| registres d'adresse (r1/r3/r4/r5) permutés pour trois globales écrites après un appel | [P8.86](#p886-pointeur-taille-et-curseur-globaux-après-un-appel--lordre-des-affectations-fixe-les-registres) (ordre des affectations) |
| `add #4,rN ; mov.l r0,@(36,rN)` (base secondaire +4, champ +0x24) sur un pointeur de classe dérivée | [P4.38](#p438-champ-dune-base-secondaire-écrit-par-un-accesseur-inline-hérité--add-k-puis-déplacement) (accesseur inline hérité) |
| ajusteur `add #-4,r4 ; jmp f` absent de l'objet mwshc | [P4.39](#p439-ajusteur-_k_methode--émis-avec-la-vtable-par-la-fonction-clé) (définir la fonction clé) |
| `mov rN,r4` juste avant l'appel d'une fonction qui ne lit pas r4 | [P2.52](#p252-r4-écrit-pour-une-appelée-qui-ne-le-lit-pas--méthode-à-this-inutilisé) (méthode à `this` inutilisé) |
| adresse d'un tableau global chargée une fois et gardée (r13) pour deux appels | [P8.87](#p887-adresse-dune-globale-gardée-entre-deux-appels--affectation-dans-largument) (`f(a, w = tab); g(w)`) |
| constante 0 et adresse d'une globale échangées entre r13 et r14 avant un `new` | [P8.88](#p888-affectation-en-chaîne-de-deux-pointeurs--renumérotation-des-registres-sauvegardés) (`a = b = 0`) |
| `bra fin ; nop` inatteignable juste après un `bra` de fin de branche | [P7.45](#p745-if-x--else-return--bra-mort-après-la-branche) (`else return;`) |
| `cmp/hi rK,rS ; bt saut` sur une somme non signée bornée | [P5.19](#p519-borne-non-signée-ab--k--cmphi--bt) (`!(a + b > K)`) |
| registres de l'indice et du pointeur d'une boucle de remplissage permutés | [P8.89](#p889-boucle-indice--pointeur--déclaration-et-incrément-i-p) (déclarations, `i++, p++`) |
| destructeur d'un objet local déplié à chaque `return` (deux tests de champs puis appels), constructeur appelé | [P4.40](#p440-objet-local-à-destructeur--corps-déplié-à-chaque-sortie) (objet C++ local) |
| `mov #-1,r1 ; add r1,rH ; cmp/gt r1,rH` (le -1 en registre sert deux fois) | [P5.20](#p520--1--hi--la-constante-à-gauche-garde--1-en-registre) (`-1 < hi`) |
| `cmp/gt rX,rK ; bf ; bra ; nop ; mov rK,rX` avec la borne hissée avant la boucle | [P5.21](#p521-plafond-x--x--k--x--k--borne-en-registre) (ternaire, pas `if (x > K-1)`) |
| `add #-65,r0 ; cmp/eq #1,r0` sur un caractère | [P5.22](#p522-ca--1--add-65--cmpeq-1) (`c - 'A' == 1`) |
| `bt corps ; …` puis `bra suite` en tête de boucle `cmp/eq #3` (test en haut) | [P7.46](#p746-attente-en-tête--for--if-f--k-break-g-) (`for (;;) { if (...) break; ... }`) |
| `cmp/eq #14 ; bt X ; cmp/eq #17 ; bt X ; bra autre` | [P7.47](#p747-case-a-case-b--deux-bt-puis-bra-contre--bt-puis-bf) (`switch` à deux `case`) |
| `a - b` recalculé dans la branche `else` d'un ternaire, comparaison partagée | [P8.91](#p891-expression-répétée-dans-un-ternaire-inline--cse-partielle) (expression écrite deux fois) |
| identifiant `short` additionné sans `exts.w`, étendu seulement à l'écriture dans un `long` | [P8.92](#p892-locale-short-dans-une-chaîne-dadditions--extension-paresseuse) (locale `short`) |
| registres tournés entre compteurs de boucles imbriquées et curseur | [P8.93](#p893-boucles-imbriquées-variable-externe-distincte-incréments-dans-len-tête) (variable externe distincte, `j++, src++`) |
| `exts.w` au chargement (local `long`) ou à l'usage (local `short`) d'une table de `short` | [P8.94](#p894-short-lu-dune-table--le-type-de-la-locale-place-lexts.w) |
| copie de structure octet par octet (`mov.b @r3+`) au lieu de `mov.l` | [P8.95](#p895-copie-de-structure--lalignement-des-membres-fixe-la-largeur) (membres `long`) |
| indice d'un tableau global dans r4 et table dans r5 (registres echanges) | [P8.99](#p899-indice-relu-dans-lindice-du-tableau--lindice-prend-le-registre-dargument) |
| constructeur d'un objet local appele apres les retours anticipes | [P8.100](#p8100-objet-local-a-constructeur-inline--declare-au-point-dusage-il-passe-en-tete-de-pile) |
| table de `switch` avec une derniere entree vers la sortie | [P7.48](#p748-table-de-switch-qui-couvre-une-valeur-sans-code--case-n-break-explicite) |
| `extu.b ; tst r0,r0 ; bt L ; cmp/eq #1,r0 ; bt L ; bra fin` (octet non signe : pas de `cmp/hs` de plage) | [P7.49](#p749-switch-case-0-case-1--sur-un-octet-non-signe--pas-de-test-de-plage) |
| `add #k,r4 ; add rI,r4 ; add #k2,r4` non replies | [P8.101](#p8101-pointeur-delement-puis---ladresse-de-base-est-calculee-avant-lindice) |
| quatre `mul.l` du même indice relu (`mov.l @r14,r0`) pour les champs d'une table, décalages hissés | [P8.102](#p8102-macro-de-dessin-contre-fonction-inline--lindice-de-table-est-réévalué-à-chaque-usage) (macro, pas inline) |
| lectures d'une globale hissées et rangées sur la pile dans une boucle sur un tableau global | [P8.103](#p8103-pointeur-parcouru-s-contre-gtabi--les-lectures-dune-autre-globale-restent-dans-la-boucle) (pointeur `s++`) |
| `add #16,rC` dans le délai du premier `jsr` d'un bloc qui copie `c + 1` | [P8.104](#p8104-fa-c-n-vers-une-inline--add-16c-dans-le-délai-du-premier-appel) (`++c` en argument) |
| deux moitiés d'une fonction aux registres différents ; `exts.w r0,r1` et `add r0` du même champ | [P8.105](#p8105-deux-moitiés-dune-fonction--blocs---ou-inline-à-locales-propres-ordre-des-déclarations) |
| copies de `Vec3` d'un argument structure au prologue et à chaque tour | [P8.106](#p8106-structure-passée-par-valeur--le-membre-vec3-est-recopié-par-lappelée) |
| appel : couleur (r7) calculée avant ou après les `mova` des flottants fr4/fr5 | [P8.107](#p8107-place-des-paramètres-flottants-dans-la-liste--ordre-dévaluation-des-arguments) (place des `float` dans la signature) |
| deux boucles d'une même fonction : indice et constante échangés (r11/r12, r12/r13) | [P8.108](#p8108-for-long-i---portée-de-boucle-contre-long-i-en-tête--autres-registres) (`for (long i …)`) |
| `tst #1,r0 ; movt r0 ; tst r0,r0 ; bt` dans une condition `\|\|` | [P8.109](#p8109-booléen-matérialisé-par-movt--inline-qui-rend-flags--1) (inline `return !(f & 1);`) |
| copie de structure par une locale de pile (`add #-20,r15`, deux boucles `dt` de 2 mots + 1) | [P8.110](#p8110-copie-de-structure-par-une-temporaire--inline-qui-rend-la-structure-par-valeur) (inline qui rend par valeur) |
| `tst ; bt L1 ; bra L2 ; mov #0,r0` puis pool, l'appel en L1 après le pool | [P8.111](#p8111-c--0--f--la-branche-nulle-dabord-lappel-après-le-pool) (`c ? 0 : f()`) |
| `mov #0,r0 ; mov.l r0,@(36,r14) ; bra fin ; nop` (délai vide) après un appel conditionnel, alors qu'un `return` voisin remplit le délai | [P8.112](#p8112-ifelse-puis-un-seul-return--bra-fin--nop) (`if {…} else {…} return;`) |
| fonction définie plus haut recopiée dans l'appelant alors que l'image garde un `jsr` | [P8.113](#p8113-pragma-auto_inline-off-autour-de-la-définition-de-lappelée) (`#pragma auto_inline off` autour de l'appelée) |
| `mov.b @r0,r3 ; mov.l lit(FFFFFF7F),r1 ; extu.b r3,r3 ; and r1,r3` au lieu de `and #127,r0` | [P8.114](#p8114-octet--0x80-contre--0x7f) (`b &= ~0x80`) |
| `cmp/eq #4 ; bt ; cmp/eq #5 ; bt ; cmp/eq #6 ; bt ; bra fin ; nop` sur un `char` (pas de `add #-5 ; extu.b ; cmp/hs`) | [P8.115](#p8115-switch-interne-contre---sur-des-égalités-consécutives) (`switch` interne) |
| `jsr njCos ; fmul fr0,fr15 ; jsr njSin ; fadd fr0,fr15` puis écritures après le second appel (fr12 sauvegardé en plus) | [P8.116](#p8116-inline-à-deux-arguments-flottants--le-dernier-argument-est-évalué-dabord) (inline, arguments de droite à gauche) |
| `tst r0,r0 ; bf L0 ; bra fin ; mov #1,r0 ; L0: mov #0,r0` après un appel | [P8.117](#p8117-if-f--0-return-1-return-0--tst--bf-l0--bra-fin--mov-1r0--l0-mov-0r0) (`if (f() == 0) return 1; return 0;`) |
| `mov.b @r0,r1 ; extu.b r1,r1 ; extu.b r1,r0 ; tst` puis `extu.b r1,r1 ; shll2 r1` (index d'une table) | [P8.118](#p8118-octet-global-relu-dans-une-locale-unsigned-char--double-extub-puis-index) (`unsigned char m = g;`) |
| `exts.w` d'un paramètre `short` refait à chaque usage, sans registre conservé de plus | [P8.119](#p8119-paramètre-short-étendu-à-chaque-usage--pragma-opt_common_subs-off) (`#pragma opt_common_subs off`) |
| `jsr` vers un accesseur inline dans une fonction dépliée | [P8.120](#p8120-accesseur-inline-dans-une-fonction-elle-même-dépliée--appel-hors-ligne) (champs réels) |
| `mov r10,r11 ; add #48,r11` hissé avant une boucle au lieu de `mov.l @(48,r11)` relu | [P8.121](#p8121-champ-atteint-par-char-this--k--adresse-hissée-hors-de-la-boucle) (`((T ***)this)[12]`) |
| `mov.l lit,rN ; add #k,rN` vers une chaîne (base + k de la réserve) | [P8.122](#p8122-add-kr0-sur-ladresse-dune-chaîne--la-réserve-de-chaînes-du-fichier-fixe-k) (ordre des littéraux, autre fichier) |
| `mov #k,r0 ; rts ; nop` au cas par défaut d'un `switch` à retours | [P8.123](#p8123-mov-kr0--rts--nop-en-fin-de-switch--variable-de-résultat) (variable `r`) |
| `mov #12,r13 ; sub r0,r13` juste après un appel puis `add r13,r1` après le second (somme de deux appels) | [P8.124](#p8124-somme-de-deux-résultats-dappels--une-locale-par-appel) (`long n = …; long k = …;`) |
| lectures de deux arguments (ou calcul du 3e/4e) dans l'ordre inverse de l'image | [P8.125](#p8125-arguments-évalués-de-droite-à-gauche--ordre-des-lectures) (ordre des paramètres, `f >>= 1`) |
| second test de boucle (`cmp/ge ; bt sortie`) en tête du corps, `cmp/gt` du compteur en bas | [P8.126](#p8126-boucle-à-deux-bornes--break-en-tête-du-corps) (`if (i >= n) break;`) |
| `mov #-48,rN` hissé et `add rN,rM` au lieu de `add #-48,rM` dans une boucle | [P8.127](#p8127-a--unsigned-charx-a---k--la-constante-reste-immédiate-dans-une-boucle) (`a -= k;` séparé) |
| `add #56,r0 ; mov.b @(3,r0)` au lieu de `add #59,r0 ; mov.b @r0` (octet d'un mot) | [P8.128](#p8128-octet-dune-couleur--champ-propre-plutôt-quindice-dans-le-mot) (champ `unsigned char`) |
| `mov rE,rB ; add #k,rB` gardé pour deux tableaux d'une même sous-structure | [P8.129](#p8129-sous-structure-prise-par-adresse--base-e--k-gardée-dans-un-registre) (`T *d = &e->data;`) |
| `add #35,r3 ; shll2 r3` (indice calculé) au lieu de `mov.l lit(140)` ajouté à la base | [P8.130](#p8130-indice-tk-converti--long--k--4-calculé-avant-le-décalage) (`t[(long)(v + k)]`) |
| table de sauts 0..n dont les premières entrées visent la sortie, au lieu d'une suite de `cmp/eq` | [P8.131](#p8131-case-0-case-1-break--table-de-sauts-qui-commence-à-0) (`case 0: case 1: break;`) |
| tests en tête puis blocs « sortie B », « sortie A », corps (le corps en dernier) | [P8.132](#p8132-sorties-anticipées-imbriquées--deux-blocs-de-sortie-avant-le-corps) (`return` dans les deux branches) |
| `add r1,r13 ; add #48,r13` (deux décalages non fusionnés) avant un test de nullité | [P8.133](#p8133-accesseur-inline-rendant-membre--décalages-non-fusionnés) (accesseur `&m`) |
| `mov.w` passé sans `exts.w`/`extu.w`, ou `extu.w` ajouté à l'appel | [P8.134](#p8134-type-du-paramètre-et-extension-à-lappel--short-unsigned-long) (`short`, `unsigned long`) |
| `fmov @a,fr2 ; fmov @b,fr1 ; fsub fr1,fr2 ; fmul ; fadd fr1,fr2` (la cible lue en second) ou produit calculé avant la lecture de la cible | [P8.135](#p8135-x--y--k--contre-x--y--k--x--ordre-des-lectures-flottantes) (`x += …`) |
| `mov #0,r6` avant un `jsr` virtuel, r6 aussi rangé dans une structure copiée sur la pile | [P8.136](#p8136-argument-long-avant-une-structure-par-valeur--le-registre-de-largument-sert-au-champ) (`f(this, 0, s)`) |
| `this + k` gardé dans r8..r14 dès le prologue d'un gestionnaire d'état, accès `@rN` | [P8.137](#p8137-pointeurs-locaux-sur-des-champs-dans-un-gestionnaire-détat--ordre-des-déclarations-et-registres) (pointeurs locaux) |
| écritures de trois champs d'un objet pointé sans relire le pointeur | [P8.138](#p8138-méthode-inline-qui-écrit-trois-champs--un-seul-chargement-du-pointeur) (méthode inline) |
| `add r13,r0 ; cmp/pl r0` après deux appels (somme dans r0) | [P8.139](#p8139-somme-rendue-par-une-fonction-inline--add-r13r0--cmppl-r0) (inline) |
| `bf L ; bra store ; nop` puis bornes flottantes | [P8.140](#p8140-fonction-inline-à-retour-anticipé--bf-l--bra-store--nop) (inline à retour anticipé) |
| après `__construct_array`, le littéral du nom chargé avant l'écriture d'un compteur à zéro | [P8.141](#p8141-compteur-initialisé-par-le-constructeur-inline-dun-sous-objet) (sous-objet à constructeur inline) |
| `fldi0` (ou une constante) d'une écriture suivante remonté avant l'écriture d'un champ flottant calculé | [P8.142](#p8142-valeur-rendue-par-une-fonction-inline--barrière-dordonnancement) (valeur rendue par une fonction inline) |
| élément de tableau dans le registre le plus bas après des constantes gardées ; indices de boucles successives dans des registres différents | [P8.143](#p8143-élément-de-tableau-relu-par-son-indice-et-un-indice-par-boucle) (`t[i]` répété, un indice par boucle) |
| `mov #-1,r12 ; add r12,r3` ou `mov.l lit(0xFFFFFFFE) ; add` au lieu de `add #imm` | [P8.144](#p8144-arguments-constants-dune-fonction-inline--constante-en-registre-ou-en-littéral) (arguments constants d'une inline) |
| `tst r1,r1 ; bf.s L ; mov.l @(r0,r3),r0` (seconde lecture d'un `&&` dans le délai) | [P8.145](#p8145-deux-champs-lus-dans-des-locales-avant---seconde-lecture-dans-le-délai) (locales avant `&&`) |
| argument d'un appel virtuel lu avant l'écriture d'un champ qui précède l'appel | [P8.146](#p8146-fonction-inline-à-arguments--arguments-lus-avant-les-écritures-du-corps) (inline à arguments) |
| `add #4,r0 ; mov.b @(1,r0),r0` juste après un appel, avant l'appel suivant (arguments de droite à gauche) | [P8.147](#p8147-accesseur-inline-à-pointeur-local--add-kr0--movb-dr0-lu-avant-lappel-suivant) (accesseur inline à pointeur local) |
| `fldi0 ; fcmp/gt ; bf.s L ; bra J ; nop` puis bornage à 255 | [P8.148](#p8148-bornage-par-ternaire-imbriqué--fldi0-avant-le-test-bfs-puis-bra-de-jonction) (ternaire imbriqué) |
| `tst ; bt L ; add #-1,r3 ; bra fin ; mov.w r3,@(r0,r14)` | [P8.149](#p8149-if-t-t---else---décrément-dans-le-délai-du-bra-bloc-long-après-bt) (`if (t) t--; else`) |
| `jsr rand ; mov r0,r1 ; mov.w @(r0,r14),r3 ; lds r1,fpul` (champ lu avant le calcul) | [P8.150](#p8150-long-r--rand-avant-champ--fr--le-champ-relu-juste-après-lappel) (`long r = rand();`) |
| `mov #k,r2 ; add r15,r2 ; fmov @r2,frN` qui relit un champ de pile juste écrit (`q.y`) puis le réécrit | [P8.151](#p8151-champ-local-écrit-puis-transformé-en-place--relecture-par-add-r15r2) (`q.y = a; q.y = (q.y - c) * s + c;`) |
| `fldi1 frN ; fmul frN,…` conservé (multiplication par 1 non repliée) | [P8.152](#p8152-x--10f-non-replié-quand-10-vient-dune-variable) (`float width = 1.0f;`) |
| registres entiers d'indices de boucles permutés (r9/r10, r12/r13) à code égal | [P8.153](#p8153-variable-dindice-propre-à-chaque-boucle--permutation-des-registres) (`for (long j = …)`) |
| registres flottants d'un `switch` à trois cas permutés (inv/b1/b2) | [P8.154](#p8154-ordre-de-déclaration-des-locales-flottantes-dun-cas--b1-b2-puis-inv) (ordre `b1, b2, inv`) |
| corps identique en ligne dans deux constructeurs, registres inversés avec une inline membre | [P8.155](#p8155-corps-dupliqué-dans-deux-constructeurs--code-écrit-en-place-pas-dinline-membre) (code écrit en place) |
| `mov r3,r0 ; and #15,r0 ; xor r0,r14 ; tst r14,r14` | [P8.156](#p8156-test-de-changement-de-bits-par-xor) (`if (old ^ (flags & 0xF))`) |
| champ u16 comparé à 0xFFFF : `extu.w r0,r0` sur le littéral dans mwshc, absent de l'image | [P8.157](#p8157-champ-u16-comparé-à-0xffff--long-champ-évite-lextension-du-littéral) (`(long)id == 0xFFFF`) |
| `this` relu de la pile avant un `jsr rand` et réutilisé après (registre sauvegardé), au lieu d'une relecture | [P8.158](#p8158-sous-expression-répétée-dans-une-seule-affectation--this-gardé-à-travers-lappel) (`a * 0.5f * r + a * 0.5f`) |
| somme flottante rangée par `mov #k,r2 ; add r15,r2` après le chargement de l'opérande suivant | [P8.159](#p8159-somme-répétée-plutôt-que-locale-finale--ordre-des-écritures-dun-tableau-local) (`ly + 20.0f` deux fois) |
| constructeur : `tst r0,r0 ; bf L ; bra fin ; mov.l @r15,r0` deux fois (pointeur, puis pointeur + k) | [P8.160](#p8160-constructeur--deux-sorties-anticipées-sur-un-pointeur-et-un-membre-adressé) (`if (p == 0) return; v = &p->m; if (v == 0) return;`) |
| `x--; if (x <= 0)` relit le champ ; `cmp/pl r1 ; bt.s ; mov.l r1,@(r0,r9)` sans relecture | [P8.161](#p8161-pré-décrément-dans-la-condition--valeur-gardée-en-registre) (`if (--x <= 0)`) |
| `fmov @r0,fr4 ; jsr @r4 ; nop` (délai vide, adresse de l'appelée en r4) | [P8.162](#p8162-jsr-r4-avec-nop-après-le-chargement-de-fr4--délai-non-rempli) (observé, non reproduit) |
| boucle de copie : source en r0, destinations r1/r3 (pointeur neuf) | [P8.163](#p8163-boucle-de-copie--pointeur-de-parcours-neuf-pas-celui-des-boucles-de-comptage) |
| copie finale puis `bra` épilogue au milieu d'une boucle infinie | [P8.164](#p8164-for--à-sortie-par-return--copie-finale-placée-dans-la-boucle) (`return` dans la boucle) |
| meseta chargée avant le prix dans `prix > meseta` | [P8.165](#p8165-comparaison-à-un-champ-lu-par-un-accesseur-inline--lopérande-de-laccesseur-est-évalué-dabord) (accesseur inline) |
| copies du prologue / arguments : flottants avant l'entier | [P8.166](#p8166-ordre-des-paramètres--copies-du-prologue-et-préparation-des-arguments) (ordre des paramètres) |
| agrégats locaux sur la pile en ordre inverse | [P8.167](#p8167-agrégats-locaux--le-scalaire-dabord-puis-les-agrégats-dans-lordre-inverse-de-déclaration) |
| adresse du modèle en registre haut, `this` relu en r4, avant `@(56,rN)` / `@(60,rN)` d'une entrée | [P8.168](#p8168-objet-et-textures-dune-entrée-de-modèle--accesseurs-inline-adresse-du-modèle-dans-un-registre-haut) (accesseurs `object(k)` / `texlist(k)`) |
| cible `list[k]` chargée dans un registre sauvé avant l'appel qui donne la valeur | [P8.169](#p8169-cible-dune-affectation-lue-avant-lappel-qui-fournit-la-valeur--pointeur-local) (`t = PL[k]; t->value = f();`) |
| table de sauts 0..15 dont la plupart des entrées vont à la fin | [P8.170](#p8170-table-de-sauts-015-pour-quelques-cas--cas-vides-aux-bornes) (cas vides aux bornes) |
| `extu.w r0,r0 ; extu.w r0,r0` d'un u16 global relu à chaque champ | [P8.171](#p8171-compteur-u16-lu-par-un-accesseur-inline--double-extuw-et-global-relu) (accesseur inline) |
| `mov.w r0,@(4,r13) ; bra fin ; nop` (délai non rempli) | [P8.172](#p8172-if-pret----m_flags--1--return--délai-du-bra-non-rempli) |
| `fldi1 fr6 ; … jsr ; mov #2,r5` : l'entier dans le délai de l'appel d'un constructeur | [P8.173](#p8173-constructeur-appelé-par-new--les-appelants-déclarent-les-flottants-dabord) (ordre de déclaration, cas de P8.166) |
| `bf corps ; rts ; nop` juste après un test, au lieu d'un `bt` vers le `rts` final | [P8.174](#p8174-affectation-morte-dans-le-bloc-dun-return--rts-sur-place) (affectation morte) |
| pointeur d'un appel gardé dans r0 jusqu'au `rts`, champs adressés par des copies | [P8.175](#p8175-pointeur-rendu-par-une-fonction--void---r0-intact-jusquau-rts) (la fonction rend le pointeur ; `r3ide`) |
| `mov.l @(48,r12),r4 ; … mov.l @(24,r4),r4` : la partie chargée avant le texte d'un appel | [P8.190](#p8190-partie-affectée-dans-largument-t--plk--chargée-avant-les-autres-arguments) (`f(t = PL[k], …)`) |
| `add #8,rN ; shll2 rN ; … mov.l @(r0,r1)` au lieu de la base + 32 | [P8.191](#p8191-indice-modifié-en-place-dans-lindexation--i--k--4-non-replié) (`tab[i += 8]`) |
| appel mixte : adresse du flottant en r1, modèle gardé en r4, appelée chargée tard | [P8.205](#p8205-appel-à-trois-arguments-mixtes--lordre-de-déclaration-du-prototype-fixe-les-registres) (`f(void *o, float t, M *m)`) |
| `short` lu dans r5 avant l'empilement des arguments de pile | [P8.220](#p8220-champ-court-lu-par-un-accesseur-inline-dans-une-locale--lecture-avancée-avant-les-arguments-de-pile) (accesseur inline + locale) |
| P8.168 sans effet : registres du modèle encore échangés | [P8.221](#p8221-p8168-dépend-du-plug-in--accesseurs-inline-de-lentrée-de-modèle-et-r3ide) (accesseurs + `r3ide`) |
| `(tampon + K) + d * taille`, `d * taille` commun à deux blocs | [P8.222](#p8222-copies-par-blocs-tampon--k--d--taille--fonction-inline-de-copie) (fonction inline de copie) |
| table des textes en r6, décalage en r4, avant `draw_text_at_depth` | [P8.223](#p8223-table-des-textes-en-r6-avant-lappel-à-cinq-arguments--prototype-x-y-texte-couleur-z) (prototype, cas de P8.166) |
| constante du dernier argument flottant chargée en tête, avant `fldi0` | [P8.235](#p8235-setter-inline-à-trois-flottants--la-constante-du-dernier-argument-chargée-en-premier) (setter inline) |
| `fsub` sur le registre d'un champ lu, fr2/fr3 échangés sinon | [P8.236](#p8236-locale-flottante-lue-puis-diminuée-sur-place--le-résultat-garde-le-registre-de-la-lecture) (locale diminuée sur place) |
| champ lu dans un registre conservé avant le `jsr` auquel il est comparé | [P8.237](#p8237-champ-comparé-au-résultat-dun-appel--lu-avant-lappel-seulement-par-une-locale) (locale avant le test) |
| `cmp/hi r1,r0 ; bt fin` contre `cmp/hs r0,r1 ; bf fin` ; blocs d'un `if` flottant échangés | [P8.238](#p8238-sens-du-test--if-u--k-et-branche--vraie--placée-en-second) (`!(u < k)`, ordre des blocs) |
| `bf ; bra ; mov #1 ; mov #0` attendu, `movt` obtenu | [P8.239](#p8239-suite-de-return-1-puis-return-0--movt-pour-le-dernier-test-une-variable-unique-lévite) (variable de retour unique) |
| conversion `(unsigned long)` d'un flottant sur une copie (fr3), l'original en fr15 | [P8.240](#p8240-conversion-unsigned-long-dun-champ-flottant-relu-plus-loin--écrire-le-champ-pas-une-locale) (champ, pas locale) |
| sous-objet `p + k` (k > 0) testé après `p` ; registres permutés avec `&p->membre` | [P8.250](#p8250-base-secondaire-convertie-par-référence--allocation-des-registres) (base secondaire) |
| tri par échanges : compteurs en r1/r3, `i * taille` en r7 ; callee-saved avec des `if` en ligne | [P8.251](#p8251-comparaisons-dun-tri-en-fonctions-inline-à-retours-multiples) (comparaisons inline) |
| `add #1,rI ; shll2 rI ; mov.l @(r0,rT)` au lieu de `add #4,rT` pour `t[c + 1]` | [P8.252](#p8252-indice-c--1--locale-incrémentée-contre-décalage-replié-dans-la-base) |
| trois appels sommés, le dernier écrit appelé en premier | [P8.253](#p8253-somme-de-trois-appels--lopérande-droit-évalué-dabord) |
| constructeur : `bra fin ; mov.l @r15,r0` après une branche qui se termine | [P8.254](#p8254-constructeur-à-retour-anticipé--relecture-de-this-dans-le-délai) (`return;`) |
| `tst ; bf L ; rts ; mov #0,r0` puis `subc r1,r1 ; add #1,r1` (prédicat sur globale pointeur) | [P8.255](#p8255-prédicat-sur-un-pointeur-global--0--else-et-ternaire-10) |
| `mov.w @rN,r5` passé tel quel, ou `exts.w` redondant après `mov.w` avant l'appel | [P8.256](#p8256-argument-short--le-type-du-paramètre-décide-de-lextsw-chez-lappelant) |
| `shlr2 r0 ; rts ; shlr2 r0` (délai rempli par le dernier décalage) | [P8.257](#p8257-décalage-final-dans-le-délai-du-rts--non-reproduit) (observé) |
| fr14 / fr15 permutés entre deux flottants conservés (profondeur et abscisse, longueur et inverse) | [P8.265](#p8265-flottants-conservés--lordre-des-affectations-et-des-déclarations-fixe-fr13fr15) (ordre des affectations) |
| `fmov lit,fr4` avant `mov r15,r4 ; mov #-1,r5`, `fsub` dans le délai du `jsr` | [P8.266](#p8266-argument-flottant-calculé-dans-une-variable-avant-lappel) (variable avant l'appel) |
| `mov r1,r0 ; add #8,r0 ; mov.b @(1,r0),r0` puis `mov.b @(8,r1),r0` (même entrée) | [P8.267](#p8267-accesseurs-inline-de-ligne-et-de-champ--adresse-de-lentrée-gardée-à-part) (accesseurs inline) |
| `fmov fr2,fr0 ; fmul fr7,fr0 ; fmul fr3,fr2` (facteur copié) au lieu de `fmul fr2,fr7` | [P8.268](#p8268-facteur-commun-nommé-t--k-contre-t--k--d) (`t *= k`) |
| `cmp/eq #N ; bt L ; bra L ; nop` (même cible) après les autres cas | [P8.269](#p8269-case-n-default-partagés--bra-vers-le-dernier-cas) (`case N: default:`) |
| `extu.w r0,r1 ; mov.l lit,r0 ; cmp/gt r1,r0` (comparaison signée d'un écart masqué) | [P8.270](#p8270-a---b--0xffff-contre-unsigned-shorta---b--comparaison-signée-ou-non) |
| drapeau `mov #0,rN … mov #1,rN ; tst rN` contre `bra ; mov #1,r0` / `mov #0,r0 ; tst r0` dans un inline | [P8.271](#p8271-inline-booléen--return-a--b-contre-if-a--b-return-1-return-0) |
| paramètre pointeur avancé (`mov.l r1,@r5 ; add #4,r5`), copie en r3 relue au retour | [P8.272](#p8272-paramètre-pointeur-utilisé-comme-curseur-copie-gardée-pour-le-retour) |
| `cmp/gt r7,r13 ; bf sortie` (borne en r13) au lieu de `cmp/ge r13,r7 ; bt` | [P8.273](#p8273-n--k-contre-n--k--forme-niée-de-la-borne-de-boucle) (`!(++n < K)`) |
| fonctions inline booléennes sur trois ou quatre niveaux appelées au lieu d'être déroulées | [P8.274](#p8274-inline-booléens-imbriqués--pragma-inline_depth4) (`#pragma inline_depth(4)`) |
| `add #k,rI ; shll2 rI` par un accesseur inline à indice non signé | [P8.280](#p8280-indice-non-signé-dun-accesseur-inline--i--k--4-non-replié-prouvé) (`get_text(g, i + k)`, `unsigned long id`) |
| `mov r14,r4` avant `jsr` d'une fonction qui ne lit pas r4 | [P8.281](#p8281-aides-non-virtuelles-qui-ignorent-this--mov-rthisr4-avant-chaque-jsr) (méthode non virtuelle) |
| `bt.s fin ; mov #0,rN` puis `mov #1,rN` (drapeau) après un appel | [P8.282](#p8282-drapeau-initialisé-entre-lappel-et-le-test--mov-0-dans-le-délai-du-bts) (`long f = 0;` après l'appel) |
| adresse `&champ` gardée dans r12 à travers un appel imbriqué | [P8.283](#p8283-appel-imbriqué-dans-un-argument--ladresse-du-champ-est-gardée-à-travers-lappel) (résultat dans une locale) |
| `subc rN,rN ; add #1,rN` par test de drapeau, r8..r14 | [P8.284](#p8284-tests-de-drapeaux-par-accesseur-inline--un-subc-et-un-registre-sauvegardé-par-test) (`(f & m) ? 1 : 0` inline) |
| `add r0,r4 ; add #4,r4` sur le pointeur rendu par un appel, destination `mov r14,r1 ; add #52,r1` directe (copie de liste) | [P8.295](#p8295-copie-de-liste-par-une-inline-à-destination-éclatée--source-dans-le-registre-de-lappel) (inline `(compte, tableau, source)`) |
| deux `fmov` vers le même emplacement de pile, le premier jamais relu | [P8.296](#p8296-écriture-morte-gardée--le-même-champ-dune-locale-affecté-deux-fois) (champ affecté deux fois) |
| éléments voisins d'une table lus chacun par son propre `mov.l lit` (pas de base + déplacement) | [P8.297](#p8297-un-littéral-par-élément--globales-distinctes-et-non-un-tableau) (globales distinctes) |
| pointeur d'objet en r10 sous les constantes hissées (r13..r11), chargé dans le registre de la racine | [P8.298](#p8298-racine-puis-enfant-dans-la-même-variable--o--root-o--o-child) (`o = root; o = o->child;`) |
| constante 0 ou adresse d'un champ calculée tard (après `lds r0,fpul`) au lieu d'être hissée | [P8.299](#p8299-temporaire-de-bloc--le-calcul-reste-à-sa-place) (temporaire de bloc) |
| `mov.l r6,@r1 ; mov #1,r0 ; mov.l r0,@r1` (0 puis 1 écrits de suite dans la même globale) | [P8.300](#p8300-drapeau-volatile-autour-dun-appel--les-écritures-successives-restent) (`volatile`) |
| `tst r0,r0 ; bt L ; bra M ; nop ; L: (cas nul) ; M: (autre cas)` sans `return` | [P8.301](#p8301-switch-case-0--default--cas-nul-placé-avant-sur-un-test-à-zéro) (`switch` case 0 / default) |
| `exts.w r0,r0 ; tst r0,r0` sur le résultat inline (et non `exts.w r0,r1`) | [P8.302](#p8302-résultat-short-dune-méthode-inline-rangé-dans-un-long) (`long st = f();`) |
| méthode inline appelée (`jsr`) depuis un constructeur parent déplié dans le constructeur fille | [P8.303](#p8303-méthode-inline-dans-un-constructeur-parent-déplié--profondeur-dinline) (corps écrit à la main) |
| `add r13,r6 ; add #72,r6 ; exts.w r14,r0 ; mov.b r4,@(r0,r6)` (base de sous-structure puis champ) | [P8.310](#p8310-méthode-inline-dune-sous-structure--décalage-non-replié-indice-short) (méthode inline de la sous-structure) |
| `sub r1,r1` puis écriture d'un champ, `mov #1` et appel commun | [P8.311](#p8311-x---x-déplié--sub-rnrn-pour-écrire-zéro) (delta passé à une méthode inline) |
| fabrique qui appelle le constructeur, fille qui le déplie | [P8.312](#p8312-fabrique-qui-appelle-un-constructeur-que-dautres-déplient) (ordre de définition) |
| `--diff` : bloc entier marqué après un pool | [P8.313](#p8313-lecture-de-mw_compare---diff--les-zéros-relogés-décalent-les-lignes) (zéros résumés par objdump) |
| `mov #-1,r0` au lieu de `r7` avant une boucle de recherche | [P8.325](#p8325-place-de-la-déclaration-dun-pointeur-de-table--registre-dune-constante-de-la-boucle) (déclaration après `mid` et `step`) |
| correspondance obtenue seulement avec `#pragma opt_* off` autour d'une fonction | [P8.326](#p8326-pragma-doptimisation-autour-dune-seule-fonction--observé-non-prouvé) (observé, non prouvé) |
| arguments gardés dans r5/r6 (non sauvegardés) à travers un `jsr` vers une fonction de la même unité | [P8.330](#p8330-appelée-static-définie-plus-haut--lappelant-garde-ses-valeurs-dans-r5r6-à-travers-lappel) (appelée `static`) |
| `add #13,rN` vers une seconde chaîne au lieu d'un second mot de pool | [P8.331](#p8331-deux-noms-de-fichier-choisis-par-un-if--deux-mots-de-pool-pas-base--k) (deux tableaux de données, pas deux littéraux) |
| `tst ; bf L ; rts ; mov #-1,r0` attendu, `bt fin` puis `mov #-1` en fin obtenu (retour anticipé d'une feuille) | [P8.332](#p8332-retour-anticipé-dune-feuille--le-tableau-membre-lu-dans-une-locale-garde-le-rts-en-tête) (tableau membre lu dans une locale) |
| `bf.s L` puis `bra fin` ; `L: mov #0,r0 ; bra suite ; mov.l r0,@(d,rT)`, un pool, puis un `bra fin ; nop` mort | [P8.345](#p8345-ifcond-affectation-else-return--saut-par-dessus-le-pool-et-retour-mort) |
| deux `fmov @rX` (champs de `this`) avant les deux `fmov` vers l'objet rendu par un appel | [P8.346](#p8346-mutateur-inline-à-deux-paramètres--les-deux-chargements-avant-les-deux-écritures) |
| `extu.w` puis `cmp/hs` sur un `unsigned short` comparé à une constante, l'image a `cmp/ge` | [P8.347](#p8347-unsigned-short-comparé-à-une-constante--cmphs-sans-transtypage-cmpge-avec-long) (`(long)ch >= 97`) |
| `unsigned char` passé brut à un premier appel, `extu.b ; add #1` pour `s + 1` au second | [P8.360](#p8360-paramètre-unsigned-char-transmis-sans-extension--prototype-à-paramètre-unsigned-char) (prototype à paramètre `unsigned char`) |
| `tst ; subc ; add #1 ; tst ; movt` (négation d'un booléen rendu par une fonction inline) | [P8.361](#p8361-fx--0-contre-fx--le-booléen-inline-garde-sa-valeur) (`f() == 0`, pas `!f()`) |
| aucune fonction de l'unité dépliée dans une autre, sauf une recherche dichotomique recopiée | [P8.362](#p8362-pragma-auto_inline-off-sur-tout-le-fichier--unité-du-lecteur-de-mouvements) (`auto_inline off` en tête + copie `inline`) |
| boucle sur une liste terminée par 0 : `*list` relu dans le corps (`mov.l @r4,r1 ; mov.l @r1,r0`) | [P8.363](#p8363-liste-terminée-par-zéro--t-o--list-dans-le-corps) (`T *o = *list++;`) |
| `switch` en chaîne `cmp/eq #-1 ; tst ; cmp/eq #1` mais corps dans l'ordre 0, 1, -1 | [P8.364](#p8364-switch-sur-un-état-négatif--ordre-des-case-dans-la-source) (cas `-1` écrit en dernier) |
| variante trouvée par `tools/permute.py` seulement avec `#pragma peephole off`, puis sans pragma | [P8.365](#p8365-ordre-des-lectures-de-globales-avant-un-appel--une-variante-à-pragma-qui-guide) (ordre des lectures) |
| tableaux locaux passés à un appel : le premier déclaré à l'adresse la plus haute | [P8.366](#p8366-tableaux-locaux--le-premier-déclaré-en-haut-de-la-pile) (déclarer dans l'ordre inverse) |
| deux boucles sur le même compteur, registres permutés dans la seconde seulement | [P8.367](#p8367-seconde-boucle--compteur-et-total-neufs-dans-un-bloc) (variables neuves dans un bloc) |
| deux nuls dans la réserve de chaînes, le même déplacement dans deux fonctions | [P8.375](#p8375-chaîne-0--deux-octets-nuls-dans-la-réserve-littéraux-identiques-fusionnés) (`"\0"`) |
| `mov.l @r6,r3 ; mov.l r3,@r4 ; mov.l @r6,r0 ; mov.l r0,@r1` (même mot copié deux fois) | [P8.376](#p8376-champ-de-structure-de-4-octets--adresses-dans-des-registres-valeur-relue) (structure de 4 octets) |
| mots nuls écrits à sp+0…+20, adresses passées en ordre inverse | [P8.377](#p8377-locales-sans-initialiseur--la-première-déclarée-en-haut-de-la-pile) |
| deux adresses de globales chargées d'abord, écrites en dernier | [P8.378](#p8378-écritures-de-globales--les-premières-de-la-source-sortent-en-dernier) |
| `bra L ; nop` puis `L: bra fin ; mov #k,r0` avant `mov #0,r0` | [P8.379](#p8379-retour-anticipé-à-deux-sauts-instruction-de-fin-recopiée-dans-chaque-branche) |
| `add #0,rN` dans une somme de volume, globale réécrite avec sa propre valeur | [P8.380](#p8380-mise-à-jour-dépliée--x--0-puis-appel-dune-fonction-antérieure-add-0-résiduel) |
| `tst r0,r0 ; bt L ; bra fin ; nop` sur un seul test | [P8.381](#p8381-switch-à-un-seul-cas--tst--bt-l--bra-fin--nop) (`switch` à un cas) |
| `cmp/gt r0,r7` avec la constante en r7 puis `bt` | [P8.382](#p8382-x--k-et-n--m--la-constante-ou-le-second-terme-à-gauche-du-cmpgt) |
| deux boucles, indices dans deux registres sauvegardés | [P8.383](#p8383-deux-boucles-successives--deux-variables-dindice) |
| `shlr16 ; exts.w rN,rN` puis `mov rN,r5` avant un appel | [P8.384](#p8384-x--16-passé-à-un-paramètre-long--shlr16--extsw-dans-le-même-registre) |
| un paramètre copié dans un registre sauvegardé au premier test, pas au prologue | [P8.385](#p8385-paramètre-copié-tard-dans-un-registre-sauvegardé--observé-non-prouvé) (observé, non prouvé) |
| `tst ; bt L0 ; cmp/eq #1 ; bt L1` puis la remise à zéro, `case 1` rangé en fin de fonction | [P8.390](#p8390-default-qui-tombe-dans-case-0--case-1-rangé-en-dernier) (`default:` puis `case 0:`) |
| chaînes d'une fonction inline rangées après celles des filles (décalage `@stringBase0`) | [P8.391](#p8391-pool-de-chaînes--noms-intercalés-et-inline-rangée-à-sa-première-expansion) |
| `add #16,r4 ; tst r4,r4` sur l'adresse d'un littéral ou d'un tableau global | [P8.392](#p8392-test-de-nullité-dune-adresse-constante-gardé-par-un-cast) (`(const char *)"…"`) |
| registre d'un paramètre repris pour le résultat (`mov r12,r13` dans le `else`) | [P8.393](#p8393-paramètre-réutilisé-comme-résultat--copie-possédée-dune-chaîne) |
| `mov.b @garde ; exts.b ; tst ; bf` puis `mov.l ptr,@obj ; mov.b #1,@garde`, garde = objet + 4 | [P8.394](#p8394-statique-locale-dune-classe-à-constructeur-inline--objet-et-garde-contigus) |
| un champ flottant relu après l'écriture d'un autre champ (pas de CSE) | [P8.395](#p8395-ordre-des-instructions--lecture-avant-une-écriture-entière-pour-garder-la-relecture) |
| `add #44,r5` sur l'adresse d'une table de sphères | [P8.396](#p8396-tables-de-sphères-indexées--décalage-au-lieu-dune-adresse-propre) (`&spheres[k]`) |
| permutation de r11..r14 entre compteur, pointeur et constante d'une boucle | [P8.397](#p8397-place-des-déclarations-et-compteurs-de-boucle-distincts--registres-sauvegardés) |
| `bf.s` avec le `mov r6,r0` de l'écriture dans le délai | [P8.398](#p8398-bornes-par-difficulté--mov-r6r0-dans-le-délai-observé-avec-pragma) (observé, non prouvé) |
| argument `char` passé à un paramètre `unsigned char` sans `extu.b` chez l'appelant | [P8.399](#p8399-octet-signé-passé-à-un-paramètre-unsigned-char--pas-dextension-chez-lappelant) |
| `mov.w @rN,r1 ; … exts.w r1,r6` dans le délai d'un `jsr` (argument s16 rechargé puis réétendu) | [P8.405](#p8405-champ-u16-passé-en-short-à-un-paramètre-long--movw-puis-extsw) (`(short)` d'un `u16` vers un paramètre `long`) |
| locaux en r12, r11, r10 dans l'ordre de déclaration, chargés dans l'ordre inverse | [P8.406](#p8406-locaux-entiers--registres-décroissants-dans-lordre-de-déclaration-chargements-en-ordre-inverse) |
| `float fpul` de `rand()` placé après le chargement d'un champ voisin | [P8.407](#p8407-inline-frand-contre-expression-directe--ordre-des-chargements) (expression directe, pas d'inline) |
| boucle de comparaison d'octets `bra cond ; … cmp/eq ; bt.s corps` sans appel à `strcmp` | [P8.408](#p8408-strcmp-déplié-à-la-main--forme-while-et-goto-pas-dinline) |
| deux adresses voisines `8C……94` et `8C……9C` chargées séparément pour deux `Vec2` | [P8.409](#p8409-tables-de-positions--une-variable-globale-par-vec2-pas-un-tableau) |
| `jsr` gardés dans un `switch` d'un fichier à `inline_depth(4)` | [P8.420](#p8420-méthodes-appelées-depuis-un-inline-sous-inline_depth4--définies-après-lappelant) (appelées définies après) |
| `bra ; nop ; mov #0,r0` puis copie `mov r0,rN` après des remises à zéro | [P8.421](#p8421-borne-de-boucle-copiée-dans-une-locale--registre-neuf-copie-après-les-remises-à-zéro) (borne copiée) |
| `jsr` du calcul **avant** `jsr TObject::TObject(sp)` d'un porteur local | [P8.422](#p8422-porteur-local-construit-après-le-calcul--déclaration-au-milieu-du-bloc) |
| adresse d'un global dans r1, champ lu avant, global lu dans le délai du `jsr` | [P8.423](#p8423-écart-de-registres-sur-les-arguments-dun-appel-après-open--observé-non-prouvé) (observé) |
| `mov.l =0xFFFFFFFC,r0` au lieu de `mov #-4,r0` | [P8.424](#p8424-constante-négative-rendue-par-un-littéral--constante-hexadécimale-non-signée) |
| `shlr16 ; exts.w ; and =0xFFFF` (clé de valeur masquée) | [P8.425](#p8425-clé-shlr16--extsw--and-0xffff--observé-non-prouvé) (observé) |
| `bt +2 ; rts ; nop` d'un retour précoce gardé à part | [P8.426](#p8426-retours-précoces-gardés-séparés--observé-non-prouvé) (observé) |
| octet de garde d'un statique testé après un premier `jsr`, puis `__ptmf_test` | [P8.427](#p8427-tableau-statique-de-pointeurs-de-membres--déclaré-après-le-premier-appel) |
| `cmp/eq #-1 ; bt.s ; mov.l r1,@(…)` : écriture dans le délai | [P8.428](#p8428-ancienne-valeur-gardée-écriture-dans-le-délai-du-branchement) |
| `fcmp/gt ; bt fin ; fcmp/gt ; bf corps ; bra fin ; nop` (borne double d'un `case`) | [P8.435](#p8435-borne-double-dans-un-case--return-sur-un-) |
| deux tableaux remis à 0, registres de base permutés | [P8.436](#p8436-affectation-chaînée-a--b--0-pour-deux-tableaux) |
| copie de structure dans une boucle avec un registre et une sauvegarde de trop | [P8.437](#p8437-p--x-p-plutôt-que-p--x) |
| `cmp/pz` ou `cmp/gt` dont le résultat n'est pas lu | [P8.438](#p8438-comparaison-morte-gardée--void-expression-) |
| `cmp/eq #4 ; bt ; cmp/eq #5 ; bf` (pas de `add #-4 ; cmp/hs`) | [P8.439](#p8439-deux-égalités-voisines--continue-plutôt-que-) |
| code du `default` placé juste avant le corps du `case 0` | [P8.440](#p8440-switch--default-placé-avant-case-0) |
| `cmp/ge` (et non `cmp/hs`) sur un compteur `unsigned short` | [P8.441](#p8441-compteur-unsigned-short-comparé-en-signé) |
| boucle sur un tableau de structures : registres de `e` et de la borne permutés | [P8.442](#p8442-pointeur-de-fin-calculé-depuis-le-pointeur-courant) |
| appel non déplié d'une inline appelée par une autre inline | [P8.443](#p8443-inline-dans-une-inline--le-corps-écrit-directement) |
| `tst r0,r0 ; bt L ; bra M ; nop` ou `cmp/eq #k` en chaîne puis `bra ; nop` sur un champ d'état | [P8.450](#p8450-bt-l--bra-m--nop-sur-un-champ-détat--switch-à-un-ou-deux-case-et-default) |
| `add r0,r1 ; add #28,r1 ; fmov @r1` au lieu d'un littéral, base de sous-structure gardée en boucle | [P8.451](#p8451-sous-structure-lue-par-une-méthode-inline-ou-un-pointeur-local--base-non-repliée) |
| registres d'un parcours de liste passée en paramètre (`mov r7,r12` en tête du prologue) | [P8.452](#p8452-parcours-dune-liste-passée-en-paramètre--copie-locale-ou-paramètre-lui-même) |
| mêmes instructions, registres ou décalages de pile des locales échangés | [P8.453](#p8453-ordre-des-déclarations--registres-des-locales-et-place-des-tableaux-sur-la-pile) |
| deux `mov.w @r4 ; and ; mov.w` sur une globale séparés par d'autres remises à zéro | [P8.454](#p8454-deux--sur-une-même-globale-séparés-par-dautres-affectations) |
| `fmov fr15,@-r15` en trop autour d'un appel flottant dans une expression | [P8.455](#p8455-résultat-flottant-dun-appel-dans-une-expression--passer-par-une-locale) |
| `fcmp/gt ; bt L ; bra M ; fldi0` (cas nul dans le délai) | [P8.456](#p8456-flottant--if-a--k-t--0-else-t---contre-if-a--k) |
| `mul.l #20 ; add table ; jsr __ptmf_scall ; add #8,r0` | [P8.457](#p8457-table-globale-dentrées-de-menu-portant-un-pointeur-de-membre) |
| `cmp/eq #-1,r0` sur un identifiant, -1 de `count - 1` non partagé | [P8.458](#p8458-identifiant-comparé-signé-mais-tenu-dans-une-variable-unsigned-long) |
| `jsr` vers une méthode inline d'une ligne dans une fonction dépliée | [P8.459](#p8459-méthode-inline-appelée-depuis-une-fonction-elle-même-dépliée--reste-un-appel) |
| paquet sur la pile rempli de valeurs par défaut (-1, 0, code, taille) puis des champs utiles | [P8.460](#p8460-paquet-de-sous-commande-initialisé-par-un-constructeur-inline) |
| `0.1f` présent deux fois dans le pool, l'un pour une fonction membre inline, l'autre pour l'appelant | [P8.465](#p8465-constante-flottante-en-double-dans-le-pool--observé-non-prouvé) (observé) |
| table de sauts de 8 entrées sur un octet, blocs des cas dans un ordre non croissant | [P8.466](#p8466-switch-sur-un-octet--énumérer-les-cas-vides-et-ordonner-les-blocs-comme-limage) |
| texte chargé dans r8 dans le délai d'un `jsr` imbriqué, avant l'appel qui donne l'argument suivant | [P8.467](#p8467-argument-lu-avant-un-appel-imbriqué--une-locale-pour-largument-précédent) |
| deux écritures du même champ (une par branche) attendues en une seule après un `bra` | [P8.468](#p8468-champ-affecté-dans-deux-branches--un-ternaire-donne-une-seule-écriture) (ternaire) |
| `bra fin ; nop` après la dernière écriture d'un `if` imbriqué, au lieu de l'écriture dans le délai | [P8.469](#p8469-bra-fin--nop-après-un-if-imbriqué--observé-non-prouvé) (observé) |
| `mov.l lit(base),r3 ; add #12,r3` puis `+8`, `+4` depuis r3 pour trois flottants d'un sous-tableau global | [P8.480](#p8480-sous-tableau-dune-structure-globale--pointeur-local-déclaré-dans-un-bloc) |
| `mov.l lit(K),r0 ; cmp/eq` répété à chaque tour d'une boucle de lecture, constantes non hissées | [P8.481](#p8481-switch-contre-if-else--constantes-de-comparaison-hissées-ou-non) (`switch`) |
| écritures successives de `cmd`/`size` dans une structure locale (en-têtes 0x1A, 0x3D puis 0x40) | [P8.482](#p8482-écritures-mortes-dune-structure-locale--gardées-par-mwshc) |
| argument rangé (`mov.l @r15,r5`) avant le calcul de l'index d'un tableau membre | [P8.483](#p8483-inline-à-deux-paramètres--arguments-évalués-avant-le-corps) |
| deux sorties d'un appel : `bra fin ; mov r14,r0` puis `jsr g` dont r0 est rendu tel quel | [P8.484](#p8484-return-g-dans-une-branche--résultat-rendu-sans-copie) |
| `mov.l rX,@(52,rT) ; mov.l @(52,rT),r0 ; cmp/eq #1` (compteur écrit puis relu) | [P8.485](#p8485-x-puis-if-x--k--écriture-puis-relecture) |
| `tst r0,r0 ; bt fin` après des `cmp/eq #6` et `#2` sur la même valeur déjà testée nulle | [P8.486](#p8486-chaîne-if-else-terminée-par-else-if-k--test-redondant-gardé) |
| sorties d'un appel en `@(48,r15)` et `@(56,r15)` (haut de trame) avec 4 octets entre elles | [P8.487](#p8487-deux-sorties-dans-une-même-structure-locale--haut-de-trame) |
| trois essais presque identiques, réussite par `bra fin` sans `mov #1,r0` | [P8.495](#p8495-essais-successifs-écrits-en-clair-pas-par-un-inline-qui-rend-un-booléen) (pas d'inline à booléen) |
| r13 et r14 échangés entre un pointeur rendu par un appel et une partie lue ensuite | [P8.496](#p8496-pointeur-déclaré-avant-lappel-qui-donne-lautre--échange-de-r13-et-r14) (déclarer la partie d'abord) |
| `tst ; bt.s fin ; mov #0,r3` puis boucle `add #1` et un `add #1` final | [P8.497](#p8497-nombre-déléments-dune-liste-chaînée--garde-puis-while-c--c-next--0-n-n) |
| copie d'un tableau membre d'un objet global relu à chaque tour : registres base/valeur permutés | [P8.510](#p8510-copie-depuis-un-tableau-membre-dun-objet-global--accesseur-inline) (accesseur `object(i)`) |
| `fadd ; fcmp/gt` sur le registre ajouté, puis `bf.s ; fmov` (pas de relecture) | [P8.511](#p8511-comparaison-sur-la-valeur-rangée--if-x--k--borne) |
| constante 0xFFFF dans r1 comparée par `cmp/eq r1,r3` puis rangée dans la branche `else` | [P8.512](#p8512-copie-locale-du-champ-avant-la-comparaison-à-une-constante-reprise-ensuite) |
| constructeur : `short` lu une fois puis `exts.w` à chaque inline ; résultat d'appel testé avant d'être rangé | [P8.513](#p8513-constructeur--index-short-partagé-par-deux-inlines-et-affectation-dans-la-condition) |
| boucle qui garde sa borne et ses constantes dans r1/r5/r6 malgré un `jsr` dans le corps | [P8.514](#p8514-break-après-lappel--registres-de-travail-gardés-dans-la-boucle) |
| à l'appel, l'argument entier préparé avant les flottants (`r5` puis `fr6`, `fr4`, `fr5` en délai) | [P8.515](#p8515-argument-entier-déclaré-après-les-flottants--préparé-en-premier) |
| adresses de deux `Vec2f` locaux gardées en r10/r11 avant une boucle d'appels | [P8.525](#p8525-paire-de-points-locaux-en-tableau--adresse-du-second-élément-gardée-hors-de-la-boucle) (paire de points en tableau) |
| `mul.l` par 3 puis `shll2` au lieu de `mov #12 ; mul.l` | [P8.526](#p8526-indice-multiplié-rangé-dans-une-variable---3-puis-shll2-sans-pliage-en--12) (indice dans une variable) |
| `tst r4,r4 ; bt` avant `mov r4,r14` (copie du paramètre après le test) | [P8.527](#p8527-paramètre-void--recopié-dans-une-locale-typée-après-le-test-nul) (`void *` puis locale typée) |
| décalages de deux champs invariants permutés en tête de boucle | [P8.528](#p8528-borne-relue-dans-la-condition--ordre-des-décalages-invariants-sortis-de-la-boucle) (borne relue dans la condition) |
| `add lit(0x4A8)` puis `add #8` sur l'adresse d'un sous-objet | [P8.529](#p8529-paramètre-long-rangé-dans-un-champ-short-sous-objet-lu-par-un-pointeur-local) (pointeur local vers le sous-objet) |
| fr2/fr3 échangés dans le dernier test flottant | [P8.530](#p8530-copie-flottante-locale--registres-de-la-dernière-comparaison) (copie locale du flottant) |
| champ relu après une division (`x += e`) | [P8.531](#p8531-x--e-relit-x-après-le-calcul-de-e) (`+=` plutôt que `x = e + x`) |
| `bra fin ; nop` isolé dans une chaîne `if/else` | [P8.532](#p8532-return-explicite-en-fin-de-branche--délai-du-bra-laissé-vide) (`return;` en fin de branche) |
| `fsub` d'un littéral négatif | [P8.533](#p8533-soustraction-dune-constante-négative--fsub-gardé) (`x -= -c`) |
| `mov.l @stringBase0 ; mov.l lit(n) ; add` | [P8.534](#p8534-chaîne-au-décalage-stringbase0--n--chaînes-des-initialiseurs-de-données-dabord) (chaînes des initialiseurs avant) |
| globale argument de `new` lue avant `heap_alloc` | [P8.535](#p8535-argument-de-new-lu-avant-lallocation) (argument copié dans une locale) |
| `fmov … fr5 ; mov … r5 ; fmov … fr4 ; mov … r4` | [P8.536](#p8536-appel-à-paramètres-mêlés-préparé-à-rebours--ordre-long-float-pointeur-float) (prototype `(long, float, ptr, float)`) |
| boucle d'une fonction appelée recopiée sans `jsr` | [P8.537](#p8537-fonction-à-boucle-non-dépliée--boucles-recopiées-dans-lappelant) (boucles écrites dans l'appelant) |
| `add #-2 ; cmp/pz ; bt.s ; mov.l r0,@(…)` | [P8.538](#p8538-test-de-la-valeur-calculée-sans-relecture--if-x---2--0) (`if ((x -= 2) < 0)`) |
| branche opaque avant la translucide (`fcmp/gt ; bt`) | [P8.539](#p8539-branche-du-else-placée-en-premier--condition-niée) (condition niée) |
| indice `add #k ; shll2` recalculé dans la boucle (pas de `k*4` sorti) | [P8.540](#p8540-indice-longi--k--addition-puis-décalage-à-chaque-tour) (`(long)(i + k)`) |
| `add #1,i` avant `fadd pas,y` en fin de boucle | [P8.541](#p8541-pas-de-boucle-placé-dans-lincrément-du-for--add-1-avant-le-fadd) (`i++, y += step`) |
| flottant `0x3E4CCCCC` au lieu de `0x3E4CCCCD` | [P8.542](#p8542-constante-flottante-à-un-ulp-près--écrire-le-littéral-de-limage) (littéral `0.19999999f`) |
| garde de table statique de pointeurs de membres après des appels | [P8.543](#p8543-table-statique-locale-de-pointeurs-de-membres--garde-placée-à-la-déclaration) (déclaration après les appels) |
| corps d'un `switch` d'événement rangés 4, 3, 0, 5 ; table de sauts 0..5 | [P8.544](#p8544-switch-dévénement--ordre-des-corps-et-table-de-sauts) |
| `add #-12,r15` au prologue et `mov r15,r5` pour un vecteur constant | [P8.545](#p8545-structure-passée-par-valeur-ou-par-adresse-dune-copie-locale) (copie locale) |
| `lit(@stringBase0) ; add #k` rechargé, globale gardée en r14 | [P8.546](#p8546-chaîne-littérale-du-pool-contre-extern-char--k--la-base-gardée-change-de-camp) |
| `bt +2 ; rts ; nop` gardé dans un test imbriqué ; `bra fin ; mov #0,r0` avant l'appel | [P8.555](#p8555-sorties-gardées-séparées--switch-à-un-cas-ou-ternaire) (lève P8.426) |
| `tst ; subc rN,rN ; add #1,rN ; mov rN,r0` en fin de fonction feuille ou à r14 | [P8.556](#p8556-retour-booléen--f--m--1--0-et-non--0) (lève deux observations à pragma) |
| `shlr16 ; exts.w ; and lit(0xFFFF)` en place | [P8.557](#p8557-clé-de-p8425--and-par-littéral-vient-dun-inline-x--0xffff-utilisé-deux-fois) (avancée sur P8.425) |
| ordre des blocs d'un `switch` différent de l'ordre des valeurs ; `case -1` en dernier | [P8.558](#p8558-switch--les-blocs-suivent-lordre-des-case-dans-la-source) |
| boucles successives : compteur dans un registre conservé (r13) au lieu de r5, temporaire décalée | [P8.570](#p8570-une-boucle-un-compteur--for-long-i--0--et-0x100--id-dans-laffectation) (`for (long i…)` par boucle, `0x100 + id++`) |
| r9/r10 échangés entre l'étage et la liste après une somme de comptes ; `cmp/hi` au lieu de `cmp/gt` | [P8.571](#p8571-somme-des-étages-précédents-écrite-dans-la-fonction--bornes-signées-k-avant-sum) |
| deux feuilles finales `bt L ; rts ; mov #6,r0 ; L: mov #7,r0` en ordre inverse | [P8.572](#p8572-feuilles-flottantes-finales--a--b-plutôt-que-a--b) (`a <= b`) |
| deux recherches qui partagent un bloc final « copie puis `return 1` » | [P8.573](#p8573-deux-sorties-trouvé-vers-un-bloc-commun--goto-found) (`goto found`) |
| appel non déplié d'une fonction du même fichier (constructeur, destructeur, état) | [P8.574](#p8574-constructeur-destructeur-et-état-définis-avant-leurs-appelées) (P8.420) |
| inline à deux niveaux (fonction C puis inline de classe) déplié en entier | [P8.575](#p8575-inline-à-deux-niveaux--pragma-inline_depth4-de-fichier) |
| `mov.l lit(0x0000FFFF)` pour un champ `short` mis à -1 | [P8.576](#p8576-champ-unsigned-short-mis-à-0xffff--littéral-long) |
| `mov.w @(0x36C)` absent : littéral de membre chargé après l'appel (`jsr _l_mods ; … mov.l lit,r0`) | [P8.585](#p8585-résultat-dappel-rangé-dans-un-membre--passer-par-une-locale) (locale intermédiaire) |
| `and lit(0xFFFF)` puis `extu.w` pour deux masques de suite | [P8.586](#p8586-deux-masques--0xffff-de-suite-sur-des-long--and-littéral-puis-extuw) (`long` signé) |
| `mov.l lit(&tableau),r0 ; tst r0,r0` (adresse d'un tableau testée) | [P8.587](#p8587-test-de-ladresse-dun-tableau-extern--gardé-seulement-avec-un-transtypage) (`(void *)tab`) |
| bloc `bra fin ; mov #0,r0` après le corps, ou `mov #0,r0` partagé avant l'épilogue | [P8.588](#p8588-place-des-retours-précoces--else-return-0-et-if-p--return-r) |
| drapeau global relu après une copie de matériau | [P8.589](#p8589-drapeau-global-relu-après-une-copie-de-matériau--deux-opérations-séparées) (deux opérations) |
| ordre des chargements des deux opérandes d'un `cmp` | [P8.590](#p8590-ordre-des-opérandes-dune-comparaison--le-premier-écrit-est-chargé-le-premier) |
| `add #k,rB` avant la boucle puis `@(r0,rB)` | [P8.591](#p8591-pointeur-de-base-vers-une-sous-partie--r0rbase-au-lieu-de-kr0) (pointeur de sous-partie) |
| `cmp/eq #-1,r0 ; bt X` en tête d'un `switch` d'états | [P8.592](#p8592-états-switch-pending--la-place-du-case--1-dans-la-source-fixe-son-bloc) |
| indice `exts.w` dans r11/r12 échangé avec une constante de boucle | [P8.593](#p8593-indice-lu-dans-une-table-de-short--variable-long-déclarée-en-tête) (`long node`) |
| `mov #0,r3` avant `mov #96,r0` pour deux zéros | [P8.594](#p8594-affectation-chaînée-a--b--0--b-est-écrit-dabord-p847-confirmé) (`a = b = 0`) |
| `mov r15,r0 ; tst r0,r0` : test de pointeur nul sur une locale | [P8.595](#p8595-copie-inline-if-out-gardée--passer-unsigned-char-d-observé-non-prouvé) (observé) |
| `add #40,r0 ; tst r0,r0` sans branchement dans un destructeur | [P8.596](#p8596-destructeur-qui-teste-this--0x28-sans-branchement-observé-non-prouvé) (observé) |
| copie d'une structure `Vec2f` entrelacée avec les arguments (`mov.l @r1,r6 ; … mov.l r6,@r5` après le `fmul`) | [P8.600](#p8600-structure-passée-par-valeur-à-un-inline--la-copie-se-mêle-aux-arguments) (inline à paramètre par valeur) |
| chaîne du pool placée avant celles d'une donnée suivante, sans lecteur visible | [P8.601](#p8601-chaîne-dune-variable-sans-lecteur--elle-fixe-lordre-du-pool) |
| `tst r0,r0 ; bt L ; bra fin ; nop ; bra fin ; nop ; L:` après un appel sur un pointeur | [P8.602](#p8602-if-p--if-fp-return---else-return--deux-bra-fin--nop) |
| locales de pile dans un ordre qui ne suit pas les déclarations en tête | [P8.603](#p8603-locale-initialisée-déclarée-tard--elle-prend-sa-place-de-pile-à-ce-point) |
| `tst r4,r4 ; bt L ; jsr f ; bra J ; mov #1,r0 ; L: mov #-1,r0 ; J: tst r0,r0` | [P8.604](#p8604-inline-à-deux-retours-1--1--le-cas-vrai-écrit-dabord) |
| `add #-13,r0 ; mov #1,r1 ; cmp/hs r0,r1 ; bt` (deux valeurs consécutives exclues) | [P8.605](#p8605-intervalle-de-deux-valeurs--unsigned-longa---13--1) |
| deux globales écrites dans l'ordre inverse du source | [P8.606](#p8606-deux-écritures-de-globales-de-suite--lordre-du-source-est-inversé) |
| écart d'ordonnancement que seuls `opt_common_subs off` et `scheduling off` lèvent | [P8.607](#p8607-quasi-correspondances-de-la-phase-72-observé-non-prouvé) (observé) |
| `mov r13,r0 ; cmp/gt r7,r5 ; bf.s ; mov.l @(r0,r14),r6` : porteur chargé avant le test d'indice | [P8.620](#p8620-accesseur-inline-borné-du-porteur--le-pointeur-est-chargé-avant-le-test) |
| `jsr @r0 ; nop ; extu.b r0,r3` puis chargement du porteur | [P8.621](#p8621-octet-rendu-par-un-slot-rangé-dans-un-u16--locale-long-et--0xff) |
| deux copies 16 octets de couleur, ordre de pile `+16` / `+0` inversé | [P8.622](#p8622-conversion-couleur--argb-dépliée-depuis-une-fonction-définie-avant) |
| résultat flottant rangé sur la copie locale de la source (`+32`) | [P8.623](#p8623-retour-de-structure-modifiée-sur-place) |
| table de sauts dont les blocs suivent un ordre `0,1,2,9,4,5,7,8` | [P8.624](#p8624-switch-à-table-de-sauts--lordre-des-case-fixe-lordre-des-blocs) |
| `mov.l @(r0,r14),r3 ; mov.l lit,r4 ; mov r3,r1 ; and r4,r1` (masque dans r4) | [P8.625](#p8625-masque-de-drapeau-en-locale--ordre-des-registres-du-test-et-du-) |
| un seul `tst r4,r4` avant `jsr @(8,vtable)` dans un destructeur | [P8.626](#p8626-delete-dun-membre-à-destructeur-virtuel--pas-de-test-explicite) |
| deux littéraux d'adresse voisins `8C48072C`, `8C480734` suivis de `@(4,r0)` | [P8.627](#p8627-littéraux-de-base-distincts--deux-tableaux-globaux-de-deux-pointeurs) |
| `tst ; bt.s L ; mov #1,r5 ; mov #0,r5 ; L:` (booléen par branchement) | [P8.628](#p8628-booléen-1-puis-0-sous-condition--pas-de-movt) |
| `add #16,r4 ; jsr ; add #12,r4` (décalages non fusionnés) | [P8.629](#p8629-décalages-dadresse-non-fusionnés--passage-par-char--observé) (observé) |
| même corps appelé par `jsr` et déplié ailleurs dans le fichier, sans pragma | [P8.640](#p8640-fonction-appelée-et-dépliée-dans-le-même-fichier--aide-static-inline-et-enveloppe) (aide `static inline` + enveloppe) |
| `add #-k,r0 ; tst r0,r0` au lieu de `cmp/eq #k,r0` | [P8.641](#p8641-x---k--0--add--k--tst-au-lieu-de-cmpeq-k) (`x - k == 0`) |
| champ relu après le test nul d'une aide inline, alors qu'un paramètre serait chargé avant | [P8.642](#p8642-aide-inline--un-champ-lu-dans-laide-contre-un-paramètre-évalué-à-lappel) |
| `mov.w r1,@(r0,rB) ; extu.w r1,r0 ; cmp/eq #k,r0` (test de la valeur écrite) | [P8.643](#p8643-affectation-dans-la-condition--if-m--e--k--test-du-registre-écrit) (`if ((m = e) == k)`) |
| `fadd ; fcmp/gt ; bf.s ; fmov frV,@rP` puis `fmov frK,@rP` (borne après incrément) | [P8.644](#p8644-incrément-borné-par-pointeur--float-p--f-v--p--c-p--v) |
| `mov.l @(4,r3),r12 ; shlr16 r12 ; exts.w r12,r12` sur place (pas de temporaire) | [P8.660](#p8660-mot-haut-signé-dun-long--n--v1--16-pas-shortunsigned-long-v1--16) (`long n = v[1] >> 16;`) |
| `bt` d'une boucle vers l'épilogue, après le `jsr njPopMatrixEx` de fin | [P8.661](#p8661-return-dans-une-boucle-après-njpushmatrix--saut-direct-à-lépilogue) (`return;` sans `njPopMatrixEx`) |
| décalage d'un champ chargé dans un registre sauvé avant un `jsr __l_divs`, lu après | [P8.662](#p8662-a---b--a--4--lopérande-de-gauche-évalué-avant-la-division) (`a - b > a / 4`) |
| `bf L ; bra M ; mov #1,r0 ; L: mov #0,r0 ; M: tst r0,r0` après trois tests de mouvement | [P8.663](#p8663-booléen-dun-inline--if-a--b--c-r--1-else-r--0-return-r) (inline à locale) |
| boucle de copie : base `+6` dans le registre du compteur, permutation des registres de boucle | [P8.680](#p8680-boucle-de-copie-depuis-un-pointeur-reçu--alias-char-p-pris-avant-la-boucle) (alias `char *p`) |
| registres de travail (r1..r7) permutés dans une fonction sans registre conservé à libérer | [P8.681](#p8681-registres-de-travail--ordre-des-déclarations-aussi-pour-r1-r7) (ordre des déclarations) |
| argument flottant (`fr4`) calculé avant les écritures de la structure passée en argument | [P8.682](#p8682-argument-flottant-calculé-tôt--locale-float-affectée-en-tête-du-bloc) (locale `float`) |
| `mov.w rX,@(r0,rB) ; bra ; nop` au lieu de l'écriture dans le délai | [P8.683](#p8683-return-en-fin-de-branche--bra-et-nop-écriture-hors-du-délai) (`return;` explicite) |
| `cmp/hs ; bt` (ou `cmp/ge ; bf`) là où mwshc émet `cmp/hi ; bf` | [P8.684](#p8684-test-écrit-par-négation--ab-au-lieu-de-ab) (`!(a >= b)`) |
| `mov.b ; exts.b ; extu.b` (octet signé puis non signé) | [P8.685](#p8685-octet-signé-masqué--c--0xff-au-lieu-dun-transtypage) (`c & 0xFF`) |
| branche « drapeau posé » placée en premier, `bt` vers la branche « drapeau nul » | [P8.686](#p8686-ordre-des-branches--test-positif-écrit-en-premier) (test positif) |
| deux tableaux de pile d'un inline placés au-dessus de ceux de la fonction, ordre inversé | [P8.687](#p8687-tableaux-locaux-des-méthodes-inline--ordre-dapparition-ordre-inverse-dans-linline) |
| `add #-3 ; sub ; add #-3 ; sub ; add #-1` non regroupés | [P8.688](#p8688-constantes-non-regroupées--soustractions-en-instructions-séparées) (instructions séparées) |
| `mul.l` de l'indice, `add base`, puis `add #0x220` et `mov.l @(4,rN)` (ligne de tableau 2D) | [P8.700](#p8700-ligne-dun-tableau-2d-dans-un-pointeur--base--i--taille-puis-déplacement) (`unsigned long *e = t[i]; e[1]`) |
| champ relu (`mov.l @r0`) juste après l'avoir testé par `@(r0,rB)` : pas de sous-expression commune | [P8.701](#p8701-aide-inline-à-indice--adresse-recalculée-et-champ-relu) (aide inline prenant l'indice) |
| adresse d'un élément calculée avant le test nul d'une globale (`mul.l` entre `mov.l @r0` et `tst`) | [P8.702](#p8702-pointeur-délément-déclaré-avant-un-test-imbriqué--adresse-calculée-tôt) |
| `add #k,r0 ; shll2 r0 ; mov.l @(r0,rB)` au lieu de `add #4k,rB` (indice décalé) | [P8.703](#p8703-indice-décalé-dans-une-locale--i--k-non-replié-dans-la-base) (`long k = i + 3; t[k]`) |
| `cmp/eq ; movt rN ; tst rN,rN ; bf` répété (chaîne `||` de booléens matérialisés) | [P8.704](#p8704-aides-inline-booléennes-dans-un----movt-puis-tst-à-chaque-terme) |
| `cmp/eq #a ; bt L ; cmp/eq #b ; bt L ; bra fin ; nop` (garde à deux valeurs) | [P8.705](#p8705-garde-à-deux-valeurs--switch-case-a-case-b-break-default-return) (`switch` à `default: return`) |
| table de sauts qui commence à 0 ou finit au-delà du dernier cas utile (entrées vers la sortie) | [P8.706](#p8706-bornes-de-la-table-dun-switch--cas-vides-case-0-break) (`case 0: break;`) |
| corps du `default` juste après la chaîne de comparaisons, cas après (`switch` à comparaisons) | [P8.707](#p8707-default-en-tête-du-switch--ordre-des-blocs--ordre-du-source) |
| `extu.w` d'un champ `u16` juste avant un appel qui le prend | [P8.708](#p8708-paramètre-unsigned-long-dun-appelé--extuw-du-champ-u16-à-lappel) (prototype `unsigned long`) |
| `mov.w @rS,r0 ; exts.w r0,r1 ; mov r1,r0 ; cmp/eq #k` (valeur gardée en r1) | [P8.709](#p8709-long-s--champ-short--extension-dans-un-autre-registre) (`long s = p->f`) |
| `add r14,r0` après un `jsr` (somme dans r0) au lieu de `add r0,r14` | [P8.710](#p8710-somme-avec-le-retour-dun-appel--w--f-w--lw) (`w = f(); w += lw;`) |
| `bra fin ; nop` de trop après le dernier cas d'un `switch` suivi de `return;` | [P8.711](#p8711-return-après-un-switch-dont-chaque-cas-sort--break-dans-le-dernier-cas) |
| `mov r15,rS ; add #24,rS` gardé dans un registre sauvegardé entre deux appels qui reçoivent la même locale | [P8.720](#p8720-deux-points-locaux--tableau-vec3f-seg2--ladresse-du-second-gardée-entre-les-appels) (`Vec3f seg[2]`) |
| `mov.w @rI,r1 ; extu.w r1,r1 ; add #k,r1 ; shll2 r1 ; mov.l @(r0,r1)` (indice + k non replié dans la base) | [P8.721](#p8721-indice--k-non-replié--locale-long-k--i--k) (`long k = i + k`) |
| `mov.l @(0x110,rE),r1 ; add #4,r1 ; mov r3,r0 ; mov.l @(r0,r1)` (champ +4 ajouté à la base avant l'indice) | [P8.722](#p8722-champ-4-dune-table-indexée--base--4-puis-indice-observé-non-résolu) (observé) |
| `fcmp/gt frX,frR ; bf L ; bra fin ; nop` puis `fldi1 ; fcmp/gt ; bf M ; bra N ; nop` par composante (couleur bornée) | [P8.723](#p8723-composantes-de-couleur-de-particule--aides-inline-de-bornage) (aides inline) |
| `fmov @(k,rT),frA` lu avant la copie d'une structure passée par valeur, puis `fmul frA,frA` (argument flottant) | [P8.740](#p8740-argument-flottant-relu-dans-une-locale--lu-avant-la-copie-de-structure) (`a = champ; f(id, a * a, s)`) |
| `mov.l @(12,rA),r0` lu avant `add #8,rA ; fmov @rA,fr0 ; fadd ; fmul ; fcmp/gt` (test `&&` flottant puis entier) | [P8.741](#p8741-champ-entier-dun-test--lu-avant-le-calcul-flottant--locale-en-tête) (`long h = a->angle;`) |
| décalage de champ (`0x36C`) gardé dans un registre à travers un appel ; l'image le recharge du pool | [P8.742](#p8742-correspondance-seulement-avec-opt_common_subs-off-observé-non-résolu) (observé, non résolu) |
| `mov r14,r4 ; add #1,r4 ; sub r0,r4` (copie du pointeur pour `p + 1 - base`) après `mov.b r0,@r14` | [P8.760](#p8760-octet-final-puis-place-restante--p--0-puis-p---base) (`*p++ = 0; n - (p - base)`) |
| `add #1,rN ; mov.b rV,@rN` en chaîne (valeur dans son propre registre) au lieu de `mov.b r0,@(1,rN)` | [P8.761](#p8761-octets-écrits-à-la-suite--p--v-et-non-p1--v) (`*p++ = v;`) |
| `mov.b @r0,r0 ; extu.b r0,r0 ; extu.b r0,r0 ; cmp/hs r5,r0` (constante 1 en r5 réutilisée comme argument) | [P8.762](#p8762-double-extub--transtypage-unsigned-char-dun-champ-unsigned-char) (`(unsigned char)f >= 1`) |
| `extu.w r14,r1 ; mov #65,r0 ; cmp/gt r1,r0` (comparaison signée d'un paramètre `unsigned short`) | [P8.763](#p8763-paramètre-unsigned-short-comparé-en-signé--longc--k) (`(long)c < 0x41`) |
| `bra fin ; mov #1,r0 ; mov #0,r0 ; fin:` après une table de sauts (retour 0 rangé après le retour 1) | [P8.764](#p8764-switch-à-retours--if-a--b--f-return-1--return-0-dans-le-default) |
| `cmp/pl rN ; bt L` sur un `short` contre `mov #1,r0 ; cmp/gt rN,r0 ; bf L` | [P8.765](#p8765-test-x--0-dun-short--x--0-donne-cmppl) (`!(x > 0)`) |
| locaux `char` d'un appel : registres r1 / r3 permutés selon l'initialisation à la déclaration | [P8.766](#p8766-locaux-déclarés-sans-initialisation--ordre-des-registres-des-affectations) |
| `mov.l @(0x110,rE),r1 ; add #4,r1 ; mov.l @(r0,r1)` : le +4 du champ ajouté à la base avant l'indice (P8.722 résolu) | [P8.780](#p8780-champ-dune-table-indexée--pointeur-sur-le-champ-du-premier-élément) (`long *ids = &t->f; ids[k * 4]`) |
| `mov.l @(0x3A8,rD)` chargé avant `@(0x3A4,rD)` pour `a - b` lus sur un même objet | [P8.781](#p8781-différence-de-deux-champs-dun-objet--membres-dune-structure-pas-long--indexé) (structure, pas `long *`) |
| récursion dépliée d'un niveau dans la fonction, mais `jsr` vers elle chez un appelant défini après | [P8.782](#p8782-fonction-récursive-dépliée-dun-niveau-appelée-ailleurs--deux-niveaux-écrits--auto_inline-off) (deux niveaux écrits, `auto_inline off`) |
| `jsr` vers une méthode dans une fonction placée avant elle, corps déplié dans celles placées après | [P8.783](#p8783-méthode-appelée-avant-sa-définition-dépliée-après--inline-explicite-inline_depth2-auto_inline-off) (`inline`, `inline_depth(2)`, `auto_inline off`) |
| `mov.l lit(adresse d'un élément),r0 ; mov.l @r0` au lieu de `@(k,rBase)` ; `add #40` sur une base littérale | [P8.784](#p8784-élément-dun-bloc-global-lu-par-une-adresse-littérale--variable-distincte--élément-dun-tableau-de-paires) |
| `tst r0,r0 ; bt cas ; bra fin ; nop` sur un pas d'état (un seul cas utile) | [P8.785](#p8785-pas-détat-à-un-ou-deux-cas--switch-pas-if) (`switch (*mode) { case 0: ... }`) |
| constante flottante d'un ulp au-dessus du littéral attendu (`0x3F666667`) | [P8.786](#p8786-constante-flottante-à-un-ulp--littéral-exact) (littéral exact) |
| `fmul` avant `add r1,r0` (adresse du champ) dans `f = (1 - cos(t)) * 0.5f` | [P8.787](#p8787-fondu-cosinus-écrit-dans-un-champ--fmul-et-add-permutés-observé-non-résolu) (observé) |
| registres flottants permutés que seul `opt_common_subs off` aligne | [P8.788](#p8788-quasi-correspondances-de-la-phase-74-lot-3-observé-non-prouvé) (observé) |
| `jsr` vers une petite aide inline (prédicat) dont le résultat est l'argument d'une autre aide inline | [P8.800](#p8800-aide-inline-en-argument-dune-autre-aide-inline--appel-non-déplié) (passer par une locale) |
| `cmp/eq ; bf suivant ; bra trouvé ; nop` dans une recherche de liste chaînée | [P8.801](#p8801-recherche-dans-une-liste--return-dans-la-boucle-dune-aide-inline) (`return p` dans une inline) |
| `and rM,r1 ; tst r1,r1 ; movt r0` contre `tst r0,r1 ; movt r0` (drapeau rendu) | [P8.802](#p8802-drapeau-rendu--ternaire--0--1-contre-) (`? 0 : 1`) |
| constructeur de base appelé sans écrire `r6`/`r7` depuis un constructeur inline | [P8.803](#p8803-constructeur-de-base-déclaré-avec-un-seul-paramètre--r6r7-non-écrits) |
| r13/r14 permutés entre un pointeur rendu par `new` et un compteur de boucle | [P8.804](#p8804-pointeur-rendu-par-new-et-compteur-de-boucle--r13r14-permutés-observé-non-résolu) (observé) |
| `fldi0` chargé avant le `fmul` de l'angle, puis `y` avant `x` : remise à zéro de deux composantes | [P8.820](#p8820-affectation-enchaînée-xy00f--fldi0-avancé-et-y-écrit-avant-x) (`v.x = v.y = 0.0f`) |
| arguments d'un appel évalués dans un autre ordre (flottant avant entier ou structure) | [P8.821](#p8821-ordre-des-paramètres-déclarés--ordre-dévaluation-des-arguments) (ordre de la déclaration) |
| `table[i].champ` : base + décalage avant l'index (`add #8,r1` puis `add r0,r1`) | [P8.822](#p8822-membre-pointeur-typé-contre-void--casté--base--décalage-avant-lindex) (membre typé) |
| `rts ; mov #0,r0` (retour nul dans le délai) contre `mov #0,r0 ; rts ; nop` | [P8.823](#p8823-retour-dans-un-ifelse--mov-0r0-dans-le-délai-du-rts) (`if … return x; else return 0;`) |
| `tst ; subc r0,r0 ; add #1,r0 ; tst r0,r0` dans une condition | [P8.824](#p8824-prédicat-inline-dans-une-condition--booléen-matérialisé-subc) (prédicat inline) |
| constantes de boucle hissées dans un autre ordre de registres ; `add #0x418` puis `add #0x88` non repliés | [P8.825](#p8825-constantes-hissées-dans-lordre-des-lectures--décalages-de-sous-structure-non-repliés) |
| double `extu.b` avant un appel | [P8.826](#p8826-octet-passé-à-un-paramètre-long--double-extub) (paramètre `long`) |
| membre relu (`mov.l @(r0,r14),r0 ; tst r0,r0`) au lieu d'être gardé dans un registre bas après `x--` | [P8.840](#p8840-comparaison-à-constante-écrite-en-premier--0--x-relit-le-membre) (`0 == x`, `0 > x`) |
| `mov rT,rN ; add rK,rN` (adresse du champ `short`) avant le calcul flottant, puis `mov.w @rN` | [P8.841](#p8841-champ-short-moins-un-flottant--affectation-composée) (`hp -= f`) |
| incrément flottant d'un compteur de boucle dans le délai du dernier `jsr` du corps | [P8.842](#p8842-incrément-écrit-avant-le-dernier-appel-du-corps--délai-du-jsr) |
| `bra défaut ; nop ; bra fin ; nop` après la chaîne d'un `switch` (bloc mort) | [P8.843](#p8843-cas-groupés-qui-sortent-par-return--bloc-mort-bra-fin-gardé) (`case …: return;`) |
| statique locale : relogements `_nom$N` / `_init$N` masqués par `mw_compare` | [P8.844](#p8844-statique-locale--nom-elf-nomn-pour-sym) (`@sym` exact) |
| deux flottants et deux `unsigned short` d'une recherche : registres échangés | [P8.845](#p8845-recherche-à-deux-meilleurs--ordre-des-locaux-flottants-et-short-observé) (observé) |
| `mov.l @rP,rX` relu une seule fois pour deux écritures (`requested_phase`, `phase`) ; écritures d'un tableau dans l'ordre [2], [1], [0] | [P8.860](#p8860-affectation-en-chaîne--une-lecture-écritures-de-droite-à-gauche) (`a = b = c`) |
| `tst r0,r0 ; bt.s L ; mov.l r0,@rP` puis `mov.l @rP,r4` après un `create` | [P8.861](#p8861-pointeur-de-champ-affecté-puis-testé--tester-la-valeur-de-laffectation) (`if ((*p = f()) != 0)`) |
| `add #1,ri` avant `add #12,rp` dans une boucle indice + pointeur | [P8.862](#p8862-boucle-indice--pointeur--incrément-dans-la-clause-for) (`for (…; i++, p++)`) |
| deux boucles successives : compteur et masque de la seconde dans d'autres registres | [P8.863](#p8863-seconde-boucle-sur-les-mêmes-données--compteur-propre-for-long-j-) (`for (long j = 0; …)`) |
| trois appels `atan2f` / `angle_diff_abs` identiques autour d'un `cmp/pz ; neg` | [P8.864](#p8864-valeur-absolue-dune-expression-dappels--macro-évaluant-trois-fois) (macro `ABS`) |
| `mov.l =0xffff,rN` puis `mov.w @rE,rN` sans `exts.w`/`extu.w`, rendu tel quel | [P8.865](#p8865-identifiant-unsigned-short-rendu--variable-et-retour-unsigned-short) |
| `cmp/hi rId,r0 ; bf sortie` contre `cmp/hs r0,rId ; bt sortie` | [P8.866](#p8866-test-de-sortie-x--k--forme-niée) (`!(x < k)`) |
| ordre des blocs d'une table de sauts différent de l'ordre des valeurs | [P8.867](#p8867-table-de-sauts--ordre-des-blocs--ordre-des-case-de-la-source) |
| `mov #1,r3 ; … ; mov #0,r3 ; tst r3,r3` ou `tst #2,r0 ; movt r0 ; tst r0,r0` dans une condition | [P8.868](#p8868-booléen-matérialisé-dans-une-condition--aide-inline-qui-le-rend) (aide inline) |
| deux flottants chargés en fr15/fr14 avant `jsr rand` ; `fmul fr15,fr1` | [P8.869](#p8869-opérandes-flottants-lus-avant-un-appel--locales-avant-lappel-tirage-en-locale) |
| `mov.l @rG,r1 ; mov.l r1,@(k,rE)` pour un champ lu par `njSin` ou ajouté à un angle | [P8.870](#p8870-copie-entière-dun-global-vers-un-champ--types-long) (`long`) |
| écritures de globales indépendantes ordonnées autrement que la source attendue | [P8.871](#p8871-écritures-de-globales-indépendantes--lordre-de-la-source-fixe-lordonnancement) |
| argument `unsigned short` passé sans `extu.w` | [P8.872](#p8872-argument-unsigned-short-sans-extuw--paramètre-unsigned-short-chez-lappelé) |
| `add #4,rB ; mov.l @(r0,rB)` (champ ajouté à la base d'une table globale) | [P8.873](#p8873-table-globale-de-structures--type-réel-pas-char-casté) (tableau typé) |
| délai d'un `bra` d'entrée de boucle laissé vide ; registres de deux boucles permutés | [P8.874](#p8874-quasi-correspondances-de-la-phase-75-lot-3-observé-non-prouvé) (observé) |
| `fadd frA,frB` dont le registre résultat est celui du champ et non de la somme | [P8.880](#p8880-mise-à-jour-dun-champ--x--a--b-contre-x--a--b--x) (`x += a + b`) |
| table de sauts `cmp/gt #N ; mova ; jmp` pour un `switch (step)` à quatre cas 0, 3, 4, 5 | [P8.881](#p8881-switch-step--un-case-vide-de-plus-donne-la-table-de-sauts) (`case 1: break;`) |
| deux littéraux identiques dans deux îlots, un par branche | [P8.882](#p8882-même-constante-écrite-dans-les-deux-branches--deux-littéraux) |
| champ chargé en tête de fonction (avant le `switch`) et appel au résultat jeté | [P8.883](#p8883-locale-morte-initialisée-par-un-champ--chargement-en-tête-et-appel-gardé) |
| cadre de 12 octets, deux sorties de fonction en `r15+0` et `r15+8` | [P8.884](#p8884-angles-rendus-dans-une-structure-x-y-z--trou-de-4-octets) (`struct { long x, y, z; }`) |
| `atan2f(t->x - x, t->z - z)` : argument de droite chargé en premier | [P8.885](#p8885-atan2f-sur-la-cible--ordre-des-chargements-observé-non-résolu) (observé) |
| récursion d'arbre dépliée une fois : `F` hors ligne, copie de niveau dépliée, registres `c`/`ok` différents selon la copie | [P8.900](#p8900-parcours-récursif-déplié-une-fois--f-hors-ligne-et-niveau-inline-explicite) (deux corps, `inline_depth(3)`) |
| `tst r0,r0 ; bf L ; bra M ; mov #0,rX ; L: mov.l @(32,rY),rX` (accesseur inline qui rend un membre ou 0) | [P8.901](#p8901-accesseur-inline-rendant-0-ou-un-membre--if-x-return-0-return-m) (`if (!x) return 0; return m;`) |
| `base + i*k` puis `@(d,rN)` (décalage du membre en déplacement) ; `add r0 ; add #40 ; add #4` | [P8.902](#p8902-élément-dun-tableau-membre-par-accesseur--index-avant-le-décalage) (accesseurs `slot(i)`, `hit(i)`) |
| `tst r0 ; bt fin ; cmp/eq #1 ; … ; bra défaut ; nop ; bra fin ; nop` après un appel | [P8.903](#p8903-résultat-dun-appel-en-switch--case-0-return-et-case-vide) (`case 0: return;`, `case 2: break;`) |
| constructeur appelé (`jsr`) par un `new` de la même unité alors que mwshc le déplie | [P8.904](#p8904-constructeur-gardé-appelé--pragma-auto_inline-off-autour-de-sa-définition) (`auto_inline off`) |
| `bra fin ; mov.l @r15,r0` dans une branche d'un constructeur à `this` en pile | [P8.905](#p8905-return-anticipé-dans-un-constructeur--sortie-dupliquée) (`return;`) |
| `jsr` ; `mov #0,r6` dans le délai, ignoré par l'export | [P8.906](#p8906-troisième-argument-constant-dans-le-délai--paramètre-oublié-par-lexport) (paramètre de plus) |
| `exts.w r0,r5` après un appel virtuel, avant un appel | [P8.907](#p8907-retour-long-passé-à-un-paramètre-long--cast-short-explicite) (`(short)f()`) |
| `mov.b @(r0,rB)` avec la base en r0 et l'indice dans l'autre registre | [P8.908](#p8908-octet-lu-par-indice--pointeur-local-type) (`unsigned char *b = p; b[i]`) |
| `tst ; subc rN,rN ; add #1,rN ; tst rN,rN` dans un registre sauvegardé, un par test de bit | [P8.909](#p8909-test-de-bit-matérialisé-par-subc--prédicat-inline-flags--m--0) (`has_flag(m)`) |
| `cmp/pz` sans lecture de T juste avant l'indice d'une table d'états | [P8.920](#p8920-indice-de-table-détats--ternaire-à-branches-identiques-cmppz-mort) (`t[s >= 0 ? s : s]`) |
| `__ptmf_test` appelé, résultat ignoré, puis `__ptmf_scall` | [P8.921](#p8921-test-de-pointeur-de-membre-ignoré--void-f--0) (`(void)(f != 0);`) |
| aide inline qui appelle une autre aide inline : `jsr` vers la seconde | [P8.922](#p8922-aides-inline--un-seul-niveau-de-dépliage-drapeaux-1-puis-0) (tout dans une aide) |
| constante d'une comparaison relue par `mova` avant la division dans un argument | [P8.923](#p8923-argument-flottant-calculé-en-dernier--paramètre-flottant-en-tête) (paramètre flottant en tête) |
| `mov.l @a ; mov.l @(4,a) ; …` puis `fadd` sur la copie | [P8.924](#p8924-copie-de-vecteur-puis-ajouts--m--a--mx--kdx) (`m = *a; m.x += k * d.x;`) |
| borne haute (`y + portée`) calculée avant la borne basse | [P8.925](#p8925-bornes-dun-intervalle-en-locales--haute-puis-basse) (locales `hi` puis `lo`) |
| `mov #-1 ; mul.l` sur un champ ou une locale | [P8.926](#p8926-changement-de-signe-écrit--x---1--mull-par--1) (`x *= -1`) |
| copie `center = pos` puis mises à zéro intercalées chez mwshc, séquentielles dans l'image | [P8.927](#p8927-copie-center--pos-suivie-de-mises-à-zéro--ordonnancement-observé-non-résolu) (observé) |
| en-têtes `0x1A`, `0x3D` puis le vrai type écrits l'un après l'autre dans un paquet de pile | [P8.940](#p8940-paquet-à-constructeurs-inline-emboîtés--en-têtes-0x1a-0x3d-puis-le-vrai-type) (constructeurs emboîtés, `inline_depth(4)`) |
| `cmp/eq #-1 ; bt fin ; tst ; … ; cmp/eq #2 ; bt fin ; bra fin ; nop` sur l'état +0x398 | [P8.941](#p8941-switch-phase_entered-à-cas-vides--1-et-2--chaîne-cmpeq--1--tst--cmpeq-1--cmpeq-2) (`case -1: break; case 2: break;`) |
| gel décompté terminé par `bra fin ; nop` dans une tâche | [P8.942](#p8942-gel-décompté-dans-run_task--if---return--donne-bra-fin--nop) (`return;` dans la branche) |
| littéral `base + 12` d'une table chargé tel quel (pas d'`add #12`) | [P8.943](#p8943-littéral--adresse-dun-élément-de-tableau--symbole-propre-à-lélément) (globale par élément) |
| `jsr f ; nop` dans un cas de `switch (k)`, r5 non écrit | [P8.944](#p8944-argument-égal-à-un-paramètre-déjà-en-registre--jsr--nop-sans-chargement) (passer `k`) |
| table de sauts 0..8 (`cmp/hi #8`) puis `cmp/eq #16` hors table | [P8.945](#p8945-table-de-sauts-08-puis-test-séparé-de-16-observé-non-résolu) (observé) |
| `fcmp/gt ; bf L ; bra J ; mov #0,r0` deux fois puis `mov #1,r0` (prédicat flottant, produit scalaire calculé avant `njCos`) | [P8.960](#p8960-prédicat-inline-à-retours-anticipés--return-0-puis-return-1) (`if (…) return 0; … return 1;`) |
| boucle à deux compteurs : `mov #0,r13 ; … bra ; mov r13,r12` (le second copié du premier) | [P8.961](#p8961-deux-compteurs-initialisés-ensemble--for-j--i--0-) (`for (j = i = 0; …)`) |
| aide inline dépliée dans une aide inline, mais le troisième niveau appelé par `jsr` | [P8.962](#p8962-pragma-inline_depth2--deux-niveaux-dépliés-le-troisième-appelé) (`#pragma inline_depth(2)`) |
| `mov.w @(48,rE) ; exts.w` pour un argument et `mov.w @(32,rE)` sans extension pour l'autre | [P8.963](#p8963-arguments-short-dun-champ--short-sans-extension-long-avec-extsw) (paramètres `short` / `long`) |
| récursion dépliée d'un niveau avec le prédicat inline (`cmp/eq ; movt ; tst`) aux deux niveaux | [P8.964](#p8964-récursion-dépliée-dun-niveau-avec-prédicat-inline--deux-niveaux-écrits-auto_inline-off) (`#pragma auto_inline off`) |
| `mov.l r1,@(r0,r3) ; rts ; nop` au lieu de l'écriture dans le délai du `rts` | [P8.965](#p8965-return-explicite-après-une-aide-inline--écriture-avant-rts--nop) (`f(); return;`) |
| `bf L ; rts ; nop` d'un retour anticipé sans valeur gardé à part (non fusionné) | [P8.966](#p8966-retour-anticipé-void-gardé-à-part-observé-non-résolu) (observé) |
| `bra fin ; nop` à la fin de la branche `then` d'un `if`/`else` | [P8.980](#p8980-return-en-fin-de-branche-then-dun-ifelse--bra-fin--nop) (`return;`) |
| `mov.w r1,@(r0,r14) ; extu.w r1,r0 ; cmp/eq #15` sans relecture du champ | [P8.981](#p8981-écriture-puis-test-dun-unsigned-short-sans-relecture--aide-inline-à-paramètre-u16) (aide inline `u16`) |
| `tst r0,r0 ; bt.s L ; mov.l r0,@r14 ; mov.l @r14,r4` après une création | [P8.982](#p8982-if-p--f--0--test-du-résultat-dans-r0-écriture-dans-le-délai) (`if ((*p = f()) != 0)`) |
| adresse `sp+24` gardée en r11 entre `njCalcPoint` et l'appel suivant | [P8.983](#p8983-deux-points-de-sortie-de-njcalcpoint--un-tableau-vec3f-seg2) (`Vec3f seg[2]`) |
| boucle à compteur et décalage (`neg r7` ; `add #1,r6 ; add #8,r7`) | [P8.984](#p8984-deux-compteurs-de-boucle-déclarés-ensemble--long-i-sh-for-i--0-sh--0-) (`long i, sh;`) |
| `mov.l lit(table+12)` sans `add #12` | [P8.985](#p8985-adresse-au-milieu-dune-table-de-données--littéral-propre-pas-base--k) (globale distincte) |
| `cmp/eq ; bt L` puis `L: mov #21 ; bra fin` (erreur après le chemin normal) | [P8.986](#p8986-erreur-sortie-après-le-chemin-normal--if-n--err--else--s--x-return-) (`if (n != ERR) … else { …; return; }`) |
| `mov.l lit(taille),r4 ; jsr` au lieu de `heap_alloc` pour un `new` dans une aide inline | [P8.987](#p8987-new-dans-une-aide-inline--heap_alloc-appelé-code-écrit-deux-fois) (code écrit deux fois) |
| 5e argument empilé après le calcul d'un argument registre (`fill`) | [P8.988](#p8988-argument-en-pile-évalué-après-un-argument-registre-calculé-observé-non-résolu) (observé) |
| boucle `get_entity_by_id(child[i])` d'un état : compteur et constante `0x400` permutés | [P8.1000](#p81000-boucle-sur-les-enfants-dans-un-état--méthode-courte-dépliée-pas-boucle-écrite) (appeler la méthode courte) |
| deux unités dans une même plage : méthodes courtes de l'une dépliées chez l'autre | [P8.1001](#p81001-deux-unités-dans-un-fichier-de-preuve--lunité-appelée-définie-après-lappelante) (appelée définie après) |
| `cmp/ge #30 ; … mov #1,r0 / mov #0,r0 ; tst r0,r0` déplié, ici un `jsr` | [P8.1002](#p81002-compteur-de-reciblage-inline--une-seule-sortie-et-inline_depth2) (une sortie, `inline_depth(2)`) |
| champ flottant relu dans chaque branche après la comparaison | [P8.1003](#p81003-champ-lu-avant-lécriture-dun-drapeau--relu-après-la-comparaison) (lecture avant l'écriture du drapeau) |
| aide dépliée chez un seul appelant, `jsr` chez les autres | [P8.1004](#p81004-aide-dépliée-dans-un-seul-appelant--copie-inline-et-auto_inline-off-sur-loriginal) (copie `inline`) |
| locales d'un second bloc en registres croissants (r10, r11, r12, r13) | [P8.1005](#p81005-locales-dun-second-bloc--registres-croissants-dans-lordre-de-déclaration) (nuance de P8.406) |
| `mov.w @r0,r6 ; add #1,r6` sans `exts.w`, rangé en `mov.w` | [P8.1006](#p81006-identifiant-denfant-f--1-sans-extension--unsigned-short) (observé) |
| `tst ; bf L ; mov #4 ; bra fin ; store` : branche courte d'abord | [P8.1007](#p81007-case-à-deux-issues--la-courte-écrite-dabord-sous-une-condition-niée) (`if (!c) court; else long`) |
| `cmp/eq #9 ; bt fin ; cmp/eq #8 ; bt fin ; cmp/eq #4 ; bt fin` (ordre de l'image, pas de plage `add #-8 ; cmp/hs`) | [P8.1020](#p81020-gardes-à-valeurs-multiples--un-if--return-par-valeur) (un `if … return;` par valeur) |
| `mov.w @r4,r6` gardé brut puis `exts.w r6` à chaque usage, deux aides inline à paramètre `short` | [P8.1021](#p81021-champ-short-passé-deux-fois-à-des-aides-inline--écrire-le-champ-pas-une-locale) (passer `e->champ` deux fois) |
| aide inline dépliée mais son propre appel interne resté `jsr` dans une seule fonction du fichier | [P8.1022](#p81022-pragma-inline_depth1-local--un-niveau-déplié-le-second-appelé) (`inline_depth(1)` local) |
| arguments d'un appel déplié (`csnVector`) ordonnancés autrement, résultat testé juste après | [P8.1023](#p81023-affectation-dans-le-test--if-h--f) (`if (!(h = f(…)))`) |
| `cmp/gt rK,rN ; bt saut` (borne en registre) au lieu de `cmp/ge rN,rK ; bf` | [P8.1024](#p81024-if-n--k-contre-if-n--k--cmpgt--bt-ou-cmpge--bf) (`if (!(n > k))`) |
| adresses de deux champs flottants en r4/r5 permutées dans un calcul `a - b * k` | [P8.1025](#p81025-float-t--a--t---b--k--ordre-des-registres-dadresse) (`t = a; t -= …`) |
| borne de boucle (`sphere_count`) hissée en r14, masque en r7 | [P8.1026](#p81026-borne-de-boucle-lue-dans-le-test--pas-de-locale-n) (pas de locale `n`) |
| `add #34,r5 ; mov.w r5,@rG` puis `jsr` avec le même r5 (pas de relecture de la globale) | [P8.1027](#p81027-affectation-passée-en-argument--fx--v-) (`f(x = v, …)`) |
| `mov.b r0,@(13,r15)` avant `mov.b r0,@(12,r15)` dans une structure locale d'octets | [P8.1028](#p81028-structure-locale-doctets--ordre-des-écritures-du-source) (ordre des écritures) |
| `mov r14,r4` juste avant un `jsr` d'une fonction sans paramètre connu | [P8.1029](#p81029-this-passé-à-une-fonction-qui-lignore--paramètre-inutilisé-dans-le-prototype) (paramètre inutilisé) |
| littéral `0x40C90FD8` (6,283184) dans `atan2f(…) * 65536 / 2π` | [P8.1030](#p81030-2π-écrit-6283184f-0x40c90fd8-et-non-62831855f) (`6.283184f`) |
| `add #4,rN` avant `mul.l` au lieu d'après (reste `n + 4 - q * c`) | [P8.1040](#p81040-locaux-int-et-long-ne-sont-pas-équivalents--int-déplace-le-calcul) (`int` au lieu de `long`) |
| `cmp/pz ; bt ok ; cmp/eq #-3 ; bt ; cmp/eq #-2 ; bt ; cmp/eq #-1` puis les cas dans l'ordre -1, -2, -3 | [P8.1041](#p81041-switch-sur-des-codes-négatifs--chaîne-cmpeq-dans-lordre-inverse-des-cas) (`switch (r) { case -1: … case -2: … case -3: }`) |
| copie de tableau de structures depuis un paquet : registres permutés (base du paquet + 0x20) | [P8.1042](#p81042-pointeur-local-typé-sur-le-paquet--registres-de-la-copie-de-tableau) (`MenuPkt *p = (MenuPkt *)pkt;`) |
| deux mots voisins lus par `add base ; mov.l @r ; mov.l @(4,r)` au lieu de deux `mov.l @(r0,rT)` | [P8.1043](#p81043-copie-dune-structure-de-8-octets--deux-champs-voisins-copiés-ensemble) (structure copiée d'un bloc) |
| `__construct_array(p, ctor, 0, 8, 8)` avec le 5e argument empilé dans une fonction d'envoi | [P8.1044](#p81044-membre-tableau-de-classe-à-constructeur-hors-ligne--__construct_array-dans-le-paquet-local) (tableau `PlyTag tags[8]` dans le paquet) |
| `cmp/eq #1` sur le résultat d'un prédicat `&&` déplié (au lieu de `tst`) | [P8.1045](#p81045-prédicat-déplié-comparé-à-1--cmpeq-1) (`(a == b) == 1`) |
| `mov #1,r0 ; cmp/ge rN,r0 ; movt` pour un retour booléen | [P8.1046](#p81046-retour-booléen--return-1--n-donne-mov-1--cmpge--movt) (`return 1 >= n;`, voir P8.840) |
| `bra boucle ; mov.b …` puis `bra fin ; nop` mort après la branche « non vide » d'une boucle | [P8.1047](#p81047-ifcond-a--else-return--dans-une-boucle--bra-mort-gardé) (`if (!empty()) … else return;`) |
| pointeur recalculé dans la branche `else` (`mov r9,r5 ; add r11,r5`) mais gardé dans la branche `then` | [P8.1048](#p81048-local-déclaré-dans-une-branche--adresse-recalculée-dans-lautre) (local déclaré dans le `if`) |
| `mov.w @(2,r15),r0 ; extu.w r0,r0 ; extu.w r0,r6` avant `jsr` du slot `send` | [P8.1049](#p81049-taille-den-tête-relue--double-extu-w) (`send(&h, h.size)`) |
| dispatcher à table statique locale de pointeurs de méthode (62 copies de 12 octets, garde d'octet) | [P8.1050](#p81050-table-statique-locale-de-pointeurs-de-méthode-observé-non-tenté) (observé) |
| fonctions d'une unité définies plus haut toujours appelées (`jsr`), seules les aides `static inline` dépliées, sur deux niveaux | [P8.1060](#p81060-unité-entière-sans-auto-inline--pragma-auto_inline-off-et-inline_depth2-en-tête) (`auto_inline off` + `inline_depth(2)` en tête) |
| drapeau `local` calculé (`mov #0 ; … mov #1`) puis `tst ; movt ; tst ; bt` | [P8.1061](#p81061-négation-dun-drapeau-local-gardée-dans-une-variable--movt) (`long remote = !local;`) |
| `add rK,r4 ; mov.b @(1,r4)` au lieu de `mov.b @(r0,r4)` pour l'octet 1 d'une entrée de 4 octets | [P8.1062](#p81062-entrée-dun-tableau-de-structures--pointeur-avancé-puis-champ) (`e = page + col; e->id`) |
| sous-commande locale : `mov #26` / `mov #1` écrits puis réécrits avec le vrai code et la taille | [P8.1063](#p81063-sous-commande-locale--constructeur-inline-plat-0x1a1-puis-valeurs) (constructeur inline plat) |
| `exts.b` puis `extu.b` d'un même octet avant un `or` | [P8.1064](#p81064-octet-signé-masqué-par-0xff--extsb-puis-extub) (`d[i] & 0xFF` sur `signed char`) |
| gestionnaire 6x : commande en r14, joueur en r13 | [P8.1080](#p81080-gestionnaire-de-sous-commande--commande-en-r14-joueur-en-r13-paramètre-void-) (`void *arg` converti) |
| `add r4,r3 ; shll2 r0 ; add r0,r3 ; add #72,r3 ; mov.l @r3` (index avant le décalage) | [P8.1081](#p81081-tableau-dun-sous-objet--index-ajouté-avant-le-décalage-du-membre) (`(this + i*4)->slots[0]`) |
| littéral d'une rangée de table (`8C2F2D56` = rangée 1) | [P8.1082](#p81082-rangée-dune-table-à-deux-dimensions-lue-par-son-propre-littéral) (extern par rangée) |
| `mov #26 ; mov.b … mov #61 ; mov.b … mov #k ; mov.b` (en-tête 1A puis 3D puis k) | [P8.1083](#p81083-en-têtes-de-sous-commande-par-constructeurs-en-chaîne-1a1-puis-3d1) (constructeurs en chaîne, `inline_depth(8)`) |
| refus multiples vers un seul `bra ; mov #0` puis `mov #1` | [P8.1084](#p81084-chaîne-de-refus-vers-un-seul-mov-0-puis-mov-1) (`if (A \|\| B …) return 0; return 1;`) |
| `mov r4,r0 ; add #12,r0 ; mov.l @r0,r0 ; and #1` (test de bit) | [P8.1085](#p81085-test-de-bit-par-mov-rar0--add-12r0--movl-r0r0-observé-non-prouvé) (observé) |
| même `mov #k,rN` dans le délai du `bra` de chaque `case` d'un `switch` | [P8.1100](#p81100-constante-posée-dans-chaque-case--seconde-variable-du-switch) (seconde variable par cas) |
| `tst r4,r4 ; bf suite ; jsr all_parents… (r4 nul) ; tst r0,r0 ; bt fin` | [P8.1101](#p81101-p--p-all_parents_unqueued_for_destruction--appel-sur-pointeur-nul) (`p \|\| p->f()`) |
| table de 5 entrées sur la langue, blocs dans l'ordre 0, 1, 4, 2, 3 | [P8.1102](#p81102-switch-de-langue-du-word-select--case-1-default-puis-4-2-3) (`case 1: default:`, puis 4, 2, 3) |
| `mov r12,r0 ; shll r0 ; mov.w r1,@(r0,r13)` pour un indice nul connu | [P8.1103](#p81103-indice-nul-non-replié--n--i--tn--k) (`n = i; t[n++] = k;`) |
| `mov.w @(r0,r13),r4 ; … ; add #-1,r4 ; mov.w r4,@ ; exts.w r4,r0` (décrément d'un compte court) | [P8.1104](#p81104-décrément-dun-compte-court--short-n--c---1-dans-le-test) (`short n = c - 1;`) |
| `fmov frN,@r2` vers `r15+24`, `r15+48`… (aides de sommets dépliées sur la pile) | [P8.1105](#p81105-aides-de-sommets-dépliées-dans-le-rendu-dune-chaîne-observé) (observé) |
| `mov.w @(r0,r4),r3 ; exts.w r3,r1` puis bornes sur r1 et `mov r3,r0` final (valeur non étendue rendue) | [P8.1120](#p81120-valeur-bornée-rendue-telle-quelle--fonction-qui-rend-short) (retour `short`) |
| `fmov @r6,fr0 ; lds r1,fpul ; fneg fr0 ; float fpul,fr1` attendu, `fneg` avant `lds` obtenu (adresse du multiplicateur gardée pour sa remise à zéro) | [P8.1121](#p81121-multiplicateur-négé-dont-ladresse-sert-encore--fneg-avant-la-conversion-impasse) (impasse, `opt_common_subs`) |
| feuille : `cmp/eq #k,r0 ; bt L ; rts ; nop` puis le corps en L | [P8.1122](#p81122-garde-dune-feuille-sur-une-seule-valeur--switch-à-un-cas) (`switch` à un cas) |
| `mov.l lit(0x1000),r0 ; extu.w r0,r0 ; cmp/hs r1,r0` (constante étendue comme un `unsigned short`) | [P8.1123](#p81123-constante-étendue-par-extuw--comparaison-avec-unsigned-short0x1000) (`id <= (unsigned short)0x1000`) |
| `mov #0,rN` juste après un `jsr`, `rN` sert de valeur à `memset` puis d'accumulateur | [P8.1124](#p81124-accumulateur-initialisé-à-0-en-tête--le-0-partagé-avec-memset) (`long t = 0;` en tête) |
| adresse d'une chaîne du pool calculée avant le premier `tst` de la fonction | [P8.1125](#p81125-chaîne-calculée-avant-le-premier-test--locale-const-char--en-tête) (locale `const char *` en tête) |
| deux littéraux `sym` et `sym+8` pour copier deux `Vec2f` voisins (pas `@(8,rN)`) | [P8.1126](#p81126-deux-vec2f-voisins-lus-par-deux-littéraux--deux-globales-distinctes) (deux globales) |
| `mov r5,r12 ; mov r12,r3 ; add #52,r5` avant une copie de structure, résultat d'appel rangé dans r5 (récursion d'arbre) | [P8.1140](#p81140-paramètre-pointeur-post-incrémenté--o--dst-dans-une-récursion-darbre) (`o = dst++`) |
| `mov.w hp,r1 ; mov.w seuil,r0 ; cmp/ge r1,r0` contre `cmp/ge r0,r1` (deux champs `short` comparés) | [P8.1141](#p81141-côté-dune-comparaison-entière--lopérande-écrit-à-gauche-est-lu-en-premier) (côté de la comparaison) |
| copies de `Vec3f` vers la pile en chaîne `mov rA,rB ; add #12,rB` (pas d'offsets depuis r15) | [P8.1142](#p81142-copies-de-vec3f-en-chaîne-vers-un-tableau-local--p--v) (`*p++ = v`) |
| `tst ; bt L0 ; cmp/eq #1 ; bt L1 ; cmp/eq #2 ; bt L2 ; bra M ; mov #0` puis `L0: bra M ; mov #1` | [P8.1143](#p81143-case-0-default-partagés-écrits-en-premier--le-bloc-du-défaut-sert-de-cible-au-tst) (`case 0: default:` en tête) |
| `bra fin ; mov #1,r0` à la fin de chaque branche (pas de `mov #1` commun) | [P8.1144](#p81144-return-1-dans-chaque-branche--bra-fin--mov-1r0-répété) (`return 1;` répété) |
| `tst ; bt E ; x = 1 ; bra S` puis `E: x = 0 ; y = 0xFFFF ; bra fin` puis `S:` la suite | [P8.1145](#p81145-première-écriture-du-cas-vrai-puis-saut--else-terminé-par-return) (`else { …; return; }`) |
| trou de pile inexpliqué entre un tableau de pointeurs et une locale `Vec3f` | [P8.1146](#p81146-trou-de-pile--tableau-local-plus-grand-que-son-usage) (tableau surdimensionné) |
| indice et pointeur de boucle (ou `this` et une locale) en registres échangés, sans forme ordinaire | [P8.1147](#p81147-registres-échangés-sans-forme-ordinaire--trois-impasses-de-tboss1dragon) (impasses) |
| `mov.l lit(base),r5 ; mov.l lit(k),r0 ; add r0,r5` vers une chaîne (k > 127) | [P8.1160](#p81160-chaîne-du-pool-au-delà-de-127--déplacement-en-littéral-tables-de-données-dabord) (tables de données de l'unité définies avant) |
| boucle d'initialisation d'un tableau de structures : adresses de champs hissées sur la pile (`add #-32,r15`, r8..r12 sauvegardés) au lieu de `mul.l` par tour | [P8.1161](#p81161-initialisation-dun-tableau-de-structures--pointeur-local-par-tour) (`n = &tab[i]; n->f = 0;`) |
| compteur d'une boucle dans un `case` permuté avec la base hissée (`r10`/`r11`) | [P8.1162](#p81162-boucle-dans-un-case-imbriqué--compteur-local-au-bloc-du-case) (compteur déclaré dans le bloc du `case`) |
| `fmov fr0,@r5` (0.0f) en tête de quatre `mov.l r14,@rN` (0) : registres des adresses permutés | [P8.1163](#p81163-zéro-flottant-parmi-des-zéros-entiers--lécrire-après-eux) (affectation flottante écrite après les entières) |
| `mov.l lit(base) ; add ; add #24` ou `add lit(0xA0) ; mov.w @(4,r0)` : membre de sous-objet non replié | [P8.1180](#p81180-membre-dun-sous-objet-par-une-aide-inline-qui-rend-son-adresse--décalage-non-replié) (aide inline qui rend `&s->m`) |
| un littéral par ligne d'une table (pas de `add #imm` après la base) | [P8.1181](#p81181-ligne-dune-table-dans-son-propre-littéral--un-symbole-externe-par-ligne) (un `extern` par ligne) |
| gestionnaire 6x : commande en r14, joueur en r13, registres d'impasse | [P8.1182](#p81182-paramètre-void--des-gestionnaires-6x--impasses-de-registres-levées-extension-de-p81080) (`void *arg`) |
| en-tête de sous-commande écrit trois fois (`0x1A/1`, `0x2B/6`, `0x2B/7`) | [P8.1183](#p81183-sous-commande-à-deux-constructeurs--en-tête-écrit-trois-fois) (structure dérivée) |
| deux fois `tst ; movt ; tst ; bt` sur le test « envoyé par moi » | [P8.1184](#p81184-prédicat-inline-appelé-deux-fois--long-remote--local-rendu-par-laide) (aide qui rend `remote`) |
| `cmp/pz ; bt L ; bra st ; mov r4,r0 ; L: cmp/gt ; bf st ; mov r1,r0` | [P8.1185](#p81185-borne-à-deux-côtés-en-if--else-if--bra-fin--mov-r4r0-vers-le-0-partagé) (`if … else if`) |
| vtable écrite `@(24,rN)` dans un destructeur à nom C | [P8.1186](#p81186-destructeur-à-nom-c--vtable-posée-par-une-structure-de-recouvrement) (structure de recouvrement) |
| répartiteur `switch` dont chaque cas fait `jsr` vers un gestionnaire défini plus haut ; table depuis 0 (`cmp/pz`) | [P8.1200](#p81200-répartiteur-vers-des-fonctions-définies-plus-haut--pragma-inline_depth0-et-case-0) (`inline_depth(0)`, `case 0: break;`) |
| fonction dépliée dont l'appel interne reste un `jsr` alors que l'appelée est définie plus haut | [P8.1201](#p81201-dépliage-sur-un-seul-niveau--pragma-inline_depth1-ou-2-autour-de-lappelant) (`inline_depth(1)` ou `(2)`) |
| adresse d'un sous-champ en deux temps `add rK,rN ; add #12,rN`, gardée en registre | [P8.1202](#p81202-adresse-dun-sous-champ-en-deux-additions--méthode-inline-qui-rend-flags) (méthode inline `&flags`) |
| petite fonction définie plus haut, appelée par `jsr` dans un appelant qui déplie d'autres aides | [P8.1203](#p81203-garder-un-jsr-vers-une-petite-fonction-définie-plus-haut--pragma-auto_inline-off-autour-de-sa-définition) (`auto_inline off` autour de sa définition) |
| `fsub ; fcmp/gt ; bf.s L ; fmov frN,@rM` (écriture du champ dans le délai, sans relecture) | [P8.1204](#p81204-décrément-flottant-testé--if-f---10f--00f) (`if ((f -= 1.0f) < 0.0f)`) |
| champ flottant chargé dans fr15 **avant** le `jsr njSin`, multiplié au retour | [P8.1205](#p81205-champ-flottant-lu-avant-un-appel--locale-float-s--p-champ) (locale `float s = p->champ;`) |
| aide inline à `cmp/pz ; movt` seule, mais `cmp/pz ; bt ; bra ; mov #0 ; mov #1` une fois dépliée | [P8.1206](#p81206-booléen-dépliage--if-x--0-return-0-return-1-dans-laide) (`if (x < 0) return 0; return 1;`) |
| corps d'une fonction à `Vec3f` par valeur recopié dans l'appelant, une case de pile par argument (trois vecteurs) | [P8.1220](#p81220-fonction-à-arguments-structure-par-valeur--copie-inline-explicite) (copie `inline`) |
| `movt r0 ; cmp/eq #1,r0 ; bt` après un prédicat `cmp/eq #2 ; movt` | [P8.1221](#p81221-prédicat-long-comparé-à-1--cmpeq-1-après-movt) (`is_npc() != 1`) |
| `add r1,r0 ; mov.l @r0,r4 ; add #-1,r4 ; mov.l r4,@r0` puis `@r0` réécrit plus loin | [P8.1222](#p81222-décrément-dun-champ-réécrit-plus-tard--long-f----champ) (`long f = --champ;`) |
| deux flottants permutés (fr13/fr14) entre une distance et un rayon élevé au carré | [P8.1223](#p81223-ordre-des-instructions-flottantes--la-distance-avant-le-rayon) (calcul de `d` avant `r`) |
| `mov.b ; extu.b` passé une fois ; `x - 34` passé sans nouvelle extension | [P8.1224](#p81224-paramètre-unsigned-char--une-seule-extension-chez-lappelant) (paramètre `unsigned char`) |
| copie de `r4` dans un registre sauvegardé retardée, registres décalés d'un cran | [P8.1225](#p81225-paramètre-typé-contre-void--et-locale-convertie) (paramètre typé, pas de locale convertie) |
| `cmp/eq r1,r0` ou `cmp/eq r0,r1` entre un résultat d'appel et une globale pointeur | [P8.1226](#p81226-ordre-des-opérandes-de-cmpeq--type-de-la-comparaison-et-locale) (comparaison de pointeurs, locale) |
| même affectation globale en fin de deux branches, la première sort par `bra` après la seconde | [P8.1227](#p81227-affectation-recopiée-dans-les-deux-branches) (écrite dans chaque branche) |
| `bra fin ; mov #0,r0` (retour 0) rangé après le corps d'un `else`, ou `fldi0` après tout le corps | [P8.1228](#p81228-retour-0-écrit-en-dernier--if-ok----else-return-0) (`else return 0;` en dernier) |
| `mov.w @rP,r0 ; exts.w r0,r1 ; cmp/eq rM1,r1` puis `mov r1,r0 ; and #1` (drapeau lu une fois, -1 gardé en long) | [P8.1240](#p81240-en-tête-short-lu-dans-une-locale-long) (`long f; while ((f = *p) != -1)`) |
| `cmp/eq #1 ; bt L ; cmp/eq #2 ; bt L ; bra défaut` au lieu de `add #-1 ; cmp/hs` | [P8.1241](#p81241-deux-valeurs-testées-par-un-switch) (`switch` à deux `case`) |
| deux constantes hissées (r8/r14) permutées dans une boucle de drapeaux | [P8.1242](#p81242-littéral-non-signé-et-registre-de-la-constante-hissée) (`f \|= 0x2000U`) |
| `bf.s fin ; mov.l @(48,r3),r3` puis valeur chargée avant `shll2` de l'indice | [P8.1243](#p81243-pointeur-chargé-avant-le-test-intérieur) (locale pointeur avant le `if`) |
| `stc sr,r1 ; and lit(FFFFFF0F) ; or lit(F0) ; ldc r1,sr` | [P8.1244](#p81244-set_imask-du-sdk-en-asm-inline) (`set_imask` en `asm` inline, Sh4.h) |
| `jsr heap_alloc ; tst r0,r0 ; bf.s ; mov r0,r14 ; bra .` puis `tst r0,r0 ; bt` avant le constructeur | [P8.1245](#p81245-operator-new-de-classe-qui-bloque-si-lallocation-échoue) (`if (!p) for (;;) ;`) |
| incrément du pointeur dans le délai de chaque `bra` de sortie de branche | [P8.1246](#p81246-incrément-écrit-dans-chaque-branche) (`dst++` par branche) |
| littéral `T + k` chargé tel quel, sans `add #k`, pour un tableau ou une structure par valeur dans une table globale | [P8.1260](#p81260-sous-tableau-dune-table-globale--symbole-propre-à-son-adresse) (symbole propre) |
| `cmp/gt rB,rA` (registre du premier opérande source en second) entre deux locales `short` | [P8.1261](#p81261-comparaison-de-deux-locales--b--a-contre-a--b) (`b < a`) |
| maximum de trois valeurs réévalué (`cmp/gt` répétés) puis un seul `exts.w` du résultat | [P8.1262](#p81262-maxmaxa-b-c-en-macro--résultat-dans-une-locale-long) (macro, locale `long`) |
| élément de tableau membre gardé dans r11 à travers une allocation, après une écriture par lui | [P8.1263](#p81263-élément-relu-après-une-écriture--locale-gardée-à-travers-new) (locale) |
| constante -1 partagée par une comparaison et une écriture d'octet ; décalages de sous-structure non repliés | [P8.1264](#p81264-aide-inline-de-sous-structure-à-paramètre-signed-char--constante-1-partagée) |
| table de sauts depuis 0 (`cmp/gt` + `cmp/pz`) sur `f & 0xF` d'un champ `unsigned long` | [P8.1265](#p81265-switch-sur-f--0xf-dun-champ-non-signé--long-f--0xf-et-case-0-vide) (`(long)f & 0xF`, `case 0:`) |
| `tst #k,r0 ; movt r0 ; tst r0,r0` contre `and #k,r0 ; tst ; movt` | [P8.1266](#p81266-prédicat-inline--x--k-contre-x--k--0) (`!(x & k)`) |
| paramètre passé `mov r0,r5` après `mov.w`/`mov.b`, sans `exts` | [P8.1267](#p81267-paramètre-short-ou-signed-char--pas-dextension-chez-lappelant) (paramètre `short` / `signed char`) |
| `mov.l #off_prev,r4 ; mov r4,r0` : état précédent lu avant l'état courant, décalage gardé en r4 | [P8.1268](#p81268-mémorisation-de-létat-précédent--précédent-lu-en-premier-observé-non-prouvé) (observé, non prouvé) |
| `mov #-16,rK ; mov rK,r1 ; and rV,r1 ; cmp/eq rK,r1` | [P8.1280](#p81280-masque--0xfffffff0-comparé-à--16--constante-partagée-dans-un-registre) (`== -16`) |
| constructeur dérivé : base dépliée mais `jsr` vers l'aide de la base ou `operator new` | [P8.1281](#p81281-constructeur-dérivé-hors-ligne--la-base-est-dépliée-son-aide-ne-lest-quavec-inline_depth2) (`inline_depth(2)` local) |
| `switch` à table : bloc des petites valeurs rangé en dernier, ou entrées vides vers la fin | [P8.1282](#p81282-switch-à-table--blocs-dans-lordre-du-source-le-dernier-tombe-vers-rts) (ordre des `case`, `case` vides) |
| `tst r0,r0 ; bt L ; bra autre ; nop` | [P8.1283](#p81283-switch-x--case-0--break-default---sur-une-globale--tst--bt--bra--nop) (`switch` à `case 0` et `default`) |
| `bra fin ; nop` en fin de branche, ou `bra` qui saute le `mov r14,r0` partagé | [P8.1284](#p81284-branche-courte-terminée-par-return--saut-vers-lépilogue-délai-propre) (`return;` dans la branche) |
| `fmov @r2,fr1 ; fadd` sur un champ de quadrilatère juste écrit | [P8.1285](#p81285-rectangle--qx2--qx1--w-relit-le-champ-écrit) (`q.x2 = q.x1 + w`) |
| `cmp/pl r0 ; bt` sur un compteur `short` | [P8.1286](#p81286-n--0-contre-n--1--cmppl-contre-mov-1--cmpgt) (`<= 0`) |
| `tst #1,r0 ; movt r0 ; tst r0,r0` (booléen d'accesseur) | [P8.1287](#p81287-accesseur-f--1-contre-f--1--0--tst-1--movt-contre-and-1--tst--movt) (`!(f & 1)`) |
| constantes d'un petit agrégat local chargées par `mova` une à une | [P8.1288](#p81288-agrégat-local-a-b--copie-depuis-les-données--champs-écrits-un-à-un--mova) (champs écrits un à un) |
| deux tampons de pile échangés | [P8.1289](#p81289-deux-vecteurs-locaux--le-premier-déclaré-prend-ladresse-haute) (ordre de déclaration des locales) |
| `mov.w @(2,rC),r0` (identifiant) dans le délai du test du drapeau local, puis `tst r3 ; bf` | [P8.1300](#p81300-drapeau--commande-locale--par-aide-inline--movw-2rcr0-dans-le-délai) (Drapeau « commande locale » par aide inline) |
| zéros flottants écrits de droite à gauche, adresse `+0x3A0` chargée après les écritures entières | [P8.1301](#p81301-zéros-flottants-en-chaîne--a--b--c--00f) (Zéros flottants en chaîne) |
| un mot copié par `add rK,rP ; mov.l @rX` / `mov.l r4,@r6` parmi des copies de structures | [P8.1302](#p81302-copie-dun-mot-par-structure-de-4-octets--adresses-par-add) (Copie d'un mot par structure de 4 octets) |
| historique `(x, z)` : base `lit(0x630)`, `shll2 ; shll` de l'indice, x et z lus avant les écritures | [P8.1303](#p81303-historique-x-z--base-0x630-et-coordonnées-lues-avant-les-écritures) (Historique `(x, z)`) |
| deux envois 6x identiques : premier en `@r15`, second en `@(4,r15)` | [P8.1304](#p81304-deux-envois-identiques--la-variable-de-laide-inline-va-en-bas-de-pile) (Deux envois identiques) |
| `mov rP,r4` avant l'appel d'une fonction dont le corps ne lit pas r4 | [P8.1305](#p81305-mov-rpr4-avant-lappel-dune-fonction--sans-paramètre) (`mov rP,r4` avant l'appel d'une fonction « sans paramètre ») |
| paramètre borné en r6 puis `mov r6,r14` tardif ; autre branche `exts.w r0,r14` | [P8.1306](#p81306-emplacement-déquipement--locale-distincte-du-paramètre) (Emplacement d'équipement) |
| bornage `0..199` dans r5 puis `mov r5,r11` (copie après la borne) | [P8.1307](#p81307-bornage-par-aide-inline--le-paramètre-est-borné-dans-r5-puis-copié) (Bornage par aide inline) |
| `jsr` vers une aide `static inline` appelée au troisième niveau (inline_depth(2)) | [P8.1308](#p81308-profondeur-dinline-2--une-aide-appelée-au-troisième-niveau-reste-un-jsr) (Profondeur d'inline 2) |
| `switch` : `cmp/hi`/`cmp/hs` obtenus, `cmp/gt`/`cmp/ge` attendus | [P8.1309](#p81309-switch-sur-une-valeur-non-signée--cmphi--locale-long-pour-cmpgt) (`switch` sur une valeur non signée) |
| gardes mémoire basse répétées, r1/r3 permutés après un appel | [P8.1310](#p81310-gardes-mémoire-basse-répétées--aide-inline-registres-neufs-à-chaque-garde) (Gardes mémoire basse répétées) |
| multiplicateur flottant lu et remis à zéro par le même `@r6`, fr0/fr1 permutés | [P8.1311](#p81311-multiplicateur-détat-relu-et-remis-à-zéro--pointeur-float--local) (Multiplicateur d'état relu et remis à zéro) |
| `subc r12,r12 ; add #1,r12 ; mov r12,r0` en fin de fonction (résultat en registre sauvegardé) | [P8.1312](#p81312-résultat-booléen-final-dans-un-registre-sauvegardé--ok----0-return-ok) (Résultat booléen final dans un registre sauvegardé) |
| `rts ; mov #1,r0` puis `bra test ; nop` mort avant le corps d'une boucle (retour anticipé sur pointeur nul) | [P8.1320](#p81320-test-de-nullité-sur-le-membre-puis-copie--bra-mort-après-le-retour-anticipé) (`if (data == 0) return 1; p = data;`) |
| zéros des locaux écrits `@r15`, `@(4)`, `@(8)` alors que le premier déclaré est à `@(8)` | [P8.1321](#p81321-locaux-sur-la-pile--adresse-par-déclaration-écriture-par-affectation) (`long x, y, n; n = 0; y = 0; x = 0;`) |
| `mov.b ; exts.b ; extu.b` (octet d'une chaîne élargi) | [P8.1322](#p81322-octet-dune-chaîne-élargi--s--0xff-contre-unsigned-char-s) (`*s++ & 0xFF`) |
| `add #0x430 ; add #16` puis `mov.w r,@(2,r3)` au lieu d'un déplacement replié `0x440` | [P8.1323](#p81323-pointeur-sur-une-structure-imbriquée--le-décalage-nest-pas-replié) (pointeur local sur le sous-objet) |
| `add #-k ; mov #n,r0 ; cmp/hs rX,r0` (intervalle `k..k+n`) | [P8.1324](#p81324-intervalle-par-soustraction-non-signée--unsigned-longx---k--n) (`(unsigned long)(x - k) <= n`) |
| `and #m,r0 ; tst r0,r0 ; movt r0 ; tst r0,r0` contre `tst #m,r0 ; movt` | [P8.1325](#p81325-aide-inline-f--m--0-contre-f--m) (`return (f & m) == 0;`) |
| deux blocs `mov #0,r0` en fin de `switch` : `bra fin ; mov #0` (défaut) et `mov #0` (échecs) | [P8.1326](#p81326-switch-à-défaut-explicite-et-retour-final--deux-blocs-de-retour-0) (`default: return 0;` puis `return 0;`) |
---

## 1. Identification

### P1.1 mwshc ou SHC ?

L'image contient deux compilateurs : **mwshc** pour le cœur du jeu (`8C010000–8C26C140`, hors
îlots), **Hitachi SHC** pour le SDK Katana (`8C34D000–8C420000`) et les îlots du texte du jeu
(libc Hitachi `8C12B44C–8C12FC24`, PPP/TCP d'ACCESS et dictionnaire kana-kanji `8C1F30F8–8C206350` (début avancé en phase 13, [59](59-bounds-units-names.md) §4), Dricas, divers ;
[07](07-compiler.md) famille 3). Les deux sauvegardent r14 en premier : ce critère ne les sépare
pas. Ceux-ci les séparent :

| Indice | mwshc (cœur) | SHC (SDK, îlots) | Source |
|---|---|---|---|
| Alignement des débuts de fonction | 4 octets (11 731 / 11 732), demi-mot nul de remplissage | 2 octets (≈ 35 % des débuts ≡ 2 mod 4) | [07](07-compiler.md) F3 |
| Registres flottants sauvegardés | **avant** les entiers (559 / 560) | après (9 / 14) | [07](07-compiler.md) F1 |
| Division et modulo | `__l_divs`/`__l_divu`/`__l_mods`/`__l_modu` (8C18ECD0…), arguments **r4, r5** (498 appels) | routines Hitachi, arguments **r1, r0** (297 appels) | [07](07-compiler.md) F2, `runtime_lib.c` |
| Appels | `mov.l lit(fn),rN ; jsr @rN` ; **aucun `bsr`** dans les 2 882 fonctions prouvées | `bsr` fréquent | mesure de ce guide |
| `tst #imm,r0` | **aucun** dans les fonctions prouvées (mwshc écrit `and #imm,r0 ; tst r0,r0`) | fréquent | mesure de ce guide |
| Literal pool 16 bits (`mov.w @(disp,pc)`) | 0 dans les fonctions prouvées ; 7 fonctions sur 11 247 dans tout le cœur (probablement des mots de pool mal décodés) | 1 457 fonctions sur 5 374 | mesure de ce guide |
| `fschg` (transferts 64 bits) | **0** dans le cœur | 681 occurrences dans les corps de fonctions SHC | mesure de ce guide |
| `braf` | 0 hors îlots (les 26 `braf` de l'objdump brut du cœur sont des mots de pool ; 2 vrais, dans PPP) | présent | mesure de ce guide |
| Pointeur de cadre `mov r15,r14` | seulement dans le runtime `MSLRuntimeDC.LIB` (8C18D…) | présent | [07](07-compiler.md) F1, F4 |
| Destructeurs | drapeau `short` en r5, `exts.w r5 ; cmp/pl`, renvoie `this` (1 118 / 1 150) | aucun destructeur SHC identifié | [07](07-compiler.md) F4 |

- **Preuve** : le compilateur est prouvé par `item_count.cpp` (première correspondance à
  l'octet) et par toute la suite. Les colonnes « mesure de ce guide » viennent d'un balayage des
  corps de fonctions de `symbols/functions.csv` (script ad hoc, non versionné ; les corps
  incluent parfois des pools, d'où un bruit faible). Le reste est **observé** ([07](07-compiler.md)).
- **Piège** : le texte du jeu contient aussi la libc Hitachi. Un `_strncpy` ou un `_memset` appelé
  par le cœur est du code SHC lié tel quel ([07](07-compiler.md) §2d). Ne pas en déduire le
  compilateur de l'appelant.

### P1.2 Prologue

```text
8c0e76d4: mov.l  r14,@-r15        ! registres sauvegardés : r14 d'abord, ordre décroissant
8c0e76d6: mov.l  r13,@-r15
8c0e76d8: mov    r5,r14           ! copie d'un paramètre entrelacée avec les sauvegardes
8c0e76da: sts.l  pr,@-r15         ! pr après les registres entiers
8c0e76dc: mov    r4,r13           ! this dans un registre conservé
```

- **Ordre complet** : `fmov frN,@-r15` (fr15 d'abord), puis `mov.l r14…r8,@-r15`, puis
  `sts.l pr,@-r15`, puis `add #-n,r15` pour les locaux. Exemple complet : 8C011434 (`fr15, fr14,
  fr13, r14 … r8, pr`, puis `add #-12,r15`).
- **Entrelacement** : mwshc glisse les copies de paramètres (`mov r4,r14`) entre les
  sauvegardes. On ne peut donc pas lire « fin du prologue » au premier `mov` ordinaire.
- **Feuille ou fonction sans registre conservé** : aucune sauvegarde, ou `sts.l pr,@-r15` seul
  quand la fonction appelle sans rien garder (8C077D28).
- **Niveau** : identique de `-O2` à `-O4`.
- **Ghidra** : rien de visible ; les sauvegardes disparaissent du C.
- **Preuve** : **prouvé** (`item_count.cpp` 8C0E76D4, `units/TItemEffLavis.cpp` 8C1C666C pour
  `fmov fr15,@-r15` avant `mov.l r14,@-r15`, `units/TItemWpnCane.cpp`… : toute fonction prouvée
  reproduit son prologue).

### P1.3 Épilogue et sorties multiples

```text
8c0e7702: mov    #0,r0            ! return 0
8c0e7704: lds.l  @r15+,pr         ! épilogue unique
8c0e7706: mov.l  @r15+,r13
8c0e7708: rts
8c0e770a: mov.l  @r15+,r14        ! dernier dépilement dans le délai de rts
```

- **Avec cadre** : `add #n,r15`, `lds.l @r15+,pr`, dépilements dans l'ordre inverse, le dernier
  dans le délai de `rts`. Les autres sorties y vont par `bra`, souvent avec la valeur de retour
  dans le délai (`bra 8c0e7704 ; mov #1,r0`, 8C0E76FE).
- **Sans cadre** (feuille) : chaque `return` peut devenir son propre `rts` (trois `rts` dans
  `get_player_by_id`, 8C021EF8 : `rts ; mov #0,r0` deux fois, puis `rts ; nop`).
- **Valeur de retour** : souvent dans le délai de `rts` (`rts ; mov r1,r0` en 8C0E7648 ;
  `rts ; mov r4,r0` pour un constructeur, 8C033114).
- **Preuve** : **prouvé** (`item_count.cpp`, `player_handlers.cpp`, `tobject.cpp`).

### P1.4 Fonctions triviales

`rts ; nop` (méthode vide) et `rts ; mov #0,r0` (`return 0`) font 4 octets. Elles sont si
nombreuses (707 et 34 dans les familles) qu'elles se prouvent en famille.

- **Source** : `void C::vNN() {}` ; `long C::vNN() { return 0; }`.
- **Pas de fusion** : chaque classe qui redéfinit une méthode vide a sa propre copie de
  `rts ; nop`. Le slot 15 de `vt8C2735A0` a 46 implémentations distinctes, dont 45 vides
  (`TOKey_v15` 8C0823A0, `TOMonumentAncient02_v15` 8C0F235C…). Une redéfinition vide est donc
  une vraie redéfinition dans la source, pas un héritage ([42](42-slot-names.md)).
  **Observé, non prouvé** (pas d'essai d'édition de liens).
- **Preuve** : **prouvé** (`families_p9.cpp`, représentants écrits à la main dans
  `units/vt8C26C7FC.cpp`).

### P1.5 Literal pools et constantes

```text
8c021ef8: mov.l  0x8c021f18,r0    ! lit(0x0000FFFF) : 0xFFFF ne tient pas dans un #imm8 signé
8c021efa: cmp/eq r0,r4
…
8c021f14: nop
8c021f16: .word 0x0000            ! remplissage pour aligner le pool sur 4
8c021f18: .word 0xffff, 0x0000    ! le pool
8c021f1c: .word 0xd92c, 0x8c42    ! lit(8C42D92C) = &player_array
```

- **Règle** : une constante qui tient dans un immédiat 8 bits signé est un `mov #imm,rN` (de
  -128 à 127 : `mov #-1`, `mov #104`). Toute autre constante, adresse comprise, est un mot de
  32 bits lu par `mov.l @(disp,pc),rN`. mwshc **n'utilise jamais** de pool 16 bits (`mov.w
  @(disp,pc)`), même pour 0xFFFF ou 0x144 (voir P1.1).
- **Placement** : un pool unique après le dernier `rts` de la fonction, aligné sur 4 (un
  `.word 0x0000` avant si besoin). Un pool au milieu est rare et suit un `bra` (11 cas,
  [07](07-compiler.md) F3). Le pool est lu en ordre croissant de première utilisation, mais
  mwshc réordonne les chargements ([24](24-matching.md) : l'ordre des écritures du source est
  conservé, pas celui des chargements de littéraux).
- **Constantes flottantes** : voir P6.2.
- **Ghidra** : avec les blocs `r-x` de `SetupMemory.java`, les littéraux sont lus comme
  constantes ([02](02-memory-map.md)) : `THeap_heap_alloc(obj_heap,0x234)`.
- **Preuve** : **prouvé** (toutes les fonctions comparent leur pool ; `xfail_u16_minus1.cpp` montre
  le passage de `mov #-1` à `mov.l lit(0xFFFF)`).

### P1.6 Alignement des fonctions

Chaque fonction du cœur commence sur une adresse multiple de 4. Entre `rts ; slot` et la
fonction suivante, on trouve 0 ou 1 demi-mot `0x0000`, jamais plus (8C0E764E, 8C0E76A6). Ce
remplissage ne marque **pas** les frontières d'unités de traduction ([22](22-translation-units.md)
§4).

- **Corollaire** : un « début de fonction » ≡ 2 mod 4 dans le cœur est un faux début (P7.4).
- **Preuve** : **prouvé** (les comparaisons couvrent le remplissage) et **observé** sur tout le cœur
  ([07](07-compiler.md) F3).

### P1.7 Pool de chaînes `@stringBase0`

mwshc range **toutes les chaînes littérales d'une unité de traduction** dans un seul bloc,
`@stringBase0`, dans l'ordre où elles apparaissent dans le source (données comprises). Une
chaîne est adressée par la base, plus un déplacement :

```text
8c0ef722: mov.l  0x8c0ef75c,r4    ! lit(8C314870) = @stringBase0 de l'unité TODoorAncient01
8c0ef724: mov.l  @(r0,r1),r0
8c0ef726: add    #81,r4           ! "fe_obj_o_door01g.pvm" = base + 81
```

Le bloc en 8C314870 contient, collées et sans alignement : `fe_obj_o_door01l.nj`,
`fe_obj_o_door01l.njm`, `bm_fe_obj_o_door01l.bml`, `TODoorAncient01`, `fe_obj_o_door01g.pvm`.

- **Source** : les chaînes doivent être déclarées dans l'ordre du pool de l'image, y compris
  celles qui ne servent qu'à initialiser des données (`const char *door01_files[] = {…,
  "TODoorAncient01"};`), sinon tous les déplacements changent.
- **Variante** : `add #k` ne dépasse pas 127. Au-delà, mwshc ajoute un littéral (non relevé ici).
  Certaines unités ont des chaînes **non regroupées, alignées sur 4** (`areas_8C256A18`) : on les
  déclare `extern` avec `@sym` ([31](31-units-2.md)).
- **Usage pour la décompilation** : deux fonctions qui chargent la même base sont dans la même
  unité ; deux bases différentes signifient deux unités (indice `pool` de
  [22](22-translation-units.md), le plus fiable).
- **Ghidra** : la base + déplacement est résolue en une chaîne au milieu du bloc
  (`s_fe_obj_o_door01g_pvm_8c3148c1`).
- **Chaînes identiques fusionnées** (phase 15, [70](70-units-8.md)) : une même chaîne écrite deux
  fois dans l'unité (nom d'une texture dans une table de données, puis nom du fichier PVM dans une
  fonction) n'occupe qu'une entrée du pool : `"ed_128al", "ed_512kabe_C"` puis
  `load_texture_prs_pvm("ed_512kabe_C", …)` donne `add #9` (8C221834, unité `str_ed_128al`). Le
  pool de l'image `ed_128al\0ed_512kabe_C\0` le montre : aucune troisième chaîne.
- **Preuve** : **prouvé** (`units/TODoorAncient01.cpp` 8C0EF6E8 ; phase 15 : `units/str_ed_128al.cpp`
  8C221834 pour la fusion, `units/TODoorAncient08.cpp`, `TODoorAncient09.cpp`, `TOKeyAncient03.cpp`
  pour le nom du PVM à +78 et +63) ; **contre-épreuve** `xfail_p8_string_pool.cpp` (autre ordre :
  `add #61` au lieu de `add #81`).

- **Pool reconstitué par les données** (phase 19, [87](87-units-12.md)) : quand une fonction
  référence `@stringBase0 + k`, les chaînes qui précèdent viennent souvent des **données** de
  l'unité (nom de classe, libellés de menus, listes de valeurs). Les déclarer dans l'ordre
  (`const char *nom = "TPlyPKEditor"; const char *liste[] = {"ON", "OFF", 0}; …`) redonne le bon
  `k` ; les chaînes identiques sont fusionnées (`units/TPlyPKEditor.cpp`, `units/gap_8C218544.cpp`).

### P1.8 Ordre des fonctions et des données dans une unité

- **Fonctions** : l'ordre de l'image est l'ordre du source. Une petite fonction **définie avant**
  son appelant dans la même unité est inlinée (P3.9). D'où l'ordre fréquent « l'appelée suit son
  appelant » (8C0DB27C puis 8C0DB294). Une appelée inlinée dans l'image alors qu'elle est définie
  avant prouve la même unité. Inversement, un appel non inliné vers une fonction définie juste
  avant trahit une autre unité (`areas_8C122EC8_boss02`, [31](31-units-2.md)).
- **Données** : l'éditeur de liens garde l'ordre des objets dans `.text` et dans chaque section de
  données. Entre deux unités, l'ordre des données suit donc celui du texte
  ([22](22-translation-units.md) V0 et V4). Dans une unité, l'ordre des **vtables** n'est pas
  systématique (inverse des constructeurs en 8C26C6A0→8C26C764, direct pour les `TItemWpn*`).
  Phase 21 : quatre unités à classes locales rangent leurs vtables **dans l'ordre inverse** du
  code de leurs classes. De Rol Le : code 8C27BE04 (dtor 8C1762FC), 8C27BDE8 (8C176448), 8C27BDCC
  (8C1768D4), 8C27BDB0 (8C176CF0) → vtables décroissantes. Lobby : code `TLobbyBall` (8C240D7C),
  `TLobbyGoalRocket` (8C2424E4), `TLobbyGoal` (8C242828) → vtables 8C2845C4 > 8C28458C >
  8C284570. `TObjHotEyeLine` : 8C24CF9C, 8C24D534, 8C24D878 → 8C2881A0 > 8C288184 > 8C288168.
  `TEffStarLight2D` : `Child` (8C250FC0), `2D` (8C251290), 8C2883EC (8C251688), `_Base`
  (8C251834) → 8C288424 > 8C288408 > 8C2883EC > 8C2883AC. Lecture : dans une unité, la vtable
  la plus haute est souvent celle de la classe dont le code vient en premier ; à vérifier unité
  par unité (contre-exemple `TItemWpn*`). **Observé** ([95](95-classes-slots-5.md)).
- **Initialiseurs statiques** : un `__sinit_*` par unité qui a des objets globaux, rangés dans une
  petite section de code au milieu de `.rodata` (`8C28D390–8C28FAE4`), listés par `__sinit_table`
  (8C28FB30) dans l'ordre de l'édition de liens (P4.18).
- **Preuve** : ordre des fonctions **prouvé** (`xfail_definition_order.cpp`, toutes les unités
  `@unit`) ; ordre des données **observé** ([22](22-translation-units.md)).
- **Piège (phase 13, [59](59-bounds-units-names.md))** : une preuve compare **fonction par
  fonction**, chacune à son `@addr`. Elle ne prouve ni que l'unité est contiguë, ni qu'elle
  s'arrête à sa dernière fonction. Trois `rts ; nop` rangés dans une fiche de données (8C167450,
  8C167498, 8C16749C) encadrent et coupent l'unité prouvée `vt8C27B3E8.cpp` (8C167454..8C1674B0)
  sans la faire échouer. Une méthode de la même classe définie juste après une unité prouvée et
  appelée par elle (`TWindowRoom_draw_frame` 8C1CC05C après `TWindowRoom.cpp`) appartient
  probablement au même fichier. « Unité complète » dépend donc de la liste des fonctions de
  l'export. **Observé** ; **essai** : les trois fonctions vides ajoutées à `vt8C27B3E8.cpp`
  donnent 7/7 MATCH (cohérence seulement : une fonction vide passe toujours).

### P1.9 Assembleur à la main dans le cœur : `ocbp`, `clrt ; bf`

```text
8c21a4c0: mov.l  lit(42414B00),r1   ! valeur chargée… jamais comparée
8c21a4c2: mov.l  lit(A00007C0),r0
8c21a4c4: mov.l  @r0,r2
8c21a4c6: shlr8  r2
8c21a4c8: shll8  r2                 ! r2 = *p & ~0xFF
8c21a4ca: clrt                      ! T = 0 à la place d'un cmp/eq r1,r2
8c21a4cc: bf     fin                ! donc toujours pris : le reste est mort
…
8c21a4de: mov.l  @r1+,r0 ; mov.l r0,@r2 ; dt r3 ; bf.s ; add #4,r2   ! copie de 0xC00 mots
8c21a4ec: ocbp   @r2 ; dt r1 ; bf.s ; add #32,r2                     ! purge du cache
```

- **Source** : aucune construction C de mwshc ne produit `ocbp` (instruction de cache) ni un
  `clrt` suivi d'un `bf` sans comparaison. La fonction est de l'**assembleur** (ou de
  l'assembleur en ligne) placé dans le texte du jeu, désactivé à la main : la comparaison a été
  remplacée par `clrt`, le saut est toujours pris. Ici `system_restore_bios_vectors_disabled`
  (8C21A4C0, appelée par `system_init`) recopierait les vecteurs d'appels système de
  `A0001000` vers `8C001000`.
- **Ghidra** : le corps décompilé est vide (`void f(void) {}`) car le saut toujours pris rend
  tout le reste inaccessible ; la taille (56 octets) trahit le code mort.
- **Usage** : `ocbp`/`ocbi`/`ocbwb`, `clrt ; bf` sans test, ou une boucle `dt` copiant des mots
  vers une adresse fixe : ne pas chercher de source C, garder la fonction hors des preuves.
- **Preuve** : **observé** (8C21A4C0). **Essai** `DIFF` : la version C
  `if ((*(u32 *)0xA00007C0 & 0xFFFFFF00) == 0x42414B00 && *(u8 *)0xA00007CE == 0x30)` suivie
  d'une boucle de copie (`-O4`) donne `cmp/eq r0,r1`, `extu.b`, `cmp/eq #48,r0` et une boucle
  `tst ; bf` sans `dt`, et aucun `ocbp` (phase 12, lecteur L, [47](47-analysis-names-6.md) suite).

### P1.10 Fonctions atteintes seulement par une table de données

```text
8c08e128: .word 0x0080 ; .word 0x0000   ! fin du pool de la fonction précédente
8c08e12c: mov.l  lit(8C47A8C8),r0       ! début : aucune instruction n'y saute
8c08e12e: sts.l  pr,@-r15
8c08e130: mov.l  @r0,r4                 ! r4 = g
8c08e132: mov.l  lit(8C18E370),r0       ! __dla
8c08e134: jsr    @r0 ; nop          ! delete[] g
8c08e138: mov.l  lit(8C47A8C8),r1 ; mov #0,r0 ; mov.l r0,@r1   ! g = 0
```

Le mot `8C08E12C` est rangé en 8C2FAA90, dans une table `{8C08BB70, 8C08E0D4, 8C08E12C,
8C08E09C}` de `.data`. Aucun `jsr`, `bsr` ni littéral de code ne vise la fonction.

- **Source** : une fonction (souvent `static`) dont seule l'adresse est prise dans un
  initialiseur de données : `{init, run, release}` de ressources, fiches d'éditeurs
  `{create, f1, f2, f3}` (8C2FAAD0, chaîne `TEditorCtrl` en 8C2FAB20). Corps fréquents : libérer
  une globale (`njReleaseTexture(*g); syFree(*g); *g = 0;`, 8C135508), `if (g) delete g;`
  (8C087448, 8C1AFC30), appel terminal `jmp ; mov #1,r5` vers un destructeur avec drapeau
  (8C107728), ou méthode vide `rts ; nop` (8C263DD0, 8C167498).
- **Forme** : alignée sur 4, juste après `rts ; slot` (ou `jmp`), le pool et un éventuel
  `.word 0x0000` ; prologue normal (P1.2), entrelacé avec un premier littéral.
- **Ghidra** : rien. Les octets restent non désassemblés ou collés au corps précédent, car
  l'analyse ne suit pas les mots des blocs de données. La règle `data` de
  `tools/function_bounds.py` les crée : 407 débuts (phase 13). Garde-fous : alignement, fin de
  fonction juste avant, pas un littéral ni une table de pointeurs, entrée plausible (P1.1, P1.2).
  Les faux candidats sont des valeurs rondes (8C0B0000) et des adresses de retour gardées en
  `.bss` (8C01BBF6, après un `jsr`).
- **Unités** : ces fonctions peuvent tomber au milieu d'une unité prouvée (P1.8, piège).
- **Lecture (phase 16, [74](74-game-residue.md))** : les tables `{chargement, libération}` sont
  des suites de paires à indices pair / impair (ressources communes 8C313BF0 et 8C31BC48, zone
  8C31D7B0, ville 8C31D750, objets 8C2F7F78.., ennemis 8C2FA494.., effets photon 8C3231DC, système
  d'objets 8C322A58 / 8C322A90, modes frontaux 8C334B84) ; la table des modes 8C2EECB0 est faite de
  triplets `{init, run, release}`. Une fonction se nomme par sa colonne et son partenaire
  (`X_load_assets` → `X_release_assets`) ; dans une unité d'objet, chargement et libération
  sont voisins et précèdent `create` (`ctor, dtor, load, release, create` pour TObjEneShark ;
  `load, release, create, ctor` pour TObjTank). Un `rts ; nop` appelé une seule fois par une libération,
  **à la place miroir** d'une fonction d'init placée juste avant lui dans l'image, est le talon de
  libération de cette init (8C13AD80 après `volopt_phase1_load_battle_params`, 8C1AB118, 8C165A9C,
  8C14240C) : mwshc garde la fonction vide parce qu'elle est appelée d'une autre unité.
- **Preuve** : **observé** (407 adresses, [59](59-bounds-units-names.md) §2 ; 20 relues) ;
  **essai** pour les trois `rts ; nop` de `vt8C27B3E8.cpp` (P1.8).

### P1.11 Îlots SHC : bibliothèques recompilées, décalées

Les îlots SHC du texte du jeu (pile PPP/TCP d'ACCESS, `waveMail`, `nt_inf`, `dmcast`) sont des
builds **plus récents** que les bibliothèques R10.1 (`ntPpp 1.05` d'octobre 2000, `ntInf 4.03` de
novembre 2000 ; [16](16-sdk-libraries.md)). Beaucoup de fonctions y sont inchangées, mais la
correspondance à l'octet échoue sur un seul mot :

```text
DPD_get_rcv_mode (ppp.elf.lib pk_drv.obj, +0x650)  ->  image 8C1FDD62
  +26 : lib D21C  mov.l @(0x70,pc),r2     image D20A  mov.l @(0x28,pc),r2   ! même littéral, pool placé ailleurs
PP_pkd_ppp_up (pk_drv.obj, +0)                     ->  image 8C1FD78C
  +72 : lib B35E  bsr  (cible du membre)  image B312  bsr                   ! la cible a bougé dans la section
```

- **Lecture** : le code est le même ; ce sont les **déplacements** qui changent, parce que les
  fonctions voisines du même objet ont changé de taille (cibles de `bsr`/`bra`/`bt`) ou que le
  literal pool est rangé à une autre distance. SHC résout les `bsr` internes à l'objet sans
  relocation : ils ne sont pas masqués par `tools/match_sdk_libs.py`.
- **Comparaison** : décoder chaque instruction PC-relative des deux côtés et comparer ce qu'elle
  désigne (valeur du littéral, ou cible relative à la fonction ; pour une cible hors de la
  fonction, l'adresse de l'image doit être celle du symbole cible quand il est déjà placé).
  Script de la phase 13 hors dépôt, résultats dans `build/p13-kochise/` ([61](61-kochise-docs.md)
  §3) : il retrouve les 180 correspondances exactes déjà connues des îlots, et en ajoute 42.
- **Relocations** : une fonction placée donne aussi les adresses de ses cibles (littéral
  `R_SH_DIR32` vers `_mdmClose` = 8C20618E, etc.) ; c'est ainsi que l'aiguillage `mdm*` de
  8C205E94..8C2061B2 a été nommé ([61](61-kochise-docs.md) §3.4).
- **Fin de l'îlot** (phase 68, [171](171-units-65-lot4.md)) : les gestionnaires SCIF 8C2063AC..8C2066AE
  (unité `scif`) sont encore du SHC : `mov.w @(disp,pc)` (0xFF0F en 8C206490) et un pool partagé
  par deux fonctions (celui de 8C2063AC rangé après 8C2063E0). mwshc ne peut pas les reproduire.
- **Générateur (phase 14)** : la méthode est dans `tools/match_sdk_libs.py --islands`
  ([63](63-islands-integration.md)). Elle réécrit les lignes `sdk-island` de
  `symbols/sdk-analysis-names.csv` (les bibliothèques sont hors dépôt : le pipeline ne lit que le
  CSV). Elle retrouve 209 des 210 correspondances exactes des îlots. Deux règles s'ajoutent à
  celles de la phase 13 :
  - **cohérence des branchements** : une cible de `bsr`/`bra`/`bt`/`bf` hors de la fonction, qui
    est une fonction déjà placée du même membre, doit être à l'adresse de l'image. Sans ce
    contrôle, un talon `bra f ; nop` s'apparie partout. Exemple corrigé : la phase 13 plaçait
    `waveMail_kanji_first_byte` en 8C238FDA, parce que les mots du pool qui suivent le talon dans
    la bibliothèque (`0080 00A0 …`) suivent aussi 8C238FDA dans l'image. Or 8C238FDA fait
    `bra 8C238F8E` (`waveMail_sjis_second_byte`) : c'est `waveMail_kanji_second_byte`. Le premier
    est 8C238FD6 (`bra 8C238F6C`, `waveMail_sjis_first_byte`). Le code d'un talon qui commence
    par `bra` se limite donc au branchement et à son délai ;
  - **cible de branchement** : comme une relocation, un `bsr`/`bra` interne au membre d'une
    fonction placée nomme sa cible (13 noms, dont `AvepppInitialize2` 8C204304 appelée par
    `AvepppInitialize`, et les `waveMail_*_substring` atteints par les talons `*_substring_a`).
  - **Zone SDK (phase 18)** : la même passe tourne aussi sur 8C34D000..8C420000 avec toutes les
    bibliothèques de R10.1 et R11b ([81](81-sdk-residue-2.md) §2). Deux règles de plus : les
    étiquettes d'assembleur (`NOTYPE`) ne sont jamais nommées par relocation (ce sont souvent des
    mots de données du texte : `syIntLastStack`, `_mp_SemaphoreAddress`), et une adresse n'a
    qu'une ligne (`sofdec`/`sofdecfx`, `nexgen`/`nexgend` donnent le même code deux fois).
    Exemples : `ETD_PciInit` 8C3DD0B4 (NexGen R11b, instruction près), `sdSndMemReadSint32`
    8C352C6C (relocations de trois fonctions exactes), `syExtChkDisableInterrupt` 8C387268.
- **Bornes d'un îlot** : le premier mot d'un îlot suit souvent le literal pool de la dernière
  fonction mwshc. Exemple : 8C23C014..8C23C08C est le pool de `TObjDFEnding_render` (adresses
  8C34…, flottant `0x3DCCCCCD`) ; 8C23C08C (`scif_init`, cible de la relocation de `dbInit`) ouvre
  le membre `sh4scif_` de `dmcast`, avec 19 `mov.w @(disp,PC)` et 3 `tst #imm,r0` jusqu'à 8C23C698.
- **Lecture étroite d'un `int`** : la pile PPP lit la moitié basse de `PPP_Executing` (`int`,
  5 accès `mov.l`) par `mov.w @r2,r0` en 8C1FF914, pour la ranger dans un champ `short`
  (`mov.w r0,@(16,r4)`). C'est une conversion `(short)` d'une variable `int`, pas un `short` :
  `tools/check_globals.py` l'admet nommément (`NARROW_READS`). Observé.
- **Preuve** : **observé** (42 fonctions, 20 relues dans l'auto-contrôle de [61](61-kochise-docs.md) ;
  phase 14 : 96 lignes générées, 20 relues dans l'auto-contrôle de [63](63-islands-integration.md)).

### P1.12 SHC : argument rangé dans le délai d'un `bsr` et rendu en r0

```text
8c238a60: sts.l  pr,@-r15
8c238a62: add    #-4,r15
8c238a64: bsr    0x8c2389fe        ! waveMail_memcpy(r4, r5, r6)
8c238a66: mov.l  r6,@r15           ! délai : la longueur est gardée sur la pile
8c238a68: mov.l  @r15,r0           ! valeur rendue = la longueur, pas la destination
8c238a6a: add    #4,r15
8c238a6c: lds.l  @r15+,pr
8c238a6e: rts
```

- **Idiome** : `int f(void *d, const void *s, int n) { memcpy(d, s, n); return n; }`
  (`waveMail_format_substring`, 8C238A60 ; le membre `miniwave.obj` de R10.1 a le même corps
  avec une assertion en plus). SHC range l'argument qui doit survivre à l'appel dans le délai du
  `bsr`, sans registre sauvegardé.
- **Ghidra** : l'export montre `FUN_8c2389fe(); return param_1;` : le retour est mal attribué
  (le premier paramètre au lieu du troisième). Lire `mov.l @r15,r0` avant le `rts`.
- **Niveau** : SHC (îlots, SDK) ; mwshc garde un tel argument dans r8..r14.
- **Preuve** : **observé, non prouvé** (8C238A60 ; [67](67-islands-reading.md) §3.2).

### P1.13 Îlots SHC : talons de commande vers un dispatcheur

```text
8c1f5820: mov.l  r14,@-r15
8c1f5822: sts.l  pr,@-r15
8c1f5824: add    #-12,r15
8c1f5826: mov.l  lit(8c1f5c28),r2   ! dispatcheur
8c1f5828: mov    #15,r3             ! code de commande
8c1f582a: mov    r15,r14
8c1f582c: mov.l  r3,@r14            ! bloc {code, arg1, arg2} sur la pile
8c1f582e: mov.l  r4,@(4,r14)
8c1f5830: mov.l  r5,@(8,r14)
8c1f5832: jsr    @r2
8c1f5834: mov    r14,r4             ! délai : adresse du bloc
```

- **Idiome** : une API publique dont chaque fonction emballe ses arguments dans un bloc
  `{code, args…}` et appelle un `switch` unique (moteur kana-kanji ASK : 24 talons
  8C1F5820..8C1F5A96, codes 0xF..0x28, dispatcheur 8C1F5C28 ; [67](67-islands-reading.md) §3.1).
- **Lecture** : nommer chaque talon d'après le `case` du dispatcheur (et non d'après sa taille,
  identique pour tous) ; les appelants du jeu (`ime_*`, touches du clavier) confirment le rôle.
  Ghidra découpe les `case` longs en pseudo-fonctions `caseD_k` : elles ne sont pas des
  fonctions du source.
- **Niveau** : SHC.
- **Preuve** : **observé** (8C1F5820..8C1F5A96, 8C1F5C28).

### P1.14 Assembleur du SDK : variables dans le texte, prises pour des vtables

```text
8c3864e6: mov.l  lit(8c386530),r3   ! adresse d'une variable du texte
8c3864e8: mov.l  r2,@r3             ! SSR sauvé : on écrit À cette adresse
...
8c386530: .long 0                   ! SSR sauvé (nul dans l'image)
8c386534: .long 0                   ! SPC sauvé
8c386538: .long 8c38630c            ! pool : syFbrSwitchToFiber_ISR_START
8c38653c: .long 8c38631c            ! pool : étiquette interne (cible d'un jmp)
8c386540: .long 8c3864ca            ! pool : étiquette interne de syFbrDelayedSwitchToFiber2
```

- **Idiome** : l'assembleur de `sg_syf2_.obj` (fibres de Shinobi R10.1) range deux variables
  dans le texte, juste avant son literal pool. Deux mots nuls suivis d'adresses de code : c'est
  la forme d'une vtable mwshc (P4.14). `find_vtables.py` la prenait pour une vtable à 3 slots
  (vt8C386530) ; `ApplyVtables.java` créait alors deux fausses fonctions aux étiquettes
  internes 8C38631C et 8C3864CA, cibles de `jmp @r0`.
- **Critère** : une vtable n'est jamais écrite. Son adresse est rangée **dans** un objet
  (`mov.l rN,@(24,rM)`), jamais utilisée comme base d'une écriture (`mov.l rM,@rN`). La règle
  de `find_vtables.py` (phase 16, [75](75-open-points.md) §1) écarte aussi 8C40BFA4 (objet
  d'erreur de `gdCi`, avant la table d'interface 8C40BFAC) et 8C40CCB0 (variable de
  `njloadtextureln_`).
- **Ghidra** : les `jmp @r0` vers ces étiquettes sont des `COMPUTED_JUMP`, pas des appels ;
  sans la fausse vtable, aucune fonction n'y est créée.
- **Niveau** : assembleur SHC (SDK).
- **Preuve** : **observé** (8C3864E6, 8C35F874, 8C38C67A ; tailles de `sdk-matches.csv` :
  `syFbrSwitchToFiber_ISR_START` 0x19C octets).

### P1.15 SDK : fonctions statiques sans symbole d'une section placée exactement

```text
njmotsrc_.obj.o (R10.1)   +0     <statique>        image 8C396190  FUN_  (code de njCnkLinearMotionF)
                          +0xAE  <statique>        image 8C39623E  FUN_  (squelette 0,99 njCnkLinearMotionA)
                          ...
                          +0x472 njMotionIntTranslate (1er symbole)  image 8C396602  nom exact
8C40CD84: .long 8c396190, 8c396306, 8c39623e, 8c39647c ...   ! table d'interpolateurs (.data du membre)
```

- **Lecture** : les objets SHC du Katana SDK (Mwerks, Gnu et Hitachi SYSROF) n'ont **aucun
  symbole** pour les fonctions `static`. Une fonction statique placée **avant** le premier symbole
  d'une section tombe hors de toute plage ; placée après, elle est comptée dans la plage
  « du symbole au suivant » du symbole qui la précède. La section entière correspond pourtant à
  l'octet : le code est celui de la bibliothèque, seul le nom manque.
- **Repérage** : base de la section = adresse exacte d'un de ses symboles moins son déplacement ;
  une `FUN_` dans `[base ; base + taille)` est une statique (414 des 500 `FUN_` de la zone SDK en
  phase 18, [81](81-sdk-residue-2.md) §1). Son appelant est souvent une **table de données** du
  membre (pilotes, interpolateurs, gestionnaires d'interruption), comme en [P1.10](#p110-fonctions-atteintes-seulement-par-une-table-de-données).
- **Nom** : jamais un nom d'API deviné. Nom de rôle préfixé par le membre (`njmotsrc_*`,
  `vmsphys_*`, `fm_*`). Quand le code est identique (instruction près) à une fonction publique
  d'un **autre** membre, on le dit : `njmotsrc_get_spline_kf_data` a le code de
  `njCnkGetSplineKFdata` (le fichier recopie une statique partagée).
- **Piège** : le format SYSROF (`Lib/*.lib`) liste aussi des noms, mais seulement ceux des
  symboles externes et des membres ; aucun nom de statique (vérifié sur `cri_adxs`, `shinobi`,
  `modem`, `tcp`, `sg_sd`).
- **Niveau** : SHC (SDK).
- **Preuve** : **observé** (8C396190..8C3974DE, 8C3838CC..8C384408, 8C3856F0..8C385AD8 ;
  [81](81-sdk-residue-2.md)).

### P1.16 Charge utile recopiée puis exécutée ailleurs : fausses fonctions dans le texte

```text
8c3fff58: mov.l  lit(8ce08300),r4      ! destination en haut de la RAM
8c3fff5a: mov.l  lit(8c12bb60),r3      ! memcpy
8c3fff5c: mov.w  lit(0x3aa4),r6        ! taille
8c3fff5e: mov.l  lit(8c407a58),r5      ! source: dans la zone SDK
8c3fff60: jsr    @r3
...
8c3fff72: mov.l  lit(414d4159),r3      ! "YAMA" en 8CE00000, puis trois paramètres
8c3fff80: jmp    @r3                   ! r3 = 8CE08300
```

- **Lecture** : 0x3AA4 octets de code (chaîne « MAINANA Ver.1.00 Copyright(c) SEGA ENTERPRISES,
  LTD., 1999 » en 8C407C18) sont recopiés en 8CE08300 et exécutés là. Les 20 `FUN_` de
  8C407AF6..8C409AEC sont des débuts que Ghidra a trouvés dans ce bloc : leurs branchements et
  leurs pools n'ont de sens qu'à l'adresse d'exécution. Aucune référence (`jsr`, `bsr`, littéral)
  ne les vise dans l'image.
- **Conduite** : ne pas nommer ces débuts à leur adresse de chargement ; traiter le bloc comme une
  donnée, ou comme un recouvrement à la base 8CE08300.
- **Niveau** : code SHC chargé à l'exécution.
- **Repérage (phase 19)** : le bloc contient des mots absolus vers sa base d'exécution (58 mots
  8CE0xxxx) et **aucun** vers son adresse de chargement ; ses débuts viennent de `bsr` relatifs et
  de prologues. Son pool cite les vecteurs système (8C0000BC GD-ROM, 8C0000E0) et 8C010000 :
  c'est un chargeur de programme (lancé à la sortie par `dp_program_launch`).
- **Traitement (phase 19)** : bloc `payload_mainana` en `r--` dans `memory-map.csv`
  (`memory_map.py`, `PAYLOAD_MAINANA`) ; `function_bounds.py` n'ajoute ni ne garde aucune ligne
  dans un bloc `payload_*`. Essai d'import : 0 fonction dans le bloc (20 avant). **Piège** : une
  fonction atteinte seulement depuis la charge utile disparaît aussi ; c'était le cas du point
  d'entrée 8C010000, d'où la règle `entry`. Un recouvrement (*overlay* à 8CE08300) donne
  43 fonctions cohérentes, mais `ExportFunctions` écrit alors `MAINANA::8CE08300` ([88](88-residue-2.md) §1).
- **Preuve** : **observé** (8C3FFF4E, 8C407A58 + 0x3AA4 ; [81](81-sdk-residue-2.md) §5) ; essais
  Ghidra de [88](88-residue-2.md) §1.

### P1.17 SDK : fonction publique modifiée au même déplacement de sa section

```text
INI_AllocateBuffer (tcp_disp.obj R10.1, +0x5D8, 56 o.)   image 8C3D74CC (56 o.)
  +0x2A : lib  mov #35,r0      image  mov #10,r0          ! seule différence hors pools
```

- **Lecture** : la pile TCP de l'image (`ntTcp` 1.05 d'octobre 2000, sources `custom\tcp_disp.c`)
  est une version retouchée. La section garde ses autres fonctions exactes ; une `FUN_` placée
  exactement au déplacement d'un symbole, de même taille, avec une constante ou des numéros de
  ligne de `dbPrint` différents, est ce symbole modifié. Les numéros de ligne décalés d'un même
  pas (`TcpIntervalTimerTaskFunc` : 0x2D8 → 0x2DE, 0x2DE → 0x2E4) confirment la même fonction.
- **Garde-fou** : `probable` seulement si une seconde preuve concorde (relocation d'un autre membre
  vers ce nom, ou même suite d'appels).
- **Niveau** : SHC (SDK).
- **Preuve** : **observé** (8C3D74CC, 8C3D7504 ; [81](81-sdk-residue-2.md) §3).

### P1.18 Runtime MSL : les statiques gardent leur nom dans l'objet ELF

```text
8c18e89c: mov.l  r14,@-r15
8c18e89e: mov.l  lit(8c325b24),r0      ! _uhandler (valeur initiale 8C18E8CC = duhandler)
8c18e8a0: sts.l  pr,@-r15
8c18e8a2: mov.l  @r0,r0
8c18e8a4: jsr    @r0                   ! (*uhandler)()
8c18e8a6: mov    r15,r14               ! pointeur de cadre, dans le délai
```

- **Lecture** : `void unexpected() { (*uhandler)(); }` de `nmwexception.o` (`MSLRuntimeDC.LIB`).
  Suivent `terminate` (lit `_thandler` 8C325B20), puis les **statiques** `duhandler` (même corps,
  `_thandler`) et `dthandler` (appelle `abort`) : 24 octets chacune. Leur adresse est la valeur
  initiale des variables de gestionnaire, et `.exceptlist` (8C26C390..) liste `{fonction, 0x19,
  0x1021}` dans le même ordre.
- **Différence avec P1.15** : l'objet ELF de CodeWarrior garde les symboles **locaux**
  (`l F .text _dthandler__Fv`) ; une `FUN_` de la plage du runtime se nomme donc d'après la
  bibliothèque, sans nom de rôle. La libc Hitachi (`sh4nlfzn.elf.lib`, `_fmtin.obj.o`) n'en garde
  aucun : ses statiques (`fmtin_getc`…) suivent P1.15.
- **Ghidra** : une enveloppe d'appel unique peut déjà porter un nom généré (`abort_wrap` pour
  `dthandler`) ; `name_functions.py` ne remplace pas une enveloppe `certain` : passer par `@addr`.
- **Niveau** : mwshc, bibliothèque (frame pointer `r14`).
- **Preuve** : **essai** (`tests/mwshc/runtime_lib.c` + `@addr 8C18E89C _unexpected__Fv`,
  `8C18E8B4 _terminate__Fv`, `8C18E8CC _duhandler__Fv`, `8C18E8E4 _dthandler__Fv` : MATCH avec
  `tools/mw_compare.py`, copie non versionnée ; [88](88-residue-2.md) §3).

---

### P1.19 Fonction hors ligne absente de l'image : dépliée partout, éliminée à l'édition des liens

Le pool `@stringBase0` de `TAdSerialEntry` (8C337B54) vaut `advr.adx\0 \0\n\0%s%s\0%08X` : la chaîne
`" "` (+9) précède `"\n"` (+11) alors que la première fonction **de l'image** qui l'emploie (ouverture du
clavier, 8C1E7274) suit celle qui emploie `"\n"` (`show_confirm`, 8C1E6F5C). Le menu de saisie
(`TWindowMenu_create`, titre, `" "`, largeur 442, curseur 1, bit 0x40) est recopié tel quel dans quatre
fonctions, sans fonction hors ligne dans l'image.

- **Source** : une fonction membre **ordinaire** définie entre `game_mode_31_run` et `show_confirm` ;
  l'inline automatique la déplie dans les appelants qui la suivent, et l'éditeur de liens élimine la
  copie hors ligne que personne n'appelle. mwshc enregistre les chaînes au moment où il **génère** le
  code (une fonction `inline` ou définie dans la classe n'ajoute sa chaîne qu'au premier dépliage : `" "`
  passe alors après `"\n"`, essai).
- **Variante** : une fonction appelée avant sa définition reste hors ligne à cet appel et dépliée après
  (`create_message` 8C1E7108, appelée par le constructeur, recopiée dans 8C1E7988, P3.15).
- **Lecture** : une chaîne du pool dont l'ordre ne s'explique par aucune fonction de l'image signale une
  fonction éliminée ; même ordre chez le jumeau `TAdSerialRegister` (pool 8C34D35C : `" "` en tête).
- **Preuve** : **prouvé** (`units/vt8C283468.cpp`, `units/TAdSerialRegister.cpp`, phase 22,
  [98](98-units-15b.md)).

### P1.20 Chaîne littérale contre `extern char[] + k` : recalcul dans la boucle ou registre sauvegardé

- **Symptôme** : dans une boucle, l'image recharge `mov.l lit(@stringBase0),r5 ; add #k,r5` à chaque
  tour avant `sprintf` (`dispatch_queued_subcommands` 8C036E90, `dispatch_received_subcommands`
  8C036F7C). Une source qui nomme la chaîne par un tableau externe (`extern char s[]; … s + k`)
  sort l'adresse de la boucle et la garde dans r8..r14 : un registre sauvegardé de plus, DIFF.
- **Source** : écrire le littéral dans l'appel (`sprintf(buf, "RcvPsoData %d %d", …)`) et définir les
  chaînes de l'unité dans l'ordre du pool, avec `// @sym ADDR @stringBase0`.
- **Preuve** : **prouvé** (`units/TGameProtocol.cpp`, plug-in R3, phase 23, [101](101-units-16a.md)).

### P1.21 Objets ELF du SDK : addend rangé dans la section, données du fichier par symbole de section

```text
; ppp.elf.lib emb_misc.obj.elf, .text : _PP_OS_IoWaitSub (+0xFE) = 8C1FC39E dans l'image
.rela.text  +0x108  R_SH_DIR32  (section .data)  r_addend 0   mot de .text = 0x0  -> lit(8c337ea8)
.rela.text  +0x10C  R_SH_DIR32  (section .data)  r_addend 0   mot de .text = 0x4  -> lit(8c337eac)
```

- **Lecture** : les objets ELF Metrowerks du SDK (`Mwerks/*.elf.lib`) ont des sections `RELA`, mais
  le `r_addend` vaut 0 : le décalage est rangé dans le **mot relogé lui-même** (style `REL`). Il faut
  ajouter les deux. Une variable du **même fichier** est désignée par le symbole de **section**
  (`BSG`, `DSG`, `CSG`, `.bss`, `.data`) plus ce décalage ; une variable d'un autre fichier, par son
  symbole (`_rcdpi`, `__nj_screen_`), indéfini dans l'objet qui la lit.
- **Conséquence** : la cible d'une relocation `section + k` n'est pas forcément une statique. C'est
  souvent une variable globale nommée du fichier (`roc_k56.obj.elf:BSG+0` = `_rcdpi`) ou un champ
  d'une variable nommée (`BSG+0xA` = `_k56flags + 1`). Les vraies statiques n'ont pas de symbole
  (P1.15) : la section `BSG` de `njdrawpolygon2d_` n'en a aucun.
- **Placement** : le mot lu dans le pool de la fonction placée vaut `adresse du symbole + addend`.
  Deux symboles d'une même section donnent la même base ; la disposition de la section (décalages des
  symboles de l'objet) place alors ses autres variables. Les îlots SHC (P1.11) sont des builds plus
  récents : leur disposition diffère (`pppapi.obj.elf` .bss), ne pas l'étendre.
- **Ghidra** : avant nommage, `DAT_8c5d6338` (841 accès, `rcdpi`) ; un champ d'une variable lu par un
  littéral distinct (`DAT_8c5d6341` = `k56flags`) apparaît comme une autre globale.
- **Preuve** : **observé** (`build/p25-us3/relocs.py` : 14 237 relocations des 4 470 fonctions de
  `sdk-matches.csv` ; les 24 globales `sdk-island`/`sdk-signature` déjà nommées sont retrouvées à la même
  adresse, 0 désaccord ; [111](111-globals-3.md)).

## 2. Convention d'appel

### P2.1 Registres et pile

| Rôle | Registres |
|---|---|
| Arguments entiers et pointeurs | r4, r5, r6, r7, puis la pile : le 5ᵉ mot en `@r15` **à l'entrée**, le 6ᵉ en `@(4,r15)` |
| Arguments flottants (simple précision) | fr4 à fr11, dans l'ordre de déclaration, **indépendamment** des entiers |
| Retour | r0 (entier, pointeur), fr0 (`float`) ; une structure est rendue par un pointeur caché (P2.10) |
| Détruits par un appel | r0–r7, fr0–fr11, MACH/MACL, PR |
| Conservés | r8–r14, fr12–fr15 |

L'appelant empile les mots supplémentaires juste avant l'appel, puis libère :

```text
8c0ef6fa: mov    #0,r7
8c0ef6fc: mov.l  r7,@-r15         ! 6e argument
8c0ef6fe: mov.l  r7,@-r15         ! 5e argument
8c0ef700: mov    r0,r4
8c0ef702: mov.l  0x8c0ef744,r6    ! lit(8C314830)
8c0ef704: mov.l  0x8c0ef748,r0    ! lit(TBinModel_load_bml)
8c0ef706: jsr    @r0
8c0ef708: mov    #1,r5
8c0ef70a: add    #8,r15
```

Source : `TBinModel_load_bml(m, 1, door01_bml, 0, 0, 0);` (6 arguments).

- **Piège** : l'ordre relatif d'un entier et d'un flottant ne se voit pas dans les registres. Seul
  l'ordre d'évaluation le trahit (P2.3).
- **Ghidra** : les arguments de pile sont souvent perdus (`TBinModel_load_bml(pTVar1,1,…,0,0)`
  n'en montre que 5 sur 6) ; les flottants deviennent `in_fr4` sans prototype. Phase 15
  ([69](69-proof-feedback-3.md) §3) : une méthode sans signature dont le flot lit exactement les
  n premiers mots de pile reçoit `r4..r7` puis n mots (`this_only.py`, colonne `s0/s4`) ; le
  modèle par défaut de Ghidra place le 5ᵉ entier en `@r15` d'entrée, comme mwshc (62 méthodes).
- **Preuve** : **prouvé** (`units/TODoorAncient01.cpp` 8C0EF6E8, famille `create62` de
  `families_p8.cpp` pour un 5ᵉ argument, `floats.cpp` pour fr4/fr5 et fr0). Convention résumée
  dans [30](30-signatures.md) §1.

### P2.2 Variadiques

Avec CodeWarrior, le **dernier paramètre nommé** d'une fonction variadique passe sur la pile,
comme les arguments variables : `njPrint(long loc, const char *fmt, ...)`.

- **Preuve** : **prouvé** (`units/TObjItemLight_8C1AB88C.cpp`, recette de [36](36-units-3.md)).
- **Côté appelé** (phase 13, [60](60-varargs.md)) : le format est lu à `@r15` de l'entrée, les
  arguments variables à partir de `@(4,r15)`. `njPrint` (8C399EC0) range `loc` (r4) dans son cadre
  et relit `fmt` en `@(0x88,r15)` après un cadre de 0x88 octets ; `sprintf` (8C12B410) relit `fmt`
  en `@(12,r15)` après 12 octets. Une variadique sans autre paramètre nommé ne lit aucun registre
  d'argument : `debug_printf(fmt, ...)` (8C03F2C4, corps vide) est appelée 71 fois avec le format
  en tête de pile et r4 libre.
- **SHC aussi** : le code SHC du SDK suit la même règle, aux deux bouts (`dbPrint` 8C23C6FA,
  `LSC_CallErrFunc` 8C35F354, `mwRnaErrCallFunc` 8C36152A ; appelants 8C1FC2B8 : `mov.l rN,@-r15`
  du format puis `jsr`, `mov #1,r4` dans le délai). **Exception** : 8C35F62C appelle
  `LSC_CallErrFunc` avec le format dans **r4** (appel sans prototype dans la source du SDK) ;
  l'appelée lit alors un mot de pile quelconque.
- **Ghidra** : sans stockage propre, une signature `void njPrint(int loc, char *fmt, ...)` met
  `fmt` dans r5 : `sprintf(buf,(char *)texlist,fmt,name)` (r5 vivant de l'appelant) ou
  `njPrint(0x1e0014,in_r5)`. `ApplyTypes.java` pose le dernier paramètre nommé en `Stack[0x0]`
  (stockage personnalisé) et marque la fonction variadique ([60](60-varargs.md)).
- **Observé** (phase 13) : 14 variadiques (9 appelées SHC, 5 bouts vides du jeu) et leurs 742 sites
  d'appel lus dans l'image ; un tirage de 20 sites (graine 2026) est conforme à 20/20
  ([60](60-varargs.md)).

### P2.3 Ordre d'évaluation des arguments

mwshc évalue les arguments **de droite à gauche**. Le dernier argument est calculé en premier.

```text
8c14e394: mov.l  @(24,r4),r0      ! vptr
8c14e396: mov    #104,r2          ! slot 24 (+0x68)
8c14e398: fldi1  fr4              ! 2e argument (1.0f) d'abord
8c14e39a: add    r0,r2
8c14e39c: mov.l  @r2,r0
8c14e39e: jmp    @r0
8c14e3a0: mov    #0,r5            ! 1er argument ensuite
```

Source : `void TOTrapAncient02R::v25() { vslot24(0, 1.0f); }`. `f(1.0f, 0)` donnerait
l'ordre inverse. Même effet sur les champs lus : `FUN_8c075444(f_0141, f_0138)` lit d'abord
`f_0138` (8C258B94), puis `f_0141`.

- **Usage** : l'ordre des instructions donne l'ordre des paramètres, y compris entre entiers et
  flottants.
- **Piège** : l'ordonnanceur déplace ensuite des instructions, en particulier dans le délai du
  `jsr` (§9).
- **Preuve** : **prouvé** (`floats.cpp` 8C14E394, `units/TItemObjTecBook.cpp` 8C258B90).
- **Position d'un paramètre flottant** (phase 13, [57](57-units-6.md)) : `mov #1,r6 ; mov #0,r5 ;
  jsr ; fldi1 fr4` (8C25432E, slot 49 de `TItemWpnBasyoSen2`) ne correspond qu'avec l'appelée
  déclarée `FUN_8c076e50(float f, Vec3 *pos, long b)` : le flottant, **premier** paramètre, est
  évalué en dernier. Avec `(Vec3 *, long, float)`, mwshc charge `fr4` d'abord (DIFF, les trois
  builds). Quand la constante vient d'un `mova` (8C2494E6), l'ordonnanceur la remonte et l'ordre ne
  se lit plus. **Prouvé** (`units/TItemWpnBasyoSen2.cpp` ; déclaration commune de
  `include/item_weapon.h`, aussi `TItemWpnLavisBlade`, `TItemWpnTwinGun`, `TItemWpnOriginalSaber`).

### P2.4 Extension des `short` et des `char`

Règle établie par les preuves et vérifiée par essai :

| Situation | Code | Preuve |
|---|---|---|
| Lecture d'un `s16` puis passage à un paramètre `int`/`long` | `mov.w @…,rN ; exts.w rN,r4` : **l'appelant étend**, alors que `mov.w` a déjà étendu le signe | `items.cpp` 8C260A04 ; contre-épreuve `xfail_short_promotion.cpp` |
| Même valeur passée à un paramètre `short` | `mov.w @…,r4`, **sans** `exts.w` | `xfail_short_promotion.cpp`, 6x93 de [36](36-units-3.md), `units/subcommand_handlers_8C054448.cpp` (8C054450 : `mov.w @(2,r14),r0 ; … ; mov r0,r4`) |
| `u16` vers `int` | `mov.w ; extu.w` | essai ci-dessous |
| `u16` vers paramètre `unsigned short` | `mov.w` seul : **les bits hauts ne sont pas nettoyés** | essai ci-dessous |
| Paramètre `short`/`unsigned short`/`signed char` **utilisé par l'appelé** | l'appelé étend à l'entrée (`exts.w r5,r14`, `extu.w r4,r1`, `exts.b r4,r4`) | **prouvé** `units/TSwitch.cpp` 8C03D33C (`switch_flag_clear(unsigned short id, short floor)`), essai ci-dessous |
| Paramètre `int` utilisé par l'appelé | aucune extension | essai ci-dessous |

```text
8c03d33c: mov.l  r14,@-r15
…
8c03d344: exts.w r5,r14           ! short floor : étendu par l'appelé
8c03d346: cmp/pz r14
…
8c03d356: extu.w r4,r1            ! unsigned short id : étendu par l'appelé
```

Essai (source minimale, `-O4`) :

```cpp
struct S { short s; unsigned short u; unsigned char b; signed char c; };
extern void ti(int); extern void ts(short); extern void tu(unsigned short);
void c1(S *p) { ti(p->s); }   // mov.w @r4,r1 ; jmp ; exts.w r1,r4
void c2(S *p) { ts(p->s); }   // mov.w @r4,r4, pas d'extension
void c3(S *p) { ti(p->u); }   // mov.w ; extu.w r0,r4
void c4(S *p) { tu(p->u); }   // mov.w seul
void fs(short a) { … }        // exts.w r4,r1 à l'entrée
void fi(int a)   { … }        // rien
```

- **Lecture** : une conversion explicite est toujours écrite, même redondante. L'appelant étend
  quand il **élargit** vers `int` ; l'appelé étend un paramètre **étroit** quand il l'utilise.
  Un `exts.w`/`extu.w` à l'entrée d'une fonction désigne donc un paramètre `short`/`unsigned
  short`. Le drapeau des destructeurs (P2.6) en est un cas particulier.
- **Contradiction** : [30](30-signatures.md) §1 écrit « l'appelé ne réétend pas un paramètre
  `short` … Un `exts.w` dans l'appelé désigne donc un paramètre `int` ». `TSwitch.cpp` (prouvé) et
  l'essai montrent l'inverse. **Corrigé en phase 10** ([43](43-proof-feedback.md) §2) : une seule
  sorte d'extension appliquée par l'appelé au registre d'un paramètre donne `s16`/`u16`/`s8`/`u8` ;
  des appelants qui étendent tous donnent un `int` (valeur étroite promue). Sur les paramètres lus
  des fonctions prouvées, l'analyse passe de 137/144 à 142/144 types étroits justes ; [30] §1 porte
  une note de correction.
- **Déclaration d'une preuve** (phase 12, [56](56-proof-feedback-2.md)) : le prototype d'un
  **appelé** écrit dans une preuve ne prouve pas le signe d'un paramètre étroit. Avec le build de
  mars, `short` et `unsigned short` donnent le même `mov.w` seul à l'appel. `get_entity_by_id`
  (8C0540E0) est déclaré `short id` dans `TItemEffFlame.cpp` et `unsigned short id` dans
  `TTecJelin.cpp` (§9 cas 6, `r3ide`) ; l'appelé fait `extu.w r12,r4` (8C0540EC) : c'est `u16`.
  Règle de `gen_types.py` : pour une ligne `decl`, le type étroit lu par l'analyse dans l'appelé
  l'emporte (3 signatures corrigées : `get_entity_by_id`, `get_hittable_entity_by_id`,
  `player_send_teleport`). **Observé** (adresses citées).
- **Nombre d'extensions** : il varie avec le contexte. Voir P5.5 (accesseur) et P5.6 (octet promu).
- **Extension qui extrait un octet d'un mot** (phase 16, [72](72-signatures-3.md) §4) : un seul
  `extu.b r4,r0` ne désigne pas un paramètre `u8` quand le registre brut a d'autres usages
  entiers. `Htonl` (8C1FC3EE, libppp) fait `extu.b r4,r0 ; shll16 r0` puis `and r4,r3` avec
  `0xFF00`, `0xFF0000`, `0xFF000000` : c'est `x & 0xFF` d'un `u32`. La règle P2.4 de `synth.py`
  exige donc que l'extension soit le **seul** usage entier du registre ; aucune des 944
  extensions de ce type des preuves n'a d'autre usage. **Observé**.
- **Variable `short` contre opérateur `?:`** (phase 14) : `short w; if (win) w = get_word(win);
  else w = -1; f(w);` (avec `long f(short)`) passe `r0` sans extension (`mov r0,r4` après la
  jointure) ; `f(win ? get_word(win) : -1)` ajoute `exts.w r0,r4` (le `?:` est un `int`).
  **Prouvé** (`families_p14_reps.cpp` 8C2146E0, `TWindowDD::handle_list_8`).
- **Niveau** : identique de `-O2` à `-O4`.
- **Ghidra** : `(int)(short)arg2`, `(arg1 & 0xffffU)`, ou un paramètre typé `int` alors que la
  source avait `short`.

### P2.5 Valeur de retour, r0 de travail, booléens

- **r0 sert aussi de registre de travail** : `mov.b @(d,Rm),r0`, `and #imm,r0`, `cmp/eq #imm,r0`,
  index `@(r0,Rn)`. Un r0 défini au `rts` ne prouve pas une valeur de retour
  ([30](30-signatures.md) §3.4).
- **Booléen rendu** : `return x >= 0 ? 1 : 0;` place `movt r0` dans le délai de `rts` ;
  `return x >= 0;` le place avant ([24](24-matching.md), 8C03C0B8 prouvé dans `misc_small.cpp`).
  Une comparaison flottante rendue : `fcmp/gt fr0,fr1 ; movt r0` (8C1297A6, `floats.cpp`).
- **Retour flottant** : `fldi0 fr0` avant `rts` pour `return 0.0f` (slots 26 des conteneurs,
  `floats.cpp`).
- **Constructeurs** : rendent `this` (`rts ; mov r4,r0`, ou `mov.l @r15,r0` en `-O3`/`-O4`).
- **Comparaison rendue par un accesseur inline** (phase 10) : `long is_state2() { return state ==
  2; }` utilisé dans `if (!p || !p->is_state2())` garde `cmp/eq #2 ; movt r0 ; tst r0,r0 ; bf`
  **même en `-O4`** (8C03B716, envoi de 6x88).
- **Preuve** : **prouvé** (`misc_small.cpp`, `floats.cpp`, `tobject.cpp`,
  `units/subcommand_handlers_8C03B6B8.cpp` pour l'accesseur).
- **r0 relu après sa dernière écriture : pas de valeur rendue** (phase 16,
  [72](72-signatures-3.md) R1). Une valeur rendue est écrite dans r0 **en dernier** (souvent dans
  le délai du `rts` ou du `bra` vers l'épilogue) et n'est plus relue. Quand, sur **chaque** chemin
  de retour, r0 a été relu depuis sa dernière écriture (`mov.b @(d,Rm),r0 ; tst #k,r0`, index
  `@(r0,Rn)`, `mov.l r0,@(d,Rn)`, résultat d'appel testé), la fonction est `void`. Mesure sur les
  prototypes prouvés : 728 `void` sur 729 (8C0C8094 `TObjEneRe4Bit_update_collision_spheres` :
  `mov r4,r0 ; add r1,r0 ; fmov @r0,fr1`). **Piège** : un chemin qui rend **le r0 d'un appel**
  (appel terminal `jmp`, ou r0 intact depuis le `jsr`) peut être `return f();` :
  `TObjEnemy_get_name`, `ADXRNA_GetSfreq`, `DSP_CallRouteDel` (8C3D7380, `API_RouteDel` rend un
  `int`). Sans appelant direct qui ignore r0, il faut que l'appelé soit `void`.
  **Observé** (règle de `tools/signatures/synth.py`).
- **Valeur écrite et jamais relue, sans appelant direct** ([72](72-signatures-3.md) R4) : r0 écrit
  par la fonction (constante, `this+k`) et non relu avant `rts` n'est pas du code mort pour mwshc :
  c'est la valeur rendue, même quand la fonction n'est atteinte que par pointeur ou vtable
  (`_dp_detect_v21_fax__Fv` 8C3F2F88 : `rts ; mov #1,r0` / `mov #0,r0`). 162 prototypes prouvés
  sur 162. **Observé**.

### P2.6 Drapeau caché des destructeurs

`X *X::~X(X *this, short flag)` : `flag > 0` → libérer la mémoire ; `0` → destruction partielle
(appel par un destructeur fille) ; `-1` → destruction complète sans libération (objets globaux,
`__destroy_global_chain` passe `mov #-1,r13` en 8C18E4AE). C'est la convention
`DTORCALL_COMPLETE` du runtime Metrowerks.

| Site | Code |
|---|---|
| destructeur, test du drapeau | `exts.w r13,r0 ; cmp/pl r0 ; bf fin` (8C26BE0C) |
| appel du destructeur parent | `mov #0,r5` (8C26BE04) |
| `delete p` | appel virtuel du slot 0 avec `mov #1,r5` (8C03314C) |

- **Preuve** : **prouvé** (`tobject.cpp`, `dtors.cpp`, 375 destructeurs générés). Détails en P4.8.

### P2.7 Appel terminal

Une fonction dont la dernière action est un appel sans valeur utilisée (ou dont elle rend la
valeur) se termine par un saut : pas de `sts.l pr`, pas de `rts`.

```text
8c033470: mov.l  0x8c033478,r0    ! lit(8C011EFC) = debug_print
8c033472: jmp    @r0
8c033474: mov    r5,r4            ! argument déplacé dans le délai du jmp
```

Source : `void TObject::log(const char *s) { debug_print(s); }`.

- **Variantes** : appel virtuel terminal (`mov.l @r2,r0 ; jmp @r0`, 8C14E39E) ; méthode qui
  appelle `Parent::méthode()` ; extension dans le délai (`jmp @r0 ; exts.w r1,r5`, 8C260A0A).
- **`braf`** : mwshc ne l'utilise pas, ni pour les appels terminaux, ni pour les `switch`
  (P1.1). Les sauts terminaux sont toujours `jmp @rN` vers une adresse absolue du pool.
- **Niveau** : `-O2` à `-O4`.
- **Ghidra** : pris pour un thunk quand la fonction se réduit au saut ; un `bra` d'entrée de
  boucle a longtemps été pris pour un appel terminal (P7.4).
- **Ghidra, corps de la cible affiché** (phase 16, [75](75-open-points.md) §6) : le `jmp @r0`
  vers une adresse connue est un `COMPUTED_JUMP`. Le décompilateur le suit et affiche le code de
  la cible dans le talon (`TObjEvtCollision_render_shadows` 8C1885FC → 8C188734 ;
  `TObjAction_receive_player_attack` → `_tail` 8C04A718). Les appels indirects de ce code sont
  alors **hors du corps** du talon, et leur surcharge `__mw_fpscr` (P6.1) appartient à la
  cible : une seconde surcharge à la même adresse remplace la première. Remède : passer le saut
  en `CALL_RETURN` quand il a une seule cible, entrée d'une autre fonction, chargée du pool juste
  avant (61 sauts ; `render_shadows` devient `TObjEvtCollision_debug_draw_radius(this);
  return;` ; 50 fonctions changent, 2 006 → 892 lignes, artefacts `in_`/`extraout_` 70 → 20).
  Un appel virtuel terminal `jmp @rN` du corps (8C06CAC8) n'est pas un `jsr` : sa surcharge est
  posée à part. **Observé** (exports complets de `build/ghidra-p16-4`).
- **Variante : appel terminal vers la fonction qui suit** (phase 15, [69](69-proof-feedback-3.md)
  §3) : `mov.l lit(f),r0 ; jmp @r0 ; <argument>`, puis le pool, puis `f` elle-même. C'est une
  enveloppe à argument par défaut : 8C1C3A3C `jmp` vers 8C1C3A48 avec `fldi1 fr4` dans le délai
  (`g(this, a, b, 1.0f)`) ; 8C067110 (`mov #0,r5`), 8C1BF1E0 (`mov #0,r4`), 8C1C1D58
  (`add #60,r5`). L'analyse de Ghidra fond `f` dans l'enveloppe (12 cas). Règle de
  `function_bounds.py` : la cible d'un tel `jmp` est un début quand seuls son pool et du bourrage
  les séparent. **Observé** (désassemblage des 12 cibles : prologue ou corps de fonction).
- **Preuve** : **prouvé** (`tobject.cpp` 8C033470, `tail_calls.cpp` : 17 enveloppes,
  `floats.cpp` 8C14E394, `items.cpp` 8C260A04).

### P2.8 Délai de branchement

mwshc remplit presque toujours le délai :

| Branchement | Contenu typique du délai | Exemple |
|---|---|---|
| `jsr @rN` | le dernier argument préparé (`mov r14,r5`, `mov #1,r6`) | 8C26BE1A, 8C077D4A |
| `jsr` dans un destructeur | l'écriture du vptr : `jsr @r0 ; mov.l r1,@(24,r14)` | 8C26BE0A |
| `jsr` vers un constructeur | le chargement d'un argument lu en mémoire : `jsr @r0 ; mov.l @r1,r5` | 8C078328 |
| `rts` | le dernier dépilement, ou la valeur de retour | 8C0E770A, 8C0E764A |
| `bra` vers l'épilogue | la valeur de retour : `bra … ; mov #1,r0` | 8C0E76FE |
| `bt.s`/`bf.s` | une écriture commune aux deux branches : `bf.s … ; mov.l r0,@(20,r4)` | 8C0330F0 |

- **Piège** : c'est précisément le **départage de l'ordonnanceur** dans ce délai qui bloque
  certaines fonctions (§9).
- **Instruction écrite avant l'appel** (phase 15, [70](70-units-8.md)) : `o = o->child;
  njPushMatrixEx();` place la lecture dans le délai (`jsr @r0 ; mov.l @(44,r14),r14`, rendu de
  `TOHangerMachine01` 8C1C75BC) ; `njPushMatrixEx(); o = o->child;` laisse `nop` et lit après. Un
  délai rempli par une instruction indépendante de l'appel se reproduit en l'écrivant juste avant.
- **Preuve** : **prouvé** (exemples tirés de `item_count.cpp`, `tobject.cpp`, `dtors.cpp`,
  `units/TItemWpnRod.cpp`, `units/TItemWpnCane.cpp`, `units/TOHangerMachine01.cpp`).

### P2.9 Paramètres non lus et arité

Les appelants de mwshc calculent couramment des temporaires dans r4–r7 avant un appel : un
registre fixé à tous les sites d'appel n'est **pas** forcément un paramètre (33 arités fausses
sur 374 comparées aux noms décorés, [30](30-signatures.md) §4.1). L'arité se lit dans l'appelé
(premier usage d'un registre d'argument).

- **Preuve** : **observé** ([30](30-signatures.md)).
- **`this` non lu** (phase 12, [56](56-proof-feedback-2.md)) : une méthode non virtuelle qui ne
  lit ni `this` ni un membre compile **comme une fonction libre sans paramètre**. L'appelant ne
  pose rien non plus quand r4 vaut déjà `this` (`mov r4,r14` garde r4 : 8C1BD508 avant l'appel de
  8C1BD5A4). Ni l'appelé ni l'appelant ne prouvent donc le `this`. **Prouvé**
  `units/TWindowMeseta.cpp` 8C1BD5A4 (méthode `TWindowMeseta::get_meseta`) ; **essai** : la même
  source écrite `extern "C" unsigned long local_player_get_meseta(void)` donne aussi MATCH (mars,
  `-O4`). Outils : `proof_signatures.py` marque `this-non-lu` (corps sans `this` ni membre, méthode
  non virtuelle, hors slot de vtable) ; `gen_types.py` retire alors un `this` seul (11 fonctions
  au premier passage, dont `TAdHunLicence_create_menu`, `TObjEneDD_ST_draw`).
- **Le `this` se lit parfois chez l'appelant** (phase 13, [57](57-units-6.md)) : quand r4 a été
  détruit entre deux appels, un `mov rThis,r4` avant le second appel trahit une **méthode** même si
  l'appelée ne lit pas `this`. Le slot 52 de `TItemWpnPArms` appelle deux fois `8C17AB34` (tirage
  à 70 %) : rien avant le premier `jsr` (r4 vaut `this`), `mov r12,r4` avant le second (8C17AAC4).
  À l'inverse, un appel sans `mov` vers r4 alors que r4 est détruit désigne une fonction libre :
  `8C075040` dans le slot 57 de `TItemWpnRabbitCane` (8C24A350), déclarée membre par d'autres
  preuves où r4 valait `this` par hasard. **Prouvé** (`units/TItemWpnPArms.cpp` 8C17AA78/8C17AB34,
  `units/TItemWpnRabbitCane.cpp` 8C24A32C).
- **Ghidra** : la signature `(void)` fait disparaître l'argument `this` aux appels décompilés ;
  la forme méthode reste une écriture valide de la source.
- **`this` déclaré mais non lu (déclaration `@sym`)** (phase 15, [69](69-proof-feedback-3.md)) :
  une preuve qui **déclare** une méthode appelée (`void FUN_8c075040();` membre de `TItemWeapon`
  dans `include/item_weapon.h`) ne prouve pas son `this`. Si le flot de l'appelée ne lit aucun
  registre ni mot de pile et qu'elle ne remplit aucun slot de vtable, la forme libre `(void)` est
  la seule que montrent les octets. `gen_types.py` l'applique : 5 signatures (8C075040, et quatre
  talons vides 8C0ACC90, 8C26A67C, 8C26ADAC, 8C26ADB0). **Observé** (désassemblage : r4 jamais
  lu ; 8C075040 lit d'abord `mov.l lit(8C4794F4),r0`).
- **Registre que les appelants n'écrivent pas** (phase 16, [72](72-signatures-3.md) R2) : le
  registre qui suit le dernier paramètre lu est souvent « fixé » à tous les sites parce qu'il
  contient encore **le propre paramètre de même rang de l'appelant** (r5 de l'appelant laissé tel
  quel jusqu'au `jsr`). Ce n'est pas un argument posé : aucune instruction de l'appelant ne
  l'écrit. Quand c'est vrai à **tous** les sites (ou que le registre y est détruit), l'arité lue
  dans l'appelé est retenue. 223 des 229 fonctions prouvées retenues par cette règle ont l'arité
  de la preuve ; les écarts sont des paramètres réellement inutilisés. Exclus : implémentations de slot (arité du
  slot) et talons vides `rts ; nop`. Exemple : `IP_IsBroadcast` 8C3D422E, 5 sites, r6 jamais
  écrit avant les `jsr`. **Observé** (comparaison aux 2 600 prototypes des preuves,
  `tools/signatures/synth.py`).
- **Paramètre seulement relayé** ([72](72-signatures-3.md) R3, voir aussi P2.12) : un paramètre
  qui n'est ni déréférencé ni calculé, seulement passé dans le même registre à un appelé, est un
  pointeur dans 381 cas prouvés sur 390. Il ne prouve pas l'arité s'il est le **dernier**
  paramètre entier (`TQuadSpriteCol_ctor` 8C0405B0 : la preuve déclare `(this, parent)`, r6 passe
  sans code au constructeur parent). **Observé**.

### P2.10 Structure rendue par valeur

L'appelant réserve la structure sur sa pile et passe un pointeur caché sur la pile.
`Color4 c; Color4 t; t = f(); c = t; g(&c);` reproduit la copie temporaire de l'image.

- **Preuve** : **observé** ; la recette correspond dans le slot 57 de `TItemWpnRikoSlicer`, mais
  cette fonction n'est pas prouvée (blocage §9, cas 4).

### P2.11 Flottant en argument variable : 4 octets, sans promotion

Un `float` passé à une fonction variadique (`njPrint(loc, "%f", x)`) part sur la pile en
**simple précision** : `fmov @rN,fr0 ; fmov fr0,@-r15`, puis le format (`mov.l rM,@-r15`), et
`add #8,r15` après l'appel. Il n'y a pas de promotion en `double` sur 8 octets ; un `(double)x`
explicite donne le même code (le `double` de cette configuration ne se distingue pas du `float`,
cf. [P6.1](#p61-fpscr-et-fschg)). Un entier part par `mov.l @(r0,r14),r0 ; mov.l r0,@-r15`.

```text
8c0ba3c8: fmov   @r0,fr0          ! this->tech_power (+0xD4)
8c0ba3ca: fmov   fr0,@-r15        ! argument variable : 4 octets
8c0ba3cc: mov.l  @(pool),r0       ! @stringBase0 (8C311300), format "POWER  : %f"
8c0ba3ce: mov.l  r0,@-r15         ! dernier paramètre nommé sur la pile (P2.2)
8c0ba3d4: jsr    @r0              ! njPrint
8c0ba3d8: add    #8,r15
```

- **Usage** : l'instruction qui pousse l'argument dit le type du champ lu, même quand le format
  ment. Dans `vt8C271724_v06` (8C0BA3BC), « MENTAL  : %f » reçoit `mov.l` : le champ +0xEC est un
  entier affiché avec `%f` (erreur de la source d'origine).
- **Ghidra** : les arguments empilés deviennent des écritures `pfVar[-1] = (f32)s_LIBELLE` et
  `*pfVar = this->f_XXXX` avant un `njPrint(loc)` sans format ; le libellé est dans l'écriture qui
  précède.
- **Niveau** : `-O4`.
- **Preuve** : **prouvé** (`units/TTecBarta_8C0B9A94.cpp` 8C0BA3BC `print_params`, 212 octets,
  source ci-dessous ; phase 11 US4). **Contre-épreuve** `xfail_p11_vararg_float.cpp` : le seul
  champ +0xEC déclaré `float` au lieu de `long` (`fmov` au lieu de `mov.l`). L'essai de la
  phase 10 avec `(double)tech_power` donnait aussi `MATCH` (non versionné).

```cpp
extern "C" void njPrint(long loc, const char *fmt, ...);   // 8C399EC0
class vt8C271724 { public: char pad[0xD4]; float tech_power, tech_speed, tech_scope;
    long pad_e0, tech_tp_cost, tech_charge_speed, tech_mental; void v06(); };
void vt8C271724::v06() {
    njPrint(0x1e0014, "POWER  : %f", tech_power);
    njPrint(0x1e0015, "USE_TP : %d", tech_tp_cost);
    njPrint(0x1e0016, "CH_SPD : %d", tech_charge_speed);
    njPrint(0x1e0017, "SPEED  : %f", tech_speed);
    njPrint(0x1e0018, "SCOPE  : %f", tech_scope);
    njPrint(0x1e0019, "MENTAL  : %f", tech_mental);
}
```

### P2.12 Arguments relayés sans code : la déclaration de l'appelé peut être trop courte

Une fonction qui transmet ses propres paramètres à un appelé, **dans les mêmes registres**, ne
produit aucune instruction pour eux. Une source qui déclare l'appelé avec moins de paramètres
compile donc à l'identique.

```text
8c1abe94: mov.l  r14,@-r15        ! TItemWpnFrameVisit_create_TItemShootParticle
8c1abe96: sts.l  pr,@-r15
8c1abe98: mov.l  lit(8C1AC498),r0 ! r4, r5, r6 et fr4 ne sont pas touchés
8c1abe9a: jsr    @r0
8c1abe9c: nop
…                                 ! TItemShootParticle_create (8C1AC498) lit r4, r5, r6 et fr4 :
8c1ac49c: fmov   fr4,fr15
8c1ac4a0: mov    r6,r14
8c1ac4a4: mov    r5,r13
8c1ac4a8: mov    r4,r12
```

- **Source** : `TObject *TItemShootParticle_create(TObject *parent);` suffit à la preuve, alors que
  l'appelé prend quatre arguments.
- **Lecture** : un site d'appel prouvé ne donne qu'une **borne inférieure** de l'arité. Seule la
  définition prouvée de l'appelé (ou son flot de données) la fixe. De même, `virtual void vNN();`
  déclaré pour placer les slots suivants (P4.12) ne dit rien du slot. `tools/proof_signatures.py`
  et `tools/gen_types.py` en tiennent compte ([43](43-proof-feedback.md) §1).
- **Piège voisin** : une définition vide `extern "C" void f(void) {}` (familles générées) ne dit
  rien des paramètres non plus (P1.4).
- **Niveau** : `-O2` à `-O4`.
- **Ghidra** : rien (Ghidra lit l'appelé).
- **Preuve** : **prouvé** (`units/TItemWpnFrameVisit_8C1ABE94.cpp` 8C1ABE94 déclare l'appelé avec
  un paramètre ; l'appelé 8C1AC498 lit r4..r6 et fr4).
- **Relais partiel d'un constructeur** (phase 13, [57](57-units-6.md)) : `mov r7,r14 ; mov.l
  @(48,r15),r7` puis l'appel du parent (8C0B03C4) : le constructeur fille reçoit `(a, b, liste, d)`
  et appelle `Parent(a, b, d)`. r5 et r6 passent sans code, le 4ᵉ argument (pile) devient le 3ᵉ du
  parent (r7) et la liste est gardée en r14. Le constructeur à trois arguments de la même classe
  (8C0B01D0) relaie r5..r7 sans code ; il n'y a qu'un constructeur parent à trois paramètres
  (`TTecPlayerInfluence` 8C0B6DD8). **Prouvé** (`units/TTecDeband.cpp`, `units/TTecSifta.cpp`,
  `units/TTecResta.cpp`, `units/TTecAnti.cpp`, plug-in R3).

### P2.13 Petite structure passée par valeur : copiée sur la pile, r6 reste libre

Une structure de 8 octets passée par valeur ne prend pas de registre. L'appelant réserve la zone
d'arguments (`add #-8,r15`) et y copie les mots ; les arguments scalaires suivants restent dans
r6 et r7 :

```text
8c05b914: mov.l  0x8c05b938,r0    ! 8C2FF028 = {18, 1.0f}
8c05b916: add    #-8,r15
8c05b918: mov.l  @r0,r1
8c05b91e: mov.l  @(4,r0),r0
8c05b922: mov.l  r1,@r15          ! champ 0
8c05b924: mov.l  r0,@(4,r15)      ! champ 1
8c05b926: mov.l  @(24,r4),r0      ! vtable de la cible
…                                 ! slot +0x6C
8c05b92c: jsr    @r0
8c05b92e: mov    #0,r6            ! argument suivant en r6
8c05b930: add    #8,r15
```

- **Source probable** : `struct Hit { int kind; float scale; }; static const Hit k = {18, 1.0f};
  target->apply_knockback(attacker, k, 0);` (slot 27, P4.13).
- **Niveau** : `-O4` (les deux `mov` qui échangent r4 et r5 sont dans l'ombre des chargements).
- **Ghidra** : l'appel indirect montre les deux mots comme des arguments scalaires après r6
  (`(*vtable[0x6c])(attacker, 0, DAT_8c2ff028, 0x3f800000)`) et omet la cible r4.
- **Lecture** : une copie de mots constants vers `@r15` juste avant un `jsr`, sans `add` de
  rattrapage avant l'appel, est un argument par valeur, pas une locale.
- **Structure locale** (phase 11) : `Attack a; a.type = 4; a.power = 2000.0f;
  target->receive_attack(owner, 0, a);` construit `a` dans le cadre (`mov.l r0,@r15`), puis la
  recopie dans la zone d'arguments (`add #-8,r15 ; mov.l r1,@r15 ; mov.l r0,@(4,r15)`) ;
  l'entier qui suit la structure dans la déclaration (`long sphere`) part en r6.
- **Preuve** : **prouvé** (`units/TItemEffHeaven.cpp` 8C1C6304, slot 25 `receive_attack(void *,
  long, Attack)`, phase 11 US4). Les quatre copies 8C05B910, 8C05B93C, 8C05B968, 8C05B994
  (constantes 8C2FF028..8C2FF040) restent **observées**.
- **Ordre des champs** (phase 14) : les écritures de la structure locale suivent le source.
  `a.power = power; a.kind = 19;` range d'abord le flottant (`fmov fr0,@r2` en `r15 + 4`), puis
  l'entier en `@r15`, comme `TTecBarta::on_hit_target` (8C0AD554, slot 27, `(void *, TecAttack,
  long)`). **Prouvé** (`families_p14_reps_r3ide.cpp`).

### P2.14 Premier argument `this + k` calculé dans r4 : Ghidra l'omet

Quand le premier argument est l'adresse d'un champ, mwshc la calcule **dans r4 lui-même**
(`add r0,r4` sur le registre du paramètre `this`, gardé ailleurs dans un registre sauvegardé).
Une copie du même champ vers la pile peut s'intercaler avant l'appel :

```text
8c0c706e: mov    r4,r12           ! this gardé en r12
8c0c7070: mov.l  lit(0xE4),r0
8c0c7072: mov    r15,r6           ! base de la copie locale (pas un argument)
8c0c7074: mov    r12,r5
8c0c7076: add    r0,r4            ! r4 = this + 0xE4 (tête du rayon)
8c0c7078: mov.l  lit(0xF0),r0
8c0c707a: mov.l  @r4,r3           ! copie des 3 mots de +0xE4 vers @r15 (position précédente)
8c0c707c: add    r0,r5            ! r5 = this + 0xF0 (vitesse)
8c0c707e: mov.l  @(4,r4),r1 …
8c0c7084: mov.l  lit(8C3CAEA0),r0 ! njAddVector
8c0c7088: jsr    @r0
8c0c708a: mov.l  r1,@(8,r6)
```

- **Source probable** : `NJS_POINT3 prev = this->head; njAddVector(&this->head, &this->velocity);`
  (`TObjEneNanoDragoBeam_run_task`, 8C0C7064).
- **Ghidra** : `fStack_1c = this->f_00E4; … r11_libninja_a__njAddVector(&this->f_00F0);` — un
  seul argument, et c'est le **deuxième**. Le premier (r4) disparaît parce que Ghidra le confond
  avec le paramètre `this` réécrit.
- **Lecture** : un appel de fonction à deux pointeurs montré avec un seul argument, précédé d'une
  copie de champs vers la pile, se relit au désassemblage : r4 = `this + k` donne le champ
  modifié (ici `head_x`, phase 12 [54](54-field-roles-5.md)).
- **Niveau** : `-O4` probable (copie et calcul des adresses entrelacés).
- **Preuve** : **observé** (8C0C7064..8C0C708A), non recompilé.
- **Autre cas** (phase 15, [68](68-field-roles-6.md)) : 8C08AEC0..8C08AECE
  (`TeneFakeTecThunderEff_build_bolt`) copie les trois mots de `*(this + 0x340)` dans
  `this + 0x2C` par r4, puis `jsr njSubVector` avec r5 = `*(this + 0x33C)` dans le délai.
  Ghidra montre `njSubVector(this->f_033C)` : le champ modifié est `+0x2C`, qui reçoit
  `fin − début` (et non le point d'arrivée). Observé, non recompilé.
- **Côté appelé : un nom `Classe_xxx` ne prouve pas `this`** (phase 17, [77](77-type-precision.md)
  R10). `TObjBoss2Tunnel_profile_init`/`_step`/`_get_speed` (8C042EB4..) ne sont appelées
  qu'avec `r4 = tunnel + 0x6C` (`add` puis `mov` vers r4 avant chaque `jsr`, 8C14C174) :
  elles reçoivent une structure de profil incluse, pas l'objet. Quand tous les sites passent
  « paramètre de l'appelant + k », k ≠ 0 (ou relaient un tel r4), le premier paramètre est un
  `void *`, sauf si l'appelée lit un vptr en +0x18 (objet membre, P4.13). **Observé** (14
  fonctions ; le rôle du champ +0x6C vient de l'US1, [76](76-field-roles-7.md)).

### P2.15 Champ `u16` passé en argument : le type du paramètre de l'appelée (plug-in R3)

Avec le plug-in R3 du 2 juin (`// @compiler r3ide`), l'extension d'un champ `unsigned short`
passé en argument dépend du **paramètre déclaré de l'appelée**, pas de l'appelant :

```text
appelée (…, long id)            : mov.w @(r0,r4),r6 ; … ; extu.w r6,r6 ; extu.w r6,r6 ; … ; jsr
appelée (…, unsigned short id)  : mov.w @(r0,r4),r6 ; … ; extu.w r6,r6 ; … ; jsr       (image)
cas 6 (§9)                      : mov.w @(r0,r14),r4 ; … ; jsr ; extu.w r4,r4          (image)
```

- **Source** : déclarer le paramètre `unsigned short` chez l'appelée :
  `get_entity_by_id(unsigned short id)` (8C0540E0), `TParticleCtrl_set_owner_id(…, unsigned
  short)` (8C0A798C), `TItemTimerEvent(void *, unsigned short id, long)` (8C223B64),
  `TItemEffArmorParticle_create(…, unsigned short player, …)` (8C260C28). Les conversions côté
  appelant (`(long)`, `(unsigned short)`, locale `long`, `& 0xFFFF`) ne changent rien.
- **Pièges** : le build de mars donne alors l'inverse (perte de la fonction) ; une unité qui
  dépend de ce type passe donc toute entière en `r3ide`. `TItemObject` (8C0E7650) correspond
  ainsi, mais sa voisine 8C0E7760 (`sub6x66_handler`) ne correspond pas avec le plug-in
  (allocation r9..r14, 11 écritures et 3 types de `get_player_by_id` essayés) : l'unité reste au build de mars ([52](52-units-5.md)).
- **Niveau** : `-O4`.
- **Ghidra** : paramètre `u16` déjà proposé par l'analyse (`symbols/signatures.csv` dit souvent
  `s16`/`u16` pour ces appelées).
- **Preuve** : **prouvé** (`units/TTecJelin.cpp` 8C0B3EA0, `units/TTecZarua.cpp` 8C0BB0C4,
  `units/TItemProArmorParticle.cpp` 8C260B30 et 8C260BC8, plug-in R3, phase 12 [52](52-units-5.md)).
- **Événements minute des armes** (phase 13, [57](57-units-6.md)) : le slot 54 de dix armes crée
  `new vt8C283xxx(f_01BC, f_00E6, n)` (`mov.w @(r0,r13),r6 ; … ; jsr TItemTimerEvent ; extu.w
  r6,r6`, 8C24C5FA). Avec la base déclarée `TItemTimerEventU(TObject *, unsigned short, long)`
  (`include/item_weapon.h`, macros `TIMER_EVENT_U`/`TIMER_EVENT_UF`), la fonction correspond avec
  le plug-in **et avec le build du 12 mai** ; le build de mars donne l'ancien écart « r1 au lieu de
  r6 » ([28](28-units.md)). **Prouvé** (`units/TItemWpnBag.cpp`, `TItemWpnSealNodachi.cpp`,
  `TItemWpnMuramasa.cpp`, `TItemWpnSunShade.cpp`, `TItemWpnUmbrella.cpp`, `TItemWpnScythe.cpp` ;
  phase 15 : `TItemWpnDevilCane.cpp` 8C246BEC, `TItemWpnFireWand.cpp` 8C248328).
- **Méthode d'une autre classe** (phase 15, [70](70-units-8.md)) : `apply_corner_object(unsigned
  short corner, long i)` (au lieu de `long`) fait passer `apply_data` (8C1A6A4C, `mov.w @(r0,r1),r5 ;
  … ; jsr ; extu.w r5,r5`) et `apply_corner_object` (8C1A6B20) avec le plug-in : le bloc de
  [40](40-units-4.md) (`unit_8C1A6A4C`) était ce cas. **Prouvé** (`units/unit_8C1A6A4C.cpp`).

### P2.16 `va_start` : test d'alignement de l'adresse du premier argument variable

`va_start(ap, fmt)` calcule `&fmt + 4` et teste ses deux bits bas. La forme dit le compilateur :

```text
SHC (macro de stdarg.h du SDK)            mwshc 2.4 (essai, même macro)
8c399ec6: mov.w  lit(0x88),r0             mov.l  lit(0x88),r6
8c399ec8: mov    #3,r5                    add    r15,r6
8c399ecc: add    r15,r0                   mov    r6,r1
8c399ece: add    #4,r0                    add    #4,r1
8c399ed0: tst    r0,r5                    mov    r1,r0
8c399ed2: bt     +4                       and    #3,r0
          (ap = r15+0x88+8 | +4)          tst    r0,r0
                                          bt     …
```

- **Idiome** : la macro du `stdarg.h` Hitachi du Katana SDK (R10.1, R11b) :
  `ap = ((char *)&fmt + sizeof fmt) % 4u ? … + (4u - sizeof fmt % 4u) : (char *)&fmt + sizeof fmt`.
  Le résultat est passé à `vsprintf` (8C12B92C) ou au moteur de format (`_fmtout` 8C12D9C4,
  `_fmtin` 8C12CB44).
- **Lecture** : `mov #3,rB ; tst rA,rB ; bt` avec rA = r15 + k au début d'une fonction = fonction
  variadique ; k désigne `@r15` de l'entrée (premier mot de pile : le dernier paramètre nommé,
  P2.2). Les registres lus avant (r4…) sont les autres paramètres nommés.
- **Variantes** : `mov #3` avant ou après le calcul de rA (`LSC_CallErrFunc` 8C35F356 le place en
  tête). Aucune fonction mwshc du jeu ne contient la forme `and #3,r0 ; tst r0,r0` sur une adresse
  de pile : les variadiques du cœur sont des bouts vides (`debug_printf` 8C03F2C4) ou du SDK.
- **Niveau** : SHC (non applicable) ; essai mwshc `-O4`.
- **Ghidra** : l'appelée se lit bien, avec ou sans signature :
  `vsprintf(acStack_84,fmt,&stack0x00000004)` (`&stack0x00000004` = `ap`). Ce sont les appelants qui
  perdent le format sans signature (P2.2, [60](60-varargs.md)).
- **Outil** : `tools/gen_types.py` (`_va_start_at`) s'en sert pour déclarer 7 variadiques sans
  preuve ([60](60-varargs.md)).
- **Preuve** : **observé** (8C399EC0 `njPrint`, 8C12B410 `sprintf`, 8C12B3D4 `sscanf`, 8C23C6FA
  `dbPrint`, 8C35F354, 8C36152A, 8C36264C, 8C37D5AC, 8C380CD0) ; **essai** mwshc non versionné
  (`njPrint` recompilé avec la macro : `and #3,r0 ; tst r0,r0`, 0/1 MATCH, source dans
  [60](60-varargs.md)).

### P2.17 Paramètre pointeur : son type fixe le moment de sa copie dans le prologue

```text
image (paramètre typé)     : mov.l r14,@-r15 ; mov.l r13,@-r15 ; mov r5,r14 ; sts.l pr,@-r15 ; add #-8,r15 ; mov r4,r13
converti dans le corps     : mov.l r14,@-r15 ; mov.l r13,@-r15 ; sts.l pr,@-r15 ; add #-8,r15 ; mov r4,r13 ; mov r5,r14
```

- **Source** : `void vt8C273768::hit(HitTarget *t)` (méthode du projectile `TObjEneDubLaser`,
  8C0F05A0). Avec `hit(TObject *player)` et `HitTarget *t = (HitTarget *)player;` dans le corps (ou
  des conversions à chaque usage), la copie `mov r5,r14` passe **après** `sts.l pr` et `mov r4,r13` ;
  le reste de la fonction est identique (P1.2 : entrelacement).
- **Usage** : quand seul l'ordre des copies du prologue diffère, déclarer le paramètre avec le
  type de ses usages plutôt que le convertir.
- **Niveau** : `-O4` ; même effet avec le build de mars et le plug-in R3 du 2 juin.
- **Ghidra** : rien ; le type affiché vient de la signature.
- **Preuve** : **prouvé** (`units/vt8C273768.cpp` 8C0F05A0, phase 15, [70](70-units-8.md)) ;
  **essai** : la forme convertie donne DIFF à +0x4 (8 octets avec le plug-in, 151 avec mars).
- **Sens inverse** (phase 26, [112](112-units-19.md)) : quand l'image copie le paramètre **après**
  le premier littéral (`sts.l pr ; mov.l lit,r0 ; mov r4,r13`), le déclarer `void *` et le
  convertir dans le corps (`SubHeader *cmd = (SubHeader *)p;`) : **prouvé**
  (`units/subcommand_handlers_8C1853C4.cpp` 8C185628, 8C1856F8). Contre-essai : la conversion
  d'un paramètre `InfoLine *` en `void *` déplace la copie dans 8C1DC074 (DIFF). Phase 33 : **prouvé** aussi
  par `sub6x68_handler` 8C0B4B3C (`units/TTecLuker.cpp`). Non résolu : `player_collect_technique_targets`
  8C0AF604 (image : `tst r5,r5` avant la copie de r5) garde la copie avant le test avec un paramètre
  `void *` converti ([126](126-units-26.md)).

### P2.18 Paramètre `unsigned long` qui reçoit `-1` : constante propre, chargée après le premier `push`

```text
8c23cb26: mov    #0,r0
8c23cb28: mov.l  r0,@-r15            ! 5e argument (texte = 0)
8c23cb2a: mov    #-1,r7              ! 4e argument : rgb = 0xFFFFFFFF
8c23cb2c: mov.l  r7,@-r15            ! ... et 0 poussé en 6e
8c23cb2e: mov.l  lit(8C1ABA70),r0    ! TFontSmallHelp::TFontSmallHelp
```

- **Source** : `TFontSmallHelp(TObject *parent, long id, unsigned long rgb, long f_0050, const char
  *text)` appelé par un constructeur inline avec `rgb = 0xFFFFFFFF` (`TFontSmallLobby_create`,
  8C23CB04). Le paramètre **non signé** donne une constante distincte, placée après le premier
  `mov.l r0,@-r15`. Avec `long rgb` et `-1`, mwshc sort la constante plus tôt et la partage :
  l'ordre des quatre instructions change.
- **Usage** : quand seul l'ordre d'un `mov #-1` et des `push` d'arguments diffère, essayer le type
  `unsigned long` pour le paramètre de l'appelée.
- **Niveau** : `-O4`, build de mars.
- **Ghidra** : `0xffffffff` dans les deux cas.
- **Preuve** : **prouvé** (`units/TFontSmallLobby.cpp` 8C23CB04, phase 16, [73](73-units-9.md)) ;
  **essai** : avec `long`, DIFF dans ces quatre instructions.

### P2.19 Valeur rendue étendue par l'appelant : la fonction rend un `char` ou un `short`

```text
8c3ee368: bsr    0x8c3ee626          ! _RamDownload (SHC)
8c3ee36a: mov    r14,r4
8c3ee36c: exts.b r0,r0               ! r0 rendu, étendu tout de suite
8c3ee36e: tst    r0,r0
```

- **Lecture** : l'appelant réétend un `char`/`short` rendu avant de l'utiliser, comme il étend un
  champ étroit lu en mémoire (P2.4, P8.12). Quand **tous** les appelants qui lisent r0 l'étendent
  avec une seule sorte d'extension, et qu'aucun n'utilise le mot brut (déréférence, `mov.l` du
  résultat, comparaison d'ordre, passage à un paramètre de 32 bits), la fonction rend une valeur
  étroite. Côté appelé, rien ne le montre : `return p->s;` donne le même `mov.w` pour `short` et
  pour `long`.
- **Piège** : la largeur est sûre, le signe moins. `switch_flag_is_set_current_floor` (8C03D3C4)
  est prouvé `long` alors que ses 63 appelants font `extu.b r0` (déclaration `bool`/`unsigned
  char` chez eux) ; `set_evt_script_read_byte` (8C187C90) est prouvé `char`, son appelant fait
  `extu.b`.
- **Variante** (R12 de [77]) : r0 chargé par `mov.b`/`mov.w` **sans** extension sur chaque chemin
  de retour (`rts ; mov.w @(r0,r4),r0`, 8C075EE0) : la preuve dit `char`/`short` 10 fois sur 12.
- **Ghidra** : `(int)(char)f()` chez l'appelant tant que `f` est déclarée `int`.
- **Preuve** : **observé** (phase 17, [77](77-type-precision.md) R7 : 11/12 déclarations prouvées
  de même type, 15 prototypes comparés ; 45/45 types étroits concordent avec les noms décorés
  SHC, par exemple `_dp_get_dsr__Fv`).

### P2.20 Argument chargé par `mov.b`/`mov.w` et passé sans extension : paramètre étroit

```text
8c35be3a: mov.w  @r5,r5              ! iirflt_set_delay(obj, delay_l, delay_r)
8c35be3c: mov.w  @r6,r6              ! aucun exts.w / extu.w avant l'appel
8c35be3e: bsr    0x8c35ba6a
```

- **Lecture** : réciproque de P2.4. Pour un paramètre `int`, mwshc étend toujours la valeur
  étroite lue (`mov.w ; exts.w`, contre-épreuve `xfail_short_promotion.cpp`) ; un `mov.b`/`mov.w`
  laissé tel quel dans r4..r7 jusqu'au `jsr`, **à tous les sites**, désigne un paramètre `char`
  ou `short`. Si l'appelé ne l'utilise pas (il le range ou le relaie), rien d'autre ne le dit.
- **Pile** : un 5ᵉ argument étroit est relu par l'appelé avec `mov.b`/`mov.w` dans son mot de pile
  (`mov.w @(off,r15)` à l'entrée + 0x8) ; un mot entier par `mov.l`.
- **Piège** : le signe n'est pas lu (`mov.w` étend le signe dans les deux cas). Les noms décorés
  SHC donnent non signé 16 fois sur 17 ; les preuves `decl` ne prouvent pas le signe non plus
  (P2.4).
- **Ghidra** : `(int)*(short *)p` passé à un paramètre `int`.
- **Preuve** : **observé** (phase 17, [77](77-type-precision.md) R11 et R13 : preuves 3/3 `def`
  justes, `decl` justes en largeur ; noms décorés 34/35 en largeur et en signe après le choix
  « non signé »).

### P2.21 Ordre des paramètres mêlant flottants et entiers ; arguments calculés mais non lus

- **Ordre** : les flottants vont dans fr4…fr11 et les entiers dans r4…r7 quel que soit leur rang ;
  le nom décoré ne fixe donc que l'ordre **dans chaque banc**. Mais l'ordre du source fixe l'ordre
  d'évaluation chez l'appelant et l'attribution des registres sauvegardés dans l'appelée.
  `TFogEditor::draw_diamond(float x, float y, float z, float r, unsigned long color)` (8C118714)
  et `draw_polygon(long i0, float v0, long i1, float v1, unsigned long color)` (8C118780)
  correspondent ; les ordres « entiers d'abord » donnent DIFF (appelant `draw_panel` 8C117590, registres).
- **Arguments non lus** : `TCameraEditor::move_by_dpad(Vec3f *t, Vec3f *p)` (8C0A3FE4) ne lit
  pas tout ; l'appelant calcule pourtant les deux adresses, et c'est cette pression sur les
  registres qui reproduit `update_editor` (8C0A3A5C). Complète P2.9.
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/TFogEditor.cpp`, `units/TCameraEditor.cpp`, phase 18,
  [80](80-units-11.md)).

### P2.22 Méthode virtuelle : l'arité est celle du slot, pas celle que lit la surcharge

```text
8c12b1c4: rts                        ! TOHangceilingCave01Base, slot 26 (receive_player_attack)
8c12b1c6: fldi0  fr0                 ! rend 0.0f : le slot entier rend un f32
8c086040: fldi0  fr0                 ! TObjContainerBase::v26 (floats.cpp) : même slot
```

- **Lecture** : toutes les surcharges d'une fonction virtuelle ont la liste de paramètres du slot.
  Une surcharge qui n'utilise pas les derniers ne les lit pas : son corps ne montre que le début
  de la liste (`TOMine_v26(this, hit)` lit r5, `TContainerAncient01_v26(this)` rien). L'arité du
  slot est la plus grande lue dans la famille (implémentations de la même entrée de vtable,
  rattachées à la vtable racine), si une implémentation **utilise** ce registre (déréférence,
  calcul, comparaison, rangement) ; un simple relais ne compte pas (P2.12 : les `on_draw_node`
  de `TItemWpn*` relaient fr4..fr11 à 8C3922D0). De même pour le retour : une souche
  `rts ; fldi0 fr0` (ou `fldi1`) fait de tout le slot un `f32`, même quand r0 n'est pas écrit.
- **Piège** : une preuve mwshc d'une surcharge peut déclarer moins de paramètres que le slot (les
  derniers ne servent pas) : c'est une borne inférieure, pas une contradiction. Une fonction
  partagée par plusieurs slots réunit leurs familles.
- **Ghidra** : `param_2` absent des surcharges qui ne le lisent pas ; `float` perdu.
- **Preuve** : **observé** (phase 20, [90](90-signatures-4.md) R15 et R16 : 249/275 arités
  égales aux preuves, les 24 autres des preuves plus courtes ; retours 5/5 `f32`), et **prouvé**
  pour le retour flottant (`floats.cpp`, 8C086030).

### P2.23 `mov.l @(d,Rm),r0` juste avant `rts`, non relu : la valeur rendue

```text
8c37d728: mov.l  @r3,r0
8c37d72a: rts
8c37d72c: mov.l  @(r0,r1),r0          ! mpdrv_get_dreqcount : r0 chargé dans le délai
```

- **Lecture** : mwshc et SHC ne chargent pas une valeur morte. Un chargement mémoire dans r0,
  dernier écrit avant chaque `rts` et non relu, est la valeur rendue, même sans appelant direct
  (pointeur de fonction, vtable). Preuves : 26/26 `def` rendent une valeur.
- **Piège** : pas un calcul. Une boucle SHC laisse un pointeur incrémenté mort dans r0
  (`njSetPvmTextureList` 8C3935CE : `bf.s ; add #12,r0` puis `rts ; mov.l r5,@r4`, en-tête `void`).
  Seul un **chargement** (`mov.x @…,r0`) dans le bloc du `rts` compte. Un retour `int` de
  déclaration (`decl`) peut être ignoré : 3 `decl` disent `void`.
- **Preuve** : **observé** (phase 20, [90](90-signatures-4.md) R17).

### P2.24 r0 relu sur un chemin, r0 d'un appel sur les autres : fonction `void`

- **Lecture** : sur un chemin de retour où r0 a été relu après sa dernière écriture
  (`tst #k,r0`, `cmp/eq`, rangement), la fonction ne produit pas de valeur (P2.5). Si les autres
  chemins rendent seulement le r0 d'un appel (`return f();` ou `f();` en fin de fonction), la
  fonction reste `void`, même quand `f` n'a pas de prototype. Sans aucun chemin relu, le verdict
  passe par les appelés : un appelé qui laisse r0 non écrit sur un chemin est `void`, et le
  `return f();` d'un appelé `void` aussi.
- **Piège** : `if (g) return g;` relit r0 (`tst r0,r0`) puis le rend : ici le chemin est
  « frais » (r0 réécrit par `mov r14,r0`), pas relu (`window_frame_create` 8C0DE85C). Un fr0
  calculé sur un chemin laisse ouvert un retour `f32`.
- **Preuve** : **observé** (phase 20, [90](90-signatures-4.md) R19 : 13/13 et 22/22 retours des
  preuves).
- **Variante** (phase 23, [103](103-signatures-6.md) R28) : r0 rendu tel quel après avoir été
  **utilisé par la fonction elle-même** (sujet d'un `switch` hors bornes, `tst r0,r0 ; bt sortie`,
  rangé en mémoire) compte comme relu. Forme typique : `jsr get_state ; cmp/gt ; bt sortie` puis
  des cas `jsr se_play ; bra sortie`. 47/47 retours `void` des preuves.

---

### P2.25 Paramètre transmis tel quel à l'appelée : le littéral chargé après `sts.l pr`

```text
8c187eec: sts.l   pr,@-r15
8c187eee: mov.l   lit(8C09E638),r0   ! appelée ; r4 reçu, laissé tel quel
8c187ef0: jsr     @r0
```

- **Source** : `void set_evt_op_stop(void *ev) { map_enemy_sets_spawn_wave(ev); set_evt_stopped =
  1; }` (8C187EEC). L'appelée prend le paramètre reçu, r4 n'est pas touché.
- **Contre-essai** : sans paramètre transmis (`f()` sans argument), mwshc charge le littéral
  **avant** `sts.l pr` (`mov.l lit,r0 ; sts.l pr,@-r15`).
- **Usage** : un `sts.l pr` en première instruction d'une fonction courte, sans écriture de r4
  avant le `jsr`, indique que r4 est transmis : donner un paramètre à l'appelée et à l'appelante.
- **Niveau** : `-O4`, trois builds.
- **Ghidra** : `map_enemy_sets_spawn_wave();` sans argument si la signature de l'appelée est vide.
- **Preuve** : **prouvé** (`units/str_judgemes0.cpp`, phase 20, [91](91-units-13.md)) ; contre-essai
  non versionné (même fichier sans paramètre).
- **Contre-essai prouvé (phase 23)** : slot 57 de `TItemWpnRikoSlicer` (8C24AAB4). L'image charge
  le littéral de la globale avant `sts.l pr`. Appelée comme méthode (`FUN_8c075040()`, `this`
  transmis), mwshc le charge après. Déclarée libre et sans paramètre
  (`weapon_draw_push_render_state()`), l'unité correspond (`units/TItemWpnRikoSlicer.cpp`, [102](102-units-16b.md)).

---

### P2.26 `return r = K;` : l'affectation dans le `return` change l'allocation de la boucle

- **Symptôme** : dans une fonction qui garde un résultat `r` (rendu à la fin) et une boucle d'attente qui
  teste `r` contre trois constantes (`r == -0xFF || r == -0xFD || r == -0xFB`), l'image met `r` dans
  r11 et les trois constantes sorties de la boucle dans r14..r12 ; mwshc fait l'inverse.
- **Source** : la sortie d'erreur de la boucle écrite `return r = 0xFFFF0000;` (et non `return
  0xFFFF0000;`, ni `r = 0xFFFF0000; return r;`, qui laissent l'écart). Complément :
  `if ((r = f()) != -1) g = r; else return r;` place le `bt.s` vers la sortie avant le stockage.
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/TAdVmuSaveCheck.cpp` `vmu_begin_save_guild_card_file` 8C1813EC,
  phase 21, [93](93-units-14.md)) ; formes voisines : **essai** (distance 12 et 16 instructions).

---

### P2.27 `mov rN,r0` juste avant `rts`, rN = résultat d'un appel gardé : la valeur rendue

```text
8c0104b0: jsr     @r0               ! THeap_heap_alloc (TObjCollision_create 8C0104A0)
8c0104b4: tst     r0,r0
8c0104b6: bt.s    0x8c0104c6
8c0104b8: mov     r0,r14            ! p gardé dans un registre sauvegardé
...                                  ! if (p) ctor(p, ...)
8c0104c6: mov     r14,r0            ! recopié dans r0, non relu
8c0104cc: rts
```

- **Lecture** : r0 **écrit par la fonction elle-même** (recopie d'un registre qui tient le
  résultat d'un appel, ou une constante) et non relu avant chaque `rts` : `return p;`. mwshc et
  SHC n'écrivent pas une valeur morte dans r0. Cas type : les fabriques `create`
  (`p = new T(...); return p;`, P4.4), les fonctions SDK qui rendent un code d'erreur
  (`sdShotSetPan`, `sdMemBlkExecuteCallback` : `mov r13,r0 ; ... ; rts`).
- **Piège** : sans cette recopie (r0 laissé tel quel par le dernier `jsr`, ou appel terminal),
  `void f(){ g(); }` et `int f(){ return g(); }` donnent le même code : indécidable (P2.24).
  Le verdict « r0 registre de travail ignoré par les appelants » était faux pour ces fonctions
  (10 preuves, 7 en-têtes Katana `int`).
- **Ghidra** : `void` sans prototype ; le `new T` rendu est perdu chez l'appelant.
- **Preuve** : **observé** (phase 22, [99](99-signatures-5.md) R23 : 480/480 preuves `def` à
  valeur ; 7/7 en-têtes Katana).

### P2.28 Paramètre lu sans usage qui le type : recopie morte, addition, test d'égalité

```text
8c0ef7bc: mov     r4,r13            ! TODoorAncient01_create(void *rec) : r13 jamais relu
8c0431da: add     r5,r0             ! TDebugEditInt_move_cursor(this, int delta)
```

- **Lecture** : un registre r4..r7 lu avant écriture, même seulement recopié (dans un registre
  sauvegardé que rien ne relit), additionné ou testé (`tst`, `cmp/eq`), est un paramètre
  déclaré : le compilateur ne lit pas un registre non initialisé. L'arité vaut (184/184 preuves) ;
  le type ne se lit pas (160 pointeurs, 24 entiers dans les preuves : `void *` par défaut).
- **Piège** : l'arité du dernier paramètre reste soumise aux gardes des sites d'appel (P2.9).
- **Preuve** : **observé** (phase 22, [99](99-signatures-5.md) R24).

### P2.29 Paramètre seulement rangé en mémoire (mot) : arité sûre, type inconnu

```text
8c3c4492: mov.l   r4,@r1            ! kmSetGlobalClipping(x, y) : r4, r5 rangés dans des globales
8c365dec: mov.l   r5,@(40,r4)       ! SJRBF_EntryErrFunc : r5, r6 rangés dans l'objet
```

- **Lecture** : un registre rangé en mot (`mov.l rN,@…`, pile comprise) est un paramètre
  (150/150 preuves). Le type n'est pas établi : 62 `int`, 62 pointeurs, 8 `u32` dans les
  preuves. Écrit `int` par défaut ; un pointeur seulement si tous les appelants passent un
  pointeur typé.
- **Preuve** : **observé** (phase 22, [99](99-signatures-5.md) R25).

---

### P2.30 Appel à une fonction sans paramètre avec `this` dans r4 : relecture de `this` dans r4

Constructeurs d'écrans frontaux (`TAdHardwareRegister` 8C23CD20, `TAdSerialEntry` 8C1E6C64,
`TAdSerialRegister` 8C2668F0) : après des appels, `this` (rangé sur la pile, P3.5) est relu par
`mov.l @r15,r4 ; mov.l @(k,r4),r0` avant un `switch`, puis le premier cas appelle
`flash_reg_get_n1`/`_s1` par `jsr ; nop`. mwshc, avec la déclaration `(void)`, relit `this` dans r0.

- **Source** : l'appel passe `this` (`flash_reg_get_n1_obj(this)`, prototype à un paramètre déclaré à la
  même adresse) ; l'appelée ne lit pas r4 (P2.9). Le chargement de r4 sert aussi la lecture du champ.
  Essais sans effet : copie de `this`, accesseur inline, ordre des écritures, `if` en chaîne, trois builds.
- **Ghidra** : invisible (la fonction reste `(void)`, prouvée telle dans `flash_reg.cpp`).
- **Preuve** : **prouvé** (`units/TAdHardwareRegister.cpp`, `units/vt8C283468.cpp`,
  `units/TAdSerialRegister.cpp`, phase 22).
- **Autres cas (phase 23)** : `this` relu dans r4 avant l'appel au compte des cartes
  (8C2075C4, qui écrase r4 sans le lire) : la fonction est une méthode (`count_used()`),
  `units/TWindowSubComCardList.cpp`. Phase 29 : `TWindowSubShortCut_run_task` écrit `mov r14,r4`
  (this) dans le délai du `jsr` vers `create_confirm_menu` 8C21AB00 (et 8C21ABC8, 8C21AC4C) ;
  l'unité `units/TWindowSubShortCut.cpp` les déclare membres, `families_p14_r3ide.cpp` les prouve
  `(void)` : méthodes dont `this` n'est pas lu, signature en forme libre (P2.9, [119](119-signatures-8.md)).
  L'interpréteur de quête (8C16C658) garde l'opcode dans r4 :
  le décodeur de la table le reçoit (`decode(op)` ; 8C16C6F0 relit le handler à +4 de la même
  entrée), `units/unit_8C16C328.cpp` ([102](102-units-16b.md)).

### P2.31 Ordre d'évaluation des arguments : la place du flottant dans le prototype

Les arguments sont évalués de droite à gauche (P2.3) ; un flottant va dans fr4 quel que soit son rang
(P2.21), mais son rang fixe **quand** il est chargé.

```text
8c0a0830: mov    r13,r6     ! out          (évalué en premier : dernier argument)
8c0a0832: fmov   fr0,fr4    ! step
8c0a0834: mov    r14,r5     ! to
8c0a0836: jsr    @r0 ; mov r13,r4
```

- **Source** : `vec3_step_toward(float *from, float *to, float step, float *out)` (8C0C553C) ; avec le
  prototype `(from, to, out, step)` de `symbols/signatures.csv`, `fmov fr0,fr4` passe avant `mov r13,r6`
  (DIFF de 2 instructions dans `vec3_follow_within_distance` 8C0A07DC).
- **Lecture** : chez l'appelant, l'ordre `r6, fr4, r5, r4` (ou `fr4` entre deux registres entiers)
  donne le rang du flottant ; à reporter dans les signatures.
- **Preuve** : **prouvé** (`units/gap_8C0A0658.cpp`, `units/camera_8C0A5048.cpp`, phase 22,
  [97](97-units-15a.md)).
- **Phase 24 US1** ([105](105-units-17a.md)) : flottant en tête (chargé en dernier) dans
  `snap_to_floor(float, Vec3f *)` (`TObjGyaranzoMine`) et `entity_apply_gravity_and_land(e, float,
  long)` 8C04A798 (`TObjNpcTown`) ; flottant en dernier (chargé en premier, `fmov @r2,fr4` avant
  `mov r11,r5`) dans le constructeur `TWindowFukidasi(owner, anchor, float)` 8C0DEB98
  (`unit_8C0DDF9C`).

### P2.32 Paramètre étroit : le transtypage explicite n'étend qu'avec un paramètre `long`

- **Symptôme** : `extu.b r0,r4` juste avant un `jsr` (l'argument vient d'un appel ou d'un calcul).
- **Source** : la fonction appelée est déclarée avec un paramètre `long` et l'appelant écrit
  `(unsigned char)g` : `sjis_to_glyph_index((unsigned char)(d + '0'))`,
  `font_prepare_glyph_quad((unsigned char)g, …)` (`TWindowPartSmallText::draw` 8C0E2078). Avec un
  paramètre `unsigned char`, mwshc **supprime** le transtypage (aucune extension chez l'appelant,
  P2.20) : DIFF.
- **Corollaire** : la même fonction peut paraître déclarée `unsigned short` dans une unité (argument
  `u16` passé tel quel, `window_text_measure` 8C0E268C) et `long` dans une autre ; la déclaration
  d'origine est probablement `long`, les extensions viennent des transtypages des appelants.
- **Preuve** : **prouvé** (`units/TWindowPartSmallText.cpp`, plug-in R3, phase 22).

### P2.33 Registre « fixé » à l'appel mais jamais écrit pour lui : pas un argument

```text
8c017ca0: mov    #32,r4            ! r4 = décalage du champ, pas un argument
8c017ca2: mov.l  lit(rader_map_hide),r1
8c017ca4: or     #1,r0
8c017ca6: mov    r0,r3
8c017ca8: mov    r4,r0             ! dernière touche de r4 avant l'appel : une LECTURE
8c017caa: jsr    @r1               ! rader_map_hide() ; r4 = 32 « fixé » mais sans rôle d'argument
8c017cac: mov.w  r3,@(r0,r5)
```

- **Lecture** : le registre qui suit le dernier paramètre lu par l'appelée est souvent posé à
  tous les sites (P2.9). En remontant depuis le délai du `jsr` (code linéaire, branchements
  conditionnels franchis par leur chute), on regarde la **dernière instruction qui touche** ce
  registre. Si c'est une écriture que rien ne relit avant l'appel, la valeur est posée pour
  l'appel (mwshc ne laisse pas d'écriture morte) : argument possible. Si c'est une lecture
  (temporaire, index `@(r0,rN)`, copie), ou si le registre vient d'un bloc antérieur, ce n'est
  pas un argument posé. Quand c'est vrai à **tous** les sites, l'arité lue dans l'appelée vaut :
  59/59 preuves. L'écriture morte, elle, ne tranche pas (10 paramètres réels contre 22 preuves
  plus courtes, souvent des preuves isolées de l'appelant : `TObjRain::TObjRain(parent)` prouvé
  seul, alors que `TObjRainCtrl.cpp` déclare `(parent, long n)` et passe `mov #9,r6`).
- **Outil** : `site_last_touch` de `tools/signatures/synth.py` ([103](103-signatures-6.md) R26).
- **Preuve** : **observé** (phase 23, comparaison aux preuves).

### P2.34 Paramètre transmis dans un AUTRE registre d'argument : lecture explicite

```text
8c15cde8: mov    r4,r14            ! TOSensor_play_on_se(this) : r4 gardé
...
8c15ce4e: mov    r14,r6
8c15ce52: mov    r14,r5            ! puis passé en r5 (et r14+60 en r6) à se_play_at
8c15ce54: jsr    @r0
```

- **Lecture** : un relais sans code (P2.12) garde le registre à sa place. Un paramètre recopié
  puis passé dans un autre registre d'argument est lu explicitement : c'est un paramètre, même
  s'il est le dernier et que la fonction a des appelants directs. Type non établi (`void *` par
  défaut, comme P2.28).
- **Preuve** : **observé** (phase 23, [103](103-signatures-6.md) R29 : 6/6 preuves).

### P2.35 Corps vide `rts ; nop` dans une famille de méthodes virtuelles : slot `void`

```text
8c086058: rts                      ! TObjContainerBase::open() {}
8c08605a: nop                      ! r0 et fr0 non écrits
```

- **Lecture** : l'implémentation de base vide d'un slot (`virtual void f() {}`) ne pose ni r0 ni
  fr0. Quand aucune autre implémentation ne décide du retour (toutes « r0 de travail »), le slot
  est `void`. Sur les familles qui ont un tel corps vide : 729 retours `void` prouvés contre 3
  valeurs (dont deux constructeurs placés par erreur dans un slot `render`, [90](90-signatures-4.md)
  §7) et 6 `f32` (exclus : un talon `rts ; fldi0 fr0` fait un slot flottant, R16).
- **Piège** : un corps vide partagé par plusieurs slots ne dit rien d'un slot qui a déjà une
  implémentation à valeur ; la règle ne joue qu'à défaut d'autre verdict.
- **Preuve** : **observé** (phase 23, [103](103-signatures-6.md) R30).

### P2.36 Paramètre recopié dans une variable locale : la copie du prologue change de place

- **Symptôme** : l'image ne range pas le paramètre `len` (r5) dans son registre sauvegardé au
  prologue ; la copie arrive plus tard et les registres de la boucle changent
  (`dispatch_received_subcommands` 8C036F7C).
- **Source** : `long size = len;` en tête de fonction, puis `size` seul dans le corps. Écrit
  directement sur le paramètre (`len -= n * 4`), mwshc copie r5 dès le prologue : DIFF.
- **Preuve** : **prouvé** (`units/TGameProtocol.cpp`, plug-in R3, phase 23, [101](101-units-16a.md)).

### P2.37 Registre laissé tel quel à un appel virtuel : l'arité du slot décide

```text
8c03325c: mov.l  @(24,r4),r0      ! TObject_run_tasks : enfant->run_task()
8c03325e: mov.l  @(12,r0),r0      ! slot 1 (+0x0C) de la racine TObject
8c033260: jsr    @r0              ! r5..r7 encore ceux de l'appelant
```

- **Lecture** : à un appel virtuel (P4.13), un registre r5..r7 que l'appelant n'a pas touché
  contient son propre paramètre de même rang. Si le slot appelé prend ce rang (arité de la
  famille, P2.22), c'est un argument relayé sans code (P2.12) : l'appelant a ce paramètre. Au-delà
  de l'arité du slot, c'est un déchet : il ne prouve rien. Le slot se lit au désassemblage :
  vtable lue à +0x18 (ou au vptr de la classe du `this`), mot `off` → slot (off − 8) / 4.
  Receveur de classe inconnue (boucle sur des enfants) avec vptr en +0x18 : toutes les familles
  racines de `TObject` qui ont ce slot doivent s'accorder.
- **Preuve** : **observé** (phase 24, [107](107-signatures-7.md) V1 : 326/326 registres « déchet »
  contre les preuves ; aucune preuve pour le cas « relayé »).

### P2.38 `return g();` contre `g();` : mêmes octets, lecture minimale `void`

- **Lecture** : une fonction dont r0 n'est, sur chaque chemin, que relu après sa dernière
  écriture ou laissé par le dernier appel ne prouve pas son retour : `void f(){ g(); }` et
  `int f(){ return g(); }` donnent le même code (P2.27). Si aucun appelant ne lit r0, la lecture
  minimale `void` compile à l'identique (52 preuves `void` sur 53 dans le code mwshc ; l'autre rend
  un `T *` d'allocation). Dans les bibliothèques SHC, les en-têtes Katana disent 65 `void` contre
  13 valeurs : ne pas l'appliquer hors du code du jeu.
- **Inverse** : une preuve `def` qui écrit `void` ne prouve pas non plus l'absence de valeur ; si
  un appelant lit r0 ou fr0 juste après l'appel, la fonction rend la valeur de son dernier appel
  (`vec3_normalize_safe` 8C04209C laisse dans fr0 la longueur de `njUnitVector` ; 26 appelants la
  lisent ; trois unités la déclarent `float`).
- **Preuve** : **observé** (phase 24, [107](107-signatures-7.md) V6, V8).

### P2.39 Valeur calculée dans r0 et non relue avant `rts` : la valeur rendue

- **Lecture** : extension de P2.23 et P2.27 : r0 écrit par la fonction sur chaque chemin et non
  relu avant `rts` (calcul, pas seulement un chargement) est la valeur rendue, même sans appelant
  qui la lise. Preuves mwshc : 176 valeurs pour 1 `void` (`short_mail_swap_entries`). Piège : la
  boucle SHC qui laisse un pointeur mort dans r0 (`njSetPvmTextureList`, P2.23) ; en-têtes Katana :
  77/81.
- **Preuve** : **observé** (phase 24, [107](107-signatures-7.md) V5).

### P2.40 `add #k,r4` dans le délai du `jsr` : pointeur intérieur, pas `this`

```text
8c1f1fa8: mov.l  @r15,r4          ! la fenêtre, relue sur la pile
8c1f1faa: mov.l  lit(8C1F20BC),r0
8c1f1fac: jsr    @r0              ! TWindowComCard_set_card_text(&w->parts, …)
8c1f1fae: add    #44,r4
```

- **Lecture** : quand la dernière écriture de r4 avant chaque appel est `add #k,r4` (k ≠ 0),
  l'appelée reçoit l'adresse d'un membre, pas l'objet : le préfixe de classe de son nom ne type
  pas r4 (P4.29, variante de docs/77 R10 où l'objet vient d'un chargement et non d'un paramètre).
- **Preuve** : **observé** (phase 24, [107](107-signatures-7.md) V7).

### P2.41 Locale allouée dans un registre d'argument : argument sans `mov`

```text
8c07ca60: mov.l  @(r0,r14),r6     ! s = &t->spheres[i] calculé dans r6
8c07ca62: add    r1,r6
…
8c07ca7c: mov.l  @(r0,r13),r5     ! owner
8c07ca84: jsr    @r0              ! t->receive_attack(owner, hit, s) : r6 jamais recopié
```

- **Lecture** : contrepartie de P2.33. Un registre r5..r7 non écrit juste avant l'appel peut être
  un **vrai** argument quand la locale qu'il porte (ici la sphère de la boucle) a été allouée
  directement dans ce registre. Le slot +0x6C `receive_attack(attacker, HitInfo hit, Sphere *s)`
  le confirme : la valeur est utile à l'appelée, et `TObjEneNanoDragoLaser` passe 0 au même rang.
- **Source** : `Sphere *s = &t->spheres[i]; if (s->flags & 0x8000000) { t->receive_attack(owner,
  d->hit, s); … }` (la structure `HitInfo` de 8 octets passe par la pile).
- **Preuve** : **prouvé** (`units/TObjBoss1Crater.cpp` 8C07CA40, `units/TObjEneDD_Damage.cpp`,
  plug-in R3, phase 24, [105](105-units-17a.md)).

### P2.42 `mov rN,r0` (paramètre, ou paramètre + k) juste avant `rts` : la fonction rend son paramètre

```text
8c172f44: mov    r5,r14           ! quest_text_expand_tags(src, dst) : dst gardé dans r14
…
8c172f94: mov    r14,r0           ! return dst;
8c172f96: mov.l  @r5,r4
…
8c172fa2: rts
8c172fa4: mov.l  @r15+,r14
```

- **Lecture** : r0 écrit, sur chaque chemin, par une copie d'un paramètre (rang 1 à 4, ou un mot
  de pile), éventuellement plus une constante ou mêlé à une constante (`return p ? p : 0;`), et
  non relu avant `rts` : la fonction rend une valeur (pas d'écriture morte chez mwshc, P2.39). Le
  type est celui du paramètre quand chaque chemin rend ce même paramètre tel quel
  (`char *strcpy_like(char *d, …)` : `return d;`), sinon un entier non établi (`r7 + 15` des
  `ask_score_rule_*` : un score). `this` + k reste P2.27.
- **Ghidra** : sans prototype, `return param_2;` n'apparaît que si le retour est déclaré.
- **Preuve** : **prouvé** pour la forme simple (`quest_text_expand_tags` 8C172F40 : preuve
  `def` à valeur `char *` ; les preuves de la règle concordent toutes) ; le reste **observé** (phase 29, [119](119-signatures-8.md) W4 ; 4/4 preuves concordent).

### P2.43 `jsr @rN` (appel indirect) fusionné avec `mov #0,r0` avant `rts` : valeur de l'appel ou 0

```text
8c1a97bc: jsr    @r0              ! local_player_is_dead : p = get_local_player()
8c1a97c0: tst    r0,r0
8c1a97c2: bf     0x8c1a97c8
8c1a97c4: bra    0x8c1a97d6
8c1a97c6: mov    #0,r0            ! p == 0 : return 0;
8c1a97c8: mov    r0,r4
8c1a97ca: mov.l  @(24,r4),r0      ! vptr
…
8c1a97d2: jsr    @r0              ! return p->vf();  (slot +0xB0)
8c1a97d4: nop
8c1a97d6: lds.l  @r15+,pr
8c1a97d8: rts
```

- **Lecture** : `return p ? p->vf() : 0;`. Sur un chemin r0 vient d'un appel par pointeur (slot
  virtuel ou rappel), sur l'autre d'une constante ; si un appelant lit r0 après l'appel, l'appel
  indirect rend une valeur et la fonction aussi (extension de [107](107-signatures-7.md) V4, qui
  n'admettait l'appel indirect que seul sur son chemin).
- **Preuve** : **observé** (phase 29, [119](119-signatures-8.md) W5 ; 5/5 preuves à valeur, dont
  `TGroupSetEditor_create_by_type` 8C08DAF8).

### P2.44 fr0 écrit puis relu avant `rts` (ou jamais écrit) : pas de retour `float`

```text
8c0788ee: bf     0x8c0788fc
…
8c0788f8: jsr    @r0              ! njRotateZ(0, -ang) : fr0 détruit par l'appel
8c0788fa: neg    r1,r5
8c0788fc: lds.l  @r15+,pr
8c0788fe: rts                     ! fr0 = celui de l'appelé (sans prototype f32), non frais
```

- **Lecture** : comme r0 ([P2.5](#p25-valeur-de-retour-r0-de-travail-booléens)), mwshc ne laisse pas
  d'écriture morte dans fr0. Une fonction `float` écrit fr0 juste avant `rts` sans le relire. Si,
  sur chaque chemin, fr0 a été relu après sa dernière écriture (stocké, comparé, passé), ou vient
  d'un appel indirect ou d'un appelé non `f32`, la fonction ne rend pas de `float`.
- **Preuve** : **observé** (phase 32, [125](125-signatures-9.md) X1 ; preuves du jeu sans r0 frais :
  36 `f32` dont 34 avec fr0 frais et 2 avec le fr0 d'un appelé ; 0 `f32` parmi ~2 400 sans fr0 frais).

### P2.45 `fschg` / `frchg` : paires et banques, lectures de fr4..fr11 sans paramètre

```text
8c38afb8: fschg                   ! njRotateZ (SDK, assembleur) : SZ=1
8c38afba: fmov   fr1,fr8          ! dr0 -> dr8 (paire)
…
8c38afc4: frchg                   ! banque XF
8c38afc6: fmov   @r4+,fr0         ! chargement de la matrice dans la banque 1
```

- **Lecture** : les routines du SDK qui basculent `FPSCR.SZ` ou `FR` déplacent des paires et
  changent de banque. Le flot y voit des lectures de fr4..fr11 qui ne sont pas des paramètres
  (`njRotateZ(void * m, s32 ang)` : aucun flottant). Ces lectures fantômes remontent chez les
  appelants qui « transmettent » fr4..fr11 (`on_draw_node` des armes). Prototype de l'en-tête
  Katana pour les flottants ; chez l'appelant, un flottant seulement transmis à un appelé dont le
  prototype ne le prend pas n'est pas un paramètre.
- **Preuve** : **observé** (phase 32, [125](125-signatures-9.md) X9 et X10 ; 19/19 preuves
  `on_draw_node` concordantes, adresses 8C38AF6C, 8C0788D0).

### P2.46 Registre d'écriture morte avant chaque `jsr` : argument non lu

```text
8c01f2a0: mov.l  0x8c01f4c8,r0       ! 8c020db0 (lit r4 seulement)
8c01f2a2: jsr    @r0
8c01f2a4: mov    r14,r5              ! r5 écrit pour l'appel, relu par personne
8c01f2a6: mov.l  @r15,r4
8c01f2a8: mov.l  0x8c01f4cc,r0       ! 8c01fc94 : même séquence (this, r14)
```

- **Lecture** : mwshc et SHC ne laissent pas d'écriture morte. Un registre d'argument écrit
  avant l'appel (bloc linéaire, délai compris) et relu par rien avant le `jsr`, **à chaque site**,
  est un argument de la source, même si l'appelée ne le lit pas. Forme `own` comprise : l'appelant
  réécrit son propre rN (`mov r14,r4` après un appel qui a détruit r4, cf. P2.9).
- **Pièges** : ne pas franchir un branchement conditionnel en remontant (compteur de boucle
  `add #1,r5` relu en tête de boucle, 8C08B682) ; exclure le registre de la cible (`jsr @r5`
  après `mov.l lit,r5`, 8C037DAC). Un seul site sans écriture morte : indécidable (P2.9).
- **Ghidra** : l'argument apparaît aux appels décompilés ; typé `int` (non lu).
- **Preuve** : **observé** (phase 34, [129](129-signatures-10.md) Y1). Sources qui contraignent
  les octets : noms décorés 25/25, en-têtes Katana 6/6, `decl` des appelants prouvés 20/20. Les
  `def` de l'appelée (corps qui ne lit pas rN) sont libres : 41 gardent l'argument, 66 l'omettent.

### P2.47 Caractère passé tel quel : `mov.b @rS,r4` sans `exts.b` avant le `jsr`

```text
8c19ab24: mov.b  @r11,r4          ! c = *s, chargé directement dans r4
8c19ab26: extu.b r4,r0
8c19ab28: cmp/eq #32,r0
…
8c19ab42: mov.l  lit(small_font_map_char),r0
8c19ab44: jsr    @r0
8c19ab46: nop                     ! pas de exts.b r?,r4
```

- **Source** : `char c = *s++; … g = small_font_map_char(c);` avec le prototype
  `long small_font_map_char(char c)`. Avec un paramètre `long`, mwshc charge l'octet dans un autre
  registre et met `exts.b rN,r4` dans le délai du `jsr` (DIFF). Le registre de la locale suit celui
  de l'argument.
- **Ghidra** : rien ; le type `char` du paramètre se lit au site d'appel.
- **Preuve** : **prouvé** (`units/unit_8C19A8D8.cpp` 8C19AAD4, phase 35, [130](130-units-28.md)).

## 3. Niveaux d'optimisation

Le niveau **varie d'une unité de traduction à l'autre** : sur 135 sources d'unités de la phase 7,
122 correspondent de `-O2` à `-O4`, 7 exigent `-O2`, 6 exigent `-O3` ou plus
([28](28-units.md)). Les unités des phases 8 et 9 sont toutes en `-O4` (aucune n'a exigé
`-O2`). Aucune fonction ne sépare `-O3` de `-O4`. Les marqueurs ci-dessous permettent de dater
une unité avant d'écrire sa source.

| Marqueur | `-O2` | `-O3`/`-O4` | Pattern |
|---|---|---|---|
| condition rangée dans une variable `int` puis testée | `movt ; tst ; bt` (ou `subc`) | branche directe | P3.1, P3.2 |
| `tab[i]` sur un tableau de pointeurs, `i` entier | `mov #4 ; mul.l ; sts macl` | `shll2` | P3.3 |
| `x &= ~1` dans une boucle | `shlr ; shll` | constante sortie dans un registre conservé | P3.4 |
| constructeur qui appelle une méthode après nom et taille | `this` reste dans r14 | `this` rangé en `@r15` puis relu | P3.5 |
| adresses de base dans une boucle | recalculées | réduites en pointeurs | P3.6 |

### P3.1 Prédicat matérialisé `movt`

```text
8c02bbbc: mov.l  @(4,r4),r0
8c02bbbe: cmp/pz r0
8c02bbc0: movt   r0               ! le booléen est calculé…
8c02bbc2: tst    r0,r0            ! …puis testé
8c02bbc4: bt     0x8c02bbee
```

- **Source** : une condition rangée dans une variable `int`, puis testée :
  `int ok = cmd->team_number >= 0; if (ok) …` ; `int remote = !is_local; if (remote) …` ;
  `int is3 = player_type == 3; if (is3) …`.
- **Niveau** : `-O2`. En `-O3`/`-O4`, la variable disparaît et le test devient `bf` direct.
- **Essais qui ne le donnent pas** : `!(x<0)`, `?:`, `bool`, méthode inline, `>>31`, casts,
  `-opt nopeephole` ([14](14-proofs.md), échecs) : la clé est la variable `int` **et** `-O2`.
- **Ghidra** : invisible, le C montre un `if` ordinaire.
- **Preuve** : **prouvé** (`player_o2.cpp`, 12 fonctions) ; **contre-épreuve**
  `xfail_predicate_o4.cpp` (même source en `-O4` : 0/10).

- **Valeur gardée après une jointure** (phase 14) : `long done = 0; switch (s) { case 0: …
  done = !accept_word(w); break; case 1: done = open_number_input(); }  if (done) …` avec une
  méthode inline qui rend 1 ou 0 donne `mov #1,r1` / `mov #0,r1` dans les deux branches, puis
  `tst r1,r1 ; movt r14` **en `-O4`** : la variable survit à la jointure. La branche « rend 1 »
  doit être écrite d'abord (`if (k != 7) { … return 1; } return 0;`). **Prouvé**
  (`families_p14_reps.cpp` 8C2146E0).

### P3.2 Prédicat matérialisé `subc`

```text
8c077d32: and    #32,r0
8c077d34: tst    r0,r0            ! T = (x & 0x20) == 0
8c077d36: subc   r1,r1            ! r1 = -T
8c077d38: add    #1,r1            ! r1 = 1 - T = (x & 0x20) != 0
8c077d3a: tst    r1,r1
8c077d3c: bt     0x8c077d4c
```

- **Source** : `int flag = (owner->f_0310 & 0x20) != 0; if (flag) …` en `-O2`
  (`TItemWpnCane::v49`).
- **Variante `-O4`** : `long on = cond ? 1 : 0; if (!on) …` garde `tst ; subc ; add #1 ; tst`
  **même en `-O4`** ; `int on = cond != 0` le perd. Le `subc` seul ne date donc pas l'unité.
  Avec une comparaison : `cmp/eq ; movt` (`TItemObjMoonAtomizer`, `TItemObjStarAtomizer`).
  `return !on;` sur un tel prédicat produit aussi `subc` ; `!(f & 0x100)` produit `tst ; movt`
  ([36](36-units-3.md)). Dans une condition chaînée, chaque terme garde sa matérialisation :
  `if (dead || (is3 = p->type == 3 ? 1 : 0) != 0 || (is6 = …) != 0)` (8C03B930, phase 11).
- **Preuve** : **prouvé** (`units/TItemWpnCane.cpp`, `units/vt8C27824C.cpp`, `units/vt8C26CE84.cpp`…) ; **contre-épreuves**
  `xfail_unit_predicate_o4.cpp` (Cane en `-O4`) et `xfail_p8_predicate_o4.cpp` (`int on = … != 0`
  en `-O4`).

### P3.3 Index de tableau : `shll2` ou `mul.l`

```text
image (-O3+) :  mov.l lit(player_array),r0 ; shll2 r4 ; mov.l @(r0,r4),r0
mwshc -O2    :  mov #4,r0 ; mul.l r0,r4 ; sts macl,r4 ; mov.l lit(player_array),r0 ; … mov.l @(r0,r4),r0
```

- **Source** : `return player_array[client_id];` (`int client_id`).
- **En `-O2`** : pour retrouver `shll2`, écrire le décalage :
  `*(T **)((char *)player_array + (id << 2))` (recette trouvée aussi par le projet PAL).
- **Variantes** : `long sector = 0x800;` puis `x * sector` garde `mul.l` à tout niveau
  (constante dans une locale, [36](36-units-3.md)). **Propre au build du 21 mars** : le `mwshc` du
  12 mai 2000 (R3) propage la constante puis réduit en `shll8 ; shll2 ; shll` ; aucune des 7
  écritures essayées ne redonne `mul.l lit(0x800)` avec lui (8C033D18, **essai**,
  [50](50-toolchain-search.md) §2.2). Le plug-in R3 du 2 juin fait de même à `-O1`, `-O2`, `-O3`
  et `-O4` (phase 12, [52](52-units-5.md)) : seul le build de mars garde le `mul.l`. Une taille d'élément non puissance de 2 donne
  `mov #k ; mul.l` (`mov #12` et `mov #24` pour les tables de pointeurs de membres, P4.15).
- **Preuve** : **prouvé** (`player_handlers.cpp` 8C021EF8 en `-O4`) ; **contre-épreuve**
  `xfail_opt_level.cpp` (`-O2` : `mul.l`).

### P3.4 `x &= ~1` : `shlr ; shll` ou constante sortie

Dans `TObject::run_tasks` (8C0331E4), `node->m_flags &= ~1` :

```text
mwshc -O2 :  shlr r3 ; shll r3 ; mov r3,r0 ; mov.w r0,@(4,r13)
image     :  mov.l lit(0xFFFFFFFE),r12   ! avant la boucle (registre conservé)
             …  and r12,r3 ; mov r3,r0 ; mov.w r0,@(4,r13)
```

Le masque `~2` est de même sorti dans `r11` (`mov #-3,r11`).

- **Niveau** : `shlr ; shll` en `-O2` ; constante invariante sortie de la boucle en `-O3`/`-O4`.
- **Preuve** : **prouvé** (`tobject.cpp`) ; **contre-épreuve** `xfail_opt_level.cpp`.

### P3.5 `this` sur la pile dans un constructeur

```text
8c07834c: sts.l  pr,@-r15
8c07834e: add    #-4,r15
8c078350: mov.l  r4,@r15          ! this rangé sur la pile
8c078352: mov.l  0x8c07837c,r0    ! lit(vt8C26E5CC_ctor)
8c078354: jsr    @r0
8c078356: mov.l  @r15,r4
8c078358: mov.l  @r15,r1          ! relu avant presque chaque écriture
8c07835a: mov.l  0x8c078380,r0    ! lit(vtable TItemWpnRod)
…
8c078372: mov.l  @r15,r0          ! return this
```

- **Source** : un constructeur qui appelle une méthode de l'objet après avoir écrit nom et taille
  (`init()` des cannes `Rod`).
- **Niveau** : `-O3`/`-O4`. En `-O2`, `this` reste dans r14.
- **Ghidra** : rien de visible.
- **Preuve** : **prouvé** (`units/TItemWpnRod.cpp` 8C07834C) ; **contre-épreuve**
  `xfail_unit_opt_o2.cpp`.

### P3.6 Adresses réduites en pointeurs

En `-O3`, dans une boucle sur un tableau de structures, les adresses de base sont réduites en
pointeurs qui avancent (`TObjRain::update` et `draw_line`). En `-O2`, elles sont recalculées.

- **Preuve** : **prouvé** (`rain.cpp`, [24](24-matching.md)).

### P3.7 Le niveau dépend de l'unité

- Handlers 6x de 8C02Axxx–8C02Cxxx : `-O2` (`player_o2.cpp`).
- `TObject` (8C033xxx), `TObjRain`, `get_player_by_id` : `-O3` ou plus.
- Armes : `TItemWpnCane`, `Broom`, `FlowerCane`, `ChaoBranch`, `OnCane`, `StarCane`,
  `TechnicalCrozier` en `-O2` ; `TItemWpnRod`, `OnRod`, `UnknownRod`, `Claw`, `Ray`,
  `OnWindCane` en `-O3`+ ([28](28-units.md)).
- Toutes les unités des phases 8 et 9 : `-O4` convient.

**Méthode** : essayer un fichier aux trois niveaux (`python3 tools/mw_compare.py FICHIER -O2`,
puis `-O3`, `-O4`) ; garder le plus bas qui marche si l'unité l'exige, sinon `-O4`.

- **Preuve** : **prouvé** (statistique de [28](28-units.md), quatre contre-épreuves de niveau).

### P3.8 `-O3` contre `-O4`

Jusqu'à la phase 9, aucune fonction prouvée ne les séparait. **Correction (phase 10)** :
`PSOV2Encryption::build_shuffle_table` (8C038264) ne correspond qu'en `-O3`. En `-O4`, mwshc
connaît la borne de la boucle (`for (i = 255; i >= 0; i--)`) et supprime l'`extu.w` de
`(unsigned short)(i + 1)` avant la multiplication ; l'image le garde :

```text
image (-O3) :  mov r14,r1 ; add #1,r1 ; extu.w r1,r0 ; shlr16 r3 ; mul.l r0,r3
mwshc -O4   :  mov r14,r1 ; add #1,r1 ; shlr16 r3 ; mul.l r1,r3
```

Source : `unsigned long j = ((next() >> 16) * (unsigned short)(i + 1)) >> 16;` puis
`table[(unsigned short)j]`. Le reste de l'unité correspond aux deux niveaux. L'unité de chiffrement
(8C0380A0–8C0383E0) est donc compilée en `-O3` ; les autres preuves restent en `-O4`.

- **Preuve** : **prouvé** (`units/PSOV2Encryption.cpp`, `@flags -O3`) ; **contre-épreuve**
  `xfail_p10_o3_vs_o4.cpp` (même source en `-O4` : 0/1).
- **Autre build (phase 11)** : le `mwshc` du 12 mai 2000 (R3) garde cet `extu.w` en `-O4`.
  L'unité entière correspond alors en `-O4` (8/8) et la contre-épreuve correspond (1/1). L'écart
  `-O3`/`-O4` est donc propre au build de mars. **Essai** ([50](50-toolchain-search.md) §2.2).

### P3.9 Inlining

- **Définition avant appel = inlining** : une petite fonction définie plus haut dans l'unité est
  inlinée, même sans `inline`, y compris une méthode de structure ou un destructeur parent. Pour
  reproduire un appel, définir l'appelée **après** son appelant (l'ordre de l'image).
- **`-cw_inline noauto`** : garde un appel vers une fonction définie avant ses appelants
  (`unit_8C01D7BC`, `TItemLockCountCtrl`, `unit_8C03B7F8`).
- **Récursion** : inlinée sur un niveau par défaut. `#pragma inline_depth(n)` entre
  `#pragma push` et `#pragma pop` règle la profondeur fonction par fonction (0 pour
  `render_nodes`, 2 pour `render_shadows_for_each_node`) ; l'écriture d'origine est inconnue.
  Sans pragma, la récursion simple est inlinée une fois puis appelée (`TSetEvtDestroy::destroy_all`,
  8C187BB0, prouvé dans `units/TSetEvtDestroy.cpp`).
- **Inlining imbriqué limité** : `next()` (qui appelle `update_stream()`, définie avant) est inliné
  dans `encrypt`, mais `update_stream` y reste un appel, alors qu'elle est inlinée dans `next`
  lui-même (8C038194 contre 8C0381FC, `units/PSOV2Encryption.cpp`).
- **Accesseurs inline** : un accesseur peut changer les extensions (P5.5) ou garder un calcul
  d'adresse séparé (P8.4).
- **Inline dans un constructeur inline : `#pragma inline_depth(2)`** (phase 11) : un `new T` dont
  le constructeur est inline, et qui appelle lui-même une fonction inline (`new` d'une tâche,
  `clamp_params`), n'inline le second niveau qu'avec `#pragma inline_depth(2)` en tête de
  fichier. Sans lui, mwshc appelle `operator new` (ou la fonction) au lieu d'inliner
  `THeap::heap_alloc(obj_heap, n)`. Une unité entière l'utilise : le réglage valait sans doute
  pour tout le fichier d'origine.
- **Familles générées** (phase 12) : un fichier qui regroupe des appels terminaux vers d'autres
  membres de la même famille (`tail6_8C0CB5B8` appelle `tail6_8C05A404`, défini plus haut) les
  inline (le `jmp` vise alors la cible finale) ; `-cw_inline noauto` dans `// @flags` garde les
  appels (`families_p12.cpp`, `tools/match_siblings.py`).
- **Preuve** : **prouvé** (`misc_small.cpp`, `tobject.cpp`, `units/unit_8C01D7BC.cpp` ;
  `units/vt8C28344C.cpp` 8C1E69D0, `units/TObjPlayerSet.cpp` 8C08A784, `units/vt8C26CE84.cpp`
  pour `inline_depth(2)`) ; **contre-épreuves** `xfail_definition_order.cpp`,
  `xfail_p11_inline_depth.cpp` (sans le pragma).
- **Membre à constructeur inline dans un constructeur inline** (phase 13, [57](57-units-6.md)) :
  `TTecReverser_create` (8C0AC2E4) construit en ligne une technique dont un membre (`TechTargets`,
  compte mis à 0 par son constructeur inline, entrées construites par `__construct_array`) a lui
  aussi un constructeur inline. Sans `#pragma inline_depth(2)`, mwshc appelle le constructeur du
  membre (`jsr`, DIFF) ; avec, les trois builds suivent l'image au moins jusqu'à la boucle de copie
  et le plug-in R3 correspond. **Prouvé** (`units/TTecReverser.cpp`).
- **Destructeurs inline sur trois niveaux : `#pragma inline_depth(4)`** (phase 24) : le
  destructeur de `TItemProShieldModel2` (8C2606C8) écrit trois vptr (8C28C534, 8C28C5FC, 8C273358)
  avec un `tst` avant chacun, puis appelle `~TItem`. Sans le pragma, mwshc n'écrit que deux vptr ;
  `inline_depth(4)` en tête de fichier suffit (`units/TItemProShieldModel.cpp`).
- **`new` d'une classe dérivée sans constructeur écrit** (phase 33) : `search = new vt8C27156C;` dans un
  constructeur, la dérivée (tableau membre) et sa base (constructeur inline : vptr, `__construct_array`,
  compteur à 0) : sans constructeur explicite dans la dérivée, mwshc l'appelle (`jsr`) ; avec
  `vt8C27156C() {}` la dérivée est dépliée mais la base reste un appel ; avec `#pragma inline_depth(2)`
  tout est déplié comme l'image. **Prouvé** (`units/TTecLuker.cpp` 8C0B415C, [126](126-units-26.md)).

### P3.10 Réduction de force faible

mwshc ne remplace pas une division ou un modulo par une puissance de 2 par des décalages :

```text
8c03d368: mov.l  0x8c03d3b8,r0    ! lit(__l_divs) 8C18ECD0
8c03d36a: mov    r12,r4
8c03d36c: mov    #8,r5            ! pos / 8
8c03d36e: jsr    @r0
…
8c03d374: mov.l  0x8c03d3bc,r0    ! lit(__l_mods) 8C18EE08
8c03d378: jsr    @r0
8c03d37a: mov    #8,r5            ! pos % 8
```

Il remplace en revanche une **multiplication** par une constante puissance de 2 par des
décalages (`shll2 ; shll2 ; shll` pour ×32, 8C03D35C ; `shll16 ; shll8` pour `<< 24`,
8C1040E0).

- **Mesure** : 114 des 456 appels du cœur aux helpers signés passent un diviseur puissance de 2
  ([07](07-compiler.md) F2c).
- **Ghidra** : `_l_divs(x,8)`, `_l_mods(x,8)`.
- **Preuve** : **prouvé** (`units/TSwitch.cpp` 8C03D33C ; helpers prouvés par `runtime_lib.c`).

### P3.11 Ce que documente Metrowerks (Targeting Dreamcast, révision 000301)

Faits courts tirés du manuel du Katana R10.1 (`Doc/PDFs/Targeting Dreamcast.pdf`, sha256
`36fab723…dbd71`, [61](61-kochise-docs.md) §4). Ils décrivent le compilateur du kit, pas une
preuve sur l'image.

| Sujet | Ce que dit le manuel | Lien avec ce guide |
|---|---|---|
| Niveaux (tableau 9.2) | 1 : allocation globale des registres, code mort, invariants de boucle, branchements, arithmétique ; 2 : sous-expressions communes, **ordonnancement**, remplissage des délais, propagation, **peephole** ; 3 : stockages morts, réduction de force, allocation par durée de vie, **déroulage**, transformations de boucles ; 4 : « les optimisations sont répétées » | P3.8 (aucune fonction ne sépare `-O3` de `-O4`) ; P3.1–P3.3 (marqueurs `-O2`) |
| Déroulage | niveaux 3 et 4, facteur 2, boucles de 20 instructions au plus ; `#pragma opt_unroll_loops off` ; défauts `opt_unroll_count` 2 et `opt_unroll_instr_count` 40 | P7.4 (boucles) : un déroulage par 2 reste à rechercher dans le cœur et à tester sur une petite boucle |
| Pragmas refusés pour Dreamcast (tableau 10.4) | `code_seg`, `define_section`, `disable_registers`, `interrupt`, `longlong`, `longlong_enums`, `no_register_coloring`, **`peephole`**, `register_coloring`, **`scheduling`**, `section`, `stack_cleanup`, `use_fp_instructions` | §9 : les essais de `#pragma peephole` étaient sans effet ; le manuel l'annonce |
| Types | `double` est implémenté comme `float` ; `long long` non pris en charge ; `bool` sur 8 bits | P2.11, P6.1 |
| Chaînes | option « Make Strings Read Only » : chaînes dans la section de code au lieu de `.data` | P1.7 (pool `@stringBase0`) |
| ABI | « conforme à l'ABI Hitachi » : code mwshc et SHC liables ensemble | P1.1, P2.1 |
| Assembleur en ligne | `asm { … }` dans une fonction ou `asm` devant la fonction ; `.set noreorder` empêche le réordonnancement | P1.9 |
| Intrinsèques (tableaux 13.1 et 13.2) | `__abs`, `__labs`, `__alloca`, `__memcpy` ; compatibles SHC : `set_imask`/`get_imask`, `gbr_*`, `trapa`, `prefetch`, `fipr`, `ftrv`, `fsca`, `fsrra`, `sqrtf`, `fabsf`, `strcpy`, `strcmp`… (`SH4_mwerks.h` les renomme en `__fsca`, `__fsrra`…) | P6.8, P7.5 (`__memcpy` pour les copies de structure) |
| Ligne de commande d'exemple | `mwccshx -prefix prefix_dc.h -O4,p -inline off -g -little -ansi off -ARM off -bool off -strict off -wchar_t off -proc SH4 -fp hard` | `-O4,p` : niveau 4 « pour la vitesse » ; options déjà essayées en §9 |

- **Preuve** : **documenté** (aucun essai sauf P6.8). Le manuel date de mars 2000 ; le compilateur
  du jeu est le mwshc 2.4 du 21 mars 2000 ou ses builds de mai et juin ([50](50-toolchain-search.md)).

### P3.12 Macro ou fonction inline : le registre du résultat change

```text
8c261f0c: fcmp/gt fr15,fr0           ! best = MIN(d, best)
8c261f0e: bf     8c261f14            ! d <= best : on affecte
8c261f10: bra    8c261f16 ; nop      ! sinon rien
8c261f14: fmov   fr0,fr15
```

- **Macro `MIN`** : `#define MIN(a,b) ((a) > (b) ? (b) : (a))` et `best = MIN(d, best);` donnent
  la suite ci-dessus : `fcmp/gt`, `bf` vers l'affectation, `bra ; nop` qui la saute
  (`TPlayerSonar::run_task` 8C261EB0, `TWindowEff`). `MAX` symétrique pour `njSqrt(best)` /
  `200.0f` dans la même fonction.
- **Interpolation** : `#define LERP2(t,f) (((t)[1]-(t)[0])*(f)+(t)[0])` correspond dans
  `TObjDFYutai` (8C21C714). La même expression dans une fonction `inline float lerp2(const float
  *t, float f)` échange la destination de la `fadd` (`fadd fr2,fr0` au lieu de `fadd fr0,fr2`).
- **Méthode inline à paramètre** : `inline void blink(unsigned long bit)` appelée avec `0x108` ou
  `0x10000` fixe l'ordre r3/r4 des deux littéraux (`TODoorMachine02`, `TODoorCave01`) ; écrite en
  ligne, les deux registres s'échangent.
- **Doublons inline** : des fonctions identiques déclarées deux fois (`count_switches`, `get_state`,
  `put_state` de `TODoorCave01::update_lock_state`, 8C132D08) reproduisent le code dupliqué de
  l'image avec une attribution différente des registres ; correspondance du premier coup.
- **Niveau** : `-O4` ; macro et inline donnent la même chose à `-O2` (non mesuré en détail).
- **Ghidra** : rien ; l'arbre est le même.
- **Preuve** : **prouvé** (`units/TPlayerSonar.cpp`, `units/TObjDFYutai.cpp`,
  `units/TODoorMachine02.cpp`, `units/TODoorCave01.cpp`, phase 16, [73](73-units-9.md)) ;
  **essai** pour la forme inline de `lerp2` (DIFF d'une instruction).
- **Complément phase 18 (bornes `CLAMP`)** : `*v = x < f->min ? f->min : (x < f->max ? x :
  f->max);` donne `fcmp/gt ; bf ; bra range ; nop` puis `fcmp/gt ; bf ; bra ; nop ; fmov ;
  fmov fr1,fr0 ; fmov fr0,@r12` (`print_float` de `TParticleEditor`, 8C0A8D08, vers +0xF8). Les
  formes `if (x < min) x = min; else if (…)` donnent `bt` sans `bra ; nop` : DIFF. Même recette
  pour les entiers (`c = c < 0 ? 0 : (m > c ? c : m)`, 8C0A8ED8 ; `fnc = fnc < 0 ? 0 : (fnc < 2 ?
  fnc : 2)`, 8C0A82F4). Dans le même calcul, `*v += d * powf(…)` met la somme dans le registre du
  produit (`fadd fr1,fr15`) ; l'image veut `d *= powf(…); *v += d;` (`fadd fr15,fr1`). La forme
  entière `*v += d * (long)(…)` correspond telle quelle. **Prouvé** (`units/TParticleEditor.cpp`,
  plug-in R3, phase 18, [80](80-units-11.md)).

### P3.13 Fonctions inline sur trois niveaux, inline qui rend une structure

- **`#pragma inline_depth(3)`** : dans `TFogEditor` (plug-in R3), `edit_slider` appelle
  `read_*` qui appelle `button_repeat` ; avec la profondeur par défaut, le dernier niveau reste un
  appel. `long no_shift() { return !(on & 0x200); }` donne `tst ; movt ; tst`.
- **Structure rendue par une inline** : `static inline Vec3f target_player_pos() { … if (pl) return
  pl->pos; return p; }` reproduit le temporaire sur la pile de `TCameraEditor::update_editor`
  (8C0A3A5C) ; la copie écrite en ligne range les flottants autrement.
- **Niveau** : `-O4`, plug-in R3 du 2 juin.
- **Preuve** : **prouvé** (`units/TFogEditor.cpp`, `units/TCameraEditor.cpp`, phase 18,
  [80](80-units-11.md)).

---

### P3.14 Fonction récursive dépliée deux fois par le compilateur : `#pragma inline_depth(2)`

- **Symptôme** : une fonction qui s'appelle elle-même (`jsr` vers sa propre adresse) seulement aux
  feuilles d'un code plus profond que la source attendue : deux niveaux de tests « enfant / frère »
  emboîtés, compteurs dans r9..r14.
- **Source** : la récursion simple, `long n = 1; if (o->child) n += f(o->child); if (o->sibling)
  n += f(o->sibling); return n;`, avec `#pragma inline_depth(2)` en tête du fichier : mwshc déplie
  lui-même deux niveaux de l'appel récursif (`object_tree_count_nodes`, 8C065394, 208 octets).
- **Builds** : correspond avec les builds R3 (12 mai, plug-in du 2 juin) ; le build de mars permute
  r10/r11. Sans le pragma, la fonction n'est pas dépliée (108 octets).
- **Preuve** : **prouvé** (`units/object_tree_count_nodes.cpp`, phase 19, [87](87-units-12.md)).

### P3.15 `#pragma auto_inline off` et fonctions `inline` explicites : corps dupliqué

- **Symptôme** : dans une grosse unité (fichiers de sauvegarde, 8C17C53C-8C184B10), une petite
  fonction hors ligne (`crc32` 8C17E9B0, `compare_header`, `vmu_save_system_file`) a aussi son
  corps recopié dans d'autres fonctions, avec des registres différents. Ailleurs, la même
  fonction reste un `jsr`.
- **Source** : `#pragma auto_inline off` en tête du fichier, puis des copies `inline` explicites
  (`crc32_16fc`, `crc32_1550`, `compare_header_inline`, `main_data_build_vmu_image_body`)
  appelées là où l'image a le corps en ligne. Sans le pragma, mwshc inline de lui-même les
  fonctions définies plus haut, et les `jsr` de l'image disparaissent.
- **Piège** : écrire la fonction hors ligne comme un simple appel de la copie `inline` change
  ses registres. Il faut dupliquer le corps (une version hors ligne, une version `inline`).
- **Niveau** : `-O4`, plug-in R3 du 2 juin, avec `#pragma inline_depth(3)` pour les constructeurs
  inline de `char_files_init`.
- **Preuve** : **prouvé** (`units/TAdVmuSaveCheck.cpp`, 56 fonctions, phase 20,
  [91](91-units-13.md)).

### P3.16 Unité en `-O2` : dernier `rts` rempli après un retour anticipé, indice par `shll2`

```text
8c209c58: mov.l  lit(char_file_part2),r0 ; mov.l @r0,r0 ; tst r0,r0 ; bf L
8c209c60: rts ; mov #1,r0                 ! retour anticipé
8c209c64: L: mov.l @(16,r0),r0 ; mov.l lit(0x300),r1 ; and r1,r0
8c209c6a: rts ; shlr8 r0                  ! calcul final dans le délai
```

- **Source** : `if (p == 0) return 1; return (p->options & 0x300) >> 8;` compilé en `-O2`. En `-O4`,
  mwshc laisse `shlr8 r0 ; rts ; nop` (le délai du dernier `rts` reste vide après un retour
  anticipé) ; aucune écriture `-O4` essayée (ternaire, variable, opérateurs inversés, champs de
  bits) ne remplit le délai. En `-O2`, l'indice d'une table s'écrit `shll2` (et non `mul.l`, P3.3) :
  `*(float *)((char *)table + (i << 2))`.
- **Usage** : plusieurs petites fonctions d'une unité finies par `rts ; <calcul>` après un `rts ; mov
  #k,r0` anticipé : essayer `// @flags -O2` pour toute l'unité.
- **Preuve** : **prouvé** (`units/char_options.cpp`, 8C209BC4..8C209D10, phase 21,
  [93](93-units-14.md)) ; `-O4` : **essai** (8 écritures, DIFF de 5 octets).

---

### P3.17 `-cw_inline noauto` : le constructeur de base défini dans le même fichier reste appelé

- **Symptôme** : le constructeur dérivé appelle `jsr __ct__Base` alors que la base est définie
  plus haut dans la même unité ; avec le plug-in R3, mwshc déplie ce constructeur (corps recopié,
  fonction plus longue).
- **Source** : `// @flags -O4 -cw_inline noauto` sur le fichier (`TObjEZBoneRotPlayer` 8C08B8E8,
  base `TObjEZBoneRotBase` 8C08B63C). Les fonctions `inline` explicites restent dépliées.
- **Preuve** : **prouvé** (`units/TObjEZBoneRotPlayer.cpp`, plug-in R3, phase 23, [101](101-units-16a.md)).
- **Phase 72** : une fonction d'une ligne définie en tête d'unité (`rader_map_set_min_depth`, 8C101208,
  `rader_map_min_depth = d;`) reste appelée par `jsr` dans toute l'unité : sans `-cw_inline noauto`, le
  plug-in la déplie (`fmov fr4,@r0` au lieu de `jsr`). **Prouvé** (`units/TRaderMapCore.cpp`
  8C101B44, 8C101E54) ; les méthodes définies dans la classe restent dépliées.

### P3.18 Valeur rendue à sortie unique : la variable reste en pile, les paramètres en registres

```text
image : mov.l r7,@r15 ; mov r6,r8 ; … ; mov #0,r1 ; … ; mov.l r1,@(4,r15)   ! angle et result en pile
        … ; bra fin ; nop … fin: mov.l @(4,r15),r0 ; add #96,r15 …            ! un seul return
mwshc : mov.l r6,@r15 ; mov.l r7,@(4,r15) ; … ; mov #0,r13 ; bra fin ; mov r13,r0 ! trois return result
```

- **Source** : une seule sortie, `long result = 0; if (o && …) { if (l) { … result = 1; … } } return
  result;`. Avec des `if (!o) return result;` anticipés, la variable rendue gagne des usages et prend un
  registre ; un paramètre (`idx`) passe en pile à sa place (DIFF de 946 octets, puis 23 après la forme
  imbriquée ; le reste : `OrigHitTarget *t;` déclaré en tête, P8.79).
- **Lecture** : `mov.l @(k,r15),r0` juste avant l'épilogue, atteint par plusieurs `bra`, signale une
  variable rendue débordée : écrire une sortie unique.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TItemWpnOriginalName.cpp` 8C24CBB8, slot 48, phase 37,
  [134](134-units-30.md)).

## 4. C++ chez Metrowerks

### P4.1 Constructeur

Ordre des écritures d'un constructeur de classe dérivée de `TObject` :

1. appel du constructeur parent (`this` en r4, arguments transmis) ;
2. **vptr** de la classe en `+0x18` ;
3. `m_name = g_<Classe>_name` (pointeur global vers la chaîne, P4.2) ;
4. `m_size = sizeof(Classe)` en `+0x1E` (P4.3) ;
5. corps du constructeur ;
6. `return this`.

```text
8c078354: jsr    @r0              ! vt8C26E5CC::vt8C26E5CC(this, parent, item)
…
8c07835a: mov.l  0x8c078380,r0    ! lit(8C26ED6C) vtable TItemWpnRod
8c07835c: mov.l  0x8c078384,r3    ! lit(8C309230) &TItemWpnRod_name
8c07835e: mov.l  r0,@(24,r1)      ! vptr
8c078360: mov.l  0x8c078388,r0    ! lit(0x234)
8c078362: mov.l  @r15,r4
8c078366: mov.l  @r3,r3
8c078368: mov.l  r3,@r4           ! m_name
8c07836a: mov.l  @r15,r3
8c07836c: mov.w  r0,@(30,r3)      ! m_size = 0x234
8c07836e: jsr    @r1              ! init()
```

- **Source** : `C::C(TObject *parent, void *item) : Base(parent, item) { m_name = C_name; m_size =
  sizeof(C); init(); }`. L'ordre des affectations du source est conservé ; l'ordre des chargements
  de littéraux, non.
- **Constructeur parent inliné** : le nom du parent, puis la vtable et le nom de l'enfant
  (8C08970C écrit `TObjAreaWarp` puis `TObjAreaWarpForest`, [05](05-class-hierarchy.md)).
- **Affectation chaînée** : `scale.x = scale.y = scale.z = 1.0f` écrit +0x23C, puis +0x238, puis
  +0x234 (droite à gauche ; `Harisen`, `Nyoibou`…, [28](28-units.md)).
- **Membres à constructeur** : appel de `__construct_array` (P4.7) ou constructeur inline.
- **Ghidra** : `vtNNNN_ctor(this); (this->obj).vtable = &vtable_C; (this->obj).name = …;
  (this->obj).size = 0x234;`. Le constructeur est souvent typé `(C *this, ...)`.
- **Preuve** : **prouvé** (`units/TItemWpn*.cpp`, `units/TItemObj*.cpp`…).

### P4.2 Nom de classe et constructeur de `TObject`

`TObject::TObject(TObject *parent)` (8C0330E4) installe sa vtable, met `m_flags` à 0, `m_up` à
`parent`, `m_down` à 0, chaîne les frères, et **n'écrit jamais `m_name`** (différence avec pso-gc).
Le nom est écrit par le constructeur de chaque classe nommée, depuis un pointeur global
`g_<Classe>_name` du `.data` : `mov.l lit(&g_X_name),rX ; mov.l @rX,rY ; mov.l rY,@rThis`.

- **Preuve** : **prouvé** (`tobject.cpp` 8C0330E4) ; règle des noms **observée** sur toute l'image
  ([05](05-class-hierarchy.md) §1).

### P4.3 Le champ `size` (+0x1E)

`TObject` fait 0x20 octets sur DC : `name` +0, `flags` (u16) +4, `id` +6, `prev`/`next`/`up`/`down`
+8 à +0x14, **vptr +0x18**, `exec_time` (u16) +0x1C, `size` (u16) +0x1E. Chaque constructeur écrit
`sizeof` de sa classe en +0x1E (`mov.w r0,@(30,rN)`), égal à la taille passée à `heap_alloc` dans
569 classes sur 571 comparables ([17](17-class-layouts.md)).

- **Usage** : la constante écrite en +0x1E donne `sizeof(C)` sans voir l'allocation.
- **Preuve** : **prouvé** (`tobject_size.cpp`) ; **contre-épreuve** `xfail_tobject_1c.cpp`
  (`TObject` de 0x1C : `mov #28,r5` au lieu de `mov #32,r5`).

### P4.4 `new T` et fonctions `create`

```text
8c07830c: mov.l  0x8c078338,r0    ! lit(8C4EA2E0) &obj_heap
8c07830e: mov.l  0x8c07833c,r5    ! lit(0x234) = sizeof(TItemWpnRod)
8c078310: mov.l  @r0,r4
8c078312: mov.l  0x8c078340,r0    ! lit(8C122AC8) THeap::heap_alloc
8c078314: jsr    @r0
8c078316: nop
8c078318: tst    r0,r0            ! new rend NULL ?
8c07831a: bt.s   0x8c07832a
8c07831c: mov    r0,r14
8c07831e: mov.l  0x8c078344,r1    ! lit(8C4794E0) &item_object_parent
8c078320: mov    r0,r4
8c078322: mov.l  0x8c078348,r0    ! lit(8C07834C) constructeur
8c078324: mov    r13,r6
8c078326: jsr    @r0
8c078328: mov.l  @r1,r5
```

- **Source** : `class TObject { void *operator new(unsigned long s) { return
  obj_heap->heap_alloc(s); } … };` puis
  `C *C::create(void *item) { if (item) return new C(item_object_parent, item); return 0; }`
  (macro `WEAPON_CREATE` de `include/item_weapon.h`).
- **Variantes** : tas `alt_heap` (8C4EA2E4) pour quelques classes ; `operator new` hérité ;
  famille de 48 octets `return new T(PARENT, arg);` (`object_creates.cpp`, 90 fonctions).
- **Ghidra** : `THeap_heap_alloc(obj_heap,0x234)` ; l'appel du constructeur peut manquer dans le
  C exporté. Vérifier au désassemblage.
- **Preuve** : **prouvé** (`units/TItemWpnRod.cpp` 8C078300, `object_creates.cpp`, familles
  `create44`/`create56`/`create60`/`create62`/`create76`).
- **`tst this,this` avant un `new`** (phase 15, [70](70-units-8.md)) : `tst r14,r14 ; bt suite`
  puis `heap_alloc(0x2C)` et le constructeur de la minuterie (8C1AB584) avec `r5 = this`, dans le
  slot 49 de `TItemWpnWindCane`, `TItemWpnBerlaCanon` et `TItemWpnDorillArm` : la source teste
  `this`, `if (this) new BerlaTimer(this, reload, 30);` (mwshc ne suppose pas `this` non nul).
  **Prouvé** (`units/TItemWpnWindCane.cpp` 8C244D44, `TItemWpnBerlaCanon.cpp` 8C24567C,
  `TItemWpnDorillArm.cpp` 8C2472F8).
- **Type rendu par une fonction `create`** (phase 17, [77](77-type-precision.md) R6) : elle rend
  le r0 de `heap_alloc` (8C122AC8), pas celui du constructeur (`bt.s ; mov r0,r14` puis `bra ;
  mov r14,r0`, 8C077DA8). Ce pointeur part en r4 du constructeur `T_ctor` : le type de retour est
  `T *` (le `this` du constructeur, avant le type que réclame son constructeur parent). Les 0
  rendus en cas d'échec sont neutres. 154 prototypes prouvés égaux sur 160 `def` (2 ancêtres, 4
  structures propres aux preuves). **Observé**.

### P4.5 `new` avec constructeur inline

Quand le constructeur est inline, `new` appelle le constructeur de base, puis écrit la vtable de
la classe, et le test de nullité est **refait** après :

```text
8c03b37c: mov    r0,r13
8c03b37e: tst    r13,r13
8c03b380: bt     0x8c03b390
8c03b382: mov.l  0x8c03b3cc,r0    ! lit(8C45C99C) &tl_06
8c03b384: mov.l  @r0,r5
8c03b386: mov.l  0x8c03b3d0,r0    ! lit(8C0330E4) TObject::TObject
8c03b388: jsr    @r0
8c03b38a: mov    r13,r4
8c03b38c: mov.l  0x8c03b3d4,r0    ! lit(8C26CED8) vtable de la classe
8c03b38e: mov.l  r0,@(24,r13)
8c03b390: tst    r13,r13          ! second test (if (o && …))
```

- **Source** : `vt8C26CED8 *o = new vt8C26CED8(tl_06);` avec `vt8C26CED8(TObject *p) :
  TObject(p) {}` défini dans la classe.
- **Piège** : si le constructeur inline **appelle d'autres fonctions après** le constructeur de
  base, mwshc 2.4 ne reproduit pas l'ordre des arguments (créations de PNJ, portes : §9, cas 2).
  Sans appel après, cela correspond (`TObjRainCtrl_create`, `TFreeCamera_create`).
- **Autre build (phase 11)** : le `mwshc` du 12 mai 2000 (R3) produit l'ordre de l'image,
  `mov r0,r4 ; mov.l @r1,r5 ; mov.l r0,@r15 ; jsr ; nop`, avec `return new C(tl_05, rec);` et le
  constructeur inline qui appelle d'autres fonctions. **Essai** (unités `TODoorAncient01/03/04`
  complètes : 9/9 avec ce build, 8/9 avec celui de mars ; [50](50-toolchain-search.md) §2.2).
- **Preuve** : **prouvé** (`units/vt8C26CEF4_8C03B368.cpp`).

### P4.6 `new[]` et `delete[]`

`new void *[2]` appelle `__nwa` (8C18E3B4, `operator new[]`) avec la taille en octets
(`jsr @r0 ; mov #8,r4`, 8C0EF712) ; `delete[] p` appelle `__dla` (8C18E370). Ces deux routines
sont celles de `MSLRuntimeDC.LIB` : elles ne passent pas par `obj_heap`.

- **Ghidra** : `__nwa__FUl(8)`.
- **Preuve** : **prouvé** (`units/TODoorAncient01.cpp`, `units/TItemLockCountCtrl.cpp`,
  `units/unit_8C263470.cpp`, `@sym 8C18E3B4 __nwa`, `@sym 8C18E370 __dla`).

### P4.7 Tableaux d'objets : `__construct_array`

Un tableau d'objets à constructeur (membre ou global) est construit par `__construct_array`
(8C18E5AC). Dans l'initialiseur statique 8C28D3EC :

```text
8c28d3ee: mov    #12,r0
8c28d3f0: mov.l  r0,@-r15         ! 5e argument : 12 éléments
8c28d3f2: mov.l  0x8c28d418,r7    ! lit(0x43C) : taille d'un élément
8c28d3f4: mov.l  0x8c28d41c,r5    ! lit(8C01BB7C) : constructeur
8c28d3f6: mov.l  0x8c28d420,r4    ! lit(8C42950C) : tableau
8c28d3f8: mov.l  0x8c28d424,r0    ! lit(8C18E5AC) __construct_array
8c28d3fa: jsr    @r0
8c28d3fc: mov    #0,r6            ! destructeur : aucun
8c28d3fe: add    #4,r15
```

Les registres montrent (tableau, constructeur, destructeur, taille, nombre). 77 mots de pool du
cœur pointent sur 8C18E5AC.

- **Ghidra** : `FUN_8c18e5ac(param_1 + 0xf7,&LAB_8c01ef40,4,10)` ([02](02-memory-map.md)) : le
  5ᵉ argument, sur la pile, est souvent perdu.
- **Preuve** : **prouvé en phase 13** ([57](57-units-6.md)). Jusqu'en phase 12, aucune fonction qui
  l'appelle n'était prouvée : les essais butaient sur l'ordre des arguments dans le délai du `jsr`
  (§9 ; `unit_8C184E90`, armes `OriginalShot`, `Psychowand`, avec le build de mars).
  - **Tableau local** : `TechTargets list;` (`struct { long count; TechTarget e[11]; }`, élément de
    8 octets à constructeur hors ligne 8C07E1F8) donne `mov #11,r0 ; mov.l r0,@-r15 ; mov.l
    lit(8C07E1F8),r5 ; mov r15,r4 ; add #8,r4 ; jsr ; mov #8,r7 … mov #0,r6` (8C18B0A4). Correspond
    avec le build de mars dans le slot 49 de `TItemWpnMaserBeam` (8C25B344) ; avec le plug-in R3
    seulement dans celui de `TItemWpnMagicalPiece` (8C18B018, `mov #0,r6` dans le délai).
  - **Membre** : la même liste en membre (+0xFC) d'une technique est construite après le parent et
    la vtable, avant le corps ; un constructeur inline du membre (`count = 0`) s'exécute juste après
    (`TTecDeband` 8C0B01D0 et ses voisines, plug-in R3).
  - **Prouvé** : `units/TItemWpnMaserBeam.cpp`, `units/TItemWpnMagicalPiece.cpp`,
    `units/TTecDeband.cpp`, `TTecSifta.cpp`, `TTecResta.cpp`, `TTecAnti.cpp`, `TTecReverser.cpp`
    (`@sym 8C18E5AC __construct_array`, `@sym 8C07E1F8 TechTarget::__ct`).
  - **Membre d'une arme** (phase 15, [70](70-units-8.md)) : `TargetList() { count = 0; }` en membre
    +0x240 de `TItemWpnThunderCane` donne, après la base et la vtable, `__construct_array(this +
    0x244, 8C07E1F8, 0, 8, 11)` puis `count = 0`, puis le corps (8C24BD78, build de mars).
    **Prouvé** (`units/TItemWpnThunderCane.cpp`).

### P4.8 Destructeur

Destructeur nu d'une classe dérivée (généré par `--emit-dtors`) :

```text
8c26bdf4: mov.l  r14,@-r15
8c26bdf6: mov.l  r13,@-r15
8c26bdf8: mov    r4,r14
8c26bdfa: sts.l  pr,@-r15
8c26bdfc: mov    r5,r13           ! drapeau
8c26bdfe: tst    r14,r14          ! if (this != NULL)
8c26be00: bt     0x8c26be1c
8c26be02: mov.l  0x8c26be28,r1    ! lit(8C28D374) vtable de la classe
8c26be04: mov    #0,r5            ! destruction partielle du parent
8c26be06: mov.l  0x8c26be2c,r0    ! lit(8C03311C) ~TObject
8c26be08: jsr    @r0
8c26be0a: mov.l  r1,@(24,r14)     ! vptr écrit dans le délai
8c26be0c: exts.w r13,r0
8c26be0e: cmp/pl r0               ! flag > 0 ?
8c26be10: bf     0x8c26be1c
8c26be12: mov.l  0x8c26be30,r0    ! lit(8C4EA2E0) &obj_heap
8c26be14: mov.l  @r0,r4
8c26be16: mov.l  0x8c26be34,r0    ! lit(8C122B3C) THeap::heap_free
8c26be18: jsr    @r0
8c26be1a: mov    r14,r5
8c26be1c: mov    r14,r0           ! return this
```

- **Source** : `C::~C() {}`. Tout le reste est généré : vptr, appel du parent avec 0, `operator
  delete` inline hérité (`void operator delete(void *p) { obj_heap->heap_free(p); }`), retour de
  `this`.
- **`~TObject`** (8C03311C) ajoute son corps : test du bit 0x20, `delete` des enfants par le slot 0
  avec `mov #1,r5`, détachement du parent.
- **Familles** : 375 destructeurs nus (`dtors.cpp`) et les familles `dtor56`, `dtor58`, `dtor62`,
  `dtor70a/b`, `dtor84`, `dtorg56` (corps courts, [31](31-units-2.md)).
- **Ghidra** : `if (this != 0) { this->vtable = &vtable_C; Parent_dtor(this); if (0 < flags)
  {…} } return this;`. L'appel du parent y est montré sans son second argument.
- **Preuve** : **prouvé** (`dtors.cpp`, `tobject.cpp`) ; **contre-épreuve** `xfail_reloc_targets.cpp`
  (même code, mauvais parent : refusé par `@sym`).

### P4.9 Destructeur parent inline

Si la classe mère a un destructeur vide **défini dans la classe** (`virtual ~TItemObject() {}`),
le destructeur fille écrit sa vtable, teste `this`, écrit la vtable de la mère, puis appelle le
destructeur de la grand-mère (`~TItem`, 8C073870). Signature : les destructeurs de 58 octets des
`TItemObj*` (famille `dtor58`).

- **Preuve** : **prouvé** (`units/TItemObj*.cpp`) ; **contre-épreuve** `xfail_item_object_dtor.cpp`
  (`~TItemObject` hors ligne : appel au lieu de l'inline).

### P4.10 `delete p` sur une classe à destructeur virtuel

```text
8c033142: tst    r4,r4            ! if (p)
8c033144: bt     0x8c03314e
8c033146: mov.l  @(24,r4),r0      ! vptr
8c033148: mov.l  @(8,r0),r0       ! slot 0 = destructeur
8c03314a: jsr    @r0
8c03314c: mov    #1,r5            ! drapeau 1 : libérer
```

- **Source** : `delete c;`
- **Preuve** : **prouvé** (`tobject.cpp` 8C03311C, 8C0331C0).

### P4.11 `operator delete` propre à une classe

L'`operator delete` inline d'une classe s'applique à ses filles. On en voit trois :
`obj_heap->heap_free` (8C122B3C, 1 090 destructeurs), `alt_heap` (8C4EA2E4) et `free9`
(8C011ED8) pour les racines à vptr décalé (`vt8C272C8C`, `vt8C275348`).

- **Preuve** : **prouvé** (`alt_heap_objects.cpp`, `units/vt8C272C8C.cpp`, `units/vt8C27C1E4.cpp`,
  `include/root2d.h`).

### P4.12 Vtables

```text
vtable : 00000000 00000000   ! en-tête de deux mots nuls
         <~C>                ! slot 0, vtable +0x08
         <run_task>          ! slot 1, +0x0C
         …
```

- **Slot** = (déplacement − 8) / 4. Les virtuels sont rangés dans l'ordre de déclaration, à la
  suite de ceux de la base. Pour appeler le slot N dans une preuve, déclarer `v04` … `vNN`
  ([36](36-units-3.md)).
- **Virtuelle pure** : le slot vaut 0, sans relocation. **Essai** :
  `class A { public: A(); virtual ~A(); virtual void f() = 0; virtual void g(); };` donne
  `.vtables` = `0, 0, ~A, 0, g`. Dans l'image : `TObjEneDD` (8C26DCDC, slot 93), `TObjWarpBase`
  (8C2706E0, slot 16), `TItemTimerEvent` (8C283FCC, slot 5) ([19](19-open-points.md) §8.6).
  Piège : un outil qui s'arrête au premier mot nul coupe la vtable.
- **Base abstraite absente de l'inventaire** (phase 12) : une classe dont tous les virtuels sauf
  le destructeur sont purs a une vtable `0, 0, ~A, 0, 0, 0, 0, 0`. `find_vtables.py` la coupe
  après le destructeur et ne la garde pas : `vt8C26D21C` (8C26D21C, destructeur 8C043748) manque à
  `vtables.csv`. Ses trois filles `vt8C26D1BC`, `vt8C26D1DC`, `vt8C26D1FC` deviennent des
  **racines** dans `class-hierarchy.csv`, chacune avec ses slots 1 à 5. Indice : le constructeur
  fille appelle un petit constructeur (8C043734) qui écrit l'adresse de la vtable abstraite
  (`DAT_8c26d21c` dans Ghidra) avant la sienne. Conséquence : un rôle de slot se nomme dans chaque
  fille (`symbols/slot-names.csv`, [55](55-classes-slots.md)). **Prouvé** (`units/vt8C26D1BC.cpp`,
  `@sym 8C26D21C __vt__10vt8C26D21C`).
- **Deux mots nuls après le dernier slot** : c'est l'en-tête de la vtable suivante, pas deux
  virtuelles pures. `TObjEneDD` (8C26DCDC) finit au slot 108 : ses « slots 109 et 110 » nuls sont
  l'en-tête de `TObjEneRe2Flower` (8C26DE98). Les slots 110 et 111 des filles de `TObjEneDD_ST`
  sont donc déclarés dans chaque fille. **Observé** (8C26DB1C, 8C26E120, 8C271DF0).
  Autres cas (phase 14) : `TAttackTrace` (8C275400) s'arrête au slot 4 ; ses deux filles
  (`_Polygon` 8C2753DC, `_Texture` 8C2753B8) déclarent chacune le slot 5 (`add_point_pair`).
  `TCameraModeBase` (8C270F84) s'arrête au slot 10 : les slots 11..13 naissent dans
  `TCameraModePlayer` (8C271178). `TItemWeapon` (8C26E5CC) s'arrête au slot 58 : le slot 59 naît
  dans `TItemWpnOriginalName` (8C288070). La ligne de `slot-names.csv` se pose sur la vtable qui
  **ajoute** le slot. **Observé** ([65](65-classes-slots-2.md)).
- **RTTI** : mwshc 2.4 émet par défaut (`-RTTI on`) un pointeur `__RTTI__1A` dans le premier mot
  de l'en-tête et range le nom de la classe en `.data`. Avec `-RTTI off`, les deux mots sont nuls.
  **Essai** : la même classe compilée aux deux réglages. Les 1 150 vtables de l'image ont deux
  mots nuls : le jeu est compilé **sans RTTI** (comme pso-gc, `-RTTI off`). Les preuves n'ont pas
  besoin de ce drapeau : il ne change que les données, pas le code.
- **Section** : mwshc range les vtables dans une section `.vtables` ; leur nom ELF est
  `__vt__<n><Classe>`.
- **Ghidra** : `vtable[k]` avec **k = slot + 2** (les deux mots d'en-tête comptent) :
  `(*(this->obj).vtable[0x24])()` pour le slot 34 (+0x90).
- **Preuve** : **prouvé** (`item_count.cpp` : slots 34/35/36) ; **contre-épreuve**
  `xfail_vtable_slot.cpp` (slot 58 au lieu de 59 : littéral 0xF0 au lieu de 0xF4).

### P4.13 Appel virtuel

| Déplacement dans la vtable | Séquence |
|---|---|
| ≤ +0x3C | `mov.l @(24,r4),r0 ; mov.l @(off,r0),r0 ; jsr @r0` (8C033146) |
| +0x40 à +0x7C | `mov.l @(24,r4),r0 ; mov #off,r2 ; add r0,r2 ; mov.l @r2,r0` (`mov #104,r2` en 8C14E396) |
| ≥ +0x80 | `mov.l @(24,r4),r0 ; mov.l lit(off),r2 ; add r0,r2 ; mov.l @r2,r0` (`lit(0x90)` en 8C0E76E0) |

L'appel d'un slot d'un **autre** objet commence par le chargement de son pointeur (`mov.l
lit(0x13c),r0 ; mov.l @(r0,r14),r4`). Sur 753 appels de cette forme, 551 lisent le vptr en +0x18
([07](07-compiler.md) F4).

- **Correction** : [14](14-proofs.md) écrit « au-delà de +0x3C, l'offset passe par un littéral ».
  Entre +0x40 et +0x7C, c'est un `mov #imm` (8C14E396, prouvé par `floats.cpp`).
- **Ghidra** : sur `this` typé, `(*(this->obj).vtable[k])(…)` avec k = slot + 2 (P4.12) ; sur
  un pointeur non typé, `(**(code **)(*(int *)(p + 0x18) + off))(…)` avec slot = (off − 8) / 4.
  Le même slot porte des rôles différents selon la racine de la famille : seul le type du
  receveur dit quelle méthode est appelée ([42](42-slot-names.md)).
- **`switch` dont chaque cas est un appel virtuel** (phase 14) : table de sauts (`shll2 r5 ;
  mova ; mov.l @(r0,r5),r0 ; jmp @r0`, P7.1) dont chaque cas fait `mov.l @(24,r4),r0 ;
  mov.l lit(off),r2 ; add r0,r2 ; mov.l @r2,r0 ; jsr @r0 ; mov r6,r5`, avec `off` croissant de 4
  d'un cas au suivant. Idiome : `switch (phase) { case 0: v109(ev); break; case 1: v110(ev); … }`.
  Les phases sont alors des slots consécutifs : `TBoss2Mine_run_phase` 8C165F68 (phases 0..4 →
  slots 109..113, +0x1BC..+0x1CC), `TObjEneMe3Shinowa_run_phase` 8C0D5410 (phase 0 → slot 118,
  phases 14..16 → slots 119..121, les autres cas appellent des fonctions directes). Ghidra rend
  une suite de `case n: (*(this->obj).vtable[k])(in_r6)` avec k = slot + 2. Un nom de slot se lit
  alors comme « gestionnaire de la phase n ». **Observé, non prouvé** ([65](65-classes-slots-2.md)).
- **Virtuel terminal** : `mov.l @(24,r4),r0 ; mov.l lit(0x84),r2 ; add r0,r2 ; mov.l @r2,r0 ;
  jmp @r0 ; mov r1,r5` (8C046554, slot 31 appelé par le slot 30 de `vt8C26D23C`). Ghidra écrit
  « Could not recover jumptable … Treating indirect jump as call ». **Observé, non prouvé**.
- **Appel virtuel sur un objet membre** (phase 15) : `mov.l lit(0x404),r0 ; mov r12,r4 ; add
  r0,r4 ; mov.l @(20,r4),r0 ; mov.l @(20,r0),r0 ; jsr @r0` (8C0D86EC, `TObjEneMe3ShinowaReal`).
  Idiome : `m_fade.hide();` sur un membre `TMaterialFade m_fade;` placé en +0x404 dont le vptr est
  en +0x14 (P4.14) : r4 = `this + 0x404`, vptr lu en +0x418 de `this`. Ghidra ne montre ni
  l'argument (comme P2.14) ni le membre : `(**(code **)((int)this->f_0418 + 0x14))()`. Un champ
  `f_XXXX` de type `void *` appelé à +0x10.. est donc le **vptr d'un objet membre** placé en
  `XXXX − décalage du vptr` ; le slot vaut (off − 8) / 4 dans la vtable du membre. Même lecture
  pour un membre pointeur : `mov.l @(32,r4),r4 ; mov.l @(32,r4),r0 ; mov.l @(12,r0),r0 ; jmp @r0`
  (8C09F8B0, `TEF_PvrWave_run_task` : `wave_buffer->update()`, vptr +0x20). **Observé, non prouvé**
  ([71](71-classes-slots-3.md)).
- **Preuve** : **prouvé** (`item_count.cpp`, `floats.cpp`, `player_handlers.cpp` 8C029C60).

### P4.14 Position du vptr

CodeWarrior place le vptr **à l'endroit où le premier virtuel est déclaré**, pas en fin de
classe : `{ 7 membres ; virtual ~A() ; u16 a, b; }` a son vptr en +0x18, `b` en +0x1E et
`sizeof` = 0x20 ([17](17-class-layouts.md) §1). Des racines hors `TObject` ont leur vptr ailleurs :
+0x4 (`vt8C272C8C`, 13 vtables à +4), +0x14 (`vt8C275348`), +0x20 (`vt8C26C9D0`)
([05](05-class-hierarchy.md), [36](36-units-3.md)).

- **Source** : déclarer les données avant le premier virtuel pour décaler le vptr.
- **Phase 19 ([86](86-non-tobject-classes.md))** : corrigé. `class_layouts.py` dispose aussi les
  familles hors `TObject` (racine à 0, `void **vtable` au décalage du vptr, sans en-tête
  `TObject`) : 28 structures, `this` typé sur 98 méthodes. Le texte ci-dessous décrit l'état d'avant.
- **Lecture Ghidra (phase 18, [82](82-classes-slots-4.md) §3)** : les méthodes des 27 classes hors
  famille `TObject` (`TWindowPart*`, `TMaterialFade*`, `TDebugEdit*`, `TPvrWaveTexture`,
  `TItemAfsReader`, `exception`…) gardent `void *this` (96 signatures sur 97) : `class_layouts.py`
  ne calcule de disposition que pour la famille `TObject` (`is_tobject`), donc `classes.h` n'a pas
  de structure pour elles et `signatures/pointers.py` ne peut pas typer `this`. Accès lus
  `*(float *)((int)this + 0x10)` ; le vptr se lit `*(void ***)((int)this + 0x14)`.
- **Preuve** : **prouvé** (`tobject_size.cpp` ; `units/vt8C272C8C.cpp` et `units/vt8C275580.cpp` pour
  +4 ; `units/vt8C27C1E4.cpp` pour +0x14 ; `units/vt8C26C9D0.cpp` pour +0x20).

### P4.15 Pointeurs de membres `__ptmf_*`

Un pointeur de fonction membre est un triplet de 12 octets `{ delta de this, déplacement dans la
vtable (-1 si non virtuel), fonction }` (lu par `__ptmf_scall` en 8C18EC4C). L'appel passe le
triplet en **r0** et l'objet en r4 :

```text
8c2597d0: mov    #12,r5
8c2597d2: mov.l  0x8c2597f0,r3    ! lit(8C34C3C0) table statique de triplets
8c2597d4: mov.b  @r0,r0           ! selector->page
8c2597d6: mov.l  0x8c2597f8,r1    ! lit(8C18EC4C) __ptmf_scall
8c2597d8: exts.b r0,r0
8c2597da: mul.l  r5,r0            ! index * 12
8c2597dc: sts    macl,r0
8c2597de: jsr    @r1              ! r4 = this (inchangé)
8c2597e0: add    r3,r0            ! r0 = &table[page]
```

- **Source** :
  ```cpp
  static void (TWindowDuelResult::*updaters[2])() = { &C::page0_update, &C::page1_update };
  (this->*updaters[selector->page])();
  ```
- **Variantes** : `__ptmf_test` (8C18EC64) teste un triplet non nul avant l'appel ; 108 mots de
  pool du cœur y pointent, 133 vers `__ptmf_scall`.
- **Ghidra** : `__ptmf_scall(0xc)` : Ghidra ne modélise pas l'argument en r0 et montre un
  argument faux. Chercher le `add` dans le délai du `jsr`.
- **Preuve** : **prouvé** (`units/TWindowDuelResult.cpp` 8C259718, 8C259798 ; `__ptmf_scall` et
  `__ptmf_test` par `runtime_lib.c`).

### P4.16 Machines à états par pointeurs de membres

Les bosses et certains ennemis gardent un indice d'état et une table d'entrées de 24 octets
(deux triplets par état). Le répartiteur copie le triplet sur la pile, le teste, puis l'appelle :

```text
8c15f2f2: mov.l  @(r0,r14),r5     ! état (+0x394)
8c15f2f4: cmp/pz r5
8c15f2f8: mov    #17,r0
8c15f2fa: cmp/ge r0,r5            ! état < 0x11
8c15f2fe: mov    #24,r0
8c15f300: mul.l  r0,r5            ! état * 24
…                                 ! copie des 3 mots vers @r15
8c15f308: mov.l  0x8c15f344,r0    ! lit(__ptmf_test)
8c15f316: jsr    @r0
8c15f31a: tst    r0,r0
8c15f31e: mov.l  0x8c15f348,r1    ! lit(__ptmf_scall)
8c15f320: mov    r14,r4
8c15f322: jsr    @r1
8c15f324: mov    r15,r0           ! r0 = &copie
```

Le même motif sert `TObjEnePanBARA` (8C15F2BC…8C1617E0), Dark Falz et Volopt phase 2
([32](32-analysis-names-3.md)), et `TObjEneSlimeOne::run_task` (8C0F8BB0).

- **Correction (phase 11)** : Dark Falz et ses trois formes utilisent la variante nommée P4.23
  (entrées de 52 et 44 octets, nom de débogage en tête). Volopt phase 2 n'a pas de table :
  `TBoss3VoloptP02_dispatch_phase` (8C1528EC) est un `switch` sur la phase +0x30A.

- **Source probable** : `if (state >= 0 && state < 17 && table[state].update) (this->*
  table[state].update)();` avec une table de structures `{ void (C::*init)(); void (C::*update)(); }`.
- **Variante à un triplet par état (phase 12, lecteur K)** : deux tables parallèles indexées par le
  même état, l'une pour la mise à jour, l'autre pour le dessin. `TObjDoor_run_task` (8C08267C)
  copie 6 triplets de 8C30AC1C vers la statique locale 8C30AC64 (garde 8C47A748, P4.17), puis
  `mov #12,r1 ; mul.l r1,r0` (8C082726) et `__ptmf_scall` sur l'état +0xE4 ; `TObjDoor_render`
  (8C082A58) fait de même avec 8C30ACF4 (garde 8C47A749). Les entrées de la table de SlimeOne
  (8C315E94) sont aussi des triplets `{fonction, 0, -1}` de 12 octets, deux par état.
  - **Ghidra** : certaines fonctions atteintes seulement par ces tables n'ont pas de début de
    fonction (8C0F9308, 8C0F9550, 8C0FA5E0 : colonnes « mise à jour » de SlimeOne) ; les lire au
    désassemblage à partir de l'adresse du triplet.
  - **Preuve** : **observé**, non prouvé.

### P4.17 Statique locale initialisée au premier passage

La table de P4.15 est une **statique locale** : mwshc la recopie depuis `.rodata` au premier
appel, sous la garde d'un octet global :

```text
8c25979c: mov.l  0x8c2597e8,r0    ! lit(8C5283A1) octet de garde
8c25979e: mov.b  @r0,r1
8c2597a0: exts.b r1,r1
8c2597a2: tst    r1,r1
8c2597a4: bf     0x8c2597ca       ! déjà initialisée
…                                 ! copie de 2 × 3 mots
8c2597c8: mov.b  r1,@r0           ! garde = 1
```

- **Ghidra** : `if (DAT_8c5283a1 == '\0') { DAT_8c34c3c0 = …; DAT_8c34c3c4 = 0xffffffff; …;
  DAT_8c5283a1 = '\x01'; }` (le `0xffffffff` est le déplacement −1 d'une fonction non virtuelle).
- **Disposition des données** (phase 31, [123](123-globals-6.md)) : les constantes anonymes
  `{0, -1, f}` de 12 octets sont rangées **juste avant** la table qu'elles remplissent (fin des
  constantes + 0xC = début de la table : 8C30AC1C..8C30AC58 puis 8C30AC64) ; seul le premier mot
  (delta) est relu en mémoire, `-1` et `f` sont des littéraux. Même disposition pour les
  `__sinit_*` de P4.16/P4.23. Les entrées vides recopient `__ptmf_null` (8C292AE0, `{0, 0, 0}`).
  Dans `globals.csv` : `MemberFnPtr[n]` pour les constantes et les tables locales, structures
  `PtmfStatePair`/`PtmfNamedState3`/`PtmfNamedState4` pour les tables d'états. **Observé** sur
  34 fonctions (`build/p31-us2/pmf.py`).
- **Statique déclarée après un appel** (phase 10) : le test de la garde suit l'appel quand la
  déclaration `static … states[] = {…};` vient après lui dans le corps, car la statique est
  initialisée au passage de sa déclaration (`frontend_camera_set_default(); static void (C::*s[4])()
  = {…}; (this->*s[state])();`, 8C26B918 ; `chara_making_input_update()` en 8C0968BC).
- **Pointeur de chaîne** (phase 11) : `static const char *prefix = "Area ";` dans le corps donne
  aussi la garde d'un octet, puis une seule écriture du pointeur (vers `@stringBase0`). Une
  globale `const char *` donnerait une donnée initialisée, sans code.
- **Preuve** : **prouvé** (`units/TWindowDuelResult.cpp`, `@sym 8C5283A0 build_page_init`,
  `@sym 8C5283A1 update_page_init` ; `units/vt8C28D358.cpp`, `units/vt8C270D30.cpp` pour la
  déclaration après un appel ; `units/TWindowArea.cpp` 8C2572E8 pour le pointeur de chaîne).
- **Scalaire à initialiseur constant** (phase 17, [78](78-units-10.md)) : `static long sel = 0;`
  dans le corps donne aussi la garde : `mov.b @gardé ; exts.b ; tst ; bf` puis `mov #0,r1 ;
  mov.l r1,@sel ; mov #1,r0 ; mov.b r0,@garde` (8C133D88, garde 8C4EA5A4 après la valeur
  8C4EA5A0). mwshc nomme les symboles `_sel$N` et `_init$N+1` (N croît dans le fichier) : on les
  vérifie par `// @sym ADDR sel$N` avec le numéro relevé par `sh-elf-objdump -r` ; le numéro
  change si le fichier change. **Prouvé** (`units/TLightEditor.cpp`, quatre statiques, 13/13
  relocations vérifiées).

### P4.18 Initialiseurs statiques `__sinit_*`

Un objet global à constructeur produit une fonction `__sinit_<unité>` appelée au démarrage par
`__call_static_initializers` (8C18E4D4) via `__sinit_table` (8C28FB30, 41 entrées). Un objet
global à destructeur est enregistré par `__register_global_object(obj, dtor, regmem)` (8C18E880) :

```text
8c28d3a4: mov.l  0x8c28d3c4,r4    ! lit(8C428AB0) l'objet global
8c28d3a6: mov.l  0x8c28d3c8,r0    ! lit(8C0330E4) TObject::TObject
8c28d3a8: sts.l  pr,@-r15
8c28d3aa: jsr    @r0
8c28d3ac: mov    #0,r5            ! parent NULL
8c28d3ae: mov.l  0x8c28d3c4,r4
8c28d3b0: mov.l  0x8c28d3cc,r0    ! lit(8C26C4C4) vtable de la classe (ctor inline)
8c28d3b2: mov.l  r0,@(24,r4)
8c28d3b4: mov.l  0x8c28d3d0,r6    ! lit(8C428AA4) maillon de chaîne
8c28d3b6: mov.l  0x8c28d3d4,r5    ! lit(8C011FC4) destructeur
8c28d3b8: mov.l  0x8c28d3d8,r0    ! lit(8C18E880) __register_global_object
8c28d3ba: jsr    @r0
```

- **Variantes** : initialisation de mots seuls (`mov #0,r0 ; rts ; mov.l r0,@r1`, 8C28E294) ;
  phase 14 ([64](64-units-7.md)), 17 `__sinit` prouvés : objet sans destructeur dont le constructeur
  est hors ligne (appel terminal `jmp`, 8C28FA80) ; `TObject g(0);` global (`TObject::TObject(0)`
  puis `__register_global_object` avec `~TObject`, 8C28D768) ; flottant ou élément de tableau
  initialisé par une variable d'une autre unité (`float t[5] = {0, k, 0, 0, k};` : seuls les
  éléments non constants sont écrits, 8C28DE90) ; produits `k * 3.0f` (le second `k * 5.0f` est
  réutilisé, 8C28D558) ; copie d'une structure de 1 300 octets (`T a = b;`, boucle `dt` P7.5,
  8C28FA90) ; tableaux sans destructeur (`__construct_array` avec `r6 = 0`, constructeur hors ligne
  parfois vide, 8C28D480, 8C28D3EC) ; objet à constructeur inline `{0, 0}` et destructeur hors
  ligne (8C28D514).
  `__construct_array` (P4.7) ; copies de vecteurs très ordonnancées (`__sinit` des boss, environ
  3 500 octets, non tentés).
- **Ghidra** : 40 des 41 initialiseurs manquaient dans `functions.csv` avant la règle `sinit` de
  `function_bounds.py` ([19](19-open-points.md)).
- **Source** (phase 10) : `class C : public TObject { public: C() : TObject(0) {} virtual ~C(); … };`
  (destructeur hors ligne, défini ailleurs) puis `C obj;` au niveau du fichier. mwshc émet
  `___sinit_<fichier>` que `// @addr 8C28D3A4 __sinit` compare ; le maillon de chaîne (8C428AA4)
  est une donnée locale de l'unité (relocation masquée).
- **Tables de pointeurs de méthodes** (`__sinit` de `TObjEneSlimeOne`, des boss…) : une table
  globale `StateEntry table[15] = {{&C::a, &C::b}, …};` produit bien la copie de 30 triplets depuis
  des constantes anonymes de `.rodata`, mais l'ordre des chargements diffère à partir de la
  dixième entrée (essai non versionné, `build/p10-us1/v/slime.cpp`).
  **Phase 12** : avec le **plug-in R3 du 2 juin** (`// @compiler r3ide`), la même source
  correspond. Un pointeur nul explicite (`0`) est copié depuis **`__ptmf_null` (8C292AE0)**, vérifié
  par `@sym` ; un champ omis en fin d'initialiseur n'est pas copié ; chaque occurrence d'une même
  méthode a sa propre constante anonyme. Les champs non pointeurs (nom de l'état, état suivant,
  P4.23) sont des données statiques que le `__sinit` ne touche pas. **Prouvé** : `sinit_*.cpp`,
  générés par `tools/match_sinit.py` (`TObjEneSlimeOne` 8C28D798, `TObjEnePanarms` 8C28DB94,
  `TObjEnePanBARA` 8C28DEAC, `TBoss4Type2` 8C28E3E4, `TBoss4Type1` 8C28E86C ; 3 456 octets).
  `TBoss4DarkFalz` (8C28EBF0) et `TBoss4Type3` (8C28F268), plus longs que la portée d'un
  `mov.l @(disp,pc)`, ont un literal pool au milieu (`bra` par-dessus) et un ordonnancement
  différent des dernières entrées : non résolus (tailles de tableau 12 à 20 essayées).
- **Preuve** : **prouvé** (`units/vt8C26C4C4.cpp`, 8C28D3A4, avec `@sym 8C011FC4` pour le
  destructeur et `@sym 8C18E880 __register_global_object`). Le runtime est prouvé par
  `runtime_lib.c`.
- **Section (phase 11)** : le `mwshc` du 21 mars range `___sinit_<fichier>` dans `.text` ; celui
  du 12 mai 2000 (R3) le range dans **`.init`** et émet un pointeur `.p__sinit_<fichier>` dans
  `.data` (essai : `struct A { A(); ~A(); int x; }; A a;`). Le corps est le même. Les `__sinit`
  de l'image sont hors du texte (`8C28D390–8C28FAE4`), ce qui va avec une section `.init`. Le
  parcours de la table, lui, est celui du runtime R2 (table terminée par zéro ; le runtime R3 3.02
  parcourt `___static_init_begin/end` et ne correspond pas). **Observé** + **essai**
  ([50](50-toolchain-search.md) §2.4).
- **Retrouver l'unité d'un `__sinit` sans nom (phase 19)** : le code de `sinit_text` suit l'ordre
  des unités dans le texte (collision 8C011…, lobby 8C01BB78, … `TAdVmuSaveCheck` 8C17C53C,
  croissant), **pas** l'ordre de `__sinit_table`. Les objets initialisés suivent le même ordre dans
  `.bss` / `.data`. Encadrer deux fois : voisins dans `sinit_text`, voisins des objets écrits. Les
  deux encadrements doivent désigner la même unité. Un `__sinit` qui ne fait que
  `g = k` (`k` global d'une autre unité, P4.18 « flottant initialisé par une variable ») range
  souvent une variable que plus aucun code ne lit.
  **Observé** : 8C28D6FC (unité `game_mode_offline`), 8C28DACC (son ADX), 8C28E270 (débris de
  De Rol Le) ; [88](88-residue-2.md) §2.

- **Phase 19 ([87](87-units-12.md))** : les deux plus gros `__sinit` (`TBoss4DarkFalz` 8C28EBF0,
  `TBoss4Type3` 8C28F268) contiennent un literal pool au milieu, sauté par un `bra` ; la taille de
  `symbols/functions.csv` s'arrête au pool et `tools/match_sinit.py` perdait les entrées suivantes
  (12 états au lieu de 16). L'émulation couvre désormais tout l'intervalle jusqu'à la fonction
  suivante et s'arrête après le délai du `rts` : les deux tables (16 et 17 états) correspondent avec le
  plug-in R3, comme la table du menu de création de personnage (`CMMainMenu`, 8C28D5C4, entrées de 20
  octets). Les initialisations de flottants globaux distincts (`TWindowDD_WS_ScrollBar`, 8C28F840)
  correspondent avec des globales séparées (une par adresse), pas avec une structure.

### P4.19 RTTI et exceptions

- **RTTI** : absente (P4.12).
- **Exceptions** : le code du jeu est compilé avec `-Cpp_exceptions off` (`-Cpp_exceptions on`
  change le code, [31](31-units-2.md)). Le runtime d'exceptions de `MSLRuntimeDC.LIB` est lié
  quand même (8C18D360…), avec ses chaînes `!bad_alloc!!…` (8C325A90).
- **Preuve** : drapeau **prouvé** par toute la suite ; runtime **prouvé** par `runtime_lib.c`.

### P4.20 Noms décorés

Le jeu n'embarque aucun symbole, mais les objets de mwshc en ont, et `@addr` les utilise :

| Entité | Nom C++ décoré | Symbole ELF (préfixe `_` ajouté) |
|---|---|---|
| fonction C (`extern "C"`) | `sub6x0B_handler` | `_sub6x0B_handler` |
| fonction C++ libre | `get_player_by_id__Fi` | `_get_player_by_id__Fi` |
| méthode | `run_tasks__7TObjectFv` | `_run_tasks__7TObjectFv` |
| méthode statique | `create__11TItemWpnRodFPv` | `_create__11TItemWpnRodFPv` |
| constructeur | `__ct__11TItemWpnRodFP7TObjectPv` | `___ct__11TItemWpnRodFP7TObjectPv` |
| destructeur (le drapeau caché n'apparaît pas) | `__dt__7TObjectFv` | `___dt__7TObjectFv` |
| vtable, RTTI | `__vt__12TObjNpcARW00`, `__RTTI__1A` | `___vt__…`, `___RTTI__…` |
| runtime | `__nwa__FUl`, `__dla__FPv`, `__dl__FPv` | `___nwa__FUl`… |

Format : `nom__<longueur><Classe>F<paramètres>` (`F` fonction, `v` void, `i` int, `l` long,
`s` short, `Us` unsigned short, `Sc` signed char, `Ul` unsigned long, `P` pointeur, `P7TObject`
pointeur sur une classe). Dans `@addr`, une sous-chaîne unique suffit (`get_count`).

- **Preuve** : **prouvé** (noms `@addr` et `@sym` de la suite, `mw_compare.py` les résout,
  [24](24-matching.md) ; types `Fs`, `FUs`, `FSc` vus dans l'essai de P2.4).
- **Codes de répétition et pointeurs de fonction** (phase 11, [48](48-typed-pointers-2.md)) : les
  noms décorés de `modem.lib` du SDK (code SHC, gardés par les symboles du SDK) utilisent aussi
  `T<n>`, qui répète le type du n-ième paramètre en comptant à partir de 1, sans `this`.
- **Arité** (phase 29, [119](119-signatures-8.md) W1) : la décoration d'un nom SHC du SDK
  (`_li_set_mute__Fc`, `_SendIntToDevice__23CommonMemoryInformationFv`) donne l'arité, `this`
  compris pour un membre ; 559 des 562 fonctions décorées déjà signées l'ont (les 3 autres lisent
  moins de registres que déclaré). Une méthode statique ne se distingue pas par le nom ; les
  destructeurs SHC de `modem.lib` observés (8C3E1C70, 8C3EDDE6, 8C3EE0F0) ne reçoivent pas de
  drapeau en r5.
  `_send_conf_to_dte__FPcUcT2` 8C3E04AC donne `(char *, u8, u8)`.
  `_v25terRemoveModNotAuthorised__FPUlUcT2T2T2` 8C3F9C2C donne `(u32 *, u8, u8, u8, u8)`.
  `_dp_get_modulation_type__FPUlPUcT2` 8C3F0BB4 donne `(u32 *, u8 *, u8 *)`, et les octets lus
  par r5 et r6 concordent. Un pointeur de fonction s'écrit `PF<paramètres>_<retour>` :
  `_target_InstallDpIrq__FPFv_v` 8C3F69D8 donne `void (*)(void)`, et
  `_dteSetCallback__FPFv_vT1` 8C3E7CA0 deux de ces pointeurs. `C` avant `F` marque une méthode
  `const` (`what__13bad_exceptionCFv`). Le type de retour n'est jamais codé. Décodage :
  `tools/signatures/sdk_api.py` (`demangle`). **Observé**, non prouvé : aucune source mwshc
  n'emploie `T<n>`.

### P4.21 Classe jamais construite : vtable installée par le seul destructeur

Une classe dont le constructeur est **inline** (défini dans la classe) et qui n'est construite
nulle part n'a **aucun constructeur émis**. Ses virtuels hors ligne (destructeur, `run_task`…)
sont émis quand même, avec la vtable. Dans l'image, la vtable n'a alors qu'**un installeur** :
le `mov.l r1,@(24,r14)` du destructeur (P4.8).

```text
8c040ab6: mov.l  0x8c040ae0,r1    ! lit(8C26D130) : seul chargement de cette vtable dans l'image
8c040ab8: mov    #0,r5
8c040aba: mov.l  0x8c040ae4,r0    ! lit(8C03311C) ~TObject
8c040abc: jsr    @r0
8c040abe: mov.l  r1,@(24,r14)     ! vptr écrit dans le délai
```

- **Source** : `class C : public TObject { public: C(TObject *p) : TObject(p) { m_name = C_name; }
  virtual ~C(); virtual void run_task(); };` puis `C::~C() {}` et `void C::run_task() {…}`,
  sans aucun `new C`.
- **Conséquence** : l'écriture de `m_name` n'est jamais émise. La variable de nom `C_name` reste
  dans `.data`, lue par aucun code (variable **orpheline**, P4.22).
- **Cas** : `TQuadSpriteCtrl` (8C26D130, dtor 8C040AA8), `TObjEneRe2Flower_EffSmoke` /
  `EffCurse2` (8C26E0E8, 8C26E0CC), `TWeaponRandom` (8C27DB38), `TEnemyKiller` (8C271D24), `TJudgeItem`
  (8C27DF30) ([46](46-class-names.md)). Phase 15 : `TTecCtrl` (8C271338), `TDebugSelectWindow`
  (8C26CA18), `TRelCodeLoader` (8C26CEF4), toutes sans constructeur émis ; leur nom vient du rôle ou d'une variable orpheline ([71](71-classes-slots-3.md)).
  Phase 18 : `TDebugLogWindow` (8C26C9FC, dtor 8C033050, rôle lu dans son seul `render`) ; restent
  anonymes vt8C26E104, vt8C270734, vt8C2715AC, vt8C271600, vt8C27B63C, vt8C27B658, vt8C27BDB0,
  vt8C27D520, vt8C27DC74, vt8C2883EC, vt8C288184 (dtor seul, [82](82-classes-slots-4.md)).
  Phase 21 : six de ces classes mortes prennent un nom de rôle, chacune avec deux indices tirés
  de son seul `run_task`/`render` et de son unité ou de l'objet qu'elle pilote : `TProximityLight`
  (8C2715AC), `TItemDropFromData` (8C27B658), `TBoss2FallingPart` (8C27BDB0), `TVmuFileTaskWait`
  (8C27D520), `TEffStarLight2D_PadTest` (8C2883EC), `THotEyeLineCtrl` (8C288184) ; plus
  `THotEyeLineHitLight` (8C288168), construite seulement par la précédente, donc jamais créée
  à l'exécution ([95](95-classes-slots-5.md)). Restent anonymes vt8C26E104, vt8C270734,
  vt8C271600, vt8C27B63C, vt8C27DC74.
- **Ghidra** : la classe n'a qu'un `vtXXXX_dtor` ; `class_hierarchy.py` la marque `dtor-chain`
  sans constructeur.
- **Preuve** : **essai** (`TDeadCtrl` ci-dessous, `-O4 -RTTI off`) : l'objet contient
  `___dt__9TDeadCtrlFv`, `_run_task__9TDeadCtrlFv` et `___vt__9TDeadCtrl` (relogée dans le seul
  destructeur), aucun `___ct__9TDeadCtrl…`, et `_TDeadCtrl_name` sans relocation dans `.text` ;
  **observé** sur les adresses ci-dessus.

  ```cpp
  const char *TDeadCtrl_name = "TDeadCtrl";
  const char *TUsed_name = "TUsed";
  class TDeadCtrl : public TObject { public:
      TDeadCtrl(TObject *p) : TObject(p) { m_name = (char *)TDeadCtrl_name; }
      virtual ~TDeadCtrl(); virtual void run_task(); long state; };
  TDeadCtrl::~TDeadCtrl() {}
  void TDeadCtrl::run_task() { state = 1; }
  ```

### P4.22 Variables de nom dans l'ordre du source (variables orphelines)

Chaque classe nommée a sa variable `const char *C_name = "C";` (P4.2). mwshc range ces
variables dans `.data` **dans l'ordre du source**, et leurs chaînes dans `@stringBase0` (P1.7)
dans le même ordre. Une variable que **aucun code ne lit** reste à sa place : elle donne le nom
d'une classe dont le constructeur n'écrit pas `m_name` (P4.21, ou constructeur qui omet
l'écriture).

```text
8C2FD600: 8C2FD61C               ! variable lue par aucun code
8C2FD61C: "TObjAction\0MISS\0HP\0TP\0MESETA\0EXP\0"   ! @stringBase0 de l'unité
8c0465bc: mov.l  0x8c0465f0,r1    ! lit(8C2FD61C) dans vt8C26D23C_show_miss_text
8c0465be: add    #11,r1           ! "MISS" = base + 11 : même unité que la variable
```

- **Lecture** : entre la variable de la classe nommée qui précède et celle de la classe nommée
  qui suit, les classes anonymes du code (même ordre) sont les candidates. Une seule candidate,
  ou un rôle qui concorde avec l'ordre : la classe prend le nom. Quand la chaîne est la
  **première du pool** d'une unité, la classe est dans cette unité (`TObjAction` 8C26D23C,
  `TObjNpcTown` 8C26CF10, `TAdVMPlayer` 8C2810E4).
- **Piège** : l'ordre des données suit celui du source, pas toujours celui du code émis : les
  fonctions inline et les destructeurs implicites sont émis en fin d'unité (`TList`/`TTimeList` :
  variables avant `TMainTask`, destructeurs 8C033A98/8C033B24 après lui). Le nombre de variables
  et de classes peut différer (4 variables pour 3 classes mortes dans l'unité
  `TObjEneRe2Flower_Bomb`) : sans indice de rôle, ne pas nommer.
- **Classe construite sans écriture du nom** (phase 12) : `TBgmVolOfs` (variable 8C34D598, entre
  `TObjTagChallenge` et `TItemDisconnectCtrl`) est `vt8C28D278`. Sa vtable est installée en ligne
  par son créateur (8C26A45E), mais aucun code ne lit la variable : le constructeur inline n'écrit
  pas `m_name`. Le rôle concorde (décalage de volume de la BGM ramené à 0). L'ordre des
  **vtables** sert aussi de fenêtre : `TSetEvtScriptCore` est vt8C27D5D0, seule vtable entre
  celles des deux classes nommées voisines ; `TObjHotEyeLine` est vt8C2881A0, seule fille de
  `TObjColli` parmi trois candidates. **Observé**.
- **Contre-exemple d'ordre** (phase 12) : `TTeamName` (8C34D6A0) précède la variable de
  `TObjDeadListWin` (8C34D6C8), alors que la seule candidate de la fenêtre, `vt8C28D358`, suit
  `TObjDeadListWin` dans le code (8C26B7E4 > 8C26B4E0) et dans les vtables (8C28D358 > 8C28D33C).
  L'ordre exclut la candidate, même si son rôle (saisie au clavier) irait : ne pas nommer. Les
  variables des classes nommées se relisent aussi quand le motif de recherche les rate (chaîne non
  précédée d'un octet nul : `TObjDeadListWin`). **Observé** ([55](55-classes-slots.md)).
- **Classe morte, deux fenêtres concordantes** (phase 14) : `TSGCtrl` (variable 8C328910, jamais
  lue) est entre `TOHealGeneral` (vtable 8C27E1D8) et `TOCtrlDubchik` (8C27E23C). `vt8C27E220`
  est la seule vtable entre les deux, et son code (`run_task` 8C1A0BA8, destructeur 8C1A0BB0)
  est entre le destructeur de `TOHealGeneral` (8C1A0358) et le constructeur de `TOCtrlDubchik`
  (8C1A0BF4). Pas de constructeur ni d'installeur hors destructeur : classe déclarée mais jamais
  construite (`run_task` et `render` vides). Les deux fenêtres (données et code) font les deux
  indices. **Observé** ([65](65-classes-slots-2.md)).
- **Variable suivie d'une table que lit la classe** (phase 15) : `TTecCtrl` (variable 8C3107EC,
  jamais lue) est suivie **sans trou** de la table `technique_names` (8C3107F0 :
  `TECHNIQUE_FOIE` … `TECHNIQUE_LUKER`). Le seul code qui lit cette table est le `render` de
  `vt8C271338` (8C0AEC04 : nom de la technique, puis POWER / SPEED / SCOPE…), classe morte dont le
  destructeur (8C0ADF2C) est dans l'unité des fonctions de contrôle (`tech_get_level_params`,
  `technique_create_effect`). Les données d'une unité se suivent : la table range la classe dans
  l'unité de la variable. Indice de données plus fort que l'ordre seul quand deux vtables
  encadrent la variable (l'autre, vt8C271314, porte déjà son nom de rôle). **Observé**
  ([71](71-classes-slots-3.md)).
- **Preuve** : **essai** de P4.21 (`.data` = `TDeadCtrl_name`, `TUsed_name` dans l'ordre du
  source ; `@stringBase0` = `"TDeadCtrl\0TUsed\0"`) ; **observé** sur 94 variables orphelines de
  l'image, dont 73 attribuées ([46](46-class-names.md)).

### P4.23 Table d'états à noms de débogage (structures de pointeurs de membres)

```text
8c1ae674: mov.l  lit(0x398),r0
8c1ae676: mov.l  lit(8c332b50),r5     ! table des états
8c1ae678: mov.l  @(r0,r14),r1         ! état courant
8c1ae67a: mov    #52,r0
8c1ae67c: mul.l  r0,r1                ! état * sizeof(DFState)
8c1ae67e: sts    macl,r1
8c1ae680: add    #28,r5               ! offsetof(DFState, host)
8c1ae682: add    r1,r5
          …                           ! copie des 3 mots vers @r15, __ptmf_test
8c1ae69a: mov.l  lit(__ptmf_scall),r1
8c1ae69c: mov    r14,r4
8c1ae69e: jsr    @r1
8c1ae6a0: mov    r15,r0
```

- **Source** : une table de structures dont le premier champ est le **nom de l'état** (chaîne de
  débogage), suivi de pointeurs de membres :

  ```cpp
  typedef void (TBoss4DarkFalz::*DFFunc)();
  struct DFState { const char *name; DFFunc enter; DFFunc exit_; DFFunc host; DFFunc update; };
  extern DFState df_states[16];
  void TBoss4DarkFalz::call_state_host() { DFFunc f = df_states[state].host; if (f) (this->*f)(); }
  ```

  Le multiplicateur (`mov #52`) donne la taille de la structure et l'`add #k` le champ appelé.
  C'est la forme « nommée » de P4.16 (dont les entrées de 24 octets n'ont pas de nom).
- **Dans l'image** : `TBoss4DarkFalz` (8C332B50, 52 octets : nom; entrée +4; sortie +0x10;
  décision du meneur +0x1C; mise à jour +0x28 ; noms `EDITOR`, `WAIT_CASKET`, `DEMO_WARP0`…
  en 8C332EA8) ; `TBoss4Type1/2/3` (8C332314, 8C331D20, 8C333180, 44 octets : nom; action
  suivante; entrée +8; décision +0x14; mise à jour +0x20 ; noms `APPEAR`, `WAITNEXT`, `BEAM_L`,
  `CUT`, `LIBERA`…). Les pointeurs de membres sont remplis par un `__sinit_*` (P4.18) ; les
  noms se lisent dans le dump RAM ou dans `baserom.bin`. Le champ `+0x1C`/`+0x14` n'est appelé
  que si le joueur local est meneur de l'étage (`run_task` teste `+0x394`).
- **Ghidra** : la copie du triplet puis `__ptmf_test()` / `__ptmf_scall(this)` sans argument
  visible (P4.15) ; l'indice de champ n'apparaît que dans le désassemblage (`add #k`).
  Les cibles des triplets `{0, -1, f}` rangés en données ne sont souvent **pas** des fonctions
  pour Ghidra (`LAB_…`). Rien ne les appelle directement. Phase 12 ([56](56-proof-feedback-2.md)) :
  748 triplets après `game_text`, 90 cibles sans fonction, dont les 14 états de `TObjEnePanBARA`
  (8C3226A0). La règle `ptmf` de `tools/function_bounds.py` les crée. **Observé**.
- **Niveau** : `-O4`.
- **Preuve** : **essai** `MATCH` sur 8C1AE66C et 8C1AE6BC (80 octets chacun, 3 relocations
  vérifiées : table, `__ptmf_test`, `__ptmf_scall`) avec la source ci-dessus ([47](47-analysis-names-6.md)).

### P4.24 Destructeurs parents vides sur deux niveaux : `#pragma inline_depth(2)`

Quand le parent **et** le grand-parent ont un destructeur défini dans la classe (vide ou non), le
destructeur fille de l'image développe les deux : il écrit sa vtable, teste `this`, écrit la vtable
du parent, teste `this` **encore**, écrit celle du grand-parent, puis appelle l'arrière-grand-parent
avec `mov #0,r5` :

```text
8c1cf0e2: mov.l  lit(8C281FD8),r1 ; jsr entity_list_remove ; mov.l r1,@(24,r13)   ! corps de la fille
8c1cf0f0: tst    r13,r13 ; bt fin
8c1cf0f4: mov.l  lit(8C2821F8),r0                  ! vtable du parent (inline)
8c1cf0f6: tst    r13,r13 ; bt.s fin ; mov.l r0,@(24,r13)
8c1cf0fc: mov.l  lit(8C28223C),r0 ; mov r13,r4 ; mov.l r0,@(24,r13)   ! vtable du grand-parent (inline)
8c1cf102: mov.l  lit(TObjColli::~),r0 ; jsr @r0 ; mov #0,r5
```

- **Source** : `class G : public TObjColli { virtual ~G() {} };`, `class P : public G { virtual ~P()
  {} };`, `C::~C() { entity_list_remove(this); entity_free_collision_spheres(this); }` et
  **`#pragma inline_depth(2)`** en tête du fichier. Sans le pragma, mwshc développe le parent
  mais **appelle** le destructeur du grand-parent (comme P3.9 pour les constructeurs).
- **Constructeurs** (phase 64) : `new TOBoss4Tower(arg)` dont le constructeur inline appelle le
  constructeur inline de `TOBoss4` : sans le pragma, celui de `TOBoss4` reste appelé ; avec
  `#pragma inline_depth(2)`, les deux sont dépliés dans `TOBoss4Tower_create` (8C1DAFB8,
  `units/TOBoss4Bird.cpp`, prouvé ; les huit autres fonctions du fichier ne changent pas).
- **Variantes** (phase 14, [64](64-units-7.md)) : les deux niveaux ont un corps (`TObjAreaWarp` et
  `TObjWarpBase` appellent chacun le slot 17, 8C089828) ; parent à corps (liste et sphères) sur
  `vt8C270240` à membre détruit avec `-1` (conteneurs antiques communs et rares, 8C1E48B8). Le
  pragma ne change aucune des 36 autres fonctions du fichier des représentants.
- **Niveau** : `-O4`, les trois builds.
- **Ghidra** : deux écritures du vptr de suite et deux tests de `this` ; seul l'appel final est
  visible comme destructeur parent.
- **Preuve** : **prouvé** (`families_p14_reps.cpp` 8C1CF0D4, 8C089828, 8C1E48B8 ; familles `rock78`,
  `warp94`, `contanc90` de `families_p14.cpp`, 10 membres) ; **contre-épreuve**
  `xfail_p14_inline_dtor_depth.cpp` (sans le pragma).
- **Phase 68** ([171](171-units-65-lot6.md)) : trois niveaux de destructeurs inline dont le dernier a
  un corps (`TItemShootModelRotZ` et `TItemShootGun` → `TItemShootModel` → `TItemShoot`, qui marque
  son étoile à détruire) : avec le pragma, 8C1ACB94 et 8C1ACC00 déplient les trois et appellent
  `TObject::~TObject` ; sans, ils appellent `TItemShoot::~TItemShoot`. Plug-in `r3ide`
  (`units/TItemShootGun.cpp`, prouvé).

### P4.25 Ajusteur de `this` d'une base secondaire : `add #-k,r4 ; jmp`

```text
8c21e170: add    #-4,r4              ! this de la base secondaire -> this de la classe
8c21e172: mov.l  lit(8C21D744),r0    ! TQuestListOnline_run
8c21e174: jmp    @r0 ; nop
8c21e178: .long  8C21D744
8c21e17c: add    #-4,r4              ! même forme pour le destructeur
8c21e17e: mov.l  lit(8C21D694),r0 ; jmp @r0 ; nop   ! TQuestListOnline_dtor
```

- **Source** : héritage multiple. `struct C : B, A { virtual ~C(); virtual void run(); };` où `run`
  redéfinit une méthode virtuelle de la base `A` placée en `+k`. mwshc émet, **après** les
  fonctions de la classe et dans l'ordre des redéfinitions, une fonction `@k@run__1CFv` (puis
  `@k@__dt__1CFv`) de 12 octets : `add #-k,r4`, appel terminal (P2.7) vers la méthode, `nop` dans
  le délai, puis le littéral. Ces adresses ne figurent que dans la vtable de la base secondaire
  (ici 8C283B44 : slot 0 = ajusteur du destructeur, slot 5 = ajusteur de `run`).
- **Niveau** : identique de `-O2` à `-O4` (aucun choix d'optimisation dans la forme).
- **Ghidra** : une fonction de 8 octets « `TQuestListOnline_run(param_1 + -4)` » sans appelant
  direct ; le `this` réel n'est pas de la classe de la méthode visée. Ne pas la nommer
  `Classe_methode` (règle des lecteurs : `this` est la base secondaire, pas la classe) ; un nom de
  rôle `…_adjustor_thunk` suffit.
- **Preuve** : **essai** (phase 16, US3) : la source ci-dessus compilée avec `tools/mwshc.sh -proc
  SH4 -endian little -mw_fp hardware -Cpp_exceptions off -O4 -lang c++` donne
  `_@4@run__1CFv` et `_@4@__dt__1CFv` octet pour octet comme 8C21E170 / 8C21E17C (aux littéraux
  près), dans le même ordre ; **observé** 8C21E170, 8C21E17C ([74](74-game-residue.md)).
  **Prouvé en phase 21** pour 8C21E17C (`units/quest_list_online_dtor_adjustor_thunk.cpp`, relocation
  vers le destructeur 8C21D694 vérifiée ; P4.32).

### P4.26 `new` de placement après `heap_alloc` : un seul registre pour l'objet

```text
8c185da0: mov.l  lit(8C4EA2E0),r0 ; mov.l @r0,r4   ! obj_heap
8c185da4: mov.l  lit(8C122AC8),r0 ; jsr @r0         ! THeap::heap_alloc
8c185da8: mov    #104,r5                            ! sizeof(TParticleCtrl)
8c185daa: tst    r0,r0
8c185dac: bt.s   8c185dd4
8c185dae: mov    r0,r14                             ! un seul registre gardé
...
8c185dc8: mov    r0,r4                              ! this du constructeur : r0, pas r14
```

- **Source** :
  `inline void *operator new(unsigned long, void *p) { return p; }` puis
  `T *p = (T *)obj_heap->heap_alloc(sizeof(T)); ::new (p) T(…);` et `return p;`.
  Avec `new T(…)` (P4.4), mwshc garde le résultat dans **deux** registres (`mov r0,r14` puis un
  second registre pour `this`) ; la forme de placement ne garde que r14.
- **Pièges** : `::new` est obligatoire quand la classe a son propre `operator new` (P4.11), sinon
  la forme de placement est masquée. Ne pas ajouter de `if (p)` : le `new` de placement teste déjà
  le pointeur ; un second test ajoute un `tst`.
- **Niveau** : `-O4`, les trois builds.
- **Ghidra** : `iVar = THeap::heap_alloc(obj_heap, 0x68); if (iVar != 0) { ctor(iVar, …); }`,
  identique à P4.4 ; seul le désassemblage (`mov r0,r4` au lieu de `mov rN,r4`) départage.
- **Preuve** : **prouvé** (`units/TObject_8C185CE8.cpp` 8C185D94, ancien blocage du §9 ;
  `units/TObjBoss2RaftSplash.cpp` run_task ; phase 16, [73](73-units-9.md)).

### P4.27 Répartiteur de phases : un gestionnaire partagé par plusieurs phases avec une constante

```text
8c145830: shll2  r5 ; mova table,r0 ; mov.l @(r0,r5),r0 ; jmp @r0   ! switch (phase), P7.1
8c1458d4: mov.l  lit(8C146264),r0
8c1458d6: jsr    @r0
8c1458d8: mov    r6,r5               ! state(ev) : l'événement passe de r6 à r5 dans le délai
8c1458de: mov.l  lit(8C1466C4),r0
8c1458e0: mov    r6,r5
8c1458e2: mov    #1,r7
8c1458e4: jsr    @r0
8c1458e6: mov    #0,r6               ! lanes(ev, 0, 1) : la dernière constante dans le délai
```

- **Source** : `void C::run_phase(int phase, int ev) { switch (phase) { case 2: s2(ev); break;
  case 3: lanes(ev, 0, 1); break; case 0x13: ram(ev, 2); break; … } }`. `this` reste dans r4
  sans instruction ; l'événement (0 image, 2 / 0xB décision, 3 fin, 4 entrée, 9 script) passe de
  r6 à r5 ; les constantes vont dans r6 / r7.
- **Lecture** : une même cible appelée par plusieurs `case` avec des constantes différentes est
  **un état paramétré**, pas plusieurs états : couloirs de départ et d'arrivée de
  `TBoss2DeRolLe_state_swim_lanes` (phases 3 / 5 / 6 / 8 / 9 / 0xB / 0xC / 0xE) et
  `_state_cross_lanes` (phases 4 et 10 : couloirs opposés 0 ↔ 2), côté 0 / 2 de
  `_state_ram_tunnel` (0x12 / 0x13), numéro de phase de `TBoss1Dragon_state_burrow_travel`
  (0x10 / 0x11). Nommer la cible par le rôle commun ; la constante va dans la note.
- **Ghidra** : `FUN_x(param_3, 0, 2)` sans `this` tant que la cible n'a pas de signature (P2.12) ;
  une fois typée, `C_state(this, param_3, 0, 2)`.
- **Niveau** : `-O4`.
- **Preuve** : **essai** (phase 17, [79](79-enemy-states.md)) : la source ci-dessus (classe `TB`,
  huit cas) compilée par `tools/mwshc.sh -proc SH4 -endian little -mw_fp hardware
  -Cpp_exceptions off -O4 -lang c++` donne les mêmes blocs de cas (`jsr ; mov r6,r5` pour un
  argument ; `mov r6,r5 ; mov #b,r7 ; jsr ; mov #a,r6` pour deux constantes ; `mov r6,r5 ; jsr ;
  mov #k,r6` pour une) ; **observé** 8C14581C (`TBoss2DeRolLe_run_phase`), 8C0685F8.

### P4.28 Constructeur qui appelle un virtuel : appel indirect par la vtable qu'il vient d'installer

- **Séquence** (`TMaterialFade` 8C114D38, vptr en +0x14) :
  `mov.l lit(vtable),r0 ; mov.l r0,@(20,r14)` puis, plus loin, `mov.l @(20,r4),r0 ;
  mov.l @(16,r0),r0 ; jsr @r0` (slot 2, `show`).
- **Idiome** : `A::A() { speed = 0.04f; v02(); }`. mwshc ne dévirtualise pas l'appel d'un
  virtuel dans le constructeur : il relit le vptr qu'il vient d'écrire. Un helper appelé juste
  après l'installation de la vtable fait de même (`camera_fade_init` 8C178484 : slot +0x10 ;
  8C1F1A00 : slot +0x14).
- **Lecture Ghidra** : `(**(code **)(*(int *)((int)this + 0x14) + 0x10))();` dans un
  constructeur ; avec le type de [86](86-non-tobject-classes.md), l'appel passe par
  `this->vtable`.
- **Niveau** : `-O4`.
- **Preuve** : **essai** (phase 19, [86](86-non-tobject-classes.md)) :
  `class vt8C275348 { public: vt8C275348(); float color[4]; float speed; virtual ~vt8C275348();
  virtual void v01(long); virtual void v02(); virtual void v03(); };`
  `vt8C275348::vt8C275348() { speed = 0.04f; v02(); }` avec `// @addr 8C114D38
  __ct__10vt8C275348Fv`, `tools/mw_compare.py` : MATCH (44 octets).

### P4.29 Fonction sur un sous-objet ou une petite structure : le préfixe de classe de l'appelant trompe

- **Séquence** : l'appelant passe `this + k` (`mov r14,r4 ; add #k,r4`, ou `mov.l lit(k),r0 ;
  add r14,r0`) ou un pointeur rangé dans l'objet (`mov.l @(k,r14),r4`), puis `jsr`. L'appelée
  lit en `@r4` une donnée qui n'est pas un pointeur (`fmov @r4,fr2`, `mov.b @r4,r0`) ou un
  entier en +0x8..+0x18 (`mov.l @(16,r4),r0` comparé, multiplié).
- **Idiome** : `static void f(Ramp *c)` ou méthode d'un objet inclus (`TMaterialFadeAlphaSaved`
  en +0x35C) ; `extern "C" void page_counter_draw(PageCounter *pc, WinState *st)`. Rien dans le
  code ne dit la classe : seule la disposition lue.
- **Pièges** : les noms d'analyse prennent la classe de l'appelant (`TObjColli_update`,
  `TWindowBase_draw_texture`, `TWindowLockOn_item_size`, `TItemWpnShuriken_set_scale_1_6`) ; la
  signature déduite du préfixe type alors `this` à tort. Contrôle : un membre de la structure de
  la preuve qui contredit l'en-tête de `TObject` (non-pointeur en +0, +8..+0x18 ; non-16 bits en
  +4/+6) exclut un `TClasse *` (`tools/check_proofs_symbols.py`, contrôle `this`, [89](89-proof-consistency.md)).
  Un rappel passé à `TItemTimer_ctor(objet, f, n)` reçoit l'objet du minuteur, pas l'appelant.
- **Lecture Ghidra** : `(this->obj).up = (TObject *)(n & 0xff)`, `*(float *)&(this->obj).flags`,
  `TObjColli_update((TObjColli *)&this->field_0x35c)` : le type de `this` est faux.
- **Niveau** : `-O4`.
- **Preuve** : **prouvé** `units/TObjColli.cpp` (8C1F1A1C, objet `ColliRamp` : flottant +0,
  entier +0x18), `units/TWindowBase_8C193188.cpp` (`PageCounter` : octet +0),
  `units/TWindowLockOn.cpp` (`LockOnList` : entier +0x10), `units/TItemWpnShuriken.cpp`
  (`TecSlicer`, rappel de `TItemTimer`) ; **essai** (phase 20, [89](89-proof-consistency.md) §3) :
  `vt8C2834DC.cpp` + `gap_8C1F1A00.cpp` + `TObjColli.cpp` dans un seul fichier : 6/6 MATCH.

### P4.30 Gestionnaire de phase sans nom : `param_1[1].champ` = this + sizeof(base) + champ

- **Séquence** : un `FUN_` appelé par un `run_phase` (P4.27) écrit ses champs par des
  littéraux de pool au-delà de la base : `mov.l lit(0x460),r0 ; mov.l rN,@(r0,r14)`
  (8C0556A2 : 0x460 ; 0x43C ; 0x464 ; 0x438 ; 0x440 ; 0x428 ; 0x430).
- **Idiome** : `void TObjEneBm3Fly::state_x(int ev) { … circle_height = nest_pos_y + 45 … }` :
  méthode de la classe fille, champs propres à la fille.
- **Lecture Ghidra** : sans signature, Ghidra type `this` par la base la plus proche
  (`TObjEneDD_ST *param_1`) et écrit `param_1[1].set_entry`, `param_1[1].f_0060`,
  `(&param_1[1].obj)->name` : l'indice `[1]` ajoute `sizeof(TObjEneDD_ST)` (0x3DC), puis le
  champ de la base. 0x3DC + 0x84 (`set_entry`) = 0x460 (`circle_height` de TObjEneBm3Fly) ;
  0x3DC + 0x60 = 0x43C (`nest_pos_y`). Relire les littéraux du désassemblage avant de nommer
  un champ ; le nom de champ affiché est celui de la base, il est faux.
- **Niveau** : `-O4`.
- **Preuve** : **observé** 8C055618 (désassemblage 8C0556A2..8C05571C, comparé au ctor 8C054CEC
  qui range `nest_pos_*` en +0x438..+0x440) ; même forme 8C055A54, 8C0D690C, 8C0D6D04,
  8C0F5964 ([94](94-states-roles.md) §2).

### P4.31 Fondu d'apparition ou de disparition : slot de `TMaterialFade` appelé à chaque image

- **Séquence** : dans un gestionnaire d'état, `mov.l lit(k),r0 ; mov r13,r4 ; add r0,r4 ;
  mov.l @(20,r4),r0 ; mov.l @(24,r0),r0 ; jsr @r0 ; nop ; tst r0,r0 ; bt` (8C0D7538..8C0D7548,
  k = 0x404) : appel du vptr en +0x14 d'un membre inclus, puis test du résultat.
- **Idiome** : `m_fade.show();` à l'entrée puis `if (m_fade.fade_out()) step = 2;` à chaque
  image (ou `hide()` puis `fade_in()`). Les slots de `TMaterialFade` (vtable 8C275348, deux mots
  d'en-tête) sont aux déplacements +0xC `set_fade_frames`, +0x10 `show`, +0x14 `hide`,
  +0x18 `fade_out`, +0x1C `fade_in` ; `fade_in` / `fade_out` avancent la rampe d'un pas et
  rendent 1 à la fin.
- **Lecture** : `hide` + `fade_in` répété = apparition ; `show` + `fade_out` répété = disparition.
  C'est un indice d'état fort (P4.16, [79](79-enemy-states.md)) : Sorcerer 2 / 3, Shinowa 9,
  Df2Bringer 2 / 3. `enemy_fade_start_appear` (slot +0xC seul) ne fait que régler la durée.
- **Lecture Ghidra** : `(**(code **)(*(int *)&param_1[1].field_0x9c + 0x18))()` ou
  `(*param_1[1].obj.vtable[7])()` (P4.30 : `[1].obj.vtable` est le vptr du membre inclus, pas
  celui de l'objet ; `vtable[7]` = +0x1C).
- **Niveau** : `-O4`.
- **Preuve** : **observé** 8C0D748C, 8C0C9E30, 8C0CA13C, 8C0F5964, 8C0F5C4C ; vtable 8C275348
  lue dans l'image (8C275350.. : 8C114D64 dtor, 8C114D90, 8C114DA0, 8C114DB8, 8C114DD8,
  8C114DFC) ; noms des slots dans `symbols/slot-names.csv` (8C275348) ; P4.28 (même vptr en +0x14).

---

### P4.32 Héritage multiple, première base sans virtuel : vptr propre après les bases, ajusteur `@4@`

```text
8c21d60c: jsr TShopWindowBase::TShopWindowBase   ! r4 = this + 4
8c21d61c: mov.l r5,@(48,r0)                       ! vptr propre (8C283B34) en +0x30
8c21d624: mov.l r5,@(28,r4)                       ! vptr de la base en +0x1C (= vtable + 8)
8c21e17c: add #-4,r4 ; mov.l lit(dtor),r0 ; jmp @r0 ; nop   ! ajusteur du destructeur
```

- **Source** : `struct QuestListHead { long f_0000; }; class TQuestListOnline : public QuestListHead,
  public TShopWindowBase { … virtual ~TQuestListOnline(); … };` : la base sans virtuel occupe +0,
  `TShopWindowBase` (vptr +0x18 de son `TObject`) est en +4, et le premier virtuel déclaré par la classe
  place son propre vptr après les bases (+0x30). Le compilateur émet aussi l'ajusteur
  `_@4@__dt__16TQuestListOnlineFv` (P4.25), que l'image range ailleurs (8C21E17C) : il se prouve dans
  un fichier séparé avec la même classe.
- **Usage** : deux écritures de vtable dont la seconde vaut la première + 8, à des déplacements
  différents, et un constructeur de base appelé sur `this + 4`.
- **Niveau** : `-O4`, build de mars.
- **Preuve** : **prouvé** (`units/unit_8C21D604.cpp` 8C21D604/8C21D694 et
  `units/quest_list_online_dtor_adjustor_thunk.cpp` 8C21E17C, phase 21, [93](93-units-14.md)) ;
  blocage « TQuestListOnline » des phases 19-20 levé.

### P4.33 Destructeur qui appelle directement `~TObject` : la source dérive de `TObject`

- **Symptôme** : une seule écriture du vptr puis `jsr TObject::~TObject` (8C03311C) avec `r5 = 0`,
  alors que `class-hierarchy.csv` donne un parent intermédiaire (vt8C26CAA4 pour `TWindowSubTechnique`,
  `TWindowSubEquip`, `TWindowReturnCity`, `TWindowSubOption`).
- **Source** : la classe dérive de `TObject` dans la source. Un parent intermédiaire déclaré sans
  destructeur fait émettre un destructeur implicite inline qui réécrit son vptr (deux écritures, P4.24).
- **Preuve** : **prouvé** (`units/TWindowSubTechnique.cpp` 8C1A8D1C, `units/TWindowSubEquip.cpp`
  8C1D4DBC, `units/TWindowReturnCity.cpp`, phase 21) ; parent intermédiaire : **essai** (DIFF de 10
  instructions).

### P4.34 Appel virtuel à arguments flottants : `fmov @rN,fr4` dans le délai, arguments perdus par Ghidra

- **Séquence** : `mov.l lit(k1),r1 ; mov r14,r5 ; mov.l lit(k0),r3 ; add r1,r5 ; mov.l @(24,r4),r0 ;
  mov r14,r1 ; add r3,r1 ; fmov @r5,fr5 ; mov.l @(52,r0),r0 ; jsr @r0 ; fmov @r1,fr4` : deux
  champs flottants de `this` (décalages k0, k1 > 0x3C, donc chargés par `lit`) passés en fr4/fr5 à
  la méthode +0x34 de la vtable (slot 11, `TObjBase_is_in_view`).
- **Idiome** : `if (this->is_in_view(this->view_far, this->view_radius))` dans un `render`.
- **Lecture Ghidra** : `(*(this->obj).vtable[0xd])()` sans argument quand le slot n'a pas de
  signature ; `CONCAT44(this->f_A, this->f_B)` quand elle en a une. Lire les `fmov @rN,frK`
  avant le `jsr` pour retrouver les champs.
- **Niveau** : indépendant (ordre des chargements fixé par l'ordonnanceur).
- **Preuve** : **observé, non prouvé** : `TOBind_render` 8C1B0B1C (fr4 = +0x108, fr5 = +0x10C,
  8C1B0B22..8C1B0B36) et `TOCtrlDubchik_render` 8C1A0EA8 (+0x390 / +0x394) ; docs/100 § 3.

### P4.35 `#pragma auto_inline off` : garder une fonction appelée

- **Symptôme** : une fonction courte de l'unité (identité, recherche d'une place libre, désembrouillage
  d'un caractère) est appelée par `jsr` dans l'image ; mwshc `-O4` la déplie chez l'appelant défini
  après elle.
- **Source** : `#pragma auto_inline off` avant la fonction (et `#pragma auto_inline reset` après, si
  d'autres doivent rester dépliables). `-O2` garde aussi l'appel, mais change le reste.
- **Preuve** : **prouvé** (`units/TWindowSubShortCutList.cpp` 8C21CD3C, `units/unit_8C20A8FC.cpp`
  8C20A9E0, `units/str_prime_prs.cpp`, phase 23, [102](102-units-16b.md)).

### P4.36 Fonction dépliée automatiquement : ses registres dépendent de sa forme, pas de son code seul

- **Symptôme** : une petite fonction correspond seule, mais ses copies dépliées (P4.35 inverse :
  inline automatique chez l'appelant défini après elle) ont deux registres permutés.
- **Source** : choisir la forme dont **les deux** correspondent. `str_read_csv_token` 8C2181A0 :
  `for (i = 0; i < 16; i++) { c = *s; if (!c) break; s++; if (c == ',') break; *d++ = c; }`
  correspond seule et dépliée quatre fois dans 8C21823C ; avec `for (…; i++, d++) { …; *d = c; }`,
  la fonction seule correspond mais les copies dépliées échangent r6/r7 (compteur, destination).
- **Aussi** : une fonction `inline` membre appelée depuis un constructeur `inline` lui-même déplié
  n'est pas dépliée (appel `jsr`) : écrire son corps dans chaque constructeur (macro) ;
  `TOExplosiveMachine03_create` 8C1C1058.
- **Preuve** : **prouvé** (`units/unit_8C217FD0.cpp` 8C2181A0 et 8C21823C ;
  `units/TOExplosiveMachine.cpp` 8C1C1058 ; phase 26, [112](112-units-19.md)).

---

## 5. Entiers et signes

### P5.1 Signé ou non signé

| Comparaison | Signé | Non signé |
|---|---|---|
| `a >= b` | `cmp/ge` | `cmp/hs` |
| `a > b` | `cmp/gt` | `cmp/hi` |
| `a >= 0` | `cmp/pz` | (toujours vrai) |
| `a > 0` | `cmp/pl` | `tst ; …` (≠ 0) |

Un champ `u16` lu est suivi de `extu.w`, un `s16` de `exts.w` (après `mov.w`, qui étend déjà le
signe). Chaque type ne change qu'un octet : c'est le test de signe le plus sûr.

- **Preuve** : **prouvé** (`player_handlers.cpp`, `item_count.cpp`, `tobject.cpp`) ;
  **contre-épreuve** `xfail_signedness.cpp` (`cmp/hs` au lieu de `cmp/ge`, deux fois ; `exts.w` au
  lieu de `extu.w`).

### P5.2 Compteurs non signés

- `f <= 0` sur un `long` : `mov #0,r0 ; cmp/ge r1,r0 ; rts ; movt r0` (8C095C7C). Sur un
  `unsigned long`, `f <= 0` devient `f == 0` (`tst ; movt`).
- Un compteur `unsigned long` comparé donne `cmp/hi` ; signé, `cmp/gt` (`TObjRain` +0xF8).
- **Preuve** : **prouvé** (`enemies.cpp`, `rain.cpp`) ; **contre-épreuve**
  `xfail_unsigned_counters.cpp`.

### P5.3 `short = -1` contre `unsigned short = 0xFFFF`

```text
8c179e5c: mov.l  0x8c179e64,r0    ! lit(0x238)
8c179e5e: mov    #-1,r1           ! short f_0238 = -1
8c179e60: rts
8c179e62: mov.w  r1,@(r0,r4)
```

Un `unsigned short` qui reçoit 0xFFFF charge un littéral `0x0000FFFF` par `mov.l`.

- **Preuve** : **prouvé** (`items.cpp` 8C179E5C) ; **contre-épreuve** `xfail_u16_minus1.cpp`.

### P5.4 Rendre un `short`

`return f_0140;` sur un `short` : `mov.w` sans extension. Sur un `unsigned short`, `extu.w` en
plus. Le type de retour se lit dans le code.

- **Preuve** : **prouvé** (`items.cpp`, `TItemEquipBase` +0x140).

### P5.5 Double `extu.w` : accesseur inline

Un champ non signé lu par un accesseur inline qui rend un `long` (`long get_state() { return
state; }`) donne `mov.w ; extu.w ; extu.w`. Lu directement, un seul `extu.w`.

- **Preuve** : **prouvé** (`units/TWindowSubGameEnd.cpp`, `TWindowMenu` +0x80) ;
  **contre-épreuve** `xfail_p8_u16_accessor.cpp`.
- **Autre build (phase 11)** : avec le `mwshc` du 12 mai 2000 (R3), c'est la lecture **directe**
  qui donne les deux `extu.w` de l'image : `menu->state = (unsigned long)menu->state | 0x10;` et
  `unsigned long f = menu->state;` font correspondre l'unité (4/4), la contre-épreuve correspond,
  et la source à accesseur échoue (2/4). L'accesseur est un détour propre au build de mars.
  **Essai** (`build/p8-us1/w/gv.cpp`, [50](50-toolchain-search.md) §2.2).
  **Prouvé en phase 14** ([64](64-units-7.md)) : `if (hit_ids[i] == t->id)` (deux u16 lus
  directement) correspond avec les deux builds R3 et échoue avec mars (un seul `extu.w`) :
  `families_p14_reps_r3ide.cpp` 8C0AD554 et la famille `techit166`. Voir aussi P5.11.
  **Phase 23** : `mov.w ; extu.w ; extu.w ; extu.b` (octet bas d'un u16 comparé à 0xFF) vient de
  `(c->corners[i] & 0xFF) != 0xFF` avec le plug-in R3 ; l'accesseur sous mars ne donnait qu'un
  `extu.b` (8C21F9D8 et 8C21FA68, `units/unit_8C21F8E8.cpp`, levés du §9).

### P5.6 Octet non signé promu

```text
8c258b94: mov.b  @(r0,r4),r3      ! f_0138
8c258b98: extu.b r3,r3            ! lecture d'un u8
8c258b9a: extu.b r3,r6            ! conversion en long pour le paramètre
```

- **Source** : `FUN_8c075444(f_0141, f_0138);` avec des paramètres `long`. Vers des paramètres
  `unsigned char`, un seul `extu.b` (contre-épreuve).
- **Piège** : dans l'essai minimal de P2.4 (`ti(p->b)`, déplacement court), un seul `extu.b`
  suffit. Le nombre d'extensions dépend du contexte : on le reproduit, on ne le prédit pas.
- **Preuve** : **prouvé** (`units/TItemObjTecBook.cpp` 8C258B90) ; **contre-épreuve**
  `xfail_u8_param.cpp`.
- **Paramètre étroit** (phase 24) : `item_texture_request(owner->id, 1, type - 39, -1)` avec
  `type` u8 donne `extu.b ; add #-39` (un seul `extu.b`) quand le paramètre est `unsigned char` ;
  déclaré `long` ou `short`, mwshc ajoute un second `extu.b` (`TItemProShieldModel::activate`
  8C2607E0, `units/TItemProShieldModel.cpp`).

### P5.7 Index converti

Un index `int` comparé tel quel mais converti en `short` à l'accès (`b[(short)i]`) donne un
`exts.w` avant le seul accès.

- **Preuve** : **prouvé** (`misc_small.cpp` 8C252B78).

### P5.8 Forme de la borne

mwshc garde la forme de la comparaison écrite. `!(i > 0xB9F)` donne `cmp/gt r0,r5 ; bt` ;
`i <= 0xB9F` donne `cmp/ge r5,r0 ; bf` (opérandes permutés) :

```text
image :  mov.l lit(0xB9F),r0 ; cmp/gt r0,r5 ; bt hors
i<=N  :  mov.l lit(0xB9F),r0 ; cmp/ge r5,r0 ; bf hors
```

- **Variante** : écrire la constante à gauche (`if (999999 < amount)`) ou à droite ne donne pas la
  même allocation de registres (`TItemMoney`). Phase 13 ([57](57-units-6.md)) : `if (0x1555 <=
  f_0234)` donne `cmp/ge r5,r3` avec la borne en r5 et le champ en r3 (8C2465C0, slot 53 de
  `TItemWpnChaoCane`, plug-in R3) ; `f_0234 >= 0x1555`, `!(f_0234 < 0x1555)` et `!(0x1555 >
  f_0234)` permutent r3 et r5. Phase 29 ([118](118-units-22.md)) : `if (0x100 <= switch_id)` (champ
  `unsigned short` qu'on vient d'écrire) donne `mov.l @(r0,r4),r5 ; extu.w r1,r3 ; mov.w r5,@… ; mov.w
  @…,r1 ; extu.w r1,r1 ; extu.w r1,r1 ; cmp/hs r3,r1` (borne en r3) ; `switch_id >= 0x100` charge le
  champ dans r3 et la borne dans r1 (`TOSwitchAttack::init_from_set_params` 8C26431C ; la seconde
  borne de la même fonction, écrite `>= 0x100`, garde l'ordre ordinaire). Phase 15 ([70](70-units-8.md)) : le même choix fixe aussi le registre
  du **pas** chargé avant (`mov.l lit(0xAAA),r3 ; … mov.l lit(0x2000),r5 ; … cmp/ge r5,r3`, slot 53
  de `TItemWpnDevilCane` 8C246DD8, et `-0x31C7 >= f_023C` dans celui de `TItemWpnDorillArm`
  8C247200) ; avec `f_023C >= 0x2000`, 0xAAA et 0x2000 échangent r3 et r5 (build de mars et
  plug-in).
  Phase 37 : `if (0x238E <= spin)`, `if (-0x238E >= spin)`, `if (0xFFFF <= spin)` mais `if (spin <=
  -0xFFFF)` dans les quatre cas d'un même `switch` (`TODragonflyMachine01::update` 8C1C4570, une forme
  par cas : seule la combinaison exacte correspond).
- **Preuve** : **prouvé** (`units/subcommand_handlers_8C054448.cpp`, `units/TItemMoney.cpp`,
  `units/TItemWpnChaoCane.cpp`, `units/TItemWpnDevilCane.cpp`, `units/TItemWpnDorillArm.cpp`) ;
  **contre-épreuve** `xfail_bound_form.cpp`.

### P5.9 Comparaison issue de `sizeof`

`for (short i = 0; i < sizeof(g)/sizeof(g[0]); i++)` compare en **non signé**, car `sizeof` est
non signé (assertion inline `if (*p++) for(;;);`).

- **Copies hors ligne** (phase 14, [64](64-units-7.md)) : la même boucle (0x1000 mots à partir de
  8C004000 ; `for (short i = 0; i < 0x1000u; i++) if (*p++ != 0) for (;;);`) existe en 17 copies
  hors ligne de 32 octets (famille `memchk32`) et développée en tête de
  `chara_making_load_motion_model` (8C1C2FD8). C'est une fonction inline d'en-tête : chaque unité
  qui ne la développe pas en garde une copie. **Prouvé** (`families_p14.cpp`,
  `units/unit_8C1C2FD8.cpp`).
- **Preuve** : **prouvé** (`units/TItemLockCountCtrl.cpp`, `units/text_tags.cpp`).

### P5.10 Constantes négatives

`x - -25.0f` reproduit l'image là où `x + 25.0f` ne le fait pas ([36](36-units-3.md)).

- **Preuve** : **prouvé** (`units/unit_8C103E90.cpp`).

### P5.11 `x |= k` sur un champ `unsigned short` : `extu.w` avec les builds R3

```text
image, R3 :  mov.w @(r0,r14),r0 ; extu.w r0,r0 ; or #64,r0 ; … ; mov.w r3,@(r0,r14)
mars      :  mov.w @(r0,r14),r0 ; or #64,r0 ; … ; mov.w r3,@(r0,r14)
```

- **Source** : `m->menu_flags |= 0x40;` (champ `unsigned short` +0x80 d'un menu). L'écriture
  `m->menu_flags = m->menu_flags | 0x40;` donne le même code. Le build de mars omet l'extension
  (inutile avant un `mov.w`) ; les builds du 12 mai et du 2 juin la gardent, comme l'image.
- **Lien** : c'est la forme à **un** `extu.w` de P5.5 (lecture directe d'un u16 avec R3). Une
  comparaison de deux u16 lus directement (`hit_ids[i] == t->id`) donne, avec R3, `extu.w` deux fois
  sur le même registre puis un sur l'autre (`TTecBarta::on_hit_target` 8C0AD554).
- **Niveau** : `-O4`.
- **Ghidra** : `m->menu_flags = m->menu_flags | 0x40;` dans les deux cas.
- **Preuve** : **prouvé** (`families_p14_reps_r3ide.cpp` 8C1D24D4, 8C1D4278 ; familles `confirm90`,
  `yesno56`) ; **contre-épreuve** `xfail_p14_u16_or_mars.cpp` (même source, `// @compiler mars`).

### P5.12 `!(f & 1) == 1` : `tst ; movt ; cmp/eq #1`

```text
8c133002: mov.l  lit(0x108),r0
8c133004: mov.l  @(r0,r14),r0
8c133006: tst    #1,r0
8c133008: movt   r0                  ! !(f & 1) matérialisé
8c13300a: cmp/eq #1,r0               ! ... comparé à 1
8c13300c: bt     8c13301c
```

- **Source** : `if (!(f_0108 & 1) == 1 || any_player_within_dist_sq(10000.0f) != 1)`
  (`TODoorCave01::v19`, 8C132FFC). La comparaison explicite du booléen à 1 garde le `movt` et le
  `cmp/eq #1`. `!(f & 1) || …` donne seulement `and #1 ; tst` (`TODoorMachine02::v19`, même rôle).
- **Usage** : un `movt` suivi de `cmp/eq #1` sur la même valeur trahit un `== 1` sur un booléen
  (souvent une macro ou une fonction `bool` inline dans le source d'origine).
- **Niveau** : `-O4`, plug-in R3 du 2 juin.
- **Ghidra** : `if ((*(uint *)(this + 0x108) & 1) == 0 || …)` : la comparaison disparaît.
- **Preuve** : **prouvé** (`units/TODoorCave01.cpp` 8C132FFC, `units/TODoorMachine02.cpp`, phase 16,
  [73](73-units-9.md)).

---

### P5.13 Pointé `int *` contre `long *` : les registres changent

```text
8c172ff0: mov.l   @r4,r0             ! image : valeur dans r0, 0x10000 dans r1
8c172ff2: mov.l   lit(0x10000),r1
8c172ff4: add     r5,r0
```

- **Source** : `void angle16_add_wrap(int *angle, long step) { *angle += step; if (*angle >=
  0x10000) *angle -= 0x10000; }` (8C172FF0). Avec `long *angle`, la même source donne la valeur
  dans r1 et la constante dans r0 : registres permutés, instructions identiques.
- **Usage** : quand seuls r0/r1 sont permutés sur un pointé de 32 bits, essayer `int` à la place
  de `long` (les deux font 4 octets chez mwshc, mais l'allocateur ne les traite pas pareil).
- **Niveau** : `-O4`, trois builds.
- **Ghidra** : `int *` dans les deux cas.
- **Preuve** : **prouvé** (`units/gap_8C172FB4.cpp`, phase 20, [91](91-units-13.md)) ; contre-essai
  non versionné (`long *` : `mov.l @r4,r1 ; mov.l lit,r0`).

---

### P5.14 `long ch = *s` : `mov.b ; exts.b rN,rN` puis `extu.b rN,…`

```text
8c0e2720: mov.b  @r0,r1
8c0e2722: exts.b r1,r1      ! dans le même registre
8c0e2724: tst    r1,r1
8c0e272e: extu.b r1,r4      ! c = (unsigned char)ch
```

- **Source** : `long ch = *s; if (!ch) continue; s++; c = (unsigned char)ch;`
  (`window_text_measure` 8C0E268C). `if (!*s) continue; c = (unsigned char)*s++;` garde l'octet brut
  dans un autre registre (`mov.b @r0,r3 ; exts.b r3,r1`) : DIFF de 3 instructions.
- **Preuve** : **prouvé** (`units/window_text.cpp`, plug-in R3, phase 22).

### P5.15 `idx = x; idx *= 4;` : le plug-in garde `mul.l`

- **Symptôme** : `mov #4,rN ; mul.l ; sts macl` pour un indice de page multiplié par 4, là où
  `x * 4` donne `shll2`.
- **Source** : `idx = selector->page; idx *= 4;` en deux instructions, avec le plug-in R3
  (`TWindowSubShortCutList::fill_page` 8C21CF5C).
- **Preuve** : **prouvé** (`units/TWindowSubShortCutList.cpp`, phase 23, [102](102-units-16b.md)).

### P5.16 Égalité entre un paramètre étroit et un champ : l'opérande de gauche est étendu d'abord

```text
8c0de022: extu.w r12,r1           ! owner (paramètre u16) étendu en premier
8c0de024: mov.w  @(r0,r14),r0     ! puis w->owner
8c0de026: extu.w r0,r0
8c0de028: extu.w r0,r0
8c0de02a: cmp/eq r0,r1
```

- **Source** : `owner == w->owner` (paramètre `unsigned short`, champ `unsigned short`). Écrit
  `w->owner == owner`, mwshc lit le champ d'abord et étend le paramètre après : DIFF de 4 mots.
- **Niveau** : `-O4`, plug-in R3 (5 fonctions de `unit_8C0DDF9C`).
- **Preuve** : **prouvé** (`units/unit_8C0DDF9C.cpp` 8C0DDFEC, 8C0DE060, 8C0DE0C8, 8C0DE338,
  8C0DE3E0, phase 24, [105](105-units-17a.md)).

### P5.17 `switch` sur un champ `unsigned long` : `cmp/hi` ; seul `*(long *)&f` donne `cmp/gt`

```text
image : mov.l @(r0,r4),r1 ; mov #8,r0 ; cmp/gt r0,r1 ; bf … ; cmp/pz r1 ; bt table
mwshc : mov.l @(r0,r4),r1 ; mov #8,r0 ; cmp/hi r0,r1 ; …            ! switch (f_0214)
```

- **Source** : `switch (*(long *)&f_0214)` quand l'en-tête partagé type le champ `unsigned long`.
  `switch ((long)f_0214)`, `(int)f_0214` et une locale `long k = f_0214;` gardent `cmp/hi` (le
  transtypage est replié) ; seule la lecture par un pointeur signé change la comparaison de bornes.
- **Lecture** : `cmp/gt` puis `cmp/pz` avant une table de sauts : la valeur est signée dans le source ;
  si l'en-tête dit le contraire, lire le champ par un pointeur `long *` plutôt que retyper l'en-tête.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TItemWpnOriginalName.cpp` 8C24C8EC, phase 37, [134](134-units-30.md)).

## 6. Flottants

### P6.1 FPSCR et `fschg`

Le cœur du jeu ne touche **jamais** au mode du FPU : **0 `fschg`**, donc aucun transfert `fmov`
64 bits, et aucun `double` observé. Tout est en simple précision (`-mw_fp hardware`). Les `fschg`
(681) sont tous dans le code SHC (SDK, Ninja) ; exemple : 8C36B55E, dans le prologue d'une
fonction du SDK.

- **Usage** : un `fschg` ou une paire `fmov drN` signale du code SDK ou de l'assembleur, pas une
  construction C de mwshc.
- **Ghidra** : sans réglage, chaque accès flottant est entouré de `if (in_FPSCR_SZ == '\0')`. Le
  pipeline fixe `FPSCR_SZ = FPSCR_PR = 0` sur les blocs exécutables ([02](02-memory-map.md)).
  Les artefacts `cVar = '\0'` qui restent viennent des `fschg` ([02](02-memory-map.md)) ; le cœur
  n'en contient pas.
- **Correction (phase 10, US5)** : la dernière phrase est fausse pour l'export actuel. 3 123
  fonctions de `build/decomp` gardent `cVarN = '\0'` suivi de doubles branches
  (`if (cVarN == '\0') … CONCAT44(…) else … *(double *)…`), dont des fonctions du cœur **sans
  aucun** `fschg` ni registre `drN`/`xdN` : 8C0BA3BC (`vt8C271724_v06`), 8C102AAC
  (`TRaderMapCore_update_8C102AAC`), 8C117590 (`TFogEditor_draw_polygon`), 8C03C2E4. Dans
  2 967 cas la première lecture de `cVarN` suit un appel (direct ou virtuel) : après un `jsr`,
  Ghidra ne sait plus que `FPSCR.SZ` vaut 0 et dédouble chaque accès flottant. Le code machine
  reste fait de `fmov` 32 bits. **Lecture** : prendre toujours la branche `cVarN == '\0'` ; les
  `CONCAT44(a, b)` y désignent deux flottants simples voisins, pas un `double`.
- **Phase 14 (US1, [62](62-fpscr-render.md))** : corrigé dans le pipeline. Le modèle d'appel
  `__mw_fpscr` (le `__stdcall` de Ghidra plus `FPSCR_SZ`, `FPSCR_PR`, `FPSCR_FR` en
  `<unaffected>`) est posé par `tools/ghidra/ApplyFpscrConvention.java` sur 19 639 fonctions.
  Condition vérifiée par `tools/ghidra/fpscr_safety.py` : 138 fonctions écrivent le mode, 129 le
  rendent sur tous les chemins ; 9 exceptions et 11 appelants gardent le modèle par défaut
  (bibliothèque `double` de SHC, voir [P6.11](#p611-shc--mode-du-fpu-changé-puis-rendu) ;
  `longjmp` ; gestionnaires d'interruption). Fonctions à doubles branches : 3 094 → 608 (÷ 5,1) ;
  tests `cVarN == '\0'` : 33 484 → 3 866. 8C0BA3BC devient six `njPrint(loc, fmt)`.
  **Reste** : les appels **indirects** (méthodes virtuelles, pointeurs de fonction) gardent le
  modèle par défaut ; les 608 fonctions restantes en contiennent toutes (8C03C2E4, 8C117590).
  **Lecture** : inchangée pour elles.
- **Phase 15 (US3, [69](69-proof-feedback-3.md) §2)** : appels indirects corrigés.
  `tools/ghidra/ApplyIndirectFpscr.java` pose à chaque `CALLIND` que garde le décompilateur une
  surcharge de prototype (`HighFunctionDBUtil.writeOverride`) `undefined4 f(...)` de modèle
  `__mw_fpscr` : 3 239 sites dans 1 707 fonctions. Fonctions à doubles branches : 608 → **20**
  (6 du cœur, 14 du SDK) ; tests `cVarN == '\0'` : 3 866 → 303 ; aucune régression d'argument
  flottant (0 fonction nouvelle avec `in_frN`, 290 en moins ; les 89 `njSqrt` gardent leur
  argument). 8C03C2E4 devient une ligne : `*(float *)(param_1 + 4) = (*(float *)(param_2 + 0x40) +
  1.0) - fStack_14;`. **Piège** : chez mwshc, tout appel direct est un `jsr @r0` (P2.7, P4.13) que
  le décompilateur résout lui-même (62 101 sites) ; 1 878 n'ont même pas de référence dans Ghidra.
  Une surcharge non verrouillée posée sur l'un d'eux remplace le prototype verrouillé de l'appelée
  (arguments et retour perdus, premier essai). Seuls les `CALLIND` restants après décompilation
  sont donc surchargés. **Limite** : le retour de la surcharge est verrouillé (`undefined4` en r0) ;
  une méthode virtuelle qui rend un `float` montre `extraout_fr0` (2 cas, 8C0BE3D4).
  **Preuve** : **observé** (exports avant/après de la copie `build/ghidra-p15-3`, mesurés par
  `fpscr_render.py`).
- **Phase 16 (US4, [75](75-open-points.md) §6)** : 20 → **4** fonctions doublées (303 → 98 tests),
  0 nouvelle. Trois causes levées dans `ApplyIndirectFpscr.java` : appels terminaux
  `mov.l lit(f),r0 ; jmp @r0` restés en `COMPUTED_JUMP` (61 sauts passés en `CALL_RETURN` ; le
  décompilateur affichait le corps de `f` dans le talon, P2.7 : les trois `render_shadows`) ;
  `CALLIND` d'un `jmp @rN` du corps (appel virtuel terminal), qui n'est pas un `jsr` ; sites de la
  bibliothèque Ninja (8C387000..8C3D1400), qui ne peut pas atteindre le serveur de fibres VMU
  (13 fonctions : `njCnkEasyPlist`, `njDrawLine3D`…). Restent : 8C048F80 (1 test, code de
  `_tail` 8C04A718 affiché en ligne), 8C06C5D8 (cas de `switch` hors de tout corps de fonction,
  8C06CF8A), 8C06E1EC (toutes les surcharges posées, cause non trouvée), 8C35D804 (CRI ADX,
  SDK exclu à dessein). **Observé** (exports complets de `build/ghidra-p16-4`).
- **Preuve** : **observé** (mesure de ce guide sur les corps de fonctions de `functions.csv`) ;
  correction **observée** (désassemblage des quatre fonctions citées : 0 `fschg`, 0 `drN`/`xdN` ;
  décompte sur `build/decomp`) ; phase 14 **observée** (`fpscr_safety.py` sur l'image, export
  avant/après mesuré par `tools/ghidra/fpscr_render.py`).

### P6.2 Constantes flottantes

| Valeur | Séquence |
|---|---|
| 0.0 | `fldi0 frN` |
| 1.0 | `fldi1 frN` |
| autre | `mova lit,r0 ; fmov @r0,frN` (le pool est lu par `mova`, pas par `mov.l`) |

```text
8c1297a2: mova   0x8c1297b4,r0
8c1297a4: fmov   @r0,fr1          ! lit(0x43C80000) = 400.0f
8c1297a6: fcmp/gt fr0,fr1
8c1297a8: movt   r0               ! return dist < 400.0f
```

- **Piège** : un littéral non rond doit être écrit à l'identique : 8C24B95C vaut 0.040000010,
  il faut `0.04000001f` (`SunShade`, `Umbrella`). Phase 15 : 0x3F666667 (un ulp au-dessus de
  `0.9f`, 0x3F666666) s'écrit `0.90000004f` (8C25AD74, `TItemWpnYasuShotGun`) ; 0x3EEEEEEF s'écrit
  `0.46666667f` (`TItemWpnYasumuraShiki2`). `tools/match_siblings.py` (`float_literal`) donne
  l'écriture la plus courte qui redonne les bits.
- **Preuve** : **prouvé** (`floats.cpp` 8C129790, `units/TItemWpnSunShade.cpp`,
  `units/TItemWpnYasuShotGun.cpp`).

### P6.3 Champs flottants : pas de déplacement

Le SH-4 n'a pas de `fmov @(disp,Rn)` : un champ flottant se lit par un pointeur calculé.

```text
8c1040ac: mov    r4,r1
8c1040ae: add    #40,r1           ! &this->level (+0x28)
8c1040b2: fmov   @r1,fr2
…
8c1040ba: fmov   fr2,@r1
```

- **Ghidra** : `pfVar1 = &this->f_0028; *pfVar1 = *pfVar1 - 0.1;`.
- **Preuve** : **prouvé** (`units/vt8C274C6C.cpp` 8C1040AC).

### P6.4 Conversions

| Conversion | Séquence |
|---|---|
| `int` → `float` | `lds rN,fpul ; float fpul,frM` (8C259FA0) |
| `float` → `int` | `ftrc frN,fpul ; sts fpul,rM` (8C1040DC) |

```text
8c1040d8: fmul   fr0,fr1          ! level * 255.0f
8c1040dc: ftrc   fr1,fpul
8c1040de: sts    fpul,r3
8c1040e0: shll16 r3               ! << 24
8c1040e2: shll8  r3
```

Source : `((long)(level * 255.0f) << 24) | 0x101080`.

- **Non signé → flottant** (phase 10) : `float w = text_get_max_line_width(s);` (rendu
  `unsigned long`) donne `lds r0,fpul ; fldi0 fr0 ; float fpul,fr2 ; fcmp/gt fr2,fr0 ; bf ;
  fadd lit(4294967296.0)` (8C2571AE).
- **Moment de la conversion** (phase 13, [57](57-units-6.md)) : `float a = regs[r++]; float b =
  regs[r++]; float c = regs[r]; g = a + b / c;` reproduit `lds r1,fpul ; float fpul,fr1 ; lds
  r3,fpul ; float fpul,fr2 ; lds r0,fpul ; float fpul,fr0 ; fdiv ; fadd` (8C1709C2, scores de
  quête) ; les mêmes valeurs gardées en `long` et converties dans l'expression (`(float)a +
  (float)b / (float)c`, ou l'ordre inverse) déplacent les conversions entre les lectures (DIFF, les
  trois builds). Une conversion écrite à la déclaration est donc placée à la déclaration.
- **Preuve** : **prouvé** (`floats.cpp` 8C259F94, `units/vt8C274C6C.cpp` 8C1040AC ;
  `units/TWindowArea.cpp` 8C257150 pour la conversion non signée ; `families_p13_reps.cpp`
  8C1709A8 et la famille `qopscore48` pour le moment de la conversion).

### P6.5 Comparaisons flottantes

Le SH-4 n'a que `fcmp/gt` et `fcmp/eq`. `a >= b` s'écrit `!(b > a)` : `fcmp/gt fa,fb ; bt`
(saut si b > a).

```text
8c259fa0: lds    r1,fpul
8c259fa2: float  fpul,fr1         ! (float)frame
8c259fa4: fcmp/gt fr1,fr0         ! 30.0 > frame ?
8c259fa6: bt     0x8c259fae       ! oui : pas de destruction
```

Source : `if ((float)frame >= 30.0f) m_flags |= 1;`. De même `level <= 0.0f` devient
`fcmp/gt fr0,fr1 ; bt` (8C1040BE).

- **Ordre des blocs** (phase 15, [70](70-units-8.md)) : `if (d <= 2500.0f) A; else B;` donne
  `fcmp/gt fr1,fr0 ; bt B`, le bloc A d'abord (8C25BD9C, `TMemberCheck`) ; `if (d > 2500.0f) B; else
  A;` donne `bf A` et les blocs permutés. On écrit la comparaison qui garde le bloc du
  « tomber » de l'image en premier.
- **Preuve** : **prouvé** (`floats.cpp`, `units/vt8C274C6C.cpp`, `units/TMemberCheck.cpp`).

### P6.6 Copies : `mov.l` ou `fmov.s`

- Une **affectation de structure** de trois `float` (`Vec3 a = b`) donne trois paires `mov.l`,
  sans FPU ; `a.x = b.x` champ par champ donne des `fmov`. Un bloc `mov.l` entre deux champs
  flottants signale donc une affectation de structure ([24](24-matching.md)).
- À l'inverse, des mots **entiers** sont parfois copiés par `fmov.s` : `TWindowBase+0x34`
  (`window_flags`), des positions, des pointeurs de modèle ([26](26-field-roles.md),
  [33](33-field-roles-2.md)). Un `fmov.s` ne prouve donc pas un `float`.
- **Constante non flottante** (phase 16, [75](75-open-points.md) §3) : un champ qui reçoit une
  constante dont l'exposant vaut 0 (petit entier, dénormal : `1`, `2`) ou 0xFF avec une
  mantisse (NaN : `0xFFFFFFC4`, `0xFFFFFFFF`) est un entier, si les `fmov.s` sont au plus la
  moitié de ses accès. `TWindowDD` +0x8C (3 constantes NaN, 2 `fmov.s` sur 53 accès), +0x68,
  +0x6C, +0x90 ; +0x70 est un pointeur. Contre-exemple : `TItemMagSub` +0x80 reçoit `-1` entier
  dans le constructeur, mais 4 accès sur 5 sont des `fmov.s` avec `fldi1 ; fadd` (8C1F2686) :
  un `float` avec une valeur sentinelle. Règle de `class_layouts.type_field()`. **Observé**
  (mesure de `class_layouts.py` : 5 champs changent de type, tous de `TWindowDD`).
- **Preuve** : affectation de structure **prouvée** (`floats.cpp`, [24](24-matching.md)) ; copies
  par `fmov.s` **observées**.

### P6.7 Registres flottants sauvegardés

fr12 à fr15 sont conservés. mwshc les sauvegarde **avant** les registres entiers et y garde
volontiers un paramètre flottant (`fmov fr15,@-r15 ; mov.l r14,@-r15 ; fmov fr4,fr15`,
8C1C666C).

- **Preuve** : **prouvé** (`units/TItemEffLavis.cpp` 8C1C666C).

### P6.8 Instructions spéciales

`fsca` (6 occurrences, dans 8C0C3A68 et 8C0C3B78) et `fsrra` (1, dans 8C0C4688) apparaissent dans
quelques fonctions du cœur ; `ftrv` et `fipr` n'y apparaissent pas (ils sont fréquents dans le SDK).

Phase 13 ([61](61-kochise-docs.md) §4) : mwshc 2.4 a des intrinsèques `__fsca` et `__fsrra`
(`SH4_mwerks.h` du Katana R10.1 : `#define fsca(rad,sinv,cosv) __fsca(rad,sinv,cosv)`,
`#define fsrra(v) __fsrra(v)` ; manuel « Targeting Dreamcast », tableau 13.2). Essai, `-O4` :

```c
float g_s, g_c;
void t_fsca(long a) { __fsca(a, &g_s, &g_c); }   /* lds r4,fpul ; fsca fpul,dr0 (F0FD) ;
                                                    fmov.s fr0,@r1 ; rts ; fmov.s fr1,@r0 */
float t_fsrra(float v) { return __fsrra(v); }     /* fsrra fr4 (F47D) ; rts ; fmov fr4,fr0 */
```

Déclarer soi-même `void fsca(long, float *, float *)` donne un appel externe (`jmp @r0`) :
l'intrinsèque n'existe que sous le nom `__fsca`. La forme de l'image est la même
(8C0C3A7C : `lds r0,fpul ; … ; fsca fpul,dr0 ; fmov.s fr0,@r6`), ce qui désigne l'intrinsèque
plutôt que de l'assembleur inline. `sh-elf-objdump` ne décode pas `fsca` (`.word 0xf0fd`).

- **Preuve** : **prouvé** (phase 69, `units/unit_8C0C3A68.cpp`) : `angles_to_quaternion` 8C0C3A68
  et `angles_to_quaternion_zxy` 8C0C3B78 (`__fsca(ang[i] >> 1, &s, &c)`, trois fois) et
  `quaternion_blend` 8C0C4688 (`n = __fsrra(somme des carrés)`) se recompilent à l'octet avec
  `r3ide`. `motion_key_interp_quaternion` 8C0C3F78 normalise au contraire par
  `1.0f / sqrtf(…)` (appel de `sqrtf` 8C12B388).

### P6.9 Conversion `unsigned long` → `float`

`float` convertit un entier signé. Pour un `unsigned long`, mwshc ajoute 2^32 quand le résultat
est négatif :

```text
8c1e77c0: mov.l  @(36,r4),r1      ! s->counter
8c1e77c2: fldi0  fr0
8c1e77c4: mov    r1,r0
8c1e77c6: add    #1,r0            ! counter++ (rangé dans le délai du bf.s)
8c1e77c8: lds    r1,fpul
8c1e77ca: float  fpul,fr1
8c1e77cc: fcmp/gt fr1,fr0         ! 0.0 > x ?
8c1e77ce: bf.s   0x8c1e77d8
8c1e77d0: mov.l  r0,@(36,r4)
8c1e77d2: mova   lit(4294967296.0f = 0x4F800000),r0
8c1e77d4: fmov   @r0,fr0
8c1e77d6: fadd   fr0,fr1
8c1e77d8: mova   lit(4.5f),r0     ! puis 4.5 < x
```

- **Source** : `if (4.5f < (float)s->counter++) s->state = 7;` avec `unsigned long counter`.
- **Variante** : avec `long counter`, il n'y a ni `fldi0`, ni test, ni `0x4F800000` : la fonction
  passe de 48 à 32 octets.
- **Niveau** : même code à `-O2` et à `-O4`.
- **Ghidra** : `fVar = (float)(int)x; if (fVar < 0.0) fVar = fVar + 4.2949673e+09;`. Ce motif
  signale un champ **non signé** (compteurs d'images des écrans frontaux : 8C1E77C0, 8C1E77F0,
  8C1E7918, 8C26746C, 8C267594).
- **Preuve** : **prouvé** (`units/vt8C283468.cpp` 8C1E77C0, 8C1E77F0, 8C1E7918, `-O4` ; phase 11
  US4). **Contre-épreuve** `xfail_p11_u2f_signed.cpp` : le seul compteur +0x24 déclaré `long`
  (32 octets au lieu de 48, ni `fldi0` ni `0x4F800000`). L'égalité `-O2`/`-O4` reste un essai.

### P6.10 Bits d'un `float` relus comme entier (et l'inverse) : passage par la pile

```text
8c0c56e4: add    #-4,r15          ! u32 -> float
8c0c56e6: mov.l  r4,@r15
8c0c56e8: mov    #0,r0
8c0c56ea: fmov   @(r0,r15),fr0
8c0c56ec: rts
8c0c56ee: add    #4,r15
8c0c56f0: add    #-4,r15          ! float -> u32
8c0c56f2: mov    #0,r2
8c0c56f4: add    r15,r2
8c0c56f6: fmov   fr4,@r2
8c0c56f8: mov.l  @r15,r0
8c0c56fa: rts
8c0c56fc: add    #4,r15
```

- **Source** : une `union { unsigned long u; float f; }` locale. `x.u = u; return x.f;` donne la
  première fonction ; `x.f = f; return x.u;` la seconde.
- **Piège** : pour float → entier, la conversion par pointeur `*(unsigned long *)&f` donne
  `mov #0,r0 ; fmov fr4,@(r0,r15)` (sans `add r15,r2`) ; seule l'`union` reproduit l'image. Pour
  entier → float, `union` et `*(float *)&u` donnent le même code.
- **Niveau** : même code à `-O2` et à `-O4`.
- **Ghidra** : `return CONCAT44(param_1,in_fr1);` et `return param_1;` (le passage par la pile
  disparaît).
- **Preuve** : **essai** (phase 13, lecteur M) : la source ci-dessus, compilée par
  `tools/mwshc.sh` (`-O2` et `-O4`), donne les deux séquences à l'octet ; fonctions
  `u32_bits_to_float` / `float_bits_to_u32` (8C0C56E4 / 8C0C56F0, 22 appels depuis
  `chara_proportion_blend_vertices` et `tails_tail_wave_vertices`).

### P6.11 SHC : mode du FPU changé, puis rendu

Le code SHC (SDK, Ninja, bibliothèque C) change le mode du FPU de quatre façons. Toutes rendent
le mode à l'appelant, sauf la bibliothèque `double` (dernier cas).

```text
8c41116c: fsts   fpul,fr0
8c411170: nop
8c411172: fschg                   ! SZ = 1 : fmov 64 bits
8c411174: fmov   fr0,@-r5         ! 8 octets (dr0) puisque SZ = 1
…
8c411194: rts
8c411196: fschg                   ! SZ = 0 rendu dans le délai du rts
```

| Forme | Séquence | Exemple |
|---|---|---|
| paire `fschg` (copies 64 bits) | `fschg … fschg`, le second souvent dans le délai du `rts` | `DCTAFZ_SparseDc` 8C41114C, `njRotate` 8C38A84C (5 paires) |
| paire `frchg` (banque XF) | `frchg … frchg` autour de `fmov`/`ftrv` | `njCnkSimpleTextureBumpClip` 8C3B07E4 |
| copie masquée | `sts fpscr,rN ; and lit(0xFFE7FFFF),rN ; lds rN,fpscr` (SZ = PR = 0) ou `lit(0xFFF7FFFF)` (PR = 0) avant un appel ; `or lit(0x80000)` (PR = 1) pour calculer en `double` | `_xtostr` 8C12FFD2 (0xFFE7FFFF), `_fmtout` 8C12DE4E (0xFFF7FFFF) |
| sauvegarde sur la pile (interruptions) | `sts.l fpscr,@-r15 ; mov #4,r0 ; shll16 r0 ; lds r0,fpscr` … `lds.l @r15+,fpscr` puis `rte` | `syIntMasterISR` 8C379870 |
| **non rendu** : `double` de la bibliothèque C | `sts fpscr,r3 ; or lit(0x80000),r3 ; lds r3,fpscr` puis `rts` avec PR = 1 ; l'appelant remet PR à 0 (copie masquée) | `_log10` 8C12F050, 8C12F09A, 8C12F218 |

- **Idiome** : du code SHC compilé pour le FPU en simple précision par défaut, avec des
  fonctions `double` de la bibliothèque qui rendent leur résultat en `dr0` sans rétablir PR ;
  l'appelant SHC le rétablit. Le cœur mwshc n'en contient aucune (P6.1).
- **Ghidra** : avec `__mw_fpscr` (phase 14, [62](62-fpscr-render.md)), ces exceptions et leurs
  appelants directs gardent le modèle par défaut ; leurs corps gardent des doubles branches.
- **Preuve** : **observé, non prouvé** : `tools/ghidra/fpscr_safety.py` (interprétation abstraite
  de chaque chemin ; `symbols/fpscr-safety.csv`, 129 `restores`, 9 `exception`, 11 `caller`) ;
  désassemblage des adresses citées.

### P6.12 Constante convertie en entier à l'exécution : `ftrc` d'un littéral `254.0`

```text
8c22b844: mova   lit(254.0),r0
8c22b846: fmov   @r0,fr0
8c22b84c: ftrc   fr0,fpul         ! conversion d'une constante, faite à l'exécution
8c22b850: sts    fpul,r1
8c22b852: mov.b  r1,@(r0,r4)      ! octet alpha +0x33
```

- **Source** : un facteur passé par une **variable locale** : `float al = 1.0f; set_color(v, v,
  v, al);` (inline `color[3] = al * 254.0f`). mwshc replie le produit en `254.0` mais garde la
  conversion `float` → entier. Avec le littéral `1.0f` en argument de l'inline, ou
  `color[3] = 254.0f` direct, tout est replié (`mov.l lit(0xFE)`).
- **Niveau** : `-O4`, les trois builds.
- **Ghidra** : `this->color[3] = (uchar)(int)254.0` ou un `0xFE` selon la version de l'export.
- **Preuve** : **prouvé** (`units/TWindowEff.cpp` 8C22B7FC, ancien blocage de [73](73-units-9.md)) ;
  essai minimal (phase 17, [78](78-units-10.md)) : `float a = 1.0f; p->uc = a * 254.0f;` donne
  `mova ; fmov ; ftrc`, les formes à littéral donnent `0xFE`.

---

### P6.13 Flottant converti en octet : `(unsigned char)(long)f` garde l'`extu.b`

- **Symptôme** : `ftrc frN,fpul ; sts fpul,r0 ; extu.b r0,rM` (octet tiré d'un flottant).
- **Source** : `unsigned long a = (unsigned char)(long)(x * 255.0f);`. Le cast direct
  `(unsigned char)(x * 255.0f)` donne `ftrc ; sts fpul,rM` **sans** `extu.b` (le résultat n'est pas
  réduit à un octet) ; il faut passer par un entier.
- **Preuve** : **prouvé** (`units/visual_config_code.cpp`, `visual_config_make_color_code`
  8C09AE9C, phase 19, [87](87-units-12.md)).

### P6.14 Flottant rendu par un appel : le ranger dans une locale avant la division

- **Symptôme** : après `jsr njDistanceP2P`, l'image divise fr0 sans garder `this` dans un registre
  sauvegardé de plus (constructeur de `TCameraPan` 8C0A4970).
- **Source** : `float s = njDistanceP2P(&target, &camera_ctrl->look); speed = s / d;`. Écrit dans
  l'expression (`speed = njDistanceP2P(…) / d;`), mwshc garde une adresse de plus : DIFF.
- **Preuve** : **prouvé** (`units/TCameraPan.cpp`, plug-in R3, phase 23, [101](101-units-16a.md)).
- **Valeur rendue que Ghidra ignore** (phase 24) : après `jsr vec3_normalize_safe`, l'image
  utilise fr0 sans le recharger : la fonction rend la longueur. `len = vec3_normalize_safe(&dir);
  s = (d + len) / len;` correspond (`TWindowPartModel::draw` 8C17C138, `units/TWindowPartModel.cpp`).

### P6.15 Expression flottante rendue par une fonction inline : autre coloriage des registres FR

```text
image : float fpul,fr6 ; fsub fr5,fr6 ; fmul fr2,fr6 ; … ; fcmp/gt fr6,fr13   ! a = ouverture, t = fr4
mwshc : float fpul,fr4 ; fsub fr5,fr4 ; fmul fr2,fr4 ; … ; fcmp/gt fr4,fr13   ! écrite dans draw()
```

- **Source** : `float appear(DrawContext *c) { return ((float)c->time - (x / c->f_0018 + y / 21.0f) *
  7.5f) * 17.0f; }` (membre inline) puis `float a = appear(c);`. La même expression écrite dans le
  corps, en plusieurs instructions, avec `a` déclarée ailleurs ou une copie `b = a`, donne `a` en fr4 et
  la cible voisine en fr5 (16 octets). Avec `{ float r = …; return r; }` dans l'inline : DIFF aussi.
- **Lecture** : quand deux temporaires flottants de vies chevauchantes sont permutés et que l'ordre des
  déclarations n'y change rien, essayer une fonction inline qui rend l'expression d'une des deux.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TWindowPartGauge.cpp` 8C0F7794, phase 37, [134](134-units-30.md)) ;
  la même expression écrite dans le corps correspond dans `TWindowPartTexture::draw` 8C0E1994, où `a`
  vit jusqu'au bout (fr12).

## 7. Contrôle

### P7.1 `switch` dense : table de sauts

```text
8c258c88: mov.b  @(r0,r14),r0     ! switch (f_0138), u8
8c258c8a: extu.b r0,r0
8c258c8c: extu.b r0,r1            ! double extu.b (P5.6)
8c258c8e: mov    #7,r0
8c258c90: cmp/hi r0,r1            ! > 7 : défaut
8c258c92: bt     0x8c258d78
8c258c94: cmp/pz r1               ! < 0 : défaut (redondant)
8c258c96: bf     0x8c258d78
8c258c98: shll2  r1
8c258c9a: mova   0x8c258ca4,r0
8c258c9c: mov.l  @(r0,r1),r0
8c258c9e: jmp    @r0
8c258ca0: nop
8c258ca4: .long  0x8c258cc4, 0x8c258cd2, …   ! table d'adresses absolues, dans le code
```

- **Source** : `switch (f_0138) { case 0: … case 7: … }` avec 8 cas denses.
- **Variantes** : sur un `unsigned char`, il faut parfois ajouter le `case` vide manquant pour que
  la table corresponde (`vt8C27DC3C`). Un `case 0: break;` explicite en tête fixe la borne basse
  (`TObjEnvSound::run_task`, 8C101044) ; un `case 5:` vide collé au `default:` fixe la taille de la
  table (`get_bios_language`, 8C04C694, phase 11). La table contient des **adresses absolues** (relocations
  relatives à la fonction, vérifiées par `mw_compare.py`), jamais des déplacements pour `braf`.
- **Ghidra** : `switch(this->item_data1_2) { case '\0': … }`.
- **Piège d'outil** (phase 15, [69](69-proof-feedback-3.md) §3) : le flot de registres
  d'`infer_signatures.py` (`tools/signatures/flow.py`) prend ce `jmp @r0` pour un saut terminal
  indirect (drapeau `jmp-indirect`) et ne suit pas les cas. Les paramètres lus seulement dans les
  cas lui échappent (8C1E82AC : `mov.w @(r0,r4)`, table de 5 cas qui appellent chacun une
  fonction). Une fonction marquée `jmp-indirect` n'a donc pas d'arité sûre.
  **Phase 16** ([75](75-open-points.md) §5) : `tools/ghidra/this_only.py` reconnaît la forme
  `mova T,r0 ; mov.l @(r0,rN),r0 ; jmp @r0`, lit la table (adresses absolues dans la fonction,
  jusqu'au premier cas) et refait le flot avec les cas comme successeurs (526 fonctions, puis
  leurs appelants jusqu'au point fixe). Un `jmp @rN` qui ne suit pas cette forme est un appel
  terminal indirect (P2.7), pas un `switch`.
  **Phase 23** ([103](103-signatures-6.md) §3) : `flow.py` fait de même (`mova` au plus 6
  instructions avant le `jmp`, mots de la table qui sont des adresses de la fonction). 458
  fonctions ; leurs cas révèlent des paramètres, des appels et des sites d'appel jusque-là
  invisibles. Le registre de saut (r0) vaut l'adresse du cas : c'est un déchet pour un cas qui
  sort sans écrire r0. Avant, ce faux saut terminal donnait un chemin « r0 indéterminé » qui
  passait pour `void` : 215 verdicts de familles de slots (`render`) reposaient dessus.
- **Preuve** : **prouvé** (`units/TItemObjStatusUp.cpp` 8C258C80, `units/TWindowSubQuestBoard.cpp`,
  `units/vt8C27DC3C.cpp`, `units/TObjEnvSound.cpp` 8C101044, `units/str_TextJapanese.cpp` 8C04C694).

### P7.2 `switch` creux ou court : suite de comparaisons

```text
8c18aeec: mov.l  @r0,r0           ! switch (dat_8C4794F0)
8c18aeee: cmp/eq #1,r0
8c18aef0: bt     0x8c18aefe
8c18aef2: cmp/eq #2,r0
8c18aef4: bt     0x8c18af12
8c18aef6: cmp/eq #3,r0
8c18aef8: bt     0x8c18af28
8c18aefa: bra    0x8c18af2e       ! défaut
```

- **Source** : `switch (dat_8C4794F0) { case 1: … case 2: … case 3: … }`. Trois cas consécutifs
  ne suffisent pas pour une table ; le seuil exact n'est pas mesuré.
- **Un seul cas** : `bt` puis `bra` (`expand_tag`, [36](36-units-3.md)).
- **Preuve** : **prouvé** (`units/TItemWpnStingTip.cpp` 8C18AEE4).

### P7.3 `if` imbriqués et successifs

- `if (k != 2) { if (d != 3) A; else if (k == 0) B; else C; } else D;` place le cas `k == 2` en
  dernier ; `if (k == 2) D; else if …` le place en premier (`TItemObjHpRecover`, `TpRecover`).
- `if (v == 0) {…} if (v == 1) {…}` (v gardé en r14) diffère de `else if` (`TWindowSubGameEnd`).
- Un test mort `if (r) return r; return r;` est conservé (`vt8C282828`).
- **Preuve** : **prouvé** (`units/TItemObjHpRecover.cpp`, `units/TWindowSubGameEnd.cpp`,
  `units/vt8C282828.cpp`).

### P7.4 Boucles : rotation et faux débuts

mwshc compile `while (cond) corps;` et `for` en : `bra test`, corps, `test: … bt corps`.

```text
8c03347c: bra    0x8c033490       ! entrée : saut vers le test
8c03347e: nop
8c033480: mov.w  @(4,r4),r0       ! corps
…
8c03348e: mov.l  @(16,r4),r4      ! p = p->m_up
8c033490: tst    r4,r4            ! test
8c033492: bf     0x8c033480
8c033494: rts
8c033496: mov    #1,r0
```

Source : `for (TObject *p = this; p != 0; p = p->m_up) if (p->m_flags & 1) return 0; return 1;`.

- **Ghidra** : la fonction devient un thunk de 4 octets vers une « fonction » qui commence au test
  (huit faux débuts : 8C033490, 8C03F1C8, 8C0C310A…). `ApplyBounds` les supprime sans
  auto-analyse ([19](19-open-points.md) §3.3). Un début ≡ 2 mod 4 dans le cœur est un indice
  (8C0C310A).
- **Variante** : la boucle de `vt8C274C6C::run_task` (8C1040E4) a la même forme ; une boucle
  vide `for (; n >= 1; n--) ;` aussi (8C21FBBA).
- **Borne écrite `!=`** (phase 13, [57](57-units-6.md)) : `for (long i = 0; i != 2; i++)
  t->count++;` donne `bra test ; mov #0,r0 … test: cmp/eq #2,r0 ; bf corps` (8C24C0E6, slot 49 de
  `TItemWpnTwinGun`) ; `cmp/eq #N` en test de boucle signale une borne `!=` (avec `< N`, mwshc
  écrit `cmp/ge` ou `cmp/gt`). De même `for (i = 0; i != 10; i++)` dans 8C25B3E2.
- **Preuve** : **prouvé** (`tobject.cpp` 8C03347C, `units/vt8C274C6C.cpp`,
  `units/subcommand_handlers_8C21FB94.cpp` ; `units/TItemWpnTwinGun.cpp`, `units/TItemWpnMaserBeam.cpp`
  pour `!=`).

### P7.5 Copie de structure : boucle `dt`

Une affectation de structure de 0x3C ou 0x80 octets produit une boucle `dt` qui copie deux mots
par tour, puis le reste :

```text
8c21fbd8: mov    #7,r1            ! 7 tours de 8 octets + 1 mot = 0x3C
8c21fbde: mov.l  @r14+,r0
8c21fbe0: dt     r1
8c21fbe2: mov.l  r0,@r3
8c21fbe4: mov.l  @r14+,r0
8c21fbe6: mov.l  r0,@(4,r3)
8c21fbe8: bf.s   0x8c21fbde
8c21fbea: add    #8,r3
8c21fbec: mov.l  @r14+,r0
8c21fbee: mov.l  r0,@r3
```

- **Source** : `symbol_chat_state.last = *sc;`.
- **Preuve** : **prouvé** (`units/subcommand_handlers_8C21FB94.cpp`, `units/subcommand_handlers_8C1DCF64.cpp`).

### P7.6 Repliement d'adresse : `if (o && tableau)`

mwshc replie le test d'une adresse globale (toujours non nulle) : `if (o && tableau)` ne teste
que `o`. L'image teste le registre (`mov.l lit(8C43B880),r5 ; tst r5,r5 ; bt`, 8C03B394). Seule
l'affectation dans la condition le reproduit :

```cpp
char *src;
if (o && (src = rel_code_8C43B880) != 0) { … }
```

- **Preuve** : **prouvé** (`units/vt8C26CEF4_8C03B368.cpp`) ; **contre-épreuve**
  `xfail_address_fold.cpp`.

### P7.7 Queues de fonction et sorties

- **Épilogue partagé** : avec un cadre, toutes les sorties rejoignent un épilogue unique par `bra`
  (P1.3).
- **Retours de fonction inline fusionnés** : dans 6x90 (`-O2`), les deux `return 0` de
  `find_player` inliné deviennent `bra suite ; mov #0,r3` (8C02BBD0, 8C02BBDA).
- **Pas de fusion entre fonctions** : deux fonctions identiques restent deux copies (familles de
  P1.4, destructeurs ; `_abort` existe deux fois dans le runtime, 8C18E8E4 et 8C18ECB8).
- **Bloc placé après le `rts` : `goto`** (phase 11) : dans `TObjTailsTailsMove::update`
  (8C26B0C4, feuille), le test final saute **en avant** (`bf suite`) par-dessus un `rts ; nop`,
  et les stockages suivent. Seule la forme `if (… && (b = …)) { if ((n = *b) != 0) goto set; }
  return; set: node = n; state = 1;` le reproduit. Les formes structurées (`if` imbriqués, retour
  anticipé, `else return`, `if (n) {…; return;} return;`, `goto` vers une étiquette finale vide)
  placent les stockages avant le `rts`.
- **Preuve** : **prouvé** (`player_o2.cpp`, `item_count.cpp`) pour les deux premiers points ;
  `units/TObjTailsTailsMove.cpp` 8C26B0C4 pour le `goto` ; le reste **observé**.

### P7.8 `switch` sur un `int` signé que Ghidra croit flottant

```text
8c0724e2: mov.l  @r12,r1          ! étape (int) du sous-automate
8c0724e4: mov    #5,r0
8c0724e6: cmp/gt r0,r1            ! > 5 : défaut (signé)
8c0724e8: bf     0x8c0724ee
8c0724ea: bra    0x8c072a24
8c0724ee: cmp/pz r1               ! < 0 : défaut
8c0724f0: bt     0x8c0724f6
8c0724f2: bra    0x8c072a24
8c0724f6: shll2  r1
8c0724f8: mova   0x8c072514,r0
8c0724fa: mov.l  @(r0,r1),r0
8c0724fc: jmp    @r0              ! table d'adresses absolues (P7.1)
```

- **Source** : `switch (step) { case 0: … case 5: … }` sur un `int` signé ; même table que P7.1,
  mais bornée par `cmp/gt` et `cmp/pz` (signé) au lieu de `cmp/hi` (P5.1).
- **Ghidra** : quand le paramètre est mal typé (ici `TObjMotion *` au lieu de `TBoss1Dragon *`),
  le décalage tombe sur un champ `f32` et Ghidra écrit `switch(*pfVar4) { case 0.0: …
  case 1.4013e-45: … case 2.8026e-45: … }`. Ces « flottants » sont les entiers 1, 2, 3… lus
  comme dénormaux (1 = 1.4013e-45, 2 = 2.8026e-45, 3 = 4.2039e-45, 4 = 5.60519e-45,
  5 = 7.00649e-45). Il n'y a aucune instruction flottante : lire `case N`.
- **Variantes** : le même artefact touche les comparaisons (`*pfVar11 != 1.4013e-45` dans
  8C06EB3C) et les affectations (`link_frame_to = 1.4013e-45` dans 8C0C2AC0 : l'entier 1).
- **Piège de nommage (phase 17)** : le champ lu ainsi peut porter un nom faux venu d'une autre
  fonction mal typée. `TObjBoss2Tunnel_run_task` (8C14BFE8) fait `switch (+0x28)` sur les
  états 0..4 ; le champ s'appelait `profile_end_distance` parce que les fonctions
  `TObjBoss2Tunnel_profile_*` (8C042EB4, 8C043088) reçoivent en fait `tunnel + 0x6C` (une
  structure de profil), typé `TObjBoss2Tunnel *`. Un `switch` à cas dénormaux sur un champ
  « distance » signale un `this` mal typé ailleurs ([76](76-field-roles-7.md) §4).
- **Preuve** : **observé, non prouvé** (8C07228C table 8C072514 ; 8C06EB3C ; 8C0C2AC0, 8C0C2BB4 ;
  8C14BFE8).

### P7.9 `if … else` avec deux `return` : ordre des blocs

```text
8c26bfb4: tst    r0,r0
8c26bfb6: bf     0x8c26bfbc       ! non nul : plus loin
8c26bfb8: bra    0x8c26bfc0
8c26bfba: mov    #0,r0            ! return 0 placé en premier
8c26bfbc: mov.l  lit(0x7E4),r1
8c26bfbe: add    r1,r0            ! return &p->visual
```

- **Source** : `if (p == 0) return 0; else return &p->visual;` (ou `return !p ? 0 : &p->visual;`).
  Sans `else` (`if (!p) return 0; return &p->visual;`), mwshc place le cas non nul d'abord
  (`bt` vers le `mov #0,r0` final). Le `else` explicite change donc la disposition.
- **Niveau** : `-O4`.
- **Preuve** : **prouvé** (`units/TObjCMCheck.cpp` 8C26BFA8, 8C26BFD4) ; **contre-épreuve**
  `xfail_p10_if_else_layout.cpp`.

### P7.10 `break` ou `return` vers une sortie commune

Dans une boucle qui sort sur un échec, `break` suivi d'un `return -1;` après la boucle donne
`bra fin ; nop` vers le `mov #-1,r0` partagé ; un `return -1;` dans la boucle donne `bra ; mov
#-1,r0` (valeur dans le délai). De même, un `switch` à un seul `case` suivi d'un `default:` donne
`tst ; bt cas ; bra défaut ; nop` (8C1C7912), et un `return` dans une fonction inline suivie d'un
`break` laisse un `bra ; nop` mort (essai, non reproduit dans `TObjNewFloorWin::run_task`).

- **`if (a || b) return;`** (phase 11) : dans une fonction à cadre, donne `bf fin ; bt suite ;
  bra fin ; nop` (le second test saute vers la suite, la sortie passe par un `bra`). Des `&&`
  imbriqués ne le donnent pas (essai de la phase 11).
- **Preuve** : **prouvé** (`units/vt8C27DC74.cpp` 8C191C48 : `bra 8c191cb6 ; nop` ;
  `units/TItemEffShield.cpp` 8C1C78B8 pour le `switch (wave) { case 0: … default: … }` ;
  `units/TObjWarnChime.cpp` 8C267A98, 8C267B88, 8C267BCC pour `||`).
- **Deux `return 0` non fusionnés** (phase 12, lecteur K) : `tst r0,r0 ; bt L ; cmp/eq #2,r0 ;
  bt L ; bra M ; nop ; L: bra fin ; mov #0,r0 ; M: mov #0,r0 ; fin:` (8C026372..8C026384). Les
  cas du `switch` et la sortie qui le suit rendent la même constante, mais mwshc garde deux blocs.
  Ghidra montre alors une fonction qui rend toujours 0 (`FUN_8c02631c`) : c'est la forme source,
  pas une erreur de lecture.
  - **Source** : `switch ((unsigned short)e->kind) { case 0: case 2: return 0; } return 0;`
    (le `extu.b ; extu.w` vient du transtypage d'un `unsigned char`).
  - **Preuve** : **essai** partiel en `-O4` (source ci-dessus, non versionnée) : la séquence de
    queue sort à l'identique ; le début de 8C02631C (prédicat `subc` de P3.2) diffère encore.

### P7.11 `switch` mêlant un cas isolé et un intervalle

```text
8c26a898: cmp/pl r0
8c26a89a: bt     >0
8c26a89c: tst    r0,r0            ! case 0
8c26a89e: bt     rend 0
8c26a8a0: bra    rend 1
>0:       mov #14,r1 ; cmp/gt r1,r0 ; bt rend 1   ! > 14
          mov #11,r1 ; cmp/ge r1,r0 ; bf rend 1   ! < 11
          cmp/eq #11 ; bt … cmp/eq #14 ; bt …     ! 11..14
```

- **Source** : `switch (area) { case 0: case 11: case 12: case 13: case 14: return 0; } return 1;`.
  mwshc découpe les cas en un test isolé et un intervalle borné, puis compare un à un.
- **Preuve** : **prouvé** (`units/TObjSoloPlayWin.cpp` 8C26A890).

### P7.12 Boucle sans fin : `bra` vers lui-même

```text
8c2214cc: mov.l  @r4,r0
8c2214ce: tst    r0,r0
8c2214d0: bt.s   suite
8c2214d2: add    #4,r4            ! p++ dans le délai
8c2214d4: bra    0x8c2214d4       ! for (;;) {}
8c2214d6: nop
suite:    add    #1,r1
          exts.w r1,r0            ! short i
          cmp/hi r0,r3            ! comparaison non signée : borne issue de sizeof
          bt     …
```

- **Source** : `for (;;) {}` (ou `while (1);`) dans le corps d'une boucle. mwshc émet un `bra` dont
  la cible est sa propre adresse, avec `nop` dans le délai. Dans l'image, ce motif termine un
  parcours de 0x1000 mots depuis 8C004000 : la console se bloque au premier mot non nul
  (8C2214C4, 8C223924, 8C223A8C, 8C263470, 8C2634E0 ; voir [47](47-analysis-names-6.md)).
- **Variante** : le compteur est `short` (`exts.w`) mais la comparaison est non signée
  (`cmp/hi`) : la borne est `0x4000 / sizeof(int)` (P5.9). Avec `unsigned short i` et la borne
  littérale `0x1000`, mwshc émet `extu.w` et un autre ordre de chargement : 41 octets diffèrent.
- **Ghidra** : `do { } while( true );` après un `break` de la boucle.
- **Niveau** : `-O4` (à `-O2` la fonction diffère).
- **Preuve** : **essai** `MATCH` sur 8C2214C4 (60 octets, 2 relocations vérifiées) à `-O4` :

  ```cpp
  void item_download_buffer_clear(void) {
      short i; int *p = (int *)0x8C004000;
      for (i = 0; i < 0x4000 / sizeof(int); i++) { if (*p++ != 0) { for (;;) {} } }
      memset(item_dl_buffer, 0, 0x400);
  }
  ```

  Contre-épreuve d'essai : `unsigned short i` et borne `0x1000` → `DIFF`.

### P7.13 `switch` court : l'ordre des `case` du source fixe l'ordre des blocs

```text
8c25b35e: exts.w r0,r0
8c25b360: tst    r0,r0            ! case 0 ?
8c25b362: bt     0x8c25b370       ! -> bloc « 3 », placé en second
8c25b364: cmp/eq #1,r0
8c25b366: bt     0x8c25b36c       ! -> bloc « 8 », placé en premier
8c25b368: bra    0x8c25b374 ; nop ! défaut
8c25b36c: bra    suite ; mov #8,r14
8c25b370: bra    suite ; mov #3,r14
8c25b374: mov    #0,r14
```

- **Source** : `switch (t) { case 1: level = 8; break; case 0: level = 3; break; default: level =
  0; }`. Les comparaisons suivent l'ordre croissant des valeurs (P7.2), mais les **blocs** suivent
  l'ordre des `case` dans le source : écrire `case 0` d'abord inverse les deux blocs (DIFF).
- **Lecture** : quand les cibles des `bt` ne sont pas dans l'ordre des comparaisons, écrire les
  `case` dans l'ordre des blocs.
- **Niveau** : `-O4` (mars, mai et plug-in R3 identiques).
- **Preuve** : **prouvé** (`units/TItemWpnMaserBeam.cpp` 8C25B344, phase 13, [57](57-units-6.md)).

### P7.14 `if (!a || b) return 0;` : le retour nul placé en tête

```text
8c029ff2: mov.l  lit(TObjPlayer_is_in_field),r0 ; jsr @r0 ; nop
8c029ff8: tst    r0,r0
8c029ffa: bt     0x8c02a006       ! faux -> bloc commun « return 0 »
8c029ffc: mov.l  lit(TObjPlayer_is_hidden),r0 ; jsr @r0 ; mov r14,r4
8c02a002: tst    r0,r0
8c02a004: bt     0x8c02a00a       ! pas caché -> appel final
8c02a006: bra    fin ; mov #0,r0  ! return 0, avant l'appel
8c02a00a: mov.l  lit(TObjAction_update_poison),r0 ; jsr @r0 ; mov r14,r4
```

- **Source** : `if (!is_in_field(p) || is_hidden(p)) return 0; return update(p);`.
  `if (is_in_field(p) && !is_hidden(p)) return update(p); return 0;` (avec ou sans `else`, ou une
  locale) place l'appel avant le retour nul (DIFF, les trois builds).
- **Usage** : le bloc `bra ; mov #0,r0` placé entre les tests et le dernier appel désigne la forme
  « sortie anticipée » ; voir aussi P7.9 (deux `return` et `else`).
- **Niveau** : `-O4`.
- **Preuve** : **prouvé** (`families_p13_reps.cpp` 8C029FEC et la famille `plstatus42` de
  `families_p13.cpp`, phase 13, [57](57-units-6.md)).

### P7.15 Garde finale sans effet : les comparaisons restent, sans `movt` ni écriture de r0

```text
8c13f838: mov.l  lit(8C4EA920),r0
8c13f83a: mov.l  @r0,r0
8c13f83c: tst    r0,r0
8c13f83e: bt.s   fin
8c13f840: mov    #4,r1            ! lim = 4 (dans le délai)
8c13f842: mov.l  lit(8C4EA924),r0
8c13f844: mov.l  @r0,r0
8c13f846: tst    r0,r0
8c13f848: bt     L
8c13f84a: add    #8,r1            ! lim += 8
8c13f84c: L: cmp/pz r4
8c13f84e: bf     fin
8c13f850: cmp/ge r1,r4            ! résultat jamais lu
8c13f852: fin: rts
8c13f854: nop
```

- **Source** : une fonction `void` dont la dernière instruction est un retour anticipé :
  ```cpp
  void f(int i) {
      int lim = 4;
      if (g920) {
          if (g924) lim += 8;
          if (i < 0 || i >= lim) return;
      }
  }
  ```
  C'est le reste d'une vérification dont le corps a disparu (trace de débogage compilée à vide).
  mwshc garde les tests et le calcul de la borne : le bit T de `cmp/ge` n'est lu par personne.
- **Variantes** : déclarer `lim` dans le premier `if` met `mov #4,r1` dans le délai du second
  branchement (`bt.s`) au lieu du premier ; un `if (…) {}` vide fait disparaître le calcul de
  `lim` (les chargements et `cmp/pz` restent, `-O2` et `-O4`) ; l'expression
  `i >= 0 && i >= lim;` donne la même chose à `-O2` et un corps vide (`rts ; nop`) à `-O4`.
- **Usage** : une fonction sans écriture de r0 qui se termine par `cmp/xx ; rts` n'a pas de
  valeur de retour ; l'appelant de 8C13F838 (`TObjCMLoadPlDataReq_queue_part_loads`, 8C14040E)
  refait d'ailleurs la comparaison.
- **Niveau** : `-O4` (la forme avec `lim` dans le premier `if` donne le même code à `-O2`).
- **Ghidra** : `void f(void) { return; }` (les tests disparaissent).
- **Preuve** : **essai** (phase 13, lecteur M) : la source ci-dessus donne la séquence à l'octet à
  `-O4` (`tools/mwshc.sh`, build du 21 mars) ; les trois variantes citées ont été compilées.

### P7.16 Petites formes de test : `switch` à deux cas, `!(x <= k)`, constante à gauche

- **`switch` contre `||`** : `switch (k) { case 16: case 17: break; default: return 0; }` donne une
  suite de `cmp/eq` ; la même garde écrite avec `||` (`k == 16 || k == 17`) donne `add #-16 ; cmp/hs` (intervalle)
  (`TPlayerSonar`, `TOKeyCol::check_trigger` : `switch` → `tst ; cmp/eq` puis `bra`).
- **`!(timer <= 90)`** donne `cmp/ge r1,r0 ; bt` (et non `cmp/gt`) dans `TPlayerSonar::run_task`
  (8C261EB0) ; complète P5.8.
- **Boucle d'essais** : `if (tries < 3) { … } else break;` donne `cmp/gt r14,r0` (constante à
  gauche) ; `if (tries >= 3) break;` donne `cmp/ge` (`unit_8C22C240`).
- **Ordre des blocs** (complète P6.5 et P7.14) : `if (s != 2 && p5 < 0) s = 1; else s = 0;`
  (`TOKeyCol` create), `else if (force <= 0.02f) flags…; else {…}`
  (`TObjEneDf2Bringer_Eff_Rush`), `if (!p || !alive) return;` (`TObjDFYutai`) fixent l'ordre des
  blocs de l'image ; les formes inversées donnent DIFF.
- **Niveau** : `-O4`, mars et plug-in R3.
- **Ghidra** : la même condition, normalisée.
- **Preuve** : **prouvé** (`units/TPlayerSonar.cpp`, `units/TOKeyCol.cpp`, `units/unit_8C22C240.cpp`,
  `units/TObjEneDf2Bringer_Eff_Rush.cpp`, `units/TObjDFYutai.cpp`, phase 16, [73](73-units-9.md)).

### P7.17 Branche courte placée en tête : condition inversée, et `== 0`

```text
8c0a8d7a: tst    r14,r14          ! row
8c0a8d7c: bf     8c0a8d8c         ! row != 0 : branche courte
8c0a8d82: mov.l  @(r0,r3),r1      ! pads[2].on
8c0a8d88: tst    r1,r1
8c0a8d8a: bf     8c0a8d98         ! édition (long corps)
8c0a8d8c: mov.l  lit(0xFFF0F0F0),r4
8c0a8d90: jsr    @r0              ! njPrintColor
8c0a8d94: bra    fin
```

- **Source** : `if (row != 0 || !(on & mask)) { njPrintColor(gris); } else { …édition… }`
  (`TParticleEditor::print_float`/`print_int`, 8C0A8D08 et 8C0A8ED8). La forme naturelle
  `if (row == 0 && (on & mask)) { … } else { njPrintColor(gris); }` place la branche courte à la
  fin de la fonction (DIFF de 318 octets). Complète P7.9 et P7.14 : mwshc garde l'ordre
  source des deux branches.
- **`== 0` contre `!`** : `if (hud_window_root == 0) return 0;` correspond pour
  `window_overlaps_hud_windows` (8C0DCC90) ; la forme `if (!hud_window_root)` changeait l'ordre
  des blocs dans cet essai.
- **Niveau** : `-O4`, plug-in R3 (`TParticleEditor`), mars (`window_ctrl_system`).
- **Preuve** : **prouvé** (`units/TParticleEditor.cpp`, `units/window_ctrl_system.cpp`, phase 18,
  [80](80-units-11.md)) ; formes inverses : **essai**.

---

### P7.18 Retour anticipé sur un booléen : `if (b) return x; return K;`

- **Symptôme** : prédicat matérialisé (`cmp/eq ; bt.s L ; mov #0,r1 ; … ; mov #1,r1`), puis
  `tst r1,r1 ; bt L2 ; bra fin ; nop ; L2: <affectation> ; fin:` ; ou `cmp/pz ; bt L ; bra fin ;
  nop ; L: <calcul> ; fin: mov rX,r0`.
- **Source** : retour anticipé dans la branche « vraie », valeur de repli après :
  `long other = a != 16 && a != 17; if (other) return se; return 0x30043;` (8C259BC8) ;
  `if (b < 0) return se; return se - origine + b;` (8C259B68). Les écritures `if (!b) se = K;
  return se;` et `if (b >= 0) se = …;` donnent une branche directe (`bf`), sans le `bra`.
- **Preuve** : **prouvé** (`units/remap_enemy.cpp`, phase 19, [87](87-units-12.md)).

### P7.19 `tst r0,r0` mort après une allocation : expression conditionnelle ignorée

```text
8c17c6ce: jsr     @r0                ! syMalloc_wrap(0x12D8)
8c17c6d2: tst     r0,r0              ! test sans branche
8c17c6d4: mov.l   lit(8C4EC4E4),r1
8c17c6d6: mov.l   r0,@r1             ! globale = p
```

- **Source** : `T *p = (T *)syMalloc_wrap(sizeof(T)); (void)(p ? 1 : 0); g = p;`. mwshc garde le
  test mais supprime la branche et la valeur. Le source d'origine était sans doute un `new` d'une
  structure sans constructeur (test de nullité généré, corps vide).
- **Usage** : un `tst` suivi d'aucun `bt`/`bf`/`movt` après un appel d'allocation. Avec un
  constructeur, la forme est `tst ; bt.s` (P4.26).
- **Niveau** : `-O4`, plug-in R3 du 2 juin.
- **Ghidra** : rien (le test disparaît).
- **Preuve** : **prouvé** (`units/TAdVmuSaveCheck.cpp` `char_files_init` 8C17C53C, 6 070 octets,
  phase 20, [91](91-units-13.md)). Voir aussi P7.36 (8C104C68, `tst` sans usage avant `rts`).

### P7.20 `switch` sur le résultat d'un appel : `bt` vers `case 0`, `bra` vers `default`, pool entre les deux

```text
8c183b98: jsr buStat ; mov.l @(44,r14),r4
8c183ba0: tst r0,r0 ; bt L ; bra end ; nop
8c183ba8: .long buStat, …                 ! pool vidé derrière le bra du switch
8c183bac: L: mov #5,r0 ; bra end ; mov.l r0,@(52,r14)
```

- **Source** : `switch (buStat(drive)) { case 0: state = 5; }`, `switch (f()) { case 0: …; break;
  default: …; }`, `switch (get_current_sequence()) { case 16: …; break; default: …; }`. La forme
  `if (f() == 0)` donne `tst ; bf else` sans `bra`, et le pool reste ailleurs : la taille change (8
  octets par pool déplacé) et toutes les branches suivantes glissent.
- **Usage** : un `bt` suivi d'un `bra` puis d'un pool, alors qu'un `bf` suffirait. Indice fort d'un
  `switch` dans les machines à états des écrans (`TAdVmuSaveCheck` : neuf `switch` de ce type).
  Variante dans une boucle : `switch (r) { case -0xFF: case -0xFD: break; case -1: return -2;
  default: … }` (les constantes ne sortent pas de la boucle).
- **Niveau** : `-O4`, plug-in R3 (machine à états) et build de mars (boucles).
- **Observé, non reproduit** (phase 29, [118](118-units-22.md) §5) : `jsr TObjPlayer_is_hidden ; tst
  r0,r0 ; bt L ; bra fin ; nop ; bra fin ; nop ; L:` (un second `bra fin` mort) dans le `case 1` d'un
  `switch` (`TObjRaderCol::run_task` 8C1C47C4). `switch (f(p)) { default: break; case 0: … }` donne
  tout sauf le bloc mort ; une quinzaine de formes (`case 1: return;`, `default: return;`, `goto`,
  `break` doublés) ne le produisent pas.
- **Preuve** : **prouvé** (`units/TAdVmuSaveCheck.cpp` `run_task` 8C1838D8, 3 272 octets, et
  `char_file_save_to_vmu` 8C18055C ; `units/gap_8C01018C.cpp` ; `units/hunter_guild.cpp` 8C25BB50 ;
  phase 21, [93](93-units-14.md)). Lève l'écart « pool vidé ailleurs » de 8C18055C (§9).

### P7.21 `switch` vers une valeur : `r = k; break;` et un seul `return`

- **Symptôme** : table de sauts dont chaque cas est `rts ; mov #k,r0`, et le défaut `mov #d,r0 ; rts
  ; nop` (le `mov` avant le `rts`).
- **Source** : `long r; switch (st) { case 3: r = 1; break; … case 0: default: r = 14; } return r;`.
  Avec `return k;` dans chaque cas, le défaut devient `rts ; mov #14,r0` (DIFF de 4 octets). Une table
  qui commence à 0 alors que le premier cas utile vaut 2 exige un `case 0` (sinon `sub #2` avant la
  table).
- **Niveau** : `-O4`, build de mars.
- **Preuve** : **prouvé** (`units/photon_chain_icon.cpp` 8C21E7BC, phase 21) ; cinq autres formes :
  **essai**.

### P7.22 Booléen rendu : `if (c) return 1; return 0;` contre `return c;`

- **Symptôme** : `cmp/ge r1,r0 ; rts ; movt r0` (le `movt` dans le délai), ou deux tests de bits finis
  par `subc` et un `rts ; mov #1,r0` anticipé.
- **Source** : `if (window_ctrl->chat_delay <= 0) return 1; return 0;` (et non `return x <= 0;`, qui
  donne `movt r0 ; rts ; nop`) ; `if (f & 1) return 1; if (f & 2) return 1; return 0;` pour le test
  d'usage d'un message de chat, la même suite en inline donnant la forme à `bra` dans l'appelant.
- **Niveau** : `-O4`, build de mars.
- **Preuve** : **prouvé** (`units/window_ctrl.cpp` 8C0DE6C0/8C0DE6E0, `units/symbol_chat_8C21F6A8.cpp`
  8C21F7E8, phase 21) ; formes `return c;` : **essai**.

### P7.23 Test mort au milieu : `and #k ; tst` sans branche, `if (f & k) r = <valeur déjà là>;`

```text
8c220e5e: mov    #0,r1            ! r = 0
8c220e64: and    #32,r0
8c220e66: tst    r0,r0            ! test sans branche ni usage de T
8c220e6a: and    #64,r0 ; tst r0,r0 ; bt ; mov #1,r1
```

- **Source** : `long r = 0; if (f & 0x20) r = 0; if (f & 0x40) r = 1; if (f & 0x80) r = 2; return r;` :
  l'affectation qui ne change rien disparaît, le test reste (cousin de P7.15). Rendu `long` : un `char r`
  ajoute `exts.b` avant `rts`.
- **Preuve** : **prouvé** (`units/TAdEndPlayer.cpp` 8C220E5C, phase 22).

### P7.24 Booléen d'une méthode inline à retours multiples : `bra M ; mov #1,r0` puis `mov #0,r0 ; M: tst r0`

```text
tst  r0,r0 ; bt L ; bra M ; mov #1,r0
L: mov.l @(60,r14),r0 ; cmp/eq #1,r0 ; bf N ; bra M ; mov #1,r0
N: mov #0,r0
M: tst r0,r0 ; bt suite
```

- **Source** : `long has() { if (a) return 1; if (b == 1) return 1; return 0; }` déplié dans
  `if (has()) …` (`TAdSerialEntry` 8C1E7274, 8C1E7550). `long h = a || b == 1; if (h)` donne une suite
  `bf.s`/`mov #1,r1` différente.
- **Preuve** : **prouvé** (`units/vt8C283468.cpp`, `units/TAdSerialRegister.cpp`, phase 22).

### P7.25 `switch` : table depuis 0 et cas énumérés, `switch` sur un ternaire, chute dans le cas suivant

- **Table de sauts depuis 0** : une table de 16 ou 18 entrées dont seules quelques-unes mènent à du code
  (`TODoorBase` 8C0EF1B0, 8C0EF2C8 : zones 1 et 2, ou 3..10 et 16..17) vient d'un `switch` qui
  énumère aussi les cas vides : `case 0: break;` (sinon `sub #3` et une table décalée) et chaque
  `case k: break;` jusqu'à la borne (sinon suite de `cmp/eq`).
- **`switch` sur un ternaire** : `cmp/eq #1,r0 ; bf L ; bra M ; mov #2,r0 ; L: mov #1,r0 ; M: cmp/eq #1`
  = `switch (near(d) == 1 ? 2 : 1)` (`TORainbowCave01::run_task` 8C11F5B8).
- **Chute** : le bloc d'un cas qui finit par une écriture sans `bra` et se poursuit sur le cas
  suivant est un `case 0: state = 1;` sans `break` (`TAdOptions::run_task` 8C0EA514).
- **Preuve** : **prouvé** (`units/TODoorBase.cpp`, `units/TORainbowCave01.cpp`, `units/TAdOptions.cpp`,
  phase 22).

### P7.26 `switch` à un seul cas : `cmp/eq #k ; bt L ; bra fin ; nop`

```text
cmp/eq #1,r0
bt     L_cas1
bra    fin
nop
L_cas1: …
```

- **Source** : `switch (state) { case 1: … break; }` (`TOQuestTriggerBase::on_player_action`
  8C0F193C). Un `if (state == 1)` donne `cmp/eq ; bf fin` sans le `bra ; nop` : DIFF.
- **Voisins** : `if (*p) {…} else {…; break;}` fixe l'ordre des blocs d'une boucle (le cas « vrai »
  d'abord, `TDemoCtrl`) ; `if (!(a > K))` donne `cmp/gt ; bt` ; l'ordre des `case` dans la source
  fixe l'ordre des blocs (P7.13 ; `case 9` avant `case 8` dans `TShopEquipmentSequence`).
- **Preuve** : **prouvé** (`units/TOQuestTriggerBase.cpp`, `units/TDemoCtrl.cpp`,
  `units/TShopEquipmentSequence.cpp`, phase 23, [101](101-units-16a.md)). Phase 33 : dans une boucle
  `for (i = 0; i < 3; i++)`, `switch (i) { case 2: {…} break; default: …; break; }` (cas 2 d'abord,
  `bt ; bra ; nop`) ; `if (i == 2) … else …` donne `bf` direct : DIFF (`units/TTecLuker.cpp` 8C0B48E8,
  [126](126-units-26.md)).
- **Avec `default`** (phase 24) : `switch (spark[i]) { case 1: …; break; default: …; break; }` sur
  un `unsigned char` donne `cmp/eq #1 ; bt L ; bra autre ; nop` ; `if (spark[i] == 1) … else …` donne
  `bf` : DIFF (`TOSparkMachine01::update_spark` 8C1C732C et `render` 8C1C7208,
  `units/TOSparkMachine01.cpp`, [106](106-units-17b.md)).
- **Cas 0** (phase 34, [128](128-units-27.md)) : `switch (p) { case 0: v110(step); break; }` donne
  `tst r5,r5 ; bt L ; bra fin ; nop` ; `if (p == 0)`, `if (p) {} else`, `goto`, ternaire : `bf fin`
  direct, DIFF (`TBoss2Joint::run_phase` 8C175874). Une globale à deux valeurs testée partout par
  `tst ; bt L0 ; cmp/eq #1 ; bt L1 ; bra fin` s'écrit `switch (g) { case 0: … break; case 1: … break; }`
  (`vmu_space_reason`, six fonctions de `units/TAdVmuSpace.cpp` ; `decided` et `result` de
  `units/TAdNetModeSelect.cpp`) ; la chaîne `if (g == 0) … else if (g == 1)` donne `bf` : DIFF.
  **Non résolu** : `tst r0,r0 ; bf corps ; bra fin ; nop` après un prédicat virtuel
  (`TObjCityElevator::render` 8C1C2F14) : `switch` sur le prédicat, `case 0: break/return`,
  `default`, `!= 0`, `goto` donnent `bt fin` ou `movt`.

### P7.27 Inline à résultat unique (`if/else` puis un `return`) contre retour anticipé

- **Symptôme** : l'inline « entrées de l'étage » (somme des comptes des étages précédents) prend
  r5/r6 permutés dans les fonctions feuilles des éditeurs de pose (§9, phase 17).
- **Source** : `SetEntry *r; if (f > 17) r = 0; else { long n = 0; for (…) n += counts[i]; r =
  &sets[n]; } return r;` ; dans la feuille, borne lue dans une locale déclarée **avant** l'indice
  (`e = floor_sets(); n = counts[current_floor]; for (i = 0; i < n; …)`) et un indice propre à la
  seconde boucle (`for (long j = 0; …)`). Débloque `find_free_entry` 8C08DC0C/8C090260,
  `count_floor` 8C08DE70/8C090470, `count_object_sets_in_room` 8C08DEFC,
  `count_enemy_sets_in_room` 8C0904FC.
- **Contre-exemple** : dans `gap_8C09EA18` (8C09EA18…), c'est la forme à retour anticipé
  (`if (f > 17) return 0;`), avec l'étage en paramètre, qui correspond. Essayer les deux formes.
- **Preuve** : **prouvé** (`units/TGroupSetEditor.cpp`, `units/TGroupEnemySetEditor.cpp`,
  `units/gap_8C09EA18.cpp`, phase 23, [101](101-units-16a.md)).

### P7.28 Borne écrite `!(i >= k)` contre `i < k` : sens de la comparaison

- **Symptôme** : `cmp/pz r0 ; bf fin ; cmp/ge r1,r0 ; bt fin` (r1 = 7) ; mwshc écrit `cmp/gt r0,r1 ;
  bf fin` pour `i < 7`.
- **Source** : `if (i >= 0 && !(i >= 7))` (`TWindowSubComCardList::draw_cursor` 8C2076A4). De même
  `if (pages <= 0) pages = 1;` donne `cmp/pl ; bt` (constructeur 8C207378), `pages < 1` donne
  `mov #1 ; cmp/gt ; bf`.
- **Preuve** : **prouvé** (`units/TWindowSubComCardList.cpp`, phase 23, [102](102-units-16b.md)).

### P7.29 `while (c) { …; break; }` : test placé en bas, sortie par `bra fin ; nop`

```text
bra    test
…                       ! corps (sorties vers fin)
bra    fin
nop
test: cmp/ge r0,r1
bt     corps
fin:  …
```

- **Source** : `while (timer >= 0xB4) { if (!flag && timer > 0xDC) break; …; break; }`
  (`TObjDFDemo2::run_task` 8C228864). Le même test écrit `if (timer >= 0xB4) {…}` donne `bf fin`
  en tête : DIFF. Une boucle qui ne tourne jamais garde la forme des boucles (P7.4).
- **Preuve** : **prouvé** (`units/TObjDFDemo2.cpp`, plug-in R3, phase 24,
  [106](106-units-17b.md)).

### P7.30 `p == 0` contre `!p` : l'ordre des blocs d'un `if … else` à deux `return`

```text
8c0de130: mov.l  lit(8C480920),r0
8c0de132: mov.l  @r0,r0           ! window_ctrl
8c0de134: tst    r0,r0
8c0de136: bf     8c0de13e         ! non nul : plus loin
8c0de138: mov.l  lit(0xFFFF),r0   ! cas nul en premier
8c0de13a: rts
8c0de13e: add    #44,r0
8c0de140: mov.w  @r0,r0           ! return window_ctrl->speaker
```

- **Source** : `if (window_ctrl == 0) return 0xFFFF; else return window_ctrl->speaker;`. Avec
  `!window_ctrl` (avec ou sans `else`), en ternaire, ou avec une locale, mwshc place le cas non nul
  d'abord (`bt` vers le cas nul) : la forme `== 0` **et** le `else` sont nécessaires ici (P7.9 ne
  les distinguait pas).
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/unit_8C0DDF9C.cpp` 8C0DE130, phase 24, [105](105-units-17a.md)).

### P7.31 Prédicat inline à une comparaison : `movt` puis `tst`

```text
8c0de628: mov.w  @(r0,r3),r0      ! e->kind
8c0de62a: exts.w r0,r0
8c0de62c: cmp/eq #2,r0
8c0de62e: movt   r1               ! booléen matérialisé même en -O4
8c0de630: tst    r1,r1
8c0de632: bf     8c0de63c
8c0de634: cmp/eq #1,r0
8c0de636: movt   r0
8c0de638: tst    r0,r0
```

- **Source** : `static inline long entity_is_kind2(Entity *e) { return e->kind == 2; }` (et
  `…kind1`), puis `if (entity_is_kind2(e) || entity_is_kind1(e))`. Écrit `e->kind == 2 ||
  e->kind == 1`, mwshc branche directement sur T (DIFF). Même effet avec une locale :
  `long down = t->state == 2; if (!down)` (`TObjEneDD_Damage`), `long k = cur->m_name == name;
  if (k && …)` (`find_door_key_by_id`).
- **Lecture** : un `movt` suivi d'un `tst` du même registre signale un booléen nommé (locale ou
  inline), pas une condition écrite dans le `if`.
- **Niveau** : `-O4`, les builds de mars et R3.
- **Preuve** : **prouvé** (`units/TTecMegid.cpp` 8C0B59A4 `!(t->id < 4 && t->is_kind3())`, phase 32 ;
  `units/unit_8C0DDF9C.cpp` 8C0DE5EC, `units/TObjEneDD_Damage.cpp`,
  `units/unit_8C08233C.cpp` 8C082360, phase 24, [105](105-units-17a.md)).
- **Variante (phase 35)** : lecture d'un octet par fonction inline qui rend la comparaison de fin,
  `cmp/hi r0,r1 ; movt r0 ; tst r0,r0 ; bf.s sortie ; extu.b`. Source : `inline long lz_getc(Lzss *s,
  unsigned char *c) { *c = *s->in_ptr++; return s->in_ptr > s->in_end; }` puis `if (lz_getc(s, &c))
  break;`. Écrit `c = *s->in_ptr++; if (s->in_ptr > s->in_end) break;`, mwshc donne `cmp/hi ; bt.s`
  (DIFF). Avec `long *c`, l'octet est étendu deux fois (`extu.b` avant le test et dans le délai).
  **Prouvé** (`units/unit_8C206824.cpp` 8C20694C, [130](130-units-28.md)).


### P7.32 Boucle « tant que » : tests séparés par `break` contre condition composée

```text
image : bra test ; corps: mov.b @r4,r0 ; exts.b ; tst r0,r0 ; bt fin ; cmp/eq #44,r0 ; bf.s … ; add #1,r4 ; …
        test: cmp/gt r5,r6 ; bt corps
```

- **Source** : `for (k = i + 1; k < n;) { c = *s; if (!c) break; s++; if (c == ',') k++; }`
  (8C218184). La condition composée `k < n && (c = *s) != 0` place le test du caractère en tête et
  garde l'octet lu : DIFF. De même `while (*s && *s != ',') *d++ = *s++;` (relecture de `*s`, copie
  post-incrémentée) dans 8C2180F4, où `for (; *s && *s != ','; s++) *d++ = *s;` garde l'octet.
- **Ordre des incréments** : `for (col = 0; col < 6; col++, s++, d--)` incrémente le compteur
  avant les pointeurs ; avec `s++; d--;` en fin de corps, les pointeurs passent avant
  (8C184CB0).
- **Preuve** : **prouvé** (`units/unit_8C217FD0.cpp` 8C218184, 8C2181A0, 8C2180F4 ;
  `units/unit_8C184B4C.cpp` 8C184CB0, 8C184D28 ; phase 26, [112](112-units-19.md)).

### P7.33 `switch` en chaîne : le `default` écrit en premier

```text
mov.l @(r0,r14),r0 ; cmp/eq #1,r0 ; bt C1 ; cmp/eq #2,r0 ; bt C2 ; cmp/eq #3,r0 ; bt C3
<bloc du default>                     ! juste après la chaîne, puis bra fin
C1: …
```

- **Source** : `switch (state) { default: …; break; case 1: …; case 2: …; case 3: … }`. Avec le
  `default:` écrit en dernier, mwshc place son bloc en dernier et la chaîne finit par `bra Ldef`.
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/TOSoulDF.cpp` 8C1DBBF8, phase 27).

### P7.34 `case 0: return;` : bloc mort `bra fin` dans la chaîne

```text
tst r14,r14 ; bt fin ; mov r14,r0 ; cmp/eq #1,r0 ; bt C1 ; bra Ldef ; nop
bra fin ; nop                          ! bloc du case 0, jamais atteint
C1: …
```

- **Source** : `switch (mode) { case 0: return; case 1: …; break; default: …; }` (fonction `void`
  sans code après le `switch`). `case 0: break;` donne la même chaîne **sans** le bloc mort.
- **Preuve** : **prouvé** (`units/unit_8C25B43C.cpp` 8C25B43C, phase 27).

### P7.35 Minimum par ternaire : `bra fin ; nop`

```text
cmp/gt r14,r0 ; bf X ; bra fin ; nop      ! r14 = c déjà en place
X: mov r0,r14 ; bra fin ; nop             ! r0 = s
```

- **Source** : `n = (s > c) ? c : s;`. `if (s > c) n = c; else n = s;` met `mov r0,r14` dans le délai
  d'un `bra` ; `n = c; if (s <= c) n = s;` et les autres formes ne correspondent pas.
- **Phase 37** : même effet pour un choix entre une constante et un champ dans une branche :
  `color = !window_ctrl ? 0xFFFFEA00 : window_ctrl->pulse_color;` donne `mov.l @(40,r0),r6 ; bra ; nop`
  (le `if/else` place la lecture dans le délai) (`units/TWindowPartShortcut.cpp` 8C19E858).
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TShopKeepItemWindow.cpp` 8C19CB4C, phase 28).

### P7.36 `if (!champ) return;` en fin de fonction : `tst` sans branche avant `rts`

```text
8c104c68: mov.l  lit(0xe8),r0
8c104c6a: mov.l  @(r0,r4),r0      ! this->active
8c104c6c: tst    r0,r0            ! T calculé, jamais lu
8c104c6e: rts
8c104c70: nop
```

- **Source** : `void render() { if (!active) return; }` (corps de rendu retiré). `if (active) {}`,
  `(void)(active != 0);`, `if (active) ;` et les boucles vides donnent `rts ; nop` seuls (DIFF) ;
  `if (active) return;` correspond aussi. Le test reste parce que le `return` explicite crée un bloc.
- **Ghidra** : fonction vide.
- **Preuve** : **prouvé** (`units/TObjEneDf2Bringer_Eff_TpAbsorb1.cpp` 8C104C68, phase 35,
  [130](130-units-28.md)) ; écart du §9 résolu.

### P7.37 `x <= k` contre `x < k + 1` : la constante comparée se lit dans l'image

```text
image : mov #3,r1 ; mov.l @(r0,r9),r3 ; cmp/gt r3,r1 ; bf L     ! 3 > x
mwshc : mov #2,r1 ; mov.l @(r0,r9),r3 ; cmp/ge r3,r1 ; bf L     ! source x <= 2
```

- **Source** : `if (s->match_length < THRESHOLD + 1)` (THRESHOLD = 2). mwshc garde la forme écrite :
  `<= 2` donne `mov #2 ; cmp/ge`, `< 3` donne `mov #3 ; cmp/gt`. Le lzss.c d'origine écrit `<=`.
- **Preuve** : **prouvé** (`units/unit_8C206824.cpp` 8C20694C, phase 35, [130](130-units-28.md)).

## 8. Accès mémoire

### P8.1 Globales

Une globale est lue par son adresse dans le pool, puis un accès :
`mov.l lit(&g),r0 ; mov.l @r0,rN`. Une écriture : `mov.l lit(&g),r0 ; mov.l rN,@r0`. mwshc ne
garde pas de base de section dans un registre : chaque globale a son littéral, même deux
globales voisines (8C480FA0 et 8C480FA4 : deux littéraux distincts en 8C0EF70C–8C0EF71A).

- **Preuve** : **prouvé** (toutes les preuves avec `@sym` de globales ; `xfail_reloc_targets.cpp`
  refuse une globale fausse).

### P8.2 Champs de `this` : limites de déplacement

| Taille | Déplacement direct | Au-delà |
|---|---|---|
| mot (`mov.l`) | +0 à +0x3C (`mov.l @(60,r4),rN`) | `mov r4,r0 ; add #d,r0` si `d` ≤ 0x7F, sinon `mov.l lit(d),r0 ; mov.l @(r0,r4),rN` |
| demi-mot (`mov.w`) | +0 à +0x1E, **destination r0 seulement** | `mov.l lit(d),r0 ; mov.w @(r0,r4),rN` (+0x142 en 8C260A06) |
| octet (`mov.b`) | +0 à +0x0F, **destination r0 seulement** | `mov.l lit(d),r0 ; mov.b @(r0,r4),rN` (+0x138 en 8C258B94) |
| flottant | aucun | `add #d` sur une copie de `this` (P6.3) |

D'où le va-et-vient par r0 pour les drapeaux de `TObject` :
`mov.w @(4,r13),r0 ; mov r0,r1 ; extu.w r1,r0 ; and #32,r0 ; tst r0,r0` (8C03312E).

- **Lecture** : rien à écrire dans la source, mwshc choisit seul. Mais la forme trahit la taille
  du champ et son déplacement.
- **Preuve** : **prouvé** (`tobject.cpp`, `items.cpp`, `units/TItemObjTecBook.cpp`,
  `units/TWindowDuelResult.cpp` : `mov r4,r0 ; add #104,r0`, 8C2597CA).

### P8.3 Tableaux et pointeurs qui avancent

- Tableau de pointeurs : `shll2 rI ; mov.l @(r0,rI),rN` avec `r0` = base (P3.3).
- Structure de 8 octets indexée `p[i]` : `shll2 ; shll` ; parcourue par un pointeur
  (`Pair *q = p; for (…; q++)`) : `add #8,r4` (8C25EA04).
- Ligne d'un tableau 2D : `switch_flags[floor]` (lignes de 32 octets) donne
  `shll2 ; shll2 ; shll` (8C03D35C).
- **Preuve** : **prouvé** (`player_handlers.cpp`, `misc_small.cpp` 8C25EA04, `units/TSwitch.cpp`).

### P8.4 Sous-objets

`owner->v.z` replie `0x754 + 8` en un littéral 0x75C. Pour retrouver `add #0x754` puis `add #8`,
passer par un pointeur temporaire (`Vec3 *v = &owner->v; v->z = …`) ou un accesseur inline
(8C17A478).

- **Preuve** : **prouvé** (`floats.cpp` 8C17A478, [24](24-matching.md)).

### P8.5 Valeur XOR sa propre adresse (`count_xor`)

Le compteur des objets empilables est stocké XOR sa propre adresse (anti-triche) :

```text
8c0e7640: mov.l  0x8c0e764c,r0    ! lit(0x144)
8c0e7642: mov.l  @(r0,r4),r1      ! count_xor
8c0e7644: add    r0,r4            ! &count_xor
8c0e7646: xor    r4,r1
8c0e7648: rts
8c0e764a: mov    r1,r0
```

- **Source** : `return m_count ^ (unsigned long)&m_count;` ; à l'écriture,
  `m_count = (unsigned long)&m_count ^ c;` dans `add_count` et `m_count = (c - n) ^ (unsigned
  long)&m_count;` dans `remove_count`.
- **Piège** : l'ordre des opérandes du `^` change le registre destination (`xor r1,r14` contre
  `xor r14,r1`, [11](11-mwshc-verification.md)).
- **Ghidra** : `this->count_xor = iVar1 - n ^ (uint)&this->count_xor;`.
- **Preuve** : **prouvé** (`item_count.cpp`).

### P8.6 Drapeaux et champs de bits

- Test d'un bit : `and #imm,r0 ; tst r0,r0` (l'octet doit passer par r0). mwshc **n'émet pas**
  `tst #imm,r0` (0 dans les 2 882 fonctions prouvées).
- Mise à 1 d'un bit d'un `u16` : `mov.w @(4,r4),r0 ; or #1,r0 ; mov.w r0,@(4,r4)`.
- Masque large : `mov.l lit(0x8000000),r0 ; and r0,r1 ; tst r1,r1` (8C0E766E, observé).
- Effacement : `and` avec un littéral `~m`, ou `shlr ; shll` pour `~1` en `-O2` (P3.4).
- **Champs de bits C** (`unsigned x : 3`) : **aucun** dans les sources prouvées. Tous les drapeaux
  du jeu reproduits sont des masques sur des `u16`/`u32` (`game_flags` de `vt8C26C7FC`,
  [24](24-matching.md)).
- **Preuve** : masques **prouvés** (`tobject.cpp`, `entities.cpp`) ; champs de bits : **lacune**.

### P8.7 Locaux, ordre des déclarations et des affectations

- La **dernière** locale déclarée reçoit l'adresse de pile la plus basse (`NjPoint2Col`,
  `G_6x66`, `Vec3` du slot 12 de `vt8C274550`).
- L'ordre des **déclarations** fixe l'attribution des registres ; l'ordre des **affectations** fixe
  l'ordre du code. On peut déclarer une variable et ne l'affecter qu'après un appel
  (`unit_8C1A9F28`).
- Les opérandes d'une addition comptent : `f->off + (unsigned long)base` et `base + f->off`
  diffèrent.
- Un pointeur lu avant un appel est gardé dans un registre conservé (`TextLine *l1 = t->line1;
  window_text_set_string(…); l1->x = …`, `TWindowQuantity`).
- Lecture et écriture d'un même champ : `frame++` est écrit puis **relu** (`mov.l r1,@(48,r4) ;
  mov.l @(48,r4),r1`, 8C259F9A).
- Phase 15 ([70](70-units-8.md)) : `Vec3 dir; SpreadRot rot; Vec3 pos;` place `dir` en +24, `rot`
  en +12, `pos` en +0 (slot 49 de `TItemWpnYasumuraShiki`, 8C25411C) ; dans l'ordre inverse, les
  déplacements +0 et +24 s'échangent.
- Phase 16 ([73](73-units-9.md)) : l'ordre des déclarations a fixé la pile ou les registres dans quatre unités :
  `Vec3f t;` avant `def` (`TCameraModeDebugFree`, `def` en r15+0), `c1, c0, e` (`TObjRoomId`),
  `QuadTex q` en premier (`TWindowEff`), `long i;` avant `BinModel *m` (`TObjDFDemoF`, registres).
- **Preuve** : **prouvé** (`units/vt8C271CEC.cpp`, `units/TItemObjStarAtomizer.cpp`,
  `units/TItemWpnYasumuraShiki.cpp`,
  `units/unit_8C1A9F28.cpp`, `units/TWindowQuantity.cpp`, `floats.cpp`).
- Phase 24 US1 ([105](105-units-17a.md)) : l'ordre a fixé les registres dans huit unités ; les
  écarts restants ont été résolus par recherche exhaustive des permutations (déclarations et
  affectations, jusqu'à 480 variantes) : `float l; float h;` (`unit_8C042144`, fr14/fr15), `long i;
  unsigned long mask; char slot; float best, cx, cy;` (`speech_bubble_alloc_screen_slot`),
  `float dx, dy, dz;` avec `dz` affecté en premier (`bubble_owner_dist_sq_to_player`), locales
  `t, p, n, i, f` de la relocation en ligne (`TRelFileHolder::relocate`), compteur propre à chaque
  boucle `for (long i …)` (`TObjEneBalClaw`).

### P8.8 Une base et des déplacements : une globale structurée

Corollaire de P8.1 : deux globales distinctes ont chacune leur littéral. Quand le code charge
**une seule** adresse et accède à ses voisins par déplacement, la source avait **une** structure
(ou un tableau), pas plusieurs globales.

```text
8c01c234: mov.l  lit(8C42D600),r3 ! game_mode
8c01c236: mov    #3,r0
8c01c238: mov.l  @(12,r3),r1      ! next_sequence  (+0xC)
8c01c23a: mov.l  r1,@(4,r3)       ! next_mode      (+0x4)
8c01c23c: rts
8c01c23e: mov.l  r0,@(16,r3)      ! exit_request   (+0x10)
```

- **Source** : `struct GameMode { long mode, next_mode, return_sequence, next_sequence,
  exit_request; } game_mode;` et `game_mode.f_0008 = 1;`.
- **Lecture** : chercher les littéraux de la zone. Pour 8C42D600 : 19 chargements de la base,
  **aucun** littéral 8C42D604..8C42D610 dans tout le texte du jeu ; tous les accès sont en
  `@(4|8|12|16,Rn)`. Même chose pour 8C42D6A0 (état des manettes : 561 chargements de la base,
  accès jusqu'à +0x110). Une globale isolée au milieu (8C42D648) a son propre littéral.
- **Ghidra** : avec des globales séparées dans `globals.csv`, l'export écrit `next_sequence = …`
  alors que le code est `*(base + 0xC)` ; avec la structure, `game_mode.next_sequence`.
- **Niveau** : `-O2` à `-O4`.
- **Preuve** : **prouvé** (`units/unit_8C17BE60.cpp` écrit `game_mode` +8 et +0xC par la
  structure ; `include/game.h` lit 8C42D6A0 +0x28 et +0x110) ; balayage des littéraux **observé**
  ([43](43-proof-feedback.md) §3).

### P8.9 `a[i] -= x` contre `a[i] = a[i] - x`

L'affectation composée calcule l'adresse de l'élément une fois (`mov r7,r6 ; add r0,r6 ; mov.l
@r6,r0 ; … mov.l r0,@r6`) ; la forme explicite indexe deux fois (`mov.l @(r0,r7),r6 ; … mov.l
r6,@(r0,r7)`). L'image de `PSOV2Encryption::update_stream` (8C038148) a la forme explicite :
`stream[i] = stream[i] - stream[i + 31];`.

- **Flottants** (phase 11) : `pos.x += vel.x * speed;` et `pos.x = vel.x * speed + pos.x;` font
  le même calcul (`fmul ; fadd`, pas de `fmac`), mais pas la même attribution des registres
  d'adresse (r6/r7/r14 contre r7/r14/r6). De même, l'interpolation `a.x += (cible.x - a.x) *
  0.1f;` fixe les registres flottants de `TWindowSubStatus::run_task` (8C191DE8).
- **Preuve** : **prouvé** (`units/PSOV2Encryption.cpp` 8C038148, 8C038194 ;
  `units/TTecBarta_8C0B9A94.cpp` 8C0BA0CC et `units/TWindowSubStatus.cpp` pour les flottants) ;
  **contre-épreuve** `xfail_p11_compound_float.cpp` (forme développée sur les trois axes).

### P8.10 Affectation en chaîne de globales

`state = frame = tick = 0;` charge les trois adresses puis écrit de droite à gauche avec la
constante dans un registre choisi avant les adresses (`mov #0,r6` puis `mov.l r6,@r5` …,
8C184B4C) ; trois affectations séparées inversent l'attribution des registres (`mov #0,r5`).

- **Preuve** : **prouvé** (`units/unit_8C184B4C.cpp` 8C184B4C, 8C184E48).
- **Champs d'un vecteur** (phase 12) : `scale.x = scale.y = scale.z = 1.0f;` écrit `+8`, `+4`
  puis `+0` (`fmov fr0,@r3` sur l'adresse la plus haute d'abord) ; même ordre de droite à gauche.
  **Prouvé** (`units/TItemWpnTessen.cpp` 8C24BABC, 8C24BC68, 8C24BCA4, plug-in R3).
- **Champs flottants d'une classe** (phase 24) : `scale_x = scale_y = scale_z = 0.1f;` écrit +0x23C,
  +0x238 puis +0x234 (`TItemWpnFast` 8C247DCC) ; `a[0] = a[1] = … = 0;` dans un constructeur inline
  de structure fait de même (`TWindowSetLevelUp` 8C226D40). **Prouvé** (`units/TItemWpnFast.cpp`,
  `units/TWindowSetLevelUp.cpp`, [106](106-units-17b.md)).

### P8.11 `char` et `signed char` ne se partagent pas une lecture

Après `if (*s == '\t' …)`, la copie `*d = *s` réutilise l'octet déjà chargé ; l'image le relit
(`mov.b @r4,r0 ; mov.b r0,@r14`, 8C18F046). Le relire en `signed char` (`*d = *(signed char *)s`)
reproduit l'image : mwshc ne fusionne pas deux lectures de types différents. Un test
`(*(unsigned char *)d & 0xE0)` donne de même `mov.b ; extu.b ; extu.b` (lecture u8 puis
promotion). L'écriture d'origine (types des pointeurs) reste incertaine.

- **Preuve** : **prouvé** (`units/unit_8C18EFA0.cpp` 8C18EFFC).

### P8.12 Extension d'un u16 rendu par une fonction inline

`unsigned short read_u16() { … return v; }` inliné, puis passé à un paramètre `unsigned short`,
donne `mov.w @r15,r0 ; … extu.w r0,r0 ; mov r0,r4` (extension de la valeur rendue, puis copie) ;
la même valeur passée à un paramètre `long` donne `extu.w r0,r4`.

- **Preuve** : **prouvé** (`units/TSetEvtDestroy.cpp` 8C187CC0).

### P8.13 Affectation dans la condition et relecture du champ

`if ((particle = TParticleCtrl_create(&pos, 0x134)) != 0) TParticleCtrl_or_flags(particle, 0x40);`
teste r0 (`tst r0,r0 ; bt.s ; mov.l r0,@(48,r1)`) ; `particle = … ; if (particle)` relit le
champ (`mov.l @(48,r0),r4 ; tst r4,r4`) dans une unité en `-O4` où `this` est sur la pile (P3.5).

- **Preuve** : **prouvé** (`units/TObjDFTenchuFuru.cpp` 8C21B388).

### P8.14 `add #0,r0` après un appel : premier élément pris par un accesseur inline

```text
8c026366: jsr    @r0              ! action_palette_get_page(pal, *pal)
8c026368: mov    r14,r4
8c02636a: add    #0,r0            ! &page->e[0] : déplacement nul gardé
8c02636c: mov.b  @(1,r0),r0       ! ->kind (+1)
```

- **Source** : un accesseur inline qui rend l'adresse d'un élément d'indice constant nul,
  `PalEntry *cur_entry(long i) { … return &get_page(pal, *pal)->e[i]; }` appelé avec `i = 0`.
  mwshc garde l'addition du déplacement nul au lieu de la replier.
- **Niveau** : `-O4`.
- **Ghidra** : l'`add #0` disparaît (`*(char *)(iVar + 1)`) ; seul le désassemblage le montre.
- **Preuve** : **essai** (phase 12, lecteur K ; source de P7.10 « deux `return 0` ») : `add #0,r0`
  reproduit à l'identique après le `jsr`. Observé en 8C02636A.

### P8.15 Copies répétées d'un même vecteur : adresses gardées dans des pointeurs locaux

```text
8c11f960: mov.l  @r15,r3          ! this (sur la pile, constructeur inline, P3.5)
8c11f962: mov.l  lit(0x164),r0
8c11f964: mov    r3,r1
8c11f966: add    #60,r3           ! r3 = &pos (+0x3C), gardé pour les quatre copies
8c11f968: add    r0,r1            ! r1 = &f_0164, gardé pour la 1re et la 3e copie
8c11f96c: mov.l  @r3,r12 …        ! *r1 = *r3 ; f_0158 = *r3 ; *r1 = *r3 ; f_0048 = *r3
```

- **Source** : deux pointeurs locaux, **déclarés dans cet ordre** :
  `Vec3 *h = &f_0164; Vec3 *p = &pos; *h = *p; f_0158 = *p; *h = *p; f_0048 = *p;`.
  Écrire `f_0164 = pos` (ou une référence, ou un accesseur inline) recalcule `this + 0x3C`
  depuis la pile à chaque copie ; `p` seul (sans `h`) recalcule `this + 0x164` ; l'ordre inverse
  des déclarations (`p` puis `h`) donne d'autres registres.
- **Niveau** : `-O4`, constructeur inline sous `#pragma inline_depth(2)` (P3.9).
- **Compilateur** : plug-in R3 du 2 juin seulement (mars et mai : écarts de 18 à 22 octets).
- **Preuve** : **prouvé** (`families_p12_r3ide.cpp`, 37 créations de PNJ, représentant
  `TObjNpcMaleTall_create` 8C11F8FC, [52](52-units-5.md)).

### P8.16 Globale initialisée de `.data` lue comme une constante par Ghidra

```text
8c23d640: mov.l  lit(8C345F78),r3 ! enregistrement de la memoire flash (.data, reecrit au demarrage)
8c23d642: mov.l  lit(0x4E31),r1   ! etiquette 'N1'
8c23d644: mov.w  @(20,r3),r0      ! tag_n1 (+0x14) : mov.w @(disp,Rn) ne charge que r0
8c23d646: extu.w r0,r0
8c23d648: cmp/eq r1,r0
8c23d64a: bf     8c23d650
8c23d64c: rts
8c23d64e: mov.l  @(24,r3),r0      ! n1 (+0x18)
8c23d650: mov    #0,r0
8c23d652: rts
```

- **Source** : un accesseur sur une structure globale initialisée, réécrite à l'exécution
  (`flash_reg_load` la remplit depuis la partition 7 de la mémoire flash) :
  `long get_n1() { if (flash_reg.tag_n1 == 0x4E31) return flash_reg.n1; return 0; }`.
- **Variante** : à déplacement nul (`tag_mt`, 8C23D5E0) mwshc charge la constante dans **r0** et
  le champ par `mov.w @r3,r1 ; extu.w r1,r1`, puis `cmp/eq r0,r1` : seul `mov.w @(disp,Rn)` est
  limité à r0.
- **Ghidra** : la valeur initiale de `.data` (`5331544D…` en 8C345F78) est prise pour une
  constante. Quand l'étiquette initiale vaut déjà la valeur testée, le corps devient
  `return 0xXXXXXXXX;` (8C23D640, 8C23D660 : `return _DAT_8c345f94`) et le test disparaît ; les
  accesseurs voisins dont l'étiquette initiale diffère (8C23D600, 8C23D620) gardent le test. Lire le
  désassemblage avant de conclure qu'une fonction rend une constante.
- **Niveau** : `-O4`.
- **Preuve** : **essai** `MATCH` (phase 13, lecteur N) sur 8C23D5E0, 8C23D600 et 8C23D640
  (32 octets chacun, relocation de `flash_reg` vérifiée), avec la source ci-dessus et la structure
  `{ u16 tag_mt, tag_s1, tag_s2, pad; long mt, s1, s2; u16 tag_n1, tag_n2; long n1, n2; }`.
  Ces fonctions sont dans l'îlot `shc_misc_8C23C698` de `source-layout.csv` : la partie
  8C23CA08..8C23E32F de l'îlot (TFontSmallLobby, TAdIspSelect, écrans 8C2844D8 / 8C2844F4,
  enregistrement de la flash) est du code mwshc du jeu (aucun `bsr`, `mov.w @(disp,pc)` ni
  début ≡ 2 mod 4 ; notes du lecteur N de la phase 13).

### P8.17 Argument chargé dans le délai d'un `bt.s` : lu avant le test

```text
8c175c7c: mov.l  @(32,r13),r1     ! w = this->wpn
8c175c7e: mov.l  lit(0x1D4),r0
8c175c80: mov.l  @(r0,r1),r14     ! model = w->model
8c175c82: tst    r14,r14
8c175c84: bt.s   fin
8c175c86: mov.l  @(40,r1),r4      ! argument du premier appel, chargé même si model est nul
8c175c88: mov.l  lit(set_texture_if_present),r0 ; jsr @r0 ; nop
```

- **Source** : la valeur est lue dans une locale **avant** le `if` : `void *model = w->model; void
  *tex = w->texlist; if (model) { set_texture_if_present(tex); … }` (l'ordre des deux déclarations
  est indifférent). Écrite dans l'appel (`set_texture_if_present(w->texlist)`), mwshc charge r4
  après le test (`bt` puis `jsr ; mov.l @(40,r1),r4`) ; `if ((model = w->model) != 0)` aussi.
- **Lecture** : un chargement en délai de `bt.s`/`bf.s` vers r4..r7, utilisé seulement dans la
  branche, vient d'une lecture hoistée par le source, pas de l'ordonnanceur.
- **Niveau** : `-O4`, plug-in R3 (`render` de la balle de `TItemWpnSpreadGunB`).
- **Mot de drapeaux** (phase 15, [70](70-units-8.md)) : `bf.s autre ; mov.l @r3,r1` puis `and #8`
  dans les deux branches (slot 53 de `TItemWpnBerlaCanon`, 8C245644) vient de `unsigned long fl =
  o->evalflags;` avant `if (f_0234 == 1)`, chaque branche réécrivant `o->evalflags = fl & ~8` ou
  `fl | 8`. Avec `o->evalflags &= ~8` dans les branches, mwshc relit le mot dans chacune (les trois
  builds).
- **Preuve** : **prouvé** (`units/TItemWpnSpreadGunB.cpp` 8C175C74, phase 13, [57](57-units-6.md) ;
  `units/TItemWpnBerlaCanon.cpp` 8C245644, phase 15).

### P8.18 Ordre des instructions autour d'une écriture qui peut faire alias

- **Calcul flottant avant l'écriture entière** : `step = total - (dist - 25.0f); frames = 0;`
  correspond (`TBoss1DragonEffBullet::run_task`, 8C07C230). Dans l'ordre inverse, l'écriture de
  `frames` peut toucher `total` ou `dist` pour mwshc : il relit les champs (cf. P8.13).
- **Affectation en chaîne sur un même champ** : `c[0].a = c[0].a = x;` donne **deux** écritures de
  la même valeur calculée une fois (`TEffVoloptCageLaser`, 8C176F40) ; complète P8.10.
- **Champ passé directement** : `f(cmd->floor)` au lieu d'une locale `long floor = cmd->floor;`
  fixe l'ordre des registres (`subcommand_handlers_8C09EEB4`).
- **`c = c->child;` avant `njPushMatrixEx()`** : l'écriture passe dans le délai du `jsr`
  (`TODoorCave01::draw_part`, 8C132BEC, plug-in R3).
- **Niveau** : `-O4`, mars et plug-in R3.
- **Ghidra** : rien ; l'ordre affiché est celui de l'image.
- **Preuve** : **prouvé** (fichiers cités, phase 16, [73](73-units-9.md)).

### P8.19 Tableau d'un objet adressé par décalage brut : `(base + K) + i*4`

```text
8c08c768: mov    r3,r0
8c08c76a: shll2  r0               ! i * 4
8c08c76c: mov.l  @r1,r13          ! objet (globale relue)
8c08c770: mov.l  @(r0,r6),r5      ! new_entry.work[i]
8c08c772: add    r7,r13           ! objet + 0x88 (r7 = lit(0x88) sorti de la boucle)
8c08c774: mov.l  r5,@(r0,r13)
```

- **Source** : `((long *)((char *)obj + 0x88))[i] = new_entry.work[i];`. Avec un membre tableau
  (`((SetObj *)obj)->work[i]`) ou `*(o->work + i)`, mwshc ajoute d'abord `i * 4` puis le
  déplacement (`add r0,r13 ; mov r7,r0 ; mov.l r5,@(r0,r13)`). Le code d'origine écrit donc
  l'adresse du champ à la main (objet d'un type inconnu de l'éditeur).
- **Niveau** : `-O4`, plug-in R3 (fichier entier).
- **Preuve** : **prouvé** (`units/TGroupSetEditor.cpp` 8C08C6D0, `units/TGroupEnemySetEditor.cpp`
  8C08ECA8, flottants en +0x370) ; la forme à membre tableau échoue (essai, phase 17,
  [78](78-units-10.md)).

### P8.20 Locaux d'une boucle de chargement : ordre de déclaration et bloc d'erreur

- **Registres sauvegardés** : dans `Command_Load` (8C08D580), l'image donne `n` → r14, entrée → r13,
  source → r12, indice → r11 ; seule la déclaration groupée `long n; SetEntry *e; SetEntry *src;
  long i;` en tête de fonction (puis les affectations) le reproduit. Complète P8.7.
- **Bloc d'erreur en fin de boucle** : `e = find_free_entry(); if (e) { … } else { debug_printf(…);
  return; }` place l'erreur après la boucle (`bt.s erreur`) ; `if (!e) { …; return; }` la place
  en tête du corps.
- **Prouvé** (`units/TGroupSetEditor.cpp` 8C08D580 et 8C08D6DC, `units/TGroupEnemySetEditor.cpp`
  8C08FC54 et 8C08FDA0) ; ordres trouvés par permutation automatique (phase 17,
  [78](78-units-10.md)).

### P8.21 Tableau local initialisé : la copie du gabarit se fait à la déclaration

- **Symptôme** : au milieu d'une suite d'appels, `mov.l lit(@N),r0 ; mov.l @r0,r3 ; mov.l
  @(4,r0),r1 ; mov.l r3,@r15 …` (copie d'un gabarit de `.data` sur la pile) juste avant le premier
  usage du tableau.
- **Source** : `const char *onoff[2] = { "OFF", "ON" };` déclaré **juste avant**
  `njPrint(…, "AUTO:%s", onoff[auto_mode])` (`TParticleEditor::debug_print`, 8C0A8988, après
  35 `njPrintC`). Déclaré en tête de fonction, la copie passe en tête : DIFF de 623 octets.
  Même chose pour la table de 11 pointeurs de membres de `draw_rows` (8C0A8780, copie de 11 × 12
  octets puis appels par `__ptmf_scall`) et le tableau `long b[7]` de `print_row10` (8C0A9528).
- **Relocations** : les gabarits sont des symboles du compilateur (`@117`…`@128`, `@156`, `@302`) ;
  `// @sym 8C30F944 @156` les vérifie (sinon `mw_compare` les masque : « 5/6 relocs checked »).
  Leurs numéros dépendent du fichier : relever les nouveaux après toute modification
  (`sh-elf-objdump -r`), comme `sel$N` (P4.17).
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/TParticleEditor.cpp`, phase 18, [80](80-units-11.md)) ; forme en
  tête de fonction : **essai**.

### P8.22 Incrément d'un champ (`x++` puis relecture) : la forme dépend du déplacement

```text
déplacement < 0x80        : mov r4,r5 ; add #k,r5 ; mov.l @r5,r3 ; mov #k,r0 ; add #1,r3 ;
                            mov.l r3,@(r0,r4) ; mov.l @r5,r3          (pointeur pour lire)
0x80 <= déplacement < 0x100 : mov.l lit(k),r0 ; mov.l @(r0,r4),r3 ; add #1,r3 ; mov.l r3,@(r0,r4)
déplacement >= 0x100        : mov.l lit(k),r0 ; mov r4,r5 ; add r0,r5 ; …  (pointeur de nouveau)
```

- **Source** : `s->c++; if (s->c >= lim) s->c = 0;` (essai sur une structure à champs en +0x40,
  +0x90, +0xD0, +0x120, build de mars). La forme `< 0x80` est celle de `pat++` dans
  `TParticleEditor::update_editor` (8C0A8346, +0x74).
- **Écart** : `TFogEditor::edit_table_scroll` (8C116FBC) incrémente un champ en +0xD0 avec la
  forme « pointeur » ; mwshc donne la forme directe pour +0xD0 dans toutes les écritures essayées (§9).
- **Preuve** : **essai** (micro-fichier non versionné, phase 18, [80](80-units-11.md)) ;
  **observé** pour l'écart.

### P8.23 Champ d'un tableau global de structures : `lit(T) ; add #k` avant l'indice (globale décalée de k)

```text
8c10bf28: mov     #40,r3
8c10bf2a: mul.l   r3,r0            ! modele * 0x28
8c10bf2c: sts     macl,r0
8c10bf30: mov.l   lit(8C317898),r4 ! base du tableau (relocation sur T)
8c10bf34: add     #2,r4            ! + deplacement du champ
8c10bf36: mov.w   @(r0,r4),r0      ! T[modele].level
```

- **Source** : `T[i].champ` sur un tableau global de structures (`extern S T[64];`). mwshc charge la
  base de `T` (la relocation porte sur `T`, pas sur `T + k`), ajoute le déplacement du champ par
  `add #k`, puis lit en `@(r0,rN)` avec l'indice × la taille. Le même accès écrit à la main
  (`*(u16 *)((char *)T + 2 + i * 0x28)`) donne `add r0,r4 ; mov.w @(2,r4),r0` : la forme de
  l'image est celle du membre.
- **Piège** : Ghidra calcule l'adresse effective `T + k` et y crée la globale. Une globale nommée
  à `T + k` (adresse non alignée sur la taille de l'entrée) est souvent la base `T` d'un tableau
  de structures. Exemple : `npc_ai_params_table` était en 8C31789A au lieu de 8C317898
  (phase 19, [85](85-dumps-audit.md)).
- **Niveau** : `-O4` (essai). En `-O2`, la même source donne `add r1,r4 ; mov.w @(2,r4),r0` (base
  ajoutée à l'indice, déplacement dans l'instruction) : la forme `add #k` avant `@(r0,rN)` indique
  `-O4`. Dans les deux cas, la relocation porte sur `T`.
- **Preuve** : **essai** (micro-fichier non versionné, phase 19 : `struct S { unsigned short a;
  unsigned short level; long w[9]; }; extern S T[64]; int f(int m, int d) { return T[m].level +
  d * 25; }` → `mov.l lit(_T) ; add #2 ; mov.w @(r0,r1)`, relocation `R_SH_DIR32 _T`) ;
  **observé** en 8C10BF30 (`npc_player_char_release_and_load_inventory`).
- **Complément (phase 20)** : quand l'image ajoute le déplacement **après** l'indice, prendre
  d'abord l'adresse de l'élément : `LevelEntry *e = &tab[c][i]; … e->champ` (8C1A7808,
  `units/player_8C1A7808.cpp`, [91](91-units-13.md)). `tab[c][i].champ` donne la forme `add #k`
  avant l'indice décrite ci-dessus.

### P8.24 Membre d'un sous-objet d'une globale : le déplacement chargé avant l'adresse

```text
8c28d700: mov.l   lit(0x3C0),r4     ! deplacement d'abord
8c28d704: mov.l   lit(&g),r0
8c28d706: add     r0,r4             ! r4 = 0x3C0 + &g
8c28d70e: mov.l   lit(&g),r4        ! membre suivant : base d'abord
8c28d710: mov.l   lit(0x3E4),r0
```

- **Source** : deux objets membres (constructeur hors ligne) regroupés dans un **sous-objet** d'une
  globale : `struct G { … ; struct { ActionPalette a; ActionPalette b; } pals; };` (+0x3C0). Le
  premier membre du sous-objet est adressé « déplacement + base », le second « base + déplacement ».
  Déclarés directement dans `G`, les deux membres donnent « base + déplacement » (ordre du pool
  inversé).
- **Lève** le blocage du `__sinit` de `unit_8C10BEB8` (8C28DB28, phase 14) ; même corps en 8C28D6FC.
- **Preuve** : **prouvé** (`sinit_unit_8C10BEB8.cpp`, `sinit_gap_8C28D6FC.cpp`, phase 19,
  [87](87-units-12.md)).

### P8.25 Indice `(long)(u16 + k)` : `add #k` avant `shll2`, pas `add #4k` sur la base

- **Symptôme** : `extu.w r3,r0 ; add #19,r0 ; shll2 r0 ; mov.l @(r0,r3),r4` (indice décalé puis
  multiplié) au lieu de `shll2 r0 ; add #76,r3`.
- **Source** : `table[(long)(v + 0x13)]` avec `v` `unsigned short`. Les écritures `table[v + 0x13]`,
  `(table + 0x13)[v]` et `table[(unsigned long)v + 0x13]` replient le décalage dans la base.
- **Preuve** : **prouvé** (`units/palette_help_build_text.cpp`, 8C190A84, phase 19,
  [87](87-units-12.md)).

---

### P8.26 Indice `(long)(i + k)` avec `i` long : même effet que P8.25

- **Symptôme** : `mov r14,r3 ; add r13,r3 ; … ; shll2 r3 ; mov.l @(r0,r3),r5` (constante k gardée dans
  r13, ajoutée avant le décalage) au lieu de `shll2` puis `add #4k` sur la base.
- **Source** : `language_text[11][(long)(i + 0x123)]` (ou un indice passé en paramètre d'une inline,
  ou une variable locale `long d = drive + 0x23;`). `language_text[11][i + 0x123]` replie `4k` dans la
  base.
- **Preuve** : **prouvé** (`units/symbol_chat_8C21F6A8.cpp` 8C21F6C8 ; `units/TAdVmuSaveCheck.cpp`
  `run_task`, inline `vmu_text`, phase 21) ; complément de P8.25.

---

### P8.27 Argument lu avant l'appel qui donne l'argument suivant : `mov.l @(k,r1),r14` dans le délai

```text
mov.l @r0,r0 ; add #112,r0 ; mov.l @r0,r1      ! language_text[28]
mov.l lit(isp_config_get_phone_number),r0
jsr   @r0
mov.l @(12,r1),r14                              ! format [28][3] lu AVANT l'appel, gardé en r14
mov.l r0,@-r15 ; mov.l r14,@-r15 ; … jsr sprintf
```

- **Source** : `{ char *fmt = language_text[28][3]; sprintf(dst, fmt, isp_config_get_phone_number(0, 0)); }`.
  Écrit dans l'appel, mwshc appelle d'abord puis lit le format ; une fonction inline intermédiaire ne
  change rien.
- **Voisin** : un pointeur de champ gardé dans r4 après une écriture (`m->state &= ~2; if (m->label) …`
  sans relire `this->menu`) vient d'une fonction inline qui prend le pointeur (`menu_unvalidate(m)`,
  `TAdIspSelect::run_task` 8C23DE20).
- **Preuve** : **prouvé** (`units/TAdIspSelect.cpp` 8C23DB30, 8C23DE20, plug-in R3, phase 22).

### P8.28 Accesseur inline d'une table : les registres de l'adresse et du résultat s'échangent

```text
8c07d0ea: mov.l  lit(&hamon_object),r3     ! adresse de la destination dans r3
8c07d0f2: mov.l  @(r0,r5),r4              ! m->entry dans r4
8c07d0f4: mov.l  @(56,r4),r4              ! entry[3].object
8c07d0f6: mov.l  r4,@r3
```

- **Source** : `static inline void *bml_object(BinModel *m, long i) { return m->entry[i].object; }` et
  `hamon_object = bml_object(boss1_eff_model, 3);` (`ene_eff_hamon_init_textures` 8C07D0E8). Écrit en
  ligne (`m->entry[3].object`), mwshc échange r3 et r4 (distance 4 ; types, globales définies,
  paramètres fictifs essayés). Même recette pour le constructeur de `TOKeyAncient02` 8C1141C4
  (`model = bml_object(m, 1)`, distance 9 levée).
- **Lecture** : r3/r4 permutés sur un chargement en chaîne de champ d'une globale : essayer un
  accesseur inline avant les permutations de déclarations.
- **Phase 23** : même recette quand la destination est une globale chargée dans r3/r4
  (`TLazerFenceSw`, `TObjLazerFence4`) ; pour un modèle relu dans sa globale :
  `bml_object(TOBarrierEnergy01_model, 0)` au lieu de `m->entry->object` (`TOBarrierEnergy01`,
  [101](101-units-16a.md)).
- **Preuve** : **prouvé** (`units/TEneEffHamon.cpp`, `units/TOKeyAncient02.cpp`, plug-in R3, phase 22).
- **Phase 64** : en méthode inline de la structure du modèle (`m->object(4)`, `m->texlist(4)`), même
  effet pour `model = …` (r6/r7 permutés) et `rock_objects[i] = …` (valeur lue avant la base du
  tableau) ; une inline appelée depuis une autre inline n'est pas dépliée (appel). Prouvé
  (`units/TOBoss4Bird.cpp` 8C1DA7A4, 8C1DB098, 8C1DB638).
- **Phase 73** : constructeur de `TRaderMapCore` (8C1014F4) : trois `models[k].object` lus par
  `bin_model_object(m, k)` ; l'accès direct laisse 24 octets d'écart (les littéraux de l'appel
  suivant passent après la première écriture). `permute.py` ne trouvait qu'avec
  `opt_propagation off` (P8.326). Prouvé (`units/TRaderMapCore.cpp`).

### P8.29 `a += e` relit `a` après le calcul de `e` ; `x = e + a` le garde

- **Symptôme** : le champ est relu (`fmov @r0,fr0`) juste avant le `fadd` final alors qu'il a déjà été
  chargé pour `e` : `cur[0] += (target[0] - cur[0]) / (float)steps;` (`TWindowAddition::animate_rect`
  8C11972C). La forme `cur[0] = (target[0] - cur[0]) / steps + cur[0];` réutilise le registre : DIFF.
- **Variante** : trois valeurs calculées avant d'être rangées (`float x = p->pos.x, y = …, z = …;
  target.x = x; …`) donnent toutes les lectures puis toutes les écritures
  (`TCameraModePad::target_local_player` 8C0A0B8C) ; écrites champ par champ, lectures et écritures
  alternent.
- **Preuve** : **prouvé** (`units/TWindowAddition.cpp`, `units/TCameraModePad.cpp`, phase 22).

### P8.30 Locaux sur la pile : le premier déclaré est à l'adresse la plus haute

- **Source** : `NjsPoint2Col pc; NjsPoint2 pts[2]; unsigned long col[2]; float x;` donnent `pc` en
  +36, `pts` en +20, `col` en +12 et `x` (débordé) en +8 au-dessus des flottants rangés
  (`TWindowBase_draw_outline_segments` 8C0E8A24) ; l'ordre inverse décale toute la trame. Même règle
  pour `Bgra tc; Bgra cc;` de `color_fade_set_target` 8C0F7BF8 (`tc` en +8, `cc` en +4) ; le paramètre
  dont on prend l'adresse (`*(Bgra *)&argb`) est rangé en +0 puis relu (`mov.l r5,@r15 ; mov.l
  @r15,r1`).
- **Ordre des littéraux** : le pool suit l'ordre de la **première référence** dans la source, pas celui
  des écritures, qui peuvent être réordonnées entre globales de types différents
  (`enemy_lookat_camera_reset_params` 8C0871F4 : `dist = 50; angle = 0; f = 0; height = 0;` donne la
  hauteur écrite en premier).
- **Preuve** : **prouvé** (`units/TWindowBase_8C0E8A24.cpp`, `units/TObjEnemy_8C0F7EA4.cpp`,
  `units/TEnemyLookat.cpp`, phase 22 ; `units/TTecZonde.cpp` 8C0BB388 : `Vec3 d0, d1, p0, p1, d2, p2;`
  donne d0 +60, d1 +48, p0 +36, p1 +24, d2 +12, p2 +0, phase 32).

### P8.31 Valeur ou gabarit lu dans une locale avant les écritures

- **Copie de structure** : `Sphere *tpl = tail_spheres; for (…) spheres[i] = *tpl;` donne les
  registres de la copie de l'image (constructeur de `TBoss1DragonEffTail` 8C07C38C) ; écrit
  `spheres[i] = tail_spheres[0]`, l'adresse est recalculée : DIFF.
- **Champ relu** : `long ph = phase;` lu avant les écritures des nœuds (`TObjEZBoneRotPlayer::run_task`
  8C08B938) ; la lecture directe se place après les écritures qui peuvent faire alias (P8.18).
- **Pointeur et position** : `p = buf; p += pos;` en deux instructions et `(pos = g) < K` (la valeur
  testée réutilisée dans le corps) dans `TDemoCtrl` ; `float a = alpha * 0.2f;` calculé tôt fixe
  l'ordre du pool (`TObjCMHexTile::render` 8C09ADF0).
- **Preuve** : **prouvé** (`units/TBoss1DragonEffTail.cpp`, `units/TObjEZBoneRotPlayer.cpp`,
  `units/TDemoCtrl.cpp`, `units/TObjCMHexTile.cpp`, phase 23, [101](101-units-16a.md)).
- **Phase 23 US2** : la forme `p = table; p += i;` (adresse par `add`, pas `@(r0,Rn)`) sert aussi
  aux entrées de sons des armes (`units/unit_8C15838C.cpp`), aux courriers simples
  (`units/unit_8C20A8FC.cpp`), à `TOCakeshopCave01` et à `gap_8C21C85C` ([102](102-units-16b.md)).

### P8.32 Variable réutilisée : sa durée de vie fixe l'ordre des registres conservés

- **Symptôme** : deux valeurs gardées à travers des appels (un compte, puis un objet alloué) prennent
  r13/r14 dans l'image et r14/r13 chez mwshc ; le reste est identique.
- **Source** : la variable naît plus tôt. `long pages = count_used(); pages = (long)njRoundUp((float)pages
  / 7.0f);` au lieu de `long pages = (long)njRoundUp(...)` (constructeur de `TWindowSubComCardList`
  8C207378). Variante : toutes les locales déclarées en tête puis affectées (`darkfalz_type1_is_active`
  8C1AE84C) ; `long a;` sorti de la boucle et un compteur propre `for (long k = 0; …)` pour une
  autre boucle (`boss2_dust_init_offsets` 8C1B0C88).
- **Usage** : si seuls des registres conservés sont permutés, essayer d'avancer ou de reculer la
  naissance de chaque variable (affectation scindée, déclaration en tête, compteur propre).
- **Preuve** : **prouvé** (`units/TWindowSubComCardList.cpp`, `units/darkfalz_8C1AE754.cpp`,
  `units/TObjBoss2Dust.cpp`, phase 23, [102](102-units-16b.md)). Sans effet sur la création de
  `TWindowSubShortCutList` (8C21CE58, §9).
- **Phase 24 US1** ([105](105-units-17a.md)) : une même variable pour deux valeurs successives
  (`res = TmpBufUseReq(…); …; res = psov2_decrypt_prs_decompress_alloc(res, …)`, puis
  `buf = syMalloc(0x800); …; buf = TGStream_load_file_alloc(name)`) donne les registres de
  `MallocLoadFilePrc` 8C1054A0 sauf un dernier échange (§9). Variante sur un paramètre : P8.34.
- **Phase 57** ([160](160-units-53.md)) : toutes les locales déclarées en tête **dans l'ordre des
  registres voulus** (r14 vers le bas) : `long i, c, r; ViewPart *a, *b;` (8C225048, 8C225270) ;
  `long base; long all; long k;` (un seul des six ordres, 8C151D1C) ; `LightQuad *q;` déclaré avant
  les autres (8C0CBFEC).

### P8.33 Parcours d'un tableau de pointeurs : pointeur qui avance, élément relu à chaque usage

- **Symptôme** : boucle `cmp/eq r0,r12 ; bt` (ou `cmp/eq #3,r0`) avec un pointeur qui avance de 4
  (ou 2) et un compteur ; l'élément `*p` est relu (`mov.l @r13,r4`) avant chaque accès.
- **Source** : `p = item_table; for (i = 0; i != item_table_count; i++, p++) { if ((*p)->held)
  continue; … (*p)->type … }` (`TOSwitchItem::run_task` 8C2614D8). Avec une locale `it = *p`,
  mwshc garde l'objet dans un registre ; avec `item_table[i]`, il recalcule `i * 4` : DIFF. Les
  registres de `n`, `p` et `i` suivent l'ordre des déclarations (`long n; TItemObject **p; long i;`).
- **Ordre des incréments** : `for (t = targets, i = 0; i != 3; t++, i++)` donne `add #2` puis
  `add #1` (`TOSwitchTimer` 8C2666D0, 8C2667E0) ; `i < 3` donne `cmp/gt`, pas `cmp/eq #3`.
- **Preuve** : **prouvé** (`units/TOSwitchItem.cpp`, `units/TOSwitchTimer.cpp`, plug-in R3,
  phase 24, [106](106-units-17b.md)).

### P8.34 Paramètre réutilisé pour le résultat d'un appel : un registre conservé partagé

```text
8c0de2a6: mov    r4,r11           ! m (1er paramètre) gardé dans r11
8c0de2b2: jsr    @r0              ! str_after_tab(window_ctrl, text)
8c0de2b6: mov.l  @(4,r11),r13     ! dernière lecture de m
8c0de2be: mov    r0,r11           ! le texte prend le registre de m
```

- **Source** : `text = window_ctrl->str_after_tab(text);` (le paramètre `char *text` reçoit le
  résultat) puis `id = m->guild_card;`. Avec une nouvelle locale `char *t`, mwshc donne au
  résultat un autre registre conservé et décale les autres (r12/r14) : DIFF.
- **Usage** : variante de P8.32 ; quand un registre conservé porte successivement un paramètre et
  un résultat d'appel, essayer d'écrire le résultat dans le paramètre lui-même.
- **Preuve** : **prouvé** (`units/unit_8C0DDF9C.cpp` 8C0DE29C, plug-in R3, phase 24,
  [105](105-units-17a.md)).

### P8.35 Copie d'une locale de pile juste après l'appel qui la remplit

```text
8c10533e: mov.l  lit(MallocLoadFilePrc),r0
8c105340: jsr    @r0
8c105342: mov    r15,r5           ! &size
8c10534e: jsr    @r0              ! obj_heap->heap_alloc(0x40)
8c105350: mov.l  @r15,r13         ! size relue dans le délai, avant le new
```

- **Source** : `unsigned long size; char *data = MallocLoadFilePrc(name, &size); unsigned long n =
  size; TRelFileHolder *h = new …; h->size = n;`. Sans la copie, mwshc relit `@r15` après le
  constructeur et garde un registre conservé de moins : DIFF (prologue).
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/TRelFileHolder.cpp` 8C105330, 8C1053C0, phase 24,
  [105](105-units-17a.md)).

### P8.36 `p = base; p += i;` : base dans le registre d'argument, produit ajouté ensuite

```text
image (p = tab; p += i)   : mov.l lit(tab),r4 ; … ; jsr @r1 ; add r0,r4      ! r0 = i * 0xBC
mwshc (&tab[i])           : mov.l lit(tab),r3 ; add r3,r0 ; jsr @r1 ; mov r0,r4
```

- **Source** : `UserSearchResult *r; r = user_search_results; r += i; user_search_result_fill(r, p);`
  (8C2183A4). `&tab[i]`, `tab + i`, l'accesseur inline `user_search_result_get(i)` ou une locale
  initialisée par `&tab[i]` additionnent dans l'autre sens (base ajoutée au produit) : DIFF.
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/unit_8C217FD0.cpp` 8C2183A4, phase 26, [112](112-units-19.md)) ;
  essai : la même forme fait aussi correspondre `user_search_result_remove_at` 8C217F8C (déjà
  prouvée dans `units/user_search_result_remove.cpp`).

### P8.37 Tableau membre indexé : l'image ajoute l'indice à la base puis le déplacement du tableau

```text
image   : mov r4,r3 ; shll2 r0 (indice) ; add r0,r4 ; mov r4,r3 ; add #72,r3 ; mov.l @r3,…   ! (s + i * 4) + 0x48
mwshc   : mov r4,r3 ; add #72,r3 ; … ; shll2 r1 ; add r1,r3                                  ! (s + 0x48) + i * 4
```

- **Source** : `((unsigned long *)s + i)[18]` (mot 18 + i de la structure) au lieu de
  `s->flags[i]` (tableau en +0x48) : 8C185568, 8C185628, 8C1856F8 correspondent.
- **Limite** : dans les boucles (8C185740, 8C1853C4, 8C185814), l'image garde ce calcul pour les
  tableaux de paires (+0x78, et +8 depuis base + 0x90) et ne sort pas `s + déplacement` de la boucle ;
  mwshc le sort : DIFF (pointeur `char *` + déplacement : registres encore permutés). Même
  famille que le blocage de `TAdPSOPlay` 8C266354 (`(indice + 8) * 4`).
- **Niveau** : `-O4`, plug-in R3 (les trois builds et `-O2`/`-O3` donnent le même écart).
- **Preuve** : **prouvé** pour la forme scalaire (`units/subcommand_handlers_8C1853C4.cpp`
  8C185568, phase 26, [112](112-units-19.md)) ; boucles **observé, non résolu**.

### P8.38 Structure de caractères : copie octet par octet ; un mot dans la structure rend la copie par mots

- **Symptôme** : l'image copie une structure de 0x64 octets par `mov.l @r3+` (boucle `dt` de 12
  paires et un mot) ; mwshc par `mov.b @r3+` si la structure ne contient que des `char[]`.
- **Source** : déclarer les champs alignés (`long f_0000[0x44 / 4]; char name[0x10]; long
  f_0054[4];`) : l'alignement de la structure (4) fixe la largeur de la copie.
- **Preuve** : **prouvé** (`units/unit_8C217FD0.cpp` 8C217FD0, 8C21823C, phase 26).

### P8.39 Champ d'un élément de tableau de structures : `add #k1 ; add #k2` non replié

```text
image : mov.l @(r0,r13),r3 ; … ; add #44,r3 ; add #8,r3 ; fmov fr1,@r3      ! sphère 1, mot +8
mwshc : add #52,r3                                                            ! spheres[1].radius
```

- **Source** : `*(float *)((char *)&spheres[1] + 8) = …` (8C0F4380). `spheres[1].param[1]`,
  `(spheres + 1)->…` et `(&spheres[1].y)[1]` replient en `add #52`. Les deux autres écritures de la
  fonction (`spheres[0].y`, `spheres[1].y`) sont repliées dans l'image (`add #4`, `add #48`).
- **Preuve** : **prouvé** (`units/TObjEneRe7BeruraPunch.cpp` 8C0F4380, phase 26).

### P8.40 Borne calculée, puis `n < x` : le membre est relu après la borne

```text
fadd fr1,fr2 ; fmov fr2,@r1           ! frame += 4
mov.l @(4,r0),r0 ; add #-1,r0 ; float fpul,fr1 ; (correction non signée)
fmov @r0,fr0 ; fcmp/gt fr1,fr0        ! frame relu en mémoire
```

- **Source** : `frame += 4.0f; n = (float)(m->nbFrame - 1); if (n < frame) frame = 0.0f;`. Écrit
  `if (frame > n)`, mwshc garde `frame` dans un registre (`fcmp/gt fr1,fr2`, sans relecture).
- **Preuve** : **prouvé** (`units/TObjWarpLobby.cpp` 8C1A29DC, `units/TObjGoalWarpAncient.cpp`
  8C157CCC et 8C158120, phase 27).

### P8.41 Appel enveloppé dans une fonction inline : ordre d'évaluation des arguments

```text
image : mov.l lit(model),r0 ; mov.l lit(0xE8),r1 ; mov.l @r0,r3 ; add r1,r14 ; fmov @r14,fr4
        mov.l lit(0x430),r0 ; mov.l lit(njCnkSimpleDrawMotion),r1 ; … ; mov.l @(4,r0),r5   ! motion
        mov.l lit(0x42C),r0 ; … ; jsr @r1 ; mov.l @(8,r0),r4                               ! objet
mwshc : adresse de la fonction chargée d'abord, objet évalué avant la motion
```

- **Source** : appel direct `njCnkSimpleDrawMotion(m->entry->object, m->motion->motion, frame)` :
  l'adresse de l'appelé sort en premier. Passé par une fonction inline
  `draw(NjMotion *mo, NjObject *o, float f) { njCnkSimpleDrawMotion(o, mo, f); }`, le flottant est
  évalué d'abord, puis les arguments entiers dans l'ordre des paramètres de l'inline, et l'adresse
  de l'appelé en dernier. Forme de compromis : l'ordre des paramètres de l'inline d'origine est
  inconnu ; seul l'ordre « motion puis objet » correspond.
- **Preuve** : **prouvé** (`units/TObjDoaEx01.cpp` 8C256594, phase 27). Même appel direct prouvé
  ailleurs (`units/TObjWarpLobby.cpp` 8C1A2B48) : l'enveloppe n'est donc pas générale.

### P8.42 `(*p += k) > c` : valeur de l'affectation, sans relecture

```text
fmov @r1,fr1 ; fadd fr0,fr1 ; fmov fr1,@r1 ; fmov @r0,fr0 ; fcmp/gt fr0,fr1
```

- **Source** : `if ((*s += 0.26666668f) > 9.0f) *s = 9.0f;`. Écrit en deux instructions
  (`*s += k; if (*s > c)`), mwshc relit `*s` après l'écriture (`fmov @r1,fr1`). Même effet pour un
  pointeur : `if ((p = f()) != 0)` range le résultat dans le délai du `bt.s`/`bf.s` (P8.13).
- **Preuve** : **prouvé** (`units/TObjDFBeamCursor.cpp` 8C21B888 et 8C21B740, phase 27).

### P8.43 Même masque répété : constante puis décalages

```text
sub r3,r11 ; extu.w r11,r0 ; and r1,r0 ; tst r0,r0      ! r1 = 0xFFFFFFFC
sub r3,r12 ; extu.w r12,r0 ; shlr2 r0 ; shll2 r0 ; tst r0,r0
```

- **Source** : `a -= local_slot; if (a & ~3) a += 4; b -= local_slot; if (b & ~3) b += 4;` (`a`, `b`
  `unsigned short`). La même expression donne une constante la première fois, des décalages la
  seconde ; `b & 0xFFFC` ou `b >= 4` ne correspondent pas.
- **Preuve** : **prouvé** (`units/TWindowEffectParty.cpp` 8C22B454, phase 27).

### P8.44 Indice `(unsigned long)(i + 1)` : le `+ 1` reste avant le décalage

```text
mov r13,r0 ; add #1,r0 ; mov.l @(48,r10),r1 ; shll2 r0 ; mov.l @(r0,r1),r14
```

- **Source** : `parts[(unsigned long)(slot + 1)]`. `parts[slot + 1]` donne `shll2` puis `add #4` sur la
  base ; `(short)(slot + 1)` est faux ; `*(T **)((char *)parts + (slot + 1) * 4)` correspond aussi.
- **Preuve** : **prouvé** (`units/TWindowSubMagPhoton.cpp` 8C23B99C, phase 28).
- **Indice double** (phase 34) : `t[i << 1]` (`shll ; shll2`, au lieu de `shll2 ; shll` pour
  `t[i * 2]`) et `t[(unsigned long)((i << 1) + 1)]` (`shll ; add #1 ; shll2`) ; `(i << 1) + 1` ou
  `| 1` sans transtypage replient le `+ 1` : DIFF (`net_mode_select_fit_description` 8C0EC3E8,
  `units/TAdNetModeSelect.cpp`).

### P8.45 Paramètre `unsigned short` : `extu.w` dans le registre d'argument

```text
mov.w @(r0,r14),r4 ; extu.w r4,r4 ; extu.w r4,r3 ; cmp/hi r3,r1 ; bf … ; jsr @f   ! f(r4)
```

- **Source** : `if (id < 0x100) f(id);` avec `id` champ `unsigned short` et **`f(unsigned short)`**.
  Avec `f(long)`, la valeur comparée va dans r4 et la copie dans r3 (registres échangés) ; une
  locale, un accesseur inline ou un argument accesseur ne corrigent pas.
- **Phase 29** : même règle pour une fonction de création appelée avec deux champs `unsigned short`
  (`TOSwitchAttackSub_create(this, cancel_id, switch_id, …)`) : avec des paramètres `long`, chaque
  champ reçoit deux `extu.w` (`mov.w ; extu.w r0,r0 ; extu.w r0,r5`) et la fonction grossit de 4
  octets ; avec `unsigned short`, un seul. Inversement, un champ lu par `mov.w` **sans** `extu.w`
  avant l'appel (`TOSwitchAttackSub::run_task` 8C2645A8) correspond à un champ `unsigned short` passé
  à un paramètre `unsigned short` ; un champ `short` passé à un paramètre `long` ajoute `exts.w`
  dans le délai.
- **Preuve** : **prouvé** (`units/TODummyKeyCave01.cpp` 8C263728 et 8C2639E8, phase 28 ;
  `units/TOSwitchAttack.cpp` 8C263E68 et 8C2645A8, phase 29).

### P8.46 Mot haut signé : `(unsigned short)(short)(x >> 16)` avec `long x`

```text
mov.l @(r0,r14),r3 ; shlr16 r3 ; exts.w r3,r3 ; extu.w r3,r3 ; mov.l r3,@(r0,r14)
```

- **Source** : champ `long x` (paramètre de pose) ; `(unsigned short)(short)(x >> 16)`. Avec
  `unsigned long x`, l'`exts.w` disparaît (simplifié).
- **Preuve** : **prouvé** (`units/TODummyKeyCave01.cpp` 8C2639E8, phase 28).

### P8.47 Affectation en chaîne : écritures en ordre inverse

```text
fmov fr1,@(+0xAC) ; fmov fr1,@(+0xA8) ; fmov fr1,@(+0xA4) ; fmov fr1,@(+0xA0)
fmov fr0,@(+0xB8) ; fmov fr0,@(+0xB4) ; fmov fr0,@(+0xB0)
```

- **Source** : `color[0] = color[1] = color[2] = color[3] = 1.0f; v.x = v.y = v.z = 0.0f;` (dans un
  constructeur inline). L'élément le plus à droite est écrit en premier.
- **Phase 29** : `float *z = &scale.z; *z += 0.1f; scale.x = scale.y = *z;` lit `*z` **une** fois et
  l'écrit en +0x70 puis +0x6C ; deux affectations séparées relisent `*z` avant chaque écriture
  (`TEffFreeze::update_grow` 8C178B10).
- **Preuve** : **prouvé** (`units/TODummyKeyCave01.cpp` 8C263648, phase 28).

### P8.48 Sous-expression répétée plutôt qu'une variable

- **Séquence** : `mov r14,r10 ; and r3,r10 ; mov r10,r8 ; or r0,r8 …` puis, plus loin, `or r0,r10 …` :
  le masque calculé une fois sert aux deux couleurs, et le second résultat réutilise son registre.
- **Source** : `c1 = (color & 0xFF000000) | r | g | b; … c2 = (color & 0xFF000000) | r | g | b;`. Une
  variable `alpha` donne les mêmes instructions avec d'autres registres (720 ordres de déclaration
  essayés sans succès).
- **Preuve** : **prouvé** (`units/unit_8C228248.cpp` 8C2282A4, phase 28).
- **Champ relu plutôt qu'une locale** (phase 34) : `if (n->frame < 5) return; if (n->frame >= 20)
  return; … (float)(n->frame - 5) …` garde le champ dans r3 (`mov.l @(48,r4),r3`) ; la locale
  `long f = n->frame;` le met dans r6 et décale tout le corps (`TDuelEffectNumber_draw_hold`
  8C25A124, `units/TDuelEffectString.cpp`). Même chose pour une somme de deux globales calculée en
  tête (`long n = a + b;` avant le test, 8C0E9508 `units/TAdVmuSpace.cpp`) : là, la locale est
  nécessaire, l'expression écrite deux fois dans les branches donne un autre ordre.

### P8.49 Une variable de boucle par branche

- **Séquence** : deux boucles identiques dans les deux branches d'un `if` ; l'image garde le
  compteur dans r11 et le déplacement constant dans r12 dans les deux.
- **Source** : une locale de boucle déclarée dans chaque branche (`long k;` puis `long j;`). Le même
  `i` pour les deux boucles échange r11 et r12 dans l'une d'elles.
- **Phase 31** : même règle pour deux boucles successives d'un constructeur (échelles des tirs selon
  le niveau) : `for (unsigned long j = 0; …)` dans chaque branche ; le `i` de la boucle de création
  repris échange r6 et r7 (14 octets, `TTecFoie` 8C0B0B1C et 8C0B0EA0).
- **Preuve** : **prouvé** (`units/TShopKeepItemWindow.cpp` 8C19C908, phase 28 ; `units/TTecFoie.cpp`, phase 31).

### P8.50 Seconde boucle sur le compteur de la première : `for (i = n; i != end; i++)`

- **Séquence** : `mov.l @num_players,r10` ; boucle 1 sur r12 jusqu'à r10 ; `mov r10,r14 ; add
  @num_enemies,r14` ; boucle 2 qui incrémente **r10** jusqu'à r14. La borne `n` a le registre le plus
  bas (r10), la fin `end` le plus haut (r14).
- **Source** : `n = num_players; for (i = 0; i != n; i++) …; end = n + num_enemies; for (i = n; i
  != end; i++) …` (le compteur `i` de la première boucle est repris, initialisé à `n`). Avec `for (;
  n != end; n++)`, `n` prend r13 et tous les autres registres glissent d'un cran ; l'ordre des
  déclarations (24 permutations), les types et un compteur `k` séparé ne corrigent pas.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TOSwitchAttack.cpp` 8C263E68, phase 29).

### P8.51 Côté de la comparaison flottante : `a < 1.0f - d` et `1.0f - d > a`

- **Séquence** : `fmov @r1,fr1 ; fmov fr3,fr0 ; fdiv fr4,fr2 ; fsub fr2,fr0 ; fcmp/gt fr1,fr0`
  (la valeur lue dans fr1, la borne calculée dans fr0).
- **Source** : `if (back_alpha < 1.0f - d)`. L'écriture `if (1.0f - d > back_alpha)` donne la même
  instruction `fcmp/gt` mais échange fr0 et fr1 (lecture dans fr0, borne dans fr1). Le côté où l'on
  écrit chaque opérande fixe l'ordre de création des registres flottants.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TEndingBack.cpp` 8C221A58, phase 30 ; trois fondus d'entrée).

### P8.52 Octet signé borné : `!(x < 8)` plutôt que `x >= 8`

- **Séquence** : `mov.b @r4,r3 ; exts.b r3,r1 ; cmp/gt r1,r0 ; bt fin` avec r0 = 8 (le test
  « 8 > x » saute la correction).
- **Source** : `if (!(*p < 8)) *p -= 8;`. Les formes `*p >= 8` et `8 <= *p` donnent `cmp/ge r0,r1 ;
  bf fin`, et `*p > 7` change la constante.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TWindowSubSymbolChatHelp.cpp` 8C21FD10, phase 30).

### P8.53 Pointeur sur l'entrée d'une table pris avant un appel

- **Séquence** : `mov r6,r12 ; … mov r12,r13 ; shll2 r13 ; … shll r13 ; mov.l lit(table),r1 ; …
  add r1,r13` **avant** le `jsr` de l'appel suivant ; l'entrée est ensuite lue par `fmov @r13` et
  `fmov @r3` (r3 = r13 + 4).
- **Source** : `HelpUv *uv = &table[i];` déclaré en tête (avant le calcul de la profondeur et l'appel),
  puis `uv->u`, `uv->v`. Avec `table[i].u` écrit à chaque usage, l'adresse est calculée après
  l'appel et l'indice reste dans un registre sauvegardé : 224 octets diffèrent. Variante avec un
  indice corrigé : `long k = i; if (…) k = 6; HelpUv *uv = &table[k];` réutilise le registre de `k`.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TWindowSubSymbolChatHelp.cpp` 8C21FF94 et 8C220098, phase 30).

### P8.54 Compteur `unsigned char` décrémenté dans le test : `while (c--)`

- **Séquence** : `mov.b @(1,r7),r0 ; bra test ; mov r0,r11 ; corps : … ; test : extu.b r11,r0 ; tst
  r0,r0 ; bf.s corps ; add #-1,r11`.
- **Source** : `unsigned char c = p[1]; while (c--) bag.add(p[0]);`. La forme `for (c = p[1]; c != 0;
  c--)` (prouvée pour `str_TWeaponRandom`) place `add #-1` avant `extu.b ; tst ; bf`.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/str_TToolRandom.cpp`, boucle de remplissage ; la fonction
  8C1901C0 elle-même reste à 10 octets de registres, [120](120-units-23.md) §4).

### P8.55 `x += a * b` dans les deux branches d'un `if` : ordre de `fadd` différent

- **Séquence** : branche 1 `fmov @rX,fr1 ; fmul fr2,fr0 ; fadd fr0,fr1` (accumulateur + produit) ;
  branche 2 `fmul fr1,fr2 ; fadd fr0,fr2` (produit + accumulateur), pour la même écriture.
- **Source** : `bullet.x += dir.x * 2.0f;` (branche 1) et `bullet.x += dir.x * ground_speed;`
  (branche 2). Écrire la branche 2 `bullet.x = dir.x * ground_speed + bullet.x;` ne corrige que la
  première ligne et casse la seconde ; garder `+=` partout.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TBoss2PhotonBullet.cpp` 8C1677C0, phase 30).

### P8.56 Deux prototypes pour un même appelé : surcharge C++ à la même adresse

```text
TTecGrants::run_task      : mov.w @(r0,r13),r4 ; jsr @get_entity_by_id ; extu.w r4,r4
TTecGrantsEff::run_task   : mov.w @r0,r4 ; jsr @get_entity_by_id ; nop           (aucune extension)
```

- **Source** : dans la même unité, la technique appelle `get_entity_by_id` (8C0540E0) avec un champ
  `unsigned short` vers un paramètre `unsigned short` (P8.45, `extu.w` dans le délai), tandis que
  l'effet et l'anneau passent un champ `short` à un paramètre `short` (rien). Un seul prototype ne
  donne jamais les deux : avec `long`, le champ `short` reçoit `exts.w` et le champ `unsigned short`
  deux `extu.w`. Remède : `extern "C" Entity *get_entity_by_id(short);` plus une surcharge C++
  `Entity *get_entity_by_id(unsigned short);` ; `// @sym 8C0540E0 get_entity_by_id` résout les deux
  noms (le nom C++ décoré commence par `get_entity_by_id__F`). Même choix pour
  `TParticleCtrl_set_owner_id(…, short)` dans l'effet.
- **Lecture** : l'original avait sans doute deux déclarations (ou un type de champ différent par
  classe) ; le signe du paramètre de l'appelé reste celui que lit l'appelé (P2.4, `u16`).
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TTecGrants.cpp` 8C0B33F0, 8C0B3624, 8C0B3878, 8C0B3A9C, phase 31).

### P8.57 Locale initialisée à sa déclaration : adresse recalculée

- **Séquence** : `mov r15,r6 ; add #16,r6` pour la copie d'un gabarit, puis après l'appel suivant
  `mov r15,r5 ; add #16,r5` de nouveau ; l'écriture séparée garde l'adresse dans r13 (sauvegardé dans
  le prologue, 144 octets d'écart).
- **Source** : `long idx = age + 17; TexSwap ts; ts.src = …; ts.src_index = idx; … Vec3 s = gabarit;
  Argb c = couleur;` (locales déclarées et initialisées là où elles servent). `TexSwap ts; Vec3 s;
  Argb c;` en tête puis `s = gabarit; c = couleur;` donne le registre conservé. L'ordre de la trame
  suit P8.30 (la première déclarée en haut : `ts` en +28, `s` en +16, `c` en +0).
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TTecGrants.cpp` 8C0B3B04 `TTecGrantsPulse::render`, phase 31).

### P8.58 Champ d'une structure locale servant de temporaire

- **Séquence** : `ftrc fr0,fpul ; sts fpul,r3 ; mov.l r3,@(4,r15) ; mov.l @(4,r15),r3 ; add r1,r3 ;
  mov.l r3,@r15 ; mov.l r14,@(4,r15) ; mov.l r0,@(8,r15)` (r1 = -0x8000, r14 = 0, r0 = 0x4000).
- **Source** : `Ang3 rot; rot.y = (long)(atan2f(dx, dz) * 65536.0f / 6.283184f); rot.x = rot.y +
  -0x8000; rot.y = 0; rot.z = 0x4000;` : le résultat est écrit dans `rot.y`, relu, puis `rot.y` est
  remis à 0. Correspond au premier essai.
- **Ghidra** : la valeur apparaît comme `aiStack_1c[0] = (int)(…) + -0x8000`, sans trace de l'écriture
  intermédiaire.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TTecGiFoie.cpp` 8C0B2730 `TTecGiFoieEff::run_task`, phase 31).

### P8.59 Ordre des écritures d'une structure passée par valeur

- **Séquence** : `fmov @r0,fr0 ; mov #4,r2 ; add r15,r2 ; mov #1,r1 ; fmov fr0,@r2 ; … ; mov.l
  r1,@r15` (puissance en +4 d'abord, type en +0 ensuite), puis copie de la structure sous la pile.
- **Source** : `Attack a; a.power = params.power; a.type = 1;`. L'ordre inverse (`a.type` d'abord,
  prouvé pour Jellen et Reverser) charge le type plus tôt et décale r3/r7 (26 octets).
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TTecRaZonde.cpp` 8C0B9010, `units/TTecFoie.cpp` 8C0B13B0, phase 31).

### P8.60 Champ relu dans le corps d'une boucle : lecture sous un autre type

```text
cond  : mov.l lit(0xCC),r0 ; mov.l @(r0,r4),r3 ; … ; cmp/hi r14,r0 ; bt corps   (palier dans r3)
corps : … ; mov.l lit(0xCC),r0 ; mov.l @(r0,r4),r0 ; cmp/eq #2,r0                (palier relu)
mwshc : … ; mov r7,r0 ; cmp/eq #2,r0                                             (palier de la condition)
```

- **Source** : `for (i = 0; i < table[effect_tier].count; i++) { … } else if (effect_tier_s == 2)`
  avec `union { unsigned long effect_tier; long effect_tier_s; };` dans la base. Le même champ lu
  sous le même type est repris du registre de la condition (r7 réservé, pool plus court d'un mot) ;
  lu sous un autre type, il est relu et l'allocation suit l'image. Sans effet : `this->`, `switch`,
  aide inline, locale `PartEntry *l` retirée, compteur déclaré hors du `for`.
- **Lecture** : une relecture d'un champ que la condition de boucle vient de charger signale un
  second nom (ou un autre type) pour ce champ dans la source.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TTecGiZonde.cpp` 8C0B2990, phase 32, [124](124-units-25.md)).

### P8.61 Littéral flottant à un ulp : écrire la valeur exacte

- **Séquence** : pool `0x40CF5C2A` (6.4800005) dans l'image ; `6.48f` donne `0x40CF5C29`, et
  `5.4f * 1.2f` aussi (mwshc replie le produit en double puis arrondit).
- **Source** : `6.4800005f` (valeur du produit calculé en simple précision par l'outil d'origine).
  Ghidra affiche `6.4800005` : le prendre tel quel.
- **Niveau** : tous.
- **Preuve** : **prouvé** (`units/TTecGiZonde.cpp` 8C0B2D7C, phase 32).

### P8.62 Structure locale remplie par un constructeur inline

- **Séquence** : `mov r14,r5 ; add #92,r5 ; mov.l @r5,r1 ; mov r14,r4 ; mov.l lit,r7 ; add #1,r1 ;
  mov.l lit,r6 ; mov #0,r0 ; add #76,r4 ; mov.l r7,@(16,r15) ; …` : les deux structures sont écrites
  champ après champ avec l'adresse du champ source gardée dans r5 et l'argument de l'appel suivant
  (`&color`) calculé avant les écritures.
- **Source** : `TexSwap t1(&flash, &list, tex_frame + 1, 0); TexSwap t0(&flash, &list, tex_frame + 33,
  1);` avec `TexSwap(NjTexList *s, NjTexList *d, long si, long di) { src = s; … }`. Les affectations
  champ par champ (36 ordres essayés : déclarations, ordre des champs, place de la sauvegarde du
  drapeau 3D et de `njSetConstantMaterial`) laissent 52 à 102 octets d'écart ; l'agrégat `= { … }`
  est pire (510 octets).
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TTecRaFoie.cpp` 8C0B87B4 `TTecRaFoieExplosion::draw_model`,
  phase 32). Comparer P8.57 (`TTecGrantsPulse::render`, écritures champ par champ).

### P8.63 Constructeur inline dans `create` : membre structure à constructeur non déplié

- **Séquence** : l'image appelle `__construct_array(this + 0x150, 8C07E1F8, 0, 8, 11)` puis écrit le
  nombre en +0x14C ; mwshc, avec un membre `TechTargets targets;` (structure {nombre, 11 éléments à
  constructeur}) dans une classe dont le constructeur est déplié dans `create`, appelle le
  constructeur de `TechTargets` hors ligne (`jsr` avec `this + 0x14C`).
- **Source** : membres directs `long target_count; TechTarget target_e[11];`, `target_count = 0;` en
  tête du corps, copie par `*(TechTargets *)&target_count = *c;`. Hors de tout dépliage (constructeur
  ordinaire de `TTecGiZonde`, de `TTecRaFoie`), `TechTargets() { count = 0; }` est bien déplié.
- **Niveau** : `-O4` (plug-in R3) ; profondeur de dépliage.
- **Preuve** : **prouvé** (`units/TTecZonde.cpp` 8C0BBA60, `units/TTecGiZonde.cpp` 8C0B2990, phase 32).

### P8.64 `(long)j >= 1` contre `j > 0`

- **Séquence** : `mov #0,r6 ; … ; mov #1,r5 ; cmp/ge r5,r6 ; bf` (1 gardé dans un registre de boucle) ;
  `(long)j > 0` donne `cmp/pl r5`.
- **Source** : `if ((long)j >= 1 && (q = shots[j]) != 0)` (tirs suivants le premier, `TTecMegid`). Avec
  `(long)i <= 1` (`TTecRaFoieExplosion`, 8C0B8330) : `mov #1,r0 ; cmp/ge r14,r0`.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TTecMegid.cpp` 8C0B5098, 8C0B53E4, phase 32).
- **Borne écrite = borne de l'image** (phase 33) : `if (v <= 0) v = 0;` donne `cmp/pl rN ; bt` ;
  `if (v < 1)` donne `mov #1,r0 ; cmp/gt rN,r0 ; bf` (`int_clamp_min_zero` 8C0ADF74). `if (level <= 1)`
  donne `mov #1,r1 ; cmp/ge r13,r1`, `level < 2` donne `mov #2 ; cmp/gt` ; non signé : `owner <= 4` donne
  `mov #4 ; cmp/hs`, `owner < 5` donne `mov #5 ; cmp/hi` (`telepipe_state_set` 8C0B4C28). Le littéral
  de l'image est la constante du source. **Prouvé** (`units/TTecCtrl.cpp` 8C0ADF74, 8C0ADF80 ;
  `units/TTecLuker.cpp` 8C0B4C28 ; [126](126-units-26.md)).

### P8.65 `if (a && b) { … } else return 0;` : bloc de retour partagé

- **Séquence** : `jsr valid(a) ; tst r0,r0 ; bf L1 ; bra R ; nop ; L1: jsr valid(b) ; tst ; bf L2 ; bra
  R ; nop` avec `R: bra fin ; mov #0,r0` placé à la fin du corps de boucle ; mwshc fait `bt` direct
  vers le retour pour `if (!valid(a) || !valid(b)) return 0;`.
- **Source** : `if (TObject_is_valid(a) && TObject_is_valid(b)) { … } else { return 0; }`.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TTecGiZonde.cpp` 8C0B2D7C, phase 32).

### P8.66 Structure statique : un littéral du pool par champ, une globale `DAT_` par champ dans Ghidra

- **Séquence** : `mov.l lit(S),r2 ; mov #18,r3 ; mov.l lit(S+4),r1 ; mov.l r3,@r2 ; mov.b @r4,r3 ;
  mov.b r3,@r1 ; add #1,r1 ; … ; mov.l lit(S),r4 ; jsr sdHostCmdSet` (`sdShotStop` 8C352858, paquet
  S = 8C538BC8) : l'adresse de chaque champ écrit est un littéral distinct du pool, pas `S + k`.
- **Source** : `static SdCmd cmd; cmd.id = 0x12; cmd.arg[0] = h->slot; cmd.arg[1] = h->f68 != 0;
  sdHostCmdSet(&cmd);` (bibliothèque son du SDK, îlot SHC, P1.11).
- **Lecture Ghidra** : `DAT_8c538bc8 = 0x12; DAT_8c538bcc = …; DAT_8c538bcd = …;` puis
  `sdHostCmdSet(&DAT_8c538bc8)` : un `DAT_` par champ. Typer la première adresse sur toute l'étendue
  (`u32[6]` dans `globals.csv`, paquets de 0x18 octets de `sdPstm*`, `sdShot*`, `sdDrv*`, `sdMidi*`)
  replie les champs en `sd_shot_stop_cmd[1]`… Même forme pour les statiques à plusieurs champs du
  modem et de la pile TCP/IP (en-têtes `ip_send_header`, `dl_send_eth_header`, docs/127).
- **Niveau** : SHC du SDK (non mwshc).
- **Preuve** : **observé** (8C352858, 8C350878 `sdPstmPlay`, 8C353D5C `sdDrvShotSetVol`).

### P8.67 Division par une constante écrite deux fois : un seul `__l_divs`, résultat gardé

- **Séquence** : `mov.l lit(__l_divs),r0 ; mov r13,r4 ; mov.l lit(base),r10 ; jsr @r0 ; mov #5,r5 ;
  mov r0,r11` puis, plus bas, `r11` réutilisé (`mul.l` par 5, 20, 30…) sans second appel ; la base
  globale de la première écriture est chargée **avant** le `jsr` dans un registre propre (r10), et
  rechargée dans un autre (r9) pour l'écriture suivante.
- **Source** : `p.range += (float)(level / 5 * 10); … p.angle = (long)((float)(level / 5 * 5 + 40) *
  65536.0f / 360.0f);` : l'expression `level / 5` répétée, que mwshc factorise (CSE) malgré l'appel de
  bibliothèque. Avec une locale (`t = level / 5;` puis `t * 10`, `t * 5`), même appel mais la base est
  chargée après le `jsr` et partagée : DIFF (`tech_get_level_params`, cas 2, 3, 4 et 18).
- **Lecture Ghidra** : `iVar2 = _l_divs(level,5)` réutilisé ; rien n'indique la répétition dans le source.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TTecCtrl.cpp` 8C0ADF80, phase 33, [126](126-units-26.md)).

### P8.68 Membre du premier élément d'un tableau membre : deux `add` au lieu d'un

- **Séquence** : `add #40,r5 ; add #4,r5 ; tst r5,r5` (adresse de `hits[0].pos`, +0x28 puis +4,
  testée) ; l'écriture directe `&hits[0].pos` donne un seul `add #44`. Même forme avec un
  littéral : `mov.l lit(0xA0),r0 ; add r0,r12 ; add #4,r12 ; mov.w @r12,r6` (`&f->targets.e[0]`).
- **Source** : un accesseur inline qui rend l'élément, puis le membre pris par l'appelant :
  `SearchHit *first() { return &hits[0]; }` et `Vec3 *p = &search->first()->pos; if (p) …`
  (`TTecLuker::run_task` 8C0B4490) ; ou un pointeur local intermédiaire `TechTargets *t =
  &f->targets; TechTarget *e = t->e; e->id …` (`player_collect_technique_targets`, corps des cas).
- **Niveau** : `-O4` (plug-in R3). Voisin de P8.4 (calcul d'adresse séparé d'un sous-objet).
- **Preuve** : **prouvé** (`units/TTecLuker.cpp` 8C0B4490, phase 33) ; **observé** pour 8C0AF604.

### P8.69 Indice `short` comparé à `sizeof` : `exts.w ; cmp/hi`

- **Séquence** : `add #1,r1 ; exts.w r1,r0 ; cmp/hi r0,r3 ; bt boucle` (r3 = 0x1000), compteur
  signé étendu puis comparé **sans signe**.
- **Source** : `short i; for (i = 0; i < sizeof(t) / sizeof(t[0]); i++)` (le `sizeof` est
  `unsigned long`, le `short` est promu). `unsigned short i; i < 0x1000` donne `extu.w ; cmp/hi`
  avec un autre ordre : DIFF. `i < 0x1000U` donne le même code que `sizeof`.
- **Ghidra** : `ushort uVar2; if (0xfff < uVar2)`.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TAdVmuSpace.cpp` 8C0E9140, `units/TAdNetModeSelect.cpp` 8C0EBA5C,
  phase 34, [128](128-units-27.md) : garde « zone 8C004000 nulle » avant le chargement des textures).

### P8.70 `if (x >= 0.0f) A else B` : le cas « vrai » d'abord, `fcmp/gt x,0 ; bt B`

- **Séquence** : `fldi0 fr1 ; fcmp/gt fr2,fr1 ; bt B` puis le bloc A en séquence (le `bt` saute au
  cas négatif). `if (x < 0.0f) B else A` donne `fcmp/gt fr1,fr2 ; bf A` et B en premier : DIFF.
- **Source** : comparaison flottante écrite dans le sens du cas placé en premier dans l'image :
  `if (view_dot >= 0.0f) { … } else t = 0.0f;` (8C254F74), `else if (p <= 0.5f) … else …` et
  `else if (scale.x >= 10.0f) … else …` (8C2550EC). mwshc garde l'ordre des blocs du source et
  traduit `>=`/`<=` par la négation de `fcmp/gt`.
- **Niveau** : `-O4` (plug-in R3). Voisin de P8.51 (côté de la comparaison) et de P7.9 (ordre des
  blocs).
- **Preuve** : **prouvé** (`units/TLensFlare.cpp` 8C254F74 et 8C2550EC, phase 34) ; même règle pour
  un entier : `if (pos.y >= 30.0f) v103(); else v104();` (`units/TBoss2Joint.cpp` 8C1754D0).

### P8.71 Coordonnées de texture calculées en place, puis divisées

- **Séquence** : `fmov @r5,fr2 ; fmov fr2,@(u1)` … puis `fadd` relu depuis le quad, et quatre
  `fdiv` par 256 qui relisent le quad (`fmov @rN` ; `fdiv` ; `fmov` en place).
- **Source** : `q.u1 = p->u; q.v1 = p->v; q.u2 = q.u1 + p->w; q.v2 = q.v1 + p->h; q.u1 /= 256.0f;
  q.v1 /= 256.0f; q.u2 /= 256.0f; q.v2 /= 256.0f;`. L'écriture directe `q.u1 = p->u / 256.0f;
  q.u2 = (p->u + p->w) / 256.0f;` donne un autre ordre de chargement : DIFF.
- **Ghidra** : `*pfVar3 = *pfVar3 / 256.0;` sur des pointeurs vers les champs du quad.
- **Preuve** : **prouvé** (`units/TDuelEffectString.cpp` 8C25A034 et 8C25A4CC, phase 34).

### P8.72 Couleur ARGB d'un alpha flottant : `alpha * 4278190080.0f`

- **Séquence** : `mova lit(0x4F7F0000) ; fmul ; mova lit(0x4F000000) ; fcmp/gt ; bf ;
  fadd lit(0xCF800000) ; ftrc ; sts fpul,r4 ; or r0,r4` (r0 = 0xFFFFFF), sans `shll16 ; shll8`.
- **Source** : `(unsigned long)(alpha * 4278190080.0f) | 0xFFFFFF` (255 x 2^24 replié, conversion
  vers `unsigned long`). `((unsigned long)(alpha * 255.0f) << 24) | 0xFFFFFF` donne les décalages :
  DIFF. La couleur passée à `njSetQuadTexture` est calculée avant les appels de préparation quand le
  source la range dans une locale (`unsigned long col = …;`, 8C25A2FC).
- **Ghidra** : `fVar1 = arg6 * 4.27819e+09; if (2.1474836e+09 < fVar1) fVar1 = fVar1 + -4.2949673e+09;`.
- **Preuve** : **prouvé** (`units/TDuelEffectString.cpp` 8C25A18C et 8C25A2FC, phase 34).

### P8.73 Locale lue sans écriture sur un chemin : le registre conservé garde sa valeur d'entrée

```text
8c104a9e: tst    r0,r0            ! h = csnVector(...)
8c104aa0: bt     8c104ad8         ! pas de mur : r14 jamais écrit
…
8c104ad6: mov    #1,r14           ! hit = 1 (mur)
…
8c104be0: tst    r14,r14          ! if (hit || life < 0)
```

- **Source** : `long hit; … if (h) { …; hit = 1; } … if (hit || life < 0) active = 0;` : `hit` n'est
  pas initialisé dans l'original (bogue). Initialiser `hit = 0` ajoute un `mov #0,r14` (DIFF).
- **Ghidra** : `unaff_r14` dans les locales, test d'une valeur jamais écrite.
- **Preuve** : **prouvé** (`units/TObjEneDf2Bringer_Eff_TpAbsorb1.cpp` 8C104A34, phase 35,
  [130](130-units-28.md)).

### P8.74 `ch <<= 8; ch |= b;` contre `ch = (ch << 8) | b` sur un `unsigned short`

```text
image : and r3,r0 (r0 = extu.w ch, consommé) ; … ; mov.b @r12,r0 ; extu.w r4,r4 ; shll8 r4 ;
        extu.b r0,r0 ; add #1,r12 ; or r0,r4
mwshc : mov r0,r3 ; and r5,r3 ; … ; mov.b @r12,r1 ; shll8 r0 ; extu.b r1,r1 ; or r1,r0 ; mov r0,r4
```

- **Source** : `unsigned short ch = (unsigned char)c; … if ((ch & 0xE0) == 0x80 || (ch & 0xE0) ==
  0xE0) { ch <<= 8; ch |= (unsigned char)*s++; }` (octet de tête SJIS). L'expression en une ligne
  réutilise l'`extu.w` du test précédent pour le décalage (DIFF) ; les deux affectations
  composées recalculent `extu.w` sur la variable.
- **Preuve** : **prouvé** (`units/unit_8C19A8D8.cpp` 8C19A908, phase 35, [130](130-units-28.md)).

### P8.75 Pointeur sur un tableau local affecté avant un `if` : adresses calculées depuis un registre

```text
8c215a5e: mov    r15,r1
8c215a66: add    #32,r1           ! p = v, avant le if/else
…                                 ! après la jonction :
8c215a88: mov    r1,r0 ; add #28,r0 ; mov r1,r3 ; fmov fr14,@r0 ; add #4,r3 ; fmov fr14,@r3
```

- **Source** : `p = v; if (h < lim) k = …; else k = 16.0f; p[0].y = p[1].y = top; …`. Affecté dans
  le même bloc que les écritures, `p = v` est propagé : mwshc écrit `mov #60,r2 ; add r15,r2` pour
  chaque champ (DIFF). La copie ne traverse pas la jonction du `if`.
- **Lecture** : des adresses de pile calculées par `mov rB,rN ; add #k,rN` depuis un registre
  copié de r15 signalent un pointeur local affecté avant une branche.
- **Preuve** : **essai** (`units/TWindowDD_WS_ScrollBar.cpp`, rendu 8C2159D0 non prouvé : ce bloc
  correspond, le reste diffère par les flottants fr12/fr13 ; phase 35, [130](130-units-28.md)).

### P8.76 Octets mis à zéro en chaîne : la constante nulle sort avant l'index

```text
image   : mov.l @r5,r1 ; mov #0,r4 ; mov #40,r0 ; add #32,r1 ; … ; mov.b r4,@(r0,r3)
3 lignes: mov.l @r5,r1 ; mov #40,r0 ; mov #0,r4 ; add #32,r1 ; …
```

- **Source** : `c->col.r = c->col.g = c->col.b = 0;` (écritures b, g, r dans l'ordre croissant des
  adresses, P8.47). Trois affectations séparées donnent les mêmes écritures mais placent `mov #0,r4`
  après l'index `mov #40,r0` : 4 octets d'écart.
- **Lecture** : `mov #0` chargé avant le premier index de `mov.b @(r0,rN)` signale une chaîne.
- **Preuve** : **prouvé** (`units/TCineCtrl.cpp`, `cine_ctrl_show_bars` 8C1AFFF4 et
  `cine_ctrl_hide_bars` 8C1B0094, phase 36, [132](132-units-29.md)).

### P8.77 Élément de tableau pointé puis champ : l'index avant le décalage du champ

```text
image : mov.l @(r0,rE),r5 ; mul.l r0,r3 ; sts macl,r3 ; add r3,r5 ; add #28,r5
direct: mov.l @(r0,rE),r5 ; add #28,r5 ; … ; add r3,r5
```

- **Source** : `HitSphere *s = &e->spheres[i]; pos = s->pos;` (sphères de 44 octets, position en
  +0x1C). `pos = e->spheres[i].pos;` ajoute le décalage du champ avant l'index.
- **Preuve** : **prouvé** (`units/TItemEffNeedle.cpp`, 8C1C6938 et 8C1C6A84, phase 36,
  [132](132-units-29.md)).

### P2.48 Champ 16 bits passé à un paramètre `long` : `extu.w` ou `exts.w` avant le `jsr`

```text
8c248e7a: mov.w  @r1,r1
8c248e82: extu.w r1,r4            ! délai du jsr : get_player_by_id(long)
```

- **Source** : `get_player_by_id(player_id)` avec `unsigned short player_id` et un prototype
  `long`. Avec un prototype `unsigned short` (plug-in R3), mwshc passe `mov.w` sans extension ; avec
  un champ `short` et un prototype `short`, l'image garde `mov.w @r0,r4` seul (8C1C6938).
- **Lecture** : l'extension dans le délai du `jsr` donne le type du paramètre, pas celui du champ.
- **Preuve** : **prouvé** (`units/TItemWpnFreezeBeam.cpp` 8C248E5C ; `units/TItemEffNeedle.cpp`
  8C1C6938, phase 36, [132](132-units-29.md)).

### P7.38 `return` anticipé dans un constructeur : `bra` vers l'épilogue, `this` relu dans le délai

```text
8c1abaa6: mov.w  @(4,r1),r0 ; or #1,r0 ; mov.w r0,@(4,r1)
8c1abab4: bra    0x8c1abae8       ! épilogue
8c1abab6: mov.l  @r15,r0          ! valeur de retour this
```

- **Source** : `if (!p) { m_flags |= 0x10; m_flags |= 1; return; }` puis le reste du corps. Avec
  `if/else`, le saut vise la relecture de `this` et l'écriture des drapeaux remplit le délai.
- **Preuve** : **prouvé** (`units/TFontSmallHelp.cpp`, constructeur 8C1ABA70, phase 36,
  [132](132-units-29.md)).

### P4.37 Champ initialisé dans la liste et dans le corps : deux écritures

```text
8c24ac4a: mov.l lit(vtable),r0 ; mov #0,r1 ; mov.l lit(0x234),r3 ; mov.l r0,@(24,r14)
8c24ac52: mov r3,r0 ; mov.l r1,@(r0,r14)       ! liste d'initialisation
…
8c24ac96: mov r3,r0 ; mov.l r1,@(r0,r14)       ! fin du corps
```

- **Source** : `T::T(…) : Base(…), flags(0) { …; flags = 0; }`. Même forme pour un membre dont le
  constructeur inline met un champ à zéro après `__construct_array` (`PsyTargets() { count = 0; }`,
  8C17ABF8).
- **Preuve** : **prouvé** (`units/TItemWpnRocketPunch.cpp` 8C24AC38, `units/TItemWpnOnRocketPunch.cpp`
  8C25CC90, `units/TItemWpnPsychowand.cpp` 8C17ABF8, phase 36, [132](132-units-29.md)).

### P8.78 Vecteur local initialisé par une constante de `.data` : un seul `DAT_` dans Ghidra

```text
8c1ccc10: mov.l lit(8C334CB4),r3 ; … ; mov.l @r3,r1 ; mov r15,r7 ; mov.l @(4,r3),r0
8c1ccc1c: add #12,r7 ; mov.l lit(8C334CC0),r5 ; mov r15,r6 ; mov #6,r4
8c1ccc24: mov.l r1,@r7 ; mov.l r0,@(4,r7) ; … ; mov.l @(8,r3),r1 ; mov.l r1,@(8,r7)  ! oeil
8c1ccc2e: mov.l @r5,r3 ; mov.l @(4,r5),r1 ; mov.l r3,@r6 ; mov.l r1,@(4,r6) ; mov.l @(8,r5),r1
8c1ccc38: jsr camera_set_mode ; mov.l r1,@(8,r6)                                     ! cible
8c1ccc3e: mov r15,r4 ; mov r15,r5 ; jsr camera_set_eye_and_target ; add #12,r4
```

- **Source probable** : `NJS_POINT3 eye = {0, 0, 0}, at = {0, 0, -100}; camera_set_mode(6);
  camera_set_eye_and_target(&eye, &at);` (initialiseur d'agrégat local, ou copie d'un
  `static const` : même code). L'adresse de la constante est un littéral du pool, la copie se fait
  par `mov.l @(k,rS)` / `mov.l @(k,rD)`.
- **Lecture Ghidra** : seul le premier mot reste une lecture mémoire (`local_1c[3] =
  (f32)DAT_8c334cb4;`) ; les mots suivants sont remplacés par leur valeur de la baserom
  (`local_c = 0; local_8 = 0;`, `local_1c[2] = -100.0;`). Typer l'adresse en `f32[3]`
  (`frontend_camera_default_eye`, docs/135) nomme la source sans changer cette lecture. Même forme
  dans `frontend_mode_common_init`, `game_mode_logo_init`, `game_mode_logo_run`,
  `hw_register_screen_setup_camera`.
- **Niveau** : `-O4` (copies entrelacées avec le chargement de l'appel suivant).
- **Preuve** : **observé, non prouvé** (8C1CCC10 `frontend_camera_set_default`, constantes
  8C334CB4 et 8C334CC0 ; docs/135 § 3).

### P8.79 Deux boucles successives : un second compteur et la place des déclarations de pointeurs

```text
image : mov #0,r12 ; mov.l lit(0xDE0),r11 ; … add #1,r12      ! 2e boucle : compteur r12, constante r11
mwshc : mov #0,r11 ; mov.l lit(0xDE0),r12 ; … add #1,r11      ! même variable i que la 1re boucle
```

- **Source** : un compteur distinct `long j;` pour la seconde boucle (`for (j = 0; j < 8; j++, p++)`),
  déclaré après `i` ; avec le même `i`, la constante hissée et le compteur échangent leurs registres.
  Dans le même esprit : `for (i = 0; i < 4; p += 2, i++)` place l'incrément de `i` après celui du pointeur
  comme l'image ; `OrigHitTarget *t;` déclaré en tête (affecté plus loin) échange r11/r12 avec la liste
  (`TItemWpnOriginalName::v48`).
- **Lecture** : registres conservés permutés entre deux boucles ou entre un pointeur et une liste : jouer
  sur les variables (nouvelle variable, déclaration en tête sans initialiseur) avant l'ordre des
  instructions.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TObjCityDoor_Lobby.cpp` 8C1C29D8 ; `units/TItemWpnOriginalName.cpp`
  8C24CBB8 ; phase 37, [134](134-units-30.md)).
  Phase 68 : `units/TWindowMessage.cpp` 8C119E64 (`TextLabel *l;` déclaré avant `long k`, `MsgLine *e;`
  après) et `units/TNECFontEORFunction.cpp` 8C04B7E8 (second pointeur `q` pour la seconde boucle).

### P2.49 Paramètre `unsigned short` de l'appelée : l'argument étendu une fois, la comparaison une seconde

```text
image : mov.w @(r0,r9),r5 ; extu.w r5,r5 ; mov.l @local_slot,r1 ; extu.w r5,r0 ; cmp/eq r0,r1 ; bf …
        … jsr telepipe_state_init            ! r5 = identifiant, gardé tel quel
mwshc : mov.w @(r0,r9),r1 ; extu.w r1,r1 ; extu.w r1,r5 ; mov.l @local_slot,r0 ; cmp/eq r5,r0
```

- **Source** : `if (local_slot == player_id) telepipe_state_init(tp, player_id);` avec un prototype
  `void telepipe_state_init(TelepipeState *, unsigned short)` (celui de la définition prouvée dans
  `units/TTecLuker.cpp`). Avec un paramètre `long`/`unsigned long`, la double extension va dans r5 et la
  comparaison lit r5. Ni l'ordre des opérandes, ni une locale `unsigned short`/`long`, ni une fonction inline
  sans appel intermédiaire ne reproduisent l'image.
- **Lecture** : une seconde `extu.w` du même registre vers r0 juste avant `cmp/eq`, alors que l'argument
  passé garde la première : le paramètre de l'appelée est étroit (P2.20).
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TObjLuker.cpp` 8C1924A0 ; phase 38, [136](136-units-31.md)).

### P5.18 Deux `-1` voisins : une même écriture partage le registre

```text
image : cmp/eq #-1,r0 ; bt fin ; mov #-1,r12 ; boucle: … jsr buGetFileInfo ; cmp/eq r12,r0 ; bt boucle
mwshc : mov #-1,r13 ; cmp/eq r13,r0 ; bt fin ; boucle: … cmp/eq r13,r0     ! -1 partagé
```

- **Source** : `if (d != -1) { do r = buGetFileInfo(…); while (r == (long)0xFFFFFFFF); … }`. Écrire la
  seconde constante autrement (`(long)0xFFFFFFFF`, une locale `long err = -1`) suffit ; deux `-1`
  littéraux sont fusionnés dans un registre conservé. À l'inverse, dans `quest_load_vmu_midi_file`,
  `d1 != -1 && d1 != -1` (deux fois le même test, sans boucle entre eux) donne les deux formes de l'image
  (`mov #-1,r0 ; cmp/eq r0,r13` puis `cmp/eq #-1,r0`).
- **Lecture** : une même constante chargée deux fois dans deux registres différents à quelques
  instructions d'écart : deux écritures distinctes dans la source (macro du SDK, constante nommée).
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TObjSinBoard.cpp` 8C22B17C ; phase 38, [136](136-units-31.md)).

### P6.16 Conversion flottant → entier rangée dans un champ : la locale entière fixe les registres

```text
image : jsr rand ; mov.l r4,@(r0,r3)   ! r3 = this relu de la pile, r4 = ftrc
mwshc : … sts fpul,r3 ; jsr rand ; mov.l r3,@(r0,r4) ; mov r3,r0 (+2 octets)
```

- **Source** : `{ long a = (long)((float)rand() / 32768.0f * 65536.0f); angle_y = a; }` dans un
  constructeur où `this` vit sur la pile (P3.5). L'affectation directe du champ, une locale `float`, une
  multiplication commutée ou `(int)` laissent les registres permutés.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TObjBoss2CeilJunk.cpp` 8C1653BC ; phase 38, [136](136-units-31.md)).

### P6.17 `if ((f += k) >= c)` : la valeur calculée comparée sans relecture

```text
image : fadd fr0,fr1 ; fmov fr1,@r1 ; fmov @r0,fr0 ; fcmp/gt fr1,fr0 ; bt … ; fmov fr0,@r1
mwshc : fadd fr0,fr1 ; fmov fr1,@r1 ; fmov @r1,fr1 ; fmov @r0,fr0 ; …        ! f += k; if (f >= c)
```

- **Source** : affectation composée dans la condition. Avec deux instructions, mwshc relit le champ (les
  deux formes existent dans l'image : `TObjBoss2CeilJunk` relit, `TObjDFEnding` non).
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TObjDFEnding.cpp` 8C23BD78 ; phase 38, [136](136-units-31.md)).

### P7.39 `return` dans la branche `else` : `bra ; nop` morts

```text
image : jsr njUnitVector ; mov r15,r4 ; bra L ; nop ; bra fin ; nop ; L: …
```

- **Source** : `if (len != 0.0f) njUnitVector(&d); else return;` : la branche `else` laisse un `bra fin`
  inatteignable après le saut de la branche `then`. `if (len == 0.0f) return; njUnitVector(&d);` (ou un
  `else` explicite après le `return`) ne le produit pas. Même famille : un `return;` à la fin de la branche
  `if (!p) { … }` suivie d'un `else if` ôte le remplissage du délai (`mov.w r0,@(4,r1) ; bra fin ; nop`
  au lieu de `bra fin ; mov.w …`, `TObjLuker::run_task` 8C192100).
- **Lecture** : `bra ; nop` mort après un appel ou en fin de branche : chercher un `return` dans un `else`
  ou un `return` final de branche (P1.3).
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TCameraModeVoloptCore.cpp` 8C1D02CC ; `units/TObjLuker.cpp` 8C192100 ;
  phase 38, [136](136-units-31.md)).

### P7.40 Prédicat inline à deux bornes : `if (!a && !b) return 1; return 0;`

```text
image : fcmp/gt fr1,fr0 ; bt L0 ; … fcmp/gt fr14,fr1 ; bt L0 ; bra fin ; mov #1,r0 ; L0: mov #0,r0 ; fin: tst r0,r0
mwshc : … bt L1 ; … bf L0 ; L1: … mov #0,r0 …                 ! if (a || b) return 0; return 1;
```

- **Source** : dans la fonction inline de visibilité de `TObjChip::draw_pieces`,
  `if (!(s[0] < -margin) && !(s[0] > margin + 640.0f)) return 1; return 0;`. La forme `||` avec
  `return 0` inverse le second saut ; une variable `vis` (if/else) aussi. Le premier test du même prédicat
  (`if (v.z < 0.0f || v.z > dist) return 0;`) garde la forme `||`.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TObjChip.cpp` 8C0884A0 ; phase 38, [136](136-units-31.md)).

### P8.80 Deux branches symétriques : déclarer d'abord les variables de la seconde

```text
image : 1re branche drapeau r8, i r10, j r11, y r12 ; 2e branche drapeau r10, i r13, j r12, y r11
```

- **Source** : `TSeqVarsEdit::draw_flags` (deux doubles boucles d'affichage, la première bornée par le
  compte de la dernière page). Seul ordre conforme sur plus de 60 essais : `long i2, j2, y2, flag2;` (variables de
  la seconde branche) puis `long flag, i, j, y;` en tête de fonction. Variables communes aux deux branches :
  la première branche est juste, la seconde tourne ; déclarations dans chaque bloc : la première branche
  aussi est fausse.
- **Lecture** : registres conservés tournés entre deux branches au code identique : séparer les variables
  et essayer les ordres de déclaration (permutations automatiques).
- **Niveau** : `-O4` (build de mars).
- **Preuve** : **prouvé** (`units/TSeqVarsEdit_8C17762C.cpp` 8C1776E8 ; phase 38, [136](136-units-31.md)).

### P8.81 Invariants de boucle : l'ordre des affectations fixe les temporaires

```text
image : mov.l lit(num_players),r5 ; … mov.l @(r0,r9),r4 ; … mov r4,r1 ; mov.l lit(hauteurs),r3 ; add r0,r4
mwshc : mov.l lit(num_players),r1 ; … mov.l @(r0,r9),r5 ; … mov r5,r3 ; mov.l lit(hauteurs),r4 ; add r0,r5
```

- **Source** : `TObjBoss2CeilJunk::run_task`, avant la boucle sur les joueurs :
  `long hit = 0; float hi = y - vel.y; long i; long n = num_players; float lo = y - h[kind];
  float r = p[kind] + 10.0f;` (1 ordre conforme sur 120). L'ordre des déclarations de `i`/`n` fixe en
  plus le compteur (r12) et la borne (r11).
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TObjBoss2CeilJunk.cpp` 8C16556C ; phase 38, [136](136-units-31.md)).

### P8.82 Sauvegarde et modification d'une globale : copie locale, écriture en dernier

```text
image : mov.l @g,r5 ; mov.l @and,r3 ; mov.l r5,@saved ; or r0,r5 ; mov.l @or,r0 ; mov.l r3,@saved_and
        mov.l r0,@saved_or ; mov.l r5,@g
```

- **Source** : `unsigned long fl = _nj_control_3d_flag_; saved_nj_control_3d_flag = fl;
  saved_nj_constant_attr_and = …; saved_nj_constant_attr_or = …; _nj_control_3d_flag_ = fl | 0x810;`
  (`_nj_control_3d_flag_ = saved… | 0x810` donne le même code). `saved = g; g |= k;` avant les deux autres
  sauvegardes écrit `g` au milieu et permute r0/r3.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TObjChip.cpp` 8C0884A0 ; phase 38, [136](136-units-31.md)).

### P2.50 Grand cadre de pile : `mov.l lit,r2 ; sub r2,r15`

```text
8c01ae00: mov.l  r14,@-r15
8c01ae02: mov.l  0x8c01ae30,r2    ! 0x204
8c01ae04: sts.l  pr,@-r15
8c01ae06: mov    r4,r14
8c01ae08: sub    r2,r15           ! cadre de 0x204 octets (tampon local)
…
          mov.l  0x8c01ae30,r2 ; add r2,r15   ! épilogue
```

- **Source** : une fonction du jeu à grand tableau local (`char buf[0x200]` du paquet 6x6F de
  `send_quest_flags_6x6F` 8C01AE00, des paquets `TProtocol_send_*`, `TLobby_on_recv_burst_*`).
- **Lecture** : au-delà de ce qu'atteint `add #imm,r15` (−128), mwshc charge la taille du pool et la
  **soustrait** de r15 ; SHC (SDK) charge l'opposé et l'ajoute (`mov.w lit,r0 ; add r0,r15`,
  `kmiFBControl` 8C389380). Les mots de pile entrants restent au-delà du cadre (`@(r0,r15)` avec r0
  constant).
- **Niveau** : tous.
- **Ghidra** : cadre lu correctement (variable locale de la taille du cadre).
- **Preuve** : **observé, non prouvé** (8C01AE00, 8C02E95C, 8C019F50 ; le flot des signatures
  ignorait `sub` et perdait r15 : 21 fonctions débloquées, phase 38, [137](137-signatures-11.md) Z1).

### P7.41 `switch` du SDK par `braf` : table de déplacements de 16 bits

```text
8c3eaf24: extu.b r4,r0
8c3eaf26: add    #-2,r0
8c3eaf28: mov    #55,r1
8c3eaf2a: cmp/hs r1,r0            ! borne : default si r0 >= 55
8c3eaf2c: bf     0x8c3eaf32
8c3eaf2e: bra    default
8c3eaf32: shll   r0               ! index * 2
8c3eaf34: mov    r0,r1
8c3eaf36: mova   0x8c3eaf40,r0    ! table
8c3eaf38: mov.w  @(r0,r1),r0      ! déplacement signé
8c3eaf3a: braf   r0               ! saut à 8c3eaf3e + déplacement
8c3eaf3c: nop
8c3eaf40: .word 0x011c, 0x0120, …  ! cas, puis le code des cas
```

- **Source** : `switch` dense du code SHC (pile modem `libmodem`, PPP, Kamui `kmChangeContext*BlendMode`,
  `vmsfs`), compilé par Hitachi SHC. mwshc ne l'emploie jamais (table de mots absolus et `jmp @r0`, P7).
- **Lecture** : la table suit le `braf` ; chaque entrée est un déplacement signé depuis braf + 4 ;
  elle s'arrête à l'adresse du premier cas (le code des cas la suit). Variante `mov.b` (déplacements
  d'un octet).
- **Ghidra** : `switchD` reconnu le plus souvent ; sinon un `goto` calculé.
- **Preuve** : **observé, non prouvé** (8C3EAF24 `_lestConvertDpRate__FUc`, 8C3C9040, 8C201318 ; cas
  suivis par le flot des signatures : 24 fonctions débloquées, phase 38, [137](137-signatures-11.md) Z2).

### P8.83 Table `{pointeur, nombre}` indexée : `PTR_DAT_` sur le pointeur, `DAT_` sur le nombre

```text
8c0acd46: mov.l  0x8c0acd84,r4    ! T = 8c2907f0
8c0acd48: mov.l  @(r0,r3),r0      ! effect_tier
8c0acd4a: add    #4,r4            ! T + 4 : champ nombre
8c0acd4e: shll2  r0
8c0acd50: shll   r0               ! tier * 8
8c0acd52: mov.l  @(r0,r4),r4      ! nombre, puis jsr __nwa(n * 4)
…
8c0acd94: mov.l  0x8c0acdf0,r3    ! T, lu ensuite en @(r0,r3) pour le pointeur (mot +0)
```

- **Source** : `static const struct { const Eff *list; unsigned long n; } tbl[3]; … tbl[tier].list`,
  `tbl[tier].n` (classes de techniques `TTec*` : un tableau par classe, indexé par `effect_tier`).
- **Lecture** : un seul littéral T ; le champ +4 est atteint par `add #4`. La liste pointée (paires
  `{id, x}`) est une autre table, juste avant.
- **Ghidra** : `(&PTR_DAT_8c2907f0)[tier * 2]` pour le pointeur et `*(int *)(&DAT_8c2907f4 + tier * 8)`
  pour le nombre : deux étiquettes. Typer T en `u32[3][2]` dans `globals.csv` couvre les deux ; typer
  T + 4 seul laisserait un tableau décalé.
- **Niveau** : mwshc (jeu).
- **Preuve** : **observé, non prouvé** (8C2907F0 `TTecBarta_tier_effects`, 8C290898, 8C2908F8,
  8C290B60, 8C290BA8 ; phase 39, [139](139-globals-10.md)).

### P8.84 Deux globales voisines lues comme une seule de 8 octets : `DAT_x._4_4_`

```text
8c05fd6e: mov.l  0x8c05fef8,r4    ! V = 8c47935c (vecteur de 3 flottants)
8c05fd70: mov.l  @(4,r0),r1
8c05fd72: mov.l  r3,@r4           ! V.x
8c05fd74: mov.l  r1,@(4,r4)       ! V.y ; V.z (V + 8) suit
…
8c05fc50: mov.l  0x8c05fd1c,r1    ! 8c479368 : autre statique, juste après V
8c05fc52: mov.l  r0,@r1           ! résultat de sdMultiUnitDownload
```

- **Source** : deux statiques voisines (`static float pos[3]; static long result;`), écrites par
  `snd_update_frame` et `snd_load_se_bank_file`.
- **Ghidra** : sans type, V.z et la statique suivante forment une donnée de 8 octets :
  `DAT_8c479364._0_4_ = …` et `DAT_8c479364._4_4_ = …`. Typer V seul fait apparaître
  `DAT_8c479368` : il faut typer les deux adresses, sinon la mesure des `DAT_` restants augmente.
- **Niveau** : tous.
- **Preuve** : **observé, non prouvé** (8C47935C `snd_listener_pos` et 8C479368 `snd_se_bank_result` ;
  restent 8C479484, 8C480508, 8C341E50 ; phase 39, [139](139-globals-10.md)).

### P2.51 Place du flottant dans le prototype : ordre de chargement des arguments

```text
mov.l  0x118,r0 ; mov.l @(r0,r14),r6  ! 4e argument (entier) chargé d'abord
fmov   @(+0xF8),fr4                   ! puis le flottant
mov.l  0x130,r0 ; mov.l @(r0,r14),r5  ! puis le 2e argument
jsr    entity_capture_node_matrices ; mov r14,r4
```

- **Source** : `entity_capture_node_matrices(void *e, void *obj, float frame, void *buf)`. Les arguments
  sont évalués de droite à gauche **dans l'ordre du prototype** : avec `(e, obj, buf, frame)`, le
  flottant est chargé en premier : DIFF. Les registres (r4..r7, fr4..) ne changent pas.
- **Lecture** : un `fmov … fr4` placé entre deux chargements d'entiers donne la place du flottant
  parmi les paramètres ; à reporter dans le prototype de l'appelée (signatures).
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TObjPlayerEnding.cpp` 8C21F2A0 ; phase 39,
  [138](138-units-32.md)).

### P7.42 Garde `switch (x) { case 0: break; default: return; }` : `tst ; bt L ; bra fin ; nop`

```text
mov.l  @(r0,r14),r0   ! p->hidden (+0xBC4)
tst    r0,r0
bt     L              ! 0 : on continue
bra    fin            ! sinon : sortie
nop
L: …
```

- **Source** : `switch (p->hidden) { case 0: break; default: return; }` au milieu d'une suite de
  retours anticipés. `if (p->hidden) return;`, `if (!p->hidden) {} else return;` et
  `if (p->hidden) { return; } else {}` donnent `bf fin` : DIFF.
- **Voisins** : P7.26 (`switch` à un seul cas), P7.39 (`return` dans un `else`).
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TObjDFUsoTower.cpp` 8C21AEFC et 8C21B064 ; phase 39,
  [138](138-units-32.md)).

### P7.43 Rampe flottante bornée : tests négatifs `if (!(d > a)) … else if (!(b > d)) …`

```text
fcmp/gt fr2,fr0 ; bt L1 ; bra M ; fldi0 fr0     ! d <= 150 : 0
L1: fcmp/gt fr0,fr1 ; bt L2 ; bra M ; fldi1 fr0 ! d >= 200 : 1
L2: fsub fr2,fr0 ; fdiv fr1,fr0                 ! (d - 150) / 50
M:  …
```

- **Source** : `if (!(d > 150.0f)) t = 0.0f; else if (!(200.0f > d)) t = 1.0f; else t = (d - 150.0f)
  / 50.0f;`. La forme positive `if (d > 150) { if (200 > d) t = …; else t = 1; } else t = 0;` donne
  `bf` et les blocs dans l'autre ordre : DIFF.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TObjDFUsoTower.cpp` 8C21AD9C ; phase 39, [138](138-units-32.md)).

### P7.44 Dernier retour booléen après des `return k;` : passer par une locale

```text
bt …; bra fin ; mov #2,r0       ! return 2 : r0 direct
…
jsr quest_flag_get ; mov #23,r4
tst r0,r0 ; subc r14,r14 ; add #1,r14 ; mov r14,r0
```

- **Source** : `long r = quest_flag_get(23) != 0; return r;` (ou `? 1 : 0`, ou `if (…) return 1;
  return 0;`). `return quest_flag_get(23) != 0;` fait écrire les retours précédents dans r14
  (`mov #2,r14`) : DIFF.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TQuestListOnline.cpp` 8C21E054 ; phase 39, [138](138-units-32.md)).

### P7.49 `switch { case 0: case 1: }` sur un octet non signé : pas de test de plage

```text
mov.b @r9,r4 ; extu.b r4,r4 ; extu.b r4,r0
tst r0,r0 ; bt L ; cmp/eq #1,r0 ; bt L ; bra fin ; nop
```

- **Source** : `unsigned char t = i->type; switch (t) { case 0: case 1: … }`. `if (t == 0 || t == 1)`
  (octet non signé ou `long`) donne `mov #1,r0 ; cmp/hs r1,r0` : DIFF.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/unit_8C1C85FC.cpp` 8C1C85FC ; phase 46, [149](149-units-39.md)).

### P8.85 Tableau d'une structure locale initialisé par son constructeur inline : base hissée

```text
mov r15,r12 ; add #80,r12      ! &p.items, hissé
mov #0,r14 ; bra test ; mov #-1,r13
L: mov r14,r5 ; mov #28,r0 ; mul.l r0,r5 ; sts macl,r5 ; mov r12,r4 ; … ; add r5,r4
```

- **Source** : `struct EndPlayerParams { …; EndPlayerParams() { EquipItem *its = items; for (long i = 0;
  i < 2; i++) { EquipItem *it = &its[i]; … } place.… = 0; … } };` puis `EndPlayerParams p;` dans la
  fonction. La même boucle écrite dans la fonction avec `EquipItem *items = p.items;` permute la base
  et la constante -1 (r13/r12) quel que soit l'ordre des déclarations ; sans le pointeur `its`, la
  base est recalculée à chaque tour : DIFF.
- **Lecture** : une suite d'initialisations d'une structure locale (boucle sur un tableau membre puis
  champs) avant toute autre instruction est un constructeur inline (P8.62).
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TObjPlayerEnding.cpp` 8C21F3B8 ; phase 39, [138](138-units-32.md)).

### P8.86 Pointeur, taille et curseur globaux après un appel : l'ordre des affectations fixe les registres

- **Source** : `n = prs_decompress(src, ptr); bin = ptr; bin_size = n; ptr = (char *)ptr + n;`. Les
  écritures sortent dans le même ordre quelle que soit la source (`bin_size` d'abord), mais
  `bin_size = n; bin = ptr;` numérote autrement les registres d'adresse (r1/r3/r4/r5) : DIFF. Essayer
  les permutations des affectations (essayeur de docs/136 § 1).
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TQuestListOnline.cpp` 8C21DF80 et 8C21DC4C ; phase 39,
  [138](138-units-32.md)).

### P4.38 Champ d'une base secondaire écrit par un accesseur inline hérité : `add #k` puis déplacement

```text
image : mov.l @r0,r1 ; tst r1,r1 ; bt fin ; add #4,r1 ; mov #1,r0 ; mov.l r0,@(36,r1)
mwshc : mov.l @r0,r1 ; tst r1,r1 ; bt fin ; mov #1,r0 ; mov.l r0,@(40,r1)      ! p->state = 1
```

- **Source** : `class TQuestListOnline : public QuestListHead, public TShopWindowBase` (base secondaire
  en +4, champ `state` +0x24 de `TShopWindowBase`) ; `if (quest_list_online)
  quest_list_online->set_state(1);` avec `void set_state(long s) { state = s; }` **déclaré dans la
  base**. L'appel convertit `this` vers la base (`add #4`) puis écrit en +0x24. L'accès direct
  `p->state = 1`, la conversion `(TShopWindowBase *)p`, une locale de type base ou
  `p->TShopWindowBase::state` replient le déplacement (+0x28) : DIFF.
- **Lecture Ghidra** : `*(undefined4 *)((int)quest_list_online + 0x28) = 1;`.
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/unit_8C207F98.cpp` 8C20813C, 8C208178, 8C208490, 8C2086FC ;
  phase 40, [140](140-units-33.md)).

### P4.39 Ajusteur `_@k@methode` : émis avec la vtable, par la fonction clé

- **Séquence** : `add #-4,r4 ; mov.l lit(f),r0 ; jmp @r0 ; nop` en fin d'unité (8C21E170).
- **Source** : la méthode `update_state` (slot 5 de `TShopWindowBase`) redéfinie dans une classe à
  base secondaire ; mwshc n'émet l'ajusteur `_@4@update_state__16TQuestListOnlineFv` que si la
  **fonction clé** de la classe (premier virtuel non inline : le destructeur) est définie dans le
  fichier. Un destructeur vide non étiqueté suffit (`TQuestListOnline::~TQuestListOnline() {}`) ;
  définir le constructeur ne suffit pas (vtable externe). Étiquettes distinctes :
  `_update_state__16TQuestListOnlineFv` et `_@4@update_state__16TQuestListOnlineFv`.
- **Preuve** : **prouvé** (`units/TQuestListOnline.cpp` 8C21D744 et 8C21E170, phase 40).

### P2.52 r4 écrit pour une appelée qui ne le lit pas : méthode à `this` inutilisé

- **Séquence** : `mov r13,r4 ; … ; jsr @r0` vers `story_get_cleared_boss_count` 8C21E054, dont le
  corps ne lit jamais r4 (8C21DAD8).
- **Source** : la fonction est une **méthode** dont `this` n'est pas utilisé
  (`long QuestListOnline::story_get_cleared_boss_count()`, appelée `q->story_get_cleared_boss_count()`).
  Son propre corps se recompile à l'identique sous les deux formes ; seul l'appelant distingue.
  Contrepartie de P2.33 (registre fixé non lu) : ici r4 est bien un argument, ignoré.
- **Preuve** : **prouvé** (`units/TQuestListOnline.cpp` 8C21DA2C et 8C21E054, phase 40).

### P8.87 Adresse d'une globale gardée entre deux appels : affectation dans l'argument

```text
image : mov.l lit(work),r13 ; … ; jsr load_file_sct ; mov r13,r5 ; … mov r13,r5 ; jsr ADXT_StartMemIdx
mwshc : mov.l lit(work),r5 ; jsr … ; … mov.l lit(work),r5 ; jsr …          ! adresse rechargée
```

- **Source** : `unsigned char *w; load_file_sct(name, w = bgm_adxt_work);
  ADXT_StartMemIdx(h, w, 0);`. Une locale initialisée à sa déclaration (`void *w = bgm_adxt_work;`),
  un transtypage, `&tab[0]`, un tableau non dimensionné ou défini dans le fichier : mwshc recharge le
  littéral (DIFF de 5 octets).
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/str_can_t_create_ADXT_BGM_d.cpp` 8C100DAC, phase 40).

### P8.88 Affectation en chaîne de deux pointeurs : renumérotation des registres sauvegardés

- **Séquence** (8C041344) : `mov #0,r13 ; … mov.l lit(cur),r14 ; … jsr operator new ; mov.l r13,@r14`
  puis `bt.s ; mov r0,r13` (le résultat de `new` reprend le registre de la constante).
- **Source** : `async_file_reader_request = async_file_reader_cur_request = 0;` puis les autres
  remises à zéro et `heap = new THeap(0x4000, 32);`. Deux affectations séparées (toutes les
  positions essayées, `long z`, fonction inline, locale, `operator delete`, placement `new`) donnent
  r14/r13 échangés (9 octets). `cur = (T *)(req = 0)` corrige les registres mais inverse le pool.
- **Preuve** : **prouvé** (`units/str_TFileServer.cpp` 8C041344, phase 40).

### P7.45 `if (x) {…} else return;` : `bra` mort après la branche

```text
8c208514: mov #1,r0 ; bra 8c20851e ; mov.l r0,@r14 ; bra fin ; nop      ! second bra inatteignable
```

- **Source** : `if (buf) { … if (c->size < 0x400) *done = 1; } else return;`. `if (!buf) return;`
  suivi du corps produit le même code sans le `bra` mort (6 octets de moins, sauts décalés).
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/unit_8C207F98.cpp` 8C208490, phase 40).

### P5.19 Borne non signée `!(a + b > K)` : `cmp/hi ; bt`

- **Séquence** : `mov.l lit(0xBA0),r0 ; add r14,r11 ; cmp/hi r0,r11 ; bt saut` (8C18684C).
- **Source** : `if (!(total + count > 0xBA0)) { … }` (`unsigned long`). `<= 0xBA0` donne
  `cmp/hs r11,r0 ; bf` et `< 0xBA1` déplace la constante (DIFF). Ghidra écrit `< 0xba1`.
- **Preuve** : **prouvé** (`units/str_SET_8C1864D0.cpp` 8C186734 et 8C1868E8, phase 40).

### P8.89 Boucle indice + pointeur : déclaration et incrément `i++, p++`

- **Séquence** : `add #1,r13 ; add #68,r12 ; cmp/gt r13,r14` (indice puis pointeur).
- **Source** : `MapObjectSetEntry *p = area_inline(area); char tmp[4]; long count = counts[area];
  long i; … for (i = 0; i < count; i++, p++) {…}` (8C186A9C). Le pointeur calculé par une
  fonction `inline` à la déclaration fixe r12 ; `p++` dans le corps place l'incrément du pointeur
  avant celui de l'indice ; `count` en `unsigned long` donne `cmp/hi`. Dans une boucle sans appel
  (8C186E1C), déclarer l'indice **avant** le pointeur échange r3/r4. Les 24 ordres de déclaration
  ont été essayés (aucun ne suffit sans la fonction inline).
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/str_SET_8C1864D0.cpp` 8C186A9C, 8C186B5C, 8C186C38, 8C186E1C,
  8C186EBC, phase 40).

### P2.53 Deux structures par valeur : zone d'arguments réservée en deux temps

```text
8c0c1302: mov.l  r3,@(8,r15)      ! 3e mot de la 1re structure (zone déjà réservée plus haut)
8c0c1308: add    #-12,r15         ! 2e réservation
8c0c130a: mov.l  r5,@r15 ; mov.l r3,@(4,r15) ; mov.l r3,@(8,r15)
8c0c1314: jsr    @r0              ! entity_set_xz_velocity_toward 8C04467C
8c0c1316: fmov   @r1,fr4          ! le flottant reste en fr4
8c0c1318: add    #24,r15          ! libération des deux zones en une fois
```

- **Source** : `entity_set_xz_velocity_toward(this, pos, dest, speed)` avec
  `struct Vec3f { float x, y, z; }` passées par valeur (P2.13 pour 8 octets).
- **Lecture** : chaque `add #-k,r15` empile une structure ; les mots rangés avant lui sont à
  `+k` de la zone au moment du `jsr`. La libération peut tomber dans le délai d'un `bra`
  (`jsr ; … ; bra fin ; add #12,r15`, 8C044D4C). Les registres d'arguments restent libres ;
  l'appelée lit sa pile entrante (`fi.stack`) dans la zone.
- **Niveau** : `-O4`. **Ghidra** : une structure de plus de 4 octets n'entre dans aucun registre
  du modèle SH-4 (`maxsize 4`) : elle va sur la pile, à la bonne place.
- **Preuve** : **prouvé** pour la forme (`units/TObjNpcTown.cpp`, appels de 8C044534 et 8C04467C) ;
  règle AA3 de [141](141-signatures-12.md) (9 fonctions).

### P2.54 Appel par `jsr @rN` avec rN registre d'argument : arité bornée

```text
8c0e553c: mov    r4,r0
8c0e553e: mov.l  r1,@(r0,r3)
8c0e5540: jsr    @r5              ! r5 porte l'adresse de TObjEneBeast_init_variant
8c0e5542: mov.l  @r15,r4          ! seul argument : this
```

- **Lecture** : l'appelant garde l'adresse de l'appelée dans r5 (pointeur de fonction hissé).
  Aucun argument ne peut alors passer en r5, ni au-delà : l'arité s'arrête à r4.
- **Preuve** : **observé** ; preuves `def` 24/24, `decl` 60/60, en-têtes Katana 2/2 (règle AA9
  de [141](141-signatures-12.md)). Complète le piège « registre de la cible » de P2.46.

### P2.55 Sauvegarde de contexte `stc.l Rn_BANK,@-r15` : tous les registres « lus »

```text
8c38633e: mov.l  r7,@-r15 ; mov.l r6,@-r15 ; … ; mov.l r0,@-r15
8c38634e: stc.l  r7_bank,@-r15 ; … ; stc.l r0_bank,@-r15
8c38636e: fmov   fr15,@-r15 ; …   ! fr15..fr0
```

- **Source** : assembleur Shinobi (`syFbrSwitchToFiber` 8C38628C saute en 8C38631C).
- **Lecture** : le flot voit r4..r7 et fr4..fr11 lus par toute fonction qui atteint ce code
  (`mwExecIdleSvr`, `mwReturnToMain`). L'arité vient de l'en-tête Katana, pas du flot.
- **Preuve** : **observé** (règle AA4 de [141](141-signatures-12.md), 4 fonctions).

### P2.56 Structure de 8 octets par valeur relayée telle quelle (appel virtuel ou direct)

```text
8c029dc0: mov    r15,r0
8c029dc2: add    #4,r0            ! pile entrante (après sts.l pr)
8c029dc4: add    #-8,r15          ! nouvelle zone d'arguments
8c029dc6: mov.l  @r0,r1 ; mov.l @(4,r0),r0
8c029dca: mov.l  r1,@r15 ; mov.l r0,@(4,r15)
8c029dce: mov.l  @(24,r4),r0      ! vtable, slot 60 (+0xF8)
8c029dd6: jsr    @r0
8c029dda: bra    fin ; add #8,r15 ! libération dans le délai
```

- **Source** : `void player_add_status_effect(TObjPlayer *p, Attack a) { … p->apply_attack_status(a); }`
  avec `struct Attack { long type; float power; }` (P2.13).
- **Lecture** : une fonction qui recopie ses deux mots de pile entrante dans une zone de 8 octets
  avant un appel relaie une structure par valeur ; r5.. restent libres. Les appels virtuels des
  slots 25, 60, 61 et 85 de `TObjAction` (vptr +0x18) ont tous cette zone (82 + 2 + 2 + 3 sites).
- **Ghidra** : avec le type `Attack` (8 octets) le paramètre va sur la pile à la bonne place
  (`f32 TObjAction_receive_attack(TObjAction *this, void *arg2, void *arg3, Attack attack)`).
- **Niveau** : `-O4`. **Preuve** : forme **prouvée** par P2.13 (`units/TItemEffHeaven.cpp`) ;
  relais **observé** (8C029DC0, 8C048AA6, 8C048B3A ; règle AB1 de [143](143-signatures-13.md)).

### P8.96 `create(rec)` : `mov r4,r6` vers un constructeur qui relaie r6 au constructeur parent

- **Séquence** : `TObjMapWarpForest_create` (8C034032) appelle le constructeur avec `rec` recopié
  de r4 dans r6 ; le constructeur ne touche pas r6 et appelle `TObjWarpBase_ctor`, qui le lit.
- **Idiome** : `new TObjMapWarpForest(parent, rec)` puis `: TObjWarpBase(parent, rec)`.
- **Lecture** : le dernier registre relayé est un paramètre quand chaque appelant l'écrit par
  copie d'un autre de ses paramètres. Avec un chargement au site (`quad_sprites_create_all`),
  les preuves `TQuadSprite*_ctor (this, parent)` l'omettent (même code) : pas de conclusion.
- **Preuve** : **observé** ; preuves `def` 6/6 pour la forme copie (règle AB7 de
  [143](143-signatures-13.md)).

### P8.90 Constante hissée avant une boucle évitable : écriture de r0 morte sur un chemin

```text
8c1f7450: mov.w  0x8c1f74b2,r0    ! 0x40C, pas de la boucle
8c1f7454: cmp/hs r7,r4
8c1f7458: bt.s   0x8c1f746e       ! boucle évitée : r0 jamais relu sur ce chemin
8c1f745e: add    r0,r3            ! dans la boucle : r0 relu
8c1f7472: rts
```

- **Lecture** : P2.46 (« pas d'écriture morte ») vaut par site, pas par chemin. Un invariant
  hissé avant une boucle qui peut ne pas tourner laisse r0 « frais » sur le chemin qui l'évite.
  Ce r0 n'est pas une valeur de retour (`ask_dic_cache_init` 8C1F7446).
- **Garde** : une valeur fraîche qui est aussi relue sur un autre chemin ne prouve rien (règle
  AA2 de [141](141-signatures-12.md)).
- **Preuve** : **observé** (8C1F7446) ; sans ce cas, les chemins frais disent « valeur » dans
  395/397 preuves et 70/70 en-têtes.

### P4.40 Objet local à destructeur : corps déplié à chaque sortie

```text
8c1a8884: mov.l  lit(TGStream::TGStream),r0 ; mov r4,r5 ; mov r15,r4 ; jsr @r0 ; mov #1,r6
8c1a8896: mov.l  @(40,r15),r0 ; tst r0,r0 ; bf +4      ! ~TGStream déplié : if (!entry) ADXF_Close
8c1a889c: mov.l  lit(ADXF_Close),r0 ; jsr @r0 ; mov.l @(32,r15),r4
8c1a88a2: mov.l  @(36,r15),r0 ; tst r0,r0 ; bf …      ! if (!mode) TmpBufRelease("TGStream")
8c1a88b0: bra    fin ; mov #-1,r0
```

- **Source** : `TGStream s(name, 1); … if (size <= 0) return -1; … return n;` avec une classe
  à constructeur hors ligne et destructeur non virtuel défini avant les appelants. Le corps du
  destructeur est déplié à chaque `return` ; la valeur rendue est calculée avant
  (`return s.entry->unpacked_size;` : `mov.l @(40,r0),r12` dans le délai du test du destructeur).
  Le destructeur hors ligne (drapeau `short`, `operator delete` de classe) est émis à part.
- **Lecture Ghidra** : variables locales `local_1c`, `local_18`… lues après l'appel du
  constructeur ; les tests `if (local_14 == 0) ADXF_Close(local_1c)` répétés avant chaque sortie.
- **Inline imbriqué** : une recherche inline qui appelle un `strcmp` inline demande
  `#pragma inline_depth(2)` autour de l'appelant (P3.9) ; sinon le `strcmp` reste un appel.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/areas_8C1A8344.cpp` 8C1A8878,
  8C1A89EC, 8C1A8B10, 8C1A8C38, phase 41, [142](142-units-34.md)).

### P5.20 `-1 < hi` : la constante à gauche garde -1 en registre

```text
image   : mov.l @r13,r10 ; mov #-1,r1 ; mov r10,r11 ; add r1,r11 ; cmp/gt r1,r11 ; bf.s …
hi > -1 : mov.l @r13,r10 ; mov r10,r11 ; add #-1,r11 ; mov #-1,r1 ; cmp/gt r1,r11 …
```

- **Source** : `hi = n - 1; if (-1 < hi && list[hi].id > id)`. `hi > -1` et `hi >= 0` donnent
  `add #-1` (ou `cmp/pz`) et décalent tout le reste.
- **Preuve** : **prouvé** (`units/str_TItemCondition.cpp` 8C1928C8, phase 41).

### P5.21 Plafond `x = x < K ? x : K` : borne en registre

```text
8c1a84fa: cmp/gt r4,r9            ! r9 = 0x40000 hissé avant la boucle
8c1a84fc: bf     +4
8c1a84fe: bra    suite ; nop
8c1a8502: mov    r9,r4
```

- **Source** : `left = left < 0x40000 ? left : 0x40000;`. `if (left > 0x3FFFF) left = 0x40000;`
  charge 0x3FFFF du pool et ne hisse pas 0x40000 ; `if (left >= 0x40000)` donne `cmp/ge`.
  Le hissage de la borne (et du diviseur 0x800 de `(left + 0x7FF) / 0x800`) en r8/r9 vient de
  la forme ternaire.
- **Preuve** : **prouvé** (`units/areas_8C1A8344.cpp` 8C1A84B0, phase 41).
- **Variante `(long)(t / 440 + 1) * 440`** : quotient non signé (`__l_divu`) puis produit signé ;
  440 est rechargé du pool après l'appel. `(t / 440 + 1) * 440` en non signé garde 440 dans un
  registre sauvegardé (r14) (`units/str_TGS_JAPANESE_SFD.cpp` 8C0C6728).

### P5.22 `c - 'A' == 1` : `add #-65 ; cmp/eq #1`

- **Source** : `if (name[0] - 'A' == 1)` sur un `char` (`exts.b` puis `add #-65`). `name[0] == 'B'`
  donne `cmp/eq #66`. **Preuve** : **prouvé** (`units/str_d_s.cpp` 8C1C7C74, phase 41).

### P7.46 Attente en tête : `for (;;) { if (f() == K) break; g(); }`

```text
8c1a8600: mov.l lit(ADXF_GetStat),r0 ; jsr @r0 ; mov r13,r4
8c1a8606: cmp/eq #3,r0 ; bt sortie
8c1a860a: mov.l lit(loading_wait_frame),r0 ; jsr @r0 ; nop
8c1a8610: bra 0x8c1a8600 ; nop
```

- **Source** : `for (;;) { if (ADXF_GetStat(f) == 3) break; loading_wait_frame(); }`.
  `while (ADXF_GetStat(f) != 3) loading_wait_frame();` place le test en bas (`bra test` initial,
  `bf corps`). Ghidra écrit les deux en `while (… != 3)`.
- **Preuve** : **prouvé** (`units/areas_8C1A8344.cpp` 8C1A85F0, 8C1A863C, 8C1A882C, phase 41).

### P7.47 `case a: case b:` : deux `bt` puis `bra`, contre `||` : `bt` puis `bf`

- **Image** : `cmp/eq #14,r0 ; bt X ; cmp/eq #17,r0 ; bt X ; bra autre ; nop`.
- **Source** : `switch (n) { case 14: case 17: …; break; default: …; break; }`. `if (n == 14 ||
  n == 17)` donne `bt X ; cmp/eq #17 ; bf autre` (4 octets de moins).
- **Preuve** : **prouvé** (`units/str_d_s.cpp` 8C1C7C74, phase 41).

### P8.91 Expression répétée dans un ternaire inline : CSE partielle

```text
image : mov.l @end,r10 ; mov.l @pos,r1 ; mov r10,r0 ; sub r1,r0 ; cmp/pl r0 ; … ; sub r1,r10
local : mov.l @pos,r1 ; mov.l @end,r10 ; sub r1,r10 ; cmp/pl r10 ; …
```

- **Source** : `long available() { return end - pos > 0 ? end - pos : 0; }` (l'expression écrite
  deux fois, comme une macro). mwshc partage la comparaison mais recalcule `end - pos` dans la
  branche. Avec `long n = end - pos; return n > 0 ? n : 0;` la soustraction n'est faite qu'une
  fois et l'ordre des chargements change.
- **Preuve** : **prouvé** (`units/areas_8C1A8344.cpp` 8C1A84B0, phase 41).

### P8.92 Locale `short` dans une chaîne d'additions : extension paresseuse

- **Image** : `mov.w @(10,r13),r0 ; mov r0,r10` (pas d'`exts.w`), plus loin `add r10,r9` après
  `add #1,r10`, et `exts.w r9,r5` seulement à l'écriture dans un champ `long`.
- **Source** : `short wave_id, id;` puis `id = w->id + 10000 + wave_id; … wave_id++;` et
  `ev.id = id;`. Avec des `long`, mwshc étend à la lecture (`exts.w r0,r10`) ; avec `wave_id`
  seul en `short`, il étend avant l'addition.
- **Preuve** : **prouvé** (`units/unit_8C250170.cpp` 8C2502F0, phase 41).

### P8.93 Boucles imbriquées : variable externe distincte, incréments dans l'en-tête

- **Symptôme** : compteur interne, compteur global et curseur tournés entre r9..r13.
- **Source** : la boucle des étages a sa propre variable (`f`), distincte du `i` des boucles
  d'en-tête ; les incréments sont dans l'en-tête (`for (j = 0; j != n; j++, src++, count++)`,
  `for (…; j++, dst++)`) ; l'ordre des déclarations (`long i, n, count; FloorItem *dst; long f;
  FloorItem *src; long j;`) fixe le reste. Une locale booléenne `long on = (flags & 1) != 0;`
  prend r14 (P3.2) et décale tout le reste.
- **Preuve** : **prouvé** (`units/str_TItemCondition.cpp` 8C192CCC, 8C192DBC, phase 41).

### P8.94 `short` lu d'une table : le type de la locale place l'`exts.w`

- **Image** : `mov.w @(r0,r3),r4 ; exts.w r4,r12` (longueur) et `exts.w r0,r11` (décalage) au
  chargement ; l'indice `k` et la valeur `v` gardent `exts.w` à l'usage.
- **Source** : `short k; short v; long len; long off; char *s;` (dans cet ordre) ; tout en `short`
  ou tout en `long` déplace les extensions et les registres.
- **Preuve** : **prouvé** (`units/str_d_s.cpp` 8C1C80D0, phase 41).

### P8.95 Copie de structure : l'alignement des membres fixe la largeur

- **Image** : boucle `mov.l @r3+,r0 ; dt r1 ; mov.l r0,@r4 ; mov.l @r3+,r0 ; mov.l r0,@(4,r4) ;
  bf.s ; add #8,r4` (10 tours pour 0x50 octets).
- **Source** : `npc_template = saved;` sur une structure dont les membres sont des `long` (avec
  quelques `char` au milieu). Une structure faite seulement de `char` est copiée octet par octet
  (`mov.b`, 40 tours de 2). Même règle pour les copies de 0x24 octets (`*dst = *src`, 4 tours + 1).
- **Preuve** : **prouvé** (`units/unit_8C10BEB8.cpp`, `units/str_TItemCondition.cpp`, phase 41).

### P8.97 Éléments d'un tableau à indice constant : un `DAT_` par élément

```text
8c0c664a: mov.l  0x8c0c66d8,r4    ! B = 8c311c94 (8 NjsSprite de 0x20 octets)
8c0c6650: jsr    @r0               ! njDrawSprite2D(&B[0], 0, …)
8c0c665a: mov.l  0x8c0c66d8,r4    ! même littéral B
8c0c6660: jsr    @r0
8c0c6662: add    #32,r4            ! &B[1] dans le délai
```

- **Source** : `njDrawSprite2D(&demo_sprites[k], k, -150.0f, 0)` pour k = 0..7 ; même forme pour
  les sphères de collision (`entity_alloc_collision_spheres(e, &spheres, n)`, 0x2C octets par sphère).
- **Ghidra** : sans type, chaque `B + k * taille` devient un `DAT_` distinct (`DAT_8c311cb4`,
  `DAT_8c311cd4`…). Typer B en tableau (`u32[8][8]`) les ramène tous à `&B[k]` ; c'est une source
  importante de `DAT_` restants (5 tableaux de sprites, 73 tables de sphères en phase 42).
- **Borne** : le dernier indice constant, ou la donnée suivante (nom de classe, chaîne).
- **Niveau** : tous.
- **Preuve** : **observé, non prouvé** (8C0C6644 `draw_sprite_8C0C6644`, 8C31454C `TTitleScreen_render` ;
  phase 42, [145](145-globals-11.md)).

### P8.98 Définition de longueur variable lue par un `switch` : borne calculée sur les tailles par type

```text
d = def + 8; n = def[0];
while (n--) switch (*d) { case 0: … d += 5; break; case 1: … d += 9; break; … }
```

- **Source** : `window_parts_create(w, def)` (8C0E1CD0) : en-tête `{nombre, répétitions}` puis des
  parties dont la taille dépend du type (5, 9, 11, 7, 7, 7, 12, 14, 7, 1, 1, 3, 3 mots pour les types
  0 à 12). La définition de fenêtre (0x20 octets, lue par `TWindowBase_init`) pointe en +0x14 sur la
  définition des parties.
- **Lecture** : la taille exacte d'une table se calcule en rejouant le `switch` sur la ROM
  (`build/p42-us2/win.py`) ; les 54 tables de la phase 42 se décodent sans type inconnu et sans
  chevaucher une globale voisine.
- **Niveau** : tous.
- **Preuve** : **observé, non prouvé** (8C325E14 140 mots, 8C326474 226 mots ; phase 42,
  [145](145-globals-11.md)).

### P8.99 Indice relu dans l'indice du tableau : l'indice prend le registre d'argument

```text
8c1953e6: mov.w @(6,r14),r0 ; mov #12,r1
8c1953ea: mov.l lit(map_enemy_states),r5 ; exts.w r0,r4   ! indice en r4, table en r5
8c1953fc: cmp/gt r1,r4                                   ! meme r4 pour la borne
```

- **Source** : `short i = cmd->item.entity; s = map_enemy_states[cmd->item.entity]; s.drop = 0xFFFF;
  if (!(i > 0xB4F)) map_enemy_states[i] = s;` (le champ relu dans l'indice). `map_enemy_states[i]`
  donne le meme code avec r4 et r5 echanges ; pointeur d'element, accesseurs inline, `long i` sans effet.
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouve** (`units/subcommand_handlers_8C1951DC.cpp` 8C1953B0, phase 42, [144](144-units-35.md)) ;
  meme forme deja dans `units/subcommand_handlers_8C054448.cpp`.

### P8.100 Objet local a constructeur inline : declare au point d'usage, il passe en tete de pile

```text
8c19550c: … add #-76,r15            ! cmd en sp+0, ItemData en sp+44, etat en sp+64
8c195596: jsr ItemData_clear ; add #44,r4
… plus loin : jsr init__9FloorItemFv ; add #4,r4   ! constructeur de cmd seulement apres les tests
```

- **Source** : `MapEnemyState s; ItemData item; … if (!item_data_is_valid(&item)) return; …
  DropItemCmd cmd;` (constructeur inline qui appelle `item.init()` puis ecrit l'en-tete). Declare en tete,
  le constructeur s'execute avant les retours anticipes. La derniere locale declaree prend sp+0 ;
  les premieres prennent les adresses hautes.
- **Corollaire** : un `init()` inline appele directement est deplie (`floor_item_register`) ; appele
  depuis le constructeur inline (profondeur 2) il est emis hors ligne apres la premiere fonction qui
  l'appelle (8C195670 `init__9FloorItemFv`, termine par `jmp ItemData_clear` sans rendre `this`).
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouve** (`units/subcommand_handlers_8C1951DC.cpp` 8C19550C, 8C19569C, 8C195884, 8C195670).

### P7.48 Table de `switch` qui couvre une valeur sans code : `case N: break;` explicite

```text
8c1cc4dc: mov #24,r0 ; cmp/gt r0,r1 ; bf … ; bra fin      ! borne 24 et non 23
8c1cc4fc: .long case0 … case23, fin                         ! 25e entree = sortie
```

- **Source** : `switch (frontend_next_screen) { case 0: … case 23: …; break; case 24: break; }`. Sans
  `case 24`, mwshc borne a 23 et la table a 24 entrees.
- **Preuve** : **prouve** (`units/unit_8C1CC0B0.cpp` 8C1CC4D4, build de mars, phase 42).

### P8.101 Pointeur d'element puis `+=` : l'adresse de base est calculee avant l'indice

- **Source** : `LobbyItemEntry *x = p->items; x += i; LobbyItem *e = &x->item;` donne `add #32,r4 ;
  add r5,r4 ; add #4,r4` (8C01BB7C). `&p->items[i].item` replie `+0x24` ; `p->items + i` ajoute
  l'indice avant la base.
- **Preuve** : **prouve** (`units/str_Date_01_08_28_10_56_Revi.cpp`, plug-in R3, phase 42).

### P8.102 Macro de dessin contre fonction inline : l'indice de table est réévalué à chaque usage

```text
mov.l lit(T+0x1E4),r8 ... mov.l @r14,r0 ; mul.l r3,r0 ; sts macl,r0 ; mov.l @(r0,r4),r4   ! à chaque champ
```

- **Source** : `#define SPRITE_DRAW(sp, t, p) { … tab[t].texlist … tab[t].tex … tab[t].w … tab[t].h … }`
  appelé avec `f->tex + 12` : l'image relit `f->tex` et refait `* 40` pour chacun des quatre champs,
  les décalages `0x1E4`, `0x1E8`, `0x1F4`, `0x1F8` étant hissés. Une fonction `inline` évalue
  l'argument une fois (registre conservé) : DIFF. Avec un indice constant (`18`), la macro donne
  `mov.l lit(T),r3 ; mov.l lit(off),r1 ; mov r3,r0 ; add r1,r0` ; avec une variable valant 12
  (`t = 12;`), l'ordre devient `mov.l lit(off),r0 ; mov.l lit(T),r1 ; add r1,r0` et
  `mov.l @(r0,r1)` avec r0 = table, r1 = décalage.
- **Niveau** : `-O4` (plug-in R3).
- **Lecture Ghidra** : trois blocs identiques de quad (`njQuadTextureStart` … `njQuadTextureEnd`).
- **Preuve** : **prouvé** (`units/TEF_LensFlare.cpp` 8C09F8C0 ; phase 48, [151](151-units-41.md)).

### P8.103 Pointeur parcouru (`s++`) contre `&g.tab[i]` : les lectures d'une autre globale restent dans la boucle

- **Source** : `PadState *s = pad_system.pad; for (i = 0; i < 4; i++, s++) clear(s);` où l'inline
  `clear` copie les champs de `pad_null_periph` : l'image relit ces champs à chaque tour (pas de
  pile). Avec `clear(&pad_system.pad[i])`, mwshc sait que les écritures ne touchent pas l'autre
  globale, hisse les lectures et les range sur la pile (420 octets au lieu de 160) : DIFF. Même
  recette pour `Periph **pp = pad_system.periph; … *pp++` et `*pp = p; *cp = 1; n++; pp++; cp++;`
  (ordre des incréments de l'image).
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/unit_8C01D8D4.cpp` 8C01D9DC, 8C01DA7C, 8C01DAF0 ; phase 48).

### P8.104 `f(a, ++c, n)` vers une inline : `add #16,c` dans le délai du premier appel

```text
mov.l @(12,r11),r10 ; mov.l lit(total),r0 ; jsr @r0 ; add #16,r11
```

- **Source** : `long a = c->area; long n = c->data_size; copy(a, ++c, n);` (inline
  `copy(long area, void *src, long n)` qui appelle d'abord une fonction). `copy(c->area, c + 1,
  c->data_size)` ou `c++;` en instruction descendent l'addition jusqu'au `njMemCopy` : DIFF.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/str_SET.cpp` 8C150584, 8C1501D4 ; phase 48).

### P8.105 Deux moitiés d'une fonction : blocs `{ }` ou inline à locales propres, ordre des déclarations

- **Source** : `map_sets_assign_entity_ids` : la partie objets dans un bloc `{ unsigned long ent;
  unsigned long state; long area; long count; long i; … }`, la partie ennemis dans une inline
  (sans inline imbriquée) aux locales `ent, state, p, i, count, area` et `short ent`. Les mêmes
  variables partagées par les deux boucles donnent d'autres registres. Le plug-in R3 colorie selon
  l'ordre des déclarations (`long i; unsigned long k; long j;` dans 8C01D8D4 ; `long n; DatChunk *c;`
  dans 8C15064C) : quelques ordres suffisent (essais groupés, au plus 60).
- **Compteur `short`** : `short ent; … ent += p->num_children;` ajoute le `mov.w` brut (r0) tandis que
  `state` (`unsigned long`) reçoit `exts.w r0,r1` ; avec `ent` long, un seul `exts.w r0,r0` : DIFF.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/str_SET.cpp` 8C14FCE8, 8C14FE44 ; `units/unit_8C01D8D4.cpp`).

### P8.106 Structure passée par valeur : le membre `Vec3` est recopié par l'appelée

- **Séquence** : prologue qui recopie `a.pos`, `b.pos` (et `a.n`) des arguments de pile vers des
  locales, puis à chaque tour `tmp = pos` avant `njAddVector(&tmp, …)` et `tmp = pos` après.
- **Source** : `CollSphere *f(SphereSet a, SphereSet b)` avec `Vec3 pa = a.pos; … pa = a.pos;` : les
  copies intermédiaires sont du compilateur. Les appelants copient les 24 octets par
  `mov.l @r4+ ; dt ; mov.l` (3 tours de 8 octets). Emplacements de pile : `Vec3 pa, pb, va, vb;`
  déclarés en tête dans cet ordre (plug-in R3).
- **Preuve** : **prouvé** (`units/unit_8C0524FC.cpp` 8C052AAC ; phase 48).

### P8.107 Place des paramètres flottants dans la liste : ordre d'évaluation des arguments

- **Séquence** : appel à 7 arguments (r4..r7, deux mots de pile, fr4, fr5) ; l'image calcule la
  couleur `t[n + 1]` (r7) juste après les `push`, puis `mova` de fr5 et fr4 ; avec les `float` en fin
  de liste, mwshc charge fr5 avant la couleur.
- **Source** : `draw_polygon(float *c, WinState *s, float dz, float r, unsigned long color, long a,
  long end)` : les registres ne changent pas (fr4/fr5 suivent l'ordre des seuls flottants), seul
  l'ordre d'évaluation suit la liste. L'export Ghidra met les flottants à la fin : ne pas s'y fier.
- **Indice** : `t[(long)(n + 1)]` avec `n` `unsigned long` pour garder `add #1 ; shll2` (P8.44).
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TWindowStatus.cpp` 8C0E2BF0 ; phase 50, 4 ordres essayés).
  Phase 52 : `draw_text_at_depth(float x, float y, char *s, long color, float z)` (texte chargé avant
  `y` dans l'image ; `units/TAdStartMenu.cpp` 8C1CB038).

### P8.108 `for (long i = …)` (portée de boucle) contre `long i;` en tête : autres registres

- **Séquence** : feuille qui sauve r13/r14 pour l'indice et `&max` (8C1BDD8C) ; ou trois boucles d'une
  fonction dont l'indice reste en r12 et la constante -1 en r11 (8C188C58).
- **Source** : chaque boucle déclare son indice (`for (long i = 0; …)`) ; un seul `long i;` en tête
  donne l'indice en r11 puis r13 et la constante en r12. Dans la feuille, la forme `for (long i …)`
  avec `if (max < t[i]) break;` est la seule des cinq essayées qui garde r13/r14.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TWindowInputNumber.cpp` 8C1BDD8C ; `units/TShopItemListWindow.cpp`
  8C188C58 ; phase 50).

### P8.109 Booléen matérialisé par `movt` : inline qui rend `!(flags & 1)`

- **Séquence** : `mov.l @(52,r9),r0 ; tst #1,r0 ; movt r0 ; tst r0,r0 ; bt suite` dans
  `if (!pl || …)`.
- **Source** : `long is_closed() { return !(window_flags & 1); }` puis `if (!pl || w->is_closed())`.
  `!!(f & 1)` ou `(f & 1) != 0` négué donnent `subc` ; `(f & 1) == 0` ou un `unsigned char` rendu
  donnent d'autres suites.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TWindowStatus.cpp` 8C0E342C ; phase 50).

### P8.110 Copie de structure par une temporaire : inline qui rend la structure par valeur

- **Séquence** : `add #-20,r15` ; recopie de 20 octets d'un tableau global vers la pile (boucle de
  2 tours de 2 mots puis 1 mot), puis de la pile vers le tableau du membre (même boucle).
- **Source** : `static inline ItemData shop_get_tool(long i) { return shop_tool_items[i]; }` et
  `items[i] = shop_get_tool(i);`. `ItemData d = g[i]; items[i] = d;` (ou `d = g[i];`) : la temporaire
  disparaît (copie directe).
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TShopItemListWindow.cpp` 8C188C58 ; phase 50).

### P8.111 `c ? 0 : f()` : la branche nulle d'abord, l'appel après le pool

- **Séquence** : `tst r0,r0 ; bt L_appel ; bra L_test ; mov #0,r0` puis un literal pool, l'appel en
  `L_appel` après le pool, et `L_test : tst r0,r0`.
- **Source** : `f(pads, b, 6, 1) || ((input_flags & 0x20) ? 0 : g(&keyboard, b, 6, 1))` (macro) ;
  `!(flags & 0x20) ? g(…) : 0` place l'appel d'abord.
- **Pile** (même fichier) : de deux locales agrégats, la première déclarée prend l'adresse la plus
  haute (`QuadTexture q; float uv[4];` : uv en r15+0, q en r15+16 ; `Point2Col pc; Point2 p[3];
  unsigned long col[3];` : col, p, pc).
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TWindowInputNumber.cpp` 8C1BD6E4, 8C1BDB14 ; phase 50).

### P8.112 `if/else` puis un seul `return` : `bra fin ; nop`

- **Séquence** : fin de branche `mov #0,r0 ; mov.l r0,@(36,r14) ; bra fin ; nop` (l'écriture de l'état
  n'est pas dans le délai), juste après un appel conditionnel (`if (delta > 0) snd(…)`), alors que la
  branche voisine `mov #7,r0 ; bra fin ; mov.l r0,@(36,r14)` remplit le délai.
- **Source** : `if (check) { …; state = 7; } else { …; state = 0; } return;`. Deux `return` (un dans
  chaque branche) remplissent les deux délais ; un `switch` ou une fonction inline n'y changent rien.
- **Niveau** : `-O4` (plug-in R3).
- **Variante** (`switch`) : dans `if (c) { switch (b) { case 1: …; break; case 2: …; break; } return; }
  else { … }`, le dernier cas sort par `mov.l r1,@(r0,r12) ; bra fin ; nop` ; sans le `return;` après le
  `switch`, l'écriture passe dans le délai (5 essais : `return` dans un cas, `default`, `if/else if`).
- **Variante** (`return;` en fin de première branche) : `if (c) { …; clamp(…); return; } else { … }`
  donne `fcmp/gt ; bf X ; fmov fr3,@r13 ; bra fin ; nop` en fin de branche ; sans le `return;`, la
  dernière écriture conditionnelle passe dans le délai (`bf fin ; bra fin ; fmov`), 2 octets de moins.
- **Variante** (`switch` à retombées, phase 58) : `case 9: if (f()) state = 10; else state = 3;
  return;` garde `mov.b ; bra fin ; nop` dans la branche `else` ; avec `break;`, l'écriture passe dans
  le délai et la table de sauts décale le cas suivant de 2 octets (`units/TWindowSubMag.cpp` 8C190DB4,
  5 essais).
- **Preuve** : **prouvé** (`units/TShopJudgmentItemWindow.cpp` 8C19C01C, 8C19C43C ; phase 52, 4 essais ;
  `units/TDisplayTest.cpp` 8C1A5C40 ; variante `return;` : `units/TWindowFukidasi.cpp` 8C0E0468,
  phase 54).

### P8.113 `#pragma auto_inline off` autour de la définition de l'appelée

- **Séquence** : l'image garde `jsr close_dialog` (8C1CAD50) dans 8C1CBA78, mais la source recompilée
  recopie le corps (l'appelée est définie plus haut, P1.19) ; dans la même unité, `set_description`
  (8C1CADF8) est bien recopiée dans 8C1CB684.
- **Source** : `#pragma auto_inline off` juste avant la **définition** de l'appelée, `#pragma
  auto_inline reset` juste après. Le pragma placé autour de l'appelant n'a aucun effet. Sous le
  pragma, une fonction définie dans la classe est encore dépliée au premier niveau, mais pas une
  seconde fonction de classe appelée par elle (`reopen()` dans `restore_sub_menu()`) : écrire alors
  son corps avec une locale (`Menu *m = sub_menu; if (m) { … }`).
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TAdStartMenu.cpp` 8C1CAD50, 8C1CB0A0, 8C1CBA78, 8C1CB38C ; phase 52).

### P8.114 Octet `&= ~0x80` contre `&= 0x7F`

- **Séquence** : `mov r14,r0 ; add #48,r0 ; mov.b @r0,r3 ; mov.l lit(FFFFFF7F),r1 ; extu.b r3,r3 ;
  mov #48,r0 ; and r1,r3 ; mov.b r3,@(r0,r14)`.
- **Source** : `item.data1[4] &= ~0x80;` (`unsigned char`). `&= 0x7F` donne `extu.b r0,r0 ; and
  #127,r0` (constante immédiate).
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TShopJudgmentItemWindow.cpp` 8C19BE68 ; phase 52).

### P8.115 `switch` interne contre `||` sur des égalités consécutives

- **Séquence** : `mov.b @r0,r0 ; exts.b r0,r0 ; cmp/eq #4,r0 ; bt L ; cmp/eq #5,r0 ; bt L ;
  cmp/eq #6,r0 ; bt L ; bra fin ; nop`.
- **Source** : `switch (selection) { case 4: case 5: case 6: … break; }` dans la branche. Le test
  `selection == 4 || selection == 5 || selection == 6` donne `cmp/eq #4 ; bt ; add #-5 ; extu.b ;
  mov #1,r0 ; cmp/hs` (intervalle).
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TAdStartMenu.cpp` 8C1CAF70 ; phase 52).

### P8.116 Inline à deux arguments flottants : le dernier argument est évalué d'abord

- **Séquence** : `jsr njCos ; … ; fmul fr0,fr15 ; … ; jsr njSin ; fadd fr0,fr15` (le premier résultat
  reste dans un registre sauvegardé à travers le second appel), puis les deux écritures après le
  second appel ; un registre flottant sauvegardé de plus (fr12) que la forme en deux affectations.
- **Source** : petite fonction inline `set_point(Vec2f *p, float y, float x) { p->x = x; p->y = y; }`
  appelée `set_point(&p[0], r * njSin(a) + o.y, r * njCos(a) + o.x)` : les arguments sont évalués de
  droite à gauche, donc le paramètre écrit en dernier dans la liste est calculé le premier. Deux
  affectations `p[0].x = … ; p[0].y = …;` écrivent `x` avant l'appel de `njSin` (pas de registre gardé).
- **Niveau** : `-O4` (plug-in R3).
- **Lecture Ghidra** : `NStack_54.x = fVar4` écrit loin du calcul, après les écritures de la structure.
- **Preuve** : prologue et premier sommet **prouvés** jusqu'au premier `njDrawTriangle2D` dans
  `units/TWindowFukidasi.cpp` (`draw_tail` 8C0DF510 ; la fonction reste sans étiquette, adressage de
  la fin) ; phase 54.

### P8.117 `if (f() == 0) return 1; return 0;` : `tst ; bf L0 ; bra fin ; mov #1,r0 ; L0: mov #0,r0`

- **Séquence** : `jsr f ; … ; tst r0,r0 ; bf L0 ; bra fin ; mov #1,r0 ; L0: mov #0,r0 ; fin:` dans une
  fonction à épilogue commun.
- **Source** : `if (window_overlaps_hud_windows(this, out, &target_width) == 0) return 1; return 0;`
  (même code avec `if (!f()) return 1; else return 0;`). `return !f();` et `return f() == 0;`
  donnent `tst ; movt r0` ; `return f() ? 0 : 1;` aussi.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TWindowFukidasi.cpp` `follow_owner_offset` 8C0E0688 ; phase 54).

### P8.118 Octet global relu dans une locale `unsigned char` : double `extu.b` puis index

- **Séquence** : `mov.b @r0,r1 ; extu.b r1,r1 ; extu.b r1,r0 ; tst r0,r0 ; … ; cmp/eq #8,r0 ; … ;
  extu.b r1,r1 ; shll2 r1 ; mov.l @(r0,r1),r14` (le mode relu une seule fois sert au test et à
  l'index de la table).
- **Source** : `unsigned char m = camera_mode; if (m == 0 || m == 8) { c = camera_modes[m]; … }`.
  La forme `if (camera_mode == 0 && camera_modes[0])` ne relit pas la table par l'index (adresse
  fixe) ; `unsigned long m` supprime le second `extu.b`.
- **Niveau** : `-O4` (plug-in R3).
- **Preuve** : **prouvé** (`units/TCameraModePlayer.cpp` 8C0A6D74, 8C0A6F40, 8C0A6F6C, 8C0A6F98 ;
  phase 54).

### P8.119 Paramètre `short` étendu à chaque usage : `#pragma opt_common_subs off`

- **Séquence** : `mov r4,r12` sans extension à l'entrée, puis `exts.w r12,r0 ; shll2 r0` (indice)
  et `exts.w r12,r7` refait avant chaque appel à paramètre `long` (8C1A92FC, trois sites) ;
  mwshc range une seule extension dans un registre conservé de plus (r11).
- **Source** : la fonction écrite naturellement (`short tech`), entourée de
  `#pragma opt_common_subs off` … `#pragma opt_common_subs reset`. Sans effet ailleurs : sur tout
  le fichier, la pragma casse deux fonctions voisines (`fill_list`, `poll_tp_changed`). Une
  copie locale `short`, un paramètre `long` avec `(short)` aux usages : sans effet.
- **Lecture** : recette locale ; la cause réelle (une autre écriture du source) reste inconnue.
  Sans effet sur les impasses de registres (`TItemShootRocketPunch::__ct`, slot 49 de
  `TItemWpnHand` : pire).
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/TWindowSubTechnique.cpp` 8C1A9044, 8C1A92FC ; phase 55,
  [158](158-units-49.md)).

### P8.120 Accesseur inline dans une fonction elle-même dépliée : appel hors ligne

- **Symptôme** : une fonction dépliée automatiquement (P4.36) dans sa voisine appelle ses
  accesseurs inline (`rect_height()`, `scroll_xy()`) par `jsr` au lieu de les déplier (profondeur) ;
  la fonction seule, elle, correspond.
- **Source** : des champs réels plutôt que des accesseurs. Pour des champs cachés dans le
  bourrage d'une classe d'en-tête partagée (`TWindowMessage::parts[]`), une base locale qui
  déclare les champs (même constructeur et destructeur par `@sym`).
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/TWindowMessageInfomation.cpp` 8C226164, `clamp_scroll` déplié
  dans `fill_from_history` ; phase 55).

### P8.121 Champ atteint par `(char *)this + k` : adresse hissée hors de la boucle

- **Symptôme** : dans une boucle avec appels, mwshc garde `this + 0x30` dans un registre conservé
  de plus (`mov r10,r11 ; add #48,r11`) ; l'image relit `mov.l @(48,r11),r1` à chaque tour.
- **Source** : `((T ***)this)[12]` (indexation d'un pointeur) au lieu de
  `*(T ***)((char *)this + 0x30)`, ou un vrai champ.
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/TWindowSubEquip.cpp` 8C1D5C58 ; phase 55).

### P8.122 `add #k,r0` sur l'adresse d'une chaîne : la réserve de chaînes du fichier fixe k

- **Séquence** : `mov.l lit,r4 ; add #32,r4` (8C22633E) : la chaîne est lue comme base + k, la base
  étant la première chaîne du fichier source (8C3430C0 « ed128_font », « AdEnding.rel » à +32).
- **Source** : les littéraux d'un fichier forment une seule réserve, dans l'ordre d'apparition
  (initialiseurs de données compris : table de textures avant le code). Si k ne correspond pas aux
  chaînes du fichier hôte, la fonction vient d'un **autre fichier** : `TStaffRoll.cpp` séparé de
  `TWindowMessageInfomation.cpp` (même unité de translation-units.csv). De même « TALK » à +12 de
  « TObjNpcBase » (nom de classe défini dans le fichier, `TObjNpcBase.cpp`).
- **Niveau** : `-O4`, tous builds.
- **Preuve** : **prouvé** (`units/TStaffRoll.cpp` 8C22632C, `units/TObjNpcBase.cpp` 8C1213D0,
  8C121590 ; phase 56, [159](159-units-51.md)).

### P8.123 `mov #k,r0 ; rts ; nop` en fin de `switch` : variable de résultat

- **Séquence** : chaque cas `rts ; mov #n,r0`, mais le cas par défaut `mov #36,r0 ; rts ; nop`
  (délai non rempli) ; `return 36;` après le `switch` (ou `default: return 36;`) donne
  `rts ; mov #36,r0`.
- **Source** : `unsigned char r; switch (k) { case '(': r = 26; break; … default: r = 36; break; }
  return r;` (mwshc duplique le retour dans chaque cas).
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/TStaffRoll.cpp` 8C226B90 ; phase 56, trois formes essayées).

### P8.124 Somme de deux résultats d'appels : une locale par appel

- **Séquence** : `jsr f ; mov #12,r13 ; sub r0,r13 ; jsr g ; mov r0,r1 ; add r13,r1 ; mov.w r1,@(r0,r14)`
  (soustraction faite tout de suite, `this` en r14, la différence en r13 ; 8C225000).
- **Source** : `long n = 12 - symbol_chat_count_empty_slots(); long k =
  symbol_chat_current_count_corner_objects(); count = k + n;`. En une expression (`12 - f() + g()`,
  parenthèses, cast `short`), la soustraction est retardée après `g()` ; avec la seule locale `n`,
  `n` prend r14 et `this` r13 ; `g() + (12 - f())` appelle `g` d'abord.
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/TWindowSubSymbolChatParts.cpp` 8C225000 ; phase 57, dix formes).

### P8.125 Arguments évalués de droite à gauche : ordre des lectures

- **Séquence** : (a) deux champs passés à un inline lus dans l'ordre inverse de l'image (`mov.l
  @(52,r4)` du pas après `fmov @r1,fr3` du facteur) ; (b) `and #1 ; mov r0,r6` puis `shar r3 ;
  and #1 ; mov r0,r7` (3e argument calculé avant le 4e).
- **Source** : (a) l'inline prend les paramètres dans l'ordre inverse des lectures voulues :
  `fade(&entries[i], decay, alpha_step)` lit `alpha_step` puis `decay` (8C0CBEE4) ;
  (b) `long f = p->flags; long mh = f & 1; f >>= 1; set_part_sprite(a, p->type, mh, f & 1);`
  (8C225270) : avec `(f >> 1) & 1` en argument, mwshc calcule le 4e argument d'abord.
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/TObjEneMe1Canadin_EffDischarge.cpp` 8C0CBEE4,
  `units/TWindowSubSymbolChatParts.cpp` 8C225270 ; phase 57).

### P8.126 Boucle à deux bornes : `break` en tête du corps

- **Séquence** : `bra test ; … corps : mov.l lit(0x86),r0 ; mov.w @(r0,r9),r0 ; exts.w ; cmp/ge r0,r14 ;
  bt sortie ; …` puis en bas seulement `mov #4,r0 ; cmp/gt r13,r0 ; bt corps` (8C225048).
- **Source** : `for (c = 0; c < 4; c++) { if (i >= count) break; … i++; }` ; la condition composée
  `c < 4 && i < count` met les deux tests en bas.
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/TWindowSubSymbolChatParts.cpp` 8C225048, 8C225158 ; phase 57).

### P8.127 `a = (unsigned char)x; a -= k;` : la constante reste immédiate dans une boucle

- **Séquence** : `extu.b r5,r13 ; add #-48,r13` dans la boucle (8C0CBCFC) ; en une expression
  `(unsigned char)(c >> 24) - 0x30`, mwshc hisse `mov #-48,r11` avant la boucle (`add r11,r13`,
  un registre conservé de plus).
- **Source** : `a = (unsigned char)(c >> 24); a -= 0x30;` (même forme dans l'inline `fade` de 8C0CBEE4).
- **Niveau** : `-O4`, mars et plug-in R3.
- **Preuve** : **prouvé** (`units/TObjEneMe1Canadin_EffDischarge.cpp` 8C0CBCFC ; phase 57, quatre formes).

### P8.128 Octet d'une couleur : champ propre plutôt qu'indice dans le mot

- **Séquence** : `mov r4,r0 ; add #59,r0 ; mov.b @r0,r0` et `mov #59,r0 ; mov.b r1,@(r0,r4)`
  (8C0CB71C) ; `((unsigned char *)col)[3]` donne `add #56,r0 ; mov.b @(3,r0),r0`.
- **Source** : `unsigned char col[3]; unsigned char a0; unsigned char col1[3]; unsigned char a1;`
  (alpha des deux couleurs ARGB) et `a0 = a; a1 = a;`.
- **Niveau** : `-O4`, mars.
- **Preuve** : **prouvé** (`units/TObjEneMe1Canadin_EffDischarge.cpp` 8C0CB71C, 8C0CB7B8 ; phase 57).

### P8.129 Sous-structure prise par adresse : base `e + k` gardée dans un registre

- **Séquence** : `mov.l @r1,r13 ; mov r13,r12 ; jsr … ; add #28,r12` puis `add r3,r12 ; add #12,r12`
  (élément de tableau) ou `add #4,r12` (autre tableau) sur la même base (8C224AA8).
- **Source** : `SymbolData *d = &e->data;` (structure de l'entrée à +0x1C : visage, angles +4,
  parties +0xC) puis `&d->parts[i]` et `d->corners[i]` ; avec `e->parts[i]` direct, un registre
  conservé de moins.
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/TWindowSubSymbolChatPartsSet.cpp` 8C224AA8,
  `units/TWindowSubSymbolChatParts.cpp` 8C225270 ; phase 57).

### P8.130 Indice `t[(long)(v + k)]` : `(v + k) * 4` calculé avant le décalage

- **Séquence** : `add #35,r3 ; … ; shll2 r3 ; mov.l @(36,r0),r1 ; mov r3,r0 ; mov.l @(r0,r1),r5`
  (8C1919BC). Avec `t[v + 35]`, mwshc sort `35 * 4` en constante : `mov.l lit(140),r1 ; shll2 r5 ;
  add r1,r3`, et le registre de `v` change.
- **Source** : `language_text[9][(long)(v + 35)]` (la conversion explicite garde la somme).
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/TWindowSubMag.cpp` 8C1919BC ; phase 58, 3 essais).

### P8.131 `case 0: case 1: break;` : table de sauts qui commence à 0

- **Séquence** : `mov #4,r0 ; cmp/gt r0,rN ; bt fin ; cmp/pz ; bf fin ; shll2 ; mova ; jmp` dont les
  entrées 0 et 1 visent la sortie (8C191858). Avec les seuls `case 2: case 3: case 4:`, mwshc produit
  une suite de `cmp/eq #2/#3/#4`.
- **Source** : `switch (action) { case 0: case 1: break; case 2: … }`.
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/TWindowSubMag.cpp` 8C191858 ; phase 58, 2 essais : `case 0:` seul
  ne suffit pas).

### P8.132 Sorties anticipées imbriquées : deux blocs de sortie avant le corps

- **Séquence** : `tst ; bt X ; tst ; bt X ; cmp/eq #2 ; bt corps ; Y: or #1 ; bra fin ; X: or #1 ;
  bra fin ; corps:` (8C137B5C) : deux blocs identiques, le second test en premier, le corps en
  dernier.
- **Source** : `if (wi && owner) { if (wi->hold != 2) { m_flags |= 1; return; } } else { m_flags |= 1;
  return; }` puis le corps hors du `if`. `if (!wi || !owner) … else if (…) … else {corps}` place X
  en premier ; `if (wi && owner) { if … else …} else …` place X en fin de fonction.
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/TTecSlicer.cpp` 8C137B5C ; phase 58, 3 essais).

### P8.133 Accesseur inline rendant `&membre` : décalages non fusionnés

- **Séquence** : `mov.l @(r0,r4),r13 ; add r1,r13 ; add #48,r13 ; tst r13,r13` (r1 = 0x754 ;
  8C137844), au lieu d'un seul `add` de 0x784.
- **Source** : `HitRecord *h = owner->attack.get_hits();` avec `HitRecord *get_hits() { return &hits; }`
  dans la sous-structure à +0x754. `&owner->attack.hits` fusionne les décalages.
- **Variante** : `Entry *e = h->entry(i);` (accesseur `&e[i]`) puis `e->id`, `e->kind` lus par
  `mov.w @r3` et `mov.w @(2,r3)` sur un seul pointeur.
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/TTecSlicer.cpp` 8C137844 ; phase 58).

### P8.134 Type du paramètre et extension à l'appel : `short`, `unsigned long`

- **Séquence** : (a) `mov.w @(2,r3),r0 ; mov r0,r6` sans `exts.w` (8C137844) ; (b) `mov.w @r12,r1 ;
  … ; extu.w r1,r4` pour un champ `unsigned short` (8C137D7C) ; (c) `exts.w r12,r0 ; cmp/eq #-1`
  puis `mov r12,r5` (valeur non étendue) à l'appel suivant (8C2176B0).
- **Source** : (a) paramètre `short` (`HitList::add(short, short)`), un `long` ajoute `exts.w` ;
  (b) paramètre `unsigned long` (`get_player_by_id`) : un `unsigned short` n'étend pas à l'appel ;
  (c) `short sel` passé à un paramètre `short` (`TWindowMenuIconLine_set_cursor`) ; avec `long`,
  mwshc réutilise le `exts.w` de la comparaison (`mov r0,r5`).
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/TTecSlicer.cpp` 8C137844, 8C137D7C ; `units/TWindowSubShortMail.cpp`
  8C2176B0 ; phase 58).

### P8.135 `x += y * k` contre `x = y * k + x` : ordre des lectures flottantes

- **Séquence** : (a) `fmov @r4,fr2 ; fmov @r5,fr1 ; fmov @r6,fr0 ; fsub fr1,fr2 ; fmul fr0,fr2 ;
  fadd fr1,fr2` (8C1F2B14 : la valeur d'arrivée lue avant la courante) ; (b) `fmov @dir,fr2 ;
  fmov @v,fr1 ; fmov @center,fr0 ; fmul fr1,fr2 ; fadd fr0,fr2` (8C1665F0 : la cible lue en dernier).
- **Source** : `cur[k] += (to[k] - cur[k]) * *t;` et `center.x += dir.x * *spd;`. La forme
  `x = (y - x) * t + x` (lecture de Ghidra) lit `x` d'abord et échange fr1/fr2.
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/TItemMagSub.cpp` 8C1F2B14 ; `units/TBoss2Mine.cpp` 8C1665F0,
  8C166D48, 8C167100 ; phase 59).
- **Phase 73** : `TObjCMAutoMkData::run_task` (8C099AE4, `case 3`) : cinq fondus écrits
  `x += (cible - x) * t;` (trois `short`, deux `float`) ; la forme `x = (cible - x) * t + x` laissait
  117 octets (registres permutés). Prouvé (`units/TObjCMAssignMenu.cpp`).

### P8.136 Argument `long` avant une structure par valeur : le registre de l'argument sert au champ

- **Séquence** : `mov #0,r6 ; … ; mov.l r6,@r15 ; fmov fr0,@(4,r15)` puis copie des 8 octets sous
  `r15 - 8` et `jsr` du slot +0x6C du joueur (8C12A318). Avec un seul argument structure, mwshc
  range le 0 depuis r1.
- **Source** : `p->receive_attack(this, 0, h)` avec `HitInfo h(0, degats)` : le 0 de l'argument
  `long` (r6) et le champ `kind` partagent le registre. Ghidra montre `(arg1, 0, degats)`.
- **Niveau** : `-O4`, plug-in R3. Six formes essayées (ordre des champs, initialiseur, temporaire).
- **Preuve** : **prouvé** (`units/TOHangceilingCave01Base.cpp` 8C12A318 ; phase 59).

### P8.137 Pointeurs locaux sur des champs dans un gestionnaire d'état : ordre des déclarations et registres

- **Séquence** : prologue `mov.l lit(0x3E4),r1 ; mov r12,r14 ; mov.l lit(0x3E8),r0 ; mov r12,r13 ;
  add r1,r14 ; add r0,r13`, puis `mov.l @r14,r0`, `mov.l r1,@r13` dans tous les cas (8C166860) ;
  jusqu'à six adresses (r8, r10..r14) dans 8C1665F0. Ghidra les montre comme `puVar = &this->f`.
- **Source** : `long *timer = &explode_timer; long *stp = &explode_step;` (le premier déclaré en r14).
  Sans pointeurs, mwshc relit chaque champ par `mov.l lit ; mov.l @(r0,this)`. Dans 8C1665F0, l'ordre
  `roll, dist, rem, fstart, fall, spd` donne r10, r11, r12, r8, r13, r14 ; le pointeur lu une seule
  fois de moins change de registre (`*rem = *dist;` et non `*rem = throw_distance;`).
- **Limite** : 8C166078 (même paire, plus une structure locale) garde les deux constantes dans
  r0/r1 inversés et relit `this + r1` au cas 3 : impasse (six formes).
- **Niveau** : `-O4`, plug-in R3.
- **Preuve** : **prouvé** (`units/TBoss2Mine.cpp` 8C1665F0, 8C166860, 8C166D48, 8C167100 ; phase 59).
- **Ajout phase 60** : déclarer les pointeurs **dans l'ordre des adresses des champs** donne r14,
  r13, … dans cet ordre (`units/TObjEneBm3Fly.cpp` 8C055A54 : seul l'ordre 3E0, 3E4, 3E8, 3EC, 3F0,
  3F4 convient parmi cinq essayés ; idem 8C055618, 8C0568F8, 8C055DC0).

### P8.138 Méthode inline qui écrit trois champs : un seul chargement du pointeur

- **Séquence** : `mov r14,r0 ; add #96,r0 ; mov.l @r0,r5` puis `mov.l r1,@(r0=116,r5)`,
  `mov.l r3,@(r0=120,r5)`, `mov.b @(104,r5) ; or #4 ; mov.b` sans relire `help_window`.
- **Source** : `help_window->attach_flips(&flip_x, &flip_y);` avec `void attach_flips(long *x, long *y)
  { flip_x = x; flip_y = y; mode_flags |= 4; }`. Trois écritures directes `help_window->…` relisent le
  pointeur après chaque écriture (DIFF).
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TWindowSubSymbolChat.cpp` 8C1D0B44).

### P8.139 Somme rendue par une fonction inline : `add r13,r0 ; cmp/pl r0`

- **Séquence** : `jsr empty ; … mov #12,r13 ; sub r0,r13 ; jsr corner ; nop ; add r13,r0 ; cmp/pl r0`.
- **Source** : `inline long used() { return 12 - symbol_chat_count_empty_slots(); }` puis
  `if (symbol_chat_current_count_corner_objects() + used() <= 0)`. Une locale `n` ou l'expression
  directe donnent `add r0,r13 ; cmp/pl r13` ou le `12 -` après le second appel (DIFF).
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TWindowSubSymbolChat.cpp` 8C1D224C,
  8C1D28BC).

### P8.140 Fonction inline à retour anticipé : `bf L ; bra store ; nop`

- **Séquence** : `fcmp/gt fr0,fr1 ; bf L ; bra store ; nop ; L: fmul … ; fcmp/gt ; bf M ; bra N ;
  fmov fr0,fr15 ; M: … N: fadd fr15,fr14 ; fmov fr14,fr13 ; store: fmov fr13,@r0`.
- **Source** : `inline float approach_from(float cur, float target) { float d = target - cur; if
  (fabsf(d) < 0.2f) return target; d *= 0.1f; if (d > 1.5f) d = 1.5f; else if (d < -1.5f) d = -1.5f;
  return cur + d; }`. Le même code écrit en ligne (`if`/`else`, `if` vide, `!(…)`, ternaire) donne
  `bt` direct ou d'autres registres ; l'ordre des paramètres `(cur, target)` fixe r1/r3 au chargement.
- **Variante** : `if (!(cond)) f(); return;` dans un bloc (et non `return` après les écritures) donne
  `bra fin ; nop` sans remplissage du délai (`units/TBoss3VoloptP01.cpp` 8C13C840).
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TObjEneBm3Fly.cpp` 8C056EA0, 8C0568F8,
  8C055DC0, 8C0563B8).

### P8.141 Compteur initialisé par le constructeur inline d'un sous-objet

- **Séquence** : après `jsr __construct_array ; mov #0,r6 ; add #4,r15` : `mov.l lit(0x3d8),r0 ; mov #0,r1 ;
  mov.l @r15,r4 ; mov.l lit(nom),r3 ; mov.l r1,@(r0,r4) ; mov.l @r3,r3` (le littéral du nom chargé avant
  l'écriture du compteur), puis `m_name`.
- **Source** : `struct TechTargets { long count; TargetSlot slots[11]; TechTargets() { count = 0; } };`
  membre `TechTargets targets;` du constructeur. Le compteur écrit en tête du corps (`tech_target_count
  = 0;`, phase 60) ou en liste d'initialisation donne l'ordre inverse (DIFF) ; le constructeur de membre
  inline place l'écriture dans le même bloc que la lecture du nom.
- **Complément** : `create` à `new T(entry)` dont le constructeur inline contient un `new` de membre :
  `#pragma inline_depth(2)` (P3.9), sinon `jsr __nw__7TObject`.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TBoss3VoloptP01.cpp` 8C13C33C, 8C13C67C).

### P8.142 Valeur rendue par une fonction inline : barrière d'ordonnancement

- **Séquence** : image `fmov fr2,@r1` (écriture de `pos.z`) puis `mov.l @r15,r0 ; fldi0 fr0 ; mov.l
  lit,r3 ; add #64,r0 ; … ; fmov fr0,@r0` (`pos.y = 0` après) ; `mwshc` sur l'expression directe remonte
  `fldi0 fr1` et le littéral de l'instruction suivante avant l'écriture de `pos.z` (registres décalés).
- **Source** : `float ring(float c, float t) { return c + t * 76.0f; }` (méthode inline) puis
  `pos.x = ring(center[0], njCos(a)); pos.z = ring(center[2], njSin(a)); pos.y = 0.0f;`. Formes sans
  effet : méthode inline `void` qui écrit x et z, ou y et l'angle, `return;` explicite, inline rendant
  l'angle, `pos.y = 0;`, opérandes permutés, compilateurs r3 et mars (pires).
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TBoss3VoloptP01.cpp` 8C13C33C).

### P8.143 Élément de tableau relu par son indice, et un indice par boucle

- **Séquence** : dans une boucle, l'élément `t[i]` gardé dans le registre le plus bas (r10) alors que
  des constantes (0x324, 0x298) occupent r11/r12 ; boucles successives sur la même borne avec un
  indice dans un registre différent (r11 puis r11/r13…).
- **Source** : `d = targets[j]->center; … targets[j]->take_hit(this, 0, hit);` sans locale `TEntity *t`
  (avec la locale, l'élément prend r12 et les constantes r10/r11) ; `long n, i, j, k;` et une variable
  d'indice par boucle (`for (j…)`, `for (k…)`) : le même `i` réutilisé, ou `j` déclaré ailleurs, donne
  des registres échangés.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TBoss3VoloptP01.cpp` 8C13DA74,
  8C13DD24).

### P8.144 Arguments constants d'une fonction inline : constante en registre ou en littéral

- **Séquence** : `mov #-1,r12 ; … ; add r12,r3` (r12 sauvé au prologue) et `mov.l lit(0xFFFFFFFE),r5 ;
  … ; add r5,r6`, alors que d'autres pas identiques restent `add #-1` ou `add #3`.
- **Source** : `void scroll(short &a, short &b, long da, long db) { a += da; a &= 0xFF; b += db; b &=
  0xFF; }` appelée cinq fois avec des constantes (`scroll(u[1], v[1], -1, 0)`). Les mêmes écritures en
  ligne (`-=`, `1u`, `0xFFFFFFFF`, `+= 255`) donnent `add #imm` et d'autres registres. Formes
  équivalentes prouvées : pointeurs `short *` ou indice `long i`.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TAdBack.cpp` 8C198908).

### P8.145 Deux champs lus dans des locales avant `&&` : seconde lecture dans le délai

- **Séquence** : `mov.l @(r0,r14),r1 ; tst r1,r1 ; bf.s L ; mov.l @(r0,r3),r0 ; tst r0,r0` (la lecture
  du second champ dans le délai du `bf.s`, registres r1/r3).
- **Source** : `InitFunc a = table[i].init; InitFunc b = table[i].release; if (!a && !b) n = i;`.
  `!table[i].init && !table[i].release`, `== 0`, `!(a || b)` ou un pointeur sur la paire donnent un `bf`
  simple et les registres échangés (impasse de la phase 29, docs/118 §5).
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/shuffled_init_table.cpp` 8C218BB0).

### P8.146 Fonction inline à arguments : arguments lus avant les écritures du corps

- **Séquence** : dans une boucle, `mov.l @(r0,r14),r5` (l'objet `e[i]`, argument du `jsr` virtuel) puis
  `mov.l @(r0,r1),r1 ; mov.l r1,@(r0,r12)` (champ écrit) et le `jsr` ; registres `this` r12, liste r14,
  indice r13, `i * 4` r11.
- **Source** : `void hit(TObject *e, long sphere) { target_sphere = sphere; on_hit_target(e); }` (méthode
  inline) appelée `t->hit(list->e[i], list->sphere[i]);`. Les deux instructions écrites en ligne donnent
  la lecture de `e[i]` après l'écriture et les registres décalés (this r11, liste r13, `i * 4` r14) ;
  formes sans effet : ordre des déclarations, `for (long i…)`, `if/else` au lieu du `return`, locale du
  porteur, locale de l'élément, méthode au lieu de fonction libre.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TTecTargetPointBase.cpp` 8C0ADDB8).

### P8.147 Accesseur inline à pointeur local : `add #k,r0 ; mov.b @(d,r0)` lu avant l'appel suivant

- **Séquence** : `jsr page ; … ; add #4,r0 ; mov.b @(1,r0),r0 ; … extu.b r0,r12` puis le second
  `jsr page` et `add #4,r0 ; mov.b @r0,r0 ; extu.b ; extu.b` : l'octet de chaque appel est lu juste
  après lui (arguments évalués de droite à gauche), l'adresse de l'élément est calculée à part
  (`add #4 + 4i`) puis le champ par déplacement.
- **Source** : `static inline unsigned short slot_id(Set *s, long i) { Slot *e =
  &get_page(s, s->page)->slots[i + 1]; return e->id; }` (et `slot_type`), appelées
  `update_slot(0, slot_type(set, 0), slot_id(set, 0));`. Écrit directement
  (`get_page(…)->slots[0].id`) : les deux appels d'abord, champs ensuite ; inline rendant
  `unsigned char` sans pointeur local : champ plié (`mov.b @(5,r0)`) ; inline appelant une autre
  inline (`current_slot`) : l'appel interne n'est pas déplié (P3.9).
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TWindowActionPalette.cpp` 8C1038E4).

### P8.148 Bornage par ternaire imbriqué : `fldi0` avant le test, `bf.s` puis `bra` de jonction

- **Séquence** : `fldi0 fr15 ; fcmp/gt fr2,fr15 ; bf.s L ; … ; bra J ; nop ; L: mova 255.0 ;
  fcmp/gt fr2,fr0 ; bf M ; bra N ; nop ; M: fmov fr0,fr2 ; N: fmov fr2,fr15 ; J:`.
- **Source** : `float c = a < 0.0f ? 0.0f : (a < 255.0f ? a : 255.0f);`. `float c = 0.0f; if (a >= 0.0f)
  c = a < 255.0f ? a : 255.0f;` donne `bt.s` vers la suite et le bloc de bornage en ligne.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **essai** `MATCH` de cette partie (le reste de
  `TEffStarLight2D::draw_polygon` 8C251500 est en impasse, [165](165-units-59.md)).

### P8.149 `if (t) t--; else {…}` : décrément dans le délai du `bra`, bloc long après `bt`

- **Séquence** : `mov.w @(r0,r14),r3 ; exts.w r3,r1 ; tst r1,r1 ; bt L ; add #-1,r3 ; bra fin ;
  mov.w r3,@(r0,r14)` puis le bloc du compteur nul en `L`.
- **Source** : `if (flight_timer != 0) flight_timer--; else { switch (mode) {…} }` (compteur `short`).
  L'ordre inverse (`if (t == 0) {…} else t--;`) relit le compteur avec `extu.w` (`unsigned short`) ou
  place le décrément en fin de fonction.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TButterfly.cpp` 8C08656C).

### P8.150 `long r = rand();` avant `champ += f(r)` : le champ relu juste après l'appel

- **Séquence** : `jsr rand ; mov r0,r1 ; mov r4,r0 ; mov.w @(r0,r14),r3 ; lds r1,fpul ; float …
  ftrc ; sts fpul,r1 ; add r1,r3 ; mov.w r3,@(r0,r14)`.
- **Source** : `long r = rand(); bob_phase += (short)(long)((float)r / 32768.0f * 40.0f + 160.0f);`.
  Avec `frand()` inline dans l'expression (`+=` ou `x = x + …`), le champ est lu après le calcul
  flottant (`lds r0,fpul` d'abord).
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TButterfly.cpp` 8C08656C).

### P8.151 Champ local écrit puis transformé en place : relecture par `add r15,r2`

- **Séquence** : `fmov fr0,@(r0,r15)` (ou `mov #12,r2 ; add r15,r2 ; fmov fr0,@r2`) puis
  `mov #12,r2 ; add r15,r2 ; fmov @r2,fr1 ; … fsub ; fmul ; fadd ; mov #12,r2 ; add r15,r2 ;
  fmov fr1,@r2` : le champ d'une structure locale est relu juste après son écriture.
- **Source** : deux affectations, comme dans `draw_frame_quads` : `q.y = rect_y + dy;
  q.y = (q.y - st->cy) * st->sy + st->cy;` et `q.vy2 = h; q.vy2 *= st->sy;`. Une seule expression
  (`q.y = (rect_y + dy - st->cy) * st->sy + st->cy;`) ne relit pas la pile (12 octets de moins par
  sommet). Le choix `@(r0,r15)` / `add r15,r2` suit l'allocation du temporaire d'adresse (r0 libre
  ou non), pas la source.
- **Piège** : `float dx = …; float dy = …;` doivent être calculés **ensemble** avant les écritures
  (P8.30) ; sinon dx et dy échangent registre sauvé et pile.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TWindowFukidasi.cpp` 8C0DF058
  `draw_frame`, phase 63 ; la structure `QuadTexEx` doit faire 0x40 octets pour un cadre de 72).

### P8.152 `x * 1.0f` non replié quand 1.0 vient d'une variable

- **Séquence** : `fldi1 fr3 ; … fmul fr3,fr4` dans une boucle, puis `fmov fr3,@(36,v)` (la même
  constante sert à une écriture).
- **Source** : `float width = 1.0f; … float ox = dy * sxs[j] * width;`. Le littéral `* 1.0f` est
  supprimé par mwshc ; la variable est propagée en `fldi1` sans simplification algébrique.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TeneFakeTecThunderEff.cpp`
  8C08AB74, `units/TTecZondeEff.cpp` 8C0D10E8).

### P8.153 Variable d'indice propre à chaque boucle : permutation des registres

- **Séquence** : deux boucles successives ; à code égal, l'image donne l'indice et une constante
  hissée (`mov #-1,rN`) dans l'ordre inverse de mwshc (r10/r9, r13/r12).
- **Source** : `for (long j = 0; …)` déclaré dans la boucle au lieu d'un `long i;` partagé, ou
  l'inverse ; les combinaisons se testent boucle par boucle (au plus 2^n formes). Une variable
  partagée reçoit un seul registre pour toutes les boucles.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TeneFakeTecThunderEff.cpp`
  8C08AB74 et 8C08AE88, `units/TTecZondeEff.cpp` 8C0D06C4 et 8C0D0AEC).

### P8.154 Ordre de déclaration des locales flottantes d'un cas : `b1, b2` puis `inv`

- **Séquence** : dans chaque cas d'un `switch` (axe dominant), `fldi1 frA ; fmov @rB,frC ;
  fdiv fr0,frA ; fmov @rD,frE` puis une boucle d'appels (`rand`).
- **Source** : `float b1 = v.y; float b2 = v.z; float inv = 1.0f / v.x;` (l'inverse déclaré en
  dernier) ; l'ordre `inv, b1, b2` permute fr12/fr13/fr14 (6 permutations essayées par cas, une
  seule juste).
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TeneFakeTecThunderEff.cpp`
  8C08AE88).

### P8.155 Corps dupliqué dans deux constructeurs : code écrit en place, pas d'inline membre

- **Séquence** : deux constructeurs (`this` sur la pile, P3.5) contiennent la même construction en
  ligne (13 points, `switch` d'axe, boucles `rand`).
- **Source** : le corps recopié dans chaque constructeur. Une fonction membre inline appelée par les
  deux donne l'ordre inverse des registres flottants des locales (fr3..fr8) et décale les registres
  d'indices ; écrit en place, l'ordre normal des déclarations (P8.30) et P8.153 suffisent.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TTecZondeEff.cpp` 8C0D06C4,
  8C0D0AEC).

### P8.156 Test de changement de bits par `xor`

- **Séquence** : `mov r3,r0 ; and #15,r0 ; xor r0,r14 ; tst r14,r14 ; bt suite`.
- **Source** : `if (old ^ (move_flags & 0xF))` ; `old != (move_flags & 0xF)` donne `cmp/eq r0,r14`.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TObjContainerIdo.cpp` 8C083940).

### P8.157 Champ u16 comparé à 0xFFFF : `(long)champ` évite l'extension du littéral

- **Séquence** : `mov.w @(r0,r9),r1 ; extu.w r1,r1 ; extu.w r1,r4 ; cmp/eq r0,r4 ; bt` (r0 = lit 0xFFFF,
  sans `extu.w`), puis `jsr get_player_by_id` avec r4.
- **Source** : `if ((long)player_id == 0xFFFF || (p = get_player_by_id(player_id)) == 0)` avec un
  paramètre `long`. `player_id == 0xFFFF` (champ u16 lu directement) ajoute `extu.w r0,r0` sur le
  littéral ; une locale u16, une inline `player_from_id(unsigned short)` et un paramètre `unsigned
  short` ne l'évitent pas. Pour une valeur rendue (`unsigned short id = f(); if (id != 0xFFFF && …)`),
  la forme directe correspond.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TObjDFHorming.cpp` 8C21C164).

### P8.158 Sous-expression répétée dans une seule affectation : `this` gardé à travers l'appel

- **Séquence** (constructeur, `this` sur la pile, P3.5) : `mov.l @r15,r10 ; … fmov @(0x70,r10),fr15 ;
  jsr rand ; fmul fr0,fr15 ; … mov.l @(0xB0,r10),r1` : `this` chargé une fois avant l'appel et relu
  dans r10 après.
- **Source** : `rise[i] = scale_y * 0.5f * ((float)rand() / 32768.0f) + scale_y * 0.5f;` (la demi-échelle
  est calculée une fois). Avec `float h = scale_y * 0.5f;` sur une ligne propre, mwshc relit `this`
  de la pile après l'appel (`mov.l @r15,r1`).
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TOBoss4Bird.cpp` 8C1DB098 et
  8C1DB638).

### P8.159 Somme répétée plutôt que locale finale : ordre des écritures d'un tableau local

- **Séquence** : `fmov @r14,fr2 ; mova lit(20.0),r0 ; fmov @r12,fr0 ; fmov @r13,fr1 ; fadd fr0,fr2 ;
  fmov @r7,fr0 ; fmov fr2,@r2` (r2 = r15 + 20) : la première somme est rangée après le chargement des
  opérandes de la seconde, par `add r15,r2` (r0 tient le littéral).
- **Source** : `float lx = st->x + t->x; float ly = st->y + t->y; pts[1].x = lx; pts[1].y = ly +
  20.0f; pts[2].x = lx + t->w; pts[2].y = ly + 20.0f;`. Les formes `ly = … + 20.0f` (une seule
  addition), `pts[1].x = lx = …` (affectation en chaîne) et `pts[2].x = pts[1].x + t->w` (relecture)
  rangent autrement.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TWindowSubQuestBoardSelect.cpp`
  8C21EE34).

### P8.160 Constructeur : deux sorties anticipées sur un pointeur et un membre adressé

- **Séquence** : `jsr get_player_by_id ; … tst r0,r0 ; bf L1 ; bra fin ; mov.l @r15,r0 ; L1: mov.l
  lit(0x7E4),r1 ; add r1,r0 ; tst r0,r0 ; bf L2 ; bra fin ; mov.l @r15,r0`.
- **Source** : `TObjPlayer *p = get_player_by_id(local_slot); if (p == 0) return; PlayerVisual *v =
  &p->visual; if (v == 0) return;` (le `return` d'un constructeur rend `this`). L'inline `return p ? &p->visual
  : 0;` puis `if (v)` passe par `mov #0,r0` ; `if (p && &p->visual)` relit le champ depuis `p`.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TWindowSubCustomSelect.cpp` 8C19930C).

### P8.161 Pré-décrément dans la condition : valeur gardée en registre

- **Séquence** : `add #-1,r1 ; mov r3,r0 ; cmp/pl r1 ; bt.s fin ; mov.l r1,@(r0,r9)` (ou `lds r1,fpul`
  pour une comparaison flottante) ; `x--; if (x <= 0)` donne `mov.l r1,@r3 ; mov.l @(r0,r9),r0 ; cmp/pl r0`
  (relecture).
- **Source** : `if (--clear_delay <= 0)`, `if ((float)--clear_delay <= -30.0f)` ; dans la même
  fonction, `order_timer--; if (order_timer <= 0)` correspond aux branches qui relisent.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TObjEneDarkGunCenter.cpp` 8C07B9B4).

### P8.162 `jsr @r4` avec `nop` après le chargement de `fr4` : délai non rempli

- **Séquence** : `mova lit(1.08),r0 ; … fmov @r0,fr4 ; jsr @r4 ; nop` (adresse de `njSqrt` en r4).
  mwshc donne `jsr @r3 ; fmov @r0,fr4` et permute les registres des copies de vecteur qui précèdent.
- **Hypothèse** : le remplisseur de délai refuse une instruction qui écrit `fr4` quand l'adresse est
  dans `r4` (même numéro) ; la vraie question est le choix de r4 pour l'adresse.
- **Essais** : `njSqrt` enveloppé dans une inline, `len` déclaré en tête : identiques.
- **Preuve** : **observé, non prouvé** (`TObjDFHorming` 8C21BE48, impasse de [167](167-units-61.md)).

### P8.163 Boucle de copie : pointeur de parcours neuf, pas celui des boucles de comptage

- **Séquence** : `mov.l @r15,r3 ; mov r3,r1 ; mov.l @(56,r3),r0 ; add #64,r1 ; mov.l @r1,r1 ; add #68,r3 ;
  bra ; mov.l @r3,r3` : source en r0, destinations en r1 puis r3, incréments `add #24,r0` puis `add #24,r1`.
- **Source** : `RopeSegmentSrc *g = segment_src; RopeSlot *sl = slot_buf; RopeAnchor *an = anchor_buf;
  for (; g->node >= 0; g++, sl++, an++) { *sl = *g->slot; *an = init; }` ; réutiliser le pointeur `e`
  des boucles de comptage précédentes donne la source en r3 (et r0/r1 aux destinations).
- **Niveau** : `-O4`, plug-in R3. **Lecture Ghidra** : une seule variable `pcVar3` pour toutes les
  boucles ; ne pas la recopier. Incréments dans l'en-tête (P8.89, P8.93).
- **Preuve** : **prouvé** (`units/TObjHMS_EZRope_Player.cpp` 8C0BC528).

### P8.164 `for (;;)` à sortie par `return` : copie finale placée dans la boucle

- **Séquence** : après le test de sortie (`cmp/pl r14 ; bf L ; … fcmp/eq ; bf suite ; L:`), copie de la
  locale vers `*p` puis `bra épilogue` au milieu du corps ; avec `break` la copie suit la boucle.
- **Source** : `if (iter <= 0 || best == 0.0f) { *p = v; return; }` ; trois flottants (`best`, `r`,
  `half`) déclarés **en tête** dans cet ordre : `best` passe sur la pile, `half` en fr13, `r` en fr14
  (déclarés dans la boucle : `half` sur la pile).
- **Niveau** : `-O4`, plug-in R3. **Lecture Ghidra** : `while (true) { … break; } *p = v;`.
- **Preuve** : **prouvé** (`units/TObjHMS_EZRope_Player.cpp` 8C0BC0E8).

### P8.165 Comparaison à un champ lu par un accesseur inline : l'opérande de l'accesseur est évalué d'abord

- **Séquence** : `mov.l @(40,r13),r4 ; mov r13,r1 ; mov.l lit(0x184),r0 ; add #92,r1 ; mov.l @(r0,r4),r3 ;
  mov r14,r0 ; mov.l @(32,r3),r3 ; mov.l @(r0,r1),r0 ; cmp/gt r3,r0` : la meseta (joueur, statistiques,
  +0x20) est chargée avant le prix ; l'expression directe `p->stats->meseta` charge le prix d'abord.
- **Source** : `struct Player { … long meseta() { return stats->meseta; } };` puis
  `if (items[v].price > ((Player *)player)->meseta()) return 0;`. Dans une fonction déjà inline (verdict
  d'achat), il faut `#pragma inline_depth(2)` (sinon l'accesseur reste appelé : `jsr`).
- **Niveau** : `-O4`, plug-in R3. **Lecture Ghidra** : `*(int *)((int)this->shop_player->stats + 0x20)`.
- **Essais négatifs** : ordre des opérandes, locale `Stats *`, différence `< 0`, fonction `static inline`
  libre (pire). **Preuve** : **prouvé** (`units/TShopArmorListWindow.cpp` 8C1897FC,
  `units/TShopEquipmentListWindow.cpp` 8C105D30, `units/TShopItemListWindow.cpp` 8C188E44 : impasse de
  [153](153-units-43.md) levée).

### P8.166 Ordre des paramètres : copies du prologue et préparation des arguments

- **Séquence** : prologue `fmov fr5,fr14 ; … fmov fr4,fr13 ; … fmov fr6,fr15 ; mov r4,r14` (flottants
  d'abord, entier en dernier) ; à l'appel, `mov r11,r4 ; mov r13,r5 ; … fmov fr15,fr6` (entiers avant le
  dernier flottant).
- **Source** : prototype `f(float x, float y, float z, unsigned long col)` (et
  `status_window_draw_number(float x, float y, float z, unsigned long col, short v, long digits)`) : l'ABI
  sépare les bancs, mais mwshc copie et prépare dans l'ordre de déclaration des paramètres.
- **Niveau** : `-O4`, plug-in R3. **Lecture Ghidra** : Ghidra met l'entier en tête ; ne pas le recopier.
- **Preuve** : **prouvé** (`units/TWindowSubStatus_8C087974.cpp` 8C087974 et 8C087ADC).
- **Règle commune** (regroupement de la phase 68) : l'ABI SH-4 passe les entiers dans r4 à r7 et les
  flottants dans fr4 à fr11, chaque banc dans son ordre. L'ordre **relatif** des deux bancs dans la
  déclaration ne change donc pas les registres d'entrée, mais mwshc copie les paramètres (prologue) et
  prépare les arguments (appelant) dans l'ordre de déclaration. Le dernier argument préparé part souvent
  dans le délai du `jsr`.
  - **Méthode** : lire l'ordre des copies du prologue (définition) ou des chargements avant le `jsr`
    (appelant), en déduire l'ordre de déclaration, et ne jamais reprendre celui de Ghidra ni celui de
    la définition pour un appelant.
  - **Une même fonction peut avoir deux déclarations** : la définition et ses appelants sont prouvés
    avec des ordres différents quand ils sont dans des unités différentes (P8.173 :
    `motion_point_table_init`). Un prototype local à l'unité est alors légitime (P8.205 :
    `njCnkEasyDrawMotion`).
  - **Cas prouvés** : P8.166 (prologue et appel, fenêtre de statut), P8.173 (constructeur appelé par
    `new`), P8.205 (flottant au milieu d'un appel à trois arguments), P8.223 (texte avant la couleur et
    la profondeur, impasse de [128](128-units-27.md) levée).

### P8.167 Agrégats locaux : le scalaire d'abord, puis les agrégats dans l'ordre inverse de déclaration

- **Séquence** : cadre de 72 octets, `count` en +4, `cols[3]` en +8, `pts[3]` en +20, structure en +44,
  date en +60.
- **Source** : `RtcDate date; Point2Col pc; Point2 pts[3]; unsigned long cols[3]; unsigned long count;`
  (déclarés en tête) ; l'ordre naturel `count, cols, pts, pc, date` donne date en +8.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TWindowSubStatus_8C087974.cpp` 8C087ADC).

### P8.168 Objet et textures d'une entrée de modèle : accesseurs inline (adresse du modèle dans un registre haut)

- **Séquence** : `mov.l lit(X_model),r6 ; mov #0,r1 ; mov.l lit(0x42C),r0 ; mov.l @r6,r5 ; mov.l @r15,r4 ;
  mov.l @(r0,r5),r5 ; … ; mov.l @(56,r5),r5 ; mov.l r5,@(56,r4) ; mov.l @r6,r4 ; …` : l'adresse de la
  globale du modèle prend un registre plus haut (r6, r7, r12) que `this` relu (r4) ; la forme directe
  `model = X_model->entry[k].object; texlist = X_model->entry[k].texlist;` échange les registres.
- **Source** : `struct BinModel { … BmlEntry *entry; NjObject *object(long k) { return entry[k].object; }
  void *texlist(long k) { return entry[k].texlist; } };` puis `model = X_model->object(k); texlist =
  X_model->texlist(k);` (ou fonctions libres inline `model_object(m, k)`). Un accesseur qui rend
  `&entry[k]` est pire.
- **Niveau** : `-O4`, plug-in R3. **Lecture Ghidra** : `X_model->models[k].object`.
- **Preuve** : **prouvé** (`units/TOTrapAncient01.cpp` 8C1415F0, `units/TOVS2Wall01.cpp` 8C257370 et
  8C257ABC, `units/TOMonitorMachine01.cpp` 8C1BFEC0 : impasse de [118](118-units-22.md) levée, 360 ordres
  essayés alors). Sans effet sur `TObjHashiBase` et `TOKurage` (autres écarts, [169](169-units-63.md)).
  **Correction** (phase 67) : la recette dépend du plug-in R3 (voir P8.221). Avec les accesseurs **et**
  le fichier passé de mwshc à `r3ide`, elle prouve `TObjNpcMoja` 8C177EC0 et `TOLightMachine01`
  8C1C05A8 (lot 4), ainsi que le constructeur de `TObjNpcBringer` 8C1781A0 (lot 1 :
  `TObjEneDf2Bringer_model->object(0)` / `texlist(0)`, le dernier octet était une erreur de source :
  deux sphères, `mov #2,r6`). Avec mwshc, l'accesseur laisse 7 octets ([170](170-units-64.md)).

### P8.169 Cible d'une affectation lue avant l'appel qui fournit la valeur : pointeur local

- **Séquence** : `mov.l @(48,r13),r1 ; … jsr @r0 ; mov.l @(8,r1),r11 ; add #1,r0 ; mov.l r0,@(32,r11)` :
  la partie (`list[2]`) est chargée dans un registre sauvé avant l'appel virtuel ; `PL[2]->value =
  p->get_level() + 1;` la charge après.
- **Source** : `TextPart *t = PL[2]; t->value = p->get_level() + 1;` (de même `t = PL[12]; t->value =
  f(p) - s->exp;`).
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TWindowSubStatusDisp.cpp` 8C194958).

### P8.170 Table de sauts 0..15 pour quelques cas : cas vides aux bornes

- **Séquence** : `mov #15,r1 ; cmp/gt r1,r0 ; bt fin ; cmp/pz r0 ; bf fin ; shll2 ; mova ; jmp` puis 16
  entrées dont la plupart vont à la fin ; avec les seuls cas utiles (3..10, ou 8..10) mwshc soustrait la
  base ou fait un arbre de comparaisons.
- **Source** : `switch (get_current_map_area()) { case 0: break; case 3: … case 15: break; }` ; pour trois
  cas seulement (8..10), énumérer aussi `case 0: … case 7: break;` et `case 11: … case 15: break;`.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TOTrapAncient01.cpp` 8C141BB0 et
  8C141DBC).

### P8.171 Compteur u16 lu par un accesseur inline : double `extu.w` et global relu

- **Séquence** : `mov.l @r1,r4 ; mov.w @(r0,r4),r0 ; extu.w r0,r0 ; extu.w r0,r0 ; mov.l r0,@(32,r5)`
  avec un littéral de déplacement par champ (0x11AC, 0x11AE…) et `char_file_part2` relu à chaque fois.
- **Source** : `inline unsigned short battle_count(long i) { return char_file_part2->battle[i]; }` puis
  `PL[3]->value = battle_count(0);`. Le pointeur local `unsigned short *c` garde la base et n'étend
  qu'une fois.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TWindowSubStatusDisp.cpp` 8C194E18).

### P8.172 `if (pret) { …; m_flags |= 1; } return;` : délai du `bra` non rempli

- **Séquence** : `mov.w @(4,r13),r0 ; or #1,r0 ; mov.w r0,@(4,r13) ; bra fin ; nop` (l'écriture avant le
  `bra`) alors que les autres sorties du même `switch` mettent l'écriture dans le délai.
- **Source** : `if (window_ctrl_item_use_ready()) { start(); place(p, v & 0xF); m_flags |= 1; } return;`
  (au lieu de `if (!ready()) return; …; m_flags |= 1; return;`). Dans la même fonction, `v & 0xF`
  recalculé exige `#pragma opt_common_subs off`.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : observé, non prouvé (`units/TWindowShortListCtrl.cpp`
  8C2403FC, reste un écart de 20 octets ailleurs).
- **Phase 72** : **prouvé** (`units/TObjCMAssignMenu.cpp` 8C0991A0, `TObjCMHairMenu::run_task`) :
  `} else if (!is_open) { if ((fade += k) <= 0.0f) { fade = 0.0f; m_flags |= 1; } return; } else {`
  donne `mov.w r0,@(4,r13) ; bra fin ; nop`. Le `return;` dans le `if` interne ou `if (x > 0) return;`
  remplissent le délai (DIFF). Même forme dans `TObjCMName::run_task` (8C09A4F0) et
  `TObjCMProportion::run_task`.

### P8.173 Constructeur appelé par `new` : les appelants déclarent les flottants d'abord

- **Séquence** : à l'appel de `motion_point_table_init` (8C11926C), `mova ; fmov @r0,fr5 ; mov r14,r4 ;
  fldi1 fr6 ; mova ; fmov @r0,fr4 ; mov.l …,r0 ; jsr @r0 ; mov #2,r5` : l'entier `channels` part dans le
  délai, après les trois flottants.
- **Source** : dans l'unité appelante, `MotionPointTable(float a, float b, float step, long channels);` et
  `new MotionPointTable(7.0f, 12.0f, 1.0f, 2)`. C'est la règle de P8.166 (préparation dans l'ordre de
  déclaration) appliquée à un constructeur.
- **Piège** : la définition est prouvée avec l'entier en tête (`units/motion_point_table.cpp`,
  `motion_point_table_init(t, channels, a, b, step)`). Les deux ordres coexistent donc dans les preuves :
  l'ABI sépare les bancs, et seul l'appelant révèle l'ordre de sa déclaration. Ne pas recopier le
  prototype de la définition dans les appelants.
- **Contre-épreuve** (2026-11-27) : avec `MotionPointTable(long channels, float a, float b, float step)`
  et `new MotionPointTable(2, 7.0f, 12.0f, 1.0f)`, `TObjEneBeast_load_assets` diffère de 8 octets :
  `mov #2,r5` avant le `jsr` et `fldi1 fr6` dans le délai, deux fois.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TObjEneBeast.cpp` 8C0E58E8 ; même
  déclaration dans `units/TObjEneDimedian.cpp` et `units/TObjEneShark.cpp`).

### P8.174 Affectation morte dans le bloc d'un `return` : `rts` sur place

- **Séquence** : `cmp/gt` du test `file_count > 8`, puis `bf corps ; rts ; nop` : le retour est émis sur
  place, juste après le test. Sans l'astuce, mwshc émet `bt` vers le `rts` final de la fonction.
- **Source** : `if (file_count > 8) { file_count = file_count; return; }`. L'affectation morte donne au
  bloc du retour un contenu au moment du placement des blocs ; elle est supprimée ensuite, mais le bloc
  reste en place.
- **Formes essayées sans succès** (sous-agent de la phase 67) : `if (n <= 0) return`, accolades, `long i`,
  `else`, borne locale, compilateurs r3 et mars, `-O3`, inline vide, boucle, `goto`.
- **Contre-épreuve** (2026-11-27) : sans la ligne `file_count = file_count;`, `init` diffère de 51
  octets à partir de +0x10 (`bt` vers la fin, `rts ; nop` absents après le test).
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TObjCMLoadAfsTextureReq.cpp`
  8C13FCC4).
- **Variante avec épilogue** (phase 67) : `tst r0,r0 ; bf corps ; bra fin ; nop` après un prédicat virtuel
  (bloqué depuis la phase 34, P7.26). Source : `if (state == 0) return; if (!v11(600.0f, 50.0f))
  { state = state; return; } …` ; **prouvé** (`units/TObjCityElevator.cpp` 8C1C2F14).

### P8.175 Pointeur rendu par une fonction « void » : r0 intact jusqu'au `rts`

- **Séquence** : après `jsr` vers une fonction qui rend un pointeur, le pointeur reste dans r0 jusqu'à la
  fin ; chaque champ est adressé par une copie (`mov r0,r6 ; add #20,r6`, `mov r0,r1 ; add #44,r1`) et
  aucune instruction ne modifie r0 (pas de `add #44,r0` final).
- **Source** : la fonction rend ce pointeur : `DrawRect *get_draw_rect() { DrawRect *r = base(this);
  r->x -= shift_x; … ; return r; }`. Ghidra montre `void` quand l'appelant ignore r0. Avec une
  fonction `void`, la dernière écriture consomme r0 (`add #44,r0`).
- **Niveau** : `-O4`, plug-in R3 (`// @compiler r3ide`) ; avec mwshc (mars, r3), le même source reste à
  50 lignes d'écart (r12/r13, impasse de [97](97-units-15a.md) §4.2).
- **Lecture Ghidra** : fonction `void` dont le dernier bloc n'écrase pas r0 ; chercher un appel qui
  rend un pointeur au début.
- **Preuve** : **prouvé** (`units/TWindowAddition.cpp` 8C1196B0 ; contre-épreuve : en `void` avec
  `r3ide`, 60 octets diffèrent à partir de +0x1C). Piste pour les impasses voisines du tableau de
  la section 9 (`small_font_*` 8C08747C…, `status_window_draw_number` 8C087800), non essayée.

### P8.190 Partie affectée dans l'argument (`t = PL[k]`) : chargée avant les autres arguments

- **Séquence** : `mov.l lit(language_text),r0 ; mov #32,r6 ; mov.l @(48,r12),r4 ; mov.l @r0,r1 ;
  mov.l @(24,r4),r4 ; mov.l @(44,r1),r3 ; … jsr ; mov.l @(r0,r3),r5` : la liste des parties va droit
  dans r4 (ou r0 : `mov.l @(48,r12),r0 ; … mov.l @(40,r0),r4`), le texte passe par r3. La forme directe
  `f(PL[6], language_text[11][0xE5], 32)` met la liste dans r3 et le texte dans r5.
- **Source** : `TextPart *t; window_text_set_string(t = PL[6], language_text[11][0xE5], 32);` (locale
  morte, partagée par les appels). Le choix est appel par appel : dans `build_stats_page`, les quatre
  premiers appels sur six ; dans `build_resist_page`, trois sur cinq ; dans `build_status_page`, les deux
  premiers et `PL[3]`. Lire dans l'image si la liste est chargée avant le littéral du texte.
- **Essais négatifs** : `TextPart *t = PL[k]; f(t, …)` (seul le premier appel correspond), locales
  neuves par appel, accesseur `part_at`, locale du texte (docs/169 : dix formes).
- **Niveau** : `-O4`, plug-in R3. **Lecture Ghidra** : appel direct, aucune locale visible.
- **Preuve** : **prouvé** (`units/TWindowSubStatusDisp.cpp` 8C194848, 8C1949D0, 8C194CB4).

### P8.191 Indice modifié en place dans l'indexation : `(i + k) * 4` non replié

- **Séquence** : `add #8,r13 ; shll2 r13 ; … mov r13,r0 ; mov.l @(r0,r1),r0` (l'image), au lieu de
  `mov r3,r1 ; add #32,r1 ; mov.l @(r0,r1),r0` (mwshc replie `+ 8` dans la base).
- **Source** : `language_text[30][unit += 8]` (la variable est morte ensuite). `x = x + 8` garde aussi
  le calcul ; `unit + 8`, `(unsigned long)`, accesseur inline le replient.
  Correction (phase 68) : un accesseur inline dont le paramètre d'indice est `unsigned long` ne
  replie pas (prouvé, P8.280).
- **Limite** : avec `[port += 4]` dans le même appel, mwshc hisse `add #4` avant la lecture de la table,
  l'image l'émet après le premier empilement : reste 24 octets.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : observé, non prouvé (`units/TAdPSOPlay.cpp` 8C266354 :
  209 → 24 octets).

### P8.205 Appel à trois arguments mixtes : l'ordre de déclaration du prototype fixe les registres

- **Séquence** : à l'appel de `njCnkEasyDrawMotion` (8C3B947A) depuis `TObjCamera::render`, `mov r12,r1 ;
  mov.l lit(0xE8),r3 ; mov.l @r0,r4 ; add r3,r1 ; fmov @r1,fr4 ; mov.l lit(0x430),r0 ; mov.l lit(f),r1 ;
  mov.l @(r0,r4),r0 ; mov.l @(4,r0),r5 ; … ; jsr @r1 ; mov.l @(8,r0),r4` : l'adresse du flottant dans r1,
  le modèle gardé dans r4, l'adresse de l'appelée chargée après le déplacement 0x430.
- **Source** : prototype déclaré `void njCnkEasyDrawMotion(void *o, float frame, NjMotion *m);` et appel
  `njCnkEasyDrawMotion(model->entry->object, motion_frame, model->motion->motion)`. Le flottant au milieu
  (et non en dernier, ordre du SDK Ninja) change l'allocation des temporaires. Même règle que P8.166 /
  P8.173 : l'ABI sépare les bancs, seule la préparation révèle l'ordre de déclaration de l'appelant.
- **Contre-épreuves** (2026-11-27) : ordre du SDK `(o, m, frame)` : 21 octets d'écart (modèle en r3,
  littéral de l'appelée avant 0x430) ; ordre `(frame, o, m)` : 12 octets ; aide inline `(o, frame, m)`
  qui appelle le prototype du SDK : 18 octets (l'aide ne suffit pas).
- **Piège** : les autres unités (`TODecorBase`, `TLazerFenceSw`, `include/fence.h`) gardent l'ordre du
  SDK sans écart. Ne pas généraliser ; essayer cet ordre quand seuls les registres des arguments
  d'un appel mixte diffèrent. Essayé sans effet sur le constructeur inline de `TObjCMLoadAfsTextureReq`
  (8C140734, trois ordres de paramètres entiers).
- **Niveau** : `-O4`, plug-in R3. **Preuve** : **prouvé** (`units/TObjCamera.cpp` 8C2558B8 : impasse
  de [166](166-units-60.md) levée, [170-lot3](170-units-64-lot3.md)).

### P8.220 Champ court lu par un accesseur inline dans une locale : lecture avancée avant les arguments de pile

- **Séquence** : `mov r3,r1 ; add #114,r1 ; mov.l @(44,r4),r0 ; mov.w @r1,r5 ; mov.l r0,@-r15 ; …` : le
  `short` +0x72 est lu dans r5 avant l'empilement des deux arguments de pile. La lecture directe
  `short x = c->part_x;` la place après les empilements.
- **Source** : `struct TWindowPartsSet { … short px() { return part_x; } short py() { return part_y; } };`
  puis `short x = w->cursor_window->px(); short y = w->cursor_window->py();` avant l'appel à six
  arguments. L'accesseur dans l'expression d'argument, sans locale, ne suffit pas (10 octets d'écart).
- **Niveau** : `-O4`, plug-in `r3ide`. **Lecture Ghidra** : `*(short *)(*(int *)(this + 0x5c) + 0x72)`.
- **Contre-épreuve** : la forme directe diffère de 18 octets à +0x8 (impasse de
  [163](163-units-57.md), 9 formes alors).
- **Essais négatifs** (même idée, sans effet) : `TItemObjMoonAtomizer` 8C259210 (accesseur sur une
  dérivée locale de `LockOnTarget`, fonction libre inline, locale `short`), `TWindowMessageLog`
  8C226054 (accesseurs `line_y(k)`, `line_bottom(k)`), `TWindowMenuInfomation` 8C1DC788.
- **Preuve** : **prouvé** (`units/TWindowSubSymbolChat.cpp` 8C1D2760).

### P8.221 P8.168 dépend du plug-in : accesseurs inline de l'entrée de modèle et `r3ide`

- **Séquence** : celle de P8.168 (globale du modèle dans un registre plus haut que `this` relu).
- **Source** : `static inline NjObject *bml_object(BinModel *m, long i) { return m->entry[i].object; }`
  et `bml_texlist(m, i)`, puis `model = bml_object(X_model, k); texlist = bml_texlist(X_model, k);`,
  fichier compilé avec `// @compiler r3ide`. Dans `load_assets`, passer la **globale** relue
  (`bml_object(X_model, 0)`) et non la locale `m` (6 octets d'écart sinon).
- **Contre-épreuves** : `TObjNpcMoja` 8C177EC0 : accesseurs et build du 21 mars, 6 octets ; forme
  directe et `r3ide`, 11 octets. `TOLightMachine01` 8C1C05A8 : accesseurs et build du 21 mars,
  187 octets ; forme directe et `r3ide`, 12 octets. Il faut donc les deux à la fois.
- **Piège** : un accesseur dans un constructeur inline appelé par `new` empêche le dépliage du
  constructeur (taille et relocations changent) ; `#pragma inline_depth(2)` le rétablit
  (`TOKurage_create` 8C1232B4, toujours 41 octets d'écart, non prouvé).
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/TObjNpcMoja.cpp` 8C177EC0,
  `units/TOLightMachine01.cpp` 8C1C05A8 et 8C1C0780).

### P8.222 Copies par blocs `(tampon + K) + d * taille` : fonction inline de copie

- **Séquence** : `mov r13,r1 ; mov r12,r4 ; add r0,r1 (K) ; … ; add r1,r11 (d * taille)` : l'adresse
  source est `(tampon + K) + d * taille`, avec `d * 0x1200` calculé une fois pour deux blocs. La forme
  `buf + K + d * taille` est réassociée en `(buf + d * taille) + K`.
- **Source** : `inline void battle_param_copy(char *dst, char *src, long d, long size) { njMemCopy(dst,
  src + d * size, size); }` puis `battle_param_copy(dst + 0xD80, buf + 0x3600, d, 0x1200);` (quatre
  appels). `char *dst = battle_params;` déclaré **avant** `long d = …;` (sinon r11/r12 échangés,
  13 octets).
- **Niveau** : `-O4`, plug-in `r3ide` (build du 21 mars : 69 octets d'écart).
- **Preuve** : **prouvé** (`units/unit_8C179728.cpp` 8C179A10 ; impasse de [40](40-units-4.md),
  [78](78-units-10.md), [102](102-units-16b.md) levée).

### P8.223 Table des textes en r6 avant l'appel à cinq arguments : prototype `(x, y, texte, couleur, z)`

- **Séquence** : `mov.l lit(0x144),r6 ; … ; mov.l @(56,r1),r4 ; … ; mov.l @(r0,r4),r4` (table des
  textes dans r4, décalage du champ dans r6) ; le prototype de Ghidra donne l'inverse.
- **Source** : `void draw_text_at_depth(float x, float y, char *s, long color, float z);` (déjà celui de
  trois autres fichiers) et les appels dans cet ordre. Cas de P8.166 : la préparation suit l'ordre de
  déclaration, même quand l'ABI sépare les bancs.
- **Contre-épreuve** : `(float x, char *s, unsigned long color, float y, float z)` : 39 octets d'écart ;
  `(x, y, z, s, color)` et `(s, color, x, y, z)` : pires.
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/TAdNetModeSelect.cpp` 8C0EC5E8 ;
  impasse de [128](128-units-27.md) levée).

### P8.235 Setter inline à trois flottants : la constante du dernier argument chargée en premier

- **Séquence** : `mova lit(45.42) ; fmov @r0,fr4` en tête, avant `fldi0` et les constantes des autres
  composantes ; `fmov fr5,fr3` (copie de la taille) puis `fmul fr4,fr3` loin de son chargement.
- **Source** : `inline void vset(Vec3 *v, float x, float y, float z) { v->x = x; v->y = y; v->z = z; }`
  puis `vset(&c->dir, 0.0f, s * 25.43f * 0.6f, s * 45.42f);`. Les arguments sont évalués de droite à
  gauche (comme P8.41) : la constante de `z` sort la première. Écrit en trois affectations (avec ou
  sans locale, champs ou tableau), r6/r7 au lieu de r7/r6 et 81 à 89 octets d'écart (cinq formes).
- **Lecture Ghidra** : six affectations de flottants à la suite, rien n'indique l'inline.
- **Niveau** : `-O4`, plug-in `r3ide` (mars et r3 : même écart). **Preuve** : **prouvé**
  (`units/player.cpp` 8C03B778, phase 68).

### P8.236 Locale flottante lue puis diminuée sur place : le résultat garde le registre de la lecture

- **Séquence** : `fmov @rC,fr3 ; … ; fsub fr1,fr2 ; fsub fr2,fr3 ; fcmp/gt fr0,fr3 ; fmov fr3,@r9` (la
  différence reste dans le registre du curseur lu).
- **Source** : `float t = w->text_cursor_y; if (w->shift_y + w->rect_height - 26.0f < t) { t -=
  w->rect_height - 26.0f; if (w->scroll_target_y < t) w->scroll_target_y = t; }`. Écrit `float t =
  w->text_cursor_y - (w->rect_height - 26.0f);` dans le `if`, fr2 et fr3 s'échangent (9 octets) ; avec
  une locale pour `rect_height - 26`, pire (49 octets).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowMessage.cpp` 8C119B38, phase 68).

### P8.237 Champ comparé au résultat d'un appel : lu avant l'appel seulement par une locale

- **Séquence** : `mov.l @(r0,r14),r10 ; jsr get_current_map_area ; … ; cmp/eq r0,r10` (le champ est lu
  avant l'appel et gardé dans un registre conservé).
- **Source** : `void *floor = p->floor; if (floor == get_current_map_area() && …)`. Écrit
  `p->floor == get_current_map_area()` ou dans l'ordre inverse, mwshc appelle d'abord puis lit le champ
  (71 octets d'écart). Même mécanisme pour deux pointeurs globaux comparés à un champ : `void *m =
  model->motions[0].motion; if (motion == m)` donne la lecture de la globale avant celle du champ
  (`motion == model->motions[0].motion` : 31 octets ; opérandes échangés : 62 octets).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TContainerAncient01.cpp` 8C129D20 et
  8C129528, phase 68).

### P8.238 Sens du test : `if (!(u < k))` et branche « vraie » placée en second

- **Séquence** : `mov.l lit(0x9F),r0 ; cmp/hi r1,r0 ; bt fin` (k > u saute la suite), là où `if (u >= k)`
  donne `cmp/hs r0,r1 ; bf fin`, et un retour anticipé `if (u < k) return c;` un `rts` en plus.
- **Source** : `if (!(u < 0x9F)) { … }` (`sjis_to_glyph_index`). Même famille pour les flottants : le
  bloc placé en premier dans l'image est celui du `if` : `if (action_frames >= open_delay_frames) near =
  1; else { boucle }` et `else if (box_scale.y <= 0.2f) { … } else box_scale.y -= 0.025f;` reproduisent
  `fcmp/gt ; bt.s` et l'ordre des blocs ; la forme inverse donne `bf.s` et les blocs échangés.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TNECFontEORFunction.cpp` 8C04BAF0 ;
  `units/TContainerAncient01.cpp` 8C129A14 et 8C129528, phase 68).

### P8.239 Suite de `return 1` puis `return 0` : `movt` pour le dernier test, une variable unique l'évite

- **Séquence** : image `cmp/pl r0 ; bf L ; bra fin ; mov #1,r0 ; L: mov #0,r0` après deux tests qui
  rendent 1 ; mwshc produit `cmp/ge ; movt r0` avec des retours anticipés (`if (n > 0) return 1; return
  0;` ou `if (n < 1) return 0; return 1;`).
- **Source** : `long r; if (a) r = 1; else if (b) r = 1; else if (n > 0) r = 1; else r = 0; return r;`.
  Variante de P7.22 (qui donne le `movt` dans le délai du `rts` pour `if (c) return 1; return 0;`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowChat.cpp` 8C1DDB94 ;
  `units/TNECFontEORFunction.cpp` 8C04BBE4 pour P7.22, phase 68).

### P8.240 Conversion `(unsigned long)` d'un champ flottant relu plus loin : écrire le champ, pas une locale

- **Séquence** : `fmov @r1,fr3 ; … ; bf.s L ; fmov fr3,fr15` puis l'ajustement `fadd 2^32` et `ftrc` sur
  fr3 ; les comparaisons suivantes lisent fr15.
- **Source** : `(unsigned long)action_frames % (unsigned long)(30.0f / (float)particle_rate)` puis
  `if (action_frames > 14.0f && action_frames < 60.0f …)`. Avec `float f = action_frames;` converti puis
  comparé, mwshc ajuste fr15 lui-même (173 octets d'écart).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TContainerAncient01.cpp` 8C129B50,
  phase 68).
### P8.250 Base secondaire convertie par référence : allocation des registres

- **Séquence** : `tst p ; bf ; bra fin ; mov #0,r0` puis `mov.l lit(0x7E4),r0 ; mov p,r14 ; add r0,r14 ;
  tst r14,r14` : le sous-objet est rangé dans r14, l'identifiant dans r13, le joueur dans r12.
- **Source** : le joueur hérite de deux bases ; `PlayerSub &player_data() { return *this; }` (conversion de
  référence, sans test de nul) puis `PlayerSub *sub = &p->player_data(); if (!sub) return 0;`. Avec un
  membre (`&p->sub`), le code est le même mais r14 va à l'identifiant (37 octets d'écart) ; avec la
  conversion de pointeur (`PlayerSub *sub = p;`), mwshc ajoute le test de nul (`bt.s` ; 79 octets).
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/str_TFontSmallLobby.cpp` 8C23CB64).

### P8.251 Comparaisons d'un tri en fonctions inline à retours multiples

- **Séquence** : tri par échanges `for (i…) for (j = i + 1…)` : compteurs en r1 et r3, `i * 0x18` en r7,
  `j * 0x18` recalculé par cas ; comparaisons d'octets dans r10 (`extu.b` doublés).
- **Source** : `static inline long gt2(T *x, T *y) { if (x->k[0] > y->k[0]) return 1; if (x->k[0] ==
  y->k[0]) { if (x->k[1] > y->k[1]) return 1; if (… == … && x->k[2] > y->k[2]) return 1; } return 0; }`
  et `if (gt2(&a[i], &a[j])) { T t = a[i]; a[i] = a[j]; a[j] = t; }`. Écrites en ligne (`s = 1 ; else
  if…`), les comparaisons mettent les compteurs en r7/r14 et ajoutent un registre sauvé (36 octets de
  plus).
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/frontend_screen_goto.cpp` 8C1CCC60
  et 8C1CCE64, la même source pour des éléments de 0x18 et 0x14 octets).

### P8.252 Indice `c + 1` : locale incrémentée contre décalage replié dans la base

- **Séquence** : `mov r0,… ; add #1,r0 ; shll2 r0 ; … ; mov.l @(r0,r3),r4` (r0 garde l'indice déjà
  comparé à 3).
- **Source** : `long c = o->cursor; if (c == 3) … else { c++; f(t[c]); }`. Avec `t[o->cursor + 1]`,
  mwshc ajoute 4 à la base (`add #4,r3`) et décale l'indice seul.
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/TAdDifficultySelect.cpp` 8C0ED15C,
  8C0ED250).

### P8.253 Somme de trois appels : l'opérande droit évalué d'abord

- **Séquence** : `jsr q(2,55) ; mov r0,r9 ; jsr q(0,53) ; mov r0,r8 ; jsr q(1,55) ; add r0,r8 ; add r9,r8`.
- **Source** : `m = q(0, 53) + q(1, 55) + q(2, 55);` : l'opérande droit de l'addition externe est appelé
  en premier, puis le sous-arbre gauche de gauche à droite. Ghidra écrit la somme dans l'ordre des
  registres (`iVar2 + iVar3 + iVar1`).
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/TAdDifficultySelect.cpp` 8C0EC750).

### P8.254 Constructeur à retour anticipé : relecture de `this` dans le délai

- **Séquence** : `jsr goto_return_sequence ; mov.w r0,@(4,r3) ; bra fin ; mov.l @r15,r0`, la cible étant
  après le `mov.l @r15,r0` final (P3.5).
- **Source** : `if (n == 0) { m_flags |= 1; goto_return_sequence(); return; }` dans le constructeur.
  Avec `else`, le délai reste `nop` (3 octets d'écart).
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/TAdDifficultySelect.cpp` 8C0EC750).

### P8.255 Prédicat sur un pointeur global : `== 0`, `else` et ternaire `1 : 0`

- **Séquence** : `mov.l @r0,r3 ; tst r3,r3 ; bf L ; rts ; mov #0,r0 ; L: … ; tst r0,r0 ; subc r1,r1 ;
  add #1,r1 ; rts ; mov r1,r0`.
- **Source** : `if (g == 0) return 0; else return (g->f & 0x0F) ? 1 : 0;`. Avec `!= 0` au lieu du
  ternaire, mwshc fusionne les deux sorties (`bra ; mov #0,r3`) ; sans `== 0 … else`, le cas nul va en
  dernier (P7.30).
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/TWindowOptionCtrl.cpp` 8C2279C0).

### P8.256 Argument `short` : le type du paramètre décide de l'`exts.w` chez l'appelant

- **Séquence** : champ `short` passé par `mov.w @r13,r5` seul, ou `mov.w @r0,r0 ; … ; exts.w r0,r6`.
- **Source** : paramètre `short` : pas d'extension à l'appel (`TWindowCheckBox_set_selection(w, short)` ;
  un `long` global y passe aussi sans conversion). Paramètre `long` : `exts.w` redondant après le
  `mov.w` (`set_sound_balance(long, long)`).
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/TWindowOptionCtrl.cpp` 8C227718,
  8C2271BC).

### P8.257 Décalage final dans le délai du `rts` : non reproduit

- **Séquence** : `and r1,r0 ; shlr2 r0 ; rts ; shlr2 r0` (`(g->f & 0xF0) >> 4`, sans signe).
- **Formes essayées** (dix) : `(unsigned long)(x & 0xF0) >> 4` en `long`, `unsigned long` ou `short` ;
  `& 0xF0u`, `>> 4u`, `/ 16u`, `/ 16`, `>> 2 >> 2`, locale intermédiaire ; trois compilateurs. Toutes
  donnent `shlr2 ; shlr2 ; rts ; nop` (5 octets d'écart).
- **Preuve** : **observé, non prouvé** (8C2279E8 `system_file_get_udp_setting`, unité
  `TWindowOptionCtrl`).
### P8.265 Flottants conservés : l'ordre des affectations (et des déclarations) fixe fr13..fr15

- **Séquence** : deux flottants vivants à travers des appels prennent fr15 et fr14 dans un ordre
  donné ; l'image a `z → fr15, x → fr14` (`scroll_bar_draw`) ou `inverse → fr13, longueur → fr14`
  (`csn_collect_cells_along_segment_xz`).
- **Source** : `x = st->x + st->w - 22; y = st->y; z = -1 / (st->z + 0.1495);` (x avant z) ;
  `float len2, len, inv;` (longueur déclarée avant l'inverse). L'ordre des déclarations ne change
  rien dans le premier cas (quatre ordres essayés), l'ordre des affectations ne change rien dans le
  second : les deux leviers sont à essayer.
- **Contre-épreuve** : `z` calculé en premier (3 permutations sur 6) ; `float len2, inv, len;`
  (5 octets d'écart).
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/scroll.cpp` 8C19A130 ;
  `units/str_csnVector.cpp` 8C01154C, 8C011434 ; phase 68, [171](171-units-65-lot3.md)).

### P8.266 Argument flottant calculé dans une variable avant l'appel

- **Séquence** : `mova lit(615),r0 ; fmov @r0,fr4 ; mov r15,r4 ; mov #-1,r5 ; mova lit(418) ; fmov
  @r0,fr5 ; … ; jsr @r0 ; fsub fr1,fr4` : le premier flottant est chargé avant les entiers.
- **Source** : `w = (float)text_get_max_line_width(buf); w = 615.0f - w;
  draw_text_at(buf, 0xFFFFFFFF, w, 418.0f);`. Avec `615.0f - w` dans l'appel, mwshc charge `fr5`
  (418) d'abord : 4 octets d'écart.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TOChatSensor.cpp` 8C2694C8, phase 68).

### P8.267 Accesseurs inline de ligne et de champ : adresse de l'entrée gardée à part

- **Séquence** : `mov r14,r1 ; add #4,r1 ; mov r1,r0 ; add #8,r0 ; mov.b @(1,r0),r0` puis
  `mov.b @(8,r1),r0` pour la même entrée (deuxième octet puis premier) ; avec un tableau à deux
  dimensions, mwshc replie tout en `mov.b @(13,r14)`.
- **Source** : `struct PalEntry { unsigned char type, icon, f2, f3; unsigned char get_icon()
  { return icon; } };` et `struct ActionPalette { long f0; PalEntry set0[4]; PalEntry set1[4];
  PalEntry *row(long set) { return set == 0 ? set0 : set1; } };` ; appel
  `set_slot(0, pal->row(0)[2].type, pal->row(0)[2].get_icon())`. Le `this` de l'accesseur de champ
  garde l'adresse de l'entrée ; la ligne constante est repliée en `+4` / `+20` (pas `sets + 16 + 4`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowSubCustomEquip.cpp` 8C197F50,
  8C1984B0 ; quatre formes avant, phase 68).

### P8.268 Facteur commun nommé (`t *= k`) contre `t * k * d`

- **Séquence** : `fmul fr6,fr2 ; fmov fr2,fr0 ; fmul fr7,fr0 ; fmul fr3,fr2` : le facteur `t * k` est
  copié pour son premier usage et écrasé au second.
- **Source** : `t *= k; dx -= t * dir[0]; dz -= t * dir[2];`. Avec `t * k * dir[0]`, le facteur est
  un temporaire et mwshc écrase `dir[0]` (`fmul fr2,fr7`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/str_csnVector.cpp` 8C011E10, phase 68).

### P8.269 `case N: default:` partagés : `bra` vers le dernier cas

- **Séquence** : `tst r0,r0 ; bt L0 ; cmp/eq #1,r0 ; bt L1 ; cmp/eq #2,r0 ; bt L2 ; bra L2 ; nop`
  (le défaut saute au même bloc que le dernier cas).
- **Source** : `switch (c) { case 0: return 2; case 1: return 1; case 2: default: return 3; }` ;
  `switch (line) { case 0: return 0; case 1: default: return 1; }`. Ghidra montre des `if`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowSubCustomEquip.cpp` 8C198548,
  8C198568, phase 68).

### P8.270 `(a - b) & 0xFFFF` contre `(unsigned short)(a - b)` : comparaison signée ou non

- **Séquence** : `sub r3,r0 ; extu.w r0,r1 ; mov.l lit(0xC00),r0 ; cmp/gt r1,r0`.
- **Source** : `if (((t - select_angle) & 0xFFFF) < 0xC00)` (opérandes `long`). Le cast
  `(unsigned short)(t - select_angle) < 0xC00` donne `cmp/hi` : 1 octet d'écart.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowSubCustomEquip.cpp` 8C197DEC,
  phase 68).

### P8.271 Inline booléen : `return a && b` contre `if (a && b) return 1; return 0;`

- **Séquence** : `return a && b;` (ou `long ok = 0; if (…) ok = 1; return ok;`) donne un drapeau dans un
  registre conservé (`mov #0,r11 … mov #1,r11 ; tst r11,r11`) ; `if (a && b) return 1; return 0;`
  donne `bf L ; bra J ; mov #1,r0 ; L: mov #0,r0 ; J: tst r0,r0`.
- **Source** : dans `TObjEneDD_ST`, `entity_alive` et `entity_valid` sont de la première forme,
  `target_in_sight` (test de vue `csnLookAt`) de la seconde.
- **Niveau** : `-O4`, `r3ide`, avec `#pragma inline_depth(4)` (P8.274). **Preuve** : **prouvé** pour
  la première forme (`units/TObjEneDD_ST_8C05C01C.cpp` 8C05C438) ; la seconde rapproche 8C05C54C à
  9 octets (r11 / r12 permutés dans l'autre branche, impasse).

### P8.272 Paramètre pointeur utilisé comme curseur, copie gardée pour le retour

- **Séquence** : `mov r5,r3` en tête, puis `mov.l r1,@r5 ; add #4,r5` dans la boucle et `mov.l @r3,r0`
  au retour.
- **Source** : `CsnCell *c; CsnCell **start = buf; … *buf++ = c; … *buf = 0; return (long)start[0];`
  (`c` déclaré avant `start` : sinon r1 et r3 sont permutés). Un curseur local `out = buf` donne
  l'inverse (curseur en r7).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/str_csnVector.cpp` 8C0116C4, phase 68).

### P8.273 `!(++n < K)` contre `++n >= K` : forme niée de la borne de boucle

- **Séquence** : `add #1,r7 ; cmp/gt r7,r13 ; bf sortie` (borne 0x100 en r13).
- **Source** : `if (!(++n < 0x100)) break;`. `if (++n >= 0x100) break;` donne `cmp/ge r13,r7 ; bt`.
  Ghidra écrit `if (0xff < n) break;`. Complète la règle « borne écrite = borne de l'image »
  (P8.64).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/str_csnVector.cpp` 8C01164C, 8C0116C4,
  8C01154C, 8C011434, phase 68).

### P8.274 Inline booléens imbriqués : `#pragma inline_depth(4)`

- **Séquence** : une fonction déroule trois ou quatre niveaux de petites fonctions inline (test de
  cible vivante, valide, en vue, appelées depuis `check_target_visible`, elle-même inlinée dans
  `check_target_visible_or_any`) ; sans pragma, le niveau le plus profond reste un `jsr`.
- **Source** : `#pragma inline_depth(4)` en tête de fichier (P3.9 l'avait vu pour des destructeurs) ;
  `inline_depth(2)` suffit pour `set_target_id_checked` dans `find_nearest_target`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneDD_ST_8C05C01C.cpp`, 20
  fonctions, phase 68).
### P8.280 Indice non signé d'un accesseur inline : `(i + k) * 4` non replié (prouvé)

- **Séquence** : `mov.l lit(0x135),r0 ; add r0,r11 ; shll2 r11 ; mov r11,r0 ; mov.l @(r0,r1),r5`
  (l'indice est modifié en place), au lieu de `mov.l lit(0x4D4),r1 ; add r1,r3 ; shll2 r11 ;
  mov.l @(r0,r3),r5` (mwshc replie `0x135 * 4` dans la base).
- **Source** : `static inline char *get_text(long g, unsigned long id) { return language_text[g][id]; }`
  appelé avec `get_text(11, i + 0x135)`. Avec `long id`, ou `language_text[11][i + 0x135]` direct,
  ou une locale `char **t`, mwshc replie.
- **Lien** : complète P8.191 (`tab[i += k]`) ; c'est le type non signé du paramètre inline qui
  empêche le repli, pas l'accesseur seul.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : prouvé (`units/TWindowMenuIconLine.cpp`
  `icon_line_add_trap_entry` 8C1CDEF4, phase 68, [171](171-units-65-lot4.md)).

### P8.281 Aides non virtuelles qui ignorent `this` : `mov rThis,r4` avant chaque `jsr`

- **Séquence** : `mov.l lit(f),r0 ; jsr @r0 ; mov r14,r4` vers une fonction qui ne lit jamais r4
  (`local_player_is_leader`, `hud_show_after_event` 8C26A174…), alors qu'un autre appel voisin
  (`challenge_retry_available`) a `nop` dans le délai.
- **Source** : méthodes non virtuelles de la classe (`long TObjChallengeRetry::local_player_is_leader()
  { return local_slot == leader_slot; }`). Une fonction libre ne recharge pas r4.
- **Ghidra** : fonction `void f(void)` dont les appelants écrivent r4 ; `this` inutilisé.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : prouvé (`units/TObjChallengeRetry.cpp`, cinq aides
  8C26A050..8C26A174, phase 68, [171](171-units-65-lot4.md)).

### P8.282 Drapeau initialisé entre l'appel et le test : `mov #0` dans le délai du `bt.s`

- **Séquence** : `jsr get_player_by_id ; … ; tst r0,r0 ; bt.s fin ; mov #0,r7 ; mov.l @(52,r0),r1 ;
  … ; bt L ; mov #1,r7`.
- **Source** : `TObjPlayer *p = get_player_by_id(id); long f = 0; if (p) { if (p->flags & 0x100000)
  f = 1; … s.flag = f; }`. Déclaré avant l'appel, `f` prend un registre sauvegardé (r11) ; dans le
  bloc, le `mov #0` va dans le délai du second test ; `? 1 : 0` prend aussi r11.
- **Niveau** : `-O4`, plug-in R3. **Preuve** : prouvé (`units/str_npcplayerchar_dat.cpp`
  `quest_player_send_stop_at_6x3E` 8C11169C, phase 68, [171](171-units-65-lot4.md)).

### P8.283 Appel imbriqué dans un argument : l'adresse du champ est gardée à travers l'appel

- **Séquence** : l'image recharge le décalage après l'appel (`jsr player_add_stat_mst ; … ;
  mov.l lit(0x146),r0 ; mov r13,r5 ; add r0,r5 ; jsr stat_subtract_if_positive`). mwshc, avec
  `g(&b[1], f(o, b[1]))`, calcule `&b[1]` avant `f` et le garde dans r12 (sauvegardé en tête).
- **Source** : `short r; r = player_add_stat_mst(owner, b[1]); stat_subtract_if_positive(&b[1], r);`
  (une locale pour le résultat, sept fois).
- **Niveau** : `-O4`, plug-in R3. **Preuve** : prouvé (`units/TItemEquipBase_8C209D30.cpp`
  `apply_bonuses` 8C20A0DC, phase 68, [171](171-units-65-lot4.md)).

### P8.284 Tests de drapeaux par accesseur inline : un `subc` et un registre sauvegardé par test

- **Séquence** : `mov.l @(r0,r9),r1 ; mov r1,r0 ; and #2,r0 ; tst r0,r0 ; subc r11,r11 ; add #1,r11 ;
  tst r11,r11 ; bt` puis `mov r1,r0 ; and #4,r0 ; … subc r12,r12` : chaque test a son registre
  (r8, r10..r14 dans une même fonction), le mot de drapeaux est relu une fois par paire.
- **Source** : `long has_flag(unsigned long m) { return (equip_flags & m) ? 1 : 0; }` et
  `if (has_flag(2) && !has_flag(4))`. Le test direct `equip_flags & 2` donne `tst ; bt` sans `subc`.
- **Lien** : P3.2 (prédicat matérialisé).
- **Niveau** : `-O4`, plug-in R3. **Preuve** : prouvé (`units/TItemEquipBase_8C209D30.cpp`
  `equip` 8C209F6C, destructeur 8C209E10, `unequip` 8C20A348, phase 68, [171](171-units-65-lot4.md)).
### P8.295 Copie de liste par une inline à destination éclatée : source dans le registre de l'appel

- **Séquence** : `jsr f ; mov r13,r4 ; mov r0,r4 ; tst r4,r4` (pointeur rendu gardé en r4), puis
  `mov.l @(r0,r4),r3 ; mov r14,r1 ; add #52,r1 ; add r0,r4 ; mov.l r3,@(48,r14) ; bra ; add #4,r4` : la
  source avance depuis r4, la destination est prise directement en `this + 0x34`.
- **Source** : `static inline void id_list_copy(long *cnt, IdEntry *de, const SrcList *s)` appelée par
  `id_list_copy(&a->targets.count, a->targets.e, &t->list)`. Une inline `(IdList10 *d, const SrcList *s)`
  calcule `d` puis `d + 4` (`add #48 ; add #4`) ; sans inline, le pointeur rendu passe en r1.
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/player_attack.cpp` 8C1AADA8 ;
  variante P8.68 : `id_list_first(&a->targets)` pour 8C1AAE50).

### P8.296 Écriture morte gardée : le même champ d'une locale affecté deux fois

- **Séquence** : `mov #24,r0 ; fmov fr0,@(r0,r15)` deux fois avec deux constantes, puis `mov #0,r0 ;
  fmov fr1,@(r0,r15)` deux fois : aucune lecture entre les deux.
- **Source** : `b.x = -8.75f; b.y = 43.92f; b.x = 28.79f; d.x = 0.0f; d.y = 39.0f; d.x = 0.0f;` (faute
  probable du code d'origine : `z` voulu). mwshc n'élimine pas l'écriture morte d'une locale de pile.
- **Ghidra** : les deux écritures restent visibles.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TPhotonBlastBase.cpp` 8C13ECDC).

### P8.297 Un littéral par élément : globales distinctes et non un tableau

- **Séquence** : `mov.l lit(8C320050),r3 ; mov.l lit(8C32005C),r12 ; mov.l lit(8C320068),r6 ;
  mov.l lit(8C320074),r4` puis copies de 3 mots ; de même `mov.l lit(8C2917BC/C0/C4/C8),r0 ; fmov @r0`.
- **Source** : quatre `extern Vec3f` (ou quatre `extern float`) séparés. Un tableau `Vec3f t[4]` copié
  par `t[1]` donne une base unique et des déplacements (`add`, registres différents) : 568 octets d'écart
  sur 8C13ECDC ; `float b[4]` donne `mov r3,r0 ; add #4,r0`.
- **Ghidra** : nomme parfois le premier élément comme un tableau (`TPhotonBlastBase_camera_vector_table`
  `u32[6][3]`, `boss2_arena_bounds f32[4]`) : la table est faite de symboles distincts.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TPhotonBlastBase.cpp` 8C13ECDC,
  `units/TBoss2DeRolLe_8C1761C0.cpp` 8C1761C0).

### P8.298 Racine puis enfant dans la même variable : `o = root; o = o->child;`

- **Séquence** : `mov.l @r0,r10 ; … ; mov.l @(44,r10),r10` (racine puis enfant dans r10) ; dans la
  boucle les constantes hissées prennent r13..r11 et l'objet r10.
- **Source** : `NjObject *o = model->entry[5].object; NjsArgb mat = …; o = o->child;` avant l'appel de
  lumière, puis `o = o->sibling` à chaque tour. `NjObject *o = model->entry[5].object->child;` donne
  l'objet en r12/r13 et les constantes en dessous (allocation inversée, 22 à 101 octets d'écart).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss2DeRolLe_8C1761C0.cpp` 8C176674,
  8C176B28). Même inversion non levée : `units/TObjEneMe1CanadinLeader.cpp` 8C095BD4 (impasse).

### P8.299 Temporaire de bloc : le calcul reste à sa place

- **Séquence** : `lds r0,fpul ; mov r13,r3 ; mov.l lit,r1 ; add #16,r3` (adresse du champ calculée
  après le résultat de `rand`) ; `mov #0,r1` juste avant `mov.l r1,@(40,r12)` au lieu d'être hissé.
- **Source** : `{ float y = RANDF() * 4.0f + 2.0f; p->vel.y = y; }`, `{ long b = (long)(RANDF() *
  65536.0f); p->ang_b = b; }`, `float d = …; v->z -= d;`. L'affectation directe laisse mwshc hisser
  l'adresse ou la constante avant le calcul flottant.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss2DeRolLe_8C1761C0.cpp` 8C176448,
  8C1768D4).

### P8.300 Drapeau volatile autour d'un appel : les écritures successives restent

- **Séquence** : `jsr AT_apiCall ; mov.l r1,@r3` puis `mov.l lit,r1 ; mov #0,r6 ; mov #1,r0 ;
  mov.l r6,@r1 ; … ; mov.l r0,@r1` (0 puis 1 dans la même globale, entre deux appels).
- **Source** : `extern volatile long socket_call_busy;` et `busy = 1; f(); busy = 0;` deux fois de
  suite. Sans `volatile`, l'écriture du 0 disparaît (P2.5 : pas d'écriture morte).
- **Niveau** : `-O4`, `r3ide` (bibliothèque réseau du jeu). **Preuve** : **prouvé**
  (`units/TTcpSocket.cpp` 8C010934 ; les autres appels AT du fichier restent identiques).

### P8.301 `switch` case 0 / default : cas nul placé avant sur un test à zéro

- **Séquence** : `exts.w r4,r0 ; tst r0,r0 ; bt L ; bra M ; nop ; L: mov #0,r0 ; rts ; mov.l
  r0,@(48,r5) ; M: (cas non nul)`.
- **Source** : `switch (size) { case 0: s->send_pending = 0; break; default: s->abort_flag |= 1;
  break; }`. `if (size == 0) … else …` donne `bf M` ; `if (size) … else …` et le retour anticipé donnent
  d'autres dispositions. Variante de P7.9 (avec `return`) et de P7.26 (un seul `case`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TTcpSocket.cpp` 8C010DAC).

### P8.302 Résultat short d'une méthode inline rangé dans un long

- **Séquence** : `mov #0,r0` (branche sans socket) puis `exts.w r0,r0 ; tst r0,r0 ; bt` et `neg
  r0,r0` plus loin : la valeur reste dans r0.
- **Source** : `long st = s->stat();` (méthode `short stat()` dépliée). `short st = s->stat();` donne
  `exts.w r0,r1 ; tst r1,r1` ; `if (short st = s->stat())` aussi.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TTcpSocket.cpp` 8C010A1C, 8C010BCC).

### P8.303 Méthode inline dans un constructeur parent déplié : profondeur d'inline

- **Séquence** : le constructeur fille déplie celui du parent (`this` relu de `@(4,r15)`), mais les
  méthodes inline appelées par ce dernier restent des `jsr`.
- **Source** : écrire le corps de ces méthodes à la main dans le constructeur parent inline (`flags |=
  0x100; flags &= ~0x200;` au lieu de `init_8C091508()`) ; le compilateur ne déplie pas un troisième
  niveau (cf. P3.9, `inline_depth`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneMe1CanadinLeader.cpp` 8C095504).
### P8.310 Méthode inline d'une sous-structure : décalage non replié, indice `short`

- **Séquence** : `mov.l @(r0,r9),r6 ; add r13,r6 ; add #72,r6 ; exts.w r14,r0 ; mov.b r4,@(r0,r6)`
  (r13 = 0x3BC hissé, base de la sous-structure ; +0x48 ajouté ensuite) au lieu de
  `mov.l lit(0x404),r0 ; add r0,r5 ; exts.w r14,r0 ; mov.b r3,@(r0,r5)`.
- **Source** : `struct TechState { char _pad[0x48]; signed char levels[19]; void set_level(short t,
  signed char v) { levels[t] = v; } };` puis `owner->tech.set_level(i, total);`. L'écriture directe
  `owner->tech.levels[(short)i] = total` replie 0x3BC + 0x48 en 0x404 et hisse d'autres constantes.
  Le paramètre `short` donne le `exts.w` de l'indice (compteur `long`). Même cas pour un flottant :
  `owner + 0x754 ; add #8` (champ d'une sous-structure).
- **Niveau** : `-O4`, plug-in `r3ide`.
- **Preuve** : **prouvé** (`units/TItemProUnit.cpp` 8C17BA14 et 8C17BB24, phase 68,
  [171](171-units-65-lot6.md)).

### P8.311 `x += -x` déplié : `sub rN,rN` pour écrire zéro

- **Séquence** : `sub r1,r1 ; mov #112,r0 ; mov.l r1,@(r0,r13)` (un champ remis à 0) suivi de
  `mov #1,r1 ; mov.l r1,@(r0,r13)` et d'un appel commun (son du curseur).
- **Source** : une méthode inline `void move_cursor(long d) { cursor += d; refresh = 1;
  snd_play_cursor_se(); }` appelée avec `move_cursor(-cursor)`. mwshc réduit `cursor + -cursor` en
  `sub`. Les autres appels de la même méthode donnent `count - 1 - cursor` puis `+ cursor`
  (`mov.l @r0,r5 ; mov.l @r4,r4 ; sub r4,r5 ; add #-1,r5 ; add r4,r5`) : l'ordre des termes du
  delta se lit dans l'image (`word_count - cursor - 1` et `word_count - 1 - cursor` diffèrent).
- **Lecture** : un `sub rN,rN`, ou une somme qui retombe sur une constante, signale un delta passé à
  une fonction inline.
- **Niveau** : `-O4`, plug-in `r3ide`.
- **Preuve** : **prouvé** (`units/TWindowDD_WS_Word.cpp` 8C216490, phase 68,
  [171](171-units-65-lot6.md)).

### P8.312 Fabrique qui appelle un constructeur que d'autres déplient

- **Symptôme** : la fabrique `new T(...)` appelle le constructeur par `jsr`, mais le constructeur
  d'une classe fille contient le corps de celui de `T` (vtable de `T` écrite puis écrasée).
- **Source** : deux formes prouvées.
  - Constructeur `inline` défini **après** la fabrique : `TItemShootModel(...);` déclaré dans la
    classe, la fabrique 8C1AC300, puis `inline TItemShootModel::TItemShootModel(...) {...}`. La
    fabrique l'appelle (copie hors ligne 8C1AC368), les constructeurs de `TItemShootGun` et de
    `TItemShootModelRotZ` (définis ensuite) le déplient. Défini dans la classe, la fabrique le
    déplie et la copie hors ligne disparaît.
  - Constructeurs ordinaires, fabriques écrites **avant** eux dans le fichier : `TRadPtcl` et
    `TDeadPtcl` (8C107870, 8C1079D4) ; `TDeadPtcl` déplie `TRadPtcl` (P4.35, défini plus haut),
    les fabriques 8C1087F0 et 8C108864 gardent l'appel. Écrites après, elles déplient les
    constructeurs ; `#pragma auto_inline off` autour des seules fabriques ne change rien (la
    décision suit le pragma en vigueur à la définition de l'appelée) ; en tête du fichier, il
    empêche aussi `TDeadPtcl` de déplier `TRadPtcl`.
- **Niveau** : `-O4`, plug-in `r3ide`.
- **Preuve** : **prouvé** (`units/TItemShootGun.cpp` 8C1AC368, 8C1AC6E4, 8C1ACA38 ;
  `units/TDeadSpot.cpp` 8C1079D4, 8C1087F0, 8C108864 ; phase 68, [171](171-units-65-lot6.md)).

### P8.313 Lecture de `mw_compare --diff` : les zéros relogés décalent les lignes

- **Symptôme** : `--diff` marque d'un `*` tout un bloc après un literal pool, alors que l'écart réel
  est ailleurs (la ligne « DIFF at +k » ne correspond pas).
- **Cause** : la colonne gauche est l'objet compilé, la droite l'image. `sh-elf-objdump -D` résume
  une suite de mots nuls (relocations non résolues du pool compilé) en une seule ligne `...`, donc
  les lignes des deux colonnes ne sont plus appariées.
- **Lecture** : comparer les suites d'instructions (adresses et cibles masquées, `difflib`) plutôt
  que les lignes ; partir de l'offset de « DIFF at ».
- **Preuve** : **observé** (`units/TWindowDD_WS_Word.cpp` 8C216490 : îlot de deux entrées après le
  `bra` d'un `switch`, phase 68, [171](171-units-65-lot6.md)).

### P8.325 Place de la déclaration d'un pointeur de table : registre d'une constante de la boucle

- **Séquence** : dans une recherche dichotomique, la constante -1 de `count - 1` vit dans r7 (image) ;
  avec la table des noms déclarée trop tôt, mwshc la met dans r0. Deux octets diffèrent, rien d'autre.
- **Source** : `long n = steps + 1; long mid = (count + 1) >> 1; long step = (mid + 1) >> 1;` **puis**
  `char **names = platex_afs_table[afs_index].names;`. Déclarée avant `n`, la table prend la place
  que l'image donne à la constante.
- **Contre-épreuve** : la déclaration avant `n` donne 2 octets d'écart (forme laissée par la phase 67,
  impasse de [170-lot3](170-units-64-lot3.md) §3, une quinzaine de formes essayées).
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/TObjCMLoadAfsTextureReq.cpp`
  8C140128). Trouvé par `tools/permute.py` (phase 69, essai 4139) : la place d'une déclaration est une
  mutation peu coûteuse à tester à la machine avant de la confier à un sous-agent.

### P8.326 Pragma d'optimisation autour d'une seule fonction : observé, non prouvé

- **Observation** : deux impasses correspondent à l'octet quand la fonction seule est entourée d'un
  pragma qui coupe une optimisation :
  - `TItemProUnit::update_equipped` 8C17BAE0 (5 octets sans le pragma) : `#pragma opt_common_subs off`,
    et `OwnerSpeed *s; s = &owner->speed;` séparé ;
  - `TObjEneMe1CanadinLeader::can_attack_target` 8C095BD4 (24 octets) : `#pragma opt_propagation off`,
    borne `member_count` lue dans le `for` et une temporaire pour `k`.
- **Test du fichier entier** (2026-11-27) : le même pragma en tête du fichier casse d'autres fonctions
  (`TItemProUnit.cpp` 10/12 : constructeur et `validate` ; `TObjEneMe1CanadinLeader.cpp` 3/7). Le
  fichier d'origine n'a donc pas été compilé avec cette optimisation coupée.
- **Lecture** : un pragma par fonction est peu plausible dans le code du jeu. Il montre seulement que
  l'écart vient de la passe coupée (propagation des copies, sous-expressions communes) : la vraie
  forme de la source doit produire le même effet sans pragma. Décision de l'utilisateur : pas
  d'`@addr` pour ces deux fonctions.
- **Méthode** : `tools/permute.py` essaie les pragmas `opt_*` parmi ses mutations. Une correspondance
  qui en dépend désigne la passe à contourner ; la tester aussi en tête de fichier avant de conclure.
- **La variante à pragma montre souvent la bonne forme** (phase 69, [172-lot3](172-units-66-lot3.md)) :
  `boss2_common_load_models` 8C143274 correspondait sous `#pragma peephole off`, puis sans pragma en
  reprenant l'ordre des lectures de globales (P8.365) ; `item_drop_pick_weighted_u16` 8C219128 sous
  `opt_lifetimes off` + `scheduling off`, puis sans pragma avec des variables neuves pour la seconde
  boucle (P8.367). Lire ce que la passe coupée change dans le code émis, et l'écrire dans la source.
  Restent observées seulement avec un pragma : 8C2191AC (`opt_loop_invariants` + `opt_propagation`)
  et 8C14E310 (`opt_common_subs`, P8.398). Phase 70 (lot 6) : 8C1D79D4 et 8C1D7E7C
  (`TWindowHelpItem`, `opt_propagation` seul ; le même pragma en tête du fichier casse cinq autres
  fonctions, [173-lot6](173-units-67-lot6.md)). Phase 71 : ces deux-là sont prouvées sans pragma par
  `? 1 : 0` (P8.556).
- **Preuve** : **observé, non prouvé** (variantes régénérables par `tools/permute.py`, journal du
  2026-11-27). Voir aussi P8.172.

### P8.330 Appelée `static` définie plus haut : l'appelant garde ses valeurs dans r5/r6 à travers l'appel

- **Séquence** : dans une boucle, l'appelant range `id` (extu.w) dans r5 et le masque 0xE000 dans r6
  avant la boucle, puis les relit après chaque `jsr` vers `cnk_next_chunk` sans les avoir sauvegardés
  (aucun `mov.l rN,@-r15` pour eux, pas de r13/r14).
- **Source** : `static void cnk_next_chunk(short **pp)` définie **avant** l'appelant dans l'unité.
  mwshc connaît alors les registres que l'appelée écrit (r0, r3, r4 ici) et laisse les autres vivre à
  travers l'appel. Déclarée `extern "C"` (lien externe), la même fonction oblige l'appelant à mettre
  `id` et le masque dans r13/r14 (deux sauvegardes de plus, 55 à 82 octets d'écart).
- **Contre-épreuve** : les compilateurs `r3` et `mars` donnent le même écart sans `static` ; ce n'est
  pas une affaire de build.
- **Lecture** : des registres d'argument relus après un `jsr` vers une fonction voisine désignent une
  appelée à lien interne. Le nom de la fonction devient mangé (`cnk_next_chunk__FPPs`).
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/TCharaMaking.cpp` 8C034484 et
  8C0345CC).

### P8.331 Deux noms de fichier choisis par un `if` : deux mots de pool, pas base + k

- **Séquence** : `mov.l lit(8C2912D8),r14 ; jsr ; … bt ; mov.l lit(8C2912E5),r14` : deux mots de pool
  pour deux chaînes voisines.
- **Source** : deux tableaux de données nommés (`extern char fogentry_dat_name[]`,
  `fogentry_a_dat_name[]`, deux `@sym`). Avec deux littéraux `"fogentry.dat"` et `"fogentry_a.dat"`,
  mwshc ne charge qu'une base et ajoute `add #13,r14` (17 octets d'écart).
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/TFogCtrl.cpp` 8C12257C).
  La forme exacte d'origine (tableaux statiques, chaînes d'une autre unité) reste inconnue.

### P8.332 Retour anticipé d'une feuille : le tableau membre lu dans une locale garde le `rts` en tête

- **Séquence** : `mov.l @gvar,r3 ; tst r3,r3 ; bf L ; rts ; mov #-1,r0 ; L: mov.l @(52,r3),r0 ; …`
  (le `return -1` reste en tête de la fonction sans cadre).
- **Source** : `if (chara_making_main_menu == 0) return -1; CMMainMenu *m = chara_making_main_menu; long *entries = m->entries; return
  table[entries[m->cursor]].id;`. Écrit `table[m->entries[m->cursor]].id` (trois formes : `if (!m)`,
  `if (m) return … ; return -1;`, relecture de la globale), mwshc renvoie `mov #-1,r0` en fin de
  fonction (`bt fin`, 23 octets d'écart).
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/TCharaMaking.cpp` 8C035348).
  Trouvé par `tools/permute.py` (essai 4, « déplacer une expression dans une temporaire typée »).
### P8.345 `if (cond) affectation; else return;` : saut par-dessus le pool et retour mort

- **Séquence** : `mov.l @(56,r13),r1 ; mov r1,r0 ; add #-1,r0 ; cmp/pl r1 ; bf.s L ; mov.l r0,@(56,r13) ;
  bra fin ; nop` puis `L: mov #0,r0 ; bra suite ; mov.l r0,@(56,r13)`, le pool, un `bra fin ; nop`
  inaccessible, et `suite:`.
- **Source** : `if (emit_delay-- <= 0) emit_delay = 0; else return;`. La forme directe
  `if (emit_delay-- > 0) return; emit_delay = 0;` donne `mov #0,r1` qui tombe dans la suite, sans saut
  ni retour mort, et le pool ailleurs (4 octets de moins).
- **Niveau** : `-O4`, plug-in `r3ide`. **Lecture Ghidra** : il supprime le bloc mort (« Removing
  unreachable block ») et perd la suite de la fonction.
- **Preuve** : **prouvé** (`units/TParticleCtrl.cpp` 8C0A7604).

### P8.346 Mutateur inline à deux paramètres : les deux chargements avant les deux écritures

- **Séquence** : après un appel qui rend un objet `p` (r0) : `fmov @(this+72),fr1 ; … fmov @(this+68),fr0 ;
  … fmov fr0,@(p+0x98) ; fmov fr1,@(p+0x9C)` (les deux champs de `this` lus avant toute écriture).
- **Source** : `p->set_scale(size_scale_x, size_scale_y);` avec `void set_scale(float x, float y)
  { scale_x = x; scale_y = y; }` inline. Deux affectations `p->scale_x = size_scale_x;
  p->scale_y = size_scale_y;` alternent chargement et écriture (l'écriture peut toucher `this`).
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/TParticleCtrl.cpp` 8C0A7604, six sites).

### P8.347 `unsigned short` comparé à une constante : `cmp/hs` sans transtypage, `cmp/ge` avec `(long)`

- **Séquence** : `mov.w @r15,r0 ; mov #97,r1 ; mov r0,r3 ; extu.w r3,r3 ; extu.w r3,r3 ; cmp/ge r1,r3 ; bf L ;
  mov #122,r1 ; cmp/ge r3,r1 ; bf L` (bornes d'une lettre minuscule).
- **Source** : `if ((long)ch >= 97 && (long)ch <= 122) ch -= 32;` avec `unsigned short ch`. Sans transtypage,
  `ch >= 97 && ch <= 122` donne `cmp/hs` aux deux bornes (mwshc garde la comparaison non signée de
  l'opérande promu), tout le reste identique.
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/TWindowKeyBoardHard.cpp` 8C1E096C).
  Voir aussi P5.1.
### P8.360 Paramètre `unsigned char` transmis sans extension : prototype à paramètre `unsigned char`

- **Séquence** : `weapon_special_step_up(unsigned char s)` appelle `item_pmt_get_special` deux fois ;
  le premier appel passe `r4` brut (aucun `extu.b`), le second `extu.b r14,r13 ; add #1,r13`.
- **Source** : prototype `void item_pmt_get_special(unsigned char s, short *a, short *b)`, appels
  `f(s, …)` puis `f(s + 1, …)`. Avec un paramètre `long`, mwshc étend `s` dès l'entrée et réutilise
  la valeur étendue pour les deux appels (79 octets d'écart).
- **Locales** : `short a; short b; short dummy;` dans cet ordre (a en +4, b en +2, dummy en +0).
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/areas_8C1630BC.cpp` 8C163C8C,
  8C163CE4).

### P8.361 `f() == 0` contre `!f()` : le booléen inline garde sa valeur

- **Séquence** : `mov.l @r1,r1 ; tst r1,r1 ; subc r0,r0 ; add #1,r0 ; tst r0,r0 ; rts ; movt r0`
  (16 octets) : le booléen `x != 0` est d'abord calculé, puis comparé à 0.
- **Source** : `inline long item_drop_in_challenge() { return challenge_mode_ctrl != 0; }` et
  `return item_drop_in_challenge() == 0;`. Écrit `!item_drop_in_challenge()`, mwshc simplifie en
  `tst ; movt` (10 octets). Dans un `if (… && !f())`, la forme `!f()` correspond.
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/TItemDrop.cpp` 8C21A2C0,
  8C21A2D4, 8C21A284).

### P8.362 `#pragma auto_inline off` sur tout le fichier : unité du lecteur de mouvements

- **Constat** : dans `unit_8C0C3A68` (8C0C3A68-8C0C4BC8), aucune fonction n'est dépliée dans une
  autre (`motion_player_select_slot` reste un `jsr` dans `motion_player_set_motion`,
  `motion_blend_bind_motions` dans `draw_object_tree_with`…), sauf `motion_key_bsearch`, recopiée
  dans `motion_key_find_interval` avec la conversion `float` → `unsigned long` du paramètre dans la
  boucle.
- **Source** : `#pragma auto_inline off` en tête du fichier, et une copie `inline` de la recherche
  appelée par `motion_key_find_interval` (P3.15). Sans le pragma, cinq fonctions recopient leurs
  appelées. À l'inverse, `TAdTitleMenu` déplie bien `vmu_poll_ready_all` et
  `vmu_select_first_present_drive` dans `frontend_check_vmu_space` : le réglage est propre au fichier.
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/unit_8C0C3A68.cpp`,
  34 fonctions).

### P8.363 Liste terminée par zéro : `T *o = *list++;` dans le corps

- **Séquence** : `bra test ; nop ; L: mov.l @r4,r1 ; mov.l @r1,r0 ; add #4,r4 ; or #8,r0 ;
  mov.l r0,@r1 ; test: mov.l @r4,r0 ; tst r0,r0 ; bf L`.
- **Source** : `while (*list != 0) { CnkObj *o = *list++; o->evalflags |= 8; }`. Avec
  `for (; *list; list++) (*list)->evalflags |= 8;`, mwshc garde `*list` du test dans un registre
  (2 octets de moins).
- **Variante** (même unité) : une boucle sur les enfants testée avant d'entrer
  (`mov.l @(44,r13),r14 ; tst ; bt fin`, test du frère en bas) s'écrit `c = o->child; if (c) do {…}
  while ((c = c->sibling) != 0);` ; un `for` donne `bra test` en tête.
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/TObjEnemyCustom.cpp`
  8C0C30FC, 8C0C3114, 8C0C307C ; `units/unit_8C0C3A68.cpp` 8C0C4BC8, 8C0C476C, 8C0C4AF4).

### P8.364 `switch` sur un état négatif : ordre des `case` dans la source

- **Séquence** : `cmp/eq #-1,r0 ; bt Lm1 ; tst r0,r0 ; bt L0 ; cmp/eq #1,r0 ; bt L1 ; bra fin`, puis
  les corps dans l'ordre 0 (qui tombe dans 1), 1, et -1 en dernier.
- **Source** : `switch (ai_state) { case 0: …; /* pas de break */ case 1: …; break; case -1: …;
  break; }`. Les comparaisons sont triées par valeur, les corps suivent l'ordre de la source. Écrit
  avec `case -1` en tête, le bloc de -1 passe devant (79 octets d'écart). Même règle pour
  `vmu_find_drive_with_file` (`case -1` avant `case -2`, `default` à la fin).
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/TObjEnemyCustom.cpp`
  8C0C2928, 8C0C2BB4, 8C0C2CB0, 8C0C2E00, 8C0C29C8, 8C0C2AC0 ; `units/TAdTitleMenu.cpp` 8C03FC64).
  Voir P7.33.

### P8.365 Ordre des lectures de globales avant un appel : une variante à pragma qui guide

- **Séquence** : `boss2_common_load_models` 8C143274 : la sauvegarde de `_nj_control_3d_flag_` se lit
  dans r4 avant `scene_direct_buffer_used` (r10) et `scene_d_rel_buffer` (r8) ; dans la boucle, le
  pointeur de compilation se calcule après l'objet.
- **Source** : `saved = _nj_control_3d_flag_;` **puis** `used = scene_direct_buffer_used; buf =
  scene_d_rel_buffer;`, et dans la boucle `obj = …; p = buf + used;`. Forme de départ (lectures des
  globales avant la sauvegarde) : 22 octets d'écart.
- **Méthode** : `tools/permute.py` (214 essais) a rendu une variante MATCH avec
  `#pragma peephole off` (non retenue, P8.326) ; ses déplacements d'instructions, recopiés sans le
  pragma, correspondent. Une variante à pragma peut donc désigner la vraie forme.
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/TBoss2Tentacle.cpp` 8C143274).

### P8.366 Tableaux locaux : le premier déclaré en haut de la pile

- **Séquence** : `motion_player_apply_node_transform` 8C0C48F4 passe quat en sp+0, ang en sp+16,
  scl en sp+28 et pos en sp+40 (cadre de 52 octets).
- **Source** : `float pos[3]; float scl[3]; long ang[3]; float quat[4];` : mwshc place la première
  locale déclarée à l'adresse la plus haute. Dans l'ordre d'usage (quat d'abord), tout est inversé
  (50 octets d'écart). Même règle pour `float cx, cy, cz, sx, sy, sz;` (`__fsca`, sx en sp+8, cx en
  sp+20) et pour les deux jeux de `motion_blend_eval_node` (104 octets).
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/unit_8C0C3A68.cpp` 8C0C48F4,
  8C0C460C, 8C0C44A4, 8C0C3A68, 8C0C3B78).

### P8.367 Seconde boucle : compteur et total neufs dans un bloc

- **Séquence** : `item_drop_pick_weighted_u16` 8C219128 : la première boucle (somme des poids) est
  identique ; dans la seconde, le tirage vit dans r1 et le compteur dans r3 (r3 et r4 avec un seul
  couple de variables, 14 octets d'écart).
- **Source** : `{ unsigned long r = item_drop_rand_int(d, total, 3); unsigned char j; for (j = 0;
  j != n; j++) { … } }` : des variables neuves pour la seconde boucle. La fonction jumelle sur des
  octets (`rand_pick_weighted_index` 8C2190A8) correspond avec les mêmes variables pour les deux
  boucles.
- **Méthode** : `tools/permute.py` (2 292 essais) a trouvé une variante MATCH sous
  `#pragma opt_lifetimes off` et `#pragma scheduling off` (non retenue, P8.326), qui renommait le
  compteur et le total ; recopié sans pragma, le renommage suffit. Voir P8.365.
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/TItemDrop.cpp` 8C219128).
### P8.375 Chaîne `"\0"` : deux octets nuls dans la réserve, littéraux identiques fusionnés

- **Séquence** : `mov.l lit(base),r0 ; mov.l lit(0xF1),r1 ; add r1,r0` dans deux fonctions, puis la chaîne
  suivante de la réserve à +0xF3 (+0xF1 et +0xF2 nuls).
- **Source** : `return "\0";` dans les deux fonctions (`isp_config_get_phone_number`,
  `isp_config_get_user_name`). mwshc fusionne les littéraux identiques du fichier ; `""` ne réserve
  qu'un octet et décale la suite d'un octet.
- **Niveau** : `-O4`, plug-in `r3ide`.
- **Preuve** : **prouvé** (`units/str_0.cpp` 8C03696C, 8C0369AC, 8C036ABC).

### P8.376 Champ de structure de 4 octets : adresses dans des registres, valeur relue

- **Séquence** : `mov r5,r4 ; add r0,r4` (adresse du champ), `add r0,r6` (adresse de la source),
  `mov.l @r6,r3 ; mov.l r3,@r4 ; mov.l @r6,r0 ; mov.l r0,@r1` : deux copies du même mot, sans
  `@(r0,rN)`.
- **Source** : `e.dns1 = info->dns; e.dns2 = info->dns;` avec un type `struct IpAddr { unsigned long v; }`
  (copie de structure). Avec des `unsigned long`, mwshc indexe par `@(r0,rN)` et garde la valeur.
- **Niveau** : `-O4`, plug-in `r3ide`.
- **Preuve** : **prouvé** (`units/str_0.cpp` 8C035C44).

### P8.377 Locales sans initialiseur : la première déclarée en haut de la pile

- **Séquence** : six mots nuls écrits à sp+0, +4 … +20 dans cet ordre, puis leurs adresses passées en
  ordre inverse (`&d1` = sp+20 en r4).
- **Source** : `unsigned long d1, d2, d3, d4, d5, d6;` puis `d6 = 0; d5 = 0; … d1 = 0;` et
  `f(&d1, &d2, &d3, &d4, &d5, &d6)`. La première déclarée prend l'adresse la plus haute ; les écritures
  suivent l'ordre des affectations. Un tableau `v[6]` se place après le tampon déclaré avant lui.
- **Niveau** : `-O4`, plug-in `r3ide`. Voir P8.111 (agrégats).
- **Preuve** : **prouvé** (`units/str_0.cpp` 8C035B58 ; même règle en 8C035C44, 8C03601C, 8C05FBD8).

### P8.378 Écritures de globales : les premières de la source sortent en dernier

- **Séquence** : les adresses de deux globales chargées d'abord dans des registres sauvegardés, puis les
  autres écritures, et ces deux-là en dernier (la dernière dans le délai du `jsr`).
- **Source** : `sound_ports_open = 1; snd_frame_skip_flag = 0;` écrits **avant** les six autres
  remises à zéro (8C05F9CC). De même `snd_bgm_balance = v;` avant le calcul du volume (8C06084C), et
  `check_room_message_id = 0x45;` avant `check_room_next_state = 2;` quand l'image écrit l'état d'abord.
- **Niveau** : `-O4`, plug-in `r3ide`.
- **Preuve** : **prouvé** (`units/unit_8C05F9CC.cpp` 8C05F9CC, 8C06084C, 8C060894 ;
  `units/TCheckRoomSequence.cpp` 8C15CB24, 8C15C73C). `tools/permute.py` (3 min) n'a pas trouvé
  8C05F9CC : la mutation « déplacer un bloc d'affectations » lui manque.

### P8.379 Retour anticipé à deux sauts, instruction de fin recopiée dans chaque branche

- **Séquence** : `bf suite ; bra L ; nop` en tête, puis en fin `L: bra fin ; mov #11,r0` suivi de
  `mov #0,r0` ; chaque branche d'un `if/else` écrit `ppp_dns_applied = 1` puis `bra` vers `mov #0`.
- **Source** : `if (lan_config.valid != 0) { if (…) { …; ppp_dns_applied = 1; } else { …;
  ppp_dns_applied = 1; } } else { return 11; } return 0;`.
- **Niveau** : `-O4`, plug-in `r3ide`.
- **Preuve** : **prouvé** (`units/str_0.cpp` 8C03601C ; même forme `if (size > 0) {…} else {…;
  return 0;}` en 8C05FBD8).

### P8.380 Mise à jour dépliée : `x = 0` puis appel d'une fonction antérieure, `add #0` résiduel

- **Séquence** : `mov r5,r3 ; add r6,r3 ; add #0,r3` (somme avec un décalage nul), et une écriture
  de la globale relue (`snd_bgm_balance = snd_bgm_balance`).
- **Source** : `snd_se_volume_offset = 0; snd_set_se_balance(snd_se_balance);` : la fonction définie
  plus haut est dépliée (inline automatique, P4.35) avec l'argument relu de la globale.
- **Niveau** : `-O4`, plug-in `r3ide`.
- **Preuve** : **prouvé** (`units/unit_8C05F9CC.cpp` 8C0609BC, 8C060A08, 8C060A80).

### P8.381 `switch` à un seul cas : `tst ; bt L ; bra fin ; nop`

- **Séquence** : `mov.w @(r0,r4),r0 ; exts.w ; tst r0,r0 ; bt L ; bra fin ; nop ; L:` au lieu de
  `bf fin`.
- **Source** : `switch (o->phase) { case 0: if (o->in_draw_range) offer(o); break; }`. Les formes
  `if (phase == 0 && …)` et `if (phase) return;` donnent `bf fin` (29 octets d'écart).
- **Niveau** : `-O4`, plug-in `r3ide`.
- **Preuve** : **prouvé** (`units/TOContainerAncientEnemy.cpp` 8C1E45F4, 8C1E4E84, 8C1E4624, 8C1E4EB4).

### P8.382 `!(x < k)` et `!(n > m)` : la constante ou le second terme à gauche du `cmp/gt`

- **Séquence** : `mov.l lit(0x94),r7 ; … ; cmp/gt r0,r7 ; bt suite` (8C05FF54) ;
  `cmp/gt r3,r5 ; bt suite` (8C15C9A8).
- **Source** : `!(slot.timer < 0x94)` ; `if (!(n > bank_meseta))`. `x >= 0x94` donne `cmp/ge`,
  `x > 0x93` charge 0x93.
- **Niveau** : `-O4`, plug-in `r3ide`.
- **Preuve** : **prouvé** (`units/unit_8C05F9CC.cpp` 8C05FF54 ; `units/TCheckRoomSequence.cpp` 8C15C9A8).

### P8.383 Deux boucles successives : deux variables d'indice

- **Séquence** : la première boucle compte dans r8, la seconde dans r13 (registres sauvegardés
  différents) ; avec une seule variable, la seconde boucle prend r9 et tous les registres décalent.
- **Source** : `long i, j; for (i = …) …; for (j = …) …`.
- **Niveau** : `-O4`, plug-in `r3ide`.
- **Preuve** : **prouvé** (`units/unit_8C05F9CC.cpp` 8C05FD40).

### P8.384 `x >> 16` passé à un paramètre `long` : `shlr16 ; exts.w` dans le même registre

- **Séquence** : `extu.w r10,r6 ; shlr16 r10 ; … ; exts.w r10,r10 ; … ; mov r10,r5`.
- **Source** : `sdMidiPlay(h, song >> 16, (unsigned short)song, 0)` (paramètres `long`) : mwshc
  rend le décalage arithmétique de 16 par `shlr16` + `exts.w`. `(short)(song >> 16)` donne
  `exts.w r14,r5` (1 octet d'écart). Trouvé par `tools/permute.py` (39 essais), simplifié à la main.
- **Niveau** : `-O4`, plug-in `r3ide`.
- **Preuve** : **prouvé** (`units/unit_8C05F9CC.cpp` 8C060794 ; même forme en 8C05FF54).

### P8.385 Paramètre copié tard dans un registre sauvegardé : observé, non prouvé

- **Observation** : `snd_play_se_for_owner` 8C0600D8 copie r4, r6, r7 dans r10, r11, r12 au prologue,
  mais r5 (`owner`) seulement au premier test (`mov r5,r9 ; tst r9,r9`). Toutes les formes essayées
  (recherche dépliée par une fonction `inline`, deux retours, boucle séparée) copient r5 au prologue
  et échangent r9 et r10 (68 octets). `tools/permute.py` (3 min, 3 393 essais) : 53 octets.
- **Preuve** : **observé, non prouvé** (meilleure forme sans `@addr` dans `units/unit_8C05F9CC.cpp`).
### P8.390 `default:` qui tombe dans `case 0:` ; `case 1` rangé en dernier

- **Séquence** : `mov.l @(r0,r14),r0 ; tst r0,r0 ; bt L0 ; cmp/eq #1,r0 ; bt L1 ; … mov #0 ; mov.l r1,@(r0,r14)`
  (remise à zéro), `L0:` suite du traitement, puis `L1:` (cas 1) après tout le reste de la fonction.
- **Source** : `switch (break_pending) { default: break_pending = 0; case 0: … break; case 1: …; break; }`.
  `if (bp) { if (bp == 1) {…; return;} bp = 0; }` place le cas 1 en ligne ; `switch` avec `case 0: break;
  case 1: … return; default: bp = 0;` aussi.
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/TORockCaveBrakable.cpp` 8C1CE65C).

### P8.391 Pool de chaînes : noms intercalés et inline rangée à sa première expansion

- **Observation** : dans `@stringBase0`, chaque nom de classe précède les chaînes des fonctions de
  la classe (« TObjQuestColBase », « <- COLI RANGE », …, « TObjQuestColApcIN », « <- APC RANGE »,
  « TObjQuestColApcINW », « TQuestColCtrl », « COL COUNT : %d »).
- **Source** : `const char *X_name = "X";` définie juste avant les fonctions de chaque classe (et
  déclarée `extern` plus haut). Une fonction `inline` (dans la classe ou hors classe) range ses
  chaînes à sa première expansion, pas à sa définition : la base `editor_apply_params` est une
  fonction ordinaire, et les filles **répètent son code** au lieu de l'appeler.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjQuestColBase.cpp` 8C19D5A0, 8C19DFE0,
  8C19E2C8).

### P8.392 Test de nullité d'une adresse constante gardé par un cast

- **Séquence** : `mov.l @stringBase0,r4 ; add #16,r4 ; tst r4,r4 ; bt` (ou `mov.l text_buffer,r4 ;
  tst r4,r4`) dans une inline `if (s && own)` ; le littéral passé directement replie le test.
- **Source** : `own_string(e, (const char *)"No Item", e->text, 8, 1)` et
  `own_string(e, (const char *)text_buffer, …)`. Une locale `const char *t = "No Item"` ne suffit pas.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemMagEditor.cpp` 8C19F868, 8C19F914,
  8C19FDEC, 8C19EDC8).

### P8.393 Paramètre réutilisé comme résultat : copie possédée d'une chaîne

- **Séquence** : les cinq paramètres copiés dans r14..r10 (`mov r6,r13` pour l'ancienne chaîne), puis
  `mov r0,r13` (nouvelle chaîne) ou `mov r12,r13` (chaîne d'origine) avant `mov r13,r0`.
- **Source** : `if (old && (e->flags & flag)) { e->flags &= ~flag; delete[] old; } if (s && own) {
  … old = new char[n + 1]; strncpy(old, s, n + 1); e->flags |= flag; } else old = (char *)s; return old;`.
  Une locale `r` ou un `return p;` direct libère r13 ou change l'ordre des arguments de `strncpy`.
- **Portée** : la même forme dans l'inline (dix lignes d'icônes) fait correspondre ses expansions.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemMagEditor.cpp` 8C19ECB0, 8C19ED30,
  8C19EFFC, 8C19F124).

### P8.394 Statique locale d'une classe à constructeur inline : objet et garde contigus

- **Séquence** : `mov.l 8C4ECFE4,r6 ; mov.b @r6,r0 ; exts.b r0,r0 ; tst r0,r0 ; bf` puis
  `mov.l @stringBase0,r3 ; mov.l r3,@8C4ECFE0 ; mov.b #1,@r6`, trois fois (objets 8C4ECFE0, E8, F0).
- **Source** : `struct StrRef { const char *s; StrRef(const char *p) : s(p) {} };` et
  `static StrRef ba("BA ");` en tête de la fonction ; la garde suit l'objet (P4.17 pour une garde
  séparée).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemMagEditor.cpp` 8C19F454).

### P8.395 Ordre des instructions : lecture avant une écriture entière pour garder la relecture

- **Séquence** : `fmov @r6,fr15` (nombre d'images) avant `mov.l r5,@(r0,r14)` (drapeaux), puis
  `fmov @r6,fr0` relu pour la comparaison ; l'ordre inverse garde la valeur dans un registre.
- **Source** : `float last = motion_frame_count - 1.0f;` **avant** `motion_ctrl_flags &= ~0x2A;`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjMotion.cpp` 8C01C5F0).

### P8.396 Tables de sphères indexées : décalage au lieu d'une adresse propre

- **Séquence** : `mov.l 8C334E38,r5 ; add #44,r5` (sphère M) ou `add #88` (L) avant
  `entity_alloc_collision_spheres`.
- **Source** : `struct SphereSet { char data[0x2C]; }; extern SphereSet spheres[3];` et
  `&spheres[k]`. Des symboles séparés par taille donnent une adresse propre dans le pool.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TORockCaveBrakable.cpp` 8C1CEA34 et dix
  créations).

### P8.397 Place des déclarations et compteurs de boucle distincts : registres sauvegardés

- **Séquence** : permutation de r12..r14 entre compteur, pointeur rendu et constante d'une boucle.
- **Source** : deux boucles avec des compteurs distincts (`for (long k = 0; k < 16; k++)` puis
  `for (long i = num_players; …)`) au lieu d'un `long i` partagé (8C0B64D8) ; pointeur déclaré hors
  de la boucle (`TObjEntity *p; for (…) { p = get_player_by_id(i); …`) (8C0B6CC4).
- **Impasse** : `tech_collect_targets_pvp` 8C0B6120 reste à 21 octets (r11..r14) après cinq formes
  de déclaration et `tools/permute.py`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TTecPlayerInfluence.cpp` 8C0B64D8,
  8C0B6CC4).

### P8.398 Bornes par difficulté : `mov r6,r0` dans le délai (observé avec pragma)

- **Séquence** : `cmp/gt r1,r3 ; bf.s fin ; mov r6,r0 ; rts ; mov.l r1,@(r0,r4)` ; la source naturelle
  donne `bf fin ; mov r6,r0` (2 octets).
- **Observation** : `tools/permute.py` correspond en 4 essais avec `#pragma opt_common_subs off`
  autour de `TOTrapAncient02R::init_level` 8C14E310 et une temporaire `float _t = scale.z`. Sans pragma,
  cinq formes (retours explicites, locale) restent à 2 octets. Règle de P8.326 : pas d'`@addr`.
- **Preuve** : **observé, non prouvé** (`units/TOTrapAncient02R.cpp`, forme gardée sans `@addr`).

### P8.399 Octet signé passé à un paramètre `unsigned char` : pas d'extension chez l'appelant

- **Séquence** : `mov.b @(1,r13),r0 ; mov r0,r7` sans `extu.b` (l'appelé fait `extu.b r7,r0`) ; avec une
  valeur `unsigned char`, mwshc ajoute `extu.b` chez l'appelant.
- **Source** : la donnée est `char` (ou le paramètre de l'appelant est `char` :
  `icon_line_item_init_game_entry(…, char d, char mode, …)`) et le prototype de l'appelé dit
  `unsigned char`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemMagEditor.cpp` 8C19EDC8, 8C19F454).
### P8.405 Champ u16 passé en short à un paramètre long : `mov.w` puis `exts.w`

- **Séquence** : à l'appel, `mov.w @r1,r1 ; … jsr @r0 ; exts.w r1,r6` : le champ est relu en 16 bits
  puis réétendu dans le délai, alors qu'un `mov.w @r1,r6` suffirait.
- **Source** : champ `unsigned short menu_row`, appel `create_commands(m, page, (short)m->menu_row)`
  vers un prototype `(…, long start)` ; la définition recopie `short row = start;`. Avec un
  paramètre `short`, mwshc charge directement dans `r6` sans `exts.w` (essayé).
- **Contre-épreuve** : `(long)m->menu_row`, ou le champ déclaré `short`, ne donnent pas l'`exts.w`.
- **Niveau** : `-O4`, plug-in `r3ide`. **Preuve** : **prouvé** (`units/TWindowMainMenu.cpp`
  8C18CD70, 8C18C890, 8C18C3A0 ; définition 8C18CE6C).

### P8.406 Locaux entiers : registres décroissants dans l'ordre de déclaration, chargements en ordre inverse

- **Séquence** : `mov.w @(0x6A),r10 ; mov.w @(0x68),r11` puis compteur de boucle en `r12`.
- **Source** : `long i; short index = c->f_0068; short value = c->value;` : le premier déclaré prend
  le registre le plus haut (`r12`), les suivants `r11`, `r10` ; mwshc émet les deux lectures dans
  l'ordre inverse des déclarations (`value` d'abord).
- **Contre-épreuve** : `value` déclaré avant `index` inverse les lectures ; `i` déclaré dans le `for`
  prend `r10`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowMainMenu.cpp` 8C18C3A0 ;
  même effet dans 8C18CE6C : `long i; short row = start;`).
- **Confirmé** (phase 70, lot 4) : six fonctions ne correspondent qu'avec leurs locales déclarées en
  tête dans l'ordre des registres de l'image (r14 d'abord) : `units/TWindowSubComCard.cpp` 8C1D3FE4,
  8C1D430C, 8C1D440C, 8C1D44D8, 8C1D45F8, 8C1D4B50 (fonction feuille : r7, r4, r3) et
  `units/TWindowKeyBoardSoft.cpp` 8C1DE7FC. Méthode : lire les registres conservés de l'image,
  déclarer les variables de r14 à r8 dans cet ordre, sans initialiseur.

### P8.407 Inline `frand()` contre expression directe : ordre des chargements

- **Séquence** : `mov r0,r3` (résultat de `rand`) puis lecture d'un champ (`param`) avant
  `lds r3,fpul ; float fpul,fr2`.
- **Source** : `(float)rand() / 32768.0f * (float)(param + 60) * 3.0f` écrit en ligne. Le même calcul
  par `static inline float frand()` convertit le résultat de `rand` avant de lire le champ.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjCity_Season_Board.cpp` 8C1D9A98 :
  quatre tirages écrits en ligne ; l'inline donne 183 octets d'écart).

### P8.408 `strcmp` déplié à la main : forme `while` et `goto`, pas d'inline

- **Séquence** : `bra L2 ; L1: extu.b ; tst ; bf L2 ; bra fin ; mov #0,r1 ; L2: mov.b @a ; mov.b @b ;
  extu.b ×2 ; add #1 ; cmp/eq ; bt.s L1 ; add #1 ; sub` (différence des octets).
- **Source** : `while ((c1 = *a++) == (c2 = *b++)) { if (c1 == 0) { r = 0; goto done; } }
  r = c1 - c2; done:` avec `unsigned char c1, c2`. Une fonction `inline` qui contient la boucle
  n'est pas dépliée (mwshc l'appelle) ; `for (;;)` avec deux `break` donne une autre structure.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TQuestListVM.cpp` 8C222BBC) ;
  8C0EB8FC (`units/TAdDialing.cpp`) reste à 2 octets (ordre d'un `add`).

### P8.409 Tables de positions : une variable globale par `Vec2`, pas un tableau

- **Séquence** : `mov.l =8C342E94,r0 ; mov.l =8C342E9C,r1` puis copie de deux mots depuis chacun.
- **Source** : `extern Vec2 desc_pos, desc_size;` (une variable par position). Un tableau
  `Vec2 t[5]` fait calculer `t + 8` depuis la même base (un seul littéral).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TQuestListVM.cpp` 8C222C64,
  8C2230B4). Lecture Ghidra : `TQuestListVM_ask_offer_data_8C342E94` est en fait cinq `Vec2`.

### P8.420 Méthodes appelées depuis un inline sous `inline_depth(4)` : définies après l'appelant

- **Séquence** : `item_texture_afs_update` (8C194280) teste `m_state` par une suite de `cmp/eq`
  (P7.2) et garde `jsr start` (8C193D60) et `jsr poll` (8C193DF0), alors que le même fichier exige
  `#pragma inline_depth(4)` pour ses destructeurs (trois niveaux, `close()` déplié, P4.24).
- **Source** : `switch` dans une méthode inline `update()` de la classe ; `start()` et `poll()`
  **définies après** `item_texture_afs_update`. Définies avant (ordre des adresses), elles sont
  dépliées dans le `switch` (456 octets au lieu de 116), avec ou sans `update()` inline, et même
  sans pragma pour la forme directe.
- **Lecture** : l'ordre du fichier d'origine est inconnu ; on s'écarte ici de l'ordre des adresses
  pour garder l'appel (P3.9). À relire si une autre forme explique l'image.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemLoad.cpp` 8C194280, 8C193DF0).
- **Confirmé** (phase 71, lot 2) : `TWindowCtrlMain_mark_overlapped_windows` 8C0DCBE8 garde le `jsr
  next_overlapping` quand elle est définie avant `next_overlapping` (`units/TWindowBase.cpp`, sans
  pragma ; l'impasse de la phase 70 venait de l'ordre des adresses). Ses registres demandent en
  outre une seule variable `w` pour les deux boucles.
- **Confirmé** (phase 71) : `TObjEneRe2Flower::find_curse_target` (8C05D3A4) est dépliée dans
  `state_cast_curse` (8C05DDDC) si elle est définie avant ; définie après, l'appel reste (`units/TObjEneRe2Flower.cpp`).

### P8.421 Borne de boucle copiée dans une locale : registre neuf, copie après les remises à zéro

- **Séquence** : `bra ; nop ; mov #0,r0` (taille rendue dans r0), puis `mov #0,r10 ; mov.l
  r10,@(8,r15) ; mov r0,r11` : la taille n'est copiée dans son registre qu'après `n = 0` et
  `pos = 0`.
- **Source** : `size = item_texture_decompress(buf); n = 0; pos = 0; unsigned long end = size;
  while (pos < end)`, avec `static unsigned long item_texture_decompress(void *dst) { if
  (item_texture_buffer && dst) return prs_decompress(item_texture_buffer, dst); return 0; }`.
  Le `if/else` direct place la copie dans le délai du `bra` ; le ternaire matérialise `&&`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemLoad.cpp` 8C194004 ; la copie
  `end` trouvée par `tools/permute.py` en 58 essais, simplifiée ensuite à la main).

### P8.422 Porteur local construit après le calcul : déclaration au milieu du bloc

- **Séquence** : `jsr prs_decompress ; mov r0,r14` **puis** `jsr TObject::TObject(sp, 0)`, la
  vtable 8C270D90 et les champs +0x20/+0x24 du porteur.
- **Source** : `long n = prs_decompress(buf, m_data); TRelFileHolder h(0); h.base = m_data;
  h.size = n;` (C++). Déclaré en tête du bloc, le constructeur passe avant la décompression.
  Le tout est le constructeur d'une classe `PrsFile { char *m_data; void *m_entry; }` à
  `operator new` = `syMalloc_wrap` ; `prs_file_free` (8C193C6C) est son destructeur non virtuel
  (`delete[] m_data`, drapeau `short`) : les registres du prologue ne correspondent qu'avec
  `this` (r4 gardé dans r13 après r5 ; P8.166).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemLoad.cpp` 8C193BC0, 8C193C6C).

### P8.423 Écart de registres sur les arguments d'un appel après `open()` : observé, non prouvé

- **Observation** : `TItemAfsReader::start` 8C193D60 (5 octets) : l'image charge l'adresse de
  `item_texture_buffer` dans r1, puis `m_sectors` dans r5, et lit le tampon dans le délai du
  `jsr ADXF_ReadNw32` ; mwshc prend r0 pour l'adresse et lit `m_sectors` dans le délai.
  `tools/permute.py` correspond seulement avec `#pragma opt_propagation off` +
  `opt_strength_reduction off` et `long t = m_sectors;` (ne compte pas, P8.326). Sans pragma,
  essayés : locale pour `m_sectors`, locale pour le tampon, méthode inline `read(buf)`, locale
  pour `m_index` : 5 octets chaque fois.
- **Même famille** : `TItemTextureRequest::run_task` 8C194428 (8 octets, registres permutés dans
  la copie `m_objects[i] = reader1->m_objects[i]`, global relu à chaque tour). L'ordre des
  paramètres de `request(dst, index)` a ramené l'écart de 20 à 8 octets (P8.166) ; locale de
  copie et pointeur essayés ; `permute.py` : 3 127 essais sans correspondance.
  **Levé en phase 71** : accesseur inline `object(i)` (P8.510).
- **Preuve** : **observé, non prouvé** (`units/TItemLoad.cpp`, formes gardées sans `@addr`).

### P8.424 Constante négative rendue par un littéral : constante hexadécimale non signée

- **Séquence** : `mov.l =0xFFFFFFFC,r0 ; bra fin` (et `=0xFFFFFFFE`) là où l'on attend `mov #-4,r0`.
- **Source** : `return 0xFFFFFFFC;` et `i = 0xFFFFFFFE;` dans une fonction `long` : la constante
  hexadécimale est non signée, mwshc ne la reconnaît pas comme un immédiat 8 bits. Même fonction :
  masque lu par un pointeur posé avant la boucle (`mask = &rec->flags`, d'où `add #16` explicite)
  et décréments `for (…; i--, e -= 7)` (l'indice avant le pointeur).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TChallenge.cpp` 8C2442F0).

### P8.425 Clé `shlr16 ; exts.w ; and =0xFFFF` : observé, non prouvé

- **Observation** : les valeurs masquées du mode défi (8C2438C4, 8C243900, 8C24397C, 8C244410, et
  dépliées dans 8C243AA4, 8C243FBC, 8C244134) calculent la clé par `mov rV,rK ; shlr16 rK ;
  mov.l =0xFFFF,r0 ; exts.w rK,rK ; and r0,rK`. `shlr16 + exts.w` est le décalage signé `v >> 16`
  d'un `long`, mais toutes les formes essayées donnent `extu.w` au lieu du `and` par littéral :
  `unsigned short key = v >> 16`, `(unsigned short)(v >> 16)`, `(v >> 16) & 0xFFFF`, `key &= 0xFFFF`
  en deux instructions, `(short)(…) & 0xFFFF`, fonctions inline rendant `short` ou `unsigned short`.
  `tools/permute.py` : rien sur 8C2438C4 (38 octets).
- **Suite** (phase 71) : P8.557 (inline `x & 0xFFFF` utilisé deux fois ; reste un échange de registres).
- **Preuve** : **observé, non prouvé** (`units/TChallenge.cpp`, formes sans `@addr`).

### P8.426 Retours précoces gardés séparés : observé, non prouvé

- **Observation** : `cmode_mark_retry_closed` 8C2443E4 garde `bt +2 ; rts ; nop` pour `if
  (cmode.retry_closed) return;` dans un `if`, et `cmode_check_saved_record` 8C243A78 met le
  `return 0` dans le délai d'un `bra` avant l'appel ; mwshc fusionne les sorties (21 et 36
  octets). Essayés : `if (!x) x = 1`, `== 1`, `return` dans les deux sens, variable de retour.
  `permute.py` : 4 octets au mieux pour 8C2443E4, mais par une variante qui n'écrit plus la globale
  (rejetée).
- **Même lot** : `TChallenge::create_floor_windows` 8C24346C (4 octets, le premier littéral chargé
  avant `sts.l pr`) ; `permute.py` : rien en 2 755 essais.
- **Levé** (phase 71) : 8C2443E4, 8C243A78 (P8.555) et 8C24346C (paramètre transmis, P2.25) sont
  prouvés.
- **Preuve** : **observé, non prouvé** (levé en phase 71).

### P8.427 Tableau statique de pointeurs de membres : déclaré après le premier appel

- **Séquence** : `jsr sync_records` **avant** le test de l'octet de garde (8C527F6C) et la copie
  des trois pointeurs de membres (`{0, -1, fonction}`) ; puis `__ptmf_test`, `__ptmf_scall`, et
  deux `bra` morts (`bra +2 ; nop ; bra fin ; nop`) avant l'incrément du compteur.
- **Source** : `sync_records(); static void (TChallenge::*states[3])() = { … }; void
  (TChallenge::*f)() = states[m_state]; if (f) (this->*f)(); else return; m_frame_count++;`.
  Déclaré en tête, l'initialisation du statique passe avant l'appel ; `if (f) { …; ++; }` ne donne
  pas les deux `bra`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TChallenge.cpp` 8C242F40).

### P8.428 Ancienne valeur gardée, écriture dans le délai du branchement

- **Séquence** : `mov.l @(8,r3),r0 ; cmp/eq #-1,r0 ; bt.s fin ; mov.l r1,@(8,r3)` (r1 = -1).
- **Source** : `long old = cmode.window_floor; cmode.window_floor = -1; if (old != -1) { … }`.
  Un booléen (`long changed = x != -1`) se matérialise (`subc`, P3.2) ; un `if/else` qui écrit
  dans les deux branches duplique l'écriture.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TChallenge.cpp` 8C24327C).
### P8.435 Borne double dans un `case` : `return` sur un `||`

- **Séquence** : `fcmp/gt fr15,fr2 ; bt fin ; … fcmp/gt fr0,fr15 ; bf corps ; bra fin ; nop`.
- **Source** : `if (v < min || v > max) return;` dans un `case`. Les formes `if (v >= min && v <= max)`,
  `if (v < min) break;` ou un `return` par borne donnent `bt ; bt` (12 octets de moins).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TOAttackableCol.cpp` 8C2625A4).

### P8.436 Affectation chaînée `a = b = 0` pour deux tableaux

- **Séquence** : la base du second tableau de la source est chargée dans le premier registre.
- **Source** : `slots[i].a = pairs[i].a = 0;`. Deux affectations séparées permutent r4 et r5.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TCMCharacter.cpp` 8C09B650).

### P8.437 `*p = x; p++;` plutôt que `*p++ = x`

- **Séquence** : `mov.l @r4,r3 ; add #1,r6 ; mov.l @(4,r4),r1 ; mov.l r3,@r5 ; mov.l r1,@(4,r5) ; add #8,r5`.
- **Source** : `*p = def; p++;`. `*p++ = def` garde l'ancienne valeur dans un registre de plus
  (sauvegarde de r10). Un index `t[i] = def` passe par une copie sur la pile.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TCMCharacter.cpp` 8C09B6B0, 8C09B71C).

### P8.438 Comparaison morte gardée : `(void)(expression)`

- **Séquence** : `cmp/pz r1 ; bf.s fin ; mov.l r1,@(r0,r14) ; mov.l @(r0,r14),r1 ; … cmp/gt r0,r1` puis
  l'épilogue, sans lecture de T.
- **Source** : `long n = f(); field = n; (void)(n < 0 || field > 0x44000);` (reste d'une assertion).
  Un `if` vide est supprimé.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TCMCharacter.cpp` 8C09B82C).
  Observé sans forme trouvée : `cmp/pz r4` seul en tête de 8C09BF70 (`(void)(cell >= 0)` est supprimé).

### P8.439 Deux égalités voisines : `continue` plutôt que `||`

- **Séquence** : `cmp/eq #4,r0 ; bt appel ; cmp/eq #5,r0 ; bf suite`.
- **Source** : `if (k != 4 && k != 5) continue; f(k);`. `if (k == 4 || k == 5)` est plié en
  `add #-4 ; cmp/hs` ; un `switch` ou des lectures répétées allongent le code.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TPhotonLine.cpp` 8C1689EC).

### P8.440 `switch` : `default` placé avant `case 0`

- **Séquence** : `tst r0,r0 ; bt C0 ; cmp/eq #1,r0 ; bt C1 ; (default) ; C0: … ; C1: …`.
- **Source** : `switch (s) { default: s = 0; case 0: f(); break; case 1: g(); break; }` (le
  `default` tombe dans le `case 0`). Variante : `case 0: break; default: s = 0; break; case 1: …`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TOAttackableCol.cpp` 8C262D14, 8C262F74).

### P8.441 Compteur `unsigned short` comparé en signé

- **Séquence** : `extu.w r0,r0 ; extu.w r0,r0 ; cmp/ge r3,r0`.
- **Source** : `if ((long)hit_count >= 9) break;`. Sans conversion, `cmp/hs`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : observé, non prouvé (`units/TPhotonLine.cpp` 8C168008 :
  4 octets d'écart restants, registres r11/r12 permutés ; permute.py n'a rien trouvé).

### P8.442 Pointeur de fin calculé depuis le pointeur courant

- **Séquence** : `mov.l =table,r3 ; mov r3,r4 ; … add r0,r4` (fin = début + 0x3AC0) avec `e` dans le
  premier registre.
- **Source** : `Entry *e = table; Entry *end = e + 16; for (; e < end; e++)`. `e < table + 16` ou une
  variable `end` déclarée avant permute les registres.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TCMCharacter.cpp` 8C09C790, 8C09BE28).

### P8.443 Inline dans une inline : le corps écrit directement

- **Séquence** : `jsr` vers une méthode inline (rangement d'état) au lieu de son corps.
- **Source** : une inline `save_state()` qui appelle l'inline `put_state(&p)` n'est pas dépliée au
  second niveau ; écrire le test et la copie dans `save_state()`, ou appeler `put_state` directement.
- **Niveau** : `-O4`, `r3ide` (profondeur d'inlining par défaut). **Preuve** : **prouvé**
  (`units/TOAttackableCol.cpp` 8C262F74, 8C263000).
### P8.450 `bt L ; bra M ; nop` sur un champ d'état : `switch` à un ou deux `case` et `default`

- **Séquence** : `mov.l @(48,r4),r0 ; tst r0,r0 ; bt L ; bra M ; nop` (ou `cmp/eq #3..#6` en chaîne
  puis `bra M ; nop`) : le cas testé est placé juste après, le reste au bout d'un `bra`.
- **Source** : `switch (state) { case 0: … break; default: … break; }` ; pour plusieurs valeurs,
  `case 3: case 4: case 5: case 6:`. Écrit `if (state == 0) … else …`, mwshc donne `bf` direct
  (4 octets de moins).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjCMMainMenu.cpp` 8C097914,
  8C097994, 8C0979D4, 8C097A14).

### P8.451 Sous-structure lue par une méthode inline ou un pointeur local : base non repliée

- **Séquence** : `mov.l lit(0x58C),r0 ; add r0,r1 ; add #28,r1 ; fmov @r1,fr0` (deux additions au
  lieu d'un littéral 0x5A8) ; dans une boucle, `mov r4,r14 ; add r1,r14` (base 0xC8 ou 0x370 gardée
  dans r14) puis `mov r14,r0 ; add #51,r0 ; mov.b @r0,r0` à chaque tour ; `add r10,r0 ;
  mov.w @(2,r0),r0` (base 0x1B8 gardée, champ à +2).
- **Source** : `struct Fade { …; float get_alpha() { return alpha; } } fade;` et
  `owner->fade.get_alpha()` ; `Inventory::Tail *t = &inv->tail;` avant la boucle puis
  `t->language` ; `short *b = m->materials; sum += b[1];`. L'accès direct `owner->fade.alpha`
  (ou un pointeur local vers le seul champ) est replié en un littéral.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItem.cpp` 8C075118, 8C074290,
  8C0742F8, 8C074EF8).

### P8.452 Parcours d'une liste passée en paramètre : copie locale ou paramètre lui-même

- **Séquence** : (a) le pointeur parcouru prend un registre plus haut que le compteur et la borne
  (`r12` contre `r11`, `r10`) ; (b) `mov r7,r12` en tout début de prologue, avant les autres copies.
- **Source** : (a) `SetEntry *e = list;` déclaré après les autres locales, la borne restant le
  paramètre ; (b) `for (; list; list = list->m_next) { TWindowBase *w = (TWindowBase *)list; … }`.
  Parcourir le paramètre sous son propre nom en (a), ou une copie en (b), change les registres.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TSetManager.cpp` 8C09DE38,
  `units/TWindowBase.cpp` 8C0DC874).

### P8.453 Ordre des déclarations : registres des locales et place des tableaux sur la pile

- **Constat** : l'ordre de déclaration des locales décide de leurs registres (r14 vers r8) et,
  pour les agrégats, de leur place dans la pile (le dernier déclaré est en bas, à `r15+0`).
- **Exemples** : `CreationEntry *e;` avant `CreationEntry *t = tables[area];` (8C09E1A8, trouvé
  par `tools/permute.py`) ; `long count; long here = floor == current_floor; count = 0;`
  (8C09E4EC, essai) ; `unsigned long col[4];` avant `NjsPoint2Col pc;` pour avoir `pc` en
  `r15+0` et les couleurs en `r15+16` (8C098130) ; `TObjPlayer *p` … `long slot;` déclaré avant
  `hp` et `tp` (8C075444).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TSetManager.cpp` 8C09E1A8,
  `units/TObjCMMainMenu.cpp` 8C098130, `units/TItem.cpp` 8C075444).

### P8.454 Deux `&=` sur une même globale séparés par d'autres affectations

- **Séquence** : `mov.w @r4,r3 ; … and r1,r3 ; mov.w r3,@r4 ; mov.w @r4,r1 ; … and r0,r1` avec les
  quatre remises à zéro intercalées, le second `mov.w` dans le délai du `jsr`.
- **Source** : `map_d_dat_sets = 0; map_d_dat_set_table = 0; map_d_dat_set_count = 0;
  map_sets_flags &= ~8; camera_entry_total = 0; map_sets_flags &= ~0x10;`. Les deux `&=` en tête
  donnent 18 octets d'écart.
- **Méthode** : `tools/permute.py` ne trouvait cette forme qu'avec `opt_strength_reduction off` +
  `peephole off` ; la place des instructions de la variante, recopiée sans pragma, correspond
  (P8.326).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TSetManager.cpp` 8C09D824).

### P8.455 Résultat flottant d'un appel dans une expression : passer par une locale

- **Séquence** : l'image n'a pas de `fmov fr15,@-r15` ; avec l'appel au milieu de l'expression,
  mwshc garde une valeur dans fr15 à travers le `jsr` et la sauvegarde.
- **Source** : `float c = njCos(a); r = (c + 1.0f) * 0.5f * (25.0f - fitted) + fitted;` au lieu de
  `r = (njCos(a) + 1.0f) * …`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjCMMainMenu.cpp` 8C097004).

### P8.456 Flottant : `if (a <= k) t = 0; else t = …` contre `if (a > k)`

- **Séquence** : `fcmp/gt fr1,fr3 ; bt L ; bra M ; fldi0 fr4` (le cas nul dans le délai d'un
  `bra`, le calcul en `L`).
- **Source** : `if (a <= 0.5f) t = 0.0f; else t = (a - 0.5f) * 2.0f;`. `if (a > 0.5f) … else …`
  et le ternaire donnent `bf` et le calcul d'abord.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjCMMainMenu.cpp` 8C098130).

### P8.457 Table globale d'entrées de menu portant un pointeur de membre

- **Séquence** : `mov.l @(52,r14),r0 ; mov #20,r5 ; mov.l @(40,r14),r1 ; shll2 r0 ;
  mov.l =table,r3 ; mov.l @(r0,r1),r0 ; mul.l r5,r0 ; … add r3,r0 ; jsr @(__ptmf_scall) ;
  add #8,r0`.
- **Source** : `struct CmMenuEntry { long f_00, f_04; void (TObjCMMainMenu::*action)(); };`
  (20 octets), `extern CmMenuEntry cMMainMenu_states[];` et
  `(this->*cMMainMenu_states[entries[cursor]].action)();`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjCMMainMenu.cpp` 8C097768).
  Voir aussi les tableaux statiques locaux de pointeurs de membres (8C09DAA4, 8C096AF4).

### P8.458 Identifiant comparé signé mais tenu dans une variable `unsigned long`

- **Séquence** : `mov r13,r0 ; cmp/eq #-1,r0` (test de -1 par le r0 du retour), la constante -1
  de `count - 1` et de `hi > -1` dans r1, sans partage avec le test de l'identifiant.
- **Source** : `unsigned long count = item_table_count; unsigned long id = item->item_id;` puis
  comparaisons `item_table[k]->item_id > (long)id`. Avec `long id`, mwshc partage la constante -1
  (2 à 18 octets d'écart).
- **Méthode** : trouvé par `tools/permute.py` (essai 277), puis réécrit lisiblement.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItem.cpp` 8C0746E0).

### P8.459 Méthode inline appelée depuis une fonction elle-même dépliée : reste un appel

- **Constat** : `SetEntry::rec() { return &f_04; }` est déplié dans `object_set_entry_find_and_create`
  compilée seule, mais quand cette dernière est dépliée dans `map_object_sets_spawn_group`, l'appel
  à `rec()` reste un `jsr` (profondeur d'inlining). Écrire `&e->f_04` directement.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TSetManager.cpp` 8C09E3C0).

### P8.460 Paquet de sous-commande initialisé par un constructeur inline

- **Séquence** : avant l'appel, `mov #-1 ; mov.l r0,@(4,r15)`, `mov #0 ; mov.w`, `mov #0x5A ;
  mov.b r0,@r15`, `mov #3 ; mov.b r0,@(1,r15)` (valeurs par défaut), puis les champs utiles ; pour
  6x5D, la taille est d'abord 9 puis 10.
- **Source** : `struct Sub6x5A { …; Sub6x5A() { item_id = -1; floor = 0; _pad = 0; cmd = 0x5A;
  size = 3; } };` puis `Sub6x5A s; s.player_id = id; …` ; pour 6x5D, `Sub6x5D s; s.size = 10;`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItem.cpp` 8C073C5C, 8C073EB8,
  8C074E20).
### P8.465 Constante flottante en double dans le pool : observé, non prouvé

- **Observation** : `TObjBoss1MokoHill_Belt::run_task` 8C0CCD04 a deux entrées `0x3DCCCCCD` (0.1) dans
  son pool : la première sert à la boucle d'enfoncement des segments (code d'une fonction membre
  inline de `MoundStrip`, avec -42 juste avant), la seconde au test `fabsf(d) < 0.1f`. mwshc fusionne
  les deux en une seule entrée : 39 octets d'écart, tous des décalages de `mova` et de `mov.l`.
- **Formes essayées** (phase 70, lot 4) : `0.1f`, `0.1`, `0.1L`, `(float)0.1`, `(float)0.1L` des deux
  côtés ; boucle écrite en ligne avec un drapeau (pire, 90 octets) ; test dans un second inline (pire).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé, non prouvé** (forme gardée sans `@addr` dans
  `units/TObjBoss1MokoHill_SoloM.cpp`).

### P8.466 `switch` sur un octet : énumérer les cas vides et ordonner les blocs comme l'image

- **Séquence** : `extu.b ; mov #7,r0 ; cmp/hi r0,r1 ; bt défaut ; … mova ; mov.l @(r0,r1),r0 ;
  jmp @r0`, puis les blocs des cas dans l'ordre 2, 4, 0, défaut (8C1DE7FC) ; les entrées de la table
  des cas 1, 3, 5, 6, 7 visent le bloc par défaut.
- **Source** : `switch (*cells) { case 2: … case 4: … case 0: … case 1: case 3: case 5: case 6: case 7:
  default: … }`. Sans les cas vides, mwshc émet une suite de `cmp/eq` ; les blocs suivent l'ordre
  des `case` dans la source, pas l'ordre des valeurs. De même `case 0: case 1: case 2: case 4: break;`
  devant `case 3: case 5:` (8C1E00EC).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowKeyBoardSoft.cpp` 8C1DE7FC,
  8C1E00EC).

### P8.467 Argument lu avant un appel imbriqué : une locale pour l'argument précédent

- **Séquence** : `mov.l @(r0,r3),r8` (texte de la ligne) dans le délai du `jsr` de
  `choice_on_off_label`, puis `mov r8,r5` pour l'appel externe.
- **Source** : `char *label = language_text[11][0x348 / 4]; add_line(w, label, choice_on_off_label(on), 0);`.
  Écrit directement dans l'appel, mwshc évalue l'appel imbriqué d'abord et lit le texte ensuite.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowSubComCard.cpp` 8C1D44D8, avec
  P8.406 pour les registres : `long i; long j; ConfirmMenu *w; ChoiceEntry *e; long on;` en tête).

### P8.468 Champ affecté dans deux branches : un ternaire donne une seule écriture

- **Séquence** : `bf.s autre ; … mov.l @(12,r0),r0 ; bra suite ; …` puis une seule écriture
  `mov.l r0,@(40,r13)` ; la lecture du sélecteur (`entry_param6`) précède celle du modèle.
- **Source** : `long variant = entry_param6; model = …->object; texlist = variant == 0 ? m->texlist :
  base_texlist;`. Un `if/else` à deux affectations donne deux écritures ; sans la locale, le
  sélecteur est lu après le modèle.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneLappy.cpp` 8C0518D8).

### P8.469 `bra fin ; nop` après un `if` imbriqué : observé, non prouvé

- **Observation** : `TObjEneLappy::on_death` 8C0516EC : dans la branche « déjà annoncé »
  (`lappy_flags & 2`), la dernière écriture (`motion_index = 8`) précède un `bra fin ; nop` ; mwshc
  place l'écriture dans le délai du `bra` (82 octets d'écart, décalages compris).
- **Formes essayées** : `return` après le bloc, `if/else` complet, `else if (phase != 5)` ;
  `tools/permute.py` (3 minutes, 17 octets au mieux, sans correspondance). Piste : un inline qui se
  termine par `return` suivi d'un `break` (P7.10).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé, non prouvé**.
### P8.480 Sous-tableau d'une structure globale : pointeur local déclaré dans un bloc

- **Séquence** : `mov.l lit(8C428D80),r3 ; add #12,r3 ; mov r3,r0 ; add #8,r0 ; fmov @r0,fr6 ;
  mov r3,r1 ; add #4,r1 ; … fmov @r3,fr4` (direction de la lumière en +0x0C de `area_light`).
  L'accès direct `area_light.dir[k]` donne `add #20`, `add #16`, `add #12` depuis la base.
- **Source** : `float *d = area_light.dir; f(d[0], d[1], d[2]);`. Dans un rendu qui fait d'autres
  appels, le pointeur doit être déclaré dans un bloc `{ float *d = …; f(…); }` juste autour de
  l'appel : déclaré en tête de fonction, il est gardé dans un registre conservé à travers les
  appels précédents (74 octets d'écart).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TLightCnkEasy.cpp` 8C0148AC, 8C0149E0,
  8C0148EC, 8C014B00, 8C014FE4, 8C015024). Les fonctions qui lisent la même direction avec
  `add #20/#16/#12` (8C013C58, 8C013E74) l'écrivent en accès direct.

### P8.481 `switch` contre `if`/`else` : constantes de comparaison hissées ou non

- **Séquence** : dans une boucle, `mov.l lit(4E4A434D),r1 ; cmp/eq r3,r1 ; bt ; mov.l lit(4E4A544C),r1 ;
  cmp/eq ; bt ; bra défaut` à chaque tour.
- **Source** : `switch (type) { case 'NJCM': …; break; case 'NJTL': …; break; default: … }`. Une chaîne
  `if (type == …) … else if (type == …)` hisse les deux constantes dans r8 et r12 hors de la boucle.
  L'ordre des `case` du source fixe l'ordre des blocs (P7.13) : le cas NJTL écrit avant NJCM dans
  8C03E3C4.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/loaders.cpp` 8C03E274, 8C03E3C4).

### P8.482 Écritures mortes d'une structure locale : gardées par mwshc

- **Séquence** : `mov #26,r0 ; mov.b r0,@(8,r15) ; mov #1 ; mov.b @(9,r15)`, puis `#61`, puis
  `#64 / #4` dans les mêmes octets (trois en-têtes de commande réseau successifs).
- **Source** : écritures ordinaires dans la structure locale, dans l'ordre (`c.command = 0x1A; c.size = 1;
  c.command = 0x3D; …`). mwshc n'élimine pas les écritures mortes vers la pile. L'origine est
  probablement une chaîne de constructeurs inline de commandes dérivées ; avec des constructeurs en
  source, r3ide appelle le constructeur de base au lieu de le déplier (P3.17).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TLobbyGoal.cpp` 8C2412CC).

### P8.483 Inline à deux paramètres : arguments évalués avant le corps

- **Séquence** : `mov.l @(12,r14),r4 ; mov.l @r15,r5 ; mov r4,r3 ; add r12,r3 ; mov.l @r3,r0 ; …
  mov.l r5,@(r0,r4)` : le handle `h` est chargé avant le calcul de `m->req[m->n_req++]`.
- **Source** : `static inline void add_req(TBinModel *m, void *h) { m->req[m->n_req++] = h; }` appelé
  par `add_req(q->m, h)`. L'écriture directe charge `h` en dernier.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/loaders.cpp` 8C03E3C4).

### P8.484 `return g(…)` dans une branche : résultat rendu sans copie

- **Séquence** : branche « pool » terminée par `bra fin ; mov r14,r0`, branche suivante `jsr njReadBinary`
  dont r0 va directement à l'épilogue.
- **Source** : `if (m->pool) { r = …; …; return r; } return njReadBinary(buf, pos, type);`. La forme
  `r = njReadBinary(…)` dans un `else` puis `return r` copie r0 dans r14.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/loaders.cpp` 8C03EFC8).

### P8.485 `x++;` puis `if (x == k)` : écriture puis relecture

- **Séquence** : `mov.l @(52,r10),r0 ; add #1,r0 ; mov.l r0,@(52,r10) ; mov.l @(52,r10),r0 ; cmp/eq #1,r0`.
- **Source** : `scored_frames++; if (scored_frames == 1)`. `if (++scored_frames == 1)` compare la valeur
  du registre et range dans le délai du `bt.s`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TLobbyGoal.cpp` 8C24286C).

### P8.486 Chaîne `if`/`else` terminée par `else if (k)` : test redondant gardé

- **Séquence** : `tst r0,r0 ; bf L6` en tête, puis en L6 `cmp/eq #6,r0`, `cmp/eq #2,r0`, et un dernier
  `tst r0,r0 ; bt fin` alors que la valeur ne peut plus être nulle.
- **Source** : `unsigned short k = lobby_ball_params.kind; if (k == 0) … else if (k == 6) … else if (k == 2)
  … else if (k) …`. mwshc ne supprime pas le dernier test. Un `switch` donne une chaîne de
  comparaisons en tête (P7.2) et une autre disposition.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TLobbyGoal.cpp` 8C24286C).

### P8.487 Deux sorties dans une même structure locale : haut de trame

- **Séquence** : `mov r15,r5 ; mov r15,r6 ; add #56,r6 ; jsr f ; add #48,r5` (trame de 60 octets, 4
  octets libres entre les deux sorties), puis `mov.l @(56,r15),r5` et `mov.l @(48,r15),r5`.
- **Source** : `Rot3 r; f(normal, &r.x, &r.z);` (structure de trois angles, champ `y` inutilisé).
  Deux scalaires `long ax, az;` sont placés en bas de trame, sous les structures locales, quel que
  soit l'ordre des déclarations.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TLobbyGoal.cpp` 8C241DCC).
### P8.495 Essais successifs écrits en clair, pas par un inline qui rend un booléen

- **Séquence** : trois blocs presque identiques (`njRotateY` d'un angle, `njCalcVector`,
  `entity_find_floor`) ; en cas de réussite, `bra fin` direct vers la suite commune, sans
  `mov #1,r0`.
- **Source** : les trois essais écrits l'un dans le `else` de l'autre (`if (find_floor(...) == 1) {
  ... } else { a = ...; ... }`). Un inline `long step_toward(long a)` qui rend 1 ou 0 ajoute un
  `bra ; mov #1,r0` et un test du résultat par essai (32 octets de plus).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé** (`units/TObjEnePackBase_8C0E3A94.cpp`
  8C0E404C : la forme écrite en clair a la bonne taille, 16 octets d'écart restent dans le premier
  calcul d'angle ; fonction sans `@addr`).

### P8.496 Pointeur déclaré avant l'appel qui donne l'autre : échange de r13 et r14

- **Séquence** : le joueur rendu par `get_player_by_id` va dans r13, la partie de fenêtre lue après
  un appel dans r14.
- **Source** : `WindowPart *n; HelpPlayer *p = get_player_by_id(local_slot); if (p && p->stats) {
  fill(); n = parts[10]; ... }`. Avec `WindowPart *n = parts[10];` déclaré au point d'usage, mwshc
  donne r14 au joueur et r13 à la partie (8 octets d'écart). Cas de P8.7 / P8.325.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowHelpItem.cpp` 8C1D6C68).

### P8.497 Nombre d'éléments d'une liste chaînée : garde, puis `while ((c = c->next) != 0) n++; n++;`

- **Séquence** : `tst r1,r1 ; bt.s fin ; mov #0,r3`, puis `bra test` vers `mov.l @(r0,r1),r1 ; tst ;
  bf boucle` (boucle : `add #1,r3`), et un dernier `add #1,r3` après la boucle.
- **Source** : `long n = 0; c = first; if (c) { while ((c = c->next) != 0) n++; n++; }`. La forme
  `for (c = first; c; c = c->next) n++;` n'a pas la garde ni l'incrément final.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé** (`units/TObjEnePackBase_8C0E3A94.cpp`
  8C0E404C, partie conforme d'une fonction sans `@addr`).

### P8.510 Copie depuis un tableau membre d'un objet global : accesseur inline

- **Séquence** : boucle `for (i = 0; i != 4; i++)` qui relit le global à chaque tour ; l'image met
  la base `&this->m_objects` dans r1 et la valeur lue dans r3 (`mov.l @(r0,r3),r3 ; mov.l
  r3,@(r0,r1)`) ; l'accès direct donne l'inverse (r3 pour la base, r1 pour la valeur).
- **Source** : `m_objects[i] = item_texture_afs_reader1->object(i);` avec
  `void *object(long i) { return m_objects[i]; }` dans la classe lue. L'accès direct
  `reader->m_objects[i]`, une locale ou un pointeur ne le donnent pas.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemLoad.cpp` 8C194428 ; impasse
  de P8.423 levée pour cette fonction).

### P8.511 Comparaison sur la valeur rangée : `if ((x += k) > borne)`

- **Séquence** : `fadd fr0,fr2 ; fcmp/gt fr1,fr2 ; bf.s suite ; fmov fr2,@r1` : la somme est rangée
  dans le délai et comparée sans relecture du champ.
- **Source** : `if ((pos.y += 0.33333334f) > 6.0f)` (et `(move_speed -= k) < min`). Deux
  instructions séparées (`pos.y += k; if (pos.y > 6.0f)`) relisent le champ (`fmov @r1,fr0`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss4Uro.cpp` 8C1BBEE8, 8C1BD280,
  8C1BBF30).

### P8.512 Copie locale du champ avant la comparaison à une constante reprise ensuite

- **Séquence** : `mov.l lit(0xFFFF),r1 ; mov.l @(r0,r12),r3 ; cmp/eq r1,r3`, puis la branche
  `else` range r1 (`target_player_id = 0xFFFF`) sans recharger la constante.
- **Source** : `long id = target_player_id; if (id == 0xFFFF) … else { target_player_id = 0xFFFF;
  … }`. Sans la locale (ou `0xFFFF == champ`), la constante va dans r3 et le champ dans r1
  (5 octets d'écart).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss4Uro.cpp` 8C1BC9D4 ; trouvé par
  `tools/permute.py` en 708 essais, sans pragma, simplifié à la main).

### P8.513 Constructeur : index `short` partagé par deux inlines, et affectation dans la condition

- **Séquence** : dans un constructeur où `this` est relu de la pile (P3.5) : `mov.w @r0,r6 ;
  exts.w r6,r1` puis plus loin `exts.w r6,r5` (le `short` brut gardé, étendu à chaque inline) ;
  `mov r0,r3 ; tst r3,r3 ; bt.s suite ; mov.l r3,@(r0,r1)` (résultat testé avant d'être rangé) ;
  base `&effect_pos` dans r0 et `&pos` dans r1 pour quatre copies de position.
- **Source** : `if (map_enemy_state_load(set_index, &st)) { … map_enemy_state_store(set_index,
  &st); }` avec deux inlines à paramètre `short i` (un paramètre `long` ou une locale `short idx`
  donnent d'autres registres) ; `if ((particle_ctrl = TParticleCtrl_create(&pos, 0x103)) != 0)` ;
  `Vec3f *e = &effect_pos; Vec3f *p = &pos; *e = *p; spawn_pos = *p; *e = *p; prev_pos = *p;`
  (l'ordre inverse des deux déclarations échange r0 et r1).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss4Uro.cpp` 8C1BB6A0, 770
  octets).
- **Confirmé au passage** : P7.10 (`if (a || b) return;` donne `bf suite ; bra fin ; nop` pour le
  second test), deux fois dans `darkfalz_zako_touch_attack` 8C1BC2E8 ; les tests imbriqués ou en
  `&&` donnent `bt fin` (123 octets d'écart).

### P8.514 `break` après l'appel : registres de travail gardés dans la boucle

- **Séquence** : boucle `for (i = 0; i < num_players; i++)` dont la borne (`r6`), la base
  `entity_list` (`r1`) et une constante (`r5`) restent dans des registres de travail, alors que le
  corps contient un `jsr` ; après l'appel, `bf fin` sort de la boucle dans les deux cas.
- **Source** : `if (dist(...) < 2500.0f) target_id = i; break;` : le `break` suit l'appel sans
  condition, donc aucun tour ne reprend après un `jsr`. Avec `{ target_id = i; break; }` sous le
  `if`, la boucle continue après l'appel et mwshc range ces valeurs dans r8 à r12 (187 octets
  d'écart).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneLappy.cpp` 8C050700).

### P8.515 Argument entier déclaré après les flottants : préparé en premier

- **Séquence** : avant `jsr entity_wander_around_home`, `mov.l @(8,r3),r5` (entier) d'abord, puis
  `fr6`, `fr4`, et `fmov fr6,fr5` dans le délai.
- **Source** : prototype local `entity_wander_around_home(e, float speed, float a, float b, long
  turn)` ; l'ordre `(e, long turn, float, float, float)` des autres unités prépare l'entier en
  dernier (délai). Les bancs de registres ne changent pas (r5, fr4 à fr6) ; mwshc prépare ici les
  arguments en partant du dernier déclaré (voir P8.166 : un prototype local à l'unité est
  légitime). Même effet pour `atan2f(y, x)` (x préparé d'abord) et `angle_midpoint(a, b)`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneLappy.cpp` 8C0509C4 et
  8C050D10).
### P8.525 Paire de points locaux en tableau : adresse du second élément gardée hors de la boucle

- **Séquence** : avant la boucle, `mov r15,r11 ; add #24,r11` et `mov r15,r10 ; add #8,r10` (adresses
  de `head[1]` et `tail[1]`), réutilisées comme arguments ; `head[0]` et `tail[0]` sont recalculés
  (`mov r15,r4 ; add #16,r4`). La couleur constante de la boucle n'a plus de registre.
- **Source** : `Vec2f head[2]; Vec2f tail[2];` et `f(&head[0], …); f(&head[1], …)`. Quatre `Vec2f`
  séparés (`a, b, c, d`, toutes déclarations) gardent la couleur `0x20FFFFFF` dans un registre (147
  octets au mieux en phase 70, permute.py compris).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TOAttackableCol.cpp` 8C26284C).

### P8.526 Indice multiplié rangé dans une variable : `* 3` puis `shll2`, sans pliage en `* 12`

- **Séquence** : `mov #3,r3 ; mul.l r3,r0` (ligne), `add r0,r14 ; mov r3,r0 ; mul.l r0,r14` puis
  `shll2 r14 ; add base,r14` : la constante 3 est partagée, l'échelle de 4 octets reste à part.
- **Source** : `long idx; … idx = (k + (short)(row & 1) * 3) * 3; dirs = &table[idx];`. L'expression
  écrite dans l'indice donne `mov #12 ; mul.l` (le facteur est plié). Dans la même fonction : les
  deux tableaux locaux déclarés dans l'ordre inverse (P8.167), les `case` du `switch` dans l'ordre du
  code de l'image (2, 1, 0), et les deux compteurs temporaires déclarés en tête avant les registres
  conservés (P8.406).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TOAttackableCol.cpp` 8C2629C4 ; 306
  octets d'écart en phase 70).

### P8.527 Paramètre `void *` recopié dans une locale typée après le test nul

- **Séquence** : `tst r4,r4 ; bt fin ; mov r4,r14` : le pointeur n'est copié dans son registre
  conservé qu'après le test, et prend r14 (l'objet trouvé ensuite prend r13).
- **Source** : `void f(void *data) { if (!data) return; Cmd *cmd = (Cmd *)data; … }`. Avec
  `Cmd *cmd` en paramètre, la copie précède le test et les registres s'échangent (42 octets).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé** (`units/TOAttackableCol.cpp` 8C2630E4 : la
  partie concernée est conforme ; il reste 16 octets, ordre de deux lectures dans un `case`).

### P8.528 Borne relue dans la condition : ordre des décalages invariants sortis de la boucle

- **Séquence** : `mov.l lit(0x370),r11 ; mov.l lit(0x384),r12` en tête de boucle (décalages de
  `hit_ids` et `hit_count`).
- **Source** : `for (j = 0; j < hit_count; j++) if (hit_ids[j] == id) break; if (j == hit_count)`.
  Une copie `unsigned short n = hit_count;` échange r11 et r12 (4 octets, permute.py compris).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TPhotonLine.cpp` 8C168008).

### P8.529 Paramètre `long` rangé dans un champ `short`, sous-objet lu par un pointeur local

- **Séquence** : (1) `mov r9,r4 ; jsr get_player_by_id` sans `extu.w`, alors que le champ +0x40 est
  écrit par `mov.w r9` ; (2) `mov.l lit(0x4A8),r1 ; add r1,r0 ; add #8,r0 ; tst r0,r0`.
- **Source** : (1) constructeur `TPhotonLineBlast(long owner, …)` qui utilise le paramètre (pas le
  champ) dans les appels ; avec `unsigned short`, mwshc étend avant l'appel. (2) `PlayerPhotonChain
  *c = &q->chain; PhotonChainMember *m = c->members; if (m)` : l'accès direct `q->chain.members`
  plie 0x4B0 en un littéral.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TPhotonLine.cpp` 8C1685C4 ; le
  destructeur 8C168860 correspond du premier coup).

### P8.530 Copie flottante locale : registres de la dernière comparaison

- **Séquence** : `fmov @r0,fr2 (target_y) ; … fmov @r5,fr3 (pos->y) ; fadd ; fcmp/gt fr3,fr0`.
- **Source** : `float py = pos->y; if (!(ty + th > py)) return 0; if (!(py + size->y > ty)) return 0;
  return 1;`. Sans la copie, fr2 et fr3 s'échangent (7 octets) ; un `return a < b` final ajoute un
  `movt` (18 à 23 octets).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowBase.cpp` 8C0DC924).

### P8.531 `x += e` relit `x` après le calcul de `e`

- **Séquence** : `fmov @(x),fr2 ; fsub ; fdiv ; fmov @(x),fr0 ; fadd fr0,fr3` (deux lectures).
- **Source** : `rect_x += (target_x - rect_x) / (float)frames;`. La forme `rect_x = (target_x -
  rect_x) / n + rect_x` lit le champ une fois (169 octets). Diviseur `unsigned long` : conversion
  avec `fcmp/gt` et ajout de 2^32.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowBase.cpp` 8C0DB794).

### P8.532 `return;` explicite en fin de branche : délai du `bra` laissé vide

- **Séquence** : `mov.l r3,@(52,r14) ; bra fin ; nop` (la dernière écriture n'est pas mise dans le
  délai), alors que les autres branches remplissent le délai.
- **Source** : `} else if (f & 1) { if (…) { … } return; } else { … }` dans une chaîne `if/else`. Sans
  le `return;`, mwshc place l'écriture dans le délai (fonction plus courte de 2 octets).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowBase.cpp` 8C0DB670).

### P8.533 Soustraction d'une constante négative : `fsub` gardé

- **Séquence** : `mova lit(-20.0f) ; fmov @r0,fr0 ; fsub fr0,fr1`.
- **Source** : `pos.x -= -20.0f;` (probablement une constante nommée négative). `pos.x += 20.0f`
  donne `fadd` ; `pos.x -= 20.0f` met 20.0 dans le littéral.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjCMSprCharSelBG.cpp` 8C1960AC,
  8C1961EC).

### P8.534 Chaîne au décalage `@stringBase0 + n` : chaînes des initialiseurs de données d'abord

- **Séquence** : `mov.l lit(@stringBase0),r4 ; mov.l lit(0xB9),r0 ; add r0,r4` avant l'appel.
- **Source** : les quatorze noms de textures de `static NjsTexName t[14] = {{"cs_parts0_256", …}}`,
  puis `const char *TObjCMIcon_name = "TObjCMIcon";`, puis l'appel `f("ccconsole.pvm", &list)` :
  mwshc range les chaînes dans l'ordre du source, données comprises. `// @sym 8C327CB4 @stringBase0`
  vérifie la relocation.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjCMSprCharSelBG.cpp` 8C195DB4).

### P8.535 Argument de `new` lu avant l'allocation

- **Séquence** : `mov.l @r1,r13` (parent `tl_03`) **avant** `jsr heap_alloc`, puis `mov r13,r5`
  pour le constructeur.
- **Source** : `TObject *parent = tl_03; o = new T(parent);`. `new T(tl_03)` lit la globale après
  l'allocation (un registre conservé de moins). Même fonction : compteur `long i;` déclaré avant le
  pointeur de copie (`r5`/`r6` échangés sinon).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjCMSprCharSelBG.cpp` 8C195DB4).

### P8.536 Appel à paramètres mêlés préparé à rebours : ordre `(long, float, pointeur, float)`

- **Séquence** : `fmov fr14,fr5 ; mov r15,r5 ; fmov fr13,fr4 ; mov r14,r4 (délai)`.
- **Source** : prototype `draw_sprite_unit_scale(long id, float z, Vec2f *pos, float alpha)` : la
  préparation suit l'ordre inverse des déclarations (P8.166). Avec `(id, pos, z, alpha)`, `fr4` passe
  avant `r5`. La définition (qui transmet tout sans copie) correspond avec les deux ordres.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjCMSprCharSelBG.cpp` 8C195C38).

### P8.537 Fonction à boucle non dépliée : boucles recopiées dans l'appelant

- **Séquence** : l'appelant sans `sts.l pr` contient la boucle de 9 écritures puis la boucle de 2
  (copie de `chara_making_hints_show_list`).
- **Source** : boucles écrites dans chaque `case`. La fonction `extern "C"` définie plus haut, ou un
  `static inline` à paramètre tableau qui contient une boucle, reste un `jsr` ; un `static inline`
  sans paramètre (la boucle de 9) est déplié.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjCMSprCharSelBG.cpp` 8C19647C).

### P8.538 Test de la valeur calculée, sans relecture : `if ((x -= 2) < 0)`

- **Séquence** : `add #-2,r0 ; cmp/pz r0 ; bt.s suite ; mov.l r0,@(40,r1)` (écriture dans le délai).
- **Source** : `if ((class_index -= 2) < 0) class_index += 9;`. La forme en deux instructions relit
  le champ avant le test. Même effet pour `if ((period_init += 4) > 150)` et `if (--period < 0)`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjCMSprCharSelBG.cpp` 8C1963D0,
  8C19647C, 8C197734).

### P8.539 Branche du `else` placée en premier : condition niée

- **Séquence** : `fcmp/gt fr5,fr0 (1 > a) ; bt translucide` puis le dessin opaque, puis `bra fin`.
- **Source** : `if (!(1.0f > alpha)) { opaque } else { translucide }`. L'ordre inverse met le bloc
  translucide en premier (19 octets). Variante de P8.486.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjCMSprCharSelBG.cpp` 8C195F18).
### P8.540 Indice `(long)(i + k)` : addition puis décalage à chaque tour

- **Séquence** : dans une boucle, `mov r13,r0 ; add #79,r0 ; shll2 r0 ; mov.l @(r0,r3),r12` (indice
  recalculé à chaque tour, aucun registre pour `79 * 4`).
- **Source** : `t = language_text[11][(long)(i + 79)];`. Sans le transtypage
  (`language_text[11][i + 79]`, `[79 + i]` ou `(language_text[11] + 79)[i]`), mwshc sort `0x13C`
  de la boucle dans un registre conservé de plus (r9 empilé) et décale `i` seul.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjCMMainMenu.cpp` 8C097EF0).

### P8.541 Pas de boucle placé dans l'incrément du `for` : `add #1` avant le `fadd`

- **Séquence** : fin de tour `jsr draw_text_at ; fmov fr14,fr5 ; add #1,r13 ; fadd fr15,fr14 ;
  mov #2,r0 ; cmp/gt r13,r0`.
- **Source** : `for (i = 0; i < 2; i++, y += step) { … }`. Avec `y += step;` en fin de corps, le
  `fadd` passe avant l'`add #1` (4 octets d'écart).
- **Compagnon** : l'abscisse calculée dans une locale avant l'appel (`x = (float)(608 -
  text_get_max_line_width(t)); draw_text_at(x, y, t, color);`) place la conversion avant les
  copies de `r4`/`r5` et fixe l'allocation (r14 couleur, r13 `i`, r12 texte) ; écrite dans l'appel,
  les registres changent (300 octets d'écart).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjCMMainMenu.cpp` 8C097EF0 ; même
  locale `x` dans 8C0983D0).

### P8.542 Constante flottante à un ulp près : écrire le littéral de l'image

- **Séquence** : `fdiv` par `0x3E4CCCCC` (0.19999999) ou `0x3EAE147A` (0.33999997) au lieu de
  `0x3E4CCCCD` (0.2f) ou `0x3EAE147B` (0.34f).
- **Source** : le littéral arrondi de l'image (`0.19999999f`, `0.33999997f`). La valeur vient sans
  doute de `1.0f - 0.8f` (et `1.0f - 0.66f`) calculé en simple précision, mais mwshc replie
  `(1.0f - 0.8f)` en double et rend `0x3E4CCCCD`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjCMMainMenu.cpp` 8C097BCC,
  8C0984DC).

### P8.543 Table statique locale de pointeurs de membres : garde placée à la déclaration

- **Séquence** : six appels (`chara_making_input_update`, `rand`, mises à jour des alphas), puis
  `mov.b @(garde) ; tst ; bf` et la copie des sept entrées de 12 octets depuis les constantes, puis
  l'appel `__ptmf_scall` de l'entrée de l'état.
- **Source** : `static void (TObjCMMainMenu::*states[7])() = { … };` déclaré **après** les appels
  (C++ : déclaration au milieu du bloc). En tête de fonction, la garde et la copie précèdent les
  appels (206 octets d'écart). Une table avec des entrées nulles (`0`) copie `__ptmf_null`
  (8C292AE0) ; l'appel passe alors par `__ptmf_test` puis `__ptmf_scall` (`if (d) (this->*d)();`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjCMMainMenu.cpp` 8C0975A0,
  8C097A8C).

### P8.544 `switch` d'événement : ordre des corps et table de sauts

- **Séquence** : comparaisons dans l'ordre des valeurs (`tst ; cmp/eq #3 ; cmp/eq #4 ; cmp/eq #5`)
  ou table de sauts bornée `cmp/gt #5 ; cmp/pz`, mais corps rangés 4, 3, 0, 5.
- **Source** : les `case` écrits dans l'ordre des corps de l'image (`case 4: … case 3: … case 0: …
  case 5:`). Pour obtenir la table de sauts sur 0..5, écrire aussi les cas vides (`case 1: break;
  case 2: break;`) : sans eux, mwshc teste par une suite de `cmp/eq`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneRe2Flower.cpp` 8C05D450 et
  8C05DF90 en `cmp/eq`, 8C05D48C, 8C05D5A4, 8C05E2D0 en table).

### P8.545 Structure passée par valeur ou par adresse d'une copie locale

- **Séquence A** : `add #-12,r15` juste avant l'appel, copie des trois mots, `add #12,r15` après
  (argument par valeur). **Séquence B** : `add #-12,r15` au prologue, copie vers `@r15` et
  `mov r15,r5` (adresse d'une copie locale).
- **Source** : A, prototype `f(void *e, float step, Vec3f p, long speed)` ; B, `Vec3f ofs =
  re2flower_shadow_offset; TObjEneDD_draw_ground_shadow(this, &ofs);`.
- **Ordre des paramètres** (A, P8.166) : pour `entity_follow_point` (8C045368), l'image copie
  `p` avant de préparer `this` et la vitesse ; seul l'ordre `(e, float step, Vec3f p, long speed)`
  correspond (`(e, speed, p, step)`, `(e, p, speed, step)` et `(e, speed, step, p)` : 23 octets).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEnePackBase_8C0E3A94.cpp`
  8C0E4930 pour A ; `units/TObjEneRe2Flower.cpp` 8C05EA28 pour B).

### P8.546 Chaîne littérale du pool contre `extern char[] + k` : la base gardée change de camp

- **Séquence** : `mov.l lit(@stringBase0),r4 ; add #37,r4` rechargé à chaque appel, tandis que
  l'adresse d'une globale (`&user_search_current`) reste dans r14 pour trois champs.
- **Source** : écrire la chaîne (`text_buffer_append("\n")`) avec `// @sym ADDR @stringBase0` et
  les chaînes qui la précèdent dans le pool (P1.7) ; avec `extern char s[]; … s + 37`, mwshc garde
  `s + 37` dans un registre et recharge la globale.
- **Reste** : même avec les chaînes, mwshc propage `u = &user_search_current` dans chaque accès ;
  la fonction correspond seulement sous `#pragma opt_propagation off` (P8.326). Essais sans
  pragma : pointeur, référence, paramètre d'un inline, déclaration en tête, `register`,
  affectation avant ou après `text_buffer_reset` : 149 octets.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé** (`units/TWindowSubComCard.cpp` 8C1D49F4,
  sans `@addr`).
### P8.555 Sorties gardées séparées : `switch` à un cas, ou ternaire

- **Séquence** : `tst r0,r0 ; bt +2 ; rts ; nop ; mov #1,r0 ; mov.l r0,@(44,r1) ; rts ; nop`
  (8C2443E4 : deux `rts`) ; `tst ; bf L ; bra fin ; mov #0,r0 ; L: … jsr` (8C243A78 : le retour 0 dans
  le délai du `bra`).
- **Source** : `if (actif) { switch (cmode.retry_closed) { case 0: cmode.retry_closed = 1; } }` ;
  `return !p ? 0 : f(p + k, d);`. Les formes `if (x) return; x = 1;`, `if (!x) x = 1;`, `== 1`,
  variable de retour fusionnent les sorties (P8.426). Le ternaire de 8C2443E4
  (`x ? (void)0 : (void)(x = 1)`) ne correspond qu'à `-O2`, pas à `-O4`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TChallenge.cpp` 8C2443E4, 8C243A78).

### P8.556 Retour booléen : `(f & m) ? 1 : 0`, et non `!= 0`

- **Séquence** : `mov.l @r3,r0 ; and #8,r0 ; tst r0,r0 ; subc r1,r1 ; add #1,r1 ; rts ; mov r1,r0`
  (feuille) ou `subc r14,r14 ; add #1,r14 ; mov r14,r0` (r14 sauvegardé pour ce seul résultat).
- **Source** : `return (d->flags & 8) ? 1 : 0;`. `return (d->flags & 8) != 0;` donne le même calcul
  dans r0, mais fusionne le dernier test avec les précédents (27 octets) ou fait passer un autre
  retour 0 par r14 (2 octets). Même famille que P8.284 (accesseur `? 1 : 0`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowHelpItem.cpp` 8C1D79D4,
  8C1D7E7C : les deux observations à pragma `opt_propagation` de la phase 70, P8.326, sont levées en
  source ordinaire).

### P8.557 Clé de P8.425 : `and` par littéral vient d'un inline `x & 0xFFFF` utilisé deux fois

- **Séquence** : `mov rV,rK ; shlr16 rK ; mov.l =0xFFFF,r0 ; exts.w rK,rK ; and r0,rK`, puis plus loin
  `xor rV,rK ; extu.w rK,r0` (8C2438C4 et ses formes dépliées).
- **Avancée** (phase 71) : à `-O4`, le littéral et le `exts.w` conservés n'apparaissent qu'avec une
  fonction inline `inline long lo16l(long x) { return x & 0xFFFF; }` appelée **deux fois** (la clé
  `lo16l((short)((unsigned long)v >> 16))` et le résultat `lo16l(key ^ v)`). Une seule utilisation, ou
  `& 0xFFFF` écrit en clair, donne `extu.w` (ou `exts.w ; extu.w` hors place, comme la deuxième clé
  de 8C243AA4). Dans la boucle de 8C243AA4, le littéral est sorti de la boucle (`and r8,rK` deux fois),
  ce qui confirme deux `& 0xFFFF` dans la source.
- **Écart restant** : 13 octets, r13 et r14 échangés (l'image met la valeur en r13 et la clé en r14 ;
  mwshc fait l'inverse). Essayé sans effet : ordre et types des locales, copie locale de `v`, clé
  `short` intermédiaire, paramètres d'inline dans les deux ordres, retour ternaire, `switch`,
  affectation dans l'appel, `register`, `v ^ key` contre `key ^ v`. `tools/permute.py` : 3 753 essais
  (13 octets) ; sur les formes à `-O2`, 3 893 et 3 928 essais sans gain.
- **À `-O2`** (observation) : une variable `long mask = 0xFFFF` donne aussi le `and` par littéral et,
  avec `short key` en place, la bonne attribution des registres (4 octets d'écart) ; le fichier entier
  à `-O2` casse 13 fonctions (23/36) : ce n'est pas le niveau du fichier.
- **Preuve** : **observé, non prouvé** (essais du lot 4 de la phase 71, docs/174-units-68-lot4.md).

### P8.558 `switch` : les blocs suivent l'ordre des `case` dans la source

- **Séquence** : table de sauts (0 à 8) où la case 3 vise le quatrième bloc et la case 4 le
  troisième ; ou chaîne `cmp/eq #-1 ; tst ; cmp/eq #1` dont le bloc de `-1` est émis en dernier.
- **Source** : écrire les `case` dans l'ordre des blocs de l'image, pas dans l'ordre des valeurs
  (`case 4:` avant `case 3:`, `case -1:` après `case 1:`). La table de sauts et l'ordre des tests ne
  changent pas.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneDarkGunner.cpp` 8C07AF64,
  8C07B0D8, 8C07AD00, 8C07B200, 8C07A774).
### P8.570 Une boucle, un compteur : `for (long i = 0; …)` et `0x100 + id++` dans l'affectation

- **Séquence** : deux ou quatre boucles successives après des `memset` ; l'image met chaque compteur
  dans un registre de travail (r4, r5) et la valeur `id + 0x100` dans r7 ou r13 ; un seul `long i`
  partagé donne r13 au compteur de la dernière boucle et décale toutes les temporaires.
- **Source** : `for (long i = 0; i < N; i++) tab[i].id = 0x100 + id++;` pour chaque boucle (compteur
  déclaré dans le `for`, post-incrément dans l'expression). `id + 0x100; id++;` en deux instructions
  ou `i++, id++` dans le `for` laissent 8 à 36 octets d'écart.
- **Essais** : seize combinaisons (compteur commun ou propre à chaque boucle) par fonction ; seules
  celles où les deux dernières boucles ont un compteur propre correspondent.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TSetManager.cpp` 8C09D460, 8C09D620,
  8C09D790).

### P8.571 Somme des étages précédents écrite dans la fonction : bornes signées, `k` avant `sum`

- **Séquence** : `mov #17,r0 ; cmp/gt r0,r9 ; … cmp/gt r3,r9` puis la liste dans r10 et l'étage dans
  r9 ; l'inline commun `floor_object_sets(long floor)` donne les deux registres échangés.
- **Source** : `if ((long)floor > 17) e = 0; else { long k; long sum = 0; for (k = 0; k < (long)floor;
  k++) sum += counts[k]; e = sets + sum; }` dans la fonction, `e` déclaré avant `floor`. Sans les
  conversions, `cmp/hi` ; avec `sum` déclaré avant `k`, r3/r4 échangés.
- **Contre-épreuve** : modifier l'inline commun de la même façon casse trois fonctions prouvées
  (8C09E02C, 8C09E3C0, 8C09DD58). Le fichier d'origine avait donc deux écritures du calcul.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TSetManager.cpp` 8C09DD58, 8C09DEB4).

### P8.572 Feuilles flottantes finales : `a <= b` plutôt que `!(a > b)`

- **Séquence** : `fcmp/gt frA,frB ; bt L ; rts ; mov #6,r0 ; L: mov #7,r0 ; rts`.
- **Source** : `if (a <= b) return 6; return 7;`. Avec `!(a > b)`, `if/else`, ternaire, variable ou
  bloc `{}`, mwshc inverse les deux feuilles (`bf`, 7 d'abord). Une comparaison suivie d'autre code
  (`if (!(x > y)) return 0; …`) garde l'ordre écrit : seule la paire finale est touchée. `>=` avec
  opérandes inversés garde une feuille sur deux.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TCMCharacter.cpp` 8C09BEE4, trois
  paires).

### P8.573 Deux sorties « trouvé » vers un bloc commun : `goto found`

- **Séquence** : après chaque recherche, `tst r0,r0 ; bt L` vers un seul bloc (copie de 80 octets puis
  `mov #1,r0`) en fin de fonction, et `bra fin ; mov #0,r0` pour l'échec.
- **Source** : `if (i != cur) { v.part[k] = i; if (!has(&v)) goto found; }` deux fois, `return 0;`,
  puis `found: *vis = v; return 1;`. Deux blocs « copie + `return 1` » ne sont pas fusionnés ; `if (i
  == cur) return 0;` donne un `bf ; bra ; mov #0` en ligne au lieu du saut commun.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TCMCharacter.cpp` 8C09C93C).

### P8.574 Constructeur, destructeur et état définis avant leurs appelées

- **Séquence** : `jsr` vers `load_model_async`, `free_buffer`, `cm_character_parts_reset`,
  `cm_character_bind_part_models` ; définies plus haut dans le fichier, mwshc les déplie (trame de 24
  octets, code deux fois plus long).
- **Source** : constructeur, destructeur et `setup_model_parts` placés avant les fonctions qu'ils
  appellent (ordre des adresses : 8C09B230 < 8C09B82C ; mais 8C09B924 > 8C09B4FC, d'où un écart à
  l'ordre des adresses). Même règle pour `TCameraCtrl::apply_requested_mode` (8C0A1B74), défini avant
  `camera_activate_mode` (8C0A1D28) qu'il appelle par `jsr` alors que `camera_set_mode`, défini après,
  le déplie.
- **Lecture** : confirme P8.420 dans les deux sens.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TCMCharacter.cpp` 8C09B230, 8C09B410,
  8C09B924 ; `units/TCameraCtrl.cpp` 8C0A1B74).

### P8.575 Inline à deux niveaux : `#pragma inline_depth(4)` de fichier

- **Séquence** : `camera_restore_player_mode` (8C0A2508) déplie `camera_set_target_player`, qui
  déplie lui-même deux fois l'inline de classe `attach` (`target = p ; if (p) target_id = p->id ;
  set_target(p)`). Sans pragma, le second niveau reste un `jsr` (80 octets d'écart) ; tout écrire à
  plat dans `camera_set_target_player` le rend trop gros pour être déplié.
- **Source** : `#pragma inline_depth(4)` en tête du fichier (comme `TItemLoad`, P3.9) ; les 30 autres
  fonctions du fichier restent identiques.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TCameraCtrl.cpp` 8C0A2508).

### P8.576 Champ `unsigned short` mis à 0xFFFF : littéral long

- **Séquence** : `mov.l lit(0x0000FFFF),r1 ; … mov.w r1,@(r0,r14)`.
- **Source** : `unsigned short target_id; target_id = 0xFFFF;`. Un `short` mis à -1 donne `mov #-1`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TCameraCtrl.cpp` 8C0A0DF8).
### P8.585 Résultat d'appel rangé dans un membre : passer par une locale

- **Séquence** : `jsr _l_mods ; nop ; mov r0,r1 ; mov.l lit(0x36C),r0 ; mov.l r1,@(r0,r10)` : le
  déplacement du membre est chargé **après** l'appel.
- **Source** : `long f = get_internet_time_frames() % 0xA20; sync_frame = f;`. Écrit
  `sync_frame = get_internet_time_frames() % 0xA20;`, mwshc calcule l'adresse du membre avant
  l'appel et garde 0x36C dans r12 (4 octets).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TLobbyGoal.cpp` 8C241354, impasse de
  la phase 70 levée).

### P8.586 Deux masques `& 0xFFFF` de suite sur des `long` : `and` littéral, puis `extu.w`

- **Séquence** : `mov.l lit(0xFFFF),r3 ; … and r3,r1 ; mov.l r1,@r4` pour le premier champ, puis
  `extu.w r1,r1` pour le second.
- **Source** : `yaw &= 0xFFFF; rot_y &= 0xFFFF;` avec `yaw` déclaré `long` (signé). Avec
  `unsigned long yaw`, ou un seul masque, mwshc émet `extu.w` partout ; `%= 0x10000`, `= (unsigned
  short)` et `= x & 0xFFFF` ne donnent pas non plus le littéral.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TLobbyGoal.cpp` 8C24154C ; essai isolé
  `s->a &= 0xFFFF; s->e &= 0xFFFF;` : `and` puis `extu.w`).

### P8.587 Test de l'adresse d'un tableau `extern` : gardé seulement avec un transtypage

- **Séquence** : `mov.l lit(&tableau),r0 ; tst r0,r0 ; bf suite ; bra fin`.
- **Source** : `if ((void *)lobby_toy_texlists && lobby_toys_model)`. Sans transtypage
  (`if (lobby_toy_texlists && …)`), mwshc replie le test (12 octets de moins). `(long)tab` et
  `&tab[0] != 0` donnent aussi l'octet près ; le tableau incomplet `tab[]` ne suffit pas.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TLobbyGoal.cpp` 8C24154C).

### P8.588 Place des retours précoces : `else return 0;` et `if (p) {…} return r;`

- **Séquence** : le test saute (`bt`) vers un bloc `bra fin ; mov #0,r0` placé **après** le corps, ou
  vers un `mov #0,r0` partagé juste avant l'épilogue.
- **Source** : `if (speed != 0.0f) { … } else { return 0; }` puis `if (t) { …; return 1; } return 0;`
  (8C241A2C) ; `long bad = 0; if (d) { … } return bad;` (8C074358). La garde `if (!x) return 0;` en
  tête donne `bf ; bra fin ; mov #0,r0` (délai) et décale tout le code.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TLobbyGoal.cpp` 8C241A2C,
  `units/TItem.cpp` 8C074358).

### P8.589 Drapeau global relu après une copie de matériau : deux opérations séparées

- **Séquence** : `mov.l @r14,r0 ; mov.l r0,@saved` (sauvegarde), copie de 16 octets, puis
  `mov.l @r14,r0 ; and r3,r0 ; or #16,r0 ; mov.l r0,@r14` (relecture).
- **Source** : `saved = _nj_control_3d_flag_; saved_mat = mat; _nj_control_3d_flag_ &= ~0x20;
  _nj_control_3d_flag_ |= 0x10;`. La forme en une expression `(f & ~0x20) | 0x10` réutilise la valeur
  lue avant la copie (54 octets). Restauration (8C074FF4) : `_nj_control_3d_flag_ = saved;` **avant**
  `weapon_draw_flags &= ~1;`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItem.cpp` 8C074F8C, 8C074FF4,
  quasi-correspondances de la phase 70 levées).

### P8.590 Ordre des opérandes d'une comparaison : le premier écrit est chargé le premier

- **Séquence** : `mov.w @(hp),r1 ; exts.w ; mov.l @(seuil),r0 ; cmp/ge r1,r0` ; `mov.b @(pmt),r1 ;
  extu.b … ; cmp/gt r1,r0` après l'appel ; `cmp/eq r0,r7` (paramètre à gauche).
- **Source** : `if (e->hp <= e->hp_threshold)` (et non `threshold >= hp`, 8C1091F8) ;
  `if (pmt->dfp_range < item_armor_get_dfp_bonus(d))` (8C074358) ; `if (a == e->target_a && …)`
  (8C0DA190).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneGyaranzo.cpp` 8C1091F8,
  `units/TItem.cpp` 8C074358, `units/TLockOnCursor.cpp` 8C0DA190).

### P8.591 Pointeur de base vers une sous-partie : `@(r0,rBase)` au lieu de `@(k,r0)`

- **Séquence** : `add #7,r12` avant la boucle, puis `mov r4,r0 ; shll r0 ; mov.b @(r0,r12),r0` ;
  ailleurs `mov r4,r5 ; add #68,r5 ; mov.l @r5,r7 ; … add #4,r5` (compteur puis tableau).
- **Source** : `signed char *attr = (signed char *)&d->data1[7]; … attr[i * 2]` (8C074358) ;
  `LockOnCandList *l = &e->list; quicksort(e, l->c, 0, l->count - 1);` avec
  `struct LockOnCandList { long count; LockOnCand c[11]; }` (8C0D9894).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItem.cpp` 8C074358,
  `units/TLockOnCursor.cpp` 8C0D9894).

### P8.592 États `switch (pending)` : la place du `case -1` dans la source fixe son bloc

- **Séquence** : `cmp/eq #-1,r0 ; bt X` en tête ; X est soit la fin (`case -1: break;` écrit en
  premier), soit un bloc placé **après** les autres cas (`case -1:` écrit en dernier).
- **Source** : `switch (e->pending_phase) { case 0: …; e->pending_phase = 1; /* suite */ case 1: …;
  break; case -1: …; break; }` ; la chute de `case 0` dans `case 1` est fidèle (pas de `break`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneGyaranzo.cpp` 8C109B68,
  8C1099F4, 8C109D10, 8C10A944, 8C10AA68, 8C1095F4).

### P8.593 Indice lu dans une table de `short` : variable `long` déclarée en tête

- **Séquence** : `mov.w @(r0,r1),r0 ; exts.w r0,r11` puis `shll2 r11` : l'indice prend le registre
  suivant le compteur, la constante 0x42C le suivant.
- **Source** : `long end; long i; long node;` en tête, `node = gyaranzo_missile_slots[i];`. Avec
  `short node` (dans la boucle ou en tête), r11 et r12 sont échangés.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneGyaranzo.cpp` 8C10A168).

### P8.594 Affectation chaînée `a = b = 0` : `b` est écrit d'abord (P8.47 confirmé)

- **Séquence** : `mov #0,r3 ; mov #96,r0 ; mov.l r3,@(r0,r11) ; … mov #104,r0 ; mov.l r3,@(r0,r11)`.
- **Source** : `o->angle_z = o->angle_x = 0;` (+0x60 puis +0x68) ; `s->id = s->kind = 0;` (+2 puis
  +0) ; `vel.x = vel.z = 0.0f` (+0x320 puis +0x318). Deux affectations séparées chargent `#96` avant
  `#0` (2 octets).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItem.cpp` 8C073A6C,
  `units/TLockOnCursor.cpp` 8C0D91DC, `units/TObjEneGyaranzo.cpp` 8C1099F4).

### P8.595 Copie inline `if (out)` gardée : passer `(unsigned char *)&d` (observé, non prouvé)

- **Séquence** : `mov r15,r0 ; tst r0,r0 ; bt` en tête de `item_set_code_byte1` (8C075220) :
  l'inline `item_get_code_check_bytes` garde son test de pointeur nul sur une locale.
- **Source** : `item_get_code_check_bytes(o, (unsigned char *)&d);` garde le test (5 octets d'écart :
  mwshc copie r15 dans r6 et écrit par r6, l'image écrit par r15). `d.data1` replie le test (163
  octets). `permute.py` (3 000 essais) : 5 octets au mieux.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé, non prouvé** (`units/TItem.cpp` 8C075220).

### P8.596 Destructeur qui teste `this + 0x28` sans branchement (observé, non prouvé)

- **Séquence** : `mov r14,r0 ; add #40,r0 ; mov.l r1,@(24,r14) ; tst r0,r0` puis `jsr ~TObject` :
  le résultat du test n'est pas utilisé (`TLockOnCursor` 8C0D91E8).
- **Essais** : membre à destructeur inline vide à +0x28 ; seconde base à +0x28 (avec une base
  intermédiaire polymorphe : vtable de plus ; non polymorphe : pas de test). Aucun ne donne le test.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé, non prouvé**.

### P8.600 Structure passée par valeur à un inline : la copie se mêle aux arguments

- **Séquence** : `mov r12,r0 ; add #72,r0 ; mov.l @r1,r6 ; mov r15,r5 ; mov.l @(4,r1),r3 ; fmov @r0,fr5 ;
  mov.l lit(f),r1 ; mova ; fmul fr5,fr5 ; mov.l r6,@r5 ; mov.l r3,@(4,r5) ; jsr` : les deux mots de
  `cm_menu_icon_pos` sont lus tôt et rangés sur la pile après le calcul de l'alpha.
- **Source** : `static inline void draw_icon(long id, Vec2f pos, float a) { draw_sprite_unit_scale(id,
  -1.6f, &pos, a); }` puis `draw_icon(15, cm_menu_icon_pos, fade * fade);`. `Vec2f icon =
  cm_menu_icon_pos;` (ou la copie champ par champ) range la copie avant de lire l'alpha (DIFF).
- **Limite** : dans `TObjCMProportion::render` (8C09A294) ni l'inline ni la copie directe ne donnent
  l'ordre de l'image (le reste de la fonction diffère aussi, P8.607).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjCMAssignMenu.cpp` 8C098BF8,
  8C099F20).

### P8.601 Chaîne d'une variable sans lecteur : elle fixe l'ordre du pool

- **Séquence** : `mov.l lit(@stringBase0),r4 ; add #127,r4` pour `"RaderMapFrame.pvm"` dans
  `TRaderMapCore_load_assets` (8C101328), alors que la fonction utilise d'abord `"r.rel"` (+0x9E),
  `"r"` et `".."`. Le pool de l'image : noms des modèles, `"obj_f_enemy.bml"`, `"RaderMapFrame.pvm"`,
  `"TRaderPlayer"`, `"r.rel"`, `"r"`, `".."`, `"TRaderMapCore"`.
- **Source** : les données de l'unité dans l'ordre de l'image, avec une variable
  `const char *rader_map_frame_pvm_name = "RaderMapFrame.pvm";` entre le descripteur BML et
  `TRaderPlayer_name`. Une chaîne écrite seulement dans la fonction prend sa place au premier usage,
  y compris dans un inline défini plus haut (DIFF de 105 octets).
- **Lecture** : aucune donnée de l'image ne pointe vers cette chaîne. La variable n'avait sans doute
  aucun lecteur et l'éditeur de liens l'a écartée ; l'hypothèse n'est pas vérifiable dans l'image.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** pour le code (`units/TRaderMapCore.cpp`
  8C101328) ; la variable elle-même est une hypothèse.

### P8.602 `if (p) { if (f(p)) return; } else return;` : deux `bra fin ; nop`

- **Séquence** : `jsr get_player_by_id ; … tst r0,r0 ; bt fin ; jsr TObjPlayer_is_hidden ; tst r0,r0 ;
  bt L ; bra fin ; nop ; bra fin ; nop ; L:` (le second `bra` est mort).
- **Source** : `p = get_player_by_id(local_slot); if (p) { if (TObjPlayer_is_hidden(p)) return; }
  else { return; } …`. `if (!p) return; if (hidden(p)) return;`, `if (!p || hidden(p))`,
  `if (p && !hidden(p)) {…}`, un `switch` ou un inline booléen donnent `bf fin` sans les `bra`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TRaderMapCore.cpp` 8C10195C,
  8C101A24).

### P8.603 Locale initialisée déclarée tard : elle prend sa place de pile à ce point

- **Séquence** : `rader_map_draw_corner_map` (8C101B44) range le rectangle de découpe en +48, la
  lumière (copie du gabarit `{0, -1, 0}`) en +36, la couleur en +20 et l'écran copié en +0 ; la copie
  de la lumière se fait juste avant `njCnkSetEasyLight`.
- **Source** : `float clip[4] = {…};` en tête, puis `float light[3] = {0.0f, -1.0f, 0.0f};` juste
  avant l'appel, `NjsArgb col = rader_map_part_color;` juste avant la boucle, `NjsScreen scr = *s;`
  dans le `if`. Les déclarations en tête (P8.30) rangent la lumière en +0 ; une lumière tardive seule
  avec les autres en tête la place aussi en +0.
- **Règle** : une locale déclarée dans le corps se range après celles déclarées avant elle dans le
  texte ; l'ordre d'apparition, pas la portée, fixe l'adresse.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TRaderMapCore.cpp` 8C101B44,
  8C101E54).

### P8.604 Inline à deux retours `1 / -1` : le cas vrai écrit d'abord

- **Séquence** : `mov.l @r0,r4 ; tst r4,r4 ; bt L ; jsr njSetTexture ; nop ; bra J ; mov #1,r0 ;
  L: mov #-1,r0 ; J: tst r0,r0 ; bf suite ; bra fin ; nop`.
- **Source** : `static inline long rader_map_set_frame_texture() { if (frame_texlist) {
  njSetTexture(frame_texlist); return 1; } return -1; }` et `if (!rader_map_set_frame_texture())
  return;` (ou `if (…) { … }`). `if (!t) return -1;` en tête inverse les blocs.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TRaderMapCore.cpp` 8C102614,
  8C102810).

### P8.605 Intervalle de deux valeurs : `!((unsigned long)(a - 13) <= 1)`

- **Séquence** : `jsr get_current_map_area ; … add #-13,r0 ; mov #1,r1 ; cmp/hs r0,r1 ; bt fin`.
- **Source** : `if (!((unsigned long)(get_current_map_area() - 13) <= 1)) { … }` (P7.28). `> 1` donne
  `cmp/hi r1,r0 ; bf` ; `a != 13 && a != 14` donne deux `cmp/eq` ; `1 < (unsigned long)(…)` donne
  encore un écart de 3 octets.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TRaderMapCore.cpp` 8C1032B4, 8C103308).

### P8.606 Deux écritures de globales de suite : l'ordre du source est inversé

- **Séquence** : `mov.l lit(cm_camera_state),r4 ; mov #0,r0 ; mov.l lit(cm_character_rot_y),r1 ;
  mov #1,r3 ; mov.l r0,@r1 ; mov.l r3,@r4` (rot_y d'abord).
- **Source** : `cm_camera_state = 1; cm_character_rot_y = 0;`. L'ordre de l'image dans le source
  (`rot_y = 0;` puis `camera_state = 1;`) échange les littéraux et les valeurs (10 octets).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjCMAssignMenu.cpp` 8C098854).

### P8.607 Quasi-correspondances de la phase 72 (observé, non prouvé)

- `TObjCMAutoMkData::run_task` (8C099AE4, 117 octets, `case 3` : fondu des couleurs et des
  proportions) : `tools/permute.py` trouve une correspondance en 159 essais, mais avec
  `#pragma opt_common_subs off` et `#pragma scheduling off` autour de la fonction ; sans les pragmas,
  la même variante garde l'écart (P8.326 : pas de forme ordinaire connue).
- `TObjCMProportion::render` (8C09A294, 66 octets) : registres des deux blocs de sommets et copie de
  l'icône ; `permute.py` : 75 octets au mieux en 3 002 essais.
- `rader_map_draw_cnk_model` (8C101214, 12 octets) : ordre des trois lectures du début
  (`nj_texture_buffer`, `vlist[1] >> 16`, `plist`) ; `permute.py` : 11 octets en 3 000 essais.
- Constructeur de `TRaderMapCore` (8C1014F4, 24 octets) : ordre des lectures des trois modèles de
  `TBinModel` (après la seconde boucle écrite avec son propre indice `j`, qui gagne 22 octets) ;
  `permute.py` : 4 octets au mieux, avec `#pragma opt_propagation off` et une locale
  `BinModelEntry *e` ; sans le pragma, la locale ne change rien.
### P8.620 Accesseur inline borné du porteur : le pointeur est chargé avant le test

- **Séquence** : dans une boucle `for (i = 0; i != 3; i++)`, `mov r13,r0 ; cmp/gt r7,r5 ; bf.s ;
  mov.l @(r0,r14),r6` : le porteur (+0x13C) est lu avant le test `i < 3`, puis la paire est copiée.
- **Source** : méthode inline de la classe du porteur, `void set_extra(long i, WeaponExtra *e) { if
  (i < 3) weapon_extra[i] = *e; }`, appelée par `owner->set_extra(i, &extra[i])`. Pour la remise à zéro :
  `WeaponExtra *extra_at(long i) { return (i < 3) ? &weapon_extra[i] : 0; }` puis `d->a = 0 ; d->b = 0`.
  Écrit en ligne (`if (i < 3) owner->weapon_extra[i] = extra[i]`), le porteur est lu après le test.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemWeapon.cpp` 8C075E24, 8C075EEC).

### P8.621 Octet rendu par un slot, rangé dans un `u16` : locale `long` et `& 0xFF`

- **Séquence** : `jsr @r0 ; nop ; extu.b r0,r3` puis lecture du porteur et `mov.w r3,@(r0,r1)`.
- **Source** : slot déclaré `long weapon_kind_v()` ; `long k = weapon_kind_v() & 0xFF; owner->f = k;`.
  Sans locale, ou avec un slot `unsigned char`, l'extension vient après la lecture du porteur (`mov
  r0,r1 ; … extu.b r1,r1`, deux octets de plus) ; `(unsigned char)` sur l'appel ne suffit pas.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemWeapon.cpp` 8C075CC4).

### P8.622 Conversion couleur → ARGB dépliée depuis une fonction définie avant

- **Séquence** : retour de structure (adresse poussée sur la pile), copie de 16 octets, quatre
  conversions `float → unsigned` (`fcmp/gt 2^31 ; fadd -2^32 ; ftrc`) puis `& 0x8FFFFFFF`.
- **Source** : `unsigned long color = photon_argb() & 0x8FFFFFFF;` où `photon_argb()` (8C0770D8) est
  définie plus haut dans le fichier : mwshc la déplie (P8.574). Les mêmes conversions écrites en ligne
  donnent la même suite, mais avec le temporaire et la copie à des places de pile inversées.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemWeapon.cpp` 8C077194).

### P8.623 Retour de structure modifiée sur place

- **Séquence** : deux copies de couleur sur la pile (+32 et +16), puis les quatre résultats
  `(b - a) * t + a` rangés à +32, sur la première copie.
- **Source** : `Color4 c = pc->from; Color4 to = pc->to; c.a = (to.a - c.a) * t + c.a; … return c;`.
  Une troisième locale `c` pour les résultats prend une autre place de pile.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemWeapon.cpp` 8C076028).

### P8.624 `switch` à table de sauts : l'ordre des `case` fixe l'ordre des blocs

- **Séquence** : `mova ; mov.l @(r0,r1),r0 ; jmp @r0` puis blocs `jsr ; bra fin` dans l'ordre 0, 1,
  2, 9, 4, 5, 7, 8 (`TObjEneDubchik_dispatch_phase` 8C0CE6AC).
- **Source** : les `case` écrits dans cet ordre. Dans l'ordre croissant, la table est la même mais
  les blocs suivent les valeurs.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneDubchik.cpp` 8C0CE6AC).

### P8.625 Masque de drapeau en locale : ordre des registres du test et du `|=`

- **Séquence** : `mov.l @(r0,r14),r3 ; mov.l lit,r4 ; mov r3,r1 ; and r4,r1 ; tst r1,r1 ; bf ; or
  r4,r3` (masque dans le registre le plus haut).
- **Source** : `unsigned long m = 0x4000000; if (!(e->custom_flags & m)) { e->custom_flags |= m; … }`.
  Le littéral écrit deux fois inverse r3 et r4 (11 octets d'écart). Ne lève pas l'écart de
  `TObjEnePackBase::update_near_target_flag` (8C0E5360, docs/174 lot 3).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneDubchik.cpp` 8C0D047C).

### P8.626 `delete` d'un membre à destructeur virtuel : pas de test explicite

- **Séquence** : `mov.l @(r0,r13),r4 ; tst r4,r4 ; bt ; mov.l @(24,r4),r0 ; mov.l @(8,r0),r0 ; jsr ;
  mov #1,r5` : un seul test.
- **Source** : `delete attack_trace;`. Avec `if (attack_trace) delete attack_trace;`, mwshc garde
  les deux tests.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneDubchik.cpp` 8C0CE01C).

### P8.627 Littéraux de base distincts : deux tableaux globaux de deux pointeurs

- **Séquence** : `mov.l lit(8C48072C),r0 ; mov.l @r0,r4` puis `mov.l lit(8C48072C),r0 ; mov.l
  @(4,r0),r4` et de même pour 8C480734 : deux bases, des décalages de 4.
- **Source** : deux tableaux `MotionPointTable *a[2]` (8C48072C) et `b[2]` (8C480734). Un seul
  tableau de cinq pointeurs depuis 8C480728 donne une seule base et des décalages 4 à 16.
- **Lecture** : la symbolisation `u32[5]` de globals.csv regroupe trois objets.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneDubchik.cpp` 8C0CE41C).

### P8.628 Booléen `1` puis `0` sous condition : pas de `movt`

- **Séquence** : `and r1,r3 ; tst r3,r3 ; bt.s L ; mov #1,r5 ; mov #0,r5 ; L:`.
- **Source** : `long known = 1; if (sp & 0x80) known = 0;`. `(sp & 0x80) == 0`, `!(…)` et `? 0 : 1`
  donnent `movt` ou `subc`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **essai** (`units/TItemWeapon.cpp` 8C075F48 : le premier
  écart recule de +0x0A à +0x17 ; la fonction reste à 11 octets pour sa boucle, docs/175 lot 2).

### P8.629 Décalages d'adresse non fusionnés : passage par `char *` (observé)

- **Séquence** : `mov.l @(32,r11),r4 ; add r14,r4 ; add #16,r4 ; jsr ; add #12,r4` : `+16` et `+12`
  restent séparés.
- **Source** : `&((TrailVertex *)((char *)vertices + i * 32 + 16))->color`. `&vertices[i * 2 + 1].color`
  ou `&(&vertices[i * 2])[1].color` fusionnent en `add #28`.
- **Lecture** : l'original passait sans doute par un autre type de sommet ; forme retenue faute de
  mieux.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemWeapon.cpp` 8C077AD4) ; idiome
  d'origine non établi.
### P8.640 Fonction appelée et dépliée dans le même fichier : aide `static inline` et enveloppe

- **Séquence** : `get_technique_level` (8C252C54) est appelée par `jsr` depuis `tech_levels_cap`
  (8C252BCC, plus haut), mais son corps est déplié tel quel dans `tech_levels_add_clamped`
  (8C252C9C, plus bas). Même cas : `cmode_get_record_time` dans `challenge_total_time`,
  `cmode_decode_player_title` dans `cmode_get_title_string`, `cmode_get_title_color_argb` dans
  `cmode_get_title_color`, `cmode_get_retry_state` dans `cmode_get_retry_menu_choice`.
- **Source** : le corps dans une aide `static inline` ; la fonction exportée n'est qu'une enveloppe
  (`return tech_level_of(s, tech);`) ; l'appelant qui déplie appelle l'aide. Sans pragma, mwshc ne
  déplie pas de lui-même une fonction ordinaire définie plus haut (la fonction définie avant
  l'appelant reste un `jsr` : 104 octets au lieu de 160).
- **Lecture** : à rapprocher de P8.420 (dépliage sous `inline_depth`) ; ici aucun pragma.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjTombstone.cpp` 8C252C54,
  8C252C9C, 8C253094, 8C253120, 8C25326C, 8C2532D0, 8C253970).

### P8.641 `x - k == 0` : `add #-k ; tst` au lieu de `cmp/eq #k`

- **Séquence** : `mov.l @(r0,r13),r0 ; ftrc ; add #-6,r0 ; tst r0,r0 ; bf.s` dans
  `TBoss4Type2::enter_beam` (8C1B291C).
- **Source** : `if (action_id - 6 == 0) a += 0x4000; else a -= 0x4000;`. `action_id == 6`, un
  `switch` (un cas et `default`, ou deux cas) et un ternaire donnent `cmp/eq #6` (194 à 222 octets).
- **Lecture** : même famille que P5.22 (`c - 'A' == 1`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss4Type2.cpp` 8C1B291C).

### P8.642 Aide inline : un champ lu dans l'aide contre un paramètre évalué à l'appel

- **Séquence** : `TBoss4Type2` emballe ses actions pour `send_dark_falz_actions` (8C1AE640) :
  `tst r4,r4` sur `dark_falz`, puis `extu.w ; extu.w ; and #15 ; shll16 ; shll2 ; shll2` sur
  `drain_target_id` lu **après** le test. Avec un paramètre `unsigned short target`, mwshc lit le
  champ **avant** l'appel du hasard (arguments évalués de droite à gauche) et le garde dans r14.
- **Source** : aide `inline void send_action(long action, long to)` qui lit `drain_target_id`
  elle-même ; variante `send_action(long action)` quand l'angle de départ et d'arrivée est le même
  (un seul `(facing_angle >> 12 & 15)` calculé après le test) ; variante à paramètre
  `unsigned short target` quand la cible est une locale (`choose_attack`, cas 13 : un seul `extu.w`).
  L'argument `to` est écrit `facing_angle + ((long)(r * 49152.0f) + 0x2000)` (l'addition de 0x2000
  avant celle de l'angle).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss4Type2.cpp` 8C1B1F40, 8C1B2018,
  8C1B21FC, 8C1B2424, 8C1B24F0, 8C1B3340).

### P8.643 Affectation dans la condition : `if ((m = e) == k)`, test du registre écrit

- **Séquence** : `mov.w r1,@(r0,r13) ; extu.w r1,r0 ; cmp/eq #15,r0` dans
  `TBoss4Type2::recv_actions_6x19` (8C1B1CB0). Le décalage `shlr16 ; exts.w` est recalculé pour
  chaque champ.
- **Source** : `cell_z = (v >> 16) & 15;` puis `if ((drain_target_id = (v >> 16) >> 4 & 15) == 15)
  drain_target_id = 0xFFFF;` avec `long v` : `v >> 16` donne déjà `shlr16 ; exts.w`. Avec
  `(short)(v >> 16)` deux fois, mwshc partage le calcul (83 octets) ; une locale `unsigned short t`
  échange les registres (9 octets) ; `unsigned char t` ajoute `extu.b` (2 octets) ; le champ écrit
  puis testé est relu (80 octets). `permute.py` a trouvé la forme sans cast (1 octet).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss4Type2.cpp` 8C1B1CB0).

### P8.644 Incrément borné par pointeur : `float *p = &f; v = *p + c; *p = v;`

- **Séquence** : `fmov @r14,fr2 ; fmov @r0,fr1 ; fadd fr1,fr2 ; fcmp/gt fr0,fr2 ; bf.s ; fmov
  fr2,@r14` puis `fmov fr0,@r14` : la borne compare le registre de la somme, sans relire le champ.
- **Source** : `float *p = &text_alpha; float v = *p + 0.13333334f; *p = v; if (v > 1.0f) *p = 1.0f;`
  et la baisse écrite `*p + -0.044444446f` (constante négative dans le pool, `fadd`). Le champ écrit
  `text_alpha += c; if (text_alpha > 1.0f)` relit le champ (`fmov @r14,fr1`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjTombstone.cpp` 8C251D58, 8C2524DC).

### P8.660 Mot haut signé d'un `long` : `n = v[1] >> 16`, pas `(short)((unsigned long)v[1] >> 16)`

- **Séquence** : `mov.l @r11,r3 ; … ; mov.l @(4,r3),r12 ; shlr16 r12 ; exts.w r12,r12` : le mot est
  chargé dans le registre de la locale et décalé sur place, et le littéral de la globale lue ensuite
  (`mov.l 0x…,r0 ; mov #0,r1`) passe en tête.
- **Source** : `n = m->vlist[1] >> 16;` (`long n`, décalage arithmétique : mwshc l'écrit `shlr16` +
  `exts.w`), écrit **avant** `v = nj_texture_buffer;`. La forme `(short)((unsigned long)… >> 16)` passe
  par un temporaire (`shlr16 r3 ; exts.w r3,r12`) ; écrite après `v = …`, l'ordre des lectures change
  (11 à 17 octets d'écart). `(short)(x >> 16)` coûte 71 octets.
- **Niveau** : `-O4 -cw_inline noauto`, `r3ide`. **Preuve** : **prouvé** (`units/TRaderMapCore.cpp`
  8C101214 ; 12 octets en phase 72, `permute.py` 11 au mieux).

### P8.661 `return` dans une boucle après `njPushMatrix` : saut direct à l'épilogue

- **Séquence** : dans la boucle, `tst r0,r0 ; bt fin` où `fin` est l'épilogue (`add #24,r15 ; lds.l`),
  **après** le `jsr njPopMatrixEx` de la fin du corps : la sortie anticipée ne dépile pas la matrice.
- **Source** : `if (!h) return;` dans la boucle. `if (!h) { njPopMatrixEx(); return; }` ajoute un
  `jsr` ; `goto done;` vers le `njPopMatrixEx()` final saute 6 octets trop tôt. Ghidra rend la boucle
  en `while (true)` avec `break` vers un `return` nu.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneNanoDrago.cpp` 8C0C2494).

### P8.662 `a - b > a / 4` : l'opérande de gauche évalué avant la division

- **Séquence** : `mov.w @(r0,r11),r0 ; mov.l 0x…,r12 (décalage de b) ; exts.w r0,r13 ; jsr __l_divs ;
  mov r13,r4 ; mov r0,r1 ; mov r12,r0 ; mov.w @(r0,r11),r0 ; sub r0,r13 ; cmp/gt r1,r13` : le décalage
  du second champ est chargé **avant** l'appel, dans un registre sauvé (un registre de plus au prologue).
- **Source** : `if (e->prev_hp - e->hp > e->prev_hp / 4 && …)`. La forme de Ghidra
  `e->prev_hp / 4 < e->prev_hp - e->hp` charge le décalage après l'appel (r11 en moins, 590 octets
  d'écart).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneNanoDrago.cpp` 8C0C1840).

### P8.663 Booléen d'un inline : `if (a && b && c) r = 1; else r = 0; return r;`

- **Séquence** : trois tests (`cmp/eq #6,r0 ; bf L`, `fcmp/gt ; bt L`, `fcmp/gt ; bf L`) puis
  `bra M ; mov #1,r0 ; L: mov #0,r0 ; M: tst r0,r0 ; bt suite` : le booléen est matérialisé avant
  le test de l'appelant (Ghidra : `bVar1 = false/true` puis `if (bVar1)`).
- **Source** : `static inline long nd_motion_at(e, m, f) { long r; if (e->motion_index == m &&
  e->motion_frame >= f && e->motion_frame < e->motion_speed + f) r = 1; else r = 0; return r; }`.
  La condition écrite dans l'appelant ne matérialise rien ; l'inline écrit
  `if (!(…)) r = 0; else r = 1;` inverse `bt`/`bf` et les deux `mov`. Voisin de P7.24.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneNanoDrago.cpp` 8C0C1098, deux
  appels).
### P8.680 Boucle de copie depuis un pointeur reçu : alias `char *p` pris avant la boucle

- **Séquence** : `mov r14,r5 ; add #6,r5` avant la boucle, compteur `r7`, `2i` en `r6` ; sans alias,
  mwshc met la base en `r7` et le compteur en `r6` (11 et 16 octets d'écart).
- **Source** : `char *p; … p = (char *)d; for (i = 0; i != 3; i++) ((WeaponExtra *)(p + 6))[i] = extra[i];`
  (même forme, sens inverse, dans le constructeur). La copie `p` ne survit pas : elle ne change que
  l'ordre de création des registres de la boucle.
- **Lecture** : c'est la forme ordinaire de la correspondance sous `#pragma opt_loop_invariants off`
  trouvée par `permute.py` en phase 72 (P8.326).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemWeapon.cpp` 8C0756F4, 8C075F48).

### P8.681 Registres de travail : ordre des déclarations aussi pour r1..r7

- **Séquence** : boucle de copie de `start_conversion` : source `r1`, destination `r4`, caractère `r3`.
- **Source** : `unsigned short *p; char *d; long c;` dans cet ordre ; les quatre autres ordres
  donnent 11 à 25 octets d'écart. `c` en `long` (extension au chargement, `extu.w r0,r3`).
- **Lecture** : prolonge P8.406 aux registres non conservés.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowKeyBoardBase.cpp` 8C1E1D04).

### P8.682 Argument flottant calculé tôt : locale `float` affectée en tête du bloc

- **Séquence** : `add #52,r5 ; fmov @r5,fr4 ; … fadd fr0,fr4` juste après les tests, avant les
  écritures de la structure `NjsPoint2Col`.
- **Source** : `float pri = s->depth + 0.1794f;` en tête du bloc, puis `njDrawPolygon2D(&pc, 4, pri,
  0x60)`. L'expression écrite dans l'appel est calculée à la fin.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowKeyBoardBase.cpp` 8C1E1AA4).
  Même fonction : écritures `pc.col[i] = …` relues par le pointeur (`mov.l @(52,r15),r7`).

### P8.683 `return;` en fin de branche : `bra` et `nop`, écriture hors du délai

- **Séquence** : `mov.w r3,@(r0,r14) ; bra fin ; nop` au lieu de `bra fin ; mov.w r3,@(r0,r14)`.
- **Source** : `if (input_flags & 4) { if (…) … else input_flags &= ~4; return; } else { … }`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowKeyBoardBase.cpp` 8C1E314C).

### P8.684 Test écrit par négation : `!(a >= b)` au lieu de `a < b`

- **Séquence** : `cmp/hs r0,r1 ; bt saut` (non signé) ou `cmp/ge r1,r0 ; bf boucle` (condition de
  `do … while`) ; la forme directe donne `cmp/hi r1,r0 ; bf` ou `cmp/gt r0,r1 ; bt`.
- **Source** : `if (!(t->cursor >= t->length)) t->cursor++;` ; `} while (!(remaining_capacity >=
  (long)safe_strnlen_256(a) - len));`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowKeyBoardBase.cpp` 8C1E32E4,
  8C1E3404, 8C1E2E10). Sans effet sur `if (i > n)` dans une boucle (8C1E1E3C, impasse).

### P8.685 Octet signé masqué : `c & 0xFF` au lieu d'un transtypage

- **Séquence** : `mov.b @(2,r0),r0 ; exts.b r0,r3 ; extu.b r3,r3`.
- **Source** : `candidate_index = current_segment[2] & 0xFF;` (`char *`). `(unsigned char)` seul ne
  donne que `extu.b` ; `(unsigned char)(short)`, une locale `char` : idem.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowKeyBoardBase.cpp` 8C1E3344,
  8C1E34C4). Même idiome pour l'octet bas écrit (`*s++ = c & 0xFF`, 8C1E2954 ; 8C1E1D04).

### P8.686 Ordre des branches : test positif écrit en premier

- **Séquence** : `tst ; bt sinon` puis la branche « bit posé » ; l'image range ainsi `if (f & 4)`
  avant `else if (f & 2)`.
- **Source** : `if (input_flags & 4) … else if (input_flags & 2) … else …` ; la forme niée
  (`if (!(f & 4))`, ordre du désassembleur) inverse les blocs (60 à 90 octets d'écart).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowKeyBoardBase.cpp` 8C1E16A0,
  8C1E30D0, 8C1E326C, 8C1E32E4, 8C1E3CD8).

### P8.687 Tableaux locaux des méthodes inline : ordre d'apparition, ordre inversé dans l'inline

- **Séquence** : trame de 276 octets ; l'inline déplié en premier occupe `sp+138` et `sp+207`, le
  second `sp+0` et `sp+69` ; dans un inline, le premier argument (`sp+69`) est le tableau déclaré en
  second.
- **Source** : méthodes inline de classe `prev_candidate()` / `next_candidate()` (`char b[69]; char
  a[69];`, appel `ask_next_candidate(a, b)`) ; au niveau de la fonction, `char a[69]; char b[69];`
  (P8.30). Un bloc de la fonction qui suit l'inline reste sous lui : il faut un second inline
  (`prev_segment()`) pour retrouver l'ordre de 8C1E34C4.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowKeyBoardBase.cpp` 8C1E2E10,
  8C1E34C4, 8C1E3CD8, 8C1E3404).

### P8.688 Constantes non regroupées : soustractions en instructions séparées

- **Séquence** : `mov #80,r1 ; sub r3,r1 ; add #-3,r1 ; sub r14,r1 ; add #-3,r1 ; sub r4,r1 ; add
  #-1,r1 ; cmp/pz r1 ; movt r0`.
- **Source** : `long r = 0x50 - (cur - base); r -= 3; r -= na; r -= 3; r -= nb; r -= 1; return r >= 0;`
  l'expression d'un seul tenant donne `mov #73` (constantes regroupées) ; `(na + 3)` aussi. Les
  longueurs doivent être `long` (en `unsigned long`, le test `>= 0` disparaît).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowKeyBoardBase.cpp` 8C1E20E4).
### P8.700 Ligne d'un tableau 2D dans un pointeur : base + i × taille, puis déplacement

- **Séquence** : `mov.l @(24,r3),r1 ; mul.l r0(28),r1 ; sts macl,r1 ; add r3,r1 ; mov.l lit(0x220),r0 ;
  add r0,r1 ; mov.l @(4,r1),r1` : l'indice multiplié est ajouté à la base de la structure, puis le
  déplacement du membre tableau, puis `@(4)`.
- **Source** : `unsigned long *e = cmode.rank_entries[cmode.rank_result]; ... |= e[1];` (membre
  `unsigned long rank_entries[3][7]` en +0x220). `((CModeRankEntry *)cmode.rank_entries)[i].flags` donne
  `i*28 + 0x220 + base` (18 octets d'écart) ; une vue `struct V { char p[0x220]; E r[3]; }` accédée
  directement donne `@(r0,r1)` avec 0x224. Formes équivalentes prouvées : `E *e = &v->r[i]; e->flags`,
  `(E *)cmode.rank_entries[i]`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjTombstone.cpp` 8C2536D8).

### P8.701 Aide inline à indice : adresse recalculée et champ relu

- **Séquence** : `mov.l @(r0,r1),r1 ; tst r1,r1 ; bf ; …` (test de `records[i].active` par base +
  0x274 et `i*0xA4` dans r0) puis `add r3,r0 ; add r12,r0 ; mov.l @r0,r1 ; tst r1,r1` : l'adresse est
  recalculée dans r0 et le champ relu ; ensuite `add #4,r0 ; mov r0,r3 ; add #120,r3` (le pointeur de
  données reste en r0, le tableau est une copie).
- **Source** : `static inline long count(long i) { CModeRecord *r = &cmode.records[i]; if (r->active ==
  0) return 0; CModeRecordData *d = &r->data; for (n = 0; n < 9; n++) if (d->times[n] == 0) break;
  return n; }`, appelée `count(i)` après `if (cmode.records[i].active == 0) return -1;`. L'aide qui prend
  le pointeur `&cmode.records[i]` partage la lecture (83 octets) ; `long *t = d->times; t[n]` donne
  `add #120,r0 ; mov r0,r3` (4 octets).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjTombstone.cpp` 8C253328).

### P8.702 Pointeur d'élément déclaré avant un test imbriqué : adresse calculée tôt

- **Séquence** : `mov.l @r0(local_slot),r4 ; mul.l r1,r4 ; mov.l @r0(char_file_part2),r3 ; sts
  macl,r4 ; … ; tst r3,r3 ; … ; add r1,r4 ; bt.s fin ; add r0,r4` : l'adresse de `records[slot]` est
  calculée entre la lecture de la globale et son test ; après la copie, la globale du test externe est
  relue.
- **Source** : `if (cmode_active()) { CModeRecord *r = &cmode.records[local_slot]; if (char_file_part2) {
  r->data = char_file_part2->record; if (challenge_mode_ctrl) send(); } }`. La forme `if (a && b) {
  cmode.records[local_slot].data = …; }` calcule l'adresse après le test et garde la globale dans r0
  (151 octets).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjTombstone.cpp` 8C253B88).

### P8.703 Indice décalé dans une locale : `i + k` non replié dans la base

- **Séquence** : `mov r14,r0 ; add #3,r0 ; mov.l @(48,r11),r3 ; shll2 r0 ; … ; mov.l @(r0,r3),r4` :
  l'indice décalé est calculé puis multiplié ; la base du tableau n'est pas avancée de `4k`.
- **Source** : `long g = f(e->conditions[i].type); long k = i + 3; set(parts[k], g);`, ou
  `parts[(unsigned long)(i + 3)]`. `parts[i + 3]`, `parts[3 + i]` et `*(parts + (i + 3))` donnent
  `add #12,r1 ; @(r0,r1)` (37 octets).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TOMine.cpp` 8C0FCD80). Voir aussi
  8C1D7A7C de `units/TWindowHelpItem.cpp` (même écart, non retenté).

### P8.704 Aides inline booléennes dans un `||` : `movt` puis `tst` à chaque terme

- **Séquence** : `cmp/eq #3,r0 ; movt r1 ; tst r1,r1 ; bf vrai ; cmp/eq #6,r0 ; movt r0 ; tst r0,r0 ;
  bt faux`, ou pour des noms `mov.l @r4,r0 ; mov.l @r1,r1 ; cmp/eq r1,r0 ; movt r1 ; tst r1,r1 ; bf`
  quatre fois ; `tst ; subc ; add #1 ; tst` pour un bit.
- **Source** : `static inline long player_is(T *e, short k) { return e->player_type == k; }` puis
  `if (player_is(e, 3) || player_is(e, 6)) return 0;` ; `is_mine_icon(o, name) { return o->m_name ==
  name; }` dans une chaîne `||` ; méthodes `long is_hunter() { return player_type == 1; }` et `long
  has_flag() { return (flags & 0x100000) != 0; }` dans un `&&`. Les comparaisons écrites en ligne donnent
  des `bt`/`bf` directs. Avec `long t = e->enemy_type; return t != 0;` le retour suivant garde son
  propre `rts` (sinon `bra` vers un `rts` partagé).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TOMine.cpp` 8C0FCDF8 après permute.py,
  8C0FD7A4, 8C0FD3BC, 8C0FE6BC, 8C0FEE58, 8C0FEF14).

### P8.705 Garde à deux valeurs : `switch { case a: case b: break; default: return; }`

- **Séquence** : `exts.w r0,r0 ; cmp/eq #2,r0 ; bt L ; cmp/eq #3,r0 ; bt L ; bra fin ; nop ; L:` (sortie
  lointaine par `bra`), ou `tst r1,r1 ; bt L ; bra fin ; nop` pour un seul cas.
- **Source** : `switch (phase) { case 2: case 3: break; default: return; }`, ou `switch (phase_step) {
  case 0: … break; }`. `if (phase != 2 && phase != 3) return;`, `if (phase == 2 || phase == 3) { … }` et
  `if (phase_step == 0)` donnent `bf fin` direct.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TOMine.cpp` 8C0FD2BC, 8C0FD7A4,
  8C0FEF14).

### P8.706 Bornes de la table d'un `switch` : cas vides (`case 0: break;`)

- **Séquence** : `mov #17,r1 ; cmp/gt r1,r0 ; bt.s fin ; cmp/pz r0 ; bf fin ; shll2 ; mova ; jmp` :
  table depuis 0 (sans `sub`), entrée 0 et entrées hors cas vers la sortie ; la table de `v94` va
  jusqu'à 15.
- **Source** : `switch (area) { case 0: break; case 1: case 2: …; case 16: case 17: …; }` et `case 15:
  break;` en fin de `v94`. Sans `case 0`, mwshc commence la table à 1 (`mov #1 ; cmp/ge ; sub`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TOMine.cpp` 8C0FDD24, 8C0FDE04,
  8C0FDEE4).

### P8.707 `default` en tête du `switch` : ordre des blocs = ordre du source

- **Séquence** : `cmp/eq #1,r0 ; bt A ; cmp/eq #2,r0 ; bt B ; <défaut> ; bra J ; A: … ; bra J ; B: …`.
- **Source** : `switch (trigger_mode) { default: f(); break; case 1: g(); break; case 2: h(); break; }`.
  La chaîne `if (m == 1) g(); else if (m == 2) h(); else f();` donne `bf` puis le cas 1 en premier ;
  `default` en dernier allonge la fonction (pool coupé, +52 octets) dans `TOMine::run_task`. Même règle
  pour une table de sauts : `default:` puis `case 15..18` puis `case 6, 7` (8C0FEDAC).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TOMine.cpp` 8C0FD3BC, 8C0FEDAC).

### P8.708 Paramètre `unsigned long` d'un appelé : `extu.w` du champ `u16` à l'appel

- **Séquence** : `mov.w @r4,r3 ; mov.l @r1,r4 ; jmp @r0 ; extu.w r3,r5` (et `extu.w r1,r5` avant un
  `jsr`).
- **Source** : prototype de l'appelé `void f(void *p, unsigned long id);` appelé avec un champ
  `unsigned short`. Avec un paramètre `unsigned short`, mwshc passe `mov.w` sans extension.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TOMine.cpp` 8C0FC9E8, 8C0FCD68).

### P8.709 `long s = champ short` : extension dans un autre registre

- **Séquence** : `mov.w @r14,r0 ; exts.w r0,r1 ; mov r1,r0 ; cmp/eq #5,r0 ; … ; mov.w r1,@(r0,r13)`.
- **Source** : `long s = st->state; if (s == 5) … else if (s == 3) { phase = s; … }`. Avec `short s`,
  mwshc lit dans r1 et étend dans r0 (165 octets) ; `switch (st->state)` est plus long.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TOMine.cpp` 8C0FDB88).

### P8.710 Somme avec le retour d'un appel : `w = f(); w += lw;`

- **Séquence** : `jsr ; mov.l @(32,r12),r4 ; add r14,r0 ; lds r0,fpul ; … ; mov r0,r3` : la somme reste
  dans r0 et lw (r14) n'est pas écrasé.
- **Source** : `unsigned long w2 = text_get_max_line_width(p->text); w2 += lw; if ((float)w2 >
  target_width) target_width = (float)w2;`. `w2 = f() + lw` et `lw + f()` donnent `add r0,r14`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TOMine.cpp` 8C0FCBC0).

### P8.711 `return` après un `switch` dont chaque cas sort : `break` dans le dernier cas

- **Séquence** : le dernier cas finit par `bra fin ; nop` sans second `bra ; nop` avant l'incrément de la
  boucle.
- **Source** : dans une boucle, `switch (cmd->what) { case 0: …; return; case 1: …; return; case 2: …;
  break; } return;`. Un `return;` à la fin du cas 2 suivi du `return;` final ajoute un `bra ; nop`
  (4 octets).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TOMine.cpp` 8C0FEF14).
### P8.720 Deux points locaux : tableau `Vec3f seg[2]`, l'adresse du second gardée entre les appels

- **Séquence** : `njCalcPoint(0, &mp->mid, sp+12)` puis `mov r14,r5 ; mov r15,r14 ; add #24,r14 ;
  mov r14,r6 ; jsr njCalcPoint` et, après `njPopMatrixEx`, `mov r14,r6` pour le second argument de
  la trace (`TObjEneDf2Bringer_state_arm_slash` 8C0F65DC). Le registre sauvegardé r14 (le pointeur
  `mp`, mort) reçoit l'adresse de pile du second point.
- **Source** : `Vec3f seg[2];` et `njCalcPoint(0, &mp->mid, &seg[0]); njCalcPoint(0, &mp->base,
  &seg[1]); ... add_segment(&seg[0], &seg[1]);`. Avec deux locales `Vec3f a, b;` mwshc recalcule
  `mov r15,r6 ; add #24,r6` à chaque appel (25 octets) ; un pointeur local `Vec3f *pb = &b` est
  propagé et ne change rien. Les locaux sont déclarés en tête dans l'ordre `seg[2]`, `v` (P8.30).
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : deux tableaux `afStack_2c[3]`, `afStack_20[4]`.
- **Preuve** : **prouvé** (`units/TObjEneDf2Bringer.cpp` 8C0F65DC).

### P8.721 Indice + k non replié : locale `long k = i + k`

- **Séquence** : `mov.w @r14,r1 ; mov.l lit(T),r0 ; extu.w r1,r1 ; add #55,r1 ; shll2 r1 ;
  mov.l @(r0,r1),r4` (`TParticleBallistic_render` 8C0AA020). Les deux autres rendus de particules
  (8C0AB0FC, 8C0ABC90) chargent `lit(T)`, ajoutent `lit(0xDC)` à la base puis indexent (P8.23).
- **Source** : `long k = p->effect_index + 55; particle_draw_list_append(particle_type_objects[k],
  ...)`. Les formes `T[i + 55]`, `T[55 + i]`, `T[(long)i + 55]` replient la constante dans la base
  (`add r1,r3`) ; `T[(unsigned short)(i + 55)]` garde l'addition mais l'écrit avant `extu.w`
  (4 octets). Pour 8C0AB0FC et 8C0ABC90 : `(T + 55)[i]`.
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : `particle_type_objects[this->effect_index + 0x37]`
  dans les trois fonctions : la lecture ne distingue pas les deux formes.
- **Preuve** : **prouvé** (`units/TParticleAttract.cpp` 8C0AA020, 8C0AB0FC, 8C0ABC90).

### P8.722 Champ +4 d'une table indexée : base + 4 puis indice (observé, non résolu)

- **Séquence** : `mov.l @(0x110,r14),r1 ; mov r3,r0 ; add #4,r1 ; mov.l @(r0,r1),r4` (r3 = indice
  × 16), puis `mov.l @(0x114,r14),r0 ; add #4,r0 ; mov.l @(r0,r4),r5` (indice × 8) dans
  `TObjEneDf2Bringer_render_edit_mode` 8C0F74F4 : motion `k` bornée à 0..10 puis
  `motion_list[motion_table[k].motion].motion`. L'indice borné vit dans r3.
- **Essais** : `((MotionDef *)t)[k].f_0004` (`add r1,r0 ; mov.l @(4,r0)`), `((long *)t)[k * 4 + 1]`,
  `((long *)t + 1)[k * 4]` et les mêmes sur `motion_list` : mwshc replie toujours le +4 dans
  `@(4,rN)` et garde l'indice dans r1 (106 octets d'écart). `permute.py` (3 000 essais) : 66 octets.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé, non prouvé** (8C0F74F4). Piste : un accesseur
  inline de la classe motion (P8.28) ou un tableau membre (P8.37).
- **Résolu (phase 74, lot 3)** : la même séquence correspond avec un pointeur sur le champ du premier
  élément, `long *ids = &((MotionDef *)t)->f_0004; … ids[k * 4]` (P8.780, `units/TObjEneRe7Berura.cpp`
  8C0D45B4). À retenter sur 8C0F74F4.
- **Complément (phase 74)** : mwshc produit la même séquence `add #4,r1 ; … ; mov.l @(r0,r1)` pour
  `TObjEneDf2Bringer_model->motions[TObjEneDf2Bringer_motion_table[4].f_0004].motion` dans
  `TObjEneDf2Bringer_load_assets` 8C0F491C (indice lu en mémoire). Un tableau membre
  (`struct { long f; struct {…} d[1]; }`) ne change rien à 8C0F74F4 : la forme semble dépendre de
  l'origine de l'indice (locale bornée), pas du type.

### P8.723 Composantes de couleur de particule : aides inline de bornage

- **Séquence** : pour chaque composante, `fldi0 frR ; ... fcmp/gt frX,frR ; bf L ; bra fin ; nop ;
  L: fldi1 frK ; fcmp/gt frX,frK ; bf M ; bra N ; nop ; M: fmov frK,frX ; N: fmov frA,frR ; fmul
  frX,frR` (`TParticleAttract_run_task` 8C0ABEA8, `TParticleOrbit_run_task` 8C0AB1D0,
  `TParticleBallistic_run_task` 8C0AA3C8). L'alpha est le minimum `fcmp/gt ; bf ; bra ; nop`.
- **Source** : `static inline float particle_clamp(float x) { if (x < 0.0f) return 0.0f; return x <
  1.0f ? x : 1.0f; }` et `particle_clamp_scale(x, k)` qui rend `k * (x < 1.0f ? x : 1.0f)` (cas
  prémultiplié : le 0 saute la multiplication). Alpha : `float a = a_in < a_out ? a_in : a_out;`.
  Les `if` en ligne (`if (x >= 1.0f) x = 1.0f;`) suppriment les `bra` ; `if (!(a_in < a_out)) a_in =
  a_out;` change les registres. Les octets ARGB passent par `union { unsigned long argb; struct {
  unsigned char b, g, r, a; } c; }` sur la pile (`mov.b r0,@(3,r15)` ... `mov.l @r15,r4`).
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : `CONCAT31(CONCAT21(CONCAT11(...)))` et
  `ulonglong` pour la composante verte.
- **Preuve** : **prouvé** (`units/TParticleAttract.cpp` 8C0ABEA8, 8C0AB1D0, 8C0AA3C8).

### P8.740 Argument flottant relu dans une locale : lu avant la copie de structure

- **Séquence** : `mov r14,r0 ; add #44,r0 ; fmov @r0,fr5 ; mov r15,r5 ; mov #18,r4 ; mov.l lit,r0 ;
  fmul fr5,fr5 ; mov.l @r0,r1 ; …` : le champ flottant est lu **avant** la copie de la structure
  passée par valeur à l'inline (`TObjCMProportion::render` 8C09A294).
- **Source** : `a = panel_fade; draw_icon_a(18, a * a, cm_menu_icon_pos);` (locale `float a` déjà
  déclarée en tête). L'argument direct `panel_fade * panel_fade` lit le champ après la copie.
  `*&cm_menu_icon_pos` et l'inline par pointeur (`Vec2f *p`, copie dans l'inline) font pire.
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : rien de visible.
- **Preuve** : essai (`units/TObjCMAssignMenu.cpp` 8C09A294 : 23 → 14 octets, fonction toujours en
  quasi-correspondance).

### P8.741 Champ entier d'un test `&&` lu avant le calcul flottant : locale en tête

- **Séquence** : `mov.l @(r0,r9),r1 ; mov.l @(12,r1),r0 ; add #8,r1 ; fmov @r1,fr0 ; fadd fr14,fr0 ;
  fmul fr0,fr0 ; fcmp/gt fr0,fr15 ; bt suite ; cmp/ge r14,r0 ; bf suite` : le demi-angle (+12, entier)
  est lu avant la portée (+8, flottant) qui sert au premier test (`TObjEneMoja::is_target_in_attack_range`
  8C039C68).
- **Source** : `long h = attack_data->half_angle; float r = attack_data->range + rad; if (dist <= r * r
  && h >= ang)`. Les formes `(range + rad) * (range + rad)`, `float r` seul, `!(dist > …)` et
  `ang <= half_angle` lisent +12 après le test flottant (`mov r1,r0 ; add #8,r0`). Contre-épreuve : la
  même boucle de `TObjGrass` (8C04E160) lit +12 après le test ; elle correspond avec `float r` seul.
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : rien de visible.
- **Preuve** : **prouvé** (`units/TObjEneMoja.cpp` 8C039C68 ; `units/TObjGrass.cpp` 8C04E160).

### P8.742 Correspondance seulement avec `opt_common_subs off` (observé, non résolu)

- **Séquence** : l'image recharge du pool un décalage de champ ou une adresse déjà calculée
  (`mov.l lit(0x36C),r0` après un appel ; `mov r6,r0 ; add #24,r0` placé avant deux `fmov`) ; mwshc le
  garde dans un registre (r6, r14).
- **Source** : aucune forme ordinaire trouvée. `permute.py` trouve la correspondance exacte en
  encadrant la fonction de `#pragma opt_common_subs off` (8C09A294 en 21 et 114 essais ; 8C039A2C en
  ajoutant `opt_loop_invariants off`). Formes essayées sans succès : résultat de l'appel dans une
  locale, pointeur local `vp`, locales pour chaque opérande, tableau `Vec2f` au lieu de `float[8]`,
  ordre des paramètres de l'appelée.
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : rien de visible.
- **Preuve** : observé, non prouvé (8C09A294 `TObjCMProportion::render`, 14 octets ; 8C039A2C
  `TObjEneMoja::state_chase`, 48 octets ; docs/177).
### P8.760 Octet final puis place restante : `*p++ = 0` puis `p - base`

- **Séquence** : `add rN,r14 ; mov #0,r0 ; mov.b r0,@r14 ; mov r14,r4 ; … ; add #1,r4 ; … ; sub r0,r4 ;
  sub r4,r1` : le pointeur est copié avant l'incrément, `mov #80,r1` chargé tard.
- **Source** : `*p++ = 0; remaining = 0x50 - (p - base);`. La forme `*p = 0; remaining = 0x50 - (p + 1 -
  base);` incrémente `r14` en place et charge `mov #80,r1` en tête (62 octets d'écart).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowKeyBoardBase.cpp` 8C1E2138,
  8C1E21E8).

### P8.761 Octets écrits à la suite : `*p++ = v` et non `p[1] = v`

- **Séquence** : `mov.b r14,@r13 ; … ; add #1,r13 ; mov.b r11,@r13 ; add #1,r13 ; mov.b r0,@r13 ; mov
  r13,r14 ; add #1,r14` : chaque valeur reste dans son registre, le pointeur avance d'une unité.
- **Source** : `*p++ = len; *p++ = n; *p++ = 1; strncpy(p, b, n);`. Les formes `p[0] = …; p[1] = …;
  p[2] = …; p += 3;` et `*++p = …` replient la valeur dans `r0` et donnent `mov.b r0,@(1,rN)`. Une
  longueur lue d'un octet et réutilisée (`p += len + 3`) s'écrit `long len = p[1];` (`exts.b` au
  chargement, `add #3` sur une copie) ; `char len` étend à chaque usage.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowKeyBoardBase.cpp` 8C1E2138,
  8C1E21E8, 8C1E2284, 8C1E2334).

### P8.762 Double `extu.b` : transtypage `(unsigned char)` d'un champ `unsigned char`

- **Séquence** : `mov.b @r0,r0 ; mov #1,r5 ; extu.b r0,r0 ; extu.b r0,r0 ; cmp/hs r5,r0`, puis `jsr`
  sans recharger `r5` (la constante de comparaison sert d'argument `1`).
- **Source** : champ `unsigned char ime_mode;` et `(unsigned char)ime_mode >= 1`, `== 2`, `== 0`. Un
  champ `char` donne `exts.b ; cmp/ge`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowKeyBoardBase.cpp` 8C1E2B7C).

### P8.763 Paramètre `unsigned short` comparé en signé : `(long)c < k`

- **Séquence** : `extu.w r14,r1 ; mov #65,r0 ; cmp/gt r1,r0 ; bt` et `mov #90,r0 ; cmp/gt r0,r1`.
- **Source** : `if ((m & 0x80) && ((long)c < 0x41 || (long)c > 0x5A)) return;`. Sans transtypage,
  mwshc compare en non signé (`cmp/hi`). Le paramètre est gardé brut (`mov r5,r14`) et étendu à chaque
  usage.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowKeyBoardBase.cpp` 8C1E2B7C).

### P8.764 `switch` à retours : `if (a || b) { f(); return 1; } return 0;` dans le `default`

- **Séquence** : table de sauts, cas vides `bra fin ; mov #0,r0` ; dans le défaut, deux tests booléens
  dont le second `bt L0` ; l'appel ; `bra fin ; mov #1,r0 ; L0: mov #0,r0 ; fin:`.
- **Source** : `switch (s) { case 0: … case 11: return 0; default: if (x->is_a() || y->is_a()) {
  enter_state(10); return 1; } return 0; }`. La forme `if (!a && !b) return 0; …; return 1;` (et les
  variantes à variable `r`) place un `bra fin ; mov #0,r0` de plus après le premier test (74 octets).
  Même disposition pour `if (f(this)) { …; return 1; } return 0;` (8C0BD818, 8C0BD8B0 : `bt` vers le
  `mov #0,r0` final ; la garde `if (!f(this)) return 0;` donne `bf ; bra ; mov #0,r0`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEnePanarms.cpp` 8C11BD88,
  `units/TObjEneSaver.cpp` 8C0BD818, 8C0BD8B0).

### P8.765 Test `x < 1` d'un `short` : `!(x > 0)` donne `cmp/pl`

- **Séquence** : `mov.w @(r0,r14),r0 ; exts.w r0,r0 ; cmp/pl r0 ; bt L`.
- **Source** : `if (!(shell_hp > 0)) state_flags |= 8;`. `shell_hp < 1` donne `mov.w @(r0,r14),r1 ; mov
  #1,r0 ; exts.w r1,r1 ; cmp/gt r1,r0 ; bf`. Complète P8.684.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneSaver.cpp` 8C0BF5B4).

### P8.766 Locaux déclarés sans initialisation : ordre des registres des affectations

- **Séquence** : après `jsr`, `mov.b @r11,r1 ; mov r0,r3` (ancien octet en r1, retour en r3) au lieu de
  `mov.b @r11,r3 ; mov r0,r1`.
- **Source** : `char *p = seg; char prev; char len; char n; len = f(a); prev = *p; n = 0;`. Avec
  `char len = f(a); char prev = *p;` les deux registres sont permutés (16 octets). Complète P8.406.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowKeyBoardBase.cpp` 8C1E2284).
### P8.780 Champ d'une table indexée : pointeur sur le champ du premier élément

- **Séquence** : `mov.l @(0x110,r14),r1 ; mov r3,r0 ; add #4,r1 ; mov.l @(r0,r1),r4` (r3 = indice ×
  16), puis `mov.l @(0x114,r14),r0 ; add #4,r0 ; mov.l @(r0,r4),r5` (r4 = identifiant × 8). Le +4 du
  champ est ajouté à la base **avant** l'indice ; mwshc le replie dans `@(4,rN)` pour `t[k].f`.
- **Source** : prendre l'adresse du champ dans le premier élément, puis indexer en mots :
  `long *ids = &((MotionDef *)motion_table)->f_0004; NjMotion **mots = &((MotionEntry
  *)motion_list)->motion; NjMotion *m = mots[ids[k * 4] * 2];`. La forme à casts
  `((long *)((char *)motion_table + 4))[k * 4]` donne les mêmes octets.
- **Lève** P8.722 (même séquence, `TObjEneDf2Bringer_render_edit_mode` 8C0F74F4, non retentée ici).
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : `*(int *)(motion_list + 4 + *(int *)(motion_table
  + k * 0x10 + 4) * 8)`.
- **Preuve** : **prouvé** (`units/TObjEneRe7Berura.cpp` 8C0D45B4, `render_edit_mode`).
- **Limite** : dans une boucle (`TBoss4Type1::draw_model` 8C1B4324), la même forme sort la base + 8
  de la table d'animation hors de la boucle (registre sauvegardé), ce que l'image ne fait pas
  (P8.788).

### P8.781 Différence de deux champs d'un objet : membres d'une structure, pas `long *` indexé

- **Séquence** : `mov.l lit(0x3A8),r14 ; mov.l @(0x394,r4),r1 ; mov r14,r0 ; mov.l @(r0,r1),r6 ; mov.l
  lit(0x3A4),r0 ; mov.l @(r0,r1),r5 ; sub r6,r5` : le second opérande est chargé le premier, et son
  déplacement reste dans r14 (il sert ensuite à `stand_slot`, même valeur 0x3A8).
- **Source** : `DarkFalzCounts *df = (DarkFalzCounts *)dark_falz; if (df->uro_spawned - df->uro_killed
  <= 12 - uro_max)` avec `struct DarkFalzCounts { char _pad[0x3A4]; long uro_spawned; long
  uro_killed; };`. Les formes `long *df; df[0x3A4 / 4] - df[0x3A8 / 4]`, une locale pour le second
  champ, `12 - uro_max >= …` et `-df[…] + df[…]` chargent 0x3A4 d'abord (182 octets d'écart).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss4Type1.cpp` 8C1B5204, et ses
  copies dépliées 8C1B55BC, 8C1B5964).

### P8.782 Fonction récursive dépliée d'un niveau, appelée ailleurs : deux niveaux écrits + `auto_inline off`

- **Symptôme** : `berura_punch_draw_object_tree` 8C0D22E4 contient deux boucles `do … while` emboîtées
  et ne s'appelle elle-même qu'au second niveau ; `berura_punch_draw_model` 8C0D238C, placée après,
  l'appelle par `jsr`.
- **Essais** : la récursion simple correspond pour la fonction elle-même (mwshc déplie un niveau de
  lui-même), mais elle est alors dépliée dans `draw_model` (145 octets d'écart). `#pragma auto_inline
  off` autour de la fonction récursive garde l'appel mais supprime le dépliage interne (99 octets) ;
  autour de l'appelant seul : sans effet.
- **Source** : écrire les deux niveaux (boucle des frères, puis boucle des enfants qui s'appelle
  pour les petits-enfants) et entourer la fonction de `#pragma auto_inline off` / `reset` (P4.35).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneRe7Berura.cpp` 8C0D22E4,
  8C0D238C).

### P8.783 Méthode appelée avant sa définition, dépliée après : `inline` explicite, `inline_depth(2)`, `auto_inline off`

- **Symptôme** : `TBoss4Type1::set_action` 8C1B45F0 a une copie hors ligne, appelée par `on_death`
  8C1B408C (placée avant elle), mais son corps (boucle de destruction des effets 8..12, animation,
  pointeur de méthode `enter`) est déplié dans `recv_actions_6x19`, `update_appear`, `update_dead`,
  `update_paku_loop`, `update_haki_end`… De même `send_action_choice` 8C1B5204 et l'envoi 6x19 qu'elle
  déplie, dans `host_appear` et `host_move_stand_pos` (deux niveaux). À l'inverse,
  `pick_next_slot_and_kind` 8C1B4C40 (96 octets) reste appelée par `jsr`.
- **Source** : `inline void TBoss4Type1::set_action(long a) { … }` (le mot-clé suffit : l'appel
  antérieur à la définition garde la copie hors ligne) ; `#pragma inline_depth(2)` en tête du fichier
  pour l'inline dans l'inline ; `#pragma auto_inline off` en tête pour que les petites méthodes non
  marquées restent appelées. Sans `inline`, r3ide ne déplie pas `set_action` (trop grande).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss4Type1.cpp`, 31 fonctions).

### P8.784 Élément d'un bloc global lu par une adresse littérale : variable distincte ; élément d'un tableau de paires

- **Séquence** : `mov.l lit(8C480868),r0 ; mov.l @r0,r4` au milieu d'un bloc dont la base 8C48085C est
  lue ailleurs ; `mov.l lit(8C33278C),r6 ; add #40,r6 ; mov.l r5,@r6 ; mov.l r3,@(4,r6)`.
- **Source** : un `extern` par adresse littérale (`berura_strip_uv` 8C480868, `berura_punch_node_first`
  / `_last` 8C48086C / 8C480870 ; `berura_punch_work[3]` donnerait `@(12,rB)`). Pour la base + 40 :
  un tableau de paires et une copie de structure, `boss4_type1_push_points[5] =
  boss4_type1_haki_params[stand_facing];` (`struct PushPoint { float x, z; }`) : le sixième point de
  poussée de Dark Falz suit l'orientation.
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : deux globales `boss4_type1_haki_param_a/b`
  (8C3327B4/B8) dans `globals.csv`, qui sont en fait `push_points[5]`.
- **Preuve** : **prouvé** (`units/TObjEneRe7Berura.cpp` 8C0D1984, 8C0D228C ; `units/TBoss4Type1.cpp`
  8C1B5DB4).

### P8.785 Pas d'état à un ou deux cas : `switch`, pas `if`

- **Séquence** : `mov.l @r13,r0 ; tst r0,r0 ; bt cas0 ; bra fin ; nop` (un cas), ou `tst ; bt cas0 ;
  cmp/eq #1,r0 ; bt cas1 ; bra fin ; nop` (deux cas), dans le cas 0 (image) d'un état.
- **Source** : `switch (*mode) { case 0: … break; }` et `switch (*step) { case 0: … break; case 1: …
  break; }`. Un `if (*mode == 0)` donne `tst ; bf fin` (147 octets d'écart). Avec P8.706 (cas vides
  `case 5: break;`, tous les états testent 0, 3, 4 et 5) et P8.707 (ordre des blocs : 4, 3, 0, 5).
  La table de `run_phase` suit l'ordre du source : `case 3:` avant `case 2:`, `case 8:` avant `case 4:`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneRe7Berura.cpp` 8C0D252C,
  8C0D2740, 8C0D2AD4, 8C0D3E18). Confirme P7.24 (`flinch_if_confused()` inline à deux retours :
  `bra M ; mov #1,r0` puis `mov #0,r0 ; M: tst r0,r0`).

### P8.786 Constante flottante à un ulp : littéral exact

- **Séquence** : pool `0x3F666667` (0.90000004) dans `pick_next_slot_and_kind` 8C1B4C40.
- **Source** : `0.90000004f`. `0.9f` donne 0x3F666666 ; `1.0f - 0.1f` est replié en 0.9f (1 octet
  d'écart). Le source d'origine calculait probablement `1.0f - 0.1f` en double ou à la main.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss4Type1.cpp` 8C1B4C40).

### P8.787 Fondu cosinus écrit dans un champ : `fmul` et `add` permutés (observé, non résolu)

- **Séquence** : image `fsub fr0,fr2 ; mov r12,r0 ; fmul fr1,fr2 ; add r1,r0 ; fmov fr2,@r0` ; mwshc
  place `add r1,r0` (adresse de `move_blend` +0x3A4) avant `fmul` (4 octets).
- **Source essayée** : `move_blend = (1.0f - njCos((long)((1.0f - (float)state_timer / 75.0f) *
  32768.0f))) * 0.5f;`, locale pour le cosinus, `0.5f * (…)`, `/ 2.0f`, pointeur `float *k =
  &move_blend` (écart plus grand). `permute.py` (3 000 essais) : 4 octets.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé, non prouvé** (`TBoss4Type1::update_appear`
  8C1B56AC, `update_move_stand_pos` 8C1B5A54 ; même écart que `TBoss4Type2::update_move` 8C1B2600).

### P8.788 Quasi-correspondances de la phase 74, lot 3 (observé, non prouvé)

- `TOMine::update_armed` 8C0FD6F8 (13 octets, registres fr2/fr3/fr4 de la remontée) : `permute.py`
  trouve la correspondance en 141 essais sous `#pragma opt_common_subs off` **seul** (P8.326). Dix
  formes ordinaires (copie locale de `*y`, constante 25 en locale, pointeur sur `spawn_pos.y`, aides
  inline de rapprochement par valeur, pointeur ou référence) gardent les 13 octets.
- `TBoss4Type1::choose_attack` 8C1B5074 : l'image copie le tirage en r14 dans le délai de chaque
  branchement (`bra ; mov r0,r14`) ; `permute.py` atteint 4 octets avec une temporaire pour le
  `switch` et un `unsigned char` (non retenu).
- `TBoss4Type1::draw_model` 8C1B4324 : voir la limite de P8.780 (la base de la table d'animation
  est recalculée dans chaque cas dans l'image).
- `TBoss4Type1::add_radar_markers` 8C1B4E78 (46 octets, registres de la copie de `pos` et de `-r` à
  partir du troisième marqueur) et `adjust_camera_near_points` 8C1B53A8 (66 octets, fr14/fr15) :
  `permute.py` sans gain.
### P8.800 Aide inline en argument d'une autre aide inline : appel non déplié

- **Séquence** : image `and r5,r3 ; tst r3,r3 ; subc r1,r1 ; add #1,r1 ; tst r1,r1 ; bt L ; bra M ;
  mov #9,r3 ; L: mov #2,r3 ; M: and #1,r0 ; …` (prédicat déplié, drapeaux lus une fois). Avec
  `balclaw_request_state(e, balclaw_is_enraged(e) ? 9 : 2)`, mwshc émet `balclaw_is_enraged` à part
  et l'**appelle** (`jsr`) : une aide inline placée dans l'argument d'une autre aide inline n'est
  pas dépliée.
- **Source** : `long s = balclaw_is_enraged(e) ? 9 : 2; balclaw_request_state(e, s);` avec
  `static inline long balclaw_is_enraged(TObjEnemyCustom *e) { return (e->flags & 0x1000000) != 0; }`.
  `? 1 : 0` dans le prédicat donne le même code.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneBalClawClaw.cpp` 8C126E6C).

### P8.801 Recherche dans une liste : `return` dans la boucle d'une aide inline

- **Séquence** : `L: mov.w @(8,r13),r0 ; jsr get_entity_by_id ; … ; tst r1,r1 ; bt N ; mov.l
  @(r0,r1),r0 ; cmp/eq r12,r0 ; bf N ; bra T ; nop ; N: mov.l @(4,r13),r13 ; tst r13,r13 ; bf L ;
  mov #0,r1 ; T: …` (`TObjEneBm5Wolf_state_start` 8C0619D0, recherche du meneur de la meute).
- **Source** : `static inline TObjEneBm5Wolf *bm5wolf_find_leader(long group) { for (n = head; n; n =
  n->next) { p = …; if (p && p->pack_group == group) return p; } return 0; }`. La même boucle dans la
  fonction avec `goto found` donne `bt T` sans `bra ; nop` et r12/r13 permutés.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneBm5Wolf.cpp` 8C0619D0).

### P8.802 Drapeau rendu : ternaire `? 0 : 1` contre `!`

- **Séquence** : `mov.l @(r0,r4),r1 ; mov.l lit(0x10000000),r0 ; and r0,r1 ; tst r1,r1 ; rts ; movt r0`
  (`TObjEneBalClawClaw_is_free` 8C128D48).
- **Source** : `return (e->flags & 0x10000000) ? 0 : 1;` (ou `if (…) return 0; return 1;`).
  `return !(e->flags & 0x10000000);` donne `tst r0,r1 ; movt r0` (sans `and`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneBalClawClaw.cpp` 8C128D48).

### P8.803 Constructeur de base déclaré avec un seul paramètre : `r6`/`r7` non écrits

- **Séquence** : `TObjEneBalClawClaw_create` 8C127D2C : `mov.l r0,@r15 ; mov r0,r4 ; jsr
  TObjEneBalClaw::__ct ; mov r14,r5` sans écrire r6/r7, alors que 8C11DF98 transmet r5..r7 à
  `TObjEnemyCustom`. Puis vtable, slot +0x168 (`load_record(rec)`), `TObjEneBalClawClaw_init` et
  `request_appear_phase` si `((short *)rec)[5]`.
- **Source** : `TObjEneBalClaw(TObject *parent);` (un seul paramètre déclaré dans l'unité) et un
  constructeur inline `TObjEneBalClawClaw(TObject *parent, void *rec) : TObjEneBalClaw(parent) {…}`
  appelé par `new TObjEneBalClawClaw(ctrl, rec)`. La relocation vers 8C11DF98 est vérifiée.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneBalClawClaw.cpp` 8C127D2C).
  À vérifier : la signature réelle (trois paramètres dans `units/TObjEneBalClaw.cpp`).

### P8.804 Pointeur rendu par `new` et compteur de boucle : r13/r14 permutés (observé, non résolu)

- **Séquence** : image `mov r0,r14 ; tst r14,r14` (table neuve) puis `mov #0,r13` (compteur) ;
  mwshc rend la table en r13 et le compteur en r14 (`TObjEneDf2Bringer_load_assets` 8C0F491C,
  10 octets d'écart, le reste correspond).
- **Essais** : ordre des déclarations, globale affectée avant ou après la boucle, `new` affecté
  directement à la globale, compteur propre à chaque boucle (`long j`, `for (long i…)`) : 10, 12 ou
  25 octets. `permute.py` (3 000 essais) : 10 octets.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé, non prouvé** (8C0F491C).

### P8.820 Affectation enchaînée `x = y = 0.0f` : `fldi0` avancé et `y` écrit avant `x`

- **Séquence** : image `mova 65536.0 ; fmov @r0,fr2 ; fldi0 fr1 ; mov.l &vec1,r1 ; fmul fr2,fr0 ; …
  mov r1,r0 ; add #4,r0 ; fmov fr1,@r0 ; fdiv ; fmov fr1,@r1` : le zéro est chargé avant le `fmul`
  de l'angle et l'adresse du vecteur reste en r1.
- **Source** : `csn_work_vec1.x = csn_work_vec1.y = 0.0f;` après le calcul de l'angle. Deux
  affectations séparées (`y = 0; x = 0;`) placent `fldi0` après le `fmul` (impasse de
  `TObjEnePackBase::update_idle` 8C0E404C, 16 octets). `y = x = 0.0f` écrit `x` avant `y`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjGrass.cpp` 8C04D7A4, premier pas
  vers le point d'apparition ; les deux pas suivants gardent deux affectations). À essayer sur 8C0E404C.

### P8.821 Ordre des paramètres déclarés : ordre d'évaluation des arguments

- **Séquence** : image `mov r14,r5` (entier) puis `fmov fr15,fr4` (flottant) avant la copie de la
  structure ; mwshc émet le flottant d'abord quand la déclaration est `(e, long turn, Vec3f p,
  float speed, float k)`. Dans `TObjEneMoja::state_chase`, le décalage 0x36C restait en registre
  (48 octets, phase 74).
- **Source** : déclarer `float entity_steer_toward_point(e, float speed, float k, long turn, Vec3f p)`
  et appeler dans cet ordre. L'ABI ne change pas (registres séparés), seul l'ordre d'évaluation suit
  la déclaration.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneMoja.cpp` 8C039A2C,
  `units/TObjGrass.cpp` 8C04DEF0). La vraie liste de paramètres de 8C044F30 reste à vérifier.

### P8.822 Membre pointeur typé contre `void *` casté : base + décalage avant l'index

- **Séquence** : image `mov.l @(0x110,this),r1 ; add #8,r1 ; mov.w motion_index,r0 ; shll2 ; shll2 ;
  add r0,r1 ; fmov @r1,fr2` ; avec `((MotionDef *)motion_table)[i].speed`, mwshc ajoute l'index puis
  `+8`.
- **Source** : déclarer le membre `MotionDef *motion_table;` et écrire `motion_table[motion_index].speed`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjGrass.cpp` 8C04DEF0, 8C04E804).

### P8.823 Retour dans un `if`/`else` : `mov #0,r0` dans le délai du `rts`

- **Séquence** : image `bf L ; … ; mov.b @(r0,r1),r0 ; rts ; exts.b r0,r0 ; L: rts ; mov #0,r0`.
- **Source** : `if (n <= 57) return table[n]; else return 0;`. `if (n > 57) return 0; return
  table[n];` inverse les blocs ; `if (…) return x; return 0;` ou une aide inline donnent
  `mov #0,r0 ; rts ; nop`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemMag.cpp` 8C07F390).

### P8.824 Prédicat inline dans une condition : booléen matérialisé (`subc`)

- **Séquence** : `tst r1,r1 ; subc r0,r0 ; add #1,r0 ; tst r0,r0 ; bt L` (le booléen `g != 0` est
  calculé puis testé).
- **Source** : `static inline long in_challenge_mode() { return challenge_mode_ctrl != 0; }` et
  `if (!in_challenge_mode() || !((unsigned long)(kind - 6) <= 1))` (8C07DE1C ; `> 1` donne `cmp/hi`
  au lieu de `cmp/hs`) ; `if (!phase_is_walking(f) && !phase_is_running(f)) r = 0;` (8C07FCAC). Le
  test direct `(f & 4)` ne matérialise rien. Voir aussi P8.800.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemMag.cpp` 8C07DE1C, 8C07FCAC).

### P8.825 Constantes hissées dans l'ordre des lectures ; décalages de sous-structure non repliés

- **Séquence** : boucle de `mag_assign_photon_blasts` (8C07FD0C) : r13 = 0x138, r12 = 0x13C,
  r11 = 0x418, r10 = 0x4C0 hissés, puis `add r11,r1 ; mov.l #0x88,r3 ; add r3,r1` (0x418 et 0x88
  ajoutés séparément).
- **Source** : `unsigned char v = m->item_data1_2; m->owner->pb.set_level(pb, v);` avec une
  sous-structure `PbState` (+0x418) et une aide inline membre `set_level(short i, unsigned char v) {
  levels[i] = v; }` (tableau à +0x88). `pb.levels[i] = …` replie 0x4A0 ; lire `v` après l'appel
  permute l'ordre des constantes hissées.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemMag.cpp` 8C07FD0C).

### P8.826 Octet passé à un paramètre `long` : double `extu.b`

- **Séquence** : `mov.b @(r0,r13),r1 ; extu.b r1,r1 ; jsr ; extu.b r1,r4`.
- **Source** : `item_pmt_get_mag(item_data1_1)` avec un paramètre déclaré `long` (ou `short`,
  `unsigned long`) ; un paramètre `unsigned char` donne un seul `extu.b`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemMag.cpp` 8C07FDA8).
### P8.840 Comparaison à constante écrite en premier : `0 == x` relit le membre

- **Séquence** : après `state_timer--;`, l'image relit le membre (`mov.l @(r0,r14),r0 ; tst r0,r0`),
  puis plus loin `cmp/pz r0`, et relit encore avant `cmp/gt` contre -300. Avec `state_timer == 0` et
  `state_timer < 0`, mwshc garde la valeur dans `r6` et ne relit pas (151 octets d'écart).
- **Source** : `if (0 == state_timer) … else if (0 > state_timer) …`. Les deux miroirs sont
  nécessaires ; l'un seul laisse 147 octets.
- **Niveau** : `-O4`, `r3ide`. **Ghidra** : rien de visible.
- **Preuve** : **prouvé** (`units/TObjEnePanarms.cpp` 8C11D380 `update_split`, trouvé par
  `tools/permute.py` en 39 essais, sous-ensemble minimal isolé à la main, phase 75).

### P8.841 Champ `short` moins un flottant : affectation composée

- **Séquence** : `mov rT,r6 ; add rK,r6` (adresse du champ) puis le calcul entier et flottant du terme,
  `mov.w @r6,r1 ; float ; fsub ; ftrc ; mov.w r0,@r6`.
- **Source** : `shell_hp -= (float)(a->atp_min + a->atp_max - dfp) * 0.2f;`. La forme explicite
  `shell_hp = (short)(long)((float)shell_hp - …)` lit le champ avant le terme (393 octets d'écart).
  Même chose avec `+=` d'un flottant rendu (`shell_hp += k;`, 8C0BEA08).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneSaver.cpp` 8C0BF2CC, 8C0BEA08).

### P8.842 Incrément écrit avant le dernier appel du corps : délai du `jsr`

- **Séquence** : `add #12,r4 ; jsr @r0 ; fadd fr12,fr14` (pas de la boucle dans le délai de
  `njAddVector`).
- **Source** : `for (float t = 0.0f; t < len;) { …; t += step; njAddVector(&p, &d); }`. Avec
  `t += step` dans l'en-tête du `for`, le délai prend `add #12,r4` et l'`fadd` suit l'appel (4 octets).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEnePanarms.cpp` 8C11BBB8 ; même forme
  dans 8C11B9D8).

### P8.843 Cas groupés qui sortent par `return` : bloc mort `bra fin` gardé

- **Séquence** : chaîne `tst ; bt fin ; cmp/eq #1 ; bt fin ; …` puis `bra défaut ; nop ; bra fin ; nop`.
- **Source** : `switch (s) { case 0: case 1: case 5: case 6: return; default: …; break; }`. Avec
  `break` dans les cas groupés, mwshc supprime le bloc mort et place le `default` juste après la chaîne.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEnePanBARA.cpp` 8C15EC14 `on_hit`).

### P8.844 Statique locale : nom ELF `nom$N` pour `@sym`

- **Fait** : une statique locale initialisée au premier passage (P4.17) produit deux symboles
  `_window$457` et `_init$458` ; `mw_compare.py` masque ces relogements tant qu'aucun `@sym` exact ne
  les nomme (`4/6 relocs checked`). Le numéro dépend du fichier : le relire après tout ajout en amont
  (liste des relogements par `compile_source` de `tools/mw_compare.py`).
- **Source** : `static float window = panarms_motion_table[4].speed;` (8C4E8E64, garde 8C4E8E68).
- **Preuve** : **prouvé** (`units/TObjEnePanarms.cpp` 8C11CAE4, 6/6 relogements vérifiés).

### P8.845 Recherche à deux meilleurs : ordre des locaux flottants et `short` (observé)

- **Séquence** : `fr15` = meilleure distance préférée (calculée la première), `fr14` = sa copie ;
  `r14` = id préféré, `r8` = id le plus proche.
- **Source** : en tête du bloc, `float near_best; float pref_best; unsigned short near_id;
  unsigned short pref_id; HitTarget *e; HitTarget *near; HitTarget *pref; long i;`, puis
  `pref_best = r; pref_best *= pref_best; near_best = pref_best;`. Les deux `short` ne suivent pas la
  règle de P8.406 (le premier déclaré prend `r8`) ; les flottants non plus (le premier déclaré prend
  `fr14`). Quatre ordres essayés, seul celui-ci correspond.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** pour ce cas (`units/TObjEneSaver.cpp` 8C0BD4CC) ;
  règle générale non établie.
### P8.860 Affectation en chaîne : une lecture, écritures de droite à gauche

- **Séquence** : `mov.l @(0x39C,rE),r1 ; mov.l r1,@(0x390,rE) ; mov.w r1,@(0x30A,rE)` (une seule
  lecture) ; `mov.w r0,@(4,r1) ; mov.w r0,@(2,r1) ; mov.w r0,@r1` (tableau mis à zéro de la fin).
- **Idiome** : `phase = requested_phase = prev_phase;` (deux affectations séparées relisent
  `prev_phase`) ; `t[0] = t[1] = t[2] = 0;` écrit `t[2]` d'abord (`t[2] = t[1] = t[0] = 0` écrit
  `t[0]` d'abord ; trois instructions séparées laissent le zéro hors de r0).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss3VoloptP02.cpp` 8C152CA8,
  8C151FAC).

### P8.861 Pointeur de champ affecté puis testé : tester la valeur de l'affectation

- **Séquence** : `jsr create ; … ; tst r0,r0 ; bt.s L ; mov.l r0,@rP ; mov.l @rP,r4 ; jsr or_flags`.
- **Idiome** : `if ((*p = TParticleCtrl_create(pt, k)) != 0) TParticleCtrl_or_flags(*p, 0x40);`.
  La forme `*p = create(); if (*p)` relit `*p` avant le test (`mov.l r0,@rP ; mov.l @rP,r4 ; tst`).
  Voisin : l'ordre de déclaration de deux pointeurs locaux (`pt` puis `p`) fixe quel `add` va dans
  le délai du `bf.s` qui suit.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss4Type1.cpp` 8C1B64D8, 8C1B67EC).

### P8.862 Boucle indice + pointeur : incrément dans la clause `for`

- **Séquence** : `jsr f ; mov r9,r4 ; add #1,r10 ; add #12,r11 ; mov #64,r0 ; cmp/gt r10,r0`.
- **Idiome** : `Vec3f *sp = tab; for (i = 0; i < 64; i++, sp++) f(this, sp);` (ou `while` avec
  `i++; sp++;`). `sp++` en fin de corps place `add #12` avant `add #1` ; `&tab[i]` change la boucle
  (somme d'adresses recalculée). Complète P8.89.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss4Type1.cpp` 8C1B67EC).

### P8.863 Seconde boucle sur les mêmes données : compteur propre `for (long j …)`

- **Séquence** : la seconde boucle prend le compteur, le masque et la valeur calculée entre les deux
  boucles dans d'autres registres que la première (r1, r5, r3 au lieu de r5, r4, r1).
- **Idiome** : `for (long j = 0; j < 4; j++)` pour la seconde boucle ; réutiliser `i` donne
  l'autre coloriage ; de nouvelles variables `b`/`j` déclarées avant la boucle aussi (16 ou 11
  octets).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss3VoloptP02.cpp` 8C155A30).

### P8.864 Valeur absolue d'une expression d'appels : macro évaluant trois fois

- **Séquence** : `jsr atan2f … jsr angle_diff_abs ; cmp/pz r0 ; bt L ; (atan2f, angle_diff_abs
  de nouveau) ; bra M ; neg r0,r0 ; L: (atan2f, angle_diff_abs une troisième fois) ; M:`.
- **Idiome** : `#define ABS(x) ((x) < 0 ? -(x) : (x))` appliquée à
  `angle_diff_abs(angle_y + 0x8000, (long)(atan2f(d.x, d.z) * 65536.0f / 6.283184f))`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss3VoloptP02.cpp` 8C154968).

### P8.865 Identifiant `unsigned short` rendu : variable et retour `unsigned short`

- **Séquence** : `mov.l =0xffff,r13 ; … mov.w @r11,r13 ; … mov r13,r0 ; rts` sans `exts.w` ni
  `extu.w`.
- **Idiome** : `unsigned short id = 0xFFFF; … id = e->id; … return id;` dans une fonction
  `unsigned short`. Un `long id` ajoute `exts.w` (même via `short`) ; `short id` charge `#-1`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss3VoloptP02.cpp` 8C154968).

### P8.866 Test de sortie `x >= k` : forme niée

- **Séquence** : `extu.w r1,r1 ; extu.w r0,r0 ; cmp/hi r1,r0 ; bf sortie` (id d'entité contre
  0x1000).
- **Idiome** : `if (!e || !(e->id < 0x1000)) break;` ; `e->id >= 0x1000` donne `cmp/hs r0,r1 ; bt`.
  Dans une condition positive (`if (e && e->id < 0x1000 && …)`), la forme directe suffit.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss3VoloptP02.cpp` 8C154848,
  8C154968).

### P8.867 Table de sauts : ordre des blocs = ordre des `case` de la source

- **Séquence** : table `mova ; mov.l @(r0,r1),r0 ; jmp @r0` dont les entrées ne croissent pas avec
  la valeur (cas 7 rangé après le cas 11 ; 32 octets d'écart dans la table seule).
- **Idiome** : écrire les `case` dans l'ordre des blocs de l'image (`0, 1, 2, 4, 5, 9, 10, 11, 7,
  12`). Même règle que P8.574 pour les chaînes de comparaisons.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss3VoloptP02.cpp` 8C1528EC).

### P8.868 Booléen matérialisé dans une condition : aide inline qui le rend

- **Séquence** : `cmp/ge r0,r1 ; bt.s L ; mov #1,r3 ; neg r0,r0 ; cmp/ge r1,r0 ; bt L ; mov #0,r3 ;
  L: tst r3,r3` ; ou `tst #2,r0 ; movt r0 ; tst r0,r0 ; bt`.
- **Idiome** : `long turn_done() { return a >= lim || a <= -lim; }` et
  `long punch_ready() { return !(flags[k] & 2); }` (aides inline de classe) appelées dans un
  `if`. Écrites en clair dans la condition, le compilateur branche sans matérialiser.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneRe7Berura.cpp` 8C0D2C58,
  8C0D3584).

### P8.869 Opérandes flottants lus avant un appel : locales avant l'appel, tirage en locale

- **Séquence** : `fmov @(20,r3),fr15 ; jsr rand ; fmov @(16,r3),fr14 ; … fdiv fr0,fr1 ;
  fmul fr15,fr1 ; fadd fr14,fr1` (registres sauvegardés fr14/fr15).
- **Idiome** : `float range = m->f[5]; float base = m->f[4]; float r = (float)rand() / 32768.0f;
  t = (short)(r * range + base);`. Sans les locales, les champs sont lus après l'appel ; sans `r`,
  `fmul fr1,fr15` (destination permutée).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss3VoloptP02.cpp` 8C1551EC).

### P8.870 Copie entière d'un global vers un champ : types `long`

- **Séquence** : `mov.l @r0,r1 ; mov.l r1,@(0x49C,r4)` (pas `fmov`).
- **Idiome** : le champ et le global sont des entiers (`long pulse_speed`, ajouté à l'angle
  `pulse_angle` dans `run_task`). Une copie `float = float` passe par `fmov`. Ghidra (`f32` dans
  `globals.csv`) se trompe de type.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss3VoloptP02.cpp` 8C1547C8,
  8C152674).

### P8.871 Écritures de globales indépendantes : l'ordre de la source fixe l'ordonnancement

- **Séquence** : adresses de trois globales chargées tôt, une lecture de champ avancée, la dernière
  écriture dans le délai d'un `bt.s`.
- **Idiome** : essayer les permutations des écritures indépendantes. Rendu de Berura :
  `active_0 = f[0] & 4; active_1 = f[1] & 4; render_obj = &fade;` (l'ordre « naturel »
  `active_0, render_obj, active_1` donne 60 octets d'écart) ; `node_index = 0; saved = 0;` avant
  `fist_point = fists`. Etat de mort de Vol Opt : champ `kind` écrit avant `mode`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneRe7Berura.cpp` 8C0D40C4,
  `units/TBoss3VoloptP02.cpp` 8C1543E0).

### P8.872 Argument `unsigned short` sans `extu.w` : paramètre `unsigned short` chez l'appelé

- **Séquence** : `mov r14,r6 ; jsr ctor` où r14 est un paramètre `unsigned short` (pas
  d'`extu.w r14,r6`).
- **Idiome** : déclarer le paramètre de l'appelé `unsigned short` (constructeur de
  `TObjVoloptCage`) ; un `long` force l'extension.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss3VoloptP02.cpp` 8C154740).

### P8.873 Table globale de structures : type réel, pas `char[]` casté

- **Séquence** : `mov.l =table,r1 ; shll2 r0 ; shll2 r0 ; add #4,r1 ; mov.l @(r0,r1),r0` (champ
  +4 ajouté à la base, puis indice) ; la forme castée `((MotionDef *)tab)[k].f` calcule
  `k * 16 + base` puis `@(4,rX)`.
- **Idiome** : `extern MotionDef berura_motion_defs[];` (même adresse que le `char[]` existant) et
  `BinModel::motions` typé `MotionEntry *` ; `model->motions[defs[k].f_0004].motion`. Voisin :
  `NjCnkObject *ob = &a->object;` pour initialiser une sous-structure (P8.780).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneRe7Berura.cpp` 8C0D1594,
  boucle des bras).

### P8.874 Quasi-correspondances de la phase 75, lot 3 (observé, non prouvé)

- `TObjEneRe7Berura_load_assets` 8C0D1594 : un seul écart, le délai du `bra` d'entrée de la boucle
  des bras reste vide dans l'image (`fmov fr0,@r1 ; bra ; nop`) ; mwshc y place l'écriture
  flottante. Essais : `for`/`while`, pointeur de bras (`&t[i]`, `t + i`, déclaré en tête),
  `i = 0` déplacé ; `permute.py` 3 000 essais sans gain.
- `TObjEneRe7Berura::state_launch_punches` 8C0D30A0 (15 octets) : dans les deux boucles qui suivent
  la création des particules, l'image met le compteur en r8 et les déplacements 0x43C/0x454 en
  r10/r11 ; mwshc l'inverse. Essais : compteur `j` partagé, déclarations en tête dans les deux
  ordres, création dans une aide inline (pire) ; `permute.py` 3 000 essais : 14 octets (variante
  `_t123` non naturelle).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé, non prouvé** (8C0D1594, 8C0D30A0).
### P8.880 Mise à jour d'un champ : `x += a + b` contre `x = a + b + x`

- **Séquence** : image `fmov @rC,frS ; fmul ... ; fadd frT,frS ; fadd frX,frS ; fmov frS,@rC`
  (somme dans le registre du premier terme, le champ ajouté en dernier). `x = a + b + x` donne la
  même suite d'opérations mais d'autres registres (somme dans le registre de `x`).
- **Idiome** : `e->target.x += dz * s + dx * 2.0f;`, `e->center.y += e->y + e->bob;`.
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : `x = a + b + x`. **Preuve** :
  `tests/mwshc/units/TObjEneBm5Wolf.cpp` 8C061700, `tests/mwshc/units/TObjEneBalClawClaw.cpp`
  8C125298, 8C127E54 (la forme `x = ... + x` laisse 17 à 21 octets d'écart).

### P8.881 `switch (step)` : un `case` vide de plus donne la table de sauts

- **Séquence** : image `mov #5,r0 ; cmp/gt r0,r5 ; ... ; shll2 r5 ; mova ; mov.l @(r0,r5),r0 ; jmp`
  (table de six entrées, 1 et 2 vers la sortie) pour un état à cas 0, 3, 4, 5. Avec ces quatre cas
  seuls, mwshc rend une chaîne `tst ; cmp/eq #3 ; cmp/eq #4 ; cmp/eq #5` (P8.86 des autres états).
- **Idiome** : ajouter `case 1: break;` (ou `case 2:`) au `switch`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : `tests/mwshc/units/TObjEneBm5Wolf.cpp` 8C064930
  (`state_dying`) ; même effet sur 8C0629F8 (écart restant ailleurs, P8.885).

### P8.882 Même constante écrite dans les deux branches : deux littéraux

- **Séquence** : `bf autre ; mova L1 ; ... @(24,r15) ; mova L2 ; ... @(32,r15) ; bra suite` puis un
  îlot, puis la branche `else` avec ses propres `mova L3/L4` (L2 et L4 valent tous deux -10.0).
- **Idiome** : `if (c) { d.x = 12.0f; d.z = -10.0f; } else { d.x = -12.0f; d.z = -10.0f; }`. Le
  ternaire ou l'écriture commune après le `if` donnent un seul littéral (12 et 8 octets de moins).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : `tests/mwshc/units/TObjEneBm5Wolf.cpp` 8C064930.

### P8.883 Locale morte initialisée par un champ : chargement en tête et appel gardé

- **Séquence** : `fmov @(champ),fr1` dans le prologue, avant le `switch`, puis dans un cas un
  `jsr` dont le résultat `fr0` n'est jamais rangé ; la comparaison d'un autre cas lit `fr1`.
- **Idiome** : `float radius = e->f_0450;` en tête, `radius = chord_to_radius(0x200, 1.6f);` dans
  le cas 4, `if (e->target_dist < radius)` dans le cas 3 (la valeur calculée est perdue).
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : appel sans affectation. **Preuve** : séquence
  reproduite dans `tests/mwshc/units/TObjEneBm5Wolf.cpp` 8C063E68 (prologue et cas 4 identiques ;
  écart restant dans la visée, P8.885).

### P8.884 Angles rendus dans une structure `{x, y, z}` : trou de 4 octets

- **Séquence** : cadre `add #-12,r15`, `vec3_to_angles_bams(&n, r15+0, r15+8)`, puis
  `mov.l @(8,r15),r5` (rotation Z) et `mov.l @r15,r5` (rotation X).
- **Idiome** : `struct Angle3 { long x, y, z; } rot; vec3_to_angles_bams(&n, &rot.x, &rot.z);`.
  Deux `long` séparés donnent un cadre de 8 octets.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : `tests/mwshc/units/TObjEneBm5Wolf.cpp` 8C064DA8.

### P8.885 `atan2f` sur la cible : ordre des chargements (observé, non résolu)

- **Séquence** : image `fmov @(pos.z),fr1 ; fldi0 ; mov.l @(0x3AC),r3 ; fadd ; mov r3,r1 ;
  add #60,r1 ; add #68,r3 ; fmov @r1,fr4 ; fmov @r3,fr5 ; fsub fr15,fr4 ; jsr atan2f ; fsub fr1,fr5`
  (x de la cible d'abord). mwshc charge le pointeur de la cible avant `pos.z`, puis z avant x.
- **Essais** : aide inline à deux locales `x`, `z` ; `Vec3f` locale ; `dx`/`dz` en locales (dans les
  deux ordres) ; résultat d'`atan2f` en locale ; pointeur `Vec3f *to` en paramètre (pire : pointeur
  calculé avant `njSin`). Écart constant : 27 octets (8C062018, 8C063E68), 8 octets (8C06219C,
  8C0629F8). `permute.py` sur 8C062018 : voir docs/178-units-72-lot4.md.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé, non prouvé** (8C062018, 8C06219C, 8C0629F8,
  8C063E68).

### P8.900 Parcours récursif déplié une fois : `F` hors ligne et niveau inline explicite

- **Séquence** : `TItemList_find_entry_by_id` (8C16990C) et neuf parcours voisins : une boucle sur les
  enfants, puis une seconde boucle emboîtée sur les petits-enfants, et `jsr` vers elle-même aux
  feuilles. Les copies diffèrent par les registres : au premier niveau `c` (enfant) puis `ok`, au
  second niveau `ok` reçoit le registre le plus bas. Les fonctions de `TPlyItem` qui parcourent
  la racine ont un seul niveau et un `jsr` vers `F`.
- **Source** : `F` hors ligne (locales `TItemList *c; long ok;` en tête, `long k = m_name ==
  TItemList_name; if (k && all_parents…()) ok = 1;`), qui appelle une copie `inline` explicite du
  même niveau (locales `long ok; TItemList *c;`), laquelle rappelle `F`. Les fonctions de
  `TPlyItem` déplient une troisième copie naturelle (`if (is_valid_list())`, `c->get_item()`).
  `#pragma inline_depth(3)` en tête du fichier (sous-objet à trois niveaux de constructeurs).
  Sans copie explicite, `F` n'est pas dépliée en elle-même ou l'est deux fois (`inline_depth(2)`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TPlyItem.cpp`, dix parcours et
  leurs enveloppes, phase 76).

### P8.901 Accesseur inline rendant 0 ou un membre : `if (!x) return 0; return m;`

- **Séquence** : `jsr all_parents… ; tst r0,r0 ; bf L ; bra M ; mov #0,r3 ; L: mov.l @(32,r14),r3 ;
  M:`. `if (x) return m; return 0;` inverse les blocs ; le ternaire `x ? m : 0` donne le bon sens
  mais change les registres d'une fonction voisine (`swap_items`).
- **Source** : `TItem *get_item() { if (!m_item->all_parents…()) return 0; return m_item; }`.
  La forme hors ligne de `item_list.cpp` (8C1698EC) reste `if (…) return m_item; return 0;`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TPlyItem.cpp` 8C16B234 et les
  parcours).

### P8.902 Élément d'un tableau membre par accesseur : index avant le décalage

- **Séquence** : image `exts.b ; shll2 ; add r0,r3 ; mov.l r1,@(4,r3)` (état de l'emplacement) et
  `shll2 ; shll2 ; add r0,r4 ; add #40,r4 ; add #4,r4` (position du point) ; l'écriture directe
  `search->slots[i].state` donne `add #4` puis `mov.l @(r0,r5)`.
- **Source** : accesseurs `SearchSlot *slot(long i) { return &slots[i]; }`, `SearchHit *hit(long i)
  { return &hits[i]; }`, `ItemEntry1C *entry(long i)` ; décrément borné `void release() { if
  (--count < 0) count = 0; }` (pointeur gardé). Voisin de P8.68.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TPlyItem.cpp` 8C16BC58, 8C16BCCC,
  8C16BD4C, 8C16BEAC, 8C16BF20).

### P8.903 Résultat d'un appel en `switch` : `case 0: return;` et case vide

- **Séquence** : `jsr update ; tst r0,r0 ; bt fin ; cmp/eq #1,r0 ; bt A ; cmp/eq #2,r0 ; bt B ; bra
  suite ; nop ; bra fin ; nop`, puis `m_flags |= 1` en `suite`.
- **Source** : `switch (r) { case 0: return; case 1: … break; case 2: … break; } m_flags |= 1;`.
  Sans `case 2: break;` (cas vide de `TItemDropFromData`), le `cmp/eq #2` disparaît.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TPlyItem.cpp` 8C16BCCC, 8C16BF20,
  8C16C0BC).

### P8.904 Constructeur gardé appelé : `#pragma auto_inline off` autour de sa définition

- **Séquence** : `new TItemDropFromPlayer(…)` et le constructeur de base `TItemDropTask` restent des
  `jsr` dans l'image ; mwshc les déplie (fonction de 600 octets au lieu de 180).
- **Source** : `#pragma auto_inline off` … `reset` autour des deux constructeurs (P8.113). Une
  méthode appelée ailleurs mais dépliée dans un constructeur (`setup_ring`) : définition hors ligne
  sous `auto_inline off` et copie `inline` explicite (P3.15).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TPlyItem.cpp` 8C16B774, 8C16B85C,
  8C16BD4C, 8C16C114, 8C16C190, 8C16C24C ; `units/TQuestVmDownLoadServer.cpp` 8C22C4F0, 8C22C500).

### P8.905 `return` anticipé dans un constructeur : sortie dupliquée

- **Séquence** : constructeur à `this` en pile (P3.5) : `or #1,r0 ; mov.w r0,@(4,r1) ; bra fin ;
  mov.l @r15,r0`, puis l'autre branche et un second `mov.l @r15,r0`.
- **Source** : `if (char_file_save_after_item_drop()) { m_flags |= 1; return; } vmu_save_pending =
  1;` ; la forme `if … else` n'a qu'une sortie (2 octets de moins).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TPlyItem.cpp` 8C16BD4C).

### P8.906 Troisième argument constant dans le délai : paramètre oublié par l'export

- **Séquence** : `mov r15,r4 ; mov.l @rK,r5 ; mov.l lit(f),r0 ; jsr @r0 ; mov #0,r6`.
  L'export Ghidra montre `item_dll_compare_ex(buf, key)` sans le troisième argument.
- **Source** : `item_dll_compare_ex(&d, item_match_key, 0)`. **Lecture** : un `mov #k,r6` dans le
  délai d'un `jsr` est un argument, même quand l'appelé (`jmp` de table) ne le lit pas.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TPlyItem.cpp` 8C169B10, 8C16A8A4).

### P8.907 Retour `long` passé à un paramètre `long` : cast `short` explicite

- **Séquence** : `jsr slot 30 ; … ; exts.w r0,r5 ; jsr get_equipped_item`.
- **Source** : `virtual long get_equip_slot();` et `get_equipped_item(eq, (short)it->get_equip_slot())`
  avec un paramètre `long`. Un paramètre `short` (ou un retour `short`) donne `mov r0,r5`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TPlyItem.cpp` 8C169D24, 8C16AA60).

### P8.908 Octet lu par indice : pointeur local typé

- **Séquence** : CRC-32 : `mov r7,r0 ; mov.b @(r0,r4),r0` (indice en r0, base r4) ;
  `((unsigned char *)p)[i]` donne `mov r4,r0 ; mov.b @(r0,r7)`.
- **Source** : `unsigned char *b = (unsigned char *)p; … crc ^= b[i];`. Une copie dépliée de la même
  boucle (8C22D9CC) garde un écart de 10 octets (indices i/j permutés) : non résolu.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TQuestVmDownLoadServer.cpp`
  8C22D984) ; **observé** pour 8C22D9CC.

### P8.909 Test de bit matérialisé par `subc` : prédicat inline `(flags & m) != 0`

- **Séquence** : `mov.l @(48,r14),r0 ; and #1,r0 ; tst r0,r0 ; subc r1,r1 ; add #1,r1 ; tst r1,r1 ;
  bt`, trois fois avec r1, r12, r13 (`TAdRicoRing::run_task`).
- **Source** : `long has_flag(unsigned long m) { return (ring_flags & m) != 0; }` et `if
  (has_flag(1))`. Écrit `if (ring_flags & 1)`, mwshc branche sur le `tst`. Voisin de P8.824.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TQuestVmDownLoadServer.cpp`
  8C22C88C) ; les fondus 8C22CD70/8C22CE04 l'utilisent mais gardent r5/r6 permutés.
### P8.920 Indice de table d'états : ternaire à branches identiques (`cmp/pz` mort)

- **Séquence** : `mov.l r5,@(r0,r14) ; mov.l @(r0,r14),r5 ; cmp/pz r5 ; mov #24,r0 ; mul.l r0,r5` puis
  la copie du triplet et `__ptmf_test`, sans branche sur T.
- **Source** : `ai_state = s; SlimeFunc f = table[ai_state >= 0 ? ai_state : ai_state].enter;`. Les
  formes `(void)(ai_state >= 0)`, `if (ai_state < 0) {}` et `(void)(s >= 0 && s < 15)` sont supprimées
  ou gardent une branche (essais en docs/179). Le pliage des deux branches identiques arrive après le
  choix du test : `cmp/pz` reste.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneSlimeOne.cpp` 8C0F8E48, et ses
  dépliages 8C0F8F2C, 8C0F8F84, 8C0F9050, 8C0F91D8 et suivants). Piste pour le `cmp/pz r4` seul de
  8C09BF70 (P8.438).

### P8.921 Test de pointeur de membre ignoré : `(void)(f != 0);`

- **Séquence** : copie du triplet sur la pile, `jsr __ptmf_test`, puis directement `jsr __ptmf_scall`
  sans `tst r0,r0`.
- **Source** : `SlimeFunc f = table[i].update; (void)(f != 0); (this->*f)();`. Sans la ligne `(void)`,
  ni `__ptmf_test` ni la copie n'apparaissent ; avec `if (f)`, une branche suit le test (P4.23).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneSlimeOne.cpp` 8C0F8BB0,
  8C0F8E48).

### P8.922 Aides inline : un seul niveau de dépliage (drapeaux à 1 puis 0)

- **Séquence** : `mov #1,r3 ; … cmp/eq #11,r0 ; bt.s L ; mov r3,r1 ; cmp/eq #12,r0 ; bt L ; mov #0,r1 ;
  L: tst r1,r1 ; bf M ; cmp/eq #13,r0 ; bt M ; mov #0,r3 ; M: tst r3,r3`.
- **Source** : une seule aide `long is_inactive() { long r = 1; long h = 1; if (s != 11 && s != 12)
  h = 0; if (!h && s != 13) r = 0; return r; }`. Deux aides imbriquées (`is_inactive` qui appelle
  `is_reacting`) laissent un `jsr` vers la seconde : mwshc ne déplie qu'un niveau (même constat que
  le changement d'état de Panarms, docs/178).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneSlimeOne.cpp` 8C0FB53C). Dans
  8C0FBB18 (même aide), r1/r3 et r3/r4 restent permutés (3 octets, permute.py sans gain).

### P8.923 Argument flottant calculé en dernier : paramètre flottant en tête

- **Séquence** : les pointeurs en r5/r6 d'abord, la division du flottant (fr4) dans le délai du `jsr`,
  et la constante de la comparaison précédente relue par `mova` (pas de CSE avec le diviseur).
- **Source** : `void draw_segment(float t, Vec3f *a, Vec3f *b);` appelé `draw_segment(f / 7.0f, &p->pos,
  &pos)`. Avec le flottant en dernier paramètre, la division est faite avant les pointeurs et la
  constante 7.0 est partagée (12 octets de moins). Confirme P8.821 pour une méthode et un flottant.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneSlimeOne.cpp` 8C0FBE08, 8C0FC010).

### P8.924 Copie de vecteur puis ajouts : `m = *a; m.x += k*d.x`

- **Séquence** : `mov.l @r14,r0 ; mov.l r0,@r4 ; mov.l @(4,r14),r1 ; …` (copie entière vers la locale),
  puis `fmul` et `fadd` lus depuis la locale.
- **Source** : `m = *a; m.x += k * d.x; m.y += k * d.y + -0.5f; m.z += k * d.z;`. La forme
  `m.x = k * d.x + a->x` lit `a` en flottant et donne 28 octets de moins.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneSlimeOne.cpp` 8C0FC010).

### P8.925 Bornes d'un intervalle en locales : haute puis basse

- **Séquence** : `fmov @(pos.y),fr3 ; fmov @(portée),fr0 ; fmov fr3,fr2 ; fadd fr0,fr2 ; … fsub fr1,fr3 ;
  fcmp/gt fr0,fr3 ; bt.s fin ; fadd fr1,fr2 ; fcmp/gt fr2,fr0`.
- **Source** : `float hi = p->pos.y + p->attack_range + 5.0f; float lo = p->pos.y - 5.0f;
  if (lo <= c.y && c.y <= hi && …)`. L'expression directe calcule la borne basse d'abord ; une aide
  inline `between(v, lo, hi)` allonge le code.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneSlimeOne.cpp` 8C0FBC2C).

### P8.926 Changement de signe écrit `x *= -1` : `mul.l` par -1

- **Séquence** : `mov #-1,r0 ; mul.l r0,r12 ; sts macl,r12` (entier) ou `fmul` par une constante -1.0
  (flottant), au lieu de `neg` / `fneg`.
- **Source** : `step *= -1;`, `off *= -1;`, `turn_speed *= -1;`, `a *= -1.0f;` (la forme `x = -x` n'a pas été essayée ici).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEnePanarms.cpp` 8C11C3D4,
  `units/TObjEneSlimeOne.cpp` 8C0FA068, 8C0F9894).

### P8.927 Copie `center = pos` suivie de mises à zéro : ordonnancement (observé, non résolu)

- **Séquence** : image `mov r14,r4 ; add #60,r4 ; mov.l 0x324,r0 ; mov r14,r5 ; mov.l @r4,r3 ; add r0,r5 ;
  …` (copie entière), puis `fldi0` et les trois `fmov fr0,@(velocity)`. mwshc prépare l'adresse de
  `velocity.z` et `fldi0` pendant la copie (registres r6/r7) : 34 à 72 octets d'écart.
- **Essais** : chaîne `velocity.x = velocity.y = velocity.z`, trois affectations z, y, x, pointeur local
  `Vec3f *c = &center`, copie depuis le pointeur `p` de la copie précédente, zéro en locale ;
  permute.py 3 002 essais sans gain (8C11AEAC).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé, non prouvé** (8C0F88D0, 8C11AEAC).
### P8.940 Paquet à constructeurs inline emboîtés : en-têtes `0x1A`, `0x3D` puis le vrai type

- **Séquence** : `mov #26,r0 ; mov.b r0,@r15 ; mov #1 ; mov.b @(1,r15)`, puis `mov #61 ; mov.b r0,@r15 ;
  mov.b #1,@(1,r15)`, la mise à zéro des champs, puis le vrai type (`mov #64` / `mov #66`, taille 4 / 3).
  Les trois en-têtes sont écrits dans la pile l'un après l'autre.
- **Idiome** : `struct PktSub { PktSub() { cmd = 0x1A; size = 1; } }`, `struct PktXZ : PktSub {
  PktXZ() { cmd = 0x3D; size = 1; z = 0.0f; x = 0.0f; } }`, `struct Pkt6x40 : PktXZ { Pkt6x40() {
  flags = 0; cmd = 0x40; size = 4; } }` ; `Pkt6x40 p;` en tête de fonction. Sous
  `#pragma inline_depth(2)` le troisième niveau reste un appel (`1/2 relocs`) : il faut
  `inline_depth(4)`.
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : octets écrits plusieurs fois au même endroit.
  **Preuve** : `tests/mwshc/units/TNpcPlayer.cpp` 8C10DA4C, 8C10DAE4.

### P8.941 `switch (phase_entered)` à cas vides `-1` et `2` : chaîne `cmp/eq #-1 ; tst ; cmp/eq #1 ; cmp/eq #2`

- **Séquence** : `mov.l @(0x398),r0 ; cmp/eq #-1,r0 ; bt fin ; tst r0,r0 ; bt cas0 ; cmp/eq #1,r0 ; bt
  cas1 ; cmp/eq #2,r0 ; bt fin ; bra fin ; nop`, le corps du cas 0 tombe dans celui du cas 1.
- **Idiome** : `switch (phase_entered) { case 0: phase_entered = 1; case 1: …; break; case -1: break;
  case 2: break; }`. Sans `case -1` la chaîne commence par `tst` ; des `return` dans un `if/else if`
  ajoutent des `bra fin ; nop`. Un cas `-1` qui a du code s'écrit en dernier (P8.364).
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : `if (s != -1) { if (s == 0) … else if (s != 1)
  return; … }`. **Preuve** : `tests/mwshc/units/TBoss3VoloptCore.cpp` 8C139DE0, 8C13B558, 8C13B698.

### P8.942 Gel décompté dans `run_task` : `if (…) { …; return; }` donne `bra fin ; nop`

- **Séquence** : `cmp/pl r1 ; bt.s fin ; mov.l r1,@(r0,r14)` puis la remise à zéro du gel et
  `mov.l r1,@(52,r14) ; bra fin ; nop` (écriture des drapeaux hors du délai).
- **Idiome** : `if (flags & 0x4000) { if (!((t = t - 1) > 0)) end_freeze(); return; }` suivi du reste
  de la tâche hors `else`. La forme `if … else if … else` place l'écriture dans le délai (2 octets de
  moins, puis tout le pool décalé).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : `tests/mwshc/units/TBoss3VoloptCore.cpp` 8C138750,
  8C13AD84 (variante de P8.112).

### P8.943 Littéral = adresse d'un élément de tableau : symbole propre à l'élément

- **Séquence** : `mov.l lit,r5` où `lit` vaut `base + 12` (8C31B52C dans une table de 8C31B520), puis
  `mov.l @r5` / `@(4,r5)` / `@(8,r5)`. Déclarer la table et écrire `table[1]` donne `mov.l lit(base),r5 ;
  add #12,r5` (2 octets de plus). Même cas pour une matrice `float v[2][3]` dont la ligne 1 est
  chargée par son propre littéral (8C4EA6B8).
- **Idiome** : une globale distincte par élément lu (`extern Vec3f npc_leader_offset;` à 8C31B52C ;
  `volopt_camera_view1[3]` et `volopt_camera_dir1[3]`).
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : `table[1][0]` ou `view[1][0]`. **Preuve** :
  `tests/mwshc/units/TNpcPlayer.cpp` 8C10E98C ; `tests/mwshc/units/TBoss3VoloptCore.cpp` 8C138808.

### P8.944 Argument égal à un paramètre déjà en registre : `jsr ; nop` sans chargement

- **Séquence** : dans un `switch (k)`, `jsr use_tool ; nop` (r5 non écrit) alors qu'un autre appel du
  même cas fait `jsr cast ; mov #15,r5`.
- **Idiome** : passer la variable (`use_tool(n, k)`), pas la constante du cas (`use_tool(n, 0)`) : mwshc
  ne sait pas que `k` vaut 0 et recharge `mov #0,r5`.
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : constante du cas. **Preuve** :
  `tests/mwshc/units/TNpcPlayer.cpp` 8C111260.

### P8.945 Table de sauts 0..8 puis test séparé de 16 (observé, non résolu)

- **Séquence** : `mov r5,r1 ; mov #8,r0 ; cmp/hi r0,r1 ; bt T16 ; cmp/pz r1 ; bf fin ; shll2 ; mova ;
  jmp` (entrées 3..7 vers la sortie), `T16: cmp/eq #16,r0 ; bt cas16 ; rts`, le corps du cas 16 en fin.
- **Essais** : `switch` signé ou non signé à cas 0, 1, 2, 8, 16 (chaîne), avec cas vides 3..7 (table
  0..16), `if (m < 9) switch … else if (m == 16)`, `default:` en tête ou en fin (table 0..8 mais test de
  16 mal placé, 204 octets).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé, non prouvé** (8C110E3C `TNpcPlayer_set_mode`).
### P8.960 Prédicat inline à retours anticipés : `return 0` puis `return 1`

- **Séquence** : `fcmp/gt fr0,fr1 ; bf L ; bra J ; mov #0,r0 ; L: … jsr njSin ; … jsr njCos ; …
  fadd ; jsr njCos ; … fcmp/gt fr15,fr0 ; bf M ; bra J ; mov #0,r0 ; M: mov #1,r0 ; J: tst r0,r0`.
  Le produit scalaire est entièrement calculé (fr15) avant l'appel `njCos(0x1E00)`.
- **Idiome** : aide inline de classe `long can_lunge() { if (target_distance > 25.0f) return 0;
  if (njCos(0x1E00) > facing()) return 0; return 1; }`. `return a && b` matérialise le booléen dans
  un registre sauvegardé (r13) ; `float d = …; return d >= njCos(…) ? 1 : 0;` déplace les blocs.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneMe3Shinowa.cpp` 8C0D5DD4).

### P8.961 Deux compteurs initialisés ensemble : `for (j = i = 0; …)`

- **Séquence** : `mov #0,r13 ; … bra test ; mov r13,r12` (i en r13, j copié de i dans le délai du
  `bra` d'entrée) ; `j++` dans un `bf.s` du corps.
- **Idiome** : `for (j = i = 0; i < 5; i++) if (orbit_slot != i) get_or_create_mirage(j++)->sync(i);`.
  `j = 0;` puis `for (i = 0; …)` échange r12 et r13.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneMe3Shinowa.cpp` 8C0D82FC).

### P8.962 `#pragma inline_depth(2)` : deux niveaux dépliés, le troisième appelé

- **Séquence** : dans `state_toggle_fade` 8C0D85F8, `split_on_hit()` (niveau 1) et la boucle de
  `fill_mirage_slots()` (niveau 2) sont dépliées, mais `get_or_create_mirage()` (niveau 3) reste un
  `jsr`. De même `update_edit_mode` 8C0D7AF8 déplie `init_variant()` et son prédicat `is_rare()`
  (booléen `subc` en r13), et `can_lunge()` déplie `facing()` (P8.960).
- **Idiome** : `#pragma inline_depth(2)` en tête du fichier. Sans lui (profondeur par défaut),
  l'aide du niveau 2 est appelée ; il faut alors écrire son corps à la main. Le réglage peut changer
  en cours de fichier : `units/TPlayerBattleCtrl.cpp` le pose avant le constructeur
  `BattlePlayerBackup` 8C24EEB0 (`data.clear_entries()` puis `entries[i].clear()` dépliés) et revient
  à `inline_depth(1)` ensuite (P8.964). Complète P8.783.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneMe3Shinowa.cpp` 8C0D5DD4,
  8C0D7AF8, 8C0D85F8 ; `units/TPlayerBattleCtrl.cpp` 8C24EEB0).

### P8.963 Arguments `short` d'un champ : `short` sans extension, `long` avec `exts.w`

- **Séquence** : `mov.w @(32,rE),r1 ; add rI,r1 ; add #1,r1` (deuxième argument, sans extension) et
  `mov.w @(48,rE),r3 ; exts.w r3,r6 ; add rI,r6 ; add #1,r6` (troisième).
- **Idiome** : prototype `TObjEneMe3ShinowaMirage_create(Real *r, short a, long b)` ; appel
  `create(this, f_0020 + i + 1, (short)f_0030 + i + 1)` avec `f_0030` `unsigned short`. Deux
  paramètres `long` étendent les deux champs ; deux `short` n'étendent rien.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneMe3Shinowa.cpp` 8C0D8148,
  8C0D8268, 8C0D82FC).

### P8.964 Récursion dépliée d'un niveau avec prédicat inline : deux niveaux écrits, `auto_inline off`

- **Séquence** : `battle_destroy_dead_spots` 8C24FB54 : deux boucles imbriquées sur `m_down` /
  `m_next`, test `cmp/eq ; movt ; tst` du nom `TDeadSpot` à chaque niveau, puis `jsr` vers
  elle-même au second niveau.
- **Idiome** : `static inline long is_dead_spot(TObject *o)`, deux niveaux écrits à la main, et
  `#pragma auto_inline off` autour de la fonction (puis `#pragma auto_inline reset`). Avec
  l'auto-inline, la récursion se déplie encore une fois (profondeur 2) ou le prédicat du niveau
  déplié reste appelé (profondeur 1) ; une macro au lieu de l'aide perd le `movt`. Voir P8.782.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TPlayerBattleCtrl.cpp` 8C24FB54).

### P8.965 `return` explicite après une aide inline : écriture avant `rts ; nop`

- **Séquence** : `mov #0,r1 ; mov.l r1,@(r0,r3) ; rts ; nop` dans la branche « minuterie non
  nulle » de `sub6x78_handler` 8C24D734 (au lieu de l'écriture dans le délai du `rts`).
- **Idiome** : `if (get_timer(id)) { set_timer(id, 0); return; } set_timer(id, 300);` avec
  `set_timer` inline (`if (!(id >= 12)) timers[id] = v;`, qui donne `cmp/hs ; bt`, P8.866).
  Le `if/else` sans `return` place l'écriture dans le délai.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TPlayerBattleCtrl.cpp` 8C24D734).

### P8.966 Retour anticipé `void` gardé à part (observé, non résolu)

- **Séquence** : `hot_eye_line_record_target` 8C24D6DC : `cmp/hs r0,r6 ; bf L ; rts ; nop ; L:`
  (cible >= 12), alors que les deux tests précédents sautent vers le `rts` final.
- **Essais** : `if (a == 0xFFFF || b >= 12) return; if (a >= 12) return;` ; trois `if … return;` ;
  `if (a != 0xFFFF && !(b >= 12)) { if (a < 12) {…} else return; }` (bonne taille, corps placé avant) ;
  `!(a >= 12)`. `permute.py` (3 min) : 31 → 20 octets.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé, non prouvé** (8C24D6DC, `// near`).

### P8.980 `return;` en fin de branche `then` d'un `if`/`else` : `bra fin ; nop`

- **Séquence** : `TBoss4Type3::update` 8C1B89CC : la branche des actions 2 et 3 finit par
  `fmov fr0,@r14 ; bra fin ; nop` ; sans `return`, mwshc remplit le délai (`bra fin ; fmov fr0,@r14`).
- **Idiome** : `if (a == 2 || a == 3) { if ((x += 0.1f) > 1.0f) x = 1.0f; return; } else { … }`.
  Variante de P8.172 : le `return` explicite empêche le remplissage du délai du `bra`.
- **Ghidra** : aucune trace ; seul le `nop` du délai l'indique.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : `units/TBoss4Type3.cpp` 8C1B89CC (essai : sans `return`,
  191 octets d'écart).

### P8.981 Écriture puis test d'un `unsigned short` sans relecture : aide inline à paramètre `u16`

- **Séquence** : `mov r0,r1 ; mov r3,r0 ; mov.w r1,@(r0,r14) ; extu.w r1,r0 ; cmp/eq #15,r0` (le test
  porte sur le registre écrit, sans `mov.w @(r0,r14)`).
- **Idiome** : `static inline void set_slot_id(unsigned short *d, unsigned short id) { *d = id; if (id ==
  15) *d = 0xFFFF; }`, appelée `set_slot_id(&target_player_id, v >> 23 & 15)`. Écrit en ligne,
  `target_player_id = v >> 23 & 15; if (target_player_id == 15)` relit le champ ; une locale
  `unsigned short id` donne le bon test mais d'autres registres (r3 au lieu de r1).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : `units/TBoss4Type3.cpp` 8C1B8AEC.

### P8.982 `if ((*p = f()) != 0)` : test du résultat dans r0, écriture dans le délai

- **Séquence** : `jsr f ; … ; tst r0,r0 ; bt.s L ; mov.l r0,@r14 ; mov.l @r14,r4 ; jsr g`.
- **Idiome** : `if ((*e = TParticleCtrl_create(p, k)) != 0) TParticleCtrl_or_flags(*e, 0x40);`.
  `*e = f(); if (*e)` relit `@r14` avant le test (`mov.l r0,@r14 ; mov.l @r14,r4 ; tst r4,r4`).
- **Ghidra** : `p = f(); *pp = p; if (p != 0) g(*pp);`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : `units/TBoss4Type3.cpp` 8C1BABD0 (`update_capture`).

### P8.983 Deux points de sortie de `njCalcPoint` : un tableau `Vec3f seg[2]`

- **Séquence** : `mov r15,r11 ; add #24,r11` gardé en registre sauvegardé (r11 empilé au prologue)
  entre le second `njCalcPoint` et l'appel virtuel qui reçoit les deux points.
- **Idiome** : `Vec3f seg[2]; njCalcPoint(0, &pt[0], &seg[0]); njCalcPoint(0, &pt[1], &seg[1]);
  trace->add_segment(&seg[0], &seg[1]);`. Deux locales `Vec3f a, b;` recalculent `sp+24` et
  n'empilent pas r11.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : `units/TBoss4Type3.cpp` 8C1B98A0.

### P8.984 Deux compteurs de boucle déclarés ensemble : `long i, sh; for (i = 0, sh = 0; …)`

- **Séquence** : `TBoss4Type3::update_8C1B8EC4` 8C1B8EC4 : `neg r7,r4` (décalage en r7), compteur en
  r6 (`add #1,r6 ; add #8,r7 ; cmp/gt r6,r11`).
- **Idiome** : `long i, sh; for (i = 0, sh = 0; i < 3; i++, sh += 8) { long t = target >> sh & 0xFF;
  c[i] = color >> sh & 0xFF; … }`. `long sh = 0; for (long i = 0; …)` inverse r6 et r7 ; le calcul de
  `t` doit aussi précéder celui de `c[i]` (indice de `permute.py`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : `units/TBoss4Type3.cpp` 8C1B8EC4 (essais : quatre autres
  déclarations, 3 à 8 octets d'écart).

### P8.985 Adresse au milieu d'une table de données : littéral propre, pas `base + k`

- **Séquence** : `mov.l lit(8C332E9C),r5` sans `add #12,r5` ; la table commence en 8C332E90.
- **Idiome** : une globale distincte (`extern Vec3f darkfalz_demo_spawn_pos_b;` avec `@sym 8C332E9C`) ;
  `&tab[1]` d'un `extern Vec3f tab[2]` donne `mov.l lit(tab) ; add #12`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : `units/TBoss4Type3.cpp` 8C1B75B4 (`enter_demo5`).

### P8.986 Erreur sortie après le chemin normal : `if (n != ERR) {…} else { s = X; return; }`

- **Séquence** : `cmp/eq r0,r3 ; bt L ; (ajouts) ; bra suite ; … L: mov #21,r1 ; bra fin ; mov.l
  r1,@(r0,r14)`, trois fois (une par fichier).
- **Idiome** : `if (n != 0xFFFFFF00) { total += n; part = n; } else { state = 0x15; return; }`. La forme
  `if (n == ERR) { state = 0x15; return; }` place le bloc d'erreur en ligne (`bf`).
- **Ghidra** : `if (n == ERR) state = 0x15;` puis les ajouts (le retour se lit dans le `bra fin`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : `units/TQuestVmDownLoadServer.cpp` 8C22DDF0.

### P8.987 `new` dans une aide inline : `heap_alloc` appelé, code écrit deux fois

- **Séquence** : l'image appelle `THeap::heap_alloc` (`mov.l lit(obj_heap) ; mov.l lit(taille),r5 ;
  mov.l @r0,r4`) dans deux fonctions qui créent les mêmes trois objets ; une aide inline qui contient
  les `new` donne `mov.l lit(taille),r4 ; jsr` (l'`operator new` inline n'est plus déplié : un niveau
  de trop, P3.9).
- **Idiome** : écrire le bloc (`scene_render_enabled = 0; … new TAdQuestVM(this); new TAdTitle(this,
  2); new TAdBack(this);`) dans chacune des fonctions.
- **Niveau** : `-O4`, `r3ide`, `inline_depth` par défaut. **Preuve** : `units/TQuestVmDownLoadServer.cpp`
  8C22DFC0 et 8C22E104.

### P8.988 Argument en pile évalué après un argument registre calculé (observé, non résolu)

- **Séquence** : `TBoss4Type3::run_task` 8C1B7F50, appel de `MotionPointTable::fill(obj, motion, nodes,
  0)` : l'image calcule `motion` (r6, avec `dat_model` en r5) puis `mov.l r1,@-r15` ; mwshc empile le 0
  d'abord et garde `dat_model` en r12 (61 octets d'écart).
- **Essais** : locales pour `dat_model` et le mouvement, ordre du fichier (fonction à sa place
  d'adresse), `permute.py` (2 430 essais) : aucun gain.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé, non prouvé** (8C1B7F50, `// near`).
### P8.1000 Boucle sur les enfants dans un état : méthode courte dépliée, pas boucle écrite

- **Séquence** : dans `state_teleport_in` 8C0C9E30, `v97() ; v100()` puis une boucle
  `get_entity_by_id(child_entity_ids[i])` / `make_intangible()`. L'image met le compteur en `r10` et
  le déplacement `0x400` en `r13` ; les autres boucles de la fonction gardent le compteur en `r10`.
- **Idiome** : appeler la méthode `make_intangible_with_bits()` (8C0C9910, 88 octets, définie plus
  haut dans le fichier) : l'auto-inline la déplie avec sa propre locale. Écrite à la main, la boucle
  inverse compteur et constante (`r13`/`r10`) ; un `long i` de fonction les disperse (`r13`, `r9`,
  `r11`). Compteurs déclarés dans chaque `for` pour les autres boucles.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneRe4Bit.cpp` 8C0C9E30, 8C0CA13C).

### P8.1001 Deux unités dans un fichier de preuve : l'unité appelée définie après l'appelante

- **Séquence** : la plage 8C0C7B40-8C0CB5C4 contient deux unités de traduction (`TObjEneRe4Bit`,
  réserve de chaînes en 8C3120F8, et `TObjEneRe4Sorcerer`, réserve en 8C31221C). Le sorcier appelle
  par `jsr` des méthodes courtes du bit (`reset_to_anchor`, `make_tangible`, `request_hide`…).
- **Idiome** : dans le fichier de preuve unique, placer toutes les fonctions du sorcier avant celles du
  bit, et `TObjEneRe4Sorcerer_load_params` (8C0C7B40, unité du bit) après `load_assets`. Dans chaque
  unité, l'ordre des adresses reste l'ordre des définitions (P8.420) : `update_center_point` 8C0C94D8,
  défini après `run_task` 8C0C9328, reste un `jsr`. Le bit, défini avant, est déplié (DIFF).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneRe4Bit.cpp`, 60 fonctions).

### P8.1002 Compteur de reciblage inline : une seule sortie et `inline_depth(2)`

- **Séquence** : `mov #30,r1 ; cmp/ge r1,r3 ; bf L ; mov #0 ; store ; bra M ; mov #1,r0 ; L: add #1 ;
  store ; mov #0,r0 ; M: tst r0,r0 ; bt …` puis `pick_visible_target` ou `entity_is_alive`
  (`state_idle` 8C0C9CC0, `state_seek_target` 8C0CA360, `state_cast` 8C0CA488).
- **Idiome** : `inline long retarget_due() { long r; if (retarget_counter >= 30) { retarget_counter = 0;
  r = 1; } else { retarget_counter++; r = 0; } return r; }`, appelé depuis une seconde aide inline
  (`refresh_target`), avec `#pragma inline_depth(2)`. Avec deux `return`, l'aide reste un `jsr` ;
  sans le pragma, le second niveau aussi (P8.962).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneRe4Bit.cpp` 8C0C9CC0, 8C0CA360,
  8C0CA488).

### P8.1003 Champ lu avant l'écriture d'un drapeau : relu après la comparaison

- **Séquence** : `approach_hover_height` 8C0910EC : `fmov @r5,fr0` (champ visé), puis
  `mov.l r1,@r3` (drapeaux), `fsub`, `fcmp/gt`, et une nouvelle lecture `fmov @r5,fr0` dans chaque
  branche avant `fadd`/`fsub` (pas de réutilisation).
- **Idiome** : `float d = h - *c; type_in_fighter &= ~0x80000; if (d >= 0.5f) { *c += 0.5f; return; }
  …` : l'écriture intercalée empêche mwshc de garder la lecture. Avec l'effacement du drapeau écrit
  en premier, la lecture est gardée (impasse de [179](179-units-73-lot2.md) §2, levée).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneMe1Canadin.cpp` 8C0910EC, et la
  même forme dépliée dans 8C0946AC).

### P8.1004 Aide dépliée dans un seul appelant : copie `inline` et `auto_inline off` sur l'original

- **Séquence** : `state_ram_attack` 8C0946AC déplie le corps d'`approach_hover_height` 8C0910EC ;
  `state_appear`, `state_idle`, `v116`, `state_return_to_spawn` et `state_move_to_point` l'appellent
  par `jsr`.
- **Idiome** : `#pragma auto_inline off` / `reset` autour de la définition d'`approach_hover_height`,
  et une copie `inline` (`approach_hover_height_inline`) pour `state_ram_attack`. Sans le pragma, tous
  les appelants la déplient (DIFF) ; sans la copie, `state_ram_attack` garde un `jsr`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneMe1Canadin.cpp` 8C0946AC,
  8C0917E8, 8C091964). Réglage du fichier : la source d'origine reste à trouver.

### P8.1005 Locales d'un second bloc : registres croissants dans l'ordre de déclaration

- **Séquence** : `pick_visible_target` 8C0C95BC, deuxième boucle (joueurs) : `n` en `r13`, `i` en
  `r12`, `other_id` en `r11`, `ranger_id` en `r10`. `state_choose_heal_target` 8C0CA98C, cas 1 :
  `e` en `r8`, `i` en `r10`, `end` en `r11`.
- **Idiome** : dans ces blocs, la locale déclarée la première prend le registre le plus bas
  (`unsigned short ranger_id; unsigned short other_id; long i; long n;` ; `TObjEneDD_ST *e; long i;
  long end;`), à l'inverse de P8.406. Le premier bloc de `pick_visible_target` suit P8.406
  (`e`, `id`, `end`, `i` en `r13`..`r10`). Essayer les deux sens.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneRe4Bit.cpp` 8C0C95BC, 8C0CA98C).

### P8.1006 Identifiant d'enfant `f + 1` sans extension : `unsigned short`

- **Séquence** : `init_enemy_params` 8C0C901C : `mov.w @r0,r6 ; add #1,r6` sans `exts.w`, valeur
  rangée par `mov.w` et passée telle quelle à `TObjEneRe4Bit_create` (paramètre `unsigned short`).
- **Idiome** : `unsigned short id = f_0020 + 1;`. En `long` ou `short`, mwshc ajoute `exts.w` (117 et
  48 octets d'écart) ; en `unsigned short`, il reste 21 octets (copies `r6`→`r12`, `r7`→`r13`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé, non prouvé** (8C0C901C, `// near`).

### P8.1007 `case` à deux issues : la courte écrite d'abord sous une condition niée

- **Séquence** : `state_cast` 8C0CA488 : `tst r0,r0 ; bf L ; mov #4,r0 ; bra fin ; mov.l r0,@r13 ; L:`
  et `fcmp/gt fr1,fr0 ; bt L ; mov #4,r0 ; bra … ; L:` : l'affectation `*step = 4` suit le test.
- **Idiome** : `if (!refresh_target(…)) *step = 4; else { … }` et `if (!(target_distance < 100.0f))
  *step = 4; else { … }`. Écrit `if (c) { … } else *step = 4;`, mwshc range la branche longue d'abord.
  Même règle pour `if (b && !b->is_available()) *step = 5; else if (*n >= 90) …` et pour
  `if (target_entity != this) { … } else { … }` (8C0CAD14).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneRe4Bit.cpp` 8C0CA488, 8C0CAD14).
### P8.1020 Gardes à valeurs multiples : un `if … return;` par valeur

- **Séquence** : `mov.w @(r0,r4),r0 ; exts.w ; cmp/eq #9 ; bt fin ; cmp/eq #8 ; bt fin ; cmp/eq #4 ;
  bt fin` (une seule lecture du champ, valeurs dans l'ordre de l'image).
- **Idiome** : `if (phase == 9) return; if (phase == 8) return; if (phase == 4) return;`.
  `if (p == 9 || p == 8 || p == 4)` fusionne 8 et 9 en plage (`add #-8 ; cmp/hs`, 59 octets
  d'écart) ; `switch` trie les `case` par valeur croissante (`cmp/eq #4` d'abord, 2 octets).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneBm3FlyNest.cpp` 8C0584F4).

### P8.1021 Champ `short` passé deux fois à des aides inline : écrire le champ, pas une locale

- **Séquence** : `mov.w @r4,r6` (brut) puis `exts.w r6,r1` dans la première aide et `exts.w r6,r5`
  dans la seconde ; le booléen de la première aide est en r5.
- **Idiome** : aides `inline long get(short i, S *out)` / `inline void set(short i, S *in)` et
  appel `if (get(e->index, &st)) { … set(e->index, &st); }` : le compilateur fusionne les deux
  lectures. Une locale `short i = e->index` permute r5/r6 (7 octets).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneBm3FlyNest.cpp` 8C05A2F0).

### P8.1022 `#pragma inline_depth(1)` local : un niveau déplié, le second appelé

- **Séquence** : `enemy_move_probe_stop_snap_floor` déplie `enemy_compute_step_stop_at_wall`
  (niveau 1) mais appelle `enemy_probe_obstacle_ahead` (niveau 2) par `jsr`, alors que
  `compute_step_stop_at_wall` elle-même déplie la sonde.
- **Idiome** : fichier en `inline_depth(2)` ; `#pragma inline_depth(1)` avant les cinq fonctions
  de déplacement, `#pragma inline_depth(2)` après. En profondeur 2, la fonction fait 408 octets au
  lieu de 264.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneBm3FlyNest.cpp` 8C05AE2C,
  8C05AF34, 8C05AFCC, 8C05B0F4, 8C05B1C0). Complète P8.962.

### P8.1023 Affectation dans le test : `if (!(h = f(…)))`

- **Séquence** : sonde dépliée (`csnVector`) puis `mov r0,r5 ; tst r5,r5` ; l'ordre des
  `mov`/`add` qui préparent les arguments de `csnVector` diffère selon la forme du test.
- **Idiome** : `CsnHit *h; if (!(h = enemy_probe_obstacle_ahead(…))) {…} else {…}`. La forme
  `CsnHit *h = …; if (!h)` donne 20 octets d'écart (ordonnancement).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneBm3FlyNest.cpp` 8C05AC08).

### P8.1024 `if (!(n > k))` contre `if (n <= k)` : `cmp/gt ; bt` ou `cmp/ge ; bf`

- **Séquence** : `mov #6,r1 ; cmp/gt r1,r0 ; bt saut` (corps sauté si `n > 6`).
- **Idiome** : `if (!(child_count > 6)) { … }`. `if (child_count <= 6)` donne `cmp/ge r0,r1 ; bf`
  (3 octets) ; `if (6 >= child_count)` est identique. Vu dans une aide inline partagée par trois
  états.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneBm3FlyNest.cpp` 8C058934,
  8C058CBC, 8C059108).

### P8.1025 `float t = a; t -= b * k;` : ordre des registres d'adresse

- **Séquence** : `mov r14,r4 ; add #96,r4 ; mov r14,r5 ; add #88,r5` (adresse du premier opérande
  lu en r4) puis `fmov @r4` / `fmov @r5`.
- **Idiome** : `float t = path_dir.y; t -= path_length * 0.05f;`. La forme `float t = path_dir.y -
  path_length * 0.05f;` permute r4/r5 (8 octets).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneBm3FlyNest.cpp` 8C057B54).

### P8.1026 Borne de boucle lue dans le test : pas de locale `n`

- **Séquence** : fonction feuille qui sauve r14 ; `mov.l @(r0,r4),r14` (borne) dans le délai du
  `bra` d'entrée, masque littéral en r7, indice en r6.
- **Idiome** : `long i; for (i = 0; i < sphere_count; i++) if (spheres[i].flags & M) return 1;`.
  Une locale `long n = sphere_count` met la borne en r7 et le masque en r14 (4 octets). Trouvé par
  `permute.py` en 4 essais (« remplacer une locale utilisée une fois par sa valeur »).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneBm3FlyNest.cpp` 8C05B4F8).

### P8.1027 Affectation passée en argument : `f(x = v, …)`

- **Séquence** : `mov.w @r0,r5 ; add #34,r5 ; mov.w r5,@rG` puis `jsr` avec r5 tel quel ; le
  troisième argument `exts.w` (paramètre `long`).
- **Idiome** : `TBoss3VoloptCore_spawn(this, volopt_phase1_entity_id = id + 0x22, f_0030 + 0x22)`
  avec le prototype `(TBoss3VoloptCore *, unsigned short, long)`. Écrire l'affectation puis
  `f(volopt_phase1_entity_id, …)` relit la globale.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss3VoloptCore.cpp` 8C139EBC).

### P8.1028 Structure locale d'octets : ordre des écritures du source

- **Séquence** : `mov #0,r0 ; mov.b r0,@(13,r15)` avant `mov #1,r0 ; mov.b r0,@(12,r15)` dans
  les paramètres de `demo_camera_set_params`.
- **Idiome** : écrire les champs dans l'ordre de l'image (`c.mode = 0; c.kind = 1;`), même si
  le champ +1 précède le champ +0. Sinon 8 octets d'écart et le code se décale.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss3VoloptCore.cpp` 8C1397E4,
  8C139C00).

### P8.1029 `this` passé à une fonction qui l'ignore : paramètre inutilisé dans le prototype

- **Séquence** : `mov.l lit(f),r0 ; jsr @r0 ; mov r14,r4` vers une fonction dont le corps ne lit
  pas r4.
- **Idiome** : déclarer et définir `volopt_all_monitors_destroyed(void *self)` et l'appeler avec
  `this` ; la définition (8C13A0FC) reste identique. Comme `volopt_get_dead_flag` (docs/179).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss3VoloptCore.cpp` 8C139978).

### P8.1030 2π écrit `6.283184f` (0x40C90FD8) et non `6.2831855f`

- **Séquence** : littéral flottant `0x40C90FD8` après `0x47800000` (65536) dans
  `atan2f(x, z) * 65536.0f / 2π`.
- **Idiome** : `6.283184f`. `6.2831855f` (0x40C90FDB) ne diffère que d'un octet du pool.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEneBm3FlyNest.cpp` 8C0579D0).
### P8.1040 Locaux `int` et `long` ne sont pas équivalents : `int` déplace le calcul

- **Séquence** : `send_pso_data_long2` 8C02F1B0 : `jsr _l_divs ; … mul.l r10,r0 ; sts macl,r0 ;
  add #4,r9 ; … sub r0,r9` (le `n + 4` du reste est refait après le produit).
- **Idiome** : `int count, rest, offset;` puis `count = (n + 4) / 0x5B4; rest = n + 4 - count * 0x5B4;`.
  Avec les mêmes locaux en `long`, `add #4` passe avant `mul.l` (5 octets de différence). Les deux
  types ont 32 bits, mais le compilateur ne les traite pas pareil. `permute.py` a trouvé la forme
  (une copie `long` de `n` en plus, inutile : `int` suffit).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TProtocol.cpp` 8C02F1B0).

### P8.1041 `switch` sur des codes négatifs : chaîne `cmp/eq` dans l'ordre inverse des cas

- **Séquence** : `send_login3` 8C02E868 : `cmp/pz r0 ; bt ok ; cmp/eq #-3,r0 ; bt C3 ; cmp/eq #-2,r0 ;
  bt C2 ; cmp/eq #-1,r0 ; bt C1 ; bra fin`, puis les corps dans l'ordre C1, C2, C3.
- **Idiome** : `if (r < 0) { switch (r) { case -1: …; break; case -2: …; break; case -3: …; break; }
  return 1; } return 0;`. La chaîne `if (r == -3) … else if (r == -2) …` teste chaque cas à son corps
  (`bf` successifs).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TProtocol.cpp` 8C02E868).

### P8.1042 Pointeur local typé sur le paquet : registres de la copie de tableau

- **Séquence** : `cmd_07_handler` 8C02DDC8 (et 8C02DE60, 8C02DEF8, 8C02E620) : base source
  `mov r14,r7 ; add #32,r7` et base cible `mov r13,r11 ; add r1,r11` avant la boucle, copie de
  7 mots par `dt`.
- **Idiome** : `MenuPkt *p = (MenuPkt *)pkt;` en tête, `entry_count = p->h.flag;` puis
  `menu_entries[i] = p->items[i];`. Le cast en ligne (`((MenuEntry *)((char *)pkt + 0x20))[i]`)
  donne le bon code avec r4/r5/r6/r7 permutés ; l'indice `[i + 1]` sur `pkt + 1` garde `+28` dans la
  boucle. Dans `cmd_83_handler` 8C02E494, le champ lu avant la boucle passe par le paramètre
  (`pkt->flag`) et la copie par le pointeur local : un seul `mov r5,r14` plus tard sinon.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TProtocol.cpp`).

### P8.1043 Copie d'une structure de 8 octets : deux champs voisins copiés ensemble

- **Séquence** : `mov.l lit(0xA6C),r1 ; add rT,r1 ; mov.l @r1,r4 ; mov.l @(4,r1),r1` (ou `@r3` /
  `@(4,r3)`), puis deux écritures voisines.
- **Idiome** : un champ structure (`TagPod gc_tag` à +0xA6C, `HwId hw_id` à +0xA64) copié d'un bloc :
  `pkt.tag = gc_tag;`. Deux affectations `pkt.tag = player_tag; pkt.gc = guildcard_number;`
  donnent deux `mov.l @(r0,rT)` (lecture Ghidra : deux `u32` voisins copiés ensemble = une
  structure). Même chose pour l'identifiant matériel (`u8[4]` + `u8[4]` chez Ghidra) : une
  structure d'octets est copiée octet par octet (boucle `mov.b`), une structure de deux `long` en
  deux mots.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TProtocol.cpp` 8C02E700, 8C02F818,
  8C02F888, 8C0303A0, 8C02DBCC).

### P8.1044 Membre tableau de classe à constructeur hors ligne : `__construct_array` dans le paquet local

- **Séquence** : `send_pso_login_v2` 8C0303A0 : `mov #8,r7 ; mov.l r7,@-r15 ; mov.l lit(0xD0),r4 ;
  mov #0,r6 ; mov.l lit(8C02DB24),r5 ; jsr __construct_array ; add r15,r4 ; add #4,r15`, juste à la
  déclaration du paquet (après les instructions qui la précèdent).
- **Idiome** : `class PlyTag { PlyTag(); … };` (constructeur vide **défini hors ligne**, 8C02DB24) et un
  membre `PlyTag tags[8];` dans la structure du paquet, déclarée au milieu du bloc. Un seul membre
  `PlyTag` (sans tableau) donnerait un `jsr` vers le constructeur : pour l'étiquette nulle de
  `send_create_game` 8C02F374, le paquet garde un membre POD et la copie passe par un temporaire
  construit (`*(PlyTag *)&pkt.id = PlyTag(0, 0);`, temporaire à sp+0 puis deux mots). Une structure
  englobante avec constructeur implicite (`MeetUser meet;`) appelle ce constructeur hors ligne.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TProtocol.cpp` 8C0303A0, 8C02F374,
  8C02DB24) ; `cmd_02_handler` 8C030110 reste `// near` (adresse du tableau gardée dans r14).

### P8.1045 Prédicat déplié comparé à 1 : `cmp/eq #1`

- **Séquence** : `cmd_0E_handler` 8C02DF90 : drapeaux `mov #1,r7` puis `mov #1,r5` de deux `&&`
  dépliés, puis `mov r5,r0 ; cmp/eq #1,r0 ; bf`.
- **Idiome** : `if ((pkt->players[i].tag == gc_tag) == 1) found = i;` avec
  `int operator==(TagPod &o) { return (tag1 == o.tag1) && (tag2 == o.tag2) && (number == o.number); }`
  (modèle `TPlyGuildCardTag` de pso-gc). Sans `== 1`, `tst`. Reste r5/r6 permutés (6 octets,
  `permute.py` 3 min sans gain) : `// near`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé, non prouvé** (8C02DF90).

### P8.1046 Retour booléen : `return 1 >= n` donne `mov #1 ; cmp/ge ; movt`

- **Séquence** : `battle_is_over_by_survivors` 8C24FF3C : `mov #1,r0 ; cmp/ge r14,r0 ; movt r0`.
  `battle_has_enough_opponents` 8C24EC08 : `mov #1,r0 ; cmp/ge r1,r0 ; bf suite ; bra fin` (r0 = 1
  rendu).
- **Idiome** : `return 1 >= n;` et `if (1 >= num_players) return 1;`. `return n < 2;` donne
  `mov #2 ; cmp/gt` ; `if (num_players > 1) {…}` donne `cmp/gt r0,r1`. Prolonge P8.840 (constante
  écrite en premier).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TPlayerBattleCtrl.cpp` 8C24FF3C,
  8C24EC08).

### P8.1047 `if (cond) a; else return;` dans une boucle : `bra` mort gardé

- **Séquence** : `parse_packet` 8C02D238 : `jsr is_empty ; tst r0,r0 ; bf fin ; … ; bra test ;
  mov.b r5,@(r0,r1) ; bra fin ; nop` (le second `bra` n'est jamais atteint).
- **Idiome** : `while (packet_offset < packet_size) { if (!is_empty()) recv_packet[packet_offset++] =
  next(); else return; }`. Avec `if (is_empty()) return;` puis l'affectation, le `bra fin ; nop`
  mort disparaît (4 octets de moins).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TProtocol.cpp` 8C02D238).

### P8.1048 Local déclaré dans une branche : adresse recalculée dans l'autre

- **Séquence** : `parse_packet` 8C02D238 : branche `then` `mov r9,r5 ; add r11,r5 ; mov.b @r5,r0 ; …
  jsr handle_command` (r5 gardé), branche `else` `mov r9,r5 ; mov r9,r4 ; jsr ; add r11,r5`.
- **Idiome** : `if (handle_pings_only) { PktHeader *pkt = (PktHeader *)recv_packet; if (pkt->command
  == 0x1D) handle_command(pkt); else demo_record_packet(pkt); } else handle_command((PktHeader
  *)recv_packet);`. Sans le local, `mov.b @(r0,r9)` relit l'octet par index.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TProtocol.cpp` 8C02D238).

### P8.1049 Taille d'en-tête relue : double `extu.w`

- **Séquence** : `mov.w @(2,r15),r0 ; mov.l @(24,r4),r1 ; extu.w r0,r0 ; extu.w r0,r6 ; mov.l
  @(44,r1),r0 ; jsr @r0` (slot `send(const void *, long)`), aussi pour un champ `unsigned short`
  copié dans un `unsigned long` (`extu.w ; extu.w ; mov.l r0,@(12,r15)`).
- **Idiome** : `send(&pkt, pkt.h.size);` avec `h.size` `unsigned short` affecté juste avant. Un
  envoi de taille constante (`send(&pkt, sizeof(pkt))`) charge le littéral (`send_chara_data_v2`
  8C02EDF8) ; `send(&pkt, 0xC)` après `h.size = 0xC` aussi. Lecture Ghidra : `(uint)local_3a` = taille
  relue, `0xc` = constante.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TProtocol.cpp` 8C02E578, 8C02E700, 8C02ED00 et les autres envois).

### P8.1050 Table statique locale de pointeurs de méthode (observé, non tenté)

- **Séquence** : `handle_command` 8C02D368 (1 382 octets) : garde d'octet 8C43BA70, puis 62 copies
  de 12 octets (`this_delta`, `vtbl_offset`, `func`) d'un tableau d'initialisation 8C2F307C vers la
  table 8C2F3358 (pas de 16 : commande + pointeur de méthode), entrelacées sur huit registres ;
  `__ptmf_null` pour la dernière ; recherche linéaire de la commande puis `__ptmf_scall`.
- **Idiome probable** : `static struct { long command; void (TProtocol::*handler)(PktHeader *); }
  handlers[] = { {0x02, &TProtocol::cmd_02_handler}, … , {0, 0} };` local à la fonction (modèle
  pso-gc `TProtocol::handle_command`). Non écrit : l'ordre exact des 61 entrées et l'entrelacement
  des copies demandent d'abord la table de données.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé, non prouvé** (8C02D368).

### P8.1060 Unité entière sans auto-inline : `#pragma auto_inline off` et `inline_depth(2)` en tête

- **Séquence** : unité `TObjPlayer` 8C01E5C0-8C02CC58. Des fonctions courtes définies plus haut
  dans l'unité restent appelées partout : `palette_get_active_entry` 8C026058 depuis 8C02617C,
  8C0262A0 et 8C02631C ; `action_palette_get_page` 8C026104 depuis les mêmes ;
  `player_send_unequip_weapon_if_invalid` 8C022BBC depuis 8C023A9C, 8C023B3C, 8C024260. Dans
  d'autres fonctions le même corps est déplié (8C027070 déplie l'entrée active, 8C0260D8 la page,
  8C02473C le passage en phase d'interaction de 8C0246D0).
- **Idiome** : `#pragma auto_inline off` et `#pragma inline_depth(2)` en tête du fichier. Les
  corps dépliés sont des aides `static inline` (`active_entry`, `palette_page`,
  `force_interaction_phase`, `clear_phase_request`) appelées aussi par la version hors ligne.
  Deux niveaux sont nécessaires : `active_palette()` déplie `uses_alt()` et `alt_empty()`
  (booléens `subc` et `movt`). Avec l'auto-inline, les fonctions définies plus haut sont recopiées
  (jusqu'à 216 octets au lieu de 112) ; avec `inline_depth(2)` sans `auto_inline off`, même effet.
  Généralise P8.113 (pragma autour d'une seule appelée) à toute l'unité.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp`, 202
  fonctions dont 8C02617C, 8C0262A0, 8C02631C, 8C023A9C, 8C023B3C, 8C024260, 8C027070).

### P8.1061 Négation d'un drapeau local gardée dans une variable : `movt`

- **Séquence** : `sub6x26_handler` 8C022594 : `mov #0,r3 ; … cmp/eq ; bf ; mov #1,r3`, puis
  `tst r3,r3 ; movt r0 ; tst r0,r0 ; bt`. Même chose dans 8C0241D0, 8C025788 et 8C0268D0.
- **Idiome** : `long local = 0; if (!dispatching_local_subcommand && id == local_slot) local = 1;
  long remote = !local; if (remote && …)`. `if (!local && …)` donne un seul `tst ; bf` sans
  `movt`. Dans 8C022388 (`if (slot >= 0) { if (!local) ok = 1; }`) le drapeau est testé
  directement : pas de variable.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp` 8C022594,
  8C0241D0, 8C025788, 8C0268D0).

### P8.1062 Entrée d'un tableau de structures : pointeur avancé puis champ

- **Séquence** : `player_palette_get_entry_id` 8C0260D8 : `shll2 r7 ; add r7,r4 ; mov.b @(1,r4),r0`
  pour l'octet 1 d'une entrée de 4 octets. L'écriture indexée donne `mov r7,r0 ; add #1,r4 ;
  mov.b @(r0,r4),r0`.
- **Idiome** : `PalEntry *e = palette_page(s, page) + col; return e->id;` au lieu de
  `palette_page(s, page)[col].id` ou d'un `unsigned char *` indexé par `col * 4 + 1`. Même forme
  dans 8C026114, 8C02617C (`page_entry(s, col)->flags`). Avec une colonne constante passée à une
  aide inline (`page_entry(s, 0)`), il reste `add #0,r0` (P8.14).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp` 8C0260D8,
  8C026114, 8C02617C, 8C0262A0).

### P8.1063 Sous-commande locale : constructeur inline plat (0x1A/1 puis valeurs)

- **Séquence** : envois 6x du joueur (8C021CC0, 8C021D68, 8C02231C, 8C022538, 8C023628, 8C0242E0,
  8C027550, 8C029BC0) : `mov #26,r0 ; mov.b r0,@r15 ; mov #1,r0 ; mov.b r0,@(1,r15)`, mots par
  défaut (0, -1 ou 0.0), puis le vrai code (`mov #33`), la taille, l'identifiant du client et les
  arguments écrits par-dessus. Les défauts varient selon la structure : `{arg = 0}`,
  `{item_id = -1, arg = 0}`, `{-1, -1}`, `{kind = 0, count = 0}` (mots de 16 bits), 6x2C
  `{0, 0, z = 0.0, x = 0.0}`.
- **Idiome** : une structure par forme avec un constructeur inline qui écrit lui-même l'en-tête :
  `SubCmd8() { header.subcommand = 0x1A; header.size = 1; arg = 0; }`. Un en-tête à constructeur
  propre (`SubHeader()` membre de `SubCmd8`) n'est pas déplié : `jsr` vers le constructeur
  (confirme P8.63).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp`, huit
  envois cités).

### P8.1064 Octet signé masqué par 0xFF : `exts.b` puis `extu.b`

- **Séquence** : `TObjPlayer_unpack_flags_from_char_data` 8C021100 : `mov.b @(r0,r5),r3 ;
  exts.b r3,r0 ; extu.b r0,r14` puis `or r14,r1`, à côté de `exts.b ; shll8 ; and #0xFF00` pour les
  octets suivants.
- **Idiome** : `signed char *d; unsigned long f = 0; f |= d[0x1B3] & 0xFF; f |= (d[0x1CF] << 8) &
  0xFF00; …`. `(unsigned char)d[0x1B3]` donne un seul `extu.b`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp` 8C021100).
### P8.1080 Gestionnaire de sous-commande : commande en r14, joueur en r13 (paramètre `void *`)

- **Séquence** : `mov.l r14 ; mov.l r13 ; mov.l r12 ; sts.l pr ; mov r4,r14 ; mov.w @(2,r14),r0 ;
  jsr get_player_by_id ; extu.w r0,r4 ; mov r0,r13` : la commande garde r14, le joueur r13, le
  booléen d'un prédicat inline r12.
- **Idiome** : `void sub6xNN_handler(void *arg) { G_X *cmd = (G_X *)arg; TObjPlayer *p = …; }`.
  Avec le paramètre typé `G_X *cmd`, le joueur prend r14 et la commande r12 ou r13 (8C1F0FC8 : DIFF de
  19 octets, que des registres). Complète P2.17 (moment de la copie) : ici c'est le registre qui change.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjWarpBoss_8C1E7C88.cpp` 8C1EE52C,
  8C1F0FC8, 8C1F16EC, 8C1EA67C, 8C1E9E1C, 8C1EACA0, 8C1EBF68, 8C1EC3F4, 8C1E98E4, 8C1EF454).

### P8.1081 Tableau d'un sous-objet : index ajouté avant le décalage du membre

- **Séquence** : `mov.l lit(0x418),r4 ; mov r14,r3 ; mov.w @(r0,r14),r0 (0x454) ; add r4,r3 ; extu.w ;
  extu.w ; shll2 r0 ; add r0,r3 ; add #72,r3 ; mov.l @r3,r0` (adresse `p + 0x418 + i*4 + 0x48`).
- **Idiome** : fonction inline membre du sous-objet `long slot_ready(unsigned short i) { return
  (((Sub418 *)((char *)this + i * 4))->pb_slots[0].flags & 1) != 0; }`, appelée par
  `p->sub_418.slot_ready(p->sub_418.pb_slot)`. La forme naturelle `pb_slots[i].flags` replie
  0x418 + 0x48 en un littéral 0x460 (DIFF) ; un pointeur local `Sub418 *s` est calculé trop tôt.
  Forme non naturelle : elle reproduit l'ordre, le vrai source est inconnu.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjWarpBoss_8C1E7C88.cpp` 8C1EDEB4
  `slot_ready`, 8C1EDFC8 `mark_slot` avec `|= 8`).

### P8.1082 Rangée d'une table à deux dimensions lue par son propre littéral

- **Séquence** : `mov.l lit(8C2F2D56),r0 ; mov.w @(r0,r1),r0` où 8C2F2D56 est la rangée 1 de
  `player_motion_ids_a` (8C2F2D38, `s16[7][15]`).
- **Idiome** : une `extern short player_motion_ids_8C2F2D56[15];` par rangée lue. `tab[1][i]` donne
  `mov.l lit(tab) ; add #30` (DIFF), `tab[9][i]` un `add` de plus.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjWarpBoss_8C1E7C88.cpp` 8C1EA254,
  8C1EE58C, 8C1EE73C, 8C1EAD58, 8C1EEC94, 8C1EF000, 8C1EF790).

### P8.1083 En-têtes de sous-commande par constructeurs en chaîne (1A/1 puis 3D/1)

- **Séquence** : `mov #26,r0 ; mov.b r0,@r15 ; mov #1 ; mov.b r0,@(1,r15) ; mov #61,r0 ; mov.b ;
  mov.b @(1) ; [zéros des champs] ; mov #k,r0 ; mov.b r0,@r15 ; mov #n ; mov.b @(1)` puis `client_id`.
- **Idiome** : `struct SubHdr1A : G_ClientIDHeader { SubHdr1A() { subcommand = 0x1A; size = 1; } };`
  `struct SubHdr3D : SubHdr1A { SubHdr3D() { subcommand = 0x3D; size = 1; } };`, puis
  `struct G_X : SubHdr3D { short a; … G_X() { a = 0; … } };` et les affectations explicites. Le
  constructeur dérivé fixe l'ordre des zéros (6x3E : `pos.z, pos.y, pos.x`). Exige `#pragma
  inline_depth(8)` en tête de fichier ; sans lui, `jsr` vers le constructeur. 6x33/6x37/6x2F : un
  seul niveau (1A). Un drapeau `subc` calculé avant les octets d'en-tête est un local déclaré avant
  le paquet (`long running = flag_set(…);`, 8C1E96D4).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjWarpBoss_8C1E7C88.cpp` 8C1EE220,
  8C1EE4D4, 8C1EE8DC, 8C1F0258, 8C1E96D4, 8C1E9614, 8C1F09C8, 8C1F0634 et les autres envois).

### P8.1084 Chaîne de refus vers un seul `mov #0` puis `mov #1`

- **Séquence** : tests successifs qui sautent tous vers `bra fin ; mov #0,r0`, suivi de
  `mov #1,r0` atteint par le dernier `bf`.
- **Idiome** : `if (A || B || (local && (lock() || !enabled(p))) || !in_field(p)) return 0;
  return 1;`. Des `return 0;` séparés dupliquent `bra ; mov #0` ; la forme positive `if (!A && …)
  return 1; return 0;` inverse les deux blocs.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjWarpBoss_8C1E7C88.cpp` 8C1EB188,
  8C1EDEB4 ; 8C1EB228 la déroule par inline).

### P8.1085 Test de bit par `mov rA,r0 ; add #12,r0 ; mov.l @r0,r0` (observé, non prouvé)

- **Séquence** : `mov.l lit(0x754),r0 ; add r0,r4 ; mov r4,r0 ; add #12,r0 ; mov.l @r0,r0 ; and #1 ;
  tst ; subc ; add #1 ; tst` (r4 resservi à `player_attack_get_combo_step`).
- **Essais** : pointeur local `Attack *a` puis `a->flags & 1` en inline libre, membre, par pointeur
  (`bit_set(&a->flags, 1)`), sous-structure à méthode inline : tous donnent `mov.l @(12,r4),r0`.
  `permute.py` (3 min, 3 001 essais) : 114 octets d'écart, sans progrès.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé, non prouvé** (8C1EAADC, 8C1EBDB4 ; 8C1EC268
  voisin : registres de `player_get_stand_motion` déroulé).
### P8.1100 Constante posée dans chaque `case` : seconde variable du `switch`

- **Séquence** : table de sauts sur la langue, chaque cas `mov #5,r3 ; bra suite ; mov #2,r12`
  (ou `mov #6,r3`), puis `jsr word_select_get_entry` avec `mov r12,r4` après la boucle : la
  constante 2 vit dans un registre conservé et se pose dans le délai de chaque `bra`.
- **Idiome** : `switch (lang) { case 0: k = 5; c = 2; break; case 1: default: k = 6; c = 2;
  break; … }` puis `word_select_get_entry(c)`. `get_entry(2)` écrit en clair donne `mov #2,r4`
  dans le délai du `jsr` et décale tout le corps.
- **Lecture Ghidra** : la seconde variable disparaît (constante propagée) ; seul le `mov #2,r12`
  répété la trahit.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowDD.cpp` 8C210EA0).

### P8.1101 `p || p->all_parents_unqueued_for_destruction()` : appel sur pointeur nul

- **Séquence** : `mov.l @(r0,r12),r4 ; tst r4,r4 ; bf suite ; jsr all_parents… ; nop ; tst r0,r0 ;
  bt nul` : l'appel ne part que si le pointeur est nul (avec `r4 = 0`). Le bloc du cas nul
  (`mov #2,r13`) est rejeté après le corps.
- **Idiome** : `if (w || w->all_parents_unqueued_for_destruction()) { …corps… } else r = 2;`
  (test de validité inversé dans la source d'origine). La forme `if (!w && !w->f()) r = 2; else
  { … }` donne le même test mais place `r = 2` en tête (écart de 226 octets).
- **Lecture Ghidra** : `if ((w == 0) && (iVar = all_parents(0), iVar == 0))`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowDD.cpp` 8C213D94).

### P8.1102 `switch` de langue du word select : `case 1: default:` puis 4, 2, 3

- **Séquence** : `cmp/gt #4 ; bt défaut ; cmp/pz ; bf défaut ; mova table` (5 entrées), blocs
  rangés 0, 1 (= défaut), 4, 2, 3 ; les fonctions par langue suivent le même ordre en mémoire
  (jp, en, es, de, fr).
- **Idiome** : `switch (word_select_language) { case 0: …; case 1: default: …; case 4: …; case 2:
  …; case 3: … }`. L'ordre 0, 1, 2, 3, 4 range mal les blocs (P7.13). Sans `case 1:`…`case 4:`
  explicites (seul `default`), mwshc ne fait qu'un `tst` (pas de table). Même règle pour un
  `switch` sur un mot dont la table part de 0 : énumérer les `case 0:`…`case 8:` vides (P7.25).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowDD.cpp` 8C20B90C, 8C20B3C8,
  8C21172C, 8C211640, 8C213F50, 8C214204, 8C210EA0).

### P8.1103 Indice nul non replié : `n = i; t[n++] = k;`

- **Séquence** : `mov #0,r12 ; mov r12,r14 ; … mov r12,r0 ; shll r0 ; mov.w r1,@(r0,r13)` puis
  `add #1,r14` : l'indice 0 passe par le registre du compteur de boucle au lieu d'un `mov.w r1,@r13`.
- **Idiome** : `long n; short *ids; long i; ids = …; i = 0; n = i; ids[n++] = 0x1B7; for (; i < 12;
  i++) …` (locaux déclarés dans l'ordre r14, r13, r12, P8.406). `long n = 0; ids[n] = k; n++;`
  replie l'indice.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **essai** (`word_select_update_player_words`
  8C210D28 : le premier bloc et la boucle des joueurs sont exacts ; les deux copies suivantes
  restent à 204 octets, impasse, docs/181).

### P8.1104 Décrément d'un compte court : `short n = c - 1;` dans le test

- **Séquence** : `mov.w @(r0,r13),r4 ; exts.w r4,r1 ; cmp/pl r1 ; bf ; add #-1,r4 ; mov.w r4,@(r0,r13) ;
  … exts.w r4,r0 ; shll r0 ; mov.w r1,@(r0,r3)` (une seule lecture, indice tiré du registre).
- **Idiome** : `if (m.count > 0) { short n = m.count - 1; m.count = n; m.words[n] = -1; }`.
  `short n = m.count; if (n > 0) { n--; … }` ou `m.count--; m.words[m.count] = -1;` relisent le
  champ ou calculent `n - 1` à part.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowDD.cpp` 8C212A90).

### P8.1105 Aides de sommets dépliées dans le rendu d'une chaîne (observé)

- **Séquence** : `TWindowDD_WS_String_draw_texture` 8C20B718 déplie `texture_list_current_index`,
  `window_depth_from_priority`, `word_select_copy_frame_uvs`, `word_select_layout_hslice` (écritures
  `mov #24,r2 ; add r15,r2 ; fmov fr3,@r2`) et `word_select_layout_func_quads` (`fmul` par 0.0) mais
  appelle `quad_vertices8_reset`.
- **Lecture** : les cinq aides étaient définies avant le rendu dans le fichier d'origine. Notre
  mwshc garde `layout_hslice` en `jsr` (157 octets d'écart) et les deux aides de mise en page restent
  elles-mêmes à 110 et 43 octets (registres, impasse docs/181).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé, non prouvé** (8C20B718, 8C20B644, 8C20B6C0).
### P8.1120 Valeur bornée rendue telle quelle : fonction qui rend `short`

- **Séquence** : `mov.w @(r0,r4),r3 ; exts.w r3,r1 ; cmp/pz r1 ; … ; cmp/gt r0,r1 ; … ; mov r3,r0 ; rts`
  (le registre lu par `mov.w` est rendu sans nouvelle extension, la copie étendue sert aux tests).
- **Idiome** : `short f(T *p) { short v = p->m; if (v < 0) return 0; if (250 < v) return 250;
  return v; }`. Avec un retour `long`, `mov.w … ,r0 ; exts.w r0,r1` puis `mov r1,r0` (3 octets).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjAction_8C043774.cpp` 8C04AB94,
  8C04AC5C).

### P8.1121 Multiplicateur négé dont l'adresse sert encore : `fneg` avant la conversion (impasse)

- **Séquence (image)** : `add r0,r6 ; fmov @r6,fr0 ; … ; lds r1,fpul ; fneg fr0 ; float fpul,fr1 ;
  fmul fr0,fr1` puis, plus loin, `fmov fr0,@r6` (remise à zéro du multiplicateur par la même adresse).
- **Obtenu** : `fmov @r6,fr1 ; fneg fr1 ; lds r1,fpul ; float fpul,fr0` (6 octets) pour
  `cur_evp += (short)((float)base_evp * -mult); … mult = 0.0f;`. Les formes `-m * base`, locale
  `float m`, aide inline `undo(float m)`, `cur = (short)(…) + cur` ne changent rien.
- **Lecture** : quand l'adresse n'est pas réutilisée (`mov r4,r0 ; add r1,r0 ; fmov @r0,fr0`),
  la même expression donne l'ordre de l'image (8C046BE8, 8C0457E0, 8C046DC8).
- **permute.py** : MATCH (8C047558) seulement avec `#pragma opt_common_subs off` et une locale
  `float` ; ne compte pas (P8.326). Forme ordinaire non trouvée.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé, non prouvé** (`// near` 8C047558, 8C045D34,
  8C0470C8, 8C0475C4, 8C0460C8 de `units/TObjAction_8C043774.cpp`).

### P8.1122 Garde d'une feuille sur une seule valeur : `switch` à un cas

- **Séquence** : fonction feuille `mov.l @(r0,r4),r0 ; cmp/eq #15,r0 ; bt L ; rts ; nop ; L: …`.
- **Idiome** : `switch (perm_type) { case 15: …; break; }`. Les formes `if (t != 15) return;`,
  `if (t == 15) {…}`, `if (t == 15) {…; return;}` et le `goto` de P7.7 placent le corps avant le
  `rts`. Variante à deux cas (`cmp/eq #2 ; bt ; cmp/eq #3 ; bt ; bra fin`) : `switch` à deux `case`
  (8C046BE8). C'est la forme feuille de P7.26.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjAction_8C043774.cpp` 8C047510,
  8C046BE8, aides inline de 8C0457E0, 8C046CE0).

### P8.1123 Constante étendue par `extu.w` : comparaison avec `(unsigned short)0x1000`

- **Séquence** : `mov.w @r0,r1 ; mov.l lit(0x1000),r0 ; extu.w r1,r1 ; extu.w r0,r0 ; cmp/hs r1,r0 ;
  bf fin`.
- **Idiome** : `if (entity_id <= (unsigned short)0x1000)` (champ `unsigned short`). Écrit
  `0x1001 > entity_id`, `cmp/hi` sans `extu.w` de la constante.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjAction_8C043774.cpp` 8C046BE8).

### P8.1124 Accumulateur initialisé à 0 en tête : le 0 partagé avec `memset`

- **Séquence** : `jsr __nwa ; mov #0,r13` (délai), puis `mov r13,r5` pour chaque `memset(…, 0, n)`,
  et `extu.w r0,r0 ; add r0,r13 ; add r13,r4` pour les décalages successifs.
- **Idiome** : `long t = 0;` déclaré en tête, puis `t += src[1]; f((char *)src + t + 8); t += src[2];`.
  Avec `long t = a + src[2];` (somme écrite d'un coup) ou des `memset` à 0 littéral, autres
  registres et `mov #0,r5` répétés.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TLobby.cpp` 8C01ACFC, 8C01B070).

### P8.1125 Chaîne calculée avant le premier test : locale `const char *` en tête

- **Séquence** : `mov.l lit(@stringBase0),r4 ; mov.l lit(k),r0 ; tst r3,r3 ; bt.s L ; add r0,r4`
  (l'argument de l'appel suivant est prêt avant le `if`).
- **Idiome** : `const char *title = "Information";` en tête, puis `create(title)` après le `if`.
  Avec la chaîne écrite dans l'appel, l'adresse est chargée juste avant le `jsr`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TLobby.cpp` 8C019674).

### P8.1126 Deux `Vec2f` voisins lus par deux littéraux : deux globales distinctes

- **Séquence** : `mov.l lit(8C2EEA0C),r1 ; mov.l @r1,r0 ; mov.l @(4,r1),r3 ; … ; mov.l lit(8C2EEA14),r1 ;
  mov.l @r1,r3` (le second rectangle a son propre littéral).
- **Idiome** : `extern Vec2f pos, size;` (deux globales), `Vec2f pos; Vec2f size; pos = g_pos;
  size = g_size; create(&pos, &size);`. Un tableau `rect[2]` donne `add #8,r6` ou `@(8,rN)`.
  Ordre des locales : la première déclarée est à l'adresse haute (P8.406) ; l'export Ghidra
  (`local_10` = premier mot copié) indique laquelle.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TLobby.cpp` 8C017918, 8C016EA4,
  8C0193B0 et les autres fenêtres).

### P8.1140 Paramètre pointeur post-incrémenté : `o = dst++` dans une récursion d'arbre

- **Séquence** : `mov r5,r12 ; mov r12,r3 ; add #52,r5` puis la copie de 52 octets vers r3 ; le
  résultat de chaque appel récursif revient dans r5 (`mov r0,r5`) et sert de destination suivante.
- **Source** : `NjObject *o = dst++; *o = *src; o->model = model; if (src->child) { o->child = dst;
  dst = clone(src->child, dst, model); } … return dst;`. Avec une locale `next = dst + 1`, mwshc
  garde `next` en r14 et `dst` en r11 (184 octets d'écart) ; une copie `inline` explicite du niveau
  (P8.900) ne change rien. La récursion reste dépliée d'un niveau d'elle-même (P8.782).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss1Dragon.cpp` 8C065468, phase 79).

### P8.1141 Côté d'une comparaison entière : l'opérande écrit à gauche est lu en premier

- **Séquence** : `mov.w @(r0,r14),r1 (hp) ; mov.w @(r0,r14),r0 (seuil) ; cmp/ge r1,r0 ; bf`.
- **Source** : `if (current_hp <= next_hp_threshold)`. L'écriture `next_hp_threshold >= current_hp`
  lit les champs dans l'autre ordre et donne `cmp/ge r0,r1`. Inversement `hp_floor >= current_hp`
  (8C067888) lit `hp_floor` en premier. Pendant entier de P8.51.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss1Dragon.cpp` 8C067990, 8C067888).

### P8.1142 Copies de `Vec3f` en chaîne vers un tableau local : `*p++ = v`

- **Séquence** : sept copies de 12 octets vers la pile, chaque destination calculée depuis la
  précédente (`mov r3,r1 ; add #12,r1 ; mov r1,r11 ; add #12,r11 …`), puis `jsr` avec r15.
- **Source** : `Vec3f pts[7]; Vec3f *p = pts; *p++ = node_points[0]; *p++ = node_points[5]; … *p =
  node_points[17];`. Les affectations `pts[k] = …` donnent des destinations prises depuis r15
  (416 octets d'écart). Pendant structure de P8.761.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss1Dragon.cpp` 8C066F30).

### P8.1143 `case 0: default:` partagés écrits en premier : le bloc du défaut sert de cible au `tst`

- **Séquence** : `tst r0,r0 ; bt L0 ; cmp/eq #1 ; bt L1 ; cmp/eq #2 ; bt L2 ; L0: bra M ; mov #0,r1 ;
  L1: bra M ; mov #1,r1 ; L2: mov #2,r1 ; M:`.
- **Source** : `switch (mode) { case 0: default: idx = 0; break; case 1: idx = 1; break; case 2:
  idx = 2; break; }`. Un `default: idx = 0;` séparé en dernier ajoute un bloc (`bra M ; nop` puis
  `mov #0`). Voisin de P8.269 et P8.390.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss1Dragon.cpp` 8C065714).

### P8.1144 `return 1` dans chaque branche : `bra fin ; mov #1,r0` répété

- **Séquence** : deux blocs (deux envois de paquet dépliés) terminés chacun par `bra fin ; mov #1,r0`.
- **Source** : `if (!mode) { send(13); return 1; } send(11); return 1;`. Un `if … else …` suivi d'un
  seul `return 1;` met `mov #1,r0` en commun (3 octets d'écart).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss1Dragon.cpp` 8C067888, 8C067990).

### P8.1145 Première écriture du cas vrai, puis saut : `else` terminé par `return`

- **Séquence** : `tst r0,r0 ; bt E ; mov #1 ; bra S ; mov.l r1,@(r0,r11)` puis `E: mov #0 … mov.w
  0xFFFF … bra fin`, puis `S:` le reste de la fonction.
- **Source** : `if (controlled) has_rider = 1; else { has_rider = 0; rider_id = 0xFFFF; return; }`
  puis la suite au niveau de la fonction. Un `if (c) { has_rider = 1; …tout… } else { … }` met la
  suite en ligne après la première écriture (237 octets d'écart).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss1Dragon.cpp` 8C068160).

### P8.1146 Trou de pile : tableau local plus grand que son usage

- **Séquence** : cadre de 72 octets ; descripteur de 20 octets à sp+0, pointeurs à sp+20.. (quatre
  au plus servent), `Vec3f` à sp+60 ; 24 octets jamais lus ni écrits.
- **Source** : `Vec3f p; Vec3f *pts[10]; AttackDesc d;` (dernière déclarée à l'adresse basse), le
  même tableau servant à deux boucles (2 puis 4 points). Deux tableaux de portée locale donnent un
  cadre de 56 octets. La taille 10 est la plus petite qui place `p` à sp+60 ; la taille réelle du
  source reste inconnue (au moins 10).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (correspondance ; `units/TBoss1Dragon.cpp`
  8C067DBC).

### P8.1147 Registres échangés sans forme ordinaire : trois impasses de `TBoss1Dragon`

- **Observé** : `TBoss1DragonDamage::hit_target_spheres` 8C0655B4 (indice en r5 et sphère en r6
  dans l'image, l'inverse chez mwshc, 7 octets), `TBoss1Dragon::init_hp_threshold` 8C067144 (`this`
  en r13 et palier en r14, 13 octets), `pick_fireball_target` 8C06718C (drapeau à sp+0 et joueur
  à sp+4, i/j en r11/r10, 61 octets ; `best` non initialisé dans l'image).
- **Essais** : ordre des locales, pointeur local, paramètre réutilisé, `short`/`long`, sens des
  comparaisons ; `tools/permute.py` 3 minutes chacun sans forme ordinaire (8C067144 : 3 octets
  seulement sous `opt_propagation off` avec une forme fausse).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : observé, non prouvé (gardées en `near` dans
  `units/TBoss1Dragon.cpp`).
### P8.1160 Chaîne du pool au-delà de 127 : déplacement en littéral, tables de données d'abord

- **Séquence** : `TBoss2DeRolLe_load_assets` 8C143560 : `mov.l lit(8C320B28),r5 ; mov.l lit(TBoss2DeRolLe_files),r4 ;
  mov.l lit(0x28E),r0 ; add r0,r5 ; jsr load_bml_single`. Le déplacement dépasse 127 : mwshc ne fait pas
  `add #k`, il charge `k` d'un littéral (variante annoncée par P1.7).
- **Idiome** : le pool de l'unité commence par les chaînes des **données** : `const char *nj_names[8] =
  {"boss2_b_derorure_fin_b.nj", …, 0}; const char *njm_names[19] = {…}; BmlFiles files =
  {"bm_boss2_de_rol_le.bml", nj_names, njm_names, 7, 18, 3}; const char *TBoss2DeRolLe_name =
  "TBoss2DeRolLe";`, définies avant la fonction, puis la chaîne littérale de l'appel. Sans ces tables le
  déplacement vaut 0 et l'appel a un `mov.l lit(chaîne)` direct.
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : `s_bm_boss2_de_rol_le_a_bml_8c320db6` (chaîne au milieu
  du bloc). **Preuve** : **prouvé** (`units/TBoss2DeRolLe.cpp` 8C143560).

### P8.1161 Initialisation d'un tableau de structures : pointeur local par tour

- **Séquence** : 8C143560 (nœuds de tentacule `derolle_tentacle_nodes`, 11 × 0x34 octets) :
  `mov r1,r14 ; mul.l r13(52),r14 ; sts macl,r14 ; add r7,r14 ; mov.l r6(15),@r14 ; mov.l r5,@(4,r14) ;
  … fmov fr0,@r3 … ; mov.l r5,@(48,r14)` à chaque tour ; la fonction ne sauve que r13 et r14.
- **Idiome** : `CnkObj *n; for (i = 0; i < 11; i++) { n = &tab[i]; n->evalflags = 0xF; n->model = 0;
  n->pos[0] = 0.0f; … }`, et de même `n = &tab[10]; n->evalflags = 0x1F; n->child = 0;` (écriture par
  `@r3` et `@(44,r3)`). Avec `tab[i].f = 0` écrit champ par champ, mwshc hisse l'adresse de chaque
  champ hors de la boucle : cadre de pile (`add #-32,r15`), r8 à r12 sauvegardés, une centaine
  d'octets de plus.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss2DeRolLe.cpp` 8C143560).

### P8.1162 Boucle dans un `case` imbriqué : compteur local au bloc du `case`

- **Séquence** : `state_tentacle_strikes` 8C148AFC, sous-état 2 : `mov.l lit(0x640),r11 ; bra test ;
  mov #0,r10` puis `mov r9,r1 ; mov r10,r0 ; add r11,r1 ; shll2 r0 ; mov.l @(r0,r1),r4 ; jsr is_state4`.
  Avec le compteur `i` de la fonction (déjà pris par la boucle des articulations du `case 4`), compteur
  et base sont échangés (r11/r10), 6 octets d'écart ; aucune combinaison `i`/`j`/`k` des trois boucles
  ne suffit.
- **Idiome** : `case 2: { long t; ok = 1; (*p1)++; for (t = 0; t < 4; t++) if (!tentacles[t]->is_state4())
  { ok = 0; break; } … }`. Variante de P8.79 et P8.49 : la durée de vie courte du compteur de bloc
  fixe le registre. Trouvé par `permute.py` (copie `long _t = i;` avant la boucle), ramené à la forme
  ordinaire.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss2DeRolLe.cpp` 8C148AFC ; même
  réglage par un second compteur `j` dans `state_lay_mines` 8C149AD0, P8.79).

### P8.1163 Zéro flottant parmi des zéros entiers : l'écrire après eux

- **Séquence** : 8C143560 : `mov.l lit(render_fields),r5 ; fldi0 fr0 ; mov #0,r14 ; fmov fr0,@r5 ; … ;
  mov.l lit(node_index),r13 ; … ; mov.l r14,@r13 ; mov.l r14,@r7 ; mov.l r14,@r6` : la mise à zéro du
  flottant sort en tête, l'adresse de `render_fields` va en r5 et celle de `node_index` en r13.
- **Idiome** : `node_index = 0; capture_index = 0; render_flags = 0; render_fields[0] = 0.0f;
  render_fields[1] = 0.0f; …` (le flottant écrit **après** les trois entiers). Écrit en premier (ordre de
  l'export Ghidra), les deux adresses sont permutées (r13/r5, 12 octets). Trouvé par `permute.py` (avec
  des pragmas `opt_loop_invariants`/`scheduling` en plus, inutiles).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TBoss2DeRolLe.cpp` 8C143560).
### P8.1180 Membre d'un sous-objet par une aide inline qui rend son adresse : décalage non replié

- **Séquence** : `mov.l lit(0x540),r0 ; add r0,r14 ; add #24,r14` puis l'appel (8C028738) ;
  `mov.l lit(0xA0),r1 ; add r1,r0 ; mov.w @(4,r0),r0` (8C028EF8). Le compilateur garde la base du
  sous-objet et ajoute le membre à part.
- **Idiome** : `static inline void *step_effect(StepFx *f) { return f->effect; }` puis
  `spawn(step_effect(&p->step_fx), 0x49)` ; `static inline LockOnTarget *found_target(LockOnFound
  *e) { return &e->target; }` puis `found_target(e)->id == 0xFFFF`. L'accès direct
  (`p->step_fx.effect`, `e->target.id`) replie le décalage (`mov.l lit(0x558)`, `lit(0xA4)`) : DIFF.
  Une aide qui rend un booléen (`target_is_none(&e->target)`) replie aussi et ajoute un `movt`.
- **Niveau** : `-O4`, `r3ide`, `auto_inline off` + `inline_depth(2)`. **Preuve** : **prouvé**
  (`units/TObjPlayer_8C01E5C0.cpp` 8C028738, 8C028EF8).

### P8.1181 Ligne d'une table dans son propre littéral : un symbole externe par ligne

- **Séquence** : un `mov.l` par ligne de la table, chacun vers l'adresse de la ligne
  (`8c2f2d74`, `8c2f2db0`… pour la table 8C2F2D38 de 15 `short` par ligne ; `8c2f2ffc` = élément
  2 de 8C2F2FE4), sans `add #imm` après la base.
- **Idiome** : `extern short motion_row_8C2F2D74[15];` (une déclaration par ligne, `@sym` à
  l'adresse de la ligne), `return motion_row_8C2F2D74[k];` ; `extern FVec3 reset_vector_8C2F2FFC;`
  puis `FVec3 v = reset_vector_8C2F2FFC;`. Le tableau à deux dimensions
  (`player_motion_ids_a[4][i]`) donne la base plus `add #120` : DIFF (impasse 8C02668C de la phase
  78, levée). Les lignes étaient sans doute des tableaux distincts dans la source.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp` 8C02A9F8,
  8C02668C, 8C0297BC).

### P8.1182 Paramètre `void *` des gestionnaires 6x : impasses de registres levées (extension de P8.1080)

- **Séquence** : prologue `mov.l r14 ; mov.l r13 ; sts.l pr ; mov r4,r14`, commande en r14,
  joueur en r13 ; ou, sans registre sauvé, ordre des copies `mov r4,r14` / `sts.l pr`.
- **Idiome** : `extern "C" void sub6xNN_handler(void *arg) { G_X *cmd = (G_X *)arg; … }` (P8.1080).
  Lève trois impasses de la phase 78 : 8C021E84 (6x20, ordre du prologue), 8C022388 (6x25, r13/r14
  inversés ; avec `unsigned short id;` déclaré en dernier), 8C0236B0 (6x83, avec les drapeaux
  déclarés avant `id` et `local = 0;` écrit après `id`). Neuf gestionnaires nouveaux l'emploient
  (8C02A4C8, 8C0233E8, 8C023C74, 8C02432C, 8C02BFD8…).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp`).

### P8.1183 Sous-commande à deux constructeurs : en-tête écrit trois fois

- **Séquence** : `0x1A / 1`, puis un second code et une taille (`0x2B / 6` ; `0x3D / 1` et les
  défauts), puis le vrai code et la taille (`0x2B / 7` ; `0x3F / 6`) : 8C023BB4, 8C020968.
- **Idiome** : une base à constructeur inline (`0x1A, 1`) et une structure dérivée dont le
  constructeur inline écrit le second en-tête et les défauts :
  `struct SubCreateItem : SubCreateItemDC { unsigned char extra[4]; SubCreateItem() {
  header.subcommand = 0x2B; header.size = 6; } };`. Les écritures mortes restent (comme P8.1063).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp` 8C023BB4,
  8C020968). Lecture : la forme DC (6 mots) et la forme V2 (7 mots) de 6x2B en sont l'indice.

### P8.1184 Prédicat inline appelé deux fois : `long remote = !local;` rendu par l'aide

- **Séquence** : deux fois `mov #0,rN ; … ; mov #1,rN ; tst rN,rN ; movt r0 ; tst r0,r0 ; bt fin`
  (8C0233E8), le second test après `TObjPlayer_is_in_lobby`.
- **Idiome** : `static inline long sent_by_other(unsigned short id) { long local = 0; if
  (!dispatching_local_subcommand && id == local_slot) local = 1; long remote = !local; return
  remote; }` puis `if (sent_by_other(id)) { … && sent_by_other(cmd->header.client_id)) … }`. L'aide
  qui rend `local` avec `!sent_by_self(id)` à l'appel donne `bf` sans `movt` : DIFF (confirme
  P8.1061).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp` 8C0233E8).

### P8.1185 Borne à deux côtés en `if … else if` : `bra fin ; mov r4,r0` vers le 0 partagé

- **Séquence** : `cmp/pz r0 ; bt L ; bra st ; mov r4,r0 ; L: mov.l lit(199),r1 ; cmp/gt r1,r0 ;
  bf st ; mov r1,r0 ; st: mov.w r0,@(16,r15)` (8C024D9C, r4 = 0 du constructeur).
- **Idiome** : `long lv = …; if (lv < 0) lv = 0; else if (lv > 199) lv = 199; c.level = lv;`. Le
  ternaire imbriqué `lv < 0 ? 0 : (lv > 199 ? 199 : lv)` copie dans r4 et ajoute deux `bra ; nop` :
  DIFF (à comparer avec P3.12).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp` 8C024D9C).

### P8.1186 Destructeur à nom C : vtable posée par une structure de recouvrement

- **Séquence** : `tst r13,r13 ; bt fin ; mov.l lit(vtable),r1 ; … jsr ; mov.l r1,@(24,r13)` puis
  les appels de libération, `cmp/pl` sur `exts.w` du drapeau et `heap_free` (8C01FA18).
- **Idiome** : `struct VtHolder { char _pad[0x18]; void **vt; };`, `extern void
  *TObjPlayer_vtable[];` (`@sym` 8C26C83C), `((VtHolder *)p)->vt = TObjPlayer_vtable;`, puis
  `if (flags > 0) obj_heap->heap_free(p); return p;` avec `short flags`. Le premier appel
  (`release_action_state(p)`) n'a pas de `mov r13,r4` : r4 vaut encore `p`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp` 8C01FA18).
### P8.1200 Répartiteur vers des fonctions définies plus haut : `#pragma inline_depth(0)` et `case 0`

- **Séquence** : `exts.w r5,r1 ; mov #23,r0 ; cmp/gt r0,r1 ; bf ; bra fin ; cmp/pz r1 ; bt ; bra fin ;
  shll2 r1 ; mova table,r0 ; mov.l @(r0,r1),r0 ; jmp @r0`, puis un bloc `mov.l lit(f),r0 ; jsr @r0 ;
  mov r6,r5 ; bra fin` par cas (8C1E92F4, `player_phase_dispatch`).
- **Idiome** : `switch (a) { case 0: break; case 1: f1(p, b); break; … }` entre `#pragma inline_depth(0)`
  et `#pragma inline_depth(8)`. Les gestionnaires sont définis plus haut : sans le pragma, `-O4` les
  déplie tous (768 octets, cadre de pile). `auto_inline off` autour du répartiteur ne suffit pas
  (il ne règle que la fonction définie). Sans `case 0: break;`, la table commence à 1 (`mov #1 ;
  cmp/ge ; sub r0,r1`) ; l'image a une entrée 0 vers la sortie.
- **Ordre des blocs** : celui des `case` du source (ici 1..15, 18, 16, 19..23).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjWarpBoss_8C1E7C88.cpp` 8C1E92F4).

### P8.1201 Dépliage sur un seul niveau : `#pragma inline_depth(1)` ou `(2)` autour de l'appelant

- **Séquence** : dans 8C1EB2E0, le corps de `player_palette_action_allowed` (8C1EB228) est déplié,
  mais son appel à `player_is_free_to_act` (8C1EB188, défini plus haut) reste `jsr`. Avec
  `inline_depth(8)` (réglage du fichier, P8.1083), notre mwshc déplie aussi le second niveau
  (344 octets contre 200).
- **Idiome** : `#pragma inline_depth(1)` avant la fonction, `#pragma inline_depth(8)` après. Pour
  un appelant qui déplie lui-même cette fonction (8C1EBCCC → 8C1EB2E0 → 8C1EB228 → `jsr` 8C1EB188),
  `inline_depth(2)`. Les aides `static inline` du premier niveau restent dépliées.
- **Limite** : quand le même niveau mêle une aide `inline` à déplier (`is_local`) et une fonction
  à garder en `jsr` (`player_set_death_motion`), aucun réglage ne convient : `(1)` laisse `is_local`
  hors ligne, `(2)` déplie tout (impasses 8C1EF9DC, 8C1F12BC).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjWarpBoss_8C1E7C88.cpp` 8C1EB2E0,
  8C1EBCCC) ; limite observée sur 8C1EF9DC.

### P8.1202 Adresse d'un sous-champ en deux additions : méthode inline qui rend `&flags`

- **Séquence** : `mov.l lit(0x754),r0 ; mov r13,r14 ; add r0,r14 ; add #12,r14 ; mov.l @r14,r0 ;
  and #8,r0` (8C1EAF44) ; `add r1,r14 ; add #48,r14` avant une copie de 44 octets (8C1EB3A8).
- **Idiome** : `struct Attack { … AttackFlags flags; AttackFlags *get_flags() { return &flags; } };`
  puis `AttackFlags *fl = p->attack.get_flags();`. `&p->attack.flags` donne une seule addition
  (`lit(0x760)`). Pour un champ hors de la structure déclarée : `IdList10 *targets() { return
  (IdList10 *)((char *)this + 0x30); }`. Le champ direct (`p->f_784 = cmd->list;`) garde une seule
  addition (8C1EB4B8, même liste).
- **À vérifier** : la forme pourrait lever l'impasse P8.1085 (8C1EAADC, 8C1EBDB4, `add #12,r0`) ;
  non retentée (consigne du lot).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjWarpBoss_8C1E7C88.cpp` 8C1EAF44,
  8C1EB3A8).

### P8.1203 Garder un `jsr` vers une petite fonction définie plus haut : `#pragma auto_inline off` autour de sa définition

- **Séquence** : 8C20BEBC appelle `text_count_chars_since_newline` (8C20B8EC, boucle courte) par
  `jsr`, mais déplie `word_select_text_fits` (8C20B988), défini lui aussi plus haut.
- **Idiome** : `#pragma auto_inline off` avant la définition de 8C20B8EC, `#pragma auto_inline reset`
  après. Le code de 8C20B8EC ne change pas ; ses appelants gardent un `jsr`. Les autres fonctions
  du fichier restent identiques (61/61).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TWindowDD.cpp` 8C20BEBC).

### P8.1204 Décrément flottant testé : `if ((f -= 1.0f) < 0.0f)`

- **Séquence** : `fmov @r1,fr2 ; fldi0 fr0 ; fsub fr1,fr2 ; fcmp/gt fr2,fr0 ; bf.s L ; fmov fr2,@r1`.
- **Idiome** : `if ((p->f_180 -= 1.0f) < 0.0f) { … }`. Deux instructions (`p->f_180 -= 1.0f;
  if (p->f_180 < 0.0f)`) écrivent avant le test et relisent le champ (`fmov fr2,@r1 ; fmov @r1,fr1`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjWarpBoss_8C1E7C88.cpp` 8C1EFD04,
  8C1EFDFC).

### P8.1205 Champ flottant lu avant un appel : locale `float s = p->champ;`

- **Séquence** : `mov.l lit(0x564),r1 ; mov r14,r0 ; add r1,r0 ; fmov @r0,fr15 ; mov.l lit(njSin),r0 ;
  jsr @r0 ; … ; fmul fr0,fr15` (8C1E9FA4).
- **Idiome** : `float s = p->f_564; p->vel.x = s * njSin(a); … s = p->f_564; p->vel.z = s * njCos(a);`.
  `p->f_564 * njSin(a)` appelle d'abord, puis lit le champ. Le champ doit être un vrai `float`
  (une conversion `*(float *)&p->c` donne le même ordre que sans locale).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjWarpBoss_8C1E7C88.cpp` 8C1E9FA4,
  8C1EA808).

### P8.1206 Booléen dépliage : `if (x < 0) return 0; return 1;` dans l'aide

- **Séquence** : seule, la fonction finit par `sub r0,r1 ; cmp/pz r1 ; movt r0` (8C1ECE98) ; dépliée
  dans `return f(p, t);`, l'image a `cmp/pz r1 ; bt L ; bra fin ; mov #0,r0 ; L: mov #1,r0` (8C1ECF7C).
- **Idiome** : écrire la fin de l'aide `if (cost < 0) return 0; return 1;`. Seule, mwshc la réduit
  à `movt` ; dépliée, elle garde les deux retours. `return x >= 0;` donne `movt` dans les deux cas ;
  `if (x >= 0) return 1; return 0;` inverse le test (`bf`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjWarpBoss_8C1E7C88.cpp` 8C1ECE98,
  8C1ECF7C).

### P8.1220 Fonction à arguments structure par valeur : copie `inline` explicite

- **Séquence** : dans l'appelant, `add #-36,r15` puis trois copies de 12 octets (`mov.l @rN,… ;
  mov.l @(4,rN) ; mov.l @(8,rN)`) vers `r15+0`, `r15+12`, `r15+24`, puis le corps de
  `entity_set_xz_velocity_toward` sans `jsr`.
- **Idiome** : `inline void xz_velocity_toward(TObjAction *e, Vec3f from, Vec3f to, float speed)` (copie
  du corps) appelée par `entity_start_move_to`, `entity_chase_point`… La fonction hors ligne
  (8C04467C) garde son propre corps. mwshc ne déplie pas seul une fonction à argument structure par
  valeur (`#pragma auto_inline on` sans effet), alors qu'il déplie une fonction ordinaire définie plus
  haut (`entity_move_with_floor`, `entity_turn_toward_destination`) : ordre du fichier (P8.420).
  Faire passer l'aide par la fonction hors ligne casse celle-ci (une seule copie de pile).
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : variables `local_*` en triple pour un seul
  vecteur. **Preuve** : **prouvé** (`units/TObjAction_8C043774.cpp` 8C0451F0, 8C044854, 8C045368,
  8C044CC0, 8C044F30, 8C044A54).

### P8.1221 Prédicat `long` comparé à 1 : `cmp/eq #1` après `movt`

- **Séquence** : `mov.w @(r0,r14),r0 ; exts.w r0,r0 ; cmp/eq #2,r0 ; movt r0 ; cmp/eq #1,r0 ; bt fin`.
- **Idiome** : `if (is_npc() != 1 && …)` avec `long is_npc() { return player_type == 2; }`. `!is_npc()`
  donne `tst r0,r0 ; bf` (P7.31, P8.1040).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjAction_8C043774.cpp` 8C047DAC).

### P8.1222 Décrément d'un champ réécrit plus tard : `long f = --champ;`

- **Séquence** : `mov.l lit(0x2C8),r1 ; mov r14,r0 ; add r1,r0 ; mov.l @r0,r4 ; add #-1,r4 ;
  mov.l r4,@r0` (adresse du champ gardée), puis `perm_frames = 45` ou `= 0` plus loin.
- **Idiome** : `long f = --perm_frames;`. La forme `long f = perm_frames - 1; perm_frames = f;` (bonne
  quand le champ n'est plus écrit, `update_slow`) donne `mov.l @(r0,r14)` sans adresse gardée.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : observé, non prouvé (`units/TObjAction_8C043774.cpp`
  8C045A00 `// near` : décrément juste, reste l'ordre `fneg`/`float` de P8.1121).

### P8.1223 Ordre des instructions flottantes : la distance avant le rayon

- **Séquence** : `fmov fr4,fr13 ; … fmov @r1,fr14 ; fmul fr4,fr13 ; fmul fr5,fr0 ; fadd fr0,fr13 ;
  fmul fr14,fr14 ; jsr atan2f ; fmul fr14,fr14` (distance en fr13, rayon en fr14).
- **Idiome** : `d = v.x * v.x + v.z * v.z; r = atk->range; r *= r; r *= r;`. Avec `r = range; r *= r;`
  écrit avant `d`, les deux registres sont permutés (10 octets). Trouvé par `tools/permute.py`
  (131 essais, forme ordinaire).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjAction_8C043774.cpp` 8C046260).

### P8.1224 Paramètre `unsigned char` : une seule extension chez l'appelant

- **Séquence** : `mov.b @(r0,r4),r7 ; extu.b r7,r7` (une extension) ; `mov.b @(r0,r4),r4 ;
  extu.b r4,r4 ; add r10,r4` empilé sans nouvelle extension.
- **Idiome** : `void f(…, unsigned char a, long b, unsigned char c, …)` appelée avec `e->b9` et
  `e->b8 - 34` (champs `unsigned char`). Avec des paramètres `long`, mwshc émet `extu.b` deux fois.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TLobby.cpp` 8C01976C,
  `TWindowMenuIconLine_add_game_entry`).

### P8.1225 Paramètre typé contre `void *` et locale convertie

- **Séquence** : l'original copie `r4` dans `r13` dès le prologue ; avec une locale convertie, la copie
  arrive plus tard ou prend un autre registre (r14 au lieu de r10…).
- **Idiome** : déclarer le paramètre avec son type (`void f(StartGameCmd *c)`), ou convertir dans
  chaque expression (`((ArrowColorList *)pkt)->count`) ; pas de `T *c = (T *)p;` en tête. La locale
  convertie compte comme une variable de plus dans l'ordre des registres (P8.406).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TLobby.cpp` 8C019888, 8C01BA80).

### P8.1226 Ordre des opérandes de `cmp/eq` : type de la comparaison et locale

- **Séquence** : `jsr get_cursor ; … mov.l @r1,r1 ; cmp/eq r1,r0` (image) contre `cmp/eq r0,r1`.
- **Idiome** : `(void *)(v = f()) != g_ptr` (comparaison de pointeurs) donne `cmp/eq r1,r0` ;
  `(v = f()) != (long)g_ptr` donne l'ordre inverse. De même `long id = recs[i].client_id;
  if (id != self_id …)` donne `cmp/eq r11,r4` là où `recs[i].client_id != self_id` (dans un sens ou
  dans l'autre) donne `cmp/eq r4,r11`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TLobby.cpp` 8C016688, 8C019D60).

### P8.1227 Affectation recopiée dans les deux branches

- **Séquence** : fin de la branche 1 : `mov.l lit(lobby_state),r1 ; mov #1,r0 ; bra L ;
  mov.l r0,@r1` ; fin de la branche 2 : même écriture puis L.
- **Idiome** : `if (r == 0) { …; lobby_state = 1; } else { …; lobby_state = 1; }`. Écrite une fois
  après le `if`, l'affectation est partagée (un seul `mov.l r0,@r1`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TLobby.cpp` 8C01947C).

### P8.1228 Retour 0 écrit en dernier : `if (ok) { … } else return 0;`

- **Séquence** : le test saute vers un bloc `bra fin ; mov #0,r0` (ou `fldi0 fr0`) rangé après tout
  le corps utile ; avec `if (!ok) return 0;` en tête, le `mov #0,r0` arrive dans le délai du premier
  saut.
- **Idiome** : `} else if (o->stats) { … } else { return 0; }` (8C044000) ; `if (ok) { …; return
  dist; } return 0.0f;` (8C044CC0) ; `if (entity_find_floor(…)) { … return 1; } return 0;`
  (8C044534).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjAction_8C043774.cpp` 8C044000,
  8C044CC0, 8C044534).

### P8.1240 En-tête short lu dans une locale long

- **Séquence** : `mov.w @r14,r0 ; exts.w r0,r1 ; cmp/eq r11,r1` (r11 = -1 hissé), puis
  `mov r1,r0 ; and #1,r0` sur le même registre. Avec `*p != -1` puis `*p & 1`, mwshc relit `*p`
  (`mov.w @r14,r3`) et compare -1 en `short` (`exts.w r11,r0`).
- **Idiome** : `long f; while ((f = *p) != -1) { if (f & 1) … else if (f & 2) … }` sur une table
  de `short`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/vt8C26C9D0.cpp` 8C03153C, 8C0315D8).

### P8.1241 Deux valeurs testées par un switch

- **Séquence** : `cmp/eq #1,r0 ; bt L ; cmp/eq #2,r0 ; bt L ; bra défaut ; nop`, bloc L puis bloc
  par défaut. `if (a == 1 || a == 2)` donne `add #-1,r0 ; mov #1,r1 ; cmp/hs r0,r1` (intervalle).
- **Idiome** : `switch ((long)get_current_map_area()) { case 1: case 2: …; break; default: …; break; }`.
  Même forme pour `case 0: case 15:` (`tst ; bt ; cmp/eq #15`).
- **Note** : `switch ((long)f())` sur une fonction qui rend `void *` compare en non signé
  (`cmp/hi`, `cmp/hs`) ; passer par `long area = (long)f(); switch (area)` rend `cmp/gt`, `cmp/ge`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/vt8C26C9D0.cpp` 8C0316EC, 8C031790,
  8C030DC4).

### P8.1242 Littéral non signé et registre de la constante hissée

- **Séquence** : deux masques hissés dans des registres sauvegardés (0x2000 et 0x400, ou 0x4000 et
  -1) ; l'image et mwshc les rangent dans r8/r14 (ou r5/r6) en ordre inverse.
- **Idiome** : écrire le littéral en non signé là où il est posé sur un champ `unsigned long` :
  `m->flags |= 0x4000U;`, `s->flags |= 0x2000U;`. `tools/permute.py` a trouvé
  `|= (unsigned long)0x4000` ; `0x4000U` est la forme ordinaire.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/vt8C26C9D0.cpp` 8C032748, 8C03280C).

### P8.1243 Pointeur chargé avant le test intérieur

- **Séquence** : `cmp/hs r0,r1 ; bf.s fin ; mov.l @(48,r3),r3` (tableau chargé dans le délai), puis
  `mov.l @(8,r4),r1 ; shll2 r0 ; mov.l r1,@(r0,r3)`. Avec `if (q && i <= 0xFF) q->regs[i] = v;`,
  le `shll2` passe avant la lecture de `v` et le tableau est lu après le saut.
- **Idiome** : `if (q) { long *regs = q->regs; if (i <= 0xFF) regs[i] = v; }`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TQuestThread.cpp` 8C17389C).

### P8.1244 set_imask du SDK en asm inline

- **Séquence** : `stc sr,r1 ; mov.l lit(FFFFFF0F),r0 ; and r0,r1 ; mov.l lit(F0),r0 ; or r0,r1 ;
  ldc r1,sr` (niveau 15) ; sans le `or` pour le niveau 0.
- **Idiome** : `set_imask(15)` de `Sh4.h` (Katana, CodeWarrior) : `static inline` avec deux blocs
  `asm { STC SR, sr }` / `asm { LDC sr, SR }`. mwshc ne connaît pas l'intrinsèque `set_imask` sans
  cette définition. La fonction entière suit `sbInitSystem`/`sbExitSystem` de `sbinit.c`.
- **Niveau** : `-O4`. `system_init` ne correspond qu'avec `r3ide` (ordre du `or 0x0D000000` de
  `WORK_END`) ; les deux fonctions d'arrêt correspondent aussi avec mwshc du 21 mars.
- **Preuve** : **prouvé** (`units/vt8C26C9D0.cpp` 8C03071C, 8C030864, 8C0308EC).

### P8.1245 Operator new de classe qui bloque si l'allocation échoue

- **Séquence** : `jsr THeap::heap_alloc ; mov #k,r5 ; tst r0,r0 ; bf.s L ; mov r0,r14 ; bra . ;
  nop ; L: tst r0,r0 ; bt fin` puis l'appel du constructeur. Le constructeur défini plus haut dans
  le fichier est déplié (`TQuestThread_create`).
- **Idiome** : dans la classe, `void *operator new(unsigned long size) { void *p =
  obj_heap->heap_alloc(size); if (!p) for (;;) ; return p; }` ; l'appelant écrit seulement
  `return new T(parent);`. Après un `new`, `if (t) { …; return t; } else { for (;;) ; }` range la
  boucle infinie en dernier.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TQuestThread.cpp` 8C174520, 8C174850,
  8C174BAC, 8C1739D4, 8C173A88, 8C1742D4).

### P8.1246 Incrément écrit dans chaque branche

- **Séquence** : `add #12,r12` (ou `add #60,r14`) dans chaque chemin, souvent dans le délai du `bra`
  vers l'incrément du compteur ; un seul `dst++` après le `if` donne un seul `add` à l'étiquette.
- **Idiome** : `if (o->flags & 0x100) { dst++; o++; } else if (trop) { dst->obj = 0; dst++; } else
  { …; dst++; … o++; }`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/vt8C26C9D0.cpp` 8C030E2C) ; la même
  forme laisse 8C031C98 en near (bloc rangé ailleurs, docs/183-units-77-lot1.md).
### P8.1260 Sous-tableau d'une table globale : symbole propre à son adresse

- **Séquence** : `mov.l lit(T+k),r0 ; shll2 r3 ; mov.l @(r0,r3),r3` (ou copie de 8 octets depuis
  `T+k`), sans `add #k` après le littéral.
- **Idiome** : un `extern` déclaré à l'adresse `T+k` (`panbara_merged_angles[side]` à 8C322860 ;
  `PanHit panbara_hit_melee` 8C322868 et `panbara_hit_plain` 8C322870, passés par valeur). Écrire
  `T[side + 10]` ou `T.champ[side]` (structure englobante) donne `add #40` après le littéral (P8.23).
- **Lecture Ghidra** : `TObjEnePanBARA_enemy_params[side + 10]`, `[0xc]`, `[0xe]` : la table u32[15]
  de globals.csv couvre en fait plusieurs objets.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjEnePanBARA.cpp` 8C15EB48,
  8C15F088).

### P8.1261 Comparaison de deux locales : `b < a` contre `a > b`

- **Séquence** : `exts.w r12,r4 ; exts.w r13,r3 ; cmp/gt r4,r3` (pow en r13, dex en r12).
- **Idiome** : `if (dex < pow && mind < pow)` ; `pow > dex` charge les opérandes dans l'ordre
  inverse (`cmp/gt r3,r4`). Même sens que P8.840, entre deux locales.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemMag.cpp` 8C07F2A8).

### P8.1262 `MAX(MAX(a, b), c)` en macro : résultat dans une locale `long`

- **Séquence** : `a > b` évalué deux fois (`bra` vers un `mov` du gagnant), puis `exts.w r0,r3` une
  seule fois et trois `cmp/eq r3,r0` contre a, b, c.
- **Idiome** : `#define MAG_MAX(a, b) ((a) > (b) ? (a) : (b))` et `long mx = MAG_MAX(MAG_MAX(pow,
  dex), mind);` (locales `short`). Une locale `short` réétend `mx` à chaque comparaison ; la forme
  `((b) < (a) ? …)` change l'ordre des registres. Voir P3.12.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemMag.cpp` 8C07F2A8).

### P8.1263 Élément relu après une écriture : locale gardée à travers `new`

- **Séquence** : `mov.l @(r0,r5),r11 ; tst r11,r11` après `subs[i]->flags |= 2`, puis r11 passé au
  constructeur après `heap_alloc`.
- **Idiome** : `TObject *t = subs[i]; if (t) new TItemTimer(t, f, 30);`. Écrire `subs[i]` dans les
  arguments du `new` le relit après l'allocation (registres décalés).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemMag.cpp` 8C07FFF8).

### P8.1264 Aide inline de sous-structure à paramètre `signed char` : constante -1 partagée

- **Séquence** : `mov #-1,r12` hissé, `cmp/eq r12,r3` puis `mov.b r12,@(r0,r1)` ; `add r10,r1 ;
  mov.l #0x88,r0 ; add r0,r1` (décalages non repliés, P8.825).
- **Idiome** : `void clear_level(short i, signed char v) { ((signed char *)levels)[i] = v; }` et
  `owner->pb.clear_level(pb, -1)` après `if (pb != -1)`. Un paramètre `unsigned char` charge 0xFF
  du réservoir ; l'écriture directe `pb.levels[pb] = -1` replie 0x4A0. De même `clear_gauge()` pour
  `+0x418` puis `add #64`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemMag.cpp` 8C07D680).

### P8.1265 `switch` sur `f & 0xF` d'un champ non signé : `(long)f & 0xF` et `case 0:` vide

- **Séquence** : `and #15,r0 ; mov #8,r1 ; cmp/gt r1,r0 ; bt fin ; cmp/pz r0 ; bf fin` puis table
  depuis 0 (entrée 0 vers la sortie).
- **Idiome** : `switch ((long)trigger_flags & 0xF) { case 0: break; case 1: … }`. `(long)(f &
  0xF)` est ignoré (`cmp/hi`) ; sans `case 0:` la table part de 1 (`cmp/ge` puis `sub`). Complète
  P5.17 et P7.25.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemMag.cpp` 8C07D9C4).

### P8.1266 Prédicat inline : `!(x & k)` contre `(x & k) == 0`

- **Séquence** : `tst #64,r0 ; movt r0 ; tst r0,r0 ; bt` ; `(x & 64) == 0` donne `and #64,r0 ; tst
  r0,r0 ; movt`.
- **Idiome** : `long is_drawn() { return !(motion_flags & 0x40); }` dans une condition. Voir P8.824.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemMag.cpp` 8C07D83C).

### P8.1267 Paramètre `short` ou `signed char` : pas d'extension chez l'appelant

- **Séquence** : `mov.w @(4,r14),r0 ; mov r0,r5` (ou `mov.b @(6,r0),r0 ; mov r0,r5`) avant le `jsr`.
- **Idiome** : `mag_stats_add_def(MagStats *s, short v)`, `item_set_code_byte2(m, short v)` (résultat
  `short` de `mag_get_level`), `mag_stats_add_photon_blast(short *s, signed char pb)`. Un
  paramètre `long` ajoute `exts.w` / `exts.b`. Pendant signé de P8.1224.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TItemMag.cpp` 8C07E004, 8C07EBC4).

### P8.1268 Mémorisation de l'état précédent : précédent lu en premier (observé, non prouvé)

- **Séquence** : `mov.l #0x390,r4 ; mov r4,r0 ; mov.l @(r0,r14),r3 ; mov.l #0x394,r0 ; mov.l
  @(r0,r14),r1 ; cmp/eq r1,r3 ; bt ; mov r4,r0 ; mov.l r1,@(r0,r14)`.
- **Idiome cherché** : `if (ai_state != prev_state) prev_state = ai_state; ai_state = s;`.
  mwshc lit toujours l'état courant (+0x394) d'abord, quel que soit l'ordre écrit (locales, `long &`,
  pointeur, `int`/`unsigned`, `old` avant l'écriture, permute.py 3 001 essais). La forme dépliée
  avec `s = prev_state` (update_flinch) correspond : l'argument force la lecture en tête.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **observé, non prouvé** (8C15ED10 et les 13 mises à jour
  de TObjEnePanBARA qui le déplient, docs/183-units-77-lot2.md).
### P8.1280 Masque `& 0xFFFFFFF0` comparé à `-16` : constante partagée dans un registre

- **Séquence** : `mov #-16,r3 ; mov r3,r1 ; and rV,r1 ; cmp/eq r3,r1` (la constante sert au masque et à la comparaison).
- **Idiome** : `(v & 0xFFFFFFF0) == -16` ; écrit `== 0xFFFFFFF0`, mwshc rend `and` sur r0 puis `cmp/eq #-16,r0` et décale les registres.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé (`units/TWindowSubItem.cpp` 8C1A3C08 ; 8C1A3248 `grey_out_traps`, impasse de la phase 69 levée). `permute.py` a trouvé la forme `== (short)0xFFFFFFF0` en 124 essais ; `== -16` est la forme ordinaire.**

### P8.1281 Constructeur dérivé hors ligne : la base est dépliée, son aide ne l'est qu'avec `inline_depth(2)`

- **Séquence** : le constructeur dérivé déplie le constructeur de base défini plus haut, mais la base y garde un `jsr` vers une petite aide (ou `operator new`) que l'image déplie aussi.
- **Idiome** : `#pragma push` / `#pragma inline_depth(2)` autour du seul constructeur dérivé, puis `#pragma pop`. Les fabriques `create` (constructeur inline de la classe fille) gardent au contraire le `jsr` vers le constructeur de base à la profondeur par défaut : même règle, la base y est au niveau 2. Le destructeur implicite émis en fin de fichier suit le réglage en vigueur en fin de fichier (`#pragma inline_depth(2)` placé juste avant la fin).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé (`units/TWindowSubAreaMapDisp.cpp` 8C1D87A4 ; `units/TObjAreaWarpEnding.cpp` 8C088B24, 8C089278, destructeur implicite 8C08A694). Voir P3.9 et P4.24.**

### P8.1282 `switch` à table : blocs dans l'ordre du source, le dernier tombe vers `rts`

- **Séquence** : table de sauts ; chaque bloc finit par `rts` avec l'écriture dans le délai, sauf le dernier rangé, qui tombe sur le `rts ; nop` final.
- **Idiome** : l'ordre des `case` du source fixe l'ordre des blocs (P7.13 vaut aussi pour les tables) : `case 3 … case 7`, puis `case 0: case 1: case 2:` en dernier (8C1A4078). Une table dont les entrées 3..7 mènent à la fin demande des `case 3: … case 7: break;` vides (8C1A40E0 ; sans eux, mwshc fait une chaîne de `cmp/eq`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé (`units/TWindowSubItem.cpp` 8C1A4078, 8C1A40E0).**

### P8.1283 `switch (x) { case 0: …; break; default: …; }` sur une globale : `tst ; bt ; bra ; nop`

- **Séquence** : `mov.l @g,r0 ; tst r0,r0 ; bt L0 ; bra Ldef ; nop` (le cas 0 suit le `bra`).
- **Idiome** : `switch (language) { case 0: …; break; default: …; break; }` ; `if (language == 0) … else …` donne `bf` direct.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé (`units/TObjAreaWarpEnding.cpp` 8C08A51C, texte « Epilogue »).**

### P8.1284 Branche courte terminée par `return;` : saut vers l'épilogue, délai propre

- **Séquence** : une branche finit par `mov.w r0,@(4,r14) ; bra fin ; nop` (ou `bra fin ; mov r14,r0` dans un constructeur) au lieu de partager la suite.
- **Idiome** : `if (!ok) { …; return; }` puis le reste hors `else` ; de même `if (e) { … } else { close(); }` quand le test saute vers le bloc rangé en dernier.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé (`units/TObjAreaWarpEnding.cpp` 8C088D54, 8C0894B0, constructeur 8C08970C).**

### P8.1285 Rectangle : `q.x2 = q.x1 + w` relit le champ écrit

- **Séquence** : `fmov fr0,@(r0,r15)` (x1) puis `fmov @r2,fr1 ; fadd` sur la même adresse pour x2.
- **Idiome** : `q.x1 = X; q.y1 = Y; q.x2 = q.x1 + 12.0f; q.y2 = q.y1 + 14.0f;` ; avec `q.x2 = 28.0f` ou `X + 12.0f` la relecture disparaît.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé (`units/TWindowSubAreaMapDisp.cpp` 8C1D8200 ; `units/TWindowSubItem.cpp` 8C1A2E84).**

### P8.1286 `n <= 0` contre `n < 1` : `cmp/pl` contre `mov #1 ; cmp/gt`

- **Séquence** : `mov.w @(r0,r12),r0 ; exts.w r0,r0 ; cmp/pl r0 ; bt suite`.
- **Idiome** : `if (m->line_count <= 0)` ; `< 1` charge 1 dans un registre et décale l'allocation.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé (`units/TWindowSubItem.cpp` 8C1A3110).**

### P8.1287 Accesseur `!(f & 1)` contre `(f & 1) == 0` : `tst #1 ; movt` contre `and #1 ; tst ; movt`

- **Séquence** : `tst #1,r0 ; movt r0 ; tst r0,r0 ; bt`.
- **Idiome** : `long is_closed() { return !(window_flags & 1); }` (inline) ; `return (window_flags & 1) == 0;` donne `and #1,r0 ; tst r0,r0 ; movt r0`.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé (`units/TWindowSubAreaMapDisp.cpp` 8C1D8470).**

### P8.1288 Agrégat local `{a, b}` : copie depuis les données ; champs écrits un à un : `mova`

- **Séquence** : `fmov @r0,fr0` après `mova` pour chaque champ, sans lecture d'un objet de `.data`.
- **Idiome** : `Size2f p; p.w = 400.0f; p.h = 250.0f;` ; `Size2f p = {400.0f, 250.0f};` recopie un objet anonyme de `.data` (`@N`). À l'inverse `Vec3f d = {0.0f, 0.0f, -3.0f};` recopie bien l'objet 8C30B9D4 (`@114` dans l'objet compilé, à déclarer par `@sym`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé (`units/TObjAreaWarpEnding.cpp` 8C088CA0, 8C0893C4, 8C08A51C ; agrégat copié 8C088E8C).**

### P8.1289 Deux vecteurs locaux : le premier déclaré prend l'adresse haute

- **Séquence** : le vecteur initialisé est à `@(0,r15)`, l'autre à `@(12,r15)`.
- **Idiome** : `Vec3f a; Vec3f d = {…};` (a déclaré d'abord) ; dans l'ordre inverse, les deux zones s'échangent.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé (`units/TObjAreaWarpEnding.cpp` 8C088E8C).**
### P8.1300 Drapeau « commande locale » par aide inline : `mov.w @(2,rC),r0` dans le délai

- **Séquence** : `mov.l @r0,r1 ; mov r13,r3 ; … ; mov.w @(2,r14),r0 ; tst r1,r1 ; bf.s L ; mov r13,rX` : l'identifiant de la commande est lu avant le test du drapeau global `dispatching_local_subcommand`, puis le booléen local est testé (`tst r3 ; bf`).
- **Idiome** : `static inline long sent_by_self(unsigned short id) { long local = 0; if (!dispatching_local_subcommand && id == local_slot) local = 1; return local; }` puis `if (!sent_by_self(cmd->header.client_id) && …) ok = 1;`. Écrit en ligne (`long local = 0; if (…) local = 1; if (!local && …)`), le drapeau est chargé dans r0 et l'identifiant après le test. Avec `sent_by_other` (rend `!local`), un `movt` de trop apparaît.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp` 8C02679C (6x2C), 8C023884 (6x2A, impasse de la phase 79 levée). Sans effet sur 8C02A624 (registres r3/r6 permutés, pire).)

### P8.1301 Zéros flottants en chaîne : `a = b = c = 0.0f`

- **Séquence** : suite de `fmov fr0,@rN` dont les adresses sont calculées avant les écritures entières qui précèdent (pool : `0x3A0` avant `0x6D4`).
- **Idiome** : `p->velocity_x = p->velocity_y = p->velocity_z = p->walk_to_pos.x = p->walk_to_pos.y = p->walk_to_pos.z = 0.0f;` (l'ordre d'écriture va de droite à gauche). Six affectations séparées donnent les mêmes écritures mais l'adresse `+0x3A0` est chargée plus tôt.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp` 8C020444.)

### P8.1302 Copie d'un mot par structure de 4 octets : adresses par `add`

- **Séquence** : `mov r14,r0 ; mov.l lit(0x94),r1 ; add r1,r0 ; mov.l @r0,r4 ; … ; mov.l lit(0x7E0),r0 ; add r0,r6 ; mov.l r4,@r6` au milieu de copies de structures, là où une affectation de champ donne `mov.l @(r0,r14),r6 ; mov.l r6,@(r0,r13)`.
- **Idiome** : `*(Word4 *)&p->death_flags = *(Word4 *)&d->death_flags;` avec `struct Word4 { unsigned long v; };`. Le champ d'origine est sans doute un membre structure de 4 octets (forme à vérifier).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp` 8C020598.)

### P8.1303 Historique `(x, z)` : base `+0x630` et coordonnées lues avant les écritures

- **Séquence** : `mov.l lit(0x630),r1 ; add r1,r3 ; fmov @r0,fr0 ; shll2 r5 ; shll r5 ; fmov @r6,fr1 ; add r5,r3 ; mov.l lit(0x634),r1 ; … ; fmov fr0,@r3 ; … ; fmov fr1,@r0`.
- **Idiome** : `unsigned long i = *ip; float x = p->pos.x; float z = p->pos.z; (&p->pos_history_x)[i * 2] = x; (&p->pos_history_z)[i * 2] = z;` : 16 couples depuis `+0x630` (et non un tableau `[16][2]` en `+0x638`). Écrit `pos_history[*ip][0] = …`, la base est fausse de 8 octets (impasse de la phase 78).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp` 8C024840 (impasse levée).)

### P8.1304 Deux envois identiques : la variable de l'aide inline va en bas de pile

- **Séquence** : deux blocs `mov #26,r0 ; mov.b r0,@rS…` : l'image place le premier envoi en `@r15` et le second en `@(4,r15)`.
- **Idiome** : premier envoi par une aide inline (`send_release_hold(p)`, corps de 8C02688C), second écrit en ligne dans le bloc `if`. Deux blocs en ligne, ou deux appels inline, ou l'ordre inverse donnent `@(4,r15)` pour le premier.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp` 8C02718C.)

### P8.1305 `mov rP,r4` avant l'appel d'une fonction « sans paramètre »

- **Séquence** : `mov r11,r4 ; mov.b r0,@(12,r15) ; … ; jsr @r1` vers 8C02C0C4 (`get_effective_floor`), dont le corps ne lit pas r4.
- **Idiome** : le prototype prend le joueur : `unsigned long get_effective_floor(TObjPlayer *p)` (paramètre non lu ; même appel dans `units/TObjWarpBoss_8C1E7C88.cpp`). La définition de 8C02C0C4 reste identique à l'octet.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp` 8C023738 ; point à vérifier : `signatures.csv` donne `(void)`.)

### P8.1306 Emplacement d'équipement : locale distincte du paramètre

- **Séquence** : le paramètre `slot` reste en r6 pendant le bornage, puis `mov r6,r14` juste avant l'appel virtuel ; dans l'autre branche `exts.w r0,r14`.
- **Idiome** : `long s; … if (unit) { if (slot < 9 || slot > 12) slot = 9; s = slot; it->set_equip_slot(slot); } else s = it->get_equip_slot();` (et `(unsigned char)` sur les octets testés). Avec le seul paramètre, il est copié en r14 dès le prologue.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp` 8C022428.)

### P8.1307 Bornage par aide inline : le paramètre est borné dans r5 puis copié

- **Séquence** : `cmp/pz r5 ; bt L ; bra M ; mov #0,r5 ; L: … mov r0,r5 ; M: … mov r5,r11` : la borne se fait dans le registre d'argument, la copie en registre sauvegardé vient après.
- **Idiome** : `n = clamp_level(lvl);` avec `static inline long clamp_level(long l) { if (l < 0) l = 0; else if (l > 199) l = 199; return l; }`. Le bornage en ligne (ou suivi de `n = lvl;`) borne directement dans le registre sauvegardé (forme de 8C027B60, prouvée aussi).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp` 8C025178.)

### P8.1308 Profondeur d'inline 2 : une aide appelée au troisième niveau reste un `jsr`

- **Séquence** : un `jsr` inattendu vers une aide `static inline` (ici `alt_empty`) quand elle est appelée depuis une aide elle-même inline dans une aide inline.
- **Idiome** : avec `#pragma inline_depth(2)`, seuls deux niveaux sont dépliés. Écrire la sélection de palette en ligne dans l'aide de premier niveau (`slot0_uses_target`), en gardant `alt_empty` (prédicat `movt`).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp` 8C028B3C.)

### P8.1309 `switch` sur une valeur non signée : `cmp/hi` ; locale `long` pour `cmp/gt`

- **Séquence** : `cmp/pl r0 ; bt L ; tst r0,r0 ; bt cas0 ; … ; mov #15,r1 ; cmp/gt r1,r0 ; … ; cmp/ge r1,r0` (bornes signées de la table).
- **Idiome** : `long a = get_current_map_area(); switch (a) { case 0: case 11: … case 15: … }`. `switch ((long)get_current_map_area())` donne encore `cmp/hi` et `cmp/hs` (le transtypage dans le `switch` ne suffit pas).
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp` 8C02C1D4.)

### P8.1310 Gardes mémoire basse répétées : aide inline, registres neufs à chaque garde

- **Séquence** : cinq boucles de garde (`mov.l lit(8C004000),r4 ; mov.l lit(0x1000),r3 ; bra ; mov #0,r1`) ; après un appel, l'image garde r1 pour le compteur et r3 pour la borne.
- **Idiome** : `static inline void low_ram_check() { unsigned long *g = low_ram_guard; short i; CHECK_LOW_RAM_GUARD(g, i) }` appelée cinq fois. La macro répétée avec les mêmes locales `g`/`i` permute r1 et r3 après le troisième appel.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp` 8C01E648.)

### P8.1311 Multiplicateur d'état relu et remis à zéro : pointeur `float *` local

- **Séquence** : `mov r4,r6 ; add r1,r6 ; fmov @r6,fr0 ; … fneg fr0 ; float fpul,fr1 ; fmul fr0,fr1` puis `fmov fr0,@r6` (remise à zéro par le même registre).
- **Idiome** : `float *m = &p->stat_blocks[0].mult; p->cur_evp += (short)(p->base_evp * -*m); … *m = 0.0f;`. L'accès direct au champ charge le multiplicateur dans fr1 (fr0/fr1 permutés) ; l'ordre des opérandes du produit est sans effet.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp` 8C029E24.)

### P8.1312 Résultat booléen final dans un registre sauvegardé : `ok = … != 0; return ok;`

- **Séquence** : après le dernier appel : `tst r0,r0 ; subc r12,r12 ; add #1,r12 ; mov r12,r0` (r12 sauvegardé en prologue sans autre usage).
- **Idiome** : `long ok; … ok = it->all_parents_unqueued_for_destruction() != 0; return ok;` (locale déclarée en tête). `return f() != 0;` fusionne le test avec le retour précédent (`bt` au lieu de `bf ; bra`) et n'utilise pas r12.
- **Niveau** : `-O4`, `r3ide`. **Preuve** : **prouvé** (`units/TObjPlayer_8C01E5C0.cpp` 8C028FE8, 8C029104.)
### P8.1320 Test de nullité sur le membre puis copie : `bra` mort après le retour anticipé

- **Séquence** : `mov.l @r4,r1 ; tst r1,r1 ; bf test ; rts ; mov #1,r0 ; bra test ; nop` puis le corps
  de la boucle et son test en bas. Le `bra test ; nop` est inatteignable.
- **Idiome** : `if (data == 0) return 1; unsigned short *p = data; while (*p) { if (*p++ != 0x20)
  return 0; } return 1;`. Avec `unsigned short *p = data; if (p == 0) return 1;`, le `bra` mort
  disparaît (27 octets d'écart).
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : rien de visible (code mort).
- **Preuve** : **prouvé** (`units/text_8C04BF50.cpp` 8C04C2FC ; `permute.py` a d'abord trouvé une
  copie `T *t = p;`, même forme).

### P8.1321 Locaux sur la pile : adresse par déclaration, écriture par affectation

- **Séquence** : trois mots de pile passés par adresse ; le premier déclaré est à l'adresse haute
  (`@(8,r15)`), le dernier à `@r15`. Les zéros sont écrits dans l'ordre des affectations.
- **Idiome** : `long x, y, count; count = 0; y = 0; x = 0;` donne `x` à `@(8)` et les écritures
  `@r15`, `@(4)`, `@(8)`. `long x = 0, y = 0, count = 0;` écrit `@(8)` en premier (2 octets d'écart).
  Dans une aide inline, la même règle vaut pour ses propres locaux.
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : trois `local_` mis à zéro.
- **Preuve** : **prouvé** (`units/text_8C04BF50.cpp` 8C04C070 ; aide `would_overflow` dépliée dans
  8C04C324 et 8C04C500).

### P8.1322 Octet d'une chaîne élargi : `*s++ & 0xFF` contre `(unsigned char)*s++`

- **Séquence** : `mov.b @rS,r0 ; exts.b r0,r0 ; add #1,rS ; extu.b r0,rN`.
- **Idiome** : `unsigned short ch = *s++ & 0xFF;` (`char *s`). `(unsigned char)*s++` donne
  `mov.b ; extu.b` sans `exts.b` (second octet Shift-JIS de 8C04C464, prouvé sous cette forme).
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : `(ushort)(byte)*s`, sans différence visible.
- **Preuve** : **prouvé** (`units/text_8C04BF50.cpp` 8C04C464, 8C04C500).

### P8.1323 Pointeur sur une structure imbriquée : le décalage n'est pas replié

- **Séquence** : `mov.l #0x430,r0 ; mov rC,r3 ; add r0,r3 ; add #16,r3 ; mov.w rI,@r3 ;
  mov.w r0,@(2,r3)`, alors que les autres accès au même champ utilisent `@(r0,rC)` avec `0x440`.
- **Idiome** : `LockOnTargets *tg = &c->tg; LockOnRef *r = &tg->action; r->id = id; r->b = b;
  r->c = cc;`. `&c->tg.action` (un seul pointeur) donne `0x440` replié ; `tg->action.id` donne
  `@(16,r4)` ; une aide inline membre ne change rien.
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : `*(short *)(c + 0x440) = id` (le pointeur
  disparaît).
- **Preuve** : **prouvé** (`units/TLockOnCursor.cpp` 8C0D9498).

### P8.1324 Intervalle par soustraction non signée : `(unsigned long)(x - k) <= n`

- **Séquence** : `add #-9,r13 ; mov #1,r0 ; cmp/hs r13,r0 ; bf non`.
- **Idiome** : `if ((unsigned long)(id - 9) <= 1) return 15;` (`long id`). `if (id >= 9 && id <= 10)`
  et `switch (id) { case 9: case 10: }` gardent deux comparaisons.
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : `if (id - 9U < 2)`.
- **Preuve** : **prouvé** (`units/TLockOnCursor.cpp` 8C0D9F48).

### P8.1325 Aide inline `(f & m) == 0` contre `!(f & m)`

- **Séquence** : `mov.l @(32,r4),r0 ; and #2,r0 ; tst r0,r0 ; movt r0 ; tst r0,r0 ; bt fin`.
- **Idiome** : `static inline long cursor_free(T *c) { return (c->f_20 & 2) == 0; }` puis
  `if (cursor_free(c))`. `return !(c->f_20 & 2);` donne `tst #2,r0 ; movt r0 ; tst r0,r0` (P8.109).
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : `if ((f & 2) == 0)`.
- **Preuve** : **prouvé** (`units/TLockOnCursor.cpp` 8C0D9608, 8C0D9498).

### P8.1326 `switch` à défaut explicite et retour final : deux blocs de retour 0

- **Séquence** : table de sauts ; en fin de fonction `bra fin ; mov #0,r0` (cible du défaut et des
  cas absents de la table) puis `mov #0,r0` (cible des tests échoués dans les cas), puis `fin`.
- **Idiome** : `switch (type) { case 1: if (f()) return 1; break; … case 6: return id + 3;
  default: return 0; } return 0;` (pas d'étiquette `case 5`). Sans `default`, un seul bloc.
- **Niveau** : `-O4`, `r3ide`. **Lecture Ghidra** : deux `return 0` confondus.
- **Preuve** : **prouvé** (`units/TLockOnCursor.cpp` 8C0D9F48).

## 9. Limites connues

### Le blocage « `this` en dernier »

Pour un appel qui suit un autre appel, l'image place la copie de `this` (ou un autre registre
préparé tôt) **dans le délai du `jsr`**, après les autres arguments. `mwshc` 2.4 la place en
premier. Le reste de la fonction (registres, pool, branches) est identique. Cas de référence,
slot 52 de `TItemWpnBlade` (8C077C24) :

```text
image : mov.l lit(0x13c),r0 ; mov #35,r6 ; mov.l @(r0,r14),r5 ; mov.l lit(fn),r0 ; jsr @r0 ; mov r14,r4
mwshc : mov.l lit(0x13c),r0 ; mov r14,r4 ; mov.l @(r0,r14),r5 ; mov.l lit(fn),r0 ; jsr @r0 ; mov #35,r6
```

Cinq formes ([31](31-units-2.md)), toutes dans le même sens :

| Cas | Exemple | Image | mwshc 2.4 |
|---|---|---|---|
| 1 | slot 52 de `TItemWpnBlade` | r6, r5, puis `mov r14,r4` dans le délai | r4, r5, puis r6 |
| 2 | `create` à constructeur inline suivi d'appels (PNJ, portes) | `mov r0,r4 ; … ; jsr ; nop` | `… ; jsr ; mov.l @r15,r4` |
| 3 | `TSceneSora_load_assets` | `mov r15,r4 ; mov #0,r5 ; jsr ; add #12,r4` | `add #12,r4` avant, `mov #0,r5` dans le délai |
| 4 | slot 57 de `TItemWpnRikoSlicer` | littéral chargé **avant** `sts.l pr` | après le prologue |
| 5 | `njRotateZXY` de `vt8C26F888::draw_model` | r5, r7, puis r6 dans le délai | r6, r7, puis r5 |
| 6 | u16 en argument : `TTecJelin::run_task` (8C0B3EA0), `TItemObj_use` (8C0E7650), `on_equip` de `TItemProArmorParticle` (8C260B30) | `mov.w @(r0,rB),r5 ; … ; jsr ; extu.w r5,r5` | `mov.w` dans r1 ou r3, puis `extu.w r1,r5` avant le `jsr` |
| 7 | second `TWindowMenu_add_item` d'un menu (`TAdHunLicence` 8C26AC78, `TAdPSOPlay`) | r7, r6, r4, puis le texte r5 dans le délai | r4 d'abord, r6 dans le délai |

**Ce qui a été essayé sans succès** : une quarantaine d'idiomes de source (copie de `this`,
`register`, `volatile`, appel qualifié, pointeur de membre, fonction statique, fonctions inline,
types et ordre des arguments, constantes en variables) ; toutes les options de `mwshc -help all`
(`-O0` à `-O4`, `-O*,p`, `-O*,s`, `-opt all`, `-inline off`, `-sym on`, `-bool on`, `-RTTI off`,
`-ansi strict`) ; les `#pragma` extraits de `mwshc.exe` (`peephole`, `opt_propagation`,
`opt_common_subs`, `opt_lifetimes`, `global_optimizer`, `optimize_for_size`,
`opt_dead_assignments`, `opt_loop_invariants`, `opt_strength_reduction`, `opt_dead_code`,
`optimization_level`). Seule observation positive : une constante gardée dans un registre
(`long n2 = 35`) fait bien finir `mov r13,r4` dans le délai, mais l'image charge `mov #35,r6`
directement.

**Hypothèse retenue** : un **autre build du compilateur**, de la même génération, dont
l'ordonnanceur départage autrement deux instructions prêtes. Il faudrait une autre version de
CodeWarrior for Dreamcast pour la vérifier.

**Mise à jour (phase 11, [50](50-toolchain-search.md))** : le `mwshc` du **12 mai 2000**
(CodeWarrior for Dreamcast R3 3.02, kit japonais SEGA Library 2.00J, hors dépôt :
`MWSHC_DIR=../misc/dc-gcc-cw/x/CodeWarrior/SDK2.00/Tools/Command_Line_Tools`) **lève le cas 2** :
les `create` de `TODoorAncient01/03/04` (8C0EF7B4, 8C0EFC0C, 8C0F0064) correspondent avec la
source déjà écrite. Les cas 1, 3, 4 et 5 restent identiques à mars (44 variantes du slot 52 de
`TItemWpnBlade` rejouées). Ce build casse deux fonctions prouvées pour lesquelles aucune autre
écriture n'a été trouvée (`TObjEneSlimeOne_draw_model_8C100470`, 8C033D18, cf. P3.3) : le build
par défaut reste celui de mars. Coût : les `create` de PNJ (familles de 23 et 14
membres, environ 7 700 octets), une vingtaine d'unités partielles.

**Annotation `// @compiler r3`** (phase 11 US4, [49](49-slots-units.md)) : un fichier qui la porte
est compilé par le build du 12 mai (`MWSHC_R3_DIR`, même défaut que ci-dessus). Prouvés ainsi :
`TODoorAncient01/03/04` (créations), `TObjPlayerSet` 8C08A784, `TItemEffCane` (3 créations),
`vt8C28344C` 8C1E69D0 (avec `#pragma inline_depth(2)`, P3.9). Contre-épreuve
`xfail_p11_case2_mars.cpp` : la création de `TObjPlayerSet` compilée par le build de mars.
`xfail_p8_u16_accessor.cpp` et `xfail_p10_o3_vs_o4.cpp` portent `// @compiler mars` : le build R3
compile ces variantes comme l'image. Les cas 1, 3, 4, 5, 6 et 7 restent avec R3 (essayés sur
`TItemWpnBlade` 8C077C24, `TTecJelin`, `TItemObject`, `TItemProArmorParticle`, `TKomorebi`,
`TAdHunLicence`).

**Plug-in IDE R3 du 2 juin 2000, `// @compiler r3ide`** (phase 11, [50](50-toolchain-search.md) §6) :
le compilateur du plug-in `MW C-C++ SH.dll` de CodeWarrior for Dreamcast R3, piloté par l'hôte
`tools/cw_plugin_host/` (préférences = panneaux binaires de mwshc ; le plug-in R2_FC4 redonne
exactement les résultats de mwshc de mars), **lève les cas 1, 5 et 7** et des variantes :

| Cas | Fonction | Avec `r3ide` |
|---|---|---|
| 1 | slot 52 de `TItemWpnBlade` 8C077C24 | correspond avec la source la plus simple (`build/p8-us1/blk/v1.cpp`), 28 variantes sur 44 |
| 2 | `create` des portes, `TObjPlayerSet`, `TItemEffCane` | correspond (comme `r3`) |
| 3 | `TSceneSora::load_assets` 8C09F48C | bloqué |
| 4 | slot 57 de `TItemWpnRikoSlicer` | bloqué |
| 5 | `vt8C26F888::draw_model` 8C080748 | correspond (unité `TObjBattery_8C0806BC` complète) |
| 6 | u16 en argument (`TTecJelin`, `TItemObject`, `TItemProArmorParticle`) | **Prouvé (phase 12, P2.15)** : si **l'appelée** déclare le paramètre `unsigned short` — `get_entity_by_id(unsigned short)`, `TParticleCtrl_set_owner_id(…, unsigned short)`, `TItemTimerEvent(void *, unsigned short, long)` — `TTecJelin::run_task` 8C0B3EA0, `TTecZarua::run_task` 8C0BB0C4 et `TItemProArmorParticle::on_equip` 8C260B30 correspondent avec `r3ide` (pas avec mars). `TItemObject::use_effect` 8C0E7650 aussi, mais sa voisine 8C0E7760 est alors perdue : `TItemObject` reste au build de mars |
| 7 | `TAdHunLicence::create_menu` 8C26AC78 | correspond |

Correspondent aussi : `land_hit_particles` 8C1C65C0, vt8C271D08 8C0C4C48, vt8C271074 8C0A4894,
vt8C283B84 8C21E5DC, `TOAirconCave02_create`, `TObjEvtCollision_create`, `TWindowMeseta`,
`vt8C27D69C::run_task`, `FUN_8c0c798c`, `TKomorebi::render`, `str_TWindowBase` 8C0DB3A0,
`quest_context_init/load/save`, `FUN_8c187d0c`. 15 fichiers portent `@compiler r3ide`.
Le plug-in perd ce que perd le build de mai (8C100470, 8C033D18, `TWindowSubGameEnd`…) et, en
plus, les trois `render` des portes, sauf si l'index booléen est écrit autrement. _Essai_ (sources
hors dépôt, [50](50-toolchain-search.md) §6.5) : `door01_tex[(f_0108 & 1) ? 1 : 0]` correspond avec le
plug-in de juin **et** le build de mai ; `door01_tex[(f_0108 & 1) != 0]` (source actuelle) seulement
avec mai et mars. Quatre autres écritures (index en locale, pointeur local, arithmétique de
pointeur) échouent avec le plug-in de juin.

_Observé, non prouvé (pas de fonction de l'image qui le montre)_ : le plug-in de juin peut charger
l'adresse de l'appelée dans r1 et mettre le chargement du dernier argument dans le délai
(`mov.l @r1,r1 ; … ; jsr @r1 ; mov.l @(r0,r3),r4`, `render` de `TODoorAncient01`) ; l'image y
garde `mov.l lit(fn),r0 ; jsr @r0 ; nop`. Aucun octet des panneaux « SH CodeGen » et « SH Global
Optimizer » ne supprime ce comportement (23 essais).

Conséquence : aucun build connu ne fait tout. On choisit le build par fichier (`mars` par défaut,
`r3`, `r3ide`) et on garde la source la plus simple ; un compilateur plus récent (le jeu lie des
bibliothèques de 2001) reste à trouver.

**Phase 12, mesure ([52](52-units-5.md))** : `MWSHC_PLUGIN=<plug-in de juin> tools/run_proofs.sh`
(le plug-in pour tous les fichiers) passe **416 fichiers sur 424** : 3 contre-épreuves propres à
mars (`xfail_p8_u16_accessor`, `xfail_p10_o3_vs_o4`, `xfail_p11_case2_mars`, attendu) et 5 preuves
qui perdent 6 fonctions : `TWindowSubGameEnd` (2, **réécrites** : `menu->state |= 0x10` et
`unsigned short f = menu->state` correspondent avec le plug-in, pas avec mars),
`TItemProArmorParticle` 8C260BC8 (**résolu**, P2.15 ; le fichier passe en `r3ide`),
`TItemObject` 8C0E7760 (allocation r9..r14, 14 essais), `TObjEneSlimeOne` 8C100470 (ordre des
chargements ; six écritures donnent le même code avec le plug-in) et 8C033D18 (P3.3). Il reste
donc trois fonctions (8C0E7760, 8C100470, 8C033D18, 370 octets) sans écriture connue pour le
plug-in : il ne peut pas encore être le build unique. Les portes (`? 1 : 0`) et
`TSetEvtDestroy` (`if (!(event->flags & 8))`) sont passées en `r3ide` en phase 12.

**Cas 6** : l'image charge un champ u16 **directement** dans le registre d'argument et place
`extu.w rN,rN` dans le délai du `jsr`. mwshc (mars et R3) passe par r1 ou r3. Essais sans succès :
32 combinaisons de types (champ, paramètre, accesseur inline, locale) pour `TTecJelin`, 13
écritures et des pragmas pour `TItemObject`. Dépistage : 187 fonctions non prouvées montrent le
motif `extu.w rN,rN` dans le délai d'un `jsr` ; 4 fonctions prouvées l'ont aussi, avec une
autre source du registre (à étudier).

**Dépistage** : `build/p9-us1/risk.py` (compte les `jsr` dont le délai a plusieurs candidats parmi
r4–r7) et `blockscan.py` (motif « `this` en dernier ») servent à écarter une unité avant de
l'écrire ([36](36-units-3.md)). Sur l'image, 1 710 fonctions non prouvées contiennent `jsr` suivi
de `mov r14,r4` (motif large).

**Phase 15, blocages anciens rejoués ([70](70-units-8.md))** : les fonctions laissées « (non
prouvé) » dans les fichiers `@unit-partial` des phases 8 à 10 (écrites avant le plug-in) ont été
recompilées telles quelles avec les trois builds. Le plug-in du 2 juin lève, **source inchangée**, le
constructeur de `TItemLockCountCtrl` (8C22378C, adresse de `memset` dans r1), ceux de
`unit_8C0DE788` (8C0DE7B8 et 8C0DE8C4, calculs d'adresse des écritures flottantes), de
`unit_8C184E90` (r4 dans le délai de `__construct_array`), de `unit_8C244924` (`this + k` recalculé
à chaque écriture), le sprite de `unit_8C11AC98` (8C11ACE8), le constructeur et `set_state` de
`TMemberCheck`, le `render` de `TWindowDuelResult` (`this` dans le délai : cas 1), le slot 5 de
`vt8C26D1BC` (8C043438, `or r11,r4` dans le délai) et le constructeur de `vt8C273768` (8C0F0398).
Avec une retouche : `unit_8C1A6A4C` (paramètre `unsigned short`, P2.15) et le constructeur de
`vt8C27FBF4` (8C1AAAC0 : le nom de fichier passé par une **variable locale** fait finir r6 dans le
délai avec le plug-in ; écrite dans l'appel, la chaîne fait finir r4, avec les trois builds). Les
autres restent (tableau ci-dessous).

### Autres écarts non résolus

| Cible | Nature |
|---|---|
| `THeap::heap_free`, `unit_8C09ED28`, `unit_8C08233C`, `vt8C271074` slot 5 | attribution des registres (r0/r1, adresses permutées) ; `TObject_8C185CE8` 8C185D94 résolu en phase 16 par le `new` de placement (P4.26) |
| `vt8C283B84` (ctor), `TItemEffFlame::run_task` | ordre des chargements de littéraux ou de calculs d'adresse (`vt8C27EFD0` est prouvé en phase 11) |
| slot 42 de `TItemObjMoonAtomizer` (8C259210) | `short` +0xA4 chargé dans r0 au lieu de `add #4 ; mov.w @r0,r5` |
| `TObjEnemy_8C21CA68` | mot de contrôle gardé dans r13/r14 |
| 8C104C68 (`mov.l @(r0,r4),r0 ; tst r0,r0 ; rts`) | **résolu en phase 35** : `if (!active) return;` (P7.36) |
| `__ptmf_test` recompilé en C | corps identique, mais l'original garde un pointeur de cadre : la bibliothèque est compilée autrement (prouvée par comparaison avec `MSLRuntimeDC.LIB`) |
| slot 50 de `TItemWpnPickel`/`OnScythe` | registres r11–r14 (non retenté) |
| `PSOV2Encryption` 8C0382E8/8C038364 | `taille / 256` (non signé) appelle `__l_divu` ; mwshc écrit `shlr8` pour toutes les formes essayées (constante, variable locale, `sizeof`, borne de boucle), à tous les niveaux |
| `battle_param_load` (8C179A10) | l'image calcule `(tampon + K) + d * taille` ; mwshc réassocie en `(tampon + d * taille) + K` (pointeurs, entiers, tableaux typés) |
| `unit_8C16C328`, `unit_8C18EFA0` 8C18F270, `TWindowChallengeResult` (ctor), `TWindowChatSymbol::render`, `unit_8C217F38` 8C217F8C, `unit_8C184B4C` (3) | ordonnancement des chargements d'adresses ou attribution des registres r10–r14 ([40](40-units-4.md)) ; phase 15 : les sources existantes échouent aussi avec le build du 12 mai et le plug-in du 2 juin |
| `TBoss3VoloptHiraisin::init` 8C150810 (phase 31) | après `TObjMotion_set_motion`, PV/PT/`prev_hp`/`drop_rt_index` : l'image prend r6/r5/r4 et charge `entity_register` juste avant le `jsr` ; mwshc prend r13/r7/r6 et avance `mov r14,r4` et le littéral (52 octets ; ordres des quatre écritures, locales, aide inline, types `unsigned short`, prototypes, compilateurs `r3` et mars essayés, [122](122-units-24.md) §4) |
| `TItemEffCane` (3 créations), `vt8C28344C` 8C1E69D0 | résolu en phase 11 : build du 12 mai (`@compiler r3`) et, pour 8C1E69D0, `#pragma inline_depth(2)` (l'écart de pool venait d'un `new` non inliné) |
| `TOAirconCave02_create` 8C10773C, `TObjEvtCollision_create` 8C188688 | r1 et r3 permutés pour un déplacement et la copie de `this`, avec les deux builds ([49](49-slots-units.md)) |
| `TWindowMeseta` (ctor 8C1BD3C4), `vt8C27D69C::run_task` 8C188980, `TObjEneDD_ST` 8C0C798C | ordonnancement de la fin ou attribution des registres d'une suite d'écritures (12 à 35 écritures essayées) |
| `land_hit_particles` 8C1C65C0 (`TItemEffLandHit`) | l'image relit `v.y` par `@(r0,r15)` après un `mova` de la constante ; mwshc calcule l'adresse dans r2 (formes `-=`, `= … -`, `+= -15`, tableau, `-O3`, R3 essayées) |
| `TObjEneSlimeOne_draw_model_8C100470`, `load_texture_prs_pvm_large` 8C033D18 | prouvés avec le build du 21 mars seulement ; DIFF avec celui du 12 mai et le plug-in du 2 juin (ordre des chargements à +0x14 ; constante propagée en décalages, P3.3 ; six écritures et quatre niveaux essayés en phase 12, [52](52-units-5.md)) |
| `TSetEvtDestroy` 8C187D0C, `text_tags` (3), `unit_8C19A48C` 8C19A4B4 | résolus en phase 12 avec le plug-in R3 du 2 juin, source inchangée (sauf `TextLabel` en méthodes pour 8C19A4B4) ([52](52-units-5.md)) |
| `TAdPSOPlay::build_convert_file_text` 8C266354 | l'image calcule `(i + 8) * 4` puis `@(r0,r1)` ; mwshc replie `+8` dans la base (`+32`) (indice, tableau local, arithmétique de pointeur, accesseur inline essayés, [52](52-units-5.md)) |
| `str_TWindowBase` 8C0DB3A0 | `njSetPaletteData` : r6 chargé avant r4, `exts.w r0,r5` dans le délai (variante du §9) |
| `TORockCave*_create` (9 de 184/186 octets, 3 de 200), phase 14 | constructeurs inline sur trois niveaux (`inline_depth(2)`) : l'image garde l'adresse de `rock_cave_model` en r13 et relit `this` sur la pile ; mwshc range `this` en r13 (trois builds, `-O2`/`-O3`, locale, ordre des champs, parent en paramètre essayés) ([64](64-units-7.md)) |
| `__sinit` de `unit_8C10BEB8` 8C28DB28 (inventaire), phase 14 | l'image charge `0x3C0` puis `&objet` pour `&objet.membre` ; mwshc l'inverse (ordre du pool ; trois builds, `-O2`/`-O3`, `noauto`, appel explicite, objet `static`) |
| `icon_line_item_set_no_item`/`_trap`/`_mail` (8C19F868, 140 octets), phase 14 | l'image teste l'adresse du littéral (`tst r4,r4`) puis la recharge pour `strncpy` ; mwshc replie le test (littéral direct) ou garde l'adresse en r10 (variable, tableau extern) |
| slot 49 de `TItemWpnThunderCane` (8C24BE90), phase 15 | copie des 10 cibles verrouillées du porteur : r3 et r5 permutés pour la liste source et la destination (ordre des déclarations, fonction inline de la liste, champ typé du porteur, `-O3`, trois builds essayés) ; le même code dans `TItemWpnMaserBeam` (liste locale) correspond |
| slot 49 de `TItemWpnHand` (8C17A2FC), phase 15 | l'image lit +0x138 avec deux `extu.b` et garde l'offset 0x13C dans r12 pour trois lectures du porteur ; mwshc : un `extu.b`, pas de r12 (`switch`, variable locale, trois builds) — le slot 52 de la même arme, `if (f_0138 == 3)`, donne bien les deux `extu.b` |
| `unit_8C217F38` 8C217F8C, phase 15 | rejoué avec les trois builds et cinq écritures (`&a[i]`, `a + i`, pointeur local, arithmétique d'octets, base locale) : r1/r5 de `base + i * 0xBC` toujours permutés. **Résolu en phase 18** (build de mars) : `UserSearchResult *e = user_search_results; e += i;` en deux instructions (`units/user_search_result_remove.cpp`, [80](80-units-11.md)) |
| constructeurs de `TOMineIcon01` à `04` (8C13DF34…, 418 octets chacun), phase 16 | l'image n'emploie jamais r14 (l'enregistrement, mort) comme temporaire ; mwshc sort la constante 0 de la phase et réutilise r14 ; en gardant l'enregistrement vivant, r5/r7 restent permutés (trois builds, `-O3`) |
| constructeurs de `TObjNpcMoja` (8C177EC0) et `TObjNpcBringer` (8C1781A0), phase 16 (Bringer **résolu en phase 67** : `r3ide` + P8.168) | après le slot +0x17C, l'image charge le pointeur de modèle dans r4 puis `this` dans r3 ; mwshc l'inverse (trois builds, `-O3`) ; la même source correspond pour `TObjNpcLappy` |
| `TODoorMachine01::render` 8C162400, phase 16 | troisième panneau : ordonnancement, `nop` dans un délai que l'image remplit |
| constructeur de `TObjBoss2RaftSplash` 8C185E2C, phase 16 | facteur 8C291780 chargé plus tôt par mwshc que dans l'image |
| `TWindowEff::render` 8C22B8A0, phase 16 (`run_task` résolu en phase 17 par P6.12) | ordre de chargement de la demi-largeur |
| `select_nearest_block` de `TGroupSetEditor` (8C08D1A4) et de `TGroupEnemySetEditor` (8C08F778), phase 17 | registres r9/r12/r13 (blocs, meilleur bloc, table) permutés ; 720 ordres de déclaration et trois formes de boucle essayés ([78](78-units-10.md)) |
| feuilles `find_free_entry`, `find_nearest`, `count_floor`, `count_*_sets_in_room` des deux éditeurs de pose (8C08DC0C…, 8C090260…), phase 17 | l'inline « entrées de l'étage » (somme des comptes des étages précédents) y prend r5/r6 permutés ; la même inline correspond dans les fonctions non feuilles (`Command_Save`, `clear_*`) ; quatre formes d'inline, permutations des locaux, trois builds essayés |
| `TFogEditor::edit_table_scroll` 8C116FBC, phase 18 | incrément d'un champ en +0xD0 : l'image prend la forme « pointeur » (`mov r14,r4 ; add r0,r4`) que mwshc réserve aux déplacements ≥ 0x100 (P8.22) ([80](80-units-11.md)) |
| `TFogEditor::build_preview_table` 8C1181FC, phase 18 | mode 4 : registres de la largeur, de la fréquence, du compte, de la phase et de l'indice permutés (17 octets) ; permutation automatique des instructions, affectations en chaîne et ordres de déclaration essayés |
| `TCameraEditor::find_nearest_camera_set` 8C0A46F0, phase 18 | `strcmp` inline : pointeur de fin (r5) et caractère courant (r4) échangés (18 octets) ; la même inline correspond dans `find_entry_by_name` |
| `find_door_key_by_id` 8C082360, `motion_point_table_get_frame` 8C119558, `symbol_chat_has_corner_object` 8C21F9D8, `symbol_chat_count_corner_objects` 8C21FA68, phase 18 | petites fonctions : 4 octets (registres) ; registres de `pas * i` ; `mov.w` puis deux `extu.w` et un `extu.b` que mwshc n'émet pas (types `short`/`unsigned short`/`char` essayés) |
| `__sinit` de `unit_8C10BEB8` 8C28DB28 (phase 14), `TBoss4Type3`/`TBoss4DarkFalz` (phases 12-18), `TSceneSora::load_assets` 8C09F48C (cas 3) | **résolus en phase 19** ([87](87-units-12.md)) : sous-objet groupé (P8.24) ; émulation de `match_sinit.py` au-delà du pool (P4.18) ; plug-in R3 et liste de fichiers `char *files[2]` suivie du pointeur nul |
| `visual_config_encode_color_code` 8C09AF10, `visual_config_verify_color_code` 8C09AFD0, phase 19 | calcul 5:5:5 de la couleur : registres et ordre des décalages (une douzaine d'écritures, inline, temporaires) |
| `particle_types_init` 8C04086C, `lobby_sync_clock_from_rtc` 8C088000, `game_mode_offline_init` 8C0E7AB4, `lobby_player_tag_text` 8C23CB64, barre de défilement 8C19A130, `apply_set_flags_snapshot` 8C09EE10, phase 19 | registres flottants fr0/fr1 ; ordre des chargements de l'horloge ; écritures de trois globales non réordonnées ; registres r11..r14 ; une addition ; r5/r14 permutés ([87](87-units-12.md) §5) |
| `char_file_save_to_vmu` 8C18055C, phase 20 | **résolu en phase 21** : `switch (get_current_sequence()) { case 16: … default: … }` (P7.20) ([93](93-units-14.md)) |
| `vmu_begin_save_guild_card_file` 8C1813EC, phase 20 | **résolu en phase 21** : `return r = 0xFFFF0000;` et `if (… != -1) g = r; else return r;` (P2.26) |
| `player_scaled_camera_update` 8C03B778, phase 20 | ordre des chargements des constantes flottantes |
| `draw_network_wait_indicator` 8C228584, phase 20 | ordre d'évaluation des arguments des appels 3 et 4 (`jsr @r1`) |
| `TObjNewFloorWin::run_task` 8C25E710, phase 20 | `bra ; nop` mort dans l'image ; avec R3 et le plug-in, c'est le seul écart |
| `mp_add`, `mp_add_word` (grands entiers, unité `offline_quest`), phase 20 | retenue et registres de la boucle (non résolus) |
| `TAdVmuSaveCheck::run_task` 8C1838D8 et `TQuestListOnline` (phase 20, non tentés) | **résolus en phase 21** : neuf `switch` sur des résultats d'appel (P7.20), 3 272 octets ; héritage multiple (P4.32) |
| `vmu_drive_select_move_cursor` (`TAdVMSelect` 8C19B5C8, copie `TAdQuestVM` 8C23AF30), phase 21 | mode 1 : l'image range l'élément de la liste sur la pile et garde le curseur en r12, mwshc l'inverse (distance 14 ; permutations, inline, types, trois builds) ([93](93-units-14.md)) |
| constructeur de `TPhotonYoulla` 8C174C54, phase 21 | après `TObjMotion_set_motion`, `this` relu dans r3 et pool chargé plus tôt dans l'image (distance 7 ; trois builds) |
| `TObjNewFloorWin::run_task` 8C25E710, phase 21 | `bra ; nop` mort toujours absent (étiquette, `break`, `return`, `else {}` essayés) |
| `TAdSerialEntry::handle_serial_input` 8C1E73E4, `handle_access_key_input` 8C1E764C et leurs jumeaux `TAdSerialRegister` 8C26705C, 8C2672C8, phase 22 | l'image charge le caractère dans r0 puis `exts.b r0,r3` avant l'`extu.b` de l'indice de `__ctype_map` ; mwshc le charge dans r3 (locales `char`/`short`/`long`, casts, fonctions inline type MSL, trois builds) ([98](98-units-15b.md)) |
| `TAdTitle::run_task` 8C199DB8 et `render` 8C199F98, `TAdGuideButton` (constructeur 8C1B031C), phase 22 | adresses des champs des quads gardées dans r10..r13 (ou r12/r13/r7/r6/r5) par l'image ; ordre des arguments de `draw_text_at` ; `-O2` à `-O4`, trois builds |
| `TObjCityElevator::render` 8C1C2F14, phase 22 | visibilité testée par `bf ; bra fin ; nop` dans l'image, `bt fin` chez mwshc (if imbriqués, `switch`, `goto`, locale, trois builds) |
| `vec3_step_toward` (8C0C553C), phase 22 | prototype réel `(from, to, step, out)` ; les signatures portent `(from, to, out, step)` (P2.31) |
| `slime_anim_set` 8C1001B8, phase 22 | cas 7..8 et 9+ : l'image garde quatre registres r11..r14 (adresses des sous-structures), mwshc trois (distance 133 ; sous-structures, accesseur inline, ordres essayés) ([97](97-units-15a.md)) |
| `TWindowAddition::get_draw_rect` 8C1196B0 (**résolu en phase 67**, P8.175), `small_font_glyph_quad`/`_rect`/`_text_width`/`_draw_string` (8C08747C…), `status_window_draw_number` 8C087800, phase 22 | l'image calcule dans r0..r7 sans entrelacer les instructions ; mwshc prend r12/r13 (et charge la table après l'appel) : distances 50 à 72, trois builds, `-O2`/`-O3` |
| `color_fade_step_rgb` 8C0F7CF0, phase 22 | retour `0xFF00 \| (unsigned char)(long)r` : l'image charge le littéral avant l'`extu.b` (distance 2, huit écritures) |
| `TMovie::render_shadows` 8C08B4C4, phase 22 | heures, minutes, secondes : l'image range les millisecondes et les minutes dans r13 (distance 13 ; permutations, trois builds) |
| feuilles `find_free_entry`, `count_floor`, `count_*_sets_in_room` des éditeurs de pose (phase 17) | **résolues en phase 23** : inline à résultat unique et borne en locale (P7.27) ; `find_nearest` (8C08DC98, 8C0902EC) et `select_nearest_block` restent ([101](101-units-16a.md)) |
| constructeur de `TObjCMHexTile` 8C09AB58, phase 23 | ordre des chargements des constantes flottantes après le deuxième `rand` (distance 17 à 19, trois builds) |
| `TDebugListWindow::parse_csv` 8C032C3C et `parse_lines` 8C032D18, phase 23 | `mov.b r0,@r12` et `add #32,r4` placés plus tôt par l'image (dans le délai du `jsr` ; distance 4, trois builds, ordre des `case`, locales) |
| constructeurs de `TOMineIcon01` (8C13DF34), phase 23 | retentés : la constante 0 de la phase est toujours sortie en tête (distance 22 avec le plug-in) |
| `symbol_chat_has_corner_object` 8C21F9D8, `symbol_chat_count_corner_objects` 8C21FA68 (phase 18) | **résolus en phase 23** : lecture directe avec le plug-in R3 (P5.5) ([102](102-units-16b.md)) |
| slot 57 de `TItemWpnRikoSlicer` 8C24AAB4, `quest_thread_execute` 8C16C658 | **résolus en phase 23** : appel libre sans `this` (P2.25) ; décodeur appelé avec l'opcode (P2.30) |
| `TWindowSubShortCutList_create` 8C21CE58, phase 23 | page, résultat et sélecteur : r11/r13/r12 dans l'image, r12/r11/r13 chez mwshc (constructeur déplié ; types, locales, variable réutilisée P8.32, trois builds) |
| constructeur 8C1C05A8 et chargement 8C1C0780 de `TOLightMachine01`, phase 23 | registres r1/r3/r4 (distance 22 avec le plug-in) ; r3/r4 permutés comme `TOBarrierEnergy01_load_assets` |
| `battle_param_load` 8C179A10, phase 15, retenté en phase 23 | distance 63 ramenée à 38 : `(char *)(buf + K) + d * taille` et locales déclarées puis affectées ; reste l'ordre de la première adresse et le registre du troisième produit |
| slot 42 de `TItemObjMoonAtomizer` 8C259210, retenté en phase 23 | l'image lit le short +0xA4 par `add #4 ; mov.w @r0,r5` ; mwshc par `mov.w @(4,r0),r0` puis `mov r0,r5` (locale, types du prototype, trois builds) |
| `qop_50_message` 8C16D6E8 et `qop_5C_mesend` 8C16DB88, phase 24 | boucle sur les entités : registres r1/r3/r5 permutés ([106](106-units-17b.md)) |
| `qop_F8B3_write1` 8C1727CC et `qop_F8B4_write2` 8C1727E0, phase 24 | l'image étend la valeur (`extu.b`/`extu.w`) dans un autre registre avant l'écriture (quatre écritures essayées) |
| `quest_text_expand_tag` 8C172D80, phase 24 | mwshc garde -1 dans r1 ; l'image le recharge après le test (`if/else`, `== -1`, trois builds) |
| constructeur de `TBoss1DragonColli_C` 8C198E88, phase 24 | `0x20003` chargé avant la copie du rayon dans l'image (deux instructions ; ordres et trois builds) |
| `TWindowComCard_create_for_guild_card` 8C1F1F30, phase 24 | carte et fenêtre dans r13/r14 permutés (ordres, affectation dans le test, trois builds) |
| `vt8C2823C4::draw` 8C1D5E64, phase 24 | seconde rangée : adresse de la table 8C294960 chargée avant le seuil de dix dans l'image, après chez mwshc (19 octets ; ordres des déclarations et place de l'affectation, trois builds) |
| `TAttackTrace_Polygon::run_task` 8C118EF0 et `TAttackTrace_Texture::run_task` 8C119140, phase 24 | décalage des couleurs : pointeurs dans r13/r14 et pas dans un registre (distances 65 et 8 ; pas en variable `long step = -2`) ([105](105-units-17a.md)) |
| `load_rel_file` 8C105264 et `MallocLoadFilePrc` 8C1054A0, phase 24 | deux registres conservés échangés (taille/porteur r13/r14 ; taille/résultat r11/r12) : 480 et 24 variantes, fonction inline, `register` ([105](105-units-17a.md)) |
| constructeurs de `TOMineIcon01..04` 8C13DF34…, retentés en phase 24 | copies de position résolues (`Vec3f *d = &dest; Vec3f *p = &pos;`) ; la constante 0 reste sortie en tête du bloc du modèle et `this` passe en r14 (aides inline, étiquette, `-O3`, trois builds) |
| `visual_config_encode_color_code` 8C09AF10 et `motion_point_table_get_frame` 8C119558, retentés en phase 24 | couleur dans r7 au lieu de r4 (72 ordres) ; produit `i * pas * 12` dans le registre du pas (36 écritures) |
| `find_door_key_by_id` 8C082360 | **résolu en phase 24** : nom en locale et suivant lu avant le test du nom (P7.31) ([105](105-units-17a.md)) |
| `TWindowMenuInfomation::animate_scroll` 8C1DC788 et défilement de `TWindowChoiceSetting` 8C260590, phase 26 | adresses de trois champs flottants (`rect_height`, `scroll_y`, hauteur cible) prises dans l'ordre r5/r3/r1 (r1/r4) par l'image, r3/r1/r5 (r4/r3) par mwshc ; 13 formes, ordres de locales, pointeur, aide inline, trois builds ([112](112-units-19.md)) |
| créations `TOExplosiveMachine01/02` 8C1C0D68, 8C1C0EDC, phase 26 | `this` relu dans r11 et objet dans r12 dans l'image, l'inverse chez mwshc ; la création 03 (déplacements hors de `mov.l @(disp)`) correspond avec le même source ([112](112-units-19.md)) |
| `sub6x38_handler` 8C1853C4, `photon_blast_clear_temp_state` 8C185740, `sub6x3B_handler` 8C185814, phase 26 | tableaux membres indexés dans des boucles (P8.37) ([112](112-units-19.md)) |
| `TObjMapWarpAncient_create` 8C157EA8 et constructeur de `TObjGoalWarpAncient` 8C157FA8, phase 27 | suite d'écritures de champs du modèle : l'image charge le déplacement du **premier** champ (0x124, 0xFC) dans r0 au moment de l'écriture (pool après les suivants), mwshc le sort avant la suite avec les autres (r5, r7) ; trois builds, pointeur vers la globale ([114](114-units-20.md)) |
| constructeur de `TOMonitorMachine01` 8C1BFEC0 (famille « adresse d'une globale chargée tôt dans un constructeur » : `TEffFreeze`, `TObjHashi*_create`, `TObjGoalWarpAncient`), tentative bornée de la phase 30 | l'image garde l'adresse de `TOMonitorMachine01_model` dans r12 (qu'elle recycle ensuite pour `this`) et la copie de `this` du premier `model =` dans r1 ; mwshc prend r3 pour l'adresse et r12 pour `this`. **Négatif** : 21 formes de plus (pointeur vers la globale avant ou après l'appel virtuel, aide inline `set_model(BinModel **)`, locales d'entrée et d'objet, `volatile`, globale en tableau, transtypage vers la base, ordre texlist/model, affectation par virgule, drapeau déplacé) et `-O2`/`-O3`/`-O4,s`/`-O4,p` avec les trois builds : 15 octets identiques dans tous les cas (`-O2` : 207). Aucun indice de source ; l'hypothèse d'un ordre de coloriage propre au compilateur d'origine reste la seule ([120](120-units-23.md) §5) |
| `shop_generate_fixed_tools` 8C1900FC, `shop_pick_random_tools` 8C1901C0, `shop_generate_tech_disks` 8C190350 (`str_TToolRandom`), phase 30 | rangée en r13 au lieu de r1 (5 octets) ; tranche et début des paires dans r7/r5 au lieu de r6/r7 (10 octets au mieux, après l'ordre `p`, entiers, `bag`, `it` des déclarations ; 150 ordres tirés au hasard, formes de l'adresse) ([120](120-units-23.md) §4) |
Sources : [14](14-proofs.md), [24](24-matching.md), [28](28-units.md), [31](31-units-2.md),
[36](36-units-3.md), [40](40-units-4.md).

---

## 10. Méthode de travail

### Le cycle

1. **Lire** la fonction : `sh-elf-objdump` sur la baserom (commande en tête de ce guide) et le C de
   Ghidra (`build/decomp/8CXXxxxx.c`). Repérer les patterns avec l'index rapide.
2. **Dater** l'unité (§3) : prédicats matérialisés, `mul.l`, `this` sur la pile.
3. **Écrire** la source dans `tests/mwshc/units/<unité>.cpp` : fonctions dans l'ordre de l'image,
   en-tête `// @unit <nom>` (ou `// @unit-partial <nom> (manque : …)`), `// @hypothesis`,
   `// @confirms`, `// @flags -O4`, puis `// @addr ADDR symbole` avant chaque fonction comparée.
   `// @compiler r3` choisit le build du 12 mai (§9), `// @compiler r3ide` le plug-in IDE du
   2 juin (§9, [50](50-toolchain-search.md) §6) ; sans le compilateur demandé, `run_proofs.sh`
   affiche le fichier « SKIPPED » sans changer son code de sortie.
4. **Comparer** : `python3 tools/mw_compare.py --diff FICHIER` (mwshc à gauche, image à droite,
   lignes divergentes marquées `*`). Essayer un autre niveau : `… FICHIER -O2`.
5. **Itérer** sur l'écriture (ordre des déclarations, des affectations, des opérandes, des
   définitions ; types ; forme des conditions).
6. **Consigner** : recette nouvelle dans ce guide (section suivante), contre-épreuve si le pattern
   est discriminant, ligne de `symbols/proofs.csv`.

### Relocations `@sym`

`// @sym ADDR nom` donne l'adresse d'un symbole externe. Pour chaque relocation `R_SH_DIR32` vers
ce symbole, `mw_compare.py` vérifie que le mot de l'image vaut `ADDR + addend`. Le nom s'écrit
sous forme ELF exacte (`__vt__12TObjNpcARW00`), nom C ou global (`obj_heap`), ou
`Classe::méthode` (`TObject::__dt`, `THeap::heap_free`). Les fonctions `@addr` du même fichier sont
des cibles connues d'office. Une cible fausse compte comme un écart : c'est ce qui rend une preuve
plus forte qu'un simple masquage (`xfail_reloc_targets.cpp`). Les `@sym` d'un en-tête de
`tests/mwshc/include/` sont lus aussi.

### Familles générées

- `python3 tools/match_candidates.py --emit-dtors tests/mwshc/dtors.cpp --skip …` : destructeurs
  nus (P4.8).
- `python3 tools/match_candidates.py --emit-families FICHIER --kinds …` : fonctions au code
  identique à un représentant relu à la main ; chaque mot du pool est vérifié par `@sym`
  (`dtor*`, `create*`, `load46`, `empty4`, `ret0`). Elles sont comptées à part
  ([31](31-units-2.md), [36](36-units-3.md)).
- Ordre de régénération : `--emit-dtors`, puis les `--emit-families`.
- Phase 12 ([52](52-units-5.md)) : `--emit-families tests/mwshc/families_p12_r3ide.cpp --kinds
  npc212,npc206` (créations de PNJ, plug-in R3, P8.15) ; `python3 tools/match_siblings.py
  tests/mwshc/families_p12.cpp` : fonctions de **même forme** qu'un représentant déjà prouvé
  (instructions égales, immédiats 8 bits et pool exceptés ; gabarit de source par famille, adresses
  du pool vérifiées par `@sym`, `-cw_inline noauto`) ; `python3 tools/match_sinit.py NOM -o
  tests/mwshc/sinit_NOM.cpp` : `__sinit` des tables d'états (P4.18). Régénérer `families_p12*`
  **après** les sources écrites à la main : un membre déjà étiqueté ailleurs est laissé de côté.
- Phase 13 ([57](57-units-6.md)) : 23 familles nouvelles (`phase=13` dans `tools/match_siblings.py`)
  dont les représentants sont écrits à la main dans `tests/mwshc/families_p13_reps.cpp` ;
  `python3 tools/match_siblings.py tests/mwshc/families_p13.cpp` (sans `--kinds`, un fichier
  `families_p13*` reçoit les familles de phase 13, tout autre fichier celles de phase 12) ;
  `python3 tools/match_siblings.py tests/mwshc/families_p13b.cpp --kinds tail6,clr8,shoot86,dtor68c`
  : membres des familles de phase 12 apparus depuis (bornes nouvelles). Ordre : sources à la main,
  `families_p13_reps.cpp`, puis `families_p12.cpp`, `families_p13.cpp`, `families_p13b.cpp`.
- Phase 14 ([64](64-units-7.md)) : 44 familles `phase=14` (6 pour le plug-in R3), représentants dans
  `tests/mwshc/families_p14_reps.cpp` (build de mars) et `families_p14_reps_r3ide.cpp` (plug-in R3) ;
  `python3 tools/match_siblings.py tests/mwshc/families_p14.cpp` et `… families_p14_r3ide.cpp` (sans
  `--kinds`, un fichier `families_p14*` reçoit les familles de phase 14 de son compilateur) ;
  `families_p14b.cpp` reçoit, avec `--kinds` (toutes les familles de phase 12 et 13), les membres
  apparus depuis la phase 13. Nouveautés du gabarit : `{MN}` (mot adressé par un `mova`, écrit en
  littéral flottant exact), `{nN}` (opposé d'un immédiat), `h16(adresse)` dans `check` (un demi-mot
  de l'image, pour une constante locale dont la relocation est masquée), clé `pragma` (en tête du
  fichier généré), conflit de déclaration détecté aussi par le nom d'une globale. Une seule exécution
  ne régénère que son fichier ; les anciens fichiers ne sont pas réécrits. Ordre : sources à la main,
  représentants, fichiers des phases 12 et 13, `families_p14.cpp`, `families_p14_r3ide.cpp`, puis
  `families_p14b.cpp` (un membre déjà étiqueté ailleurs est laissé de côté).

### Pièges récurrents

| Piège | Remède |
|---|---|
| un chemin Linux absolu est pris pour une option de mwshc | chemins relatifs ; `mw_compare.py` copie `include/` à côté de la source |
| `-c` n'est pas « compiler sans lier » | `-o fichier.o source` suffit ([11](11-mwshc-verification.md)) |
| une section `.text` par fonction | lire chaque fonction dans sa section (fait par `mw_compare.py`) |
| `inline bool f()` → « illegal use of 'inline' » | `-bool on`, ou un type entier |
| appelée inlinée par erreur | la définir après son appelant, ou `-cw_inline noauto` (P3.9) |
| déplacements de `@stringBase0` faux | déclarer toutes les chaînes de l'unité dans l'ordre du pool (P1.7) |
| constante flottante à un ulp près | écrire la valeur exacte du pool (`0.04000001f`) |
| registres permutés | permuter l'ordre des déclarations de locales (`v/perm.py` essaie les 120 ordres de 5 locales) |
| comparaison qui ne tombe pas juste | essayer la forme inverse (`!(i > N)`), la constante à gauche (P5.8) |
| prédicat matérialisé introuvable | variable `int` (ou `long … ? 1 : 0`) et bon niveau (P3.1, P3.2) |
| écart seulement dans le délai d'un `jsr` | probablement le blocage du §9 : essayer `// @compiler r3ide` (cas 1, 5, 7, variantes r0/r1, r1/r3) puis `// @compiler r3` (cas 2) ; sinon laisser la fonction hors `@addr` et marquer l'unité `@unit-partial` |
| `new` d'un constructeur inline non inliné (appel d'`operator new`) | `#pragma inline_depth(2)` en tête du fichier (P3.9) |
| bloc de stockage placé après un `rts` isolé | `goto` vers une étiquette après le `return` (P7.7) |
| C de Ghidra incomplet (appel absent d'un bloc, argument de pile perdu, `__ptmf_scall(0xc)`) | toujours relire le désassemblage avant d'écrire |
| fonction voisine d'une unité déjà prouvée, de la même classe | l'ajouter au fichier `@unit` existant plutôt qu'ouvrir un second `@unit` : deux fichiers voisins d'une même classe sont fusionnés par `translation_units.py` ; la fusion recompile à l'identique (essai sur 4 paires, [89](89-proof-consistency.md) §3) |
| nom `@addr` pris de la classe de l'appelant | vérifier le premier paramètre (P4.29) ; `tools/check_proofs_symbols.py` signale nom, classe, `this`, unité et prototype contraires aux symboles |

### Commandes

```bash
tools/run_proofs.sh                       # toute la suite (≈ 20 s) ; 0 = conforme
tools/run_proofs.sh -v                    # détail par fonction
python3 tools/mw_compare.py --diff tests/mwshc/units/TSwitch.cpp
python3 tools/mw_compare.py tests/mwshc/units/TItemWpnCane.cpp -O4    # autre niveau
python3 tools/match_units.py --unit TItemWpnRod                       # état d'une unité
MWSHC_R3_DIR=… tools/run_proofs.sh       # build du 12 mai pour les fichiers « // @compiler r3 »
make -C tools/cw_plugin_host CC=…/i686-w64-mingw32-clang   # hôte du plug-in de juin (docs/50 §6.4)
MWSHC_PLUGIN="…/MW C-C++ SH.dll" python3 tools/mw_compare.py --diff FICHIER   # un plug-in pour tout
tools/mwshc.sh -help all                  # toutes les options de mwshc 2.4
```

---

## Comment enrichir ce guide

Ce guide est la référence des patterns de mwshc. **Tout nouveau pattern doit y être ajouté, avec
sa preuve.**

1. **Où** : dans la section du thème (1 à 8), avec l'identifiant suivant (`P5.11`…), et une ligne
   dans l'index rapide si le pattern a un symptôme reconnaissable au désassemblage.
2. **Quoi** : une courte séquence SH-4 annotée avec des adresses réelles, l'idiome source, les
   variantes et pièges, le niveau d'optimisation, la lecture dans Ghidra, et la preuve.
3. **Preuve** : un fichier de `tests/mwshc/` qui passe (`tools/run_proofs.sh`), et de préférence
   une contre-épreuve `xfail_*.cpp` qui change **une seule** chose. Sinon, écrire « Essai » (avec la
   source minimale) ou « Observé » (avec les adresses). Ne jamais présenter une hypothèse comme
   prouvée.
4. **Correction** : si une preuve contredit ce guide, corriger le pattern ici et signaler le
   document de phase concerné (comme la correction de [14](14-proofs.md) en P4.13, ou celle de
   [30](30-signatures.md) en P2.4).
5. **Chronologie** : le document de la phase en cours (après [36](36-units-3.md)) garde la date et
   les essais ; ce guide garde la synthèse.

## Bilan

| | Nombre |
|---|---:|
| Patterns décrits (P1.1 à P8.17) | 119 |
| … prouvés par une recompilation à l'octet | 88 |
| … dont avec au moins une contre-épreuve (les 28 fichiers `xfail_*.cpp` sont tous cités) | 28 |
| … prouvés en partie, le reste observé ou établi par essai (P1.6, P1.8, P4.2, P4.20, P6.6, P7.7, P7.8, P8.8) | 8 |
| … établis par un essai non versionné (P4.21, P4.22, P4.23, P6.10, P7.12, P7.15, P8.14, P8.16) | 8 |
| … observés seulement, ou résultat négatif (P1.1, P1.9, P1.10, P1.11, P1.12, P1.13, P2.9, P2.10, P2.14, P2.16, P4.16, P6.1, P6.8, P6.11) | 14 |
| … documentés seulement (P3.11, manuel Metrowerks) | 1 |

_Recompté à la clôture de la phase 10 (80 → 93 patterns ; `__sinit` P4.18 désormais prouvé)._
_Phase 11 US4 : P2.11 et P6.9 prouvés (essai → prouvé), contre-épreuves nouvelles pour P2.11,
P6.9 et P8.9 (cinq fichiers `xfail_p11_*.cpp`) ; P2.13, ajouté en phase 11 hors de ce décompte,
est prouvé ; compléments dans P3.2, P3.9, P4.17, P7.1, P7.7, P7.10, P8.9 et §9 (cas 6 et 7,
`@compiler r3`)._
_Recompté en phase 12 (US1, [52](52-units-5.md)) : 93 → 103 patterns. Comptés : P2.13 (phase 11,
prouvé), P4.21 à P4.23 et P7.12 (phase 11, essais), P1.9, P2.14 et P8.14 (phase 12, autres
chantiers), P2.15 et P8.15 (phase 12, prouvés). Compléments : P3.3 (plug-in R3), P3.9 (familles
générées, `noauto`), P4.18 (tables d'états prouvées avec le plug-in, `__ptmf_null`), P8.10
(champs d'un vecteur), §9 (cas 6 prouvé, mesure du plug-in pour toute la suite)._
_Phase 13 US4 ([60](60-varargs.md)) : P2.16 ajouté (`va_start` SHC, observé ; forme mwshc par essai),
hors du décompte ci-dessus ; P2.2 complété (côté appelée, SHC, appel sans prototype 8C35F62C,
lecture Ghidra)._
_Recompté en phase 13 (US1, [57](57-units-6.md)) : 103 → 109 patterns. Comptés : P1.10, P2.16 et
P8.16 (phase 13, autres chantiers : observés ou essai), P7.13, P7.14 et P8.17 (phase 13, prouvés) ;
P4.7 passe d'essai à prouvé (`__construct_array`, tableaux locaux et membres). Compléments : P2.3
(position d'un paramètre flottant), P2.9 (`this` lu chez l'appelant), P2.12 (relais partiel d'un
constructeur), P2.15 (événements minute, build du 12 mai aussi), P3.9 (membre à constructeur inline,
`inline_depth(2)`), P5.8 (constante à gauche), P6.4 (moment de la conversion), P7.4 (borne `!=`)._
_Phase 13, documentation Kochise ([61](61-kochise-docs.md)) : P1.11 (îlots SHC recompilés, observé)
et P3.11 (faits du manuel Metrowerks, documenté) ajoutés hors du décompte ; P6.8 complété
(intrinsèques `__fsca`/`__fsrra`, essai)._
_Recompté en phase 14 (US3, [64](64-units-7.md)) : 109 → 115 patterns. Comptés : P1.11, P3.11, P6.10
et P7.15 (phase 13, autres chantiers, jusqu'ici hors décompte), P4.24 et P5.11 (phase 14, prouvés,
contre-épreuves `xfail_p14_inline_dtor_depth.cpp` et `xfail_p14_u16_or_mars.cpp`). Compléments :
P2.4 (variable `short` contre `?:`), P2.13 (ordre des champs), P3.1 (valeur gardée après une
jointure, `-O4`), P4.18 (17 `__sinit` de formes nouvelles), P5.5 (lecture directe : prouvé avec R3),
P5.9 (copies hors ligne de l'assertion inline), §9 (trois écarts nouveaux), §10 (familles de la phase
14). Les ajouts des autres chantiers de la phase 14 ne sont pas comptés ici._
_Phase 14 US1 ([62](62-fpscr-render.md)) : P6.11 ajouté (modes du FPU dans le code SHC, observé),
hors du décompte ci-dessus ; P6.1 complété (modèle d'appel `__mw_fpscr`, mesure avant/après, reste
des appels indirects)._
_Recompté en phase 15 (US4, [70](70-units-8.md)) : 115 → 119 patterns. Comptés : P6.11 (phase 14,
jusqu'ici hors décompte), P1.12 et P1.13 (phase 15, autres chantiers, observés), P2.17 (phase 15,
prouvé : type du paramètre et copie du prologue). Compléments : P1.7 (chaînes identiques fusionnées),
P2.8 (instruction écrite avant l'appel, dans le délai), P2.15 (paramètre `unsigned short` d'une
méthode, événements minute de deux armes), P4.4 (`if (this) new`), P4.7 (liste de cibles membre
d'une arme), P5.8 (registre du pas), P6.2 (littéraux `0.90000004f`, `0.46666667f`), P6.5 (ordre des
blocs avec `<=`), P8.7 (trois locaux), P8.17 (mot de drapeaux lu avant le test), §9 (neuf
blocages anciens levés par le plug-in R3 sans retouche, onze fonctions, et deux avec une retouche ;
trois écarts nouveaux)._
_Phase 16 US3 ([74](74-game-residue.md)) : P4.25 ajouté (ajusteur de `this` d'une base secondaire,
essai), hors du décompte ci-dessus ; P1.10 complété (lecture des tables `{chargement,
libération}` et des talons vides en position miroir)._
_Phase 16 US2 ([73](73-units-9.md)) : P2.18, P3.12, P4.26, P5.12, P7.16 et P8.18 ajoutés (prouvés),
hors du décompte ci-dessus ; P8.7 complété (ordre des déclarations, quatre unités) ; §9 : 8C185D94
résolu (P4.26), cinq écarts nouveaux._
_Phase 17 US3 ([78](78-units-10.md)) : P6.12, P8.19 et P8.20 ajoutés (prouvés), hors du décompte
ci-dessus ; P4.17 complété (statique scalaire à initialiseur constant, symboles `sel$N`) ; §9 :
`TWindowEff::run_task` résolu (P6.12), deux écarts nouveaux (éditeurs de pose)._
_Phase 17 US4 ([79](79-enemy-states.md)) : P4.27 ajouté (répartiteur de phases, état paramétré par
une constante ; essai)._
_Phase 18 US1 ([80](80-units-11.md)) : P2.21, P3.13, P7.17 et P8.21 ajoutés (prouvés), P8.22
(essai, un écart observé), hors du décompte ci-dessus ; P3.12 complété (bornes `CLAMP` en ternaire
imbriqué, `d *= p; *v += d;`) ; index rapide (3 lignes) ; §9 : quatre écarts nouveaux (éditeurs
de brouillard et de caméra, petites fonctions) ; 8C217F8C résolu (pointeur posé puis avancé)._
_Phase 19 US1 ([85](85-dumps-audit.md)) : P8.23 ajouté (champ d'un tableau global de structures,
`add #k` avant l'indice en `-O4` ; essai et observé), hors du décompte ci-dessus ; index rapide
(1 ligne)._

_Phase 19 US3 ([87](87-units-12.md)) : P3.14, P6.13, P7.18, P8.24 et P8.25 ajoutés (prouvés), hors du
décompte ci-dessus ; P1.7 et P4.18 complétés ; §9 : trois blocages anciens levés, huit écarts nouveaux._

_Phase 21 US1 ([93](93-units-14.md)) : P2.26, P3.16, P4.32, P4.33, P7.20, P7.21, P7.22 et P8.26 ajoutés
(prouvés), hors du décompte ci-dessus ; P4.25 prouvé (ajusteur 8C21E17C) ; index rapide (7 lignes) ;
§9 : 8C18055C, 8C1813EC, `TAdVmuSaveCheck::run_task` et `TQuestListOnline` levés, trois écarts
nouveaux._

_Phase 22 US1 ([97](97-units-15a.md)) : P2.31, P2.32, P5.14, P7.25, P8.28, P8.29 et P8.30 ajoutés
(prouvés), hors du décompte ci-dessus ; index rapide (7 lignes) ; §9 : constructeur de `TOKeyAncient02`
levé (P8.28), cinq écarts nouveaux._

_Phase 24 US1 ([105](105-units-17a.md)) : P2.41, P5.16, P7.30, P7.31, P8.34 et P8.35 ajoutés
(prouvés), hors du décompte ci-dessus ; P2.31, P8.7 et P8.32 complétés ; index rapide (6 lignes) ;
§9 : `find_door_key_by_id` levé, quatre lignes nouvelles._

Les patterns à prouver en priorité : les machines à états par
`__ptmf_scall` (P4.16 ; leurs tables sont prouvées en phase 12, sauf `TBoss4DarkFalz` et
`TBoss4Type3`), la structure rendue par valeur (P2.10), le cas 6 du §9 avec le build de mars, et les
champs de bits C, jamais rencontrés (P8.6).

_Phase 22 US3 ([99](99-signatures-5.md)) : P2.27, P2.28 et P2.29 ajoutés (signatures)._

_Phase 22 US2 ([98](98-units-15b.md)) : P1.19, P2.30, P7.23, P7.24 et P8.27 ajoutés (prouvés), hors du décompte
ci-dessus ; index rapide (5 lignes) ; §9 : trois écarts nouveaux (contrôle `__ctype_map`, quads gardés en
registres, `bra ; nop` de la visibilité)._

_Phase 23 US1 ([101](101-units-16a.md)) : P1.20, P2.36, P3.17, P6.14, P7.26, P7.27 et P8.31 ajoutés
(prouvés), hors du décompte ci-dessus ; P8.28 complété ; index rapide (5 lignes) ; §9 : feuilles des
éditeurs de pose levées (P7.27), trois écarts nouveaux._

_Phase 23 US2 ([102](102-units-16b.md)) : P4.35, P5.15, P7.28 et P8.32 ajoutés (prouvés), hors du
décompte ci-dessus ; P2.25, P2.30, P5.5 et P8.31 complétés ; index rapide (4 lignes) ; §9 : quatre
blocages levés, quatre écarts nouveaux ou retentés._

_Phase 24 US3 ([107](107-signatures-7.md)) : P2.37, P2.38, P2.39 et P2.40 ajoutés (observés) ; index rapide (4 lignes)._

_Phase 25 US3 ([111](111-globals-3.md)) : P1.21 ajouté (observé) ; index rapide (1 ligne)._
