# 40 — Guide de patch SH-4 du binaire

_Phase 138, lot 4 (US4 de `specs/137-arch-1/`). 2026-12-11._

## Rôle

Ce guide dit comment modifier le code du jeu (PSO Ver.2 DC USA, exécutable chargé en 8C010000)
sans casser ce qui l'entoure. Il couvre :

- la carte de la mémoire et les zones libres pour du code ajouté ;
- les conventions d'appel des deux compilateurs de l'image (mwshc pour le jeu, Hitachi SHC pour le
  SDK et les îlots) ;
- le mode du FPU (FPSCR) ;
- les formes du code qui piègent un patch (pools, sauts de queue, tables de saut, délais) ;
- les méthodes de patch et leur vérification avec les outils du dépôt.

La recette pas à pas (recompiler une fonction prouvée, la lier, calculer les octets) et l'exemple
complet sont dans [41-patch-recette](41-patch-recette.md).

Les sous-systèmes eux-mêmes sont décrits par les lots 1 à 3 :
[10-moteur](10-moteur.md) (tâches, tas, rendu, fichiers),
[20-reseau](20-reseau.md) (commandes, sous-commandes 6x, chiffrement),
[30-jeu](30-jeu.md) (joueurs, ennemis, objets, quêtes, menus).

**Niveaux** employés : **prouvé** (preuve recompilée identique à l'octet), **essai** (source compilée
ici avec le compilateur du dépôt, résultat lu), **analyse certaine** (lu dans l'image ou une table de
`symbols/`), **probable**, **hypothèse**. Les règles de l'architecture SH-4 (encodage, caches) ne
viennent pas du dépôt : elles sont marquées **SH-4**.

## Schéma de travail

```text
trouver la fonction        symbols/functions.csv, build/src/index.csv, docs/arch/1x..3x
 └─ lire sa preuve         symbols/proofs.csv -> tests/mwshc/... (le source fait foi)
     └─ choisir l'accroche  table de traitants | vtable | littéral de pool | détour d'entrée
         └─ écrire le patch en C   copie de la preuve, compilée par tools/mwshc.sh (ou tools/shc.sh)
             └─ lier à l'adresse   sh-elf-ld --defsym (zone libre 8C296D00..)
                 └─ appliquer      copie de build/baserom.bin, ou DP_ADDRESS.JPN, ou en RAM
                     └─ vérifier   cmp -l, sh-elf-objdump, tools/mw_compare.py sur la copie de preuve
```

Règle d'or : **ne jamais modifier `build/baserom.bin`, `symbols/` ni `tests/`**. Un patch se
prépare sur une copie, dans un brouillon.

## 1. Disposition mémoire

### 1.1 Sections

Source : `symbols/memory-map.csv` (généré par `tools/memory_map.py`), `docs/02-memory-map.md`,
`docs/15-disc-image.md`. **Analyse certaine** pour les bornes du fichier, **probable** pour la
frontière données/`.bss`.

| Début | Fin | Nom (`memory-map.csv`) | Contenu | Compilateur |
|---|---|---|---|---|
| 8C000000 | 8C010000 | `system` | vecteurs, IP.BIN (8C008000), pile, garde d'intégrité | BIOS, SDK |
| 8C010000 | 8C26C140 | `game_text` | code du jeu ; dernier `rts` en 8C26C13E, son délai en 8C26C140 (8C26BFF0 `TObjCMCheck_update` finit en 8C26C142, 2 octets après la borne de `memory-map.csv`) | mwshc, îlots SHC |
| 8C26C140 | 8C28D390 | `game_vtables` | vtables : 1 147 lignes dans `symbols/vtables.csv` (1 150 selon la note de `memory-map.csv`) | mwshc |
| 8C28D390 | 8C28FB30 | `sinit_text` | initialiseurs statiques | mwshc |
| 8C28FB30 | 8C34D000 | `game_data` | chaînes, tables, `.data` du jeu | — |
| 8C34D000 | 8C418C84 | `sdk_text` | bibliothèques Katana, NETSDK, Sofdec ; mots variables découpés en `sdk_text_varN` | SHC |
| 8C407A58 | 8C40B4FC | `payload_mainana` | chargeur MAINANA, recopié en 8CE08300 avant exécution | SHC |
| 8C418C84 | 8C5DDC20 | `data_bss` | `.data` du SDK, `.bss` du jeu et du SDK | — |
| 8C5DDC20 | 8D000000 | (hors image) | tas `malloc9` | — |

Faits utiles :

- **Fichier exécutable** : `DP_ADDRESS.JPN` du disque, chargé en 8C010000. Ses données initialisées
  finissent en 8C419060 (fin du fichier, 4 231 264 octets). Au-delà, `.bss` à zéro. Un patch
  **statique** (fichier modifié) ne peut écrire que sous 8C419060. Source : `docs/15-disc-image.md`
  (**analyse certaine**).
- **Chiffrement du fichier** (disque de l'Enhancement Pack) : XOR mot à mot avec la clé `0010241C`.
  Position dans le fichier = adresse − 8C010000. Un mot patché aligné sur 4 s'écrit donc
  `nouveau ^ 0x0010241C`. Le disque d'origine utilise PR2 + PRS + fixups : il faut alors passer par
  newserv (`docs/15-disc-image.md`). **Analyse certaine** pour l'EP.
- **Entrée** : 8C010000 `program_entry_start` (32 octets). Elle écrit le registre CCR (FF00001C) :
  garde les bits du masque 0x89AF et pose 0x800 (ICI : invalidation du cache d'instructions). Puis
  elle saute à 8C34D788 `_INIT` (démarrage du SDK). Lu dans l'image (**analyse certaine**).
- **Pile** : 8C34D788 `_INIT` remplit 8C00C000..8C00F400 du motif `SEGA` (0x41474553) avant
  8C34D7C8 `_INITSCT`. C'est la zone de pile de démarrage (**probable** : motif de contrôle de pile ;
  la valeur initiale de r15 vient du chargeur, non lue ici).
- **Tas `malloc9`** : 8C578230 `malloc9_heap_start` = 8C5DDC20, 8C578234 `malloc9_heap_size` =
  0x00A223E0 ; début + taille = 8D000000, fin de la RAM. Allocation par 8C379C6A
  `syMalloc_default_malloc`, libération par 8C379D38 `syMalloc_default_free`
  (`symbols/globals.csv`, **certain**).
- **Tas d'objets** : 8C4EA2E0 `obj_heap` (`THeap`, 0x60000 octets) et 8C4EA2E4 `alt_heap` (0x10000),
  créés par 8C033498 `TMainTask_ctor` ; allocation par 8C122AC8 `THeap_heap_alloc`, prouvée par
  `tests/mwshc/units/THeap.cpp`. Voir [10-moteur](10-moteur.md).
- **Garde d'intégrité** : 8C004000 `low_ram_guard` (0x1000 mots, 8C004000..8C008000). Le jeu la relit
  (8C01E920 `TObjPlayer_ctor` et d'autres) ; **un mot non nul bloque le jeu dans une boucle**
  (`symbols/globals.csv`, **probable**). N'y écrivez jamais.

### 1.2 Îlots SHC dans le texte du jeu

Le texte du jeu contient du code SHC lié tel quel. Source : `symbols/translation-units.csv`,
`build/src/INDEX.md` (**probable**).

| Début | Fin | Îlot | Fichier `build/src/` |
|---|---|---|---|
| 8C12B388 | 8C1307C4 | libc Hitachi (`hitachi_libc`) | `build/src/third_party/hitachi_libc.c` |
| 8C18D360 | 8C18EF84 | runtime Metrowerks (MSL) | `build/src/runtime/MSLRuntimeDC.c` |
| 8C1F30F8 | 8C20631A | PPP/TCP d'ACCESS (`access_ppp_tcp`) | `build/src/third_party/access_ppp_tcp.c` |
| 8C22F498 | 8C23A00E | authentification Dricas (`dricas_auth`) | `build/src/third_party/dricas_auth.c` |
| 8C23C08C | 8C23C9EE | divers SHC | `build/src/third_party/shc_misc_8C23C698.c` |
| 8C23E330 | 8C23FC86 | divers SHC (suite) | `build/src/third_party/shc_misc_8C23E330.c` |

Le runtime MSL est du mwshc (division 8C18ECD0 `_l_divs`, pointeurs de membres 8C18EC4C
`__ptmf_scall`). Les autres îlots suivent les règles SHC de la section 2.

### 1.3 Zones libres pour du code ajouté

| Zone | Taille | Preuve qu'elle est libre | Niveau |
|---|---:|---|---|
| **8C296BA0..8C299674** | 10 964 | zéros dans `build/baserom.bin` (vidage vierge) **et** dans l'image disque (valeur initiale) ; aucun mot de l'image (code, pools, tables) ne pointe dedans ; aucune entrée de `globals.csv` ni `data-tables.csv` ; bourrage entre deux tables Shift-JIS ; newserv y pose ses trampolines (`ExpShare` en 8C296BA0, 44 octets) et le jeu tourne dans 19 vidages sur 23 | **probable** (fort) |
| 8C2B7D34..8C2B7E74 | 320 | zéros (vidage et disque), aucun pointeur, aucun symbole | hypothèse |
| 8C2EBFE1..8C2EC278 | 663 | idem | hypothèse |
| 8C3243A8..8C3245C8 | 544 | idem | hypothèse |
| tas `malloc9` (8C5DDC20..) | variable | allouer par 8C379C6A `syMalloc_default_malloc` au moment du patch | **analyse certaine** (patch en RAM seulement) |

Mesures faites pour ce guide (script ad hoc sur `build/baserom.bin` et l'image disque du dépôt
principal ; recherche de chaque mot de 32 bits aligné sur 2 de 8C010000..8C419060).

Règles pour la zone 8C296BA0 :

- **Évitez 8C296BA0..8C296CAF** : newserv y écrit `ExpShare` (8C296BA0), `NpcInfiniteItems`
  (8C296C00) et `NpcRevive` (8C296C80) (`docs/85-dumps-audit.md` §5). Un patch qui doit cohabiter
  avec ces patchs commence en **8C296D00**.
- Alignez chaque fonction sur 4 (pools `mov.l @(disp,pc)`, section 3.1). Aligner sur 32 (une ligne
  de cache) simplifie l'écriture en RAM (section 6.1).
- La zone est dans le fichier (sous 8C419060) : elle se patche aussi statiquement.
- Elle est marquée `rw-` dans `memory-map.csv` (données pour Ghidra). Le SH-4 du Dreamcast tourne sans
  MMU dans P1 : ces octets s'exécutent comme du code (**SH-4**, et constaté par les vidages patchés).

Zones à **ne pas** utiliser :

- la zone `system` (8C000000..8C010000) : pile, garde 8C004000 `low_ram_guard`, IP.BIN, table
  `KATSUO.SEA` en 8C008400. newserv écrit 8C008100..8C008241 (`UltimateMapFix`) : libre en pratique,
  mais rien ne le prouve dans le code (hypothèse) ;
- les grandes plages de zéros de `sdk_text` (8C412A2E..8C414E78, 8C415060..8C416CD4,
  8C417060..8C418B1D) : données du SDK probables (la zone au-delà de 8C400000 mêle code et données,
  `docs/02-memory-map.md`), deux mots de l'image pointent dans la première et la dernière ;
- le bourrage entre fonctions (`game_text`) : 0 ou 1 demi-mot (`docs/45-codegen-patterns.md` P1.6).

### 1.4 Alignements

| Objet | Alignement | Source |
|---|---|---|
| fonction mwshc | 4 (11 731 sur 11 732) ; un demi-mot `0x0000` de bourrage au plus | P1.1, P1.6 (**prouvé**) |
| fonction SHC | 2 (≈ 35 % des débuts ≡ 2 mod 4) | P1.1 (**observé**) |
| pool de littéraux | 4 (`.word 0x0000` avant si besoin) | P1.5 (**prouvé**) |
| table de saut mwshc | 4, juste après le `jmp @r0 ; nop` | P7.1 (**prouvé**) |
| vtable | 4 ; en-tête de deux mots nuls | P4.12 (**prouvé**) |
| ligne de cache | 32 octets | **SH-4** |

## 2. Conventions d'appel

### 2.1 Registres

Les deux compilateurs ont la même convention de base. Source : `docs/45-codegen-patterns.md` P2.1
(**prouvé** par `tests/mwshc/units/TODoorAncient01.cpp`, `tests/mwshc/floats.cpp`) ; essais de ce
guide avec `tools/mwshc.sh` et `tools/shc.sh` (5.1r13, `-cpu=sh4 -endian=little -fpu=single`).

| Rôle | mwshc (jeu) | SHC (SDK, îlots) |
|---|---|---|
| arguments entiers, pointeurs | r4, r5, r6, r7 | idem |
| 5ᵉ argument entier et suivants | pile : `@r15` à l'entrée, puis `@(4,r15)`… | idem (essai) |
| arguments `float` | fr4 à fr11, dans l'ordre, indépendamment des entiers | idem (essai) |
| retour entier, pointeur | r0 | r0 |
| retour `float` | fr0 | fr0 |
| retour de structure | adresse du tampon **empilée** par l'appelant : `@r15` à l'entrée de l'appelée ; les arguments restent en r4.. (essai) | idem (essai : `mov.l r3,@-r15` dans le délai du `bsr`) |
| petite structure par valeur | copiée dans la zone d'arguments de la pile ; r6 reste libre | P2.13 (**prouvé**) |
| `this` | r4 | — (C) |
| conservés par l'appelée | r8–r14, fr12–fr15 | r8–r14, fr12–fr15, **et MACL** (essai : `sts.l macl,@-r15` dès qu'une fonction fait `mul.l`) |
| détruits par un appel | r0–r7, fr0–fr11, MACH, MACL, PR | r0–r7, fr0–fr11, PR |
| pointeur de pile | r15, décroissant | idem |

Conséquences pour un patch :

- Un patch écrit en C (mwshc ou SHC) appelle n'importe quelle fonction de l'image sans adaptateur.
- **MACL** : mwshc ne le sauve pas. Un patch mwshc appelé depuis du code SHC peut écraser MACL. Le code
  SHC observé relit MACL juste après `mul.l` ; aucun cas de MACL vivant à travers un appel n'est
  connu (hypothèse de risque faible).
- **Division** : mwshc appelle 8C18ECD0 `_l_divs` (aussi 8C18ED70 `_l_divu`, 8C18EE08 `_l_mods`,
  8C18EEBC `_l_modu`) avec r4/r5. SHC appelle ses routines avec **r1/r0** (P1.1). Ne mélangez pas.
- **Retour étroit** : une fonction qui rend `char` ou `short` laisse l'extension à l'appelant
  (`exts.b r0,r0` après le `jsr`, P2.19). Un remplaçant doit rendre une valeur déjà étendue pour
  rester sûr.
- **Destructeurs** : `X *X::~X(short flag)`, drapeau en r5 : `> 0` libère, `0` partiel, `-1` objet
  global (P2.6, **prouvé** par `tests/mwshc/tobject.cpp`, `tests/mwshc/dtors.cpp`).
- **Constructeurs** : rendent `this` (`rts ; mov r4,r0`, P2.5).

### 2.2 Pile et cadre

- Prologue mwshc : `fmov fr15..,@-r15`, puis `mov.l r14..r8,@-r15`, puis `sts.l pr,@-r15`, puis
  `add #-n,r15` (P1.2, **prouvé** par `tests/mwshc/item_count.cpp`). Les copies de paramètres
  (`mov r4,r14`) s'entrelacent avec les sauvegardes.
- Épilogue : ordre inverse, dernier dépilement dans le délai du `rts` (P1.3).
- SHC sauve les flottants **après** les entiers (P1.1) et peut utiliser r14 comme pointeur de cadre.
- Aucune zone rouge : sous r15, la pile peut être écrasée par une interruption (**SH-4**).

### 2.3 Variadiques

Le **dernier paramètre nommé** passe sur la pile, comme les arguments variables, chez les deux
compilateurs. Exemple : 8C399EC0 `njPrint(loc, fmt, ...)` reçoit `loc` en r4 et `fmt` en `@r15`.
8C03F2C4 `debug_printf(fmt, ...)` ne lit aucun registre. Un `float` variable part en 4 octets, sans
promotion. Source : `docs/60-varargs.md`, P2.2 (**prouvé** par
`tests/mwshc/units/TObjItemLight_8C1AB88C.cpp`), P2.11 (**prouvé** par
`tests/mwshc/units/TTecBarta_8C0B9A94.cpp`).

Pour un patch qui appelle 8C12B410 `sprintf` : empilez les arguments variables puis le format, en
ordre inverse, mettez la destination en r4, et rendez la pile après l'appel (`add #4k,r15`). Exemple
dans l'image : 8C037048 `dispatch_subcommand` (`sprintf` en 8C0370A0, trois mots empilés, `add #12,r15`).

### 2.4 Méthodes virtuelles

Source : P4.12 à P4.15 (**prouvé** par `tests/mwshc/item_count.cpp`, `tests/mwshc/floats.cpp`,
`tests/mwshc/player_handlers.cpp`).

- **vtable** : deux mots nuls d'en-tête (jeu compilé sans RTTI), puis les slots. Slot 0 =
  destructeur en +0x08, slot 1 en +0x0C. **slot = (déplacement − 8) / 4**. Une virtuelle pure vaut 0.
- **vptr** : à l'endroit où la classe déclare son premier virtuel. Pour la famille `TObject` : **+0x18**
  (551 appels sur 753 lisent +0x18). Autres racines : +0x4, +0x14, +0x20 (P4.14 ; liste dans
  `symbols/class-hierarchy.csv`).
- **Appel** (r4 = objet) :

| Déplacement dans la vtable | Séquence |
|---|---|
| ≤ +0x3C | `mov.l @(24,r4),r0 ; mov.l @(off,r0),r0 ; jsr @r0` |
| +0x40 à +0x7C | `mov.l @(24,r4),r0 ; mov #off,r2 ; add r0,r2 ; mov.l @r2,r0 ; jsr @r0` |
| ≥ +0x80 | `mov.l @(24,r4),r0 ; mov.l lit(off),r2 ; add r0,r2 ; mov.l @r2,r0 ; jsr @r0` |

- **Arité** : celle du slot, pas celle de la surcharge. Une redéfinition qui ignore r6 reçoit quand
  même r6 (P2.22, P2.37). Un remplaçant de slot doit accepter **tous** les arguments du slot.
- **Membre objet** : `add #k,r4` dans le délai du `jsr` passe un pointeur intérieur (P2.40, P4.13) ;
  le vptr du membre est alors lu en `this + k + décalage`.
- **Ajusteur de base secondaire** : 12 octets `add #-k,r4 ; mov.l lit,r0 ; jmp @r0`, présents
  seulement dans la vtable de la base secondaire. Exemple 8C21E17C
  `quest_list_online_dtor_adjustor_thunk` (P4.25, **prouvé** par
  `tests/mwshc/units/quest_list_online_dtor_adjustor_thunk.cpp`).

Exemple réel : vtable de `TObjPlayer` en 8C26C83C (`symbols/vtables.csv`).

| Mot | Slot | Valeur | Fonction | Mots de l'image qui la citent |
|---|---:|---|---|---:|
| 8C26C844 | 0 | 8C01FA18 | 8C01FA18 `TObjPlayer_dtor` | — |
| 8C26C848 | 1 | 8C0216F4 | 8C0216F4 `TObjPlayer_update` (**prouvé**, `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp`) | 1 |
| 8C26C930 | 59 | 8C0470C8 | 8C0470C8 `TObjAction_clear_status_effects` | 135 |

Le slot 1 n'est cité qu'une fois : changer le mot 8C26C848 ne touche que `TObjPlayer`. Le slot 59
est hérité par 135 vtables : changer le mot 8C26C930 ne touche que `TObjPlayer`, changer le code de
8C0470C8 touche toutes les classes.

### 2.5 Pointeurs de méthode

Un pointeur de fonction membre est un triplet de 12 octets `{ delta de this ; déplacement dans la
vtable ou -1 ; fonction }`. L'appel passe **le triplet en r0** et l'objet en r4, vers 8C18EC4C
`__ptmf_scall` ; 8C18EC64 `__ptmf_test` teste un triplet non nul. Source : P4.15 (**prouvé** par
`tests/mwshc/runtime_lib.c` et `tests/mwshc/units/TWindowDuelResult.cpp`, 8C259718).

Conséquences : un détour d'entrée qui écrase r0 (section 5.4) est **interdit** sur `__ptmf_scall`.
Les machines à états par pointeurs de membres (P4.16, P4.23) se patchent en changeant le mot
« fonction » d'un triplet dans sa table (donnée, section 5.1).

### 2.6 Appel terminal

Une fonction qui finit par un appel saute sans revenir : `mov.l lit(f),r0 ; jmp @r0 ; <argument>`,
sans `sts.l pr` (P2.7, **prouvé** par `tests/mwshc/tail_calls.cpp`, `tests/mwshc/tobject.cpp` :
8C033470 `TObject_log`). mwshc n'utilise jamais `braf` ni `bsr`. Un appel virtuel terminal fait
`mov.l @r2,r0 ; jmp @r0`. Pour un patch : la fonction appelée en queue reçoit le PR de **l'appelant
d'origine**. Un détour qui veut agir « après » une fonction à saut de queue doit s'accrocher dans
l'appelée, ou remplacer le `jmp` lui-même.

## 3. Formes du code qui comptent pour un patch

### 3.1 Pools de littéraux

- Toute constante hors de −128..127 et toute adresse est un mot de 32 bits lu par
  `mov.l @(disp,pc),rN`. mwshc **n'émet jamais** `mov.w @(disp,pc)` (P1.5, **prouvé**).
- **Un pool par fonction mwshc**, après son dernier `rts`, aligné sur 4. Un littéral utilisé deux fois
  dans la fonction n'a qu'un mot : le changer change **tous** ses usages dans cette fonction.
- **SHC** : pools au milieu des objets, pool d'une fonction rangé dans la suivante (P9.48), pool
  commun à deux fonctions (P9.111). Changer un mot de pool SHC peut toucher deux fonctions.
- Constantes flottantes : `mova lit,r0 ; fmov @r0,frN` ; 0.0 et 1.0 par `fldi0`/`fldi1` (P6.2).
- **Portée** (**SH-4**) : `mov.l @(disp,pc)` atteint de (PC & ~3) + 4 à + 4 + 1 020 ; `mova` pareil ;
  `mov.w @(disp,pc)` atteint PC + 4 + 510.
- Un mot de pool se lit par le **cache de données**. Le changer en RAM n'exige aucune invalidation du
  cache d'instructions (section 6.1).
- Piège : quelques mots de pool du SDK sont des variables, écrits par leur propre code via `mova`
  (8C3797D8, 8C379834 ; P1.38). Les îlots `sdk_text_varN` de `memory-map.csv` (49 en tout) diffèrent
  entre vidages. Ne les prenez pas pour des constantes.

### 3.2 Portée des branchements (**SH-4**)

| Instruction | Portée depuis PC + 4 | Délai |
|---|---|---|
| `bt`/`bf` | −256..+254 | non |
| `bt/s`/`bf/s` | −256..+254 | oui |
| `bra`, `bsr` | −4 096..+4 094 | oui |
| `jmp @rN`, `jsr @rN` | toute la mémoire | oui |
| `rts` | PR | oui |

mwshc appelle toujours par `mov.l lit(f),rN ; jsr @rN` (P1.1) : le code mwshc copié ailleurs garde
ses appels justes (adresses absolues). SHC appelle souvent par `bsr` : du code SHC **copié** ailleurs
saute au mauvais endroit. Ne déplacez jamais du code SHC par copie : recompilez-le.

### 3.3 Délais de branchement

- Chaque `jsr`, `jmp`, `bra`, `bsr`, `rts`, `bt/s`, `bf/s` exécute l'instruction suivante **avant** le
  saut. mwshc y range le dernier argument, la valeur rendue, ou une écriture commune (P2.8,
  **prouvé**) : `jsr @r1 ; extu.w r0,r4` en 8C03B6C2 passe l'argument dans le délai.
- Un patch qui remplace un `jsr` doit garder son délai : l'argument y est souvent calculé.
- Une instruction de branchement dans un délai provoque une exception d'instruction illégale de
  créneau (**SH-4**). `sh-elf-as` le refuse.
- Un détour ne doit jamais commencer sur l'instruction d'un délai (elle ne s'exécute qu'avec son
  branchement).

### 3.4 Épilogues partagés et sauts longs internes

- Une grosse fonction mwshc rejoint son épilogue commun par `mov.l lit,rN ; jmp @rN` quand il est hors
  de portée d'un `bra`. La cible suit un pool et ressemble à un début de fonction. Exemple : 8C048F80
  `TObjAction_receive_player_attack` saute à 8C04A718, qui dépile r9..r14 et PR sans les empiler
  (P1.24, **prouvé** par `tests/mwshc/units/TObjAction_8C043774.cpp`, 6 168 octets, fragment compris).
  La règle `tail` de `tools/function_bounds.py` a retiré ce faux début (`docs/218-jumptables-2.md`).
- Conséquence : ne prenez jamais une cible de `jmp` interne pour une entrée de fonction. Vérifiez que
  l'adresse est un début dans `symbols/functions.csv` **et** qu'elle a un prologue.
- Saut dans le corps d'une autre fonction (SDK) : 8C3862B2 saute en 8C38631C, au milieu de
  8C38630C `syFbrSwitchToFiber_ISR_START` (P1.33). Patcher la « queue » d'une fonction peut donc
  changer une autre fonction.
- Entrée sans prologue finie par un `bra` vers la fonction suivante (P1.40, SDK modem).

### 3.5 Tables de saut

- `switch` dense : `shll2 ; mova T,r0 ; mov.l @(r0,rN),r0 ; jmp @r0 ; nop`, puis la table d'**adresses
  absolues** dans le code, juste après (P7.1, **prouvé**).
- Inventaire : `symbols/jump-tables.csv` (525 tables : 498 de mots, 27 de demi-mots ; 25 dans le SDK ; colonnes `jump,table,format,entries,low,bound,targets`), produit par
  `tools/jump_tables.py` (`docs/217-jumptables-1.md`).
- Conséquences :
  - un patch qui écrase du code ne doit pas écraser une table (ce sont des données au milieu du
    texte) ;
  - une fonction à table **copiée** ailleurs saute encore dans l'original (adresses absolues) ;
  - une entrée de table est un point d'accroche de 4 octets pour un seul `case` (méthode 5.1) ;
  - une cible de `case` est un point d'entrée : un détour qui la recouvre casse le `switch`.

### 3.6 Code partagé, dupliqué ou déplié

| Cas | Exemple | Effet sur un patch |
|---|---|---|
| fonction dépliée (inline) | `get_player_by_id` est recopiée dans 8C029C60 `sub6x0E_handler` (P3.9 ; **prouvé** par `tests/mwshc/player_handlers.cpp`) | patcher 8C021EF8 `get_player_by_id` ne change pas les copies dépliées |
| fonction très appelée | 8C021EF8 `get_player_by_id` : 660 mots de l'image la citent | patcher son corps touche tout le jeu |
| méthode héritée | 8C0470C8 cité par 135 vtables | voir 2.4 |
| méthode vide redéfinie | chaque classe a sa copie de `rts ; nop` (P1.4) | patcher une copie ne touche qu'une classe |
| code SDK en double | `syCacheSetForm_P2_` en 8C3781DE et recopiée en 8C008490 ; `memcmp` deux fois (`docs/16-sdk-libraries.md`) | patcher une copie laisse l'autre |
| pool SHC commun | P9.48, P9.111 | un mot touche deux fonctions |
| queue commune SDK | 8C38631C (P1.33) | voir 3.4 |

Pour compter les références à une adresse : `python3 tools/arch_check.py --where ADDR` (section 7).

### 3.7 Assembleur écrit à la main

Deux fonctions du texte du jeu n'ont pas de source C (`symbols/handwritten-asm.csv`) : 8C078B28
`prs_decompress` et 8C21A4C0 `system_restore_bios_vectors_disabled` (`ocbp` en boucle, P1.9). Le SDK en
contient d'autres (interruptions, fibres). Pas de preuve recompilable : patchez-les en assembleur.

## 4. FPSCR et flottants

### 4.1 Ce que fait chaque compilateur

Source : `docs/62-fpscr-render.md`, P6.1, P6.11, `symbols/fpscr-safety.csv` (produit par
`tools/ghidra/fpscr_safety.py`).

- **mwshc (jeu)** : ne touche **jamais** FPSCR. 0 `fschg`, 0 `frchg`, aucun `double` : tout est en
  simple précision (`-mw_fp hardware`). Il suppose **PR = 0** (simple) et **SZ = 0** (`fmov` de
  32 bits) à chaque instruction (**observé** sur tout le cœur, P6.1).
- **SHC (SDK, Ninja, libc)** : change le mode, puis le rend (P6.11, **observé**) :
  - paires `fschg` (copies 64 bits), la seconde souvent dans le délai du `rts` ;
  - paires `frchg` (banque XF) autour de `ftrv` (Ninja) ;
  - copie masquée `sts fpscr ; and 0xFFE7FFFF ; lds` (SZ = PR = 0) avant un appel ;
  - sauvegarde en pile dans les interruptions : 8C379870 `syIntMasterISR` charge 0x00040000 puis
    rend FPSCR avant `rte`.
- **Bilan de `symbols/fpscr-safety.csv`** : 145 fonctions écrivent le mode ou en appellent une qui ne
  le rend pas. 132 `restores` (mode rendu sur tous les chemins, **certain**). 7 `exception` et
  6 `caller` (mode non rendu, ou perdu par l'analyse).

| Exception | Fonction | Mode à la sortie |
|---|---|---|
| bibliothèque C `double` | 8C12F050 `_log10`, 8C12F09A, 8C12F218 | PR = 1 (ou inconnu) |
| saut non local | 8C12BAB8 `longjmp` | rechargé du `jmp_buf` |
| fibres | 8C37F0C4 `buFbrExecFiberServer` | inconnu |
| interruptions | 8C37923C `syIntBrkRteRte` et voisines | `rte` |

### 4.2 Règles pour un patch qui touche des flottants

1. **Écrivez le patch en C** et compilez-le avec `tools/mwshc.sh -mw_fp hardware` (options des
   preuves) ou `tools/shc.sh -fpu=single`. Les deux produisent du code PR = 0, SZ = 0.
2. **Pas de `double`** : en SHC sans `-fpu=single`, un `double` appelle la libc `double`, qui rend
   PR = 1. Le code mwshc qui suit calculerait alors en double précision sur des registres simples :
   résultats faux, sans erreur visible.
3. Si vous appelez 8C12F050 `_log10` (ou une autre exception), remettez PR à 0 après l'appel :
   `sts fpscr,rN ; and 0xFFF7FFFF ; lds rN,fpscr`, comme le font les appelants SHC (P6.11, P9.280).
4. En assembleur : chaque `fschg` ou `frchg` a son jumeau avant tout appel et avant le retour.
5. **Banque XF** : ne l'écrasez pas. Ninja l'utilise par `frchg` autour de `ftrv` ; on ne sait pas si
   elle garde des valeurs d'un appel à l'autre (hypothèse : la matrice courante). À vérifier dans le
   code de 8C38A84C `njRotate` et des fonctions `njCnk*` avant tout patch qui fait `frchg`.
6. fr12–fr15 sont conservés : un patch qui les utilise les sauve (`fmov frN,@-r15`) **avant** les
   registres entiers, comme mwshc.
7. Mode d'arrondi : l'interruption charge FPSCR = 0x00040000 (DN = 1, arrondi au plus proche). La
   valeur du programme principal n'est pas lue dans le dépôt (Ghidra suppose 0x40001 : hypothèse).
   N'en dépendez pas.

## 5. Méthodes de patch

Classées de la plus sûre à la plus risquée.

### 5.1 Remplacer un mot de donnée : table de traitants, vtable, pointeur de fonction

Écrire 4 octets alignés. Aucun code ne bouge. En RAM, l'écriture est atomique pour le CPU et ne
demande aucune invalidation de cache d'instructions.

| Accroche | Où la trouver | Exemple |
|---|---|---|
| table des sous-commandes 6x | 8C2F8E2C `subcommand_handlers` : entrées de 8 octets `{u16 subcommand ; u16 flags ; void *handler}`, terminées par un 0 ; parcourue par 8C037048 `dispatch_subcommand` (`jsr @r0 ; mov r11,r4` en 8C0370B4 : r4 = commande) et 8C036E90 `dispatch_queued_subcommands` | entrée 6x87 en 8C2F90EC, mot du traitant en 8C2F90F0 (= 8C03B6B8) |
| slot de vtable | `symbols/vtables.csv`, `symbols/slot-names.csv` ; mot = vtable + 8 + 4 × slot | 8C26C848 : slot 1 de `TObjPlayer` |
| table de saut d'un `switch` | `symbols/jump-tables.csv` (colonne `table`) | un seul `case` |
| triplet de pointeur de membre | tables de P4.16 / P4.23 | mot « fonction » du triplet |
| pointeur de fonction global | `symbols/globals.csv` (type `void *`, rôles `handler`, `callback`) | voir [20-reseau](20-reseau.md) pour les traitants de commandes |

Contrôle : la nouvelle fonction a **exactement** la convention de l'ancienne (même `this`, mêmes
arguments, même type rendu). Pour une sous-commande 6x : `void f(Cmd *cmd)`, r4 = la commande.

### 5.2 Détourner un appel par son littéral de pool

Changer, dans le pool d'une fonction, le mot qui porte l'adresse de l'appelée. Tous les appels à
cette appelée **dans cette fonction** changent (un mot par littéral et par fonction en mwshc).

- Exemple : le pool de 8C03B6B8 `sub6x87_handler` contient en 8C03B6EC l'adresse 8C021EF8
  (`get_player_by_id`). Le remplacer par une autre fonction ne change que cet appelant.
- Exemples réels de newserv (`docs/85-dumps-audit.md` §5) : `RareDropNotificationsDC` change les mots
  8C195478 et 8C0739B0.
- Même avantage que 5.1 en RAM : c'est une donnée (lue par `mov.l @(disp,pc)`).
- Le remplaçant reçoit les mêmes registres ; il peut appeler l'original puis agir sur r0.

### 5.3 Changer une constante

- **Littéral de pool** : un mot. Exemple : 8C021F18 (dans `get_player_by_id`) vaut 0x0000FFFF, la
  valeur « aucun joueur ». Attention aux usages multiples du mot dans la fonction (3.1).
- **Immédiat 8 bits** : dans l'instruction (`mov #12,r0` = `0C E0` en 8C021F02, borne des 12
  joueurs). Valeur de −128 à 127 seulement. C'est une écriture de **code** : invalidation du cache
  d'instructions en RAM (6.1). Une constante plus large ne tient pas : passez par un pool (5.4).
- Une constante d'une fonction dépliée (3.6) existe en plusieurs copies : cherchez-les toutes.
- Les constantes flottantes sont dans le pool (lues par `mova`) : un mot IEEE 754 simple.

### 5.4 Détour d'entrée vers un trampoline

Remplacer le début d'une fonction par un saut long vers le nouveau code, placé en zone libre (1.3).

Pour une fonction mwshc (début aligné sur 4), 12 octets :

```text
+0  mov.l  @(+8),r0      ! D0 01
+2  jmp    @r0           ! 40 2B
+4  nop                  ! 00 09  (délai)
+6  nop                  ! 00 09  (bourrage, jamais exécuté)
+8  .long  cible         ! littéral aligné sur 4
```

Si le début est ≡ 2 mod 4 (SHC), le littéral tombe en +6 : 10 octets.

Conditions :

- la fonction fait au moins 12 octets jusqu'à son pool, et aucun branchement interne ne vise
  +0..+11 (lire le désassemblage, et `symbols/jump-tables.csv`) ;
- **r0 n'est pas un argument** : vrai pour mwshc et SHC, faux pour 8C18EC4C `__ptmf_scall` (r0 = triplet)
  et les routines de division SHC (r1/r0) ;
- le trampoline remplace **toute** la fonction (cas simple), ou rejoue les instructions écrasées puis
  revient en +12 par un autre saut long (cas difficile : registres vivants, PR, délais) ;
- si l'adresse n'est appelée que par un mot de table ou de pool, préférez 5.1 ou 5.2 : 4 octets au
  lieu de 12, et aucune écriture de code.

Exemple réel : `ExpShare` de newserv réécrit l'épilogue de 8C012884 `enemy_award_experience` à
partir de 8C012980, avec le littéral 8C296BA0 en 8C012988 (`docs/85-dumps-audit.md` §5 et §8).

### 5.5 Remplacement sur place

Si le nouveau code tient dans l'étendue de l'ancien (code + pool), on peut l'écrire à la même
adresse. Bourrez la fin avec `0x0009` (`nop`) ou laissez des octets morts après le `rts`. Vérifiez la
taille avec `tools/mw_compare.py` (colonne des octets de chaque fonction). Les fonctions suivantes ne
bougent pas : jamais de décalage du code voisin (toutes les adresses absolues casseraient).

### 5.6 Comment choisir

| Situation | Méthode |
|---|---|
| traitant de commande, de sous-commande, de menu | 5.1 (table) |
| comportement d'une seule classe | 5.1 (vtable de cette classe) |
| un seul appelant d'une fonction commune | 5.2 (pool de l'appelant) |
| un nombre, une borne | 5.3 |
| fonction appelée de partout, à changer partout | 5.4 ou 5.5 |
| code SDK | à l'appelant du jeu (5.2) plutôt que dans le SDK |

## 6. Pièges

### 6.1 Cache d'instructions et écriture de code en RAM

Faits **SH-4** : cache d'instructions de 8 Ko et cache de données (« opérandes ») de 16 Ko, lignes de
32 octets. P1 (8C000000..) est caché ; P2 (AC000000..) est le même octet sans cache. Le registre CCR
est en FF00001C ; son bit ICI (0x800) invalide tout le cache d'instructions. CCR ne se modifie que
depuis du code exécuté en P2. Le cache d'instructions ne voit pas les écritures du CPU.

Ce que fait le jeu :

- 8C010000 `program_entry_start` pose ICI dans CCR au démarrage (**analyse certaine**, section 1.1).
  On suppose que le chargeur l'appelle par son alias P2 (hypothèse : non vérifié dans IP.BIN).
- 8C02FCF4 `cmd_B2_handler` (commande B2 : code envoyé par le serveur) fait : relocation par
  8C1058CC `rel_relocate_received_code`, puis 8C3784A6 `syCacheOCBP` sur le tampon (écriture des
  lignes du cache de données en mémoire et invalidation), puis appel de l'entrée, puis réponse B3 avec
  le résultat et 8C01C440 `crc32_compute`. **Prouvé** par `tests/mwshc/units/TProtocol.cpp`.
  Il **n'invalide pas** le cache d'instructions : il compte sur un tampon jamais exécuté.
- Le SDK fournit 8C378234 `syCacheICI_P2_` (12 octets, lit CCR) ; aucun mot de l'image ne cite son
  adresse P1 ni P2 : on ne sait pas comment le SDK l'appelle (inconnu).

Règles pour un patch en RAM :

1. Écrire le **code** dans une zone jamais exécutée (zone libre, tampon neuf) : écrire, puis
   `syCacheOCBP` (ou `ocbwb` par ligne) sur l'étendue, puis sauter. C'est ce que fait B2.
2. Écrire **sur du code déjà exécuté** (détour, immédiat) : en plus, invalider le cache
   d'instructions (CCR.ICI depuis P2). Sinon l'ancien code peut encore s'exécuter depuis le cache.
3. Changer un **mot de donnée** (table, vtable, pool) : rien à faire. Le CPU relit par le cache de
   données, qui est cohérent avec ses propres écritures.
4. Faire l'écriture hors interruption et entre deux images ; un détour de 12 octets n'est pas
   atomique. Le traitant B2 s'exécute dans la boucle réseau du jeu (voir [20-reseau](20-reseau.md)).

Un patch **statique** (fichier du disque) n'a aucun de ces soucis.

### 6.2 Exécution depuis P2

- Du code qui écrit CCR doit tourner en P2 (adresse | 0xA0000000 avec 0x0C.. : AC..). Exemple de
  fonctions du SDK prévues pour cela : 8C378140 `_syCacheInit_P2_`, 8C3781DE `_syCacheSetForm_P2_`.
- Du code en P2 s'exécute sans cache : lent. Seul le court passage qui écrit CCR doit y être.
- Les adresses de pool d'une fonction appelée en P2 restent en P1 (8C..) : ses appels repassent en P1.

### 6.3 Liste des pièges

| Piège | Pourquoi | Parade |
|---|---|---|
| pool non aligné | `mov.l @(disp,pc)` lit à (PC & ~3) + 4 + 4·disp | aligner le trampoline sur 4 ; laisser l'éditeur de liens calculer |
| délai écrasé | l'instruction du délai fait partie de l'appel (3.3) | remplacer branche et délai ensemble |
| cible de branchement écrasée | un `bt`, un `bra` ou une table vise le milieu du détour | lire le désassemblage, `symbols/jump-tables.csv` |
| faux début de fonction | cible de saut long interne (3.4) | exiger un prologue et une ligne de `functions.csv` |
| code déplié | copies de la fonction dans les appelants (3.6) | chercher la séquence dans l'image ; lire les preuves des appelants |
| appel de queue | l'appelée revient directement chez l'appelant d'origine (2.6) | s'accrocher dans l'appelée |
| r0 en argument | `__ptmf_scall`, routines SHC (2.5) | pas de détour par r0 ; prendre r1..r3 si libres |
| MACL | conservé par SHC, pas par mwshc (2.1) | sauver MACL dans un patch appelé par du SHC qui l'utiliserait |
| `double`, PR = 1 | 4.2 | `-mw_fp hardware` ou `-fpu=single` |
| `sdk_text` identique aux bibliothèques | 4 756 fonctions sur 4 924 sont des membres des kits, octet pour octet (`tests/mwshc/sdk/`, `tests/mwshc/netsdk/`) ; leur source n'est pas dans le dépôt | patcher à l'appel ; ne pas recopier le code du SDK dans un document |
| mot variable du SDK dans le texte | `sdk_text_varN`, mots écrits par `mova` (3.1) | ne pas les patcher en fichier |
| garde 8C004000 | un mot non nul bloque le jeu (1.1) | n'écrire rien sous 8C010000 |
| zone d'un autre patch | newserv occupe 8C296BA0..8C296CAF | commencer en 8C296D00 |
| vidages patchés | 22 vidages sur 23 contiennent du code newserv (`docs/84-newserv-patched-dumps.md`) | lire le code dans `build/baserom.bin` seulement |
| fonction différée de mwshc | un pragma agit sur la fonction précédente (P8.2960) | recompiler l'unité entière depuis sa preuve |

## 7. Outils du dépôt

| Outil | Usage pour un patch |
|---|---|
| `sh-elf-objdump -D -b binary -m sh4 -EL --adjust-vma=0x8C000000 --start-address=A --stop-address=B build/baserom.bin` | désassembler l'original ou la copie patchée |
| `tools/mw_compare.py` | compiler une copie de preuve et la comparer à l'image (`--diff` : octets alignés par adresse) |
| `tools/run_proofs.sh FICHIER` | rejouer une preuve (code 0 si identique) |
| `tools/mwshc.sh` | lancer mwshc (options des preuves : `-proc SH4 -endian little -mw_fp hardware -Cpp_exceptions off -O2`, plus `@flags`) |
| `tools/shc.sh` | lancer Hitachi SHC 5.1r13 (`-cpu=sh4 -endian=little -fpu=single`) ; sortie SYSROF, lue par `tools/sysrof.py` |
| `tools/arch_check.py --where ADDR` | zone, fonction englobante, preuve, mots de l'image qui citent ADDR (ajout de ce lot) |
| `symbols/proofs.csv` | adresse → fichier de preuve |
| `build/src/index.csv` | adresse → fichier de pseudo-C et classe |
| `symbols/jump-tables.csv`, `symbols/fpscr-safety.csv`, `symbols/memory-map.csv` | pièges 3.5, 4, 1.1 |

Hors dépôt mais présent sur la machine : `sh-elf-as`, `sh-elf-ld`, `sh-elf-objcopy` (binutils SH).
Les compilateurs sont dans `tools/external/` (lien vers le dépôt principal, non versionné).

## 8. Structures et globales transverses

Les détails sont dans les documents des lots 1 à 3. Ce tableau donne les points d'entrée qu'un patch
rencontre le plus souvent.

| Adresse | Nom | Rôle | Document |
|---|---|---|---|
| 8C42D92C | `player_array` | `TObjPlayer *[12]` ; indexé par 8C021EF8 `get_player_by_id` (**prouvé**, `tests/mwshc/player_handlers.cpp`) | [30-jeu](30-jeu.md) |
| 8C428D48 | `local_slot` | slot du joueur local | [30-jeu](30-jeu.md) |
| 8C429500 | `root_protocol` | `TProtocol *` de la connexion | [20-reseau](20-reseau.md) |
| 8C2F8E2C | `subcommand_handlers` | table des sous-commandes 6x (5.1) | [20-reseau](20-reseau.md) |
| 8C4EA2E0 | `obj_heap` | tas des objets `TObject` | [10-moteur](10-moteur.md) |
| 8C4EA2E4 | `alt_heap` | second tas | [10-moteur](10-moteur.md) |
| 8C578230 | `malloc9_heap_start` | tas `malloc9` | [10-moteur](10-moteur.md) |
| 8C42D600 | `game_mode` | mode de la boucle principale 8C01BBEC `main_sequence_loop` | [10-moteur](10-moteur.md) |
| 8C480EC0 | `difficulty` | 0 Normal .. 3 Ultimate | [30-jeu](30-jeu.md) |
| 8C4ED300 | `is_in_quest` | drapeau de quête | [30-jeu](30-jeu.md) |
| 8C28FB30 | `__sinit_table` | 41 initialiseurs statiques | [10-moteur](10-moteur.md) |
| 8C004000 | `low_ram_guard` | garde d'intégrité (1.1) | ce document |

Structure de base : `TObject` (vptr en +0x18, constructeur 8C0330E4 `TObject_ctor`, destructeur
8C03311C `TObject_dtor`, parcours 8C0331E4 `TObject_run_tasks` ; **prouvé** par
`tests/mwshc/tobject.cpp`). Champs et tailles : `symbols/types/objects.h`, `symbols/class-fields.csv`,
[10-moteur](10-moteur.md).

## 9. Points d'accroche

Récapitulatif des accroches de 4 octets connues (données, sans écriture de code) :

| Accroche | Adresse | Taille | Lecteur | Document |
|---|---|---|---|---|
| traitants des sous-commandes 6x | 8C2F8E2C `subcommand_handlers` | 147 × 8 | 8C037048 `dispatch_subcommand` | [20-reseau](20-reseau.md) |
| vtables | 8C26C140..8C28D390 | 1 147 tables (`symbols/vtables.csv`) | `mov.l @(24,r4),r0` | [10-moteur](10-moteur.md), [30-jeu](30-jeu.md) |
| tables de saut | `symbols/jump-tables.csv` | 525 | `jmp @r0` | ce document (3.5) |
| initialiseurs statiques | 8C28FB30 `__sinit_table` | 42 mots | démarrage | [10-moteur](10-moteur.md) |
| littéraux d'appel | pool de chaque fonction mwshc | 1 mot par appelée | `jsr` | ce document (5.2) |

## 10. Modifier X → regarder Y

| Modifier | Regarder |
|---|---|
| un traitant de sous-commande 6x | 8C2F8E2C `subcommand_handlers` (mot +4 de l'entrée), convention `void f(cmd)` en r4 ; [20-reseau](20-reseau.md) |
| une méthode d'une seule classe | sa vtable dans `symbols/vtables.csv` : mot vtable + 8 + 4 × slot ; compter les références (`arch_check.py --where`) |
| une fonction appelée de partout | copies dépliées dans les appelants (preuves) ; détour d'entrée 12 octets (5.4) ; cache d'instructions en RAM (6.1) |
| un calcul flottant | FPSCR PR = SZ = 0 ; pas de `double` ; `symbols/fpscr-safety.csv` pour les appelées (4.2) |
| une constante | littéral du pool (un mot, tous les usages de la fonction) ou immédiat 8 bits ; copies dépliées (5.3) |
| du code dans une grosse fonction | `symbols/jump-tables.csv`, épilogue partagé par `jmp` (3.4), délais (3.3) |
| du code SDK ou d'un îlot SHC | patcher l'appel côté jeu ; `bsr` relatifs, pools partagés (3.1, 3.2) |
| où mettre du code nouveau | 8C296D00..8C299674 (1.3), aligné sur 4 ; fichier : `DP_ADDRESS.JPN` à adresse − 8C010000, XOR 0010241C |
| un patch chargé à l'exécution | commande B2, 8C02FCF4 `cmd_B2_handler` : relocation, `syCacheOCBP`, appel (6.1) |

## 11. Inconnus

- Valeur de FPSCR du programme principal (arrondi) : non lue (4.2, point 7).
- Usage de la banque XF par Ninja d'un appel à l'autre : non vérifié (4.2, point 5).
- Mode d'appel de 8C378234 `syCacheICI_P2_` et mode de l'O-cache (écriture différée ou immédiate) :
  non lus. Règle prudente : toujours `syCacheOCBP` avant d'exécuter du code écrit.
- Valeur initiale de r15 donnée par le chargeur : non lue (pile 8C00C000..8C00F400 probable).
- Zones libres autres que 8C296BA0..8C299674 : candidats seulement (1.3).
- `program_entry_start` exécuté en P2 : hypothèse.
- Atomicité d'un détour face aux interruptions et aux fibres VMU (8C37F598 `_buExecServer`) : non
  étudiée.
