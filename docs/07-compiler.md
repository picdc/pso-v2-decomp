# 07 — Compilateur du code du jeu

_Mis à jour le 2026-10-16. Chantier US3 (tâches T017 à T019)._

## Conclusion

| Partie de l'image | Compilateur | Confiance |
|---|---|---|
| **Cœur du jeu** (C++ Sonic Team, environ 11 700 fonctions de `8C010000–8C26C140`, hors îlots ci-dessous) | **Metrowerks CodeWarrior for Dreamcast**, c'est-à-dire le compilateur C/C++ SH-4 propre à Metrowerks, avec son runtime C++ | **`certain`** depuis le 2026-10-16 : 3 fonctions recompilées à l'identique avec `mwshc` 2.4, cf. [11-mwshc-verification](11-mwshc-verification.md) |
| Même cœur : GCC (toutes versions 2.8 à 3.4) | **exclu** | `certain` (règle vérifiée sur 100 % des fonctions concernées de l'image, qui provient du dump `pso-ram.bin`) |
| Même cœur : Hitachi SHC | **exclu** pour la génération de code (le jeu lie toutefois la libc Hitachi) | `probable` |
| Bibliothèques SDK Katana (`8C34D000–8C41F000`), y compris les `.a` « GNU » reconnus par dc-re-ghidra | **Hitachi SHC** (code SHC livré au format ELF) | `probable` |
| Îlots de middleware liés dans le texte du jeu (PPP/TCP d'ACCESS, authentification Dricas, libc Hitachi) | **Hitachi SHC** | `probable` |

En résumé : le jeu n'a **pas** été compilé par GCC. Il ne l'a pas été non plus par le
compilateur Hitachi qui a produit les bibliothèques du SDK. Toutes les empreintes (helpers de
division au format d'appel C, runtime C++ dont les routines correspondent une à une au runtime
Metrowerks, convention de destructeur Metrowerks) désignent le compilateur SH-4 de Metrowerks.
Sega avait annoncé en 1999 qu'il serait fourni avec le kit de développement Dreamcast
([communiqué du 16 mars 1999](https://segaretro.org/Press_release:_1999-03-16:_Metrowerks_Licenses_CodeWarrior_to_Sega_for_Dreamcast_Game_Title_Development)).
C'est cohérent avec la suite de l'histoire : la version GameCube du même code (pso-gc) est
compilée par Metrowerks (`mwcceppc` 1.3.2).

> **Mise à jour 2026-10-18 (phase 11, recherche exhaustive, [50](50-toolchain-search.md) §6).**
> Le plug-in IDE `MW C-C++ SH.dll` de CodeWarrior for Dreamcast **R3, daté du 2 juin 2000**,
> compile maintenant, grâce à un hôte de plug-ins (`tools/cw_plugin_host/`, `// @compiler r3ide`).
> Il reproduit le build de mwshc du 12 mai et en plus les cas 1, 5 et 7 du « blocage » du §9 de
> [45](45-codegen-patterns.md). Il perd en revanche les `render` des portes. Aucun des quatre
> compilateurs connus (mars, mai, plug-in de juin ; R1/R1-FC4 sont nettement plus anciens) ne
> fait tout. Le jeu lie des bibliothèques construites jusqu'en juin 2001 (`ntDic`) : le
> compilateur exact est probablement un build de la ligne R3 postérieur à juin 2000, non trouvé.
> Koncool (« IDE 4.0 ») et Katana R11b contiennent le R2_FC4 du 21 mars, et l'ISO 2.00J extraite
> les builds de mai et de juin déjà connus.

> **Mise à jour 2026-10-17 (phase 11, [50](50-toolchain-search.md)) : build affiné.** Un second
> `mwshc` « 2.4 (Engineering Build) », daté du **12 mai 2000**, vient de CodeWarrior for Dreamcast
> **R3 3.02** (kit japonais SEGA Library 2.00J). Il fait correspondre des fonctions que le build du
> 21 mars ne reproduit pas (`create` des portes, §9 cas 2 de [45](45-codegen-patterns.md)) et
> range les `__sinit` dans une section `.init`, comme l'image. Deux fonctions prouvées ne
> correspondent en revanche qu'avec le build de mars, et le runtime lié est celui de R2_FC4. Le
> compilateur du jeu est donc de la ligne Metrowerks 2.4 de mars–mai 2000, plus probablement R3 ;
> le runtime (table `__sinit` terminée par zéro) date d'avant le changement de 3.00RC1. Le build
> exact reste ouvert ; le build par défaut de `tools/mwshc.sh` reste celui du 21 mars.

> **Mise à jour 2026-10-16 : la confiance passe à `certain`.** `mwshc` 2.4 (Engineering Build du 21 mars
> 2000) recompile à l'octet près les 3 méthodes de compteur de `TItemObj` (`8C0E7640`, `8C0E76D4`,
> `8C0E7714`). Voir [11-mwshc-verification](11-mwshc-verification.md). Le paragraphe suivant
> décrit l'état avant cette vérification.

La confiance restait `probable`, pas `certain`. Aucune chaîne « Metrowerks » ou « CodeWarrior »
n'existe dans l'image, et nous n'avons aucun binaire de référence du compilateur SH de
Metrowerks pour comparer octet à octet (cf. [Impasses](#impasses)).

**Correction d'une hypothèse de départ.** Le plan supposait que les bibliothèques SDK reconnues
par signature, issues des `.a` « GNU » du SDK, étaient des builds **GCC** pouvant servir de
référence. Elles ne le sont pas : leur code porte les marques de SHC (ordre de sauvegarde,
helpers Hitachi `__bfsbu`, division en convention `r1/r0`, cf. familles 1 et 2). Il n'y a donc
**aucun code GCC connu dans l'image**. La référence GCC utilisée ci-dessous est le code source de
GCC lui-même (`config/sh/sh.c`, `config/sh/lib1funcs.asm`).

## Outil et reproduction

```sh
python3 tools/compiler_fingerprint.py                      # tout (≈ 11 s)
python3 tools/compiler_fingerprint.py --section prologue   # famille 1
python3 tools/compiler_fingerprint.py --section helpers    # famille 2
python3 tools/compiler_fingerprint.py --section layout     # famille 3
python3 tools/compiler_fingerprint.py --section cpp        # famille 4
python3 tools/compiler_fingerprint.py --section strings    # famille 5
python3 tools/compiler_fingerprint.py --examples 10        # plus d'adresses d'exemple
```

Le script lit `build/baserom.bin`, `symbols/functions.csv`, `symbols/vtables.csv` et
`../misc/dc-re-ghidra/sdk-symbols.txt` (option `--sigs`). Il contient son propre petit
désassembleur SH-4, vérifié contre `sh-elf-objdump` 2.45.1. Sa sortie est déterministe (deux
exécutions donnent un fichier identique). Chiffres de ce document obtenus avec :

| Entrée | sha1 |
|---|---|
| `build/baserom.bin` | `3a01797301cbcefdb5b7d4c03ed677c96fbacecb` |
| `symbols/functions.csv` (16 196 fonctions) | `a78cd947ae7a3161d10b19f804e4140420932e62` |
| `symbols/vtables.csv` | `85adc7e95d2274c5ecc1ca7b8c335eeb34c7650e` |
| `sdk-symbols.txt` | `8dc5c4f2728ee9505ac54833a241dd0e313b0727` |

Si `functions.csv` change (ré-analyse Ghidra), les comptes bougent légèrement, mais les
proportions et les conclusions ne devraient pas changer.

Pour voir une adresse citée avec le désassembleur de référence :

```sh
sh-elf-objdump -D -b binary -m sh4 -EL --adjust-vma=0x8C000000 \
  --start-address=0x8C118DB8 --stop-address=0x8C118DF0 build/baserom.bin
```

### Sous-ensembles comparés

Le script sépare automatiquement :

- **jeu-coeur** (11 732 fonctions) : texte du jeu, hors libc Hitachi et hors îlots ;
- **jeu-ilots** (851 fonctions) : zones du texte du jeu où les fonctions démarrent souvent sur
  une adresse ≡ 2 mod 4 (détection : au moins 5 fonctions mal alignées, écart inférieur à
  0x2000). Elles contiennent des fonctions SDK signées (`libppp` ×61, `libsh4nlfzn` ×14,
  `libmdmapi` ×2, `libwave` ×1) ;
- **SDK-signé** (1 178 fonctions) : fonctions de `8C34D000–8C41F000` nommées par signature
  dc-re-ghidra.

## Famille 1 — Prologues et épilogues

**Référence GCC.** `push_regs` de `config/sh/sh.c` est identique dans gcc-2.8.1, egcs-1.1.2,
gcc-2.95.3 et gcc-3.0 (et équivalente en 3.4.6) :

```c
/* Push PR last; ... */
for (i = 0; i < 32; i++)                 /* r0..r14 par numéro CROISSANT */
  if (mask & (1 << i) && i != PR_REG) push (i);
for (i = 32; i < FIRST_PSEUDO_REGISTER; i++) ...   /* puis les registres FP */
if (mask & (1 << PR_REG)) push (PR_REG);           /* PR en dernier */
```

Avec GCC, un prologue sauvegarde donc toujours `r8, r9, … r14, pr` dans cet ordre, et les
registres flottants **après** les registres entiers.

**Mesures** (`--section prologue`) :

| Mesure | jeu-coeur | jeu-ilots (SHC) | SDK-signé (SHC) |
|---|---|---|---|
| Ordre r8–r14 décroissant (r14 d'abord), fonctions à ≥ 2 registres | **4 656 / 4 656 (100 %)** | 315 / 318 | 372 / 373 |
| Ordre croissant (GCC) | **0** | 0 | 0 |
| PR sauvegardé en dernier | 7 257 (premier : 10, milieu : 22) | 383 | 518 |
| Registres FP sauvegardés **avant** les GP | **559** (après : 0, mêlés : 1) | 0 (après : 2) | 5 (après : 7) |
| Frame pointer `mov r15,r14` | 14 (tous dans le runtime C++ `8C18D…`) | 5 | 0 |
| Delay slot de `rts` = dernier dépilement `mov.l @r15+` | 57,2 % | 39,6 % | 45,1 % |

Exemples : prologue décroissant en `8C010448` (`mov.l r14,@-r15 ; mov.l r13,@-r15 ; … ;
sts.l pr,@-r15`), FP avant GP en `8C011434` (`fmov.s fr15,@-r15 ; fmov.s fr14,@-r15 ;
fmov.s fr13,@-r15 ; mov.l r14,@-r15 …`).

**Lecture.**

- L'ordre décroissant sur **100 %** des 4 656 fonctions du cœur contredit la règle GCC de
  toutes les versions examinées. **GCC est exclu.** Cet indice ne sépare pas SHC de Metrowerks,
  qui sauvegardent tous deux r14 en premier.
- L'ordre des registres flottants les sépare en revanche. Le cœur sauvegarde `fr15…fr12`
  *avant* les registres entiers (559 cas sur 560). Le code SHC fait l'inverse : 9 cas sur
  14 dans les îlots et le SDK, et les 5 exceptions SDK sont dans `libninja`
  (`_njDirectDraw` en `8C39A068`, `_njCnkEasyVertexVNX` en `8C3B57DC`), qui contient de
  l'assembleur manuel. C'est un indice **modéré** : l'effectif SHC est faible.
- L'entrelacement du prologue avec le corps (49 % contre 48 % pour le SDK) et le remplissage
  des delay slots ne discriminent pas.

## Famille 2 — Helpers arithmétiques

### 2a. Aucune routine libgcc

On a assemblé les premières instructions de chaque helper de `lib1funcs.asm` (gcc-2.95.3) avec
`sh-elf-as`, puis cherché les séquences d'opcodes obtenues dans **toute** l'image :

| Helper GCC | Occurrences |
|---|---|
| `__sdivsi3_i4` (SH4, variantes double et single) | 0 et 0 |
| `__udivsi3_i4` | 0 |
| `__sdivsi3`, `__udivsi3` (non-i4) | 0 et 0 |
| `__ashlsi3` / `__lshrsi3` / `__ashrsi3` (table + `braf`) | 0 |
| `__movstr` | 0 |
| chaîne `__ashiftrt_r4_N` | 0 |

Reproduction des motifs :

```sh
mkdir -p /tmp/gccref && cd /tmp/gccref
curl -sLO https://raw.githubusercontent.com/gcc-mirror/gcc/releases/gcc-2.95.3/gcc/config/sh/lib1funcs.asm
curl -sL -o sh.c https://raw.githubusercontent.com/gcc-mirror/gcc/releases/gcc-2.95.3/gcc/config/sh/sh.c
grep -n -A16 '^push_regs' sh.c
cat > pat.s <<'EOF'
	.little
	.text
	lds r4,fpul ; float fpul,dr0 ; lds r5,fpul ; float fpul,dr2 ; fdiv dr2,dr0 ; rts ; ftrc dr0,fpul
	sts.l fpscr,@-r15 ; mov #8,r2 ; swap.w r2,r2 ; lds r2,fpscr
	mov #1,r1 ; cmp/hi r1,r5
	mov r4,r1 ; mov r5,r0 ; tst r0,r0
	mov #0,r0 ; div0u ; rotcl r4 ; div1 r5,r0
	mov #31,r0 ; and r0,r5
	mov.l @(60,r5),r0 ; mov.l r0,@(60,r4)
	shar r4 ; shar r4 ; rts ; shar r4
EOF
sh-elf-as -little -isa=sh4 -o pat.o pat.s && sh-elf-objdump -d pat.o
```

Les opcodes obtenus sont recopiés dans `GCC_PATTERNS` du script.

### 2b. Deux jeux de routines de division, deux conventions d'appel

Le script classe toute routine appelée qui contient au moins 16 `div1` selon la convention de
ses arguments (signé = `div0s`, non signé = `div0u` en tête). La distinction quotient/reste est
déduite de la structure (sauvegarde du signe par `movt`, correction finale) : elle n'a pas été
vérifiée par exécution.

| Routine | Convention | Type | Appels jeu-coeur | jeu-ilots + libc | SDK |
|---|---|---|---|---|---|
| `8C12BE80` | Hitachi : dividende `r1`, diviseur `r0` | signé | 0 | 26 | 142 |
| `8C12BF34` | Hitachi | non signé | 0 | 9 | 39 |
| `8C12C02C` | Hitachi | signé (reste ?) | 0 | 21 | 28 |
| `8C12C0F4` | Hitachi | non signé (reste ?) | 0 | 2 | 30 |
| `8C18ECD0` | **C : `r4`, `r5`** | signé (quotient) | **304** | 0 | 0 |
| `8C18ED70` | C | non signé (quotient) | **29** | 0 | 0 |
| `8C18EE08` | C | signé (reste) | **152** | 0 | 0 |
| `8C18EEBC` | C | non signé (reste) | **13** | 0 | 0 |
| **Total** | C `r4/r5` | | **498** | **0** | **0** |
| **Total** | Hitachi `r1/r0` | | **0** | **58** | **239** |

Le partage est **parfait** : le cœur du jeu n'appelle jamais les helpers Hitachi, et les
parties SHC n'appellent jamais les helpers en convention C. La convention `r1/r0` est celle
du runtime Hitachi (la routine voisine `__bfsbu`, en `8C12BDBC`, est reconnue par CRC dans
`libsh4nlfzn`, la bibliothèque de SHC). Les helpers « C » `8C18EC…` sont rangés dans le même
groupe que le runtime C++ du jeu (famille 4). Ils renvoient T=1 en cas de division par zéro
(`rts ; sett` en `8C18ED6A`).

Si le cœur avait été compilé par SHC, il appellerait les routines Hitachi, déjà liées dans
l'image. Il utilise au contraire son propre jeu de routines, fourni par le runtime de son
compilateur.

### 2c. Faible réduction de force

Sur les 456 appels du cœur aux helpers signés (`8C18ECD0` et `8C18EE08`), **114** passent un
diviseur constant **puissance de 2** (par exemple `8C012A42` : `jsr @r0 ; mov #2,r5`, pour
`(r14+r13-1)/2`). 189 autres passent une autre constante, 153 un diviseur variable. GCC et SHC
remplacent tous deux la division signée par une puissance de 2 par des décalages. Ce n'est pas
discriminant à lui seul, mais cela montre un optimiseur peu agressif. Le constructeur
`TObjPlayer_ctor` (`8C01E920`) le confirme : il relit `this` sur la pile (`mov.l @r15,r3`)
avant presque chaque écriture.

### 2d. La libc Hitachi est liée dans le jeu

`8C12B44C–8C12FC24` contient la libc de SHC (`libsh4nlfzn` : `strlen`, `strncpy`, `memcpy`,
`memset`…, reconnue par CRC). Le cœur l'appelle (`_strncpy` 245 fois, `_memset` 199,
`_memcpy` 129), mais quasiment jamais ses helpers internes `__xxx` : 3 appels seulement, vers
`__umemcmp`/`_memcmp` (même code), `__in_acoss` et `__in_coss`, qui sont des routines
mathématiques et non des helpers de génération de code. Les îlots et le SDK, eux, appellent
`__lsft`, `__mvito4b`, `__slow_mvn`, `__bfsbu`… (127 appels). On a donc lié la bibliothèque C
Hitachi du SDK avec un code généré par un autre compilateur.

## Famille 3 — Alignement, padding, literal pools

| Mesure (`--section layout`) | jeu-coeur | jeu-ilots | SDK-signé |
|---|---|---|---|
| Début de fonction aligné sur 4 | **11 731 / 11 732 (100 %)** | 550 / 851 (64,6 %) | 785 / 1 178 (66,6 %) |
| Début ≡ 2 mod 4 | 1 (`8C0C310A`, probablement un faux début Ghidra) | 301 | 393 |
| Padding entre `rts ; slot` et la fonction suivante | `0x0000` (208 cas, ex. `8C010510`) | quasi aucun | quasi aucun |
| Pool unique après le dernier `rts` | 9 288 | 551 | 970 |
| Pool au milieu (après `bra`) | 11 (ex. `8C02CC30`) | 7 | 2 |

Le cœur aligne **chaque** fonction sur 4 octets et comble avec un demi-mot nul. SHC, tel qu'il
a compilé le SDK et les îlots, aligne sur 2 octets. Le placement des literal pools (un pool en
fin de fonction, rarement au milieu) est commun aux deux et ne discrimine pas.

Aucune trace de bornes d'unités de traduction par le padding : avant chaque fonction du cœur,
on trouve 0 ou 1 demi-mot nul, jamais plus (vérifié sur `8C010000–8C1F3000`, une seule
exception en `8C010000`).

Îlots détectés, avec des bornes approximatives (première et dernière fonction mal alignée) :

| Plage | Fonctions | Contenu (chaînes référencées) |
|---|---|---|
| `8C12D9A2–8C1306AE` | 46 | suite de la libc Hitachi (maths : `__in_coss`, `__pow10`…) |
| `8C1F3262–8C206350` | 540 | pile PPP/TCP d'ACCESS (`ASK Copyright (C) ACCESS CO.,LTD.`, `kernel\ppp.c`), `libppp` signée |
| `8C22F586–8C23A096` | 244 | authentification Dricas (`POST /cgi-bin/auth.cgi`, `auth01.dricas.com`, HMAC) |
| `8C23C6FA–8C23FC86` | 99 | divers (`prime.prs`, `sg_dpldr.bin`) |

## Famille 4 — Conventions C++

Mesures (`--section cpp`) :

- **this dans r4** : 3 468 des 4 122 méthodes virtuelles du jeu (84,1 %) lisent `r4` dans
  leurs 12 premières instructions. Les autres l'ignorent (méthodes vides, `rts ; nop`). C'est
  la convention C standard, commune à tous les candidats.
- **vtables** : les 1 150 vtables commencent par deux mots nuls. C'est le critère de
  `find_vtables.py`, donc un constat et non une preuve indépendante. Sur 753 appels indirects
  `mov.l @(A,Rm),Rn ; mov.l @(B,Rn),Rk ; jsr @Rk` du cœur, A = **+0x18** dans 551 cas, et
  B ≥ **8** (premier slot après l'en-tête de 8 octets ; ex. `8C01B264`). Un pointeur de vtable
  placé après les données (`TObject` +0x18) et un en-tête de deux mots nuls, c'est la disposition
  de Metrowerks avec `-RTTI off` (en-tête {type_info, décalage}), c'est-à-dire l'option utilisée
  par pso-gc (`CXXFLAGS … -RTTI off`). GCC 2.x avec vtable thunks et `-fno-rtti` produit le
  même en-tête : indice **non discriminant** entre ces deux-là.
- **Destructeurs** (slot 0 des 1 150 vtables) :

  | Motif | Nombre | Exemple |
  |---|---|---|
  | `exts.w r5 ; cmp/pl` : drapeau **short**, libération si **> 0** | **1 118** (+3 mixtes) | `8C010448`, `8C118DB8` |
  | `tst #1` / `and #1` : drapeau `& 1`, style GCC 2 `__in_chrg` | 3 (dont 1 dans un îlot, 1 en zone SDK) | `8C18C178` |
  | aucun des deux | 19 | `8C03061C` |

  De plus, 1 123 destructeurs testent `this != NULL` en tête et 1 105 **renvoient `this`**
  dans `r0`. Le destructeur parent est appelé avec `mov #0,r5` (ex. `8C118DD6`). Le
  destructeur des enfants est appelé virtuellement avec `mov #1,r5` (`8C03314C`). Quand le
  drapeau est > 0, la libération appelle `8C122B3C` (1 090 fois) avec `r4 = *(8C4EA2E0)` (un
  tas) et `r5 = this` : un `operator delete` propre à la classe, mis en ligne.

  C'est **exactement** la convention du runtime Metrowerks (`pso-gc/include/NMWException.h` :
  `DTORCALL_COMPLETE(dtor, obj)` appelle `dtor(obj, -1)`, la destruction partielle passe 0 et
  `delete` passe 1 ; le test est `flag > 0`). GCC 2.x teste `__in_chrg & 1` et ses destructeurs
  ne renvoient rien. La convention de destructeur de SHC n'a pas pu être vérifiée (aucun
  destructeur SHC identifié dans l'image).

  Le corps de `~TObject` (`8C03311C`) correspond ligne à ligne au source pso-gc
  (`src/pso/TObject.cpp`) : test de `m_flags & 0x20`, `m_flags |= 0x20`, destruction des
  enfants, détachement du parent.

- **Runtime C++ du compilateur** (`8C18D0xx–8C18EF54`), reconnu structurellement par le script
  (balayage de tout le texte, pas seulement des fonctions Ghidra) :

  | Adresse | Routine | Correspondance |
  |---|---|---|
  | `8C18E880` | `__register_global_object(obj, dtor, regmem)` : `regmem->next = chain ; ->destructor = dtor ; ->object = obj ; chain = regmem ; return obj` | `pso-gc/src/Runtime/global_destructor_chain.c`, instruction par instruction ; chaîne en `8C4EC920` ; appelée par 5 initialiseurs statiques (`8C28D3D8`…) |
  | `8C18E4A4` | `__destroy_global_chain()` : `while ((it = chain)) { chain = it->next ; dtor(it->object, -1) ; }` (`mov #-1,r13` en `8C18E4AE`) | même fichier |
  | `8C18E4D4` | boucle sur une table de pointeurs terminée par 0 (`8C28FB30`, 41 initialiseurs statiques) | appel des `__sinit_*` |
  | `8C18EC64` | `__ptmf_test(ptmf)` : teste les trois mots `{this_delta, vtbl_offset, func}` | `pso-gc/src/Runtime/ptmf.c` (108 littéraux y pointent) |
  | `8C18ECD0…8C18EF54` | division et modulo en convention C | cf. famille 2 |

  Toutes ces routines utilisent un frame pointer (`mov r15,r14`), contrairement au reste du
  cœur : elles ont été compilées à part, comme une bibliothèque de runtime.

## Famille 5 — Chaînes de l'image

`--section strings` :

- **Aucun** marqueur GCC : `gcc2_compiled`, `GCC:`, `__tf…`, `_vt.`, `_vt$`, `__builtin_new`,
  `__builtin_delete`, `__pure_virtual`, `__rtti_`, `type_info`, `libgcc`, `Cygnus`, `GNU` :
  0 occurrence chacun.
- **Aucun** marqueur Hitachi (`Hitachi`, `SHC`, `Renesas`, `__ct__`, `__dt__`) ni Metrowerks
  (`Metrowerks`, `CodeWarrior`, `MSL`, `__ptmf`).
- **Aucun nom décoré** (mangling cfront/GCC 2 `__F…`, `__Q2…`) : 0 occurrence. Le jeu n'embarque
  pas de table de symboles.
- **Chaînes d'exception C++** en `8C325A90` : `!bad_exception!!`, `bad_exception`, `exception`,
  `!exception!!bad_exception!!`, `!bad_alloc!`, `Allocation Failure`,
  `!exception!!bad_alloc!!`. Elles sont référencées **uniquement** depuis le runtime C++ du jeu
  (`8C18D7E0`, `8C18D7EC`, `8C18E358`, `8C18E36C`, `8C18E420`, `8C18E4A0`). Ce format de
  « chaîne de type » délimitée par des `!` ne vient ni de GCC (qui utilise des objets
  `type_info` et des fonctions `__tf`) ni de SHC (absent du SDK). Il est compatible avec
  l'identification de types par chaînes du runtime d'exceptions Metrowerks, mais **non
  vérifié** contre un source de référence (cf. impasses).

## Hypothèses rivales

| Indice | GCC Cygnus (SDK « GNU ») | Hitachi SHC 5.x (SDK) | Metrowerks CW for DC |
|---|---|---|---|
| F1 ordre r14→r8 (100 % du cœur) | **contredit** (r8→r14 dans toutes les versions) | compatible | compatible |
| F1 FP avant GP (559/560) | contredit | plutôt contredit (SHC : FP après, 9/14) | compatible, non vérifié sur référence |
| F2 aucun helper libgcc | **contredit** (un SH4 GCC appelle `__sdivsi3_i4` etc.) | compatible | compatible |
| F2 division `r4/r5`, 498 appels, jamais les helpers Hitachi | contredit (ce ne sont pas les routines libgcc) | **contredit** (SHC appelle `r1/r0`, cf. SDK et îlots) | compatible (runtime propre) |
| F3 alignement 4 + padding nul | possible | **contredit** (SHC aligne sur 2) | compatible |
| F4 destructeur `short flag > 0`, renvoie `this` | **contredit** (`__in_chrg & 1`) | inconnu | **identique** au runtime MW (`DTORCALL_COMPLETE` = −1) |
| F4 `__register_global_object`, `__destroy_global_chain`, `__ptmf_test` | contredit (GCC : `atexit`, `__do_global_dtors`) | inconnu | **identiques** aux sources du runtime MW |
| F5 aucune chaîne GCC, chaînes `!type!` | contredit | neutre | compatible |
| Contexte : Metrowerks fournit CodeWarrior à Sega pour le kit DC (1999) ; PSO GC compilé par MWCC | — | — | compatible |

Un dernier scénario reste ouvert : un SHC plus récent (6.x/7.x) qui aurait changé de convention
de division et de runtime C++. Il n'est soutenu par aucun indice. Il faudrait un binaire SHC
6.x pour l'écarter formellement.

## Impasses

1. **Pas de référence GCC dans l'image.** Les `.a` « GNU » du SDK reconnus par dc-re-ghidra ont
   été compilés par SHC (ordre de sauvegarde, `__bfsbu`, division `r1/r0`). Leur nom vient du
   format du fichier, pas du compilateur. On s'est rabattu sur les sources de GCC (`sh.c`,
   `lib1funcs.asm` de 2.8.1 à 3.4.6, téléchargés depuis `gcc-mirror` sur GitHub).
2. **`sh-elf-gcc` absent** : impossible de compiler de petits motifs C++ pour comparer
   directement. Seul `sh-elf-as` a servi, pour assembler les helpers libgcc.
3. **Compilateur Metrowerks SH introuvable** : CodeWarrior for Dreamcast n'est ni distribué ni
   installé. La comparaison avec le runtime MW passe donc par le **source PowerPC** du même
   runtime (pso-gc), au niveau sémantique, pas octet à octet.
4. **Signatures Hitachi incomplètes** (corrigé en phase 123) : on croyait que les routines de
   division `8C12BE80…` ne correspondaient pas par CRC aux `__divls`/`__divlu` de R10/R11
   (tailles 178/166 octets). C'est faux pour R10.1 : `__divls` (180 octets avec le pool),
   `__divlu` (168), `__divws`, `__modls` et `__modlu` sont identiques à l'octet aux membres de
   `libsh4nlfzn` du Katana SDK R10.1, relocation vers `__errno` comprise
   (docs/226-near-3-lot5.md § 1). L'écart de CRC venait sans doute des 4 octets relogés ou du
   bourrage. Elles sont prouvées par la bibliothèque (`tests/mwshc/shc/hitachi_libc_asm.c`).
5. **Format `!bad_alloc!!…`** : recherches web (« !bad_alloc!! », `__throw_catch_compare`)
   sans résultat. `gh search code` n'était pas utilisable. L'attribution de ce format à
   Metrowerks n'est pas prouvée.
6. **Pas de version de compilateur** : aucune chaîne de version. Les seules dates de build
   (`Apr 27 2000`, `Oct 17 2000`, en `8C2EC2F7`) appartiennent aux bibliothèques réseau.

## Conséquences pour une décompilation *matching*

- La toolchain à chercher est **Metrowerks CodeWarrior for Dreamcast** (compilateur C/C++ SH-4
  Metrowerks, vers 1999–2000, livré par Sega dans le kit de développement), **pas** GCC ni,
  pour le cœur, Hitachi SHC. Contrairement à `mwcceppc` (GameCube), decomp.me ne le propose pas.
  Il fait cependant partie du Katana SDK (cf. [09-codewarrior-search](09-codewarrior-search.md)),
  et il a été récupéré puis validé : voir [11-mwshc-verification](11-mwshc-verification.md). Les options probables sont celles de pso-gc : C++ sans RTTI,
  optimisation modérée (divisions par 2^n non réduites).
- Les **îlots** (PPP ACCESS, Dricas, libc Hitachi) et les bibliothèques SDK sont du code SHC
  tiers. Ils n'ont pas à être décompilés : on les lierait tels quels, comme des objets binaires.
- Une décompilation **non-matching** recompilée avec GCC (`sh-elf-gcc`) devra fournir des
  équivalents des helpers `8C18ECD0…` (division et modulo en convention C, résultat dans `r0`)
  et du runtime C++ MW (chaîne de destructeurs globaux, `__ptmf_*`). Elle devra aussi respecter
  la convention de destructeur `dtor(this, short flag)` partout où le code natif appelle des
  destructeurs virtuels (slot 0, flag 1 = libérer, −1 = complet, 0 = partiel).

## Observations utiles aux autres chantiers

- **Frontières de fonctions** : dans le cœur, toute fonction commence sur une adresse multiple
  de 4. Un « début » ≡ 2 mod 4 dans `8C010000–8C1F3000` ou `8C240000–8C26C140` est presque
  sûrement un faux début (seul cas : `8C0C310A`). Dans les îlots et le SDK, l'alignement sur 2
  est normal.
- **Fonctions manquantes dans `functions.csv`** : `__register_global_object` (`8C18E880`), et
  **40 des 41 initialiseurs statiques** listés par la table `8C28FB30` (entrées
  `8C28D390–8C28FAE4`, une petite section de code au milieu du `.rodata`). Un script de
  découpage peut créer ces fonctions depuis la table.
- **Noms proposés** (provenance `heuristic:compiler_fingerprint`, confiance `probable`) :
  `8C18ECD0` `__mw_sdiv` (quotient signé), `8C18ED70` `__mw_udiv`, `8C18EE08` `__mw_smod`,
  `8C18EEBC` `__mw_umod`, `8C18E880` `__register_global_object`, `8C18E4A4`
  `__destroy_global_chain`, `8C18E4D4` `__call_static_initializers`, `8C18EC64` `__ptmf_test`,
  `8C4EC920` `__global_destructor_chain`, `8C28FB30` `__sinit_table`. Côté Hitachi
  (convention `r1/r0`) : `8C12BE80` division signée, `8C12BF34` division non signée,
  `8C12C02C` et `8C12C0F4` restes (noms Hitachi `__divls`/`__divlu`/`__modls`/`__modlu`,
  confirmés à l'octet par la bibliothèque R10.1 en phase 122, docs/226-near-3-lot5.md § 1).
- **Unités de traduction** : le padding (un seul demi-mot nul au maximum) ne marque pas les
  limites d'objets. Pour découper, il faudra d'autres indices : pools de chaînes, ordre des
  vtables, chaînes `custom\xxx.c` des îlots.
- **Types** : la libération des objets passe par `8C122B3C(heap = *(8C4EA2E0), ptr)`
  (1 090 destructeurs), probablement un `free` de tas applicatif. À nommer côté US4.
