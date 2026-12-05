# 220 — Avertissements du décompilateur (phase 116)

_Chantier de `specs/115-decomp-warnings-1/`. Un sous-agent Opus outilleur, relancé une fois par
l'agent principal pour une régression des types de retour ; l'agent principal intègre. 2026-12-05._

## Bilan

- **Bruit FPSCR retiré** (`ExportDecomp.java`) : 97 093 « Removing unreachable block » sur 99 615
  ne sont que l'autre mode (SZ ou PR) d'une instruction flottante encore présente ; chaque ligne est
  vérifiée sur son instruction. 1 692 restent (536 fonctions), triées par cause dans le journal.
- **Sauts de queue** (`ApplyIndirectFpscr.java`, C1 et C2) : 89 `jmp` vers une entrée de fonction
  passent en `CALL_RETURN`. Le décompilateur ne recopie plus le corps de l'appelé dans l'appelant
  (`njSetNextMotionNode` 8C396134 ; `ask_dispatch` 8C1F5C28 : 499 → 13 lignes).
- **Types de retour des appelants** : `CALL_RETURN` cache r0 aux prototypes `DEFAULT`. Le script fixe
  dans le projet Ghidra le prototype d'avant (ou le retour de l'appelé). Contrôle sur tout
  `build/decomp` contre la phase 115 : 0 recul, 6 retours `undefined4` → `int`.
- **Variables du SDK dans `sdk_text`** (C3) : 102 données écrites par du code passent en `WRITABLE`
  (`ApplyMutability.java writable`, +132 lignes `store` dans `symbols/data-writes.csv`).
  `njCnkDirectTextureD8` retrouve ~360 octets de code.
- **Mort du décompilateur sur override** : défaut de Ghidra 12.1.2 (`JumpTable::switchOver` sur une
  table vide après « Illegal op in iblock »), reproduit avec `decomp_dbg`. Déjà évité par le pipeline.
- **Effet** : 102 fonctions changent de C (80 corrigées, 22 appelants d'`ask_dispatch`), 52 fichiers
  de `build/decomp`. Échantillon de 20 (graine 2026) : 19 plus justes, 1 neutre.
- **Mesure inchangée** : 20 030 fonctions ; jeu 98,30 % ; SHC 1 041/1 174. 0 contradiction,
  0 échec, contrôles verts. Point fixe dès la passe 1 dans le dépôt principal (`1871a9e6`).

## Lot

| Lot | Document | Patterns | Appels | Durée |
|---|---|---|---:|---:|
| 1 (outillage, relancé une fois) | [220-lot1](220-decomp-warnings-1-lot1.md) | P1.27 à P1.30 | 314 | 138 min |

## Points tranchés à l'intégration

- **Régression des retours** (9 fonctions SDK passées à `void`) : refusée à la relecture, corrigée
  avant intégration.
- **Délai de code mort de pile à 2** (« Exceeded maximum restarts » 23 → 4) : non retenu, le C de ces
  fonctions ne change pas et 21 autres changent.

## Restes

- « Exceeded maximum restarts » 23, « Heritage » 42, « infinite loop » 150 : non changés.
  `kmiWaitVlank` 8C3C359C : fausse boucle infinie (compteur à rendre `VOLATILE`).
- `_quick_*mvn` : tables chargées par littéral, non lues par `jump_tables.py`.
- 8C3862CC, 8C38628C : `jmp` vers 8C38631C, qui n'est pas une entrée.
- 972 avertissements de branchement interne sur `shld`/`shad`/`div1`.
- `CONCAT31(extraout_var, …)` dans 8C35B7EA et 8C35B802 (appelé `s8`/`s16`, retour `int`).
