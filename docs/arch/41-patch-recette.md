# 41 — Recette de patch : d'une preuve recompilable aux octets

_Phase 138, lot 4. Suite de [40-patch-sh4](40-patch-sh4.md). 2026-12-11._

## Rôle

Une preuve de `tests/mwshc/` est un source C ou C++ qui redonne l'octet exact de l'image. C'est la
meilleure base de patch : on modifie le source, on recompile avec le même compilateur et les mêmes
options, et seul le changement voulu diffère. Ce document donne la marche à suivre avec les outils du
dépôt, puis un exemple complet, calculé mais **non appliqué** au dépôt.

Rien ici ne modifie `tests/`, `symbols/` ni `build/`. Tout se fait dans un brouillon.

## Schéma

```text
symbols/proofs.csv ──> preuve (tests/mwshc/...)  ──copie──> brouillon/x.cpp
                                                     │
            tools/mw_compare.py x.cpp  (MATCH : base saine)
                                                     │ modifier la fonction
            tools/mw_compare.py --diff x.cpp  (écart lu, taille nouvelle)
                                                     │
          tient en place ?  ── oui ──> remplacement sur place (40 §5.5)
                 │ non
          tools/mwshc.sh ... -o patch.o  ──>  sh-elf-ld --defsym ... -Ttext=8C296D00
                                                     │
          accroche : mot de table / vtable / pool (40 §5.1, §5.2) ou détour (40 §5.4)
                                                     │
          copie de build/baserom.bin patchée ──> cmp -l, sh-elf-objdump
```

## 1. Trouver la preuve et la relancer

1. Chercher l'adresse dans `symbols/proofs.csv` (colonne `proof_file`). Exemple :
   `grep '^8C03B6B8,' symbols/proofs.csv` donne `tests/mwshc/player_handlers.cpp`.
   `python3 tools/arch_check.py --where 8C03B6B8` donne aussi la zone, la source de `build/src/` et
   les mots de l'image qui citent l'adresse.
2. Lire l'en-tête de la preuve : `// @flags` (niveau, souvent `-O4`), `// @compiler` (`r3`,
   `r3ide`, `shc-5.1r13`), `#include "include/..."` (en-têtes de `tests/mwshc/include/`), `// @sym`
   (adresses des appelées et globales).
3. Copier le fichier dans le brouillon. `tools/mw_compare.py` recopie lui-même
   `tests/mwshc/include/` à côté du source s'il le trouve : gardez la copie dans un dossier qui a un
   lien `include` vers `tests/mwshc/include`, ou recopiez les déclarations utiles dans le fichier.
4. Relancer : `python3 tools/mw_compare.py copie.cpp`. Toutes les fonctions doivent afficher
   `MATCH`. Sinon la base n'est pas saine (mauvais dossier d'en-têtes, mauvais compilateur).

Une fonction sans preuve (`near`, ou SDK) n'a pas de source qui fait foi. Lire alors son pseudo-C
(`build/src/index.csv` → fichier) et le désassemblage, et écrire le patch à partir de zéro.

## 2. Modifier et mesurer

- Modifier la fonction dans la copie, en gardant son étiquette `// @addr`.
- `python3 tools/mw_compare.py --diff copie.cpp` aligne, par adresse, les octets de l'image et les
  octets compilés. On y lit :
  - la **nouvelle taille** (ligne de la fonction : `N bytes`) ;
  - où commence l'écart ;
  - si le nouveau code déborde sur la fonction suivante.
- Si la taille nouvelle ≤ l'étendue d'origine (code + pool), le remplacement sur place est possible
  ([40-patch-sh4](40-patch-sh4.md) §5.5). Les relocations (appels, globales) restent à résoudre : ce
  sont les mots marqués `..` par `--diff`.

## 3. Compiler hors de `mw_compare.py`

`tools/mw_compare.py` compile dans un dossier temporaire et ne garde pas l'objet. Pour lier un patch,
compilez vous-même avec les mêmes options :

```text
mwshc (défaut) :
  tools/mwshc.sh -proc SH4 -endian little -mw_fp hardware -Cpp_exceptions off -O2 \
                 <options de @flags> -lang c++ -o patch.o patch.cpp
mwshc R3 (@compiler r3) :      MWSHC_DIR=<dossier R3> tools/mwshc.sh ...      (docs/50)
plug-in IDE (@compiler r3ide) : MWSHC_PLUGIN=<MW C-C++ SH.dll> tools/mwshc.sh ...
SHC (@compiler shc-5.1r13) :    tools/shc.sh -cpu=sh4 -endian=little -fpu=single <@flags> \
                                  -listfile=x.lst -show=object x.c
```

- mwshc rend un objet **ELF** : `sh-elf-objdump -m sh4 -dr patch.o` le lit, `sh-elf-ld` le lie.
- mwshc range chaque fonction dans sa propre section `.text` (une fonction = code + pool). Le patch
  ne contient donc que ce qu'on y écrit.
- SHC rend un objet **SYSROF** (pas ELF) : `tools/sysrof.py` le lit, mais `sh-elf-ld` ne le lie pas.
  Pour un patch, préférez mwshc même pour remplacer du code SHC : la convention d'appel est la même
  (40 §2.1), sauf MACL.
- Noms : en C++, mwshc décore les noms (`_get_player_by_id__Fi`). Une fonction du SDK se déclare
  `extern "C"` (nom `_syCacheOCBP`). Lister les symboles à résoudre : `sh-elf-objdump -r patch.o`.

## 4. Lier à l'adresse choisie

```text
sh-elf-ld -EL -m shlelf -Ttext=0x8C296D00 \
          --defsym _get_player_by_id__Fi=0x8C021EF8 \
          -e <symbole d'entrée> -o patch.elf patch.o
sh-elf-objdump -m sh4 -d patch.elf          # relire le code lié
sh-elf-objcopy -O binary -j .text patch.elf patch.bin
```

- Un `--defsym` par symbole externe. Les adresses viennent de `symbols/functions.csv` et
  `symbols/globals.csv` (et des lignes `// @sym` de la preuve).
- `-Ttext` doit être aligné sur 4 (pools).
- Plusieurs fonctions : un seul objet, l'éditeur de liens les met bout à bout (alignement de
  section 4).

## 5. Appliquer à une copie et vérifier

Script minimal (Python), sur une **copie** de `build/baserom.bin` :

```text
rom = bytearray(open(BASEROM,'rb').read())
o = ADRESSE - 0x8C000000
assert rom[o:o+len(code)] == bytes(len(code))      # zone vraiment vide
rom[o:o+len(code)] = code
rom[T-0x8C000000:T-0x8C000000+4] = struct.pack('<I', ADRESSE)   # mot d'accroche
open(SORTIE,'wb').write(rom)
```

Contrôles :

1. `cmp -l build/baserom.bin copie.bin | wc -l` : seuls les octets voulus changent.
2. `sh-elf-objdump -D -b binary -m sh4 -EL --adjust-vma=0x8C000000 --start-address=... copie.bin` :
   relire le code posé et le mot d'accroche.
3. Avant de poser l'accroche, vérifier la valeur d'origine du mot (`assert`) : si elle diffère,
   l'adresse est fausse ou l'image n'est pas la bonne.
4. `python3 tools/arch_check.py --where CIBLE` : nombre de mots qui citent l'ancienne fonction. S'il y
   en a plusieurs, décider lesquels changer.
5. Pour le disque (EP) : position dans `DP_ADDRESS.JPN` = adresse − 8C010000 ; chaque mot aligné
   s'écrit `valeur ^ 0x0010241C` (`docs/15-disc-image.md`). La reconstruction du CDI est hors dépôt.
6. L'essai en émulateur est hors dépôt (aucun outil versionné).

Le patch ne passe jamais dans `tools/rebuild.sh` ni dans `tools/run_proofs.sh` : ces outils décrivent
le binaire d'origine et doivent rester inchangés.

## 6. Exemple complet : taille plancher pour la sous-commande 6x87

### 6.1 La fonction

8C03B6B8 `sub6x87_handler` traite la sous-commande 6x87 (« rétrécir un joueur »). **Prouvé** par
`tests/mwshc/player_handlers.cpp` (`@flags -O4`, compilateur par défaut) :

```text
void sub6x87_handler(G_ShrinkPlayer_6x87 *cmd) {
    TObjPlayer *p = get_player_by_id(cmd->header.client_id);
    if (p != 0) {
        float size = cmd->size;          // +4 de la commande
        p->shrink_flags |= 1;            // TObjPlayer +0x514
        p->shrink_size = size;           // TObjPlayer +0x518
    }
}
```

Étendue dans l'image : 8C03B6B8..8C03B6F8 (code 50 octets, bourrage, pool de trois mots : 8C03B6EC =
8C021EF8, 8C03B6F0 = 0x514, 8C03B6F4 = 0x518). La fonction suivante commence en 8C03B6F8
(`player_send_unshrink_6x88`, **prouvé** par `tests/mwshc/units/subcommand_handlers_8C03B6B8.cpp`).

Appelants : `python3 tools/arch_check.py --where 8C03B6B8` trouve **un seul** mot, 8C2F90F0. C'est
le champ `handler` de l'entrée 6x87 de 8C2F8E2C `subcommand_handlers` (entrée en 8C2F90EC :
`87 00 07 00`, sous-commande 0x87, drapeaux 7). 8C037048 `dispatch_subcommand` appelle le traitant
avec la commande en r4 (`jsr @r0 ; mov r11,r4` en 8C0370B4, **prouvé** par
`tests/mwshc/units/TGameProtocol.cpp`).

### 6.2 Le patch voulu

Taille plancher 0.5 : une commande 6x87 ne réduit plus un joueur sous la moitié.

```text
void patched_6x87(G_ShrinkPlayer_6x87 *cmd) {
    TObjPlayer *p = get_player_by_id(cmd->header.client_id);
    if (p != 0) {
        float size = cmd->size;
        if (size < 0.5f)
            size = 0.5f;
        p->shrink_flags |= 1;
        p->shrink_size = size;
    }
}
```

FPSCR : le patch compare deux `float` (`fcmp/gt`) et charge 0.5 par `mova` ; aucun `double`, aucun
changement de mode ([40-patch-sh4](40-patch-sh4.md) §4.2).

### 6.3 Sur place ? Non

`tools/mw_compare.py --diff` sur une copie de la preuve modifiée donne :

```text
8C03B6B8 _sub6x87_handler__FP19G_ShrinkPlayer_6x87   76 bytes ... DIFF at +0x8 (62 bytes)
```

76 octets contre 64 : le nouveau code déborderait de 12 octets sur 8C03B6F8. Le remplacement sur place
est exclu. On passe par la zone libre et le mot de table (méthode 5.1 de [40-patch-sh4](40-patch-sh4.md)).

### 6.4 Compiler et lier

Source du patch : les seules déclarations utiles de la preuve (`G_ClientIDHeader`,
`G_ShrinkPlayer_6x87`, `TObjPlayer` réduit à `shrink_flags` en +0x514 et `shrink_size` en +0x518,
prototype de `get_player_by_id`) et la fonction ci-dessus. Puis :

```text
tools/mwshc.sh -proc SH4 -endian little -mw_fp hardware -Cpp_exceptions off -O2 -O4 \
               -lang c++ -o patch.o patch_6x87.cpp
sh-elf-ld -EL -m shlelf --defsym _get_player_by_id__Fi=0x8C021EF8 -Ttext=0x8C296D00 \
          -e _patched_6x87__FP19G_ShrinkPlayer_6x87 -o patch.elf patch.o
```

Code lié (76 octets, `sh-elf-objdump -m sh4 -d patch.elf`) :

```text
8c296d00: e6 2f  mov.l  r14,@-r15
8c296d02: 22 4f  sts.l  pr,@-r15
8c296d04: 43 6e  mov    r4,r14
8c296d06: e1 85  mov.w  @(2,r14),r0         ! client_id
8c296d08: 0c d1  mov.l  8c296d3c,r1         ! get_player_by_id
8c296d0a: 0b 41  jsr    @r1
8c296d0c: 0d 64  extu.w r0,r4               ! argument dans le délai
8c296d0e: 08 20  tst    r0,r0
8c296d10: 11 8d  bt.s   8c296d36            ! p == 0 : sortie
8c296d12: 03 65  mov    r0,r5
8c296d14: 04 7e  add    #4,r14
8c296d16: 0a c7  mova   8c296d40,r0         ! 0.5f
8c296d18: e8 f1  fmov   @r14,fr1            ! cmd->size
8c296d1a: 08 f0  fmov   @r0,fr0
8c296d1c: 15 f0  fcmp/gt fr1,fr0            ! 0.5 > size ?
8c296d1e: 00 8b  bf     8c296d22
8c296d20: 0c f1  fmov   fr0,fr1             ! size = 0.5
8c296d22: 08 d4  mov.l  8c296d44,r4         ! 0x514
8c296d24: 08 d1  mov.l  8c296d48,r1         ! 0x518
8c296d26: 43 60  mov    r4,r0
8c296d28: 5e 00  mov.l  @(r0,r5),r0
8c296d2a: 01 cb  or     #1,r0
8c296d2c: 03 63  mov    r0,r3
8c296d2e: 43 60  mov    r4,r0
8c296d30: 36 05  mov.l  r3,@(r0,r5)
8c296d32: 1c 35  add    r1,r5
8c296d34: 1a f5  fmov   fr1,@r5
8c296d36: 26 4f  lds.l  @r15+,pr
8c296d38: 0b 00  rts
8c296d3a: f6 6e  mov.l  @r15+,r14
8c296d3c: .long 8C021EF8   .long 3F000000 (0.5f)   .long 00000514   .long 00000518
```

### 6.5 Octets avant et après

| Adresse | Avant | Après | Rôle |
|---|---|---|---|
| 8C296D00..8C296D4B | 76 × `00` | `e62f224f 436ee185 0cd10b41 0d640820 118d0365 047e0ac7 e8f108f0 15f0008b 0cf108d4 08d14360 5e0001cb 03634360 36051c35 1af5264f 0b00f66e f81e028c 0000003f 14050000 18050000` | nouvelle fonction |
| 8C2F90F0 | `b8 b6 03 8c` (8C03B6B8) | `00 6d 29 8c` (8C296D00) | traitant de 6x87 |

Application à une copie de `build/baserom.bin` : 69 octets différents (`cmp -l`), tous dans ces deux
plages (les autres octets du code valent déjà zéro). Le désassemblage de la copie en 8C296D00 redonne
le listing ci-dessus. L'original 8C03B6B8 reste en place, inutilisé (rien d'autre ne le cite).

Dans le fichier `DP_ADDRESS.JPN` de l'EP : positions 0x286D00 et 0x2E90F0, mots XORés par `0010241C`.

### 6.6 Variante : détour d'entrée

Si un autre code appelait 8C03B6B8 directement, le mot de table ne suffirait pas. Le détour d'entrée
de 12 octets ([40-patch-sh4](40-patch-sh4.md) §5.4), assemblé par `sh-elf-as` et lié en 8C03B6B8,
donne :

| Adresse | Avant | Après |
|---|---|---|
| 8C03B6B8 | `e6 2f 22 4f 43 6e e1 85 0a d1 0b 41` | `01 d0 2b 40 09 00 09 00 00 6d 29 8c` |

`mov.l @(8C03B6C0),r0 ; jmp @r0 ; nop ; nop ; .long 8C296D00`. r0 n'est pas un argument de
`sub6x87_handler` ; aucune branche interne ne vise 8C03B6B8..8C03B6C3 (relu). C'est une écriture de
**code** : en RAM, il faut invalider le cache d'instructions ([40-patch-sh4](40-patch-sh4.md) §6.1).

### 6.7 Ce que l'exemple ne couvre pas

- Les copies dépliées : `get_player_by_id` est dépliée dans 8C029C60 `sub6x0E_handler`. Un patch de
  `get_player_by_id` ne la toucherait pas (même preuve).
- L'autre bout du réseau : le joueur qui envoie 6x87 garde sa propre logique d'envoi (voir
  [20-reseau](20-reseau.md)).

## 7. Essais de convention faits pour ce lot

Sources courtes compilées avec les compilateurs du dépôt (non versionnées ; reproductibles avec les
commandes du §3) :

| Essai | Résultat |
|---|---|
| mwshc, `S make(int, float)` qui rend une structure de 16 octets | appelant : `mov.l r0,@-r15` (adresse du tampon) puis `jsr`, `x` en r4, `y` en fr4 ; appelée : relit le tampon en `@(16,r15)` après un cadre de 16, soit `@r15` à l'entrée |
| SHC 5.1r13, même source en C | même convention : `mov.l r3,@-r15` dans le délai du `bsr`, relu en `@(20,r15)` après PR et un cadre de 16 |
| SHC, `return g(a * b) + a;` | `sts.l macl,@-r15` en prologue, `lds.l @r15+,macl` en épilogue : MACL conservé |
| mwshc, même source | MACL non sauvé |
| les deux, 6 paramètres entiers | 5ᵉ en `@r15` et 6ᵉ en `@(4,r15)` à l'entrée |

## 8. Modifier X → regarder Y

| Modifier | Regarder |
|---|---|
| une fonction prouvée | sa preuve (`symbols/proofs.csv`), `@flags` et `@compiler` ; `tools/mw_compare.py --diff` pour la taille |
| une fonction plus grosse après patch | zone 8C296D00.. et accroche (table, vtable, pool) ; `arch_check.py --where` pour les références |
| un appel vers une fonction du jeu depuis le patch | `--defsym` avec le nom décoré (`sh-elf-objdump -r`) et l'adresse de `symbols/functions.csv` |
| le fichier du disque | position = adresse − 8C010000, XOR `0010241C` (`docs/15-disc-image.md`) |
