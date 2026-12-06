# 227 — Phase 123, lot 7 : bornes et débuts de fonctions (US3)

_Worktree `wt/p123-7`, branche `phase123-7`, base `81bf7380`. 2026-12-06. Brouillon :
`scratch-7/` (non versionné : membres extraits du kit, script de comparaison)._

## Bilan

| Mesure | Valeur |
|---|---:|
| Débuts ajoutés (`function-bounds.csv`) | 13 (6 demandés, 7 trouvés en chemin) |
| Débuts supprimés | 1 (`ua_auth_query` 8C2385A0) |
| Effet attendu sur le nombre de fonctions | 20 033 → **20 045** (+13 −1) |
| Bornes corrigées par ces débuts | 4 sur 5 (`pdVmsLcdBlt`, `njTexMemCopy`, `njLoadTextureLN`, les deux `…MultiLightVector`) |
| Îlot `shc_misc_8C23C698` | fin 8C23CA08 → 8C23CA06 (`source-layout.csv`) |
| `_quick_mvn`, `_quick_odd_mvn` | vérifiées ; aucun changement possible ou utile |
| docs/07 | phrase sur `__divls`/`__divlu` corrigée |
| Doublon `dricas_kanji_code.c` | fichier retiré ; preuve de 8C2397AE reprise par `dricas_miniwave.c` |
| `function_bounds.py --check` | OK (0 erreur) |
| `check_proofs_symbols.py` | 0 contradiction |
| `run_proofs.sh` | 1 385 fichiers conformes, 0 échec |
| Patterns versés dans docs/45 | aucun |

Méthode. Chaque membre du kit (Katana SDK R10.1, `Gnu/lib*.a`, hors dépôt) est extrait dans le
brouillon. Un script de brouillon place la section du membre pour que le symbole tombe à
l'adresse visée, puis compare à l'image, relocations masquées. Il liste aussi l'adresse de chaque
symbole global du membre. Rien du kit n'est versé : seulement des noms et des adresses.

## 1. Débuts manquants de `sdk_text`

Tous les membres sont identiques à l'octet sur toute leur section (relocations masquées).

| Adresse | Nom | Membre (R10.1 Gnu) | Avant | Après | Preuve du début |
|---|---|---|---|---|---|
| 8C37EADC | `pdVmsLcdBltAsmFlipV` | libshinobi `lcdasm_.obj.elf` (176 o.) | dans le corps de `pdVmsLcdBlt` | `create` (règle `island`) | relocation du membre `lcdvms_` +0x154 → `_pdVmsLcdBltAsmFlipV` ; le mot 8C37ECE0 de l'image vaut 8C37EADC ; `jmp @r3` en 8C37ECCA ; suit le pool de `pdLcdExit` |
| 8C37EB0E | `pdVmsLcdBltAsmFlipH` | idem | idem | `create` (`island`) | relocation +0x150 ; mot 8C37ECDC ; `jmp` en 8C37ECC4 ; suit `rts` et deux `.word` |
| 8C37EB3A | `pdVmsLcdBltAsmFlipHV` | idem | idem | `create` (`island`) | relocation +0x158 ; mot 8C37ECE4 ; `jmp` en 8C37ECD0 ; suit `rts` |
| 8C37EB66 | `pdVmsLcdBltAsm` | idem | idem | `create` (`island`) | relocation +0x15C ; mot 8C37ECE8 ; `jmp` en 8C37ECD6 ; suit `rts` |
| 8C38F3AA | `njTexMemCopy32` | libninja `njTexMemCopy_.obj.elf` (160 o., 7 symboles) | dans `njTexMemCopy` | `split` (`manual`) | symbole global du membre ; atteint par continuité (`bf` non pris en 8C38F3A8) ; aucune référence |
| 8C38F3D8 | `njTexMemCopy16` | idem | idem | `split` (`manual`) | idem (`bf` en 8C38F3D6) |
| 8C38F3F6 | `njTexMemCopy8` | idem | idem | `split` (`manual`) | idem (`bf` en 8C38F3F4) |
| 8C38F40E | `njTexMemCopy4` | idem | idem | `split` (`manual`) | idem (`bf` en 8C38F40C) |
| 8C38F422 | `njTexMemCopy2` | idem | idem | `split` (`manual`) | idem (`bf` en 8C38F420) |
| 8C38F432 | `njTexMemCopy1` | idem | idem | `split` (`island`) | cible du `bf` de 8C38F420 ; suit `rts ; nop` |
| 8C391DF4 | `njLoadFileTexture` | libninja `njLoadTextureLN_.obj.elf` (5 380 o.) | dans `njLoadTextureLN` | `split` (`island`) | table `__njloadtexture` 8C40CCB8 = {8C391DF4, 8C392BF4} (relocations `DSG` du membre) ; `jmp @r0` en 8C391DF0 |
| 8C3A67D0 | `njCnkSetSimpleMultiLightVectorEx` | libninja `njCnkSimpleMultiLight_.obj.elf` (408 o.) | dans `njCnkSetSimpleMultiLightVector` | `create` (`island`) | `bra` de 8C3A6804 ; suit `rts` en 8C3A67CC |
| 8C3D0F7C | `njCnkSetEasyMultiLightVectorEx` | libninja `njCnkEasyMultiLight_.obj.elf` (408 o.) | dans `njCnkSetEasyMultiLightVector` | `create` (`island`) | `bra` de 8C3D0FB0 ; suit `rts` |

Les sept débuts hors de la liste de départ :

- `njTexMemCopy16/8/4/2/1` : le membre exporte sept entrées. Sans elles, `njTexMemCopy` garde
  128 octets de code d'autres fonctions. Ce sont des entrées secondaires par continuité, comme
  `_quick_strcpy1` (8C12C314, précédent de la règle `manual`). `match_sdk_libs.py` notait un conflit
  de noms R11b/SL2.00J (`kmiMemCopy8/4/2/1`, docs/63 § 4) ; le nom R10.1 est celui du membre lié
  ici, identique sur les 160 octets.
- `…MultiLightVectorEx` : cause réelle des deux bornes « 56 contre 4 » (§ 2).

### Lignes écrites

`symbols/sdk-analysis-names.csv` (13 lignes, insertion triée, provenance `sdk-island` comme
`njFadeDisable` du lot 7 de la phase 122) :

```
8C37EADC,pdVmsLcdBltAsmFlipV,sdk-island,probable,[semantic] zone SDK; libshinobi.a lcdasm_.obj.elf (R10.1 Gnu) identique a l octet (symbole global pdVmsLcdBltAsmFlipV); cible du jmp de pdVmsLcdBlt (pool 8C37ECE0) apres le pool de pdLcdExit; phase 123 docs/227-near-4-lot7.md
8C37EB0E,pdVmsLcdBltAsmFlipH,sdk-island,probable,[semantic] zone SDK; libshinobi.a lcdasm_.obj.elf (R10.1 Gnu) identique a l octet (symbole global pdVmsLcdBltAsmFlipH); cible du jmp de pdVmsLcdBlt (pool 8C37ECDC) apres rts; phase 123 docs/227-near-4-lot7.md
8C37EB3A,pdVmsLcdBltAsmFlipHV,sdk-island,probable,[semantic] zone SDK; libshinobi.a lcdasm_.obj.elf (R10.1 Gnu) identique a l octet (symbole global pdVmsLcdBltAsmFlipHV); cible du jmp de pdVmsLcdBlt (pool 8C37ECE4) apres rts; phase 123 docs/227-near-4-lot7.md
8C37EB66,pdVmsLcdBltAsm,sdk-island,probable,[semantic] zone SDK; libshinobi.a lcdasm_.obj.elf (R10.1 Gnu) identique a l octet (symbole global pdVmsLcdBltAsm); cible du jmp de pdVmsLcdBlt (pool 8C37ECE8) apres rts; phase 123 docs/227-near-4-lot7.md
8C38F3AA,njTexMemCopy32,sdk-island,probable,[semantic] zone SDK; libninja.a njTexMemCopy_.obj.elf (R10.1 Gnu) identique a l octet (symbole global njTexMemCopy32); entree secondaire atteinte par continuite depuis njTexMemCopy (bf non pris en 8C38F3A8); phase 123 docs/227-near-4-lot7.md
8C38F3D8,njTexMemCopy16,... (bf non pris en 8C38F3D6) ...
8C38F3F6,njTexMemCopy8,... (bf non pris en 8C38F3F4) ...
8C38F40E,njTexMemCopy4,... (bf non pris en 8C38F40C) ...
8C38F422,njTexMemCopy2,... (bf non pris en 8C38F420) ...
8C38F432,njTexMemCopy1,sdk-island,probable,[semantic] zone SDK; libninja.a njTexMemCopy_.obj.elf (R10.1 Gnu) identique a l octet (symbole global njTexMemCopy1); cible du bf de 8C38F420 apres rts; phase 123 docs/227-near-4-lot7.md
8C391DF4,njLoadFileTexture,sdk-island,probable,[semantic] zone SDK; libninja.a njLoadTextureLN_.obj.elf (R10.1 Gnu) identique a l octet (symbole global njLoadFileTexture); cible du jmp de njLoadTextureLN par la table 8C40CCB8; 3584 o. jusqu a njLoadMemoryTexture; phase 123 docs/227-near-4-lot7.md
8C3A67D0,njCnkSetSimpleMultiLightVectorEx,sdk-island,probable,[semantic] zone SDK; libninja.a njCnkSimpleMultiLight_.obj.elf (R10.1 Gnu) identique a l octet (symbole global njCnkSetSimpleMultiLightVectorEx); cible du bra de njCnkSetSimpleMultiLightVector 8C3A6804 apres rts; phase 123 docs/227-near-4-lot7.md
8C3D0F7C,njCnkSetEasyMultiLightVectorEx,sdk-island,probable,[semantic] zone SDK; libninja.a njCnkEasyMultiLight_.obj.elf (R10.1 Gnu) identique a l octet (symbole global njCnkSetEasyMultiLightVectorEx); cible du bra de njCnkSetEasyMultiLightVector 8C3D0FB0 apres rts; phase 123 docs/227-near-4-lot7.md
```

(Les lignes `...` ont la même forme que celle de `njTexMemCopy32` ; texte exact dans le CSV.)

`symbols/function-bounds.csv` : 13 lignes produites par `python3 tools/function_bounds.py` (règles
existantes) :

- règle `island` (8 lignes, suivent une fin de fonction) : 8C37EADC, 8C37EB0E, 8C37EB3A, 8C37EB66,
  8C3A67D0, 8C3D0F7C en `create` ; 8C38F432, 8C391DF4 en `split`. Note générée :
  `debut de fonction de bibliotheque place dans un ilot SHC: NOM (symbols/sdk-analysis-names.csv, tools/match_sdk_libs.py --islands)`.
- règle `manual` (5 lignes, atteintes par continuité ; la règle `island` les refuse) : 8C38F3AA,
  8C38F3D8, 8C38F3F6, 8C38F40E, 8C38F422 en `split`, `bounds-fix,certain`. Ajoutées à `MANUAL` de
  `tools/function_bounds.py`, comme 8C12C314. Exemple :
  `8C38F3AA,split,bounds-fix,certain,entree secondaire: njTexMemCopy32 (libninja njTexMemCopy_.obj.elf R10.1 identique a l'octet) atteinte par continuite depuis njTexMemCopy 8C38F3A0 (bf non pris en 8C38F3A8 ; phase 123 ; docs/227)`.

## 2. Bornes à revoir

| Fonction | functions.csv | Vraie fin (membre) | Ce qui suit | Correction |
|---|---:|---|---|---|
| 8C37ECB0 `pdVmsLcdBlt` | 208 | 8C37ECEC (60 o. avec le pool) | `syCblCheckBroadcast` 8C37ECEC | Les 148 o. de trop sont le code des quatre `pdVmsLcdBltAsm*` (8C37EADC-8C37EB8B), atteints par ses quatre `jmp` : l'analyse les a mis dans son corps. Corrigé par les quatre débuts du § 1. |
| 8C38F3A0 `njTexMemCopy` | 160 | 8C38F3AA (10 o.) | `njTexMemCopy32` | Corrigé par les six débuts du § 1. Le corps garde ses tests de dispatch dispersés (8C38F3D4, 8C38F3F2, 8C38F40A, 8C38F41E, 4 o. chacun), placés après les entrées dans le membre. |
| 8C391DCC `njLoadTextureLN` | 3 138 | 8C391DF4 (40 o.) | `njLoadFileTexture` (3 584 o.) | Corrigé par le début 8C391DF4. Le `jmp @r0` par la table 8C40CCB8 a été lu comme un saut interne. |
| 8C3A6804 `njCnkSetSimpleMultiLightVector` | 56 | 8C3A6808 (4 o. : `bra Ex ; mov #1,r4`) | `njCnkSetSimpleMultiLightPoint` | Les 52 o. de trop sont `…VectorEx` 8C3A67D0, **avant** la fonction, atteint seulement par ce `bra`. Corrigé par le début 8C3A67D0. |
| 8C3D0FB0 `njCnkSetEasyMultiLightVector` | 56 | 8C3D0FB4 (4 o.) | `njCnkSetEasyMultiLightPoint` | Même cas : début 8C3D0F7C. |

Ni données ni bourrage : tout l'écart est du code de fonctions voisines sans début. Le lot 7 de la
phase 122 ne voyait pas les `VectorEx` : leurs octets sont les mêmes dans les deux membres
(relocations masquées), donc pas d'occurrence unique.

## 3. Îlots SHC

### 8C2385A0 `ua_auth_query` : supprimé

- Avant : `8C2385A0,create,bounds-fix,probable,prologue apres rts en 8C23859C` (règle `prologue`).
- Le code : `UA_Query` 8C23859C commence par `rts ; mov #0,r0`, posé à la place des deux premiers
  empilements (r14, r13). 8C2385A0 empile r12..r8 et PR, utilise r13/r14 puis les dépile sans les
  avoir empilés (docs/45 P9.85, docs/226-near-3-lot6.md). Aucune référence à 8C2385A0 dans l'image.
- Mécanisme : une ligne `delete` est refusée par `--check` (« faux debut precede d'une fin de
  fonction », car elle suit le `rts`). Ajout dans `tools/function_bounds.py` d'une petite liste
  `PATCHED_STARTS` (même forme que `DATA_BUFFERS`) : `candidates()` y écrit la ligne `delete` (après
  la règle `prologue`) ; `check()` l'admet si elle suit exactement `rts ; mov #0,r0`, sinon erreur.
- Ligne écrite :
  `8C2385A0,delete,bounds-fix,probable,faux debut: suite du prologue patche de UA_Query 8C23859C (rts et mov #0 vers r0 a la place des deux premiers empilements) : depile r13/r14 sans les empiler ([45] P9.85 ; docs/227)`
- Nom retiré de `symbols/sdk-analysis-names.csv` :
  `8C2385A0,ua_auth_query,island-analysis,probable,automate de l'authentification Dricas: …`.
- Le code de 8C2385A0-8C2387AF n'a plus de fonction (il ne s'exécute jamais). `UA_Query` garde ses
  4 octets : aucun mécanisme n'étend un corps au-delà d'un `rts`.
- Restes non touchés (générés par les passes) : `functions.csv`, `function-names.csv`, et les notes
  de `globals.csv` qui citent `ua_auth_query` (`str_dot`, `ssl_setup_state`, `ua_auth_state`).

### `shc_misc_8C23C698` : fin avant 8C23CA08

- La plage vient de `symbols/source-layout.csv` (règle `range`, bornes incluses), reprise par
  `translation-units.csv` et `coverage.py` (`shc_matched`).
- Dernière fonction SHC : `vsGetTickCount` 8C23C9EE, `rts` en 8C23C9F0, pool jusqu'à 8C23CA07.
  8C23CA08 `TFontSmallLobby_dtor` est du code mwshc (prouvé, `units/TFontSmallLobby_dtor.cpp`).
- Ligne changée : `range:8C23C08C-8C23CA08` → `range:8C23C08C-8C23CA06`, avec une phrase ajoutée
  en fin de motif (sans virgule).
- Effet attendu : `TFontSmallLobby_dtor` sort de l'îlot. `shc_matched` perd une fonction au
  numérateur et au dénominateur ; le jeu gagne une fonction prouvée. `translation-units.csv` est
  à régénérer par les passes.

### `_quick_mvn` 8C12C250 et `_quick_odd_mvn` 8C12C1B8

- `_quick_mvn` : membre `__q_mvn.obj.elf` (192 o.) identique. functions.csv : 116 o. C'est tout le
  code : 8C12C250-8C12C25F, cas 8C12C266-8C12C2A9 (table appliquée, `jump-tables.csv`), boucle
  8C12C2F0-8C12C30F. Le reste est pool, bourrage et table (8C12C2AC-8C12C2EF). Bornes justes.
- `_quick_odd_mvn` : membre `__q_fmvn.obj.elf` (164 o., à partir de `__quick_evn_mvn` 8C12C1AC)
  identique. functions.csv : 12 o. pour chacune des deux entrées. Les cas 8C12C1C8-8C12C20B et la
  table 8C12C20C-8C12C24F n'ont pas de symbole dans le membre : ils sont partagés par les deux
  entrées (saut indirect sans borne, docs/221-decomp-warnings-2-lot1.md). Un corps ne peut pas les
  contenir deux fois. Pas de début à ajouter, pas de changement.

## 4. docs/07-compiler.md

§ 4 des limites (~ligne 371) et la liste des noms (~ligne 413) : la phrase disait que
`__divls`/`__divlu` ne correspondaient pas par CRC. Corrigée d'après docs/226-near-3-lot5.md § 1 :
identiques à l'octet à R10.1 (`__divls`, `__divlu`, `__divws`, `__modls`, `__modlu`), prouvées par
`tests/mwshc/shc/hitachi_libc_asm.c`.

## 5. Doublon `dricas_kanji_code.c`

| Adresse | Dans `dricas_kanji_code.c` | Ailleurs |
|---|---|---|
| 8C239576 `waveMail_guess_kanji_code` | `near` | `@addr` par la bibliothèque dans `katana_libwave.c` ; `near` dans `dricas_miniwave.c` |
| 8C239732 `waveMail_convert_kanji_code` | `near` | `@addr` dans `dricas_miniwave.c` (objet entier) |
| 8C2397AE `waveMail_isalpha` | `@addr` | `@addr` dans `dricas_miniwave.c` (et copie dans `dricas_miniwave_str.c`) |

- Toutes ses fonctions sont prouvées ailleurs. `run_proofs.sh` sur les quatre fichiers avant
  retrait : tous OK (`dricas_miniwave.c` 44/44, `dricas_miniwave_str.c` 3/3, `katana_libwave.c`
  1/1). Le fichier entier est retiré.
- `symbols/proofs.csv`, ligne 8C2397AE : `proof_file` passe de `tests/mwshc/shc/dricas_kanji_code.c`
  à `tests/mwshc/shc/dricas_miniwave.c` ; ajout dans l'hypothèse : « preuve reprise par
  dricas_miniwave.c apres le retrait du doublon dricas_kanji_code.c en phase 123 ».
- Aucun autre fichier de `tests/mwshc/` touché. Deux commentaires y citent encore le fichier
  retiré : l'en-tête de `katana_libwave.c` (« near dans dricas_miniwave.c et dricas_kanji_code.c »)
  et la ligne `@addr 8C2397AE` de `dricas_miniwave_str.c` (« deja prouvee dans
  dricas_kanji_code.c »). À corriger par l'agent principal.
- L'histoire du fichier (sections `#pragma section`, essais sur `guess`) reste dans docs/196,
  docs/223-shc-8-lot3.md et docs/226-near-3-lot1.md.

## 6. Fichiers modifiés

- `symbols/sdk-analysis-names.csv` (+13, −1), `symbols/function-bounds.csv` (+13, 1 ligne changée),
  `symbols/source-layout.csv` (1 ligne), `symbols/proofs.csv` (1 ligne).
- `tools/function_bounds.py` : 5 entrées `MANUAL`, liste `PATCHED_STARTS` et sa garde dans `check()`.
- `docs/07-compiler.md`, ce document.
- Supprimé : `tests/mwshc/shc/dricas_kanji_code.c`.

## 7. Contrôles

- `python3 tools/function_bounds.py --check` : OK, 0 erreur. Une relance de
  `python3 tools/function_bounds.py` n'ajoute rien (point fixe du CSV).
- `python3 tools/check_proofs_symbols.py` : 0 contradiction.
- `tools/run_proofs.sh` (suite entière, après retrait) : 1 385 fichiers conformes, 0 échec, 0 erreur (15 031 recompilées, 75 par bibliothèque).

## Points à trancher

1. **Provenance `sdk-island` dans `sdk_text`** : `match_sdk_libs.py --islands` remplace tout le bloc
   `sdk-island` de `sdk-analysis-names.csv` ; il effacerait ces 13 lignes (et `njFadeDisable`,
   `njFadeEnable` de la phase 122), qui ne sont pas dans les îlots. Ce script ne tourne pas dans
   `rebuild.sh`. Choix possible : une provenance propre à `sdk_text`, lue aussi par `island_starts()`.
   La note générée « place dans un ilot SHC » est aussi inexacte pour `sdk_text`.
2. **`njTexMemCopy16/8/4/2/1`** : ajoutés en plus des six débuts demandés (+5 fonctions). Ils
   corrigent la borne de `njTexMemCopy`. À retirer si l'agent principal veut s'en tenir aux six.
3. **`PATCHED_STARTS`** : nouvel outil minimal pour 8C2385A0. Alternative : une impasse permanente
   sans suppression (le nombre de fonctions serait alors 20 046).
4. **`shc_matched`** : la fin de l'îlot change le dénominateur (−1 pour `TFontSmallLobby_dtor`, −1
   pour `ua_auth_query`) et le numérateur (−1). À noter dans le bilan de phase.
5. **Commentaires périmés** dans `katana_libwave.c` et `dricas_miniwave_str.c` (§ 5).

## Auto-contrôle

Moins de 20 éléments : tous relus (pas de tirage). 13 débuts, 1 suppression, 5 bornes, 2
fonctions `_quick_*` : 21 éléments.

- 8 membres recomparés à l'image (script de brouillon) : 8/8 sans différence hors relocations.
- 4 relocations de `lcdvms_` (+0x150 à +0x15C) contre les mots 8C37ECDC-8C37ECE8 : 4/4.
- Table 8C40CCB8 = {8C391DF4, 8C392BF4} : conforme.
- 13 lignes de nom présentes, sans virgule dans la note ; `ua_auth_query` absent : conforme.
- 8C2385A0 : `rts ; mov #0,r0` juste avant, aucune référence dans l'image : conforme.
- `_quick_mvn` 116 o. = somme des trois plages de code : conforme.
- Résultat : 21/21.
