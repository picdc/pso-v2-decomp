# 146 — Globales, douzième lot : blocs de données par lecteur, table du frontal (phase 43)

_2026-10-23. Suite de [145](145-globals-11.md) : formats, provenance `analysis`, contrôles et règle
des dumps patchés ([84](84-newserv-patched-dumps.md), [85](85-dumps-audit.md)) inchangés._

## Résultat

| Mesure | Avant | Après |
|---|---|---|
| globales de `symbols/globals.csv` | 4 975 | **5 257** (+282) |
| confiance des nouvelles | — | 282 `probable` |
| jetons `DAT_8c…` (hors commentaires) | 2 651 (1 797 adresses) | **1 601 (936 adresses)** |
| accès `DAT_` couverts (base 45 109 jetons) | 94,12 % | **96,45 %** |
| `check_globals.py` | OK | **OK** (0 erreur) |
| `data_tables.py --check` | OK | **OK** |
| `check_proofs_symbols.py` | 0 contradiction | **0 contradiction** |
| `ApplyGlobals` (copie `build/ghidra-p43-2`) | — | 5 257 appliquées, 0 ignorée |
| `ExportDecomp` | 0 échec | **0 échec (20 009 fonctions)** |

Objectif (≥ 150 globales, ≥ 95 %) : **atteint**.

## 1. Méthode

Outils de [145] copiés sous `build/p43-us1/` (non versionnés) : `scan.py`, `gen.py`, `apply.sh`,
`w.py` (mots de la ROM). Nouveau : `auto.py`, qui regroupe les jetons restants en blocs (écart
≤ 0x30), choisit le type par la largeur des accès du profil (`4:f` → `f32`, 4 → `u32`, 2 → `u16`,
pas de pas régulier ≥ 8 octets : `u32[lignes][pas/4]`) et écarte les chevauchements avec
`globals.csv` et `data-tables.csv` et les impasses de [145] § 7 / [139] § 7.

- 8C334B84 `frontend_mode_table` `u32[70]` : 35 paires {chargement, libération} lues par
  `frontend_mode_common_init` (0x118 octets, [144], [88]). Adresses vérifiées dans la ROM.
- 8C2EEE54 `game_system_clip_x0` `f32` : premier mot du rectangle {0, 0, 20, 15} de `njUserClipping`.
- 280 blocs nommés `<premier lecteur>_data_<adresse>` (`u32`, `f32`, `NjsArgb`, tableaux
  `[lignes][colonnes]` à pas régulier). Le nom ne dit pas le rôle : il est tiré du lecteur seul.
  Les 44 blocs lus comme flottants (`(float)`, `(f32 *)&DAT`) sont typés `f32`.

Par type : voir `symbols/globals.csv` (lignes dont la note porte `docs/146`).

## 2. Contraintes de `check_globals.py` rencontrées

Sept blocs retirés : 8C2FE910, 8C312E18, 8C321BB0, 8C410CA0 (zéro en ROM mais non nul dans 23/23 dumps :
`.data` réécrite), 8C3234EC (2/23), 8C337F22 et 8C509DE8 (fait tiré des seuls dumps patchés).

## 3. Bornes

Toutes les tailles de blocs sont des **bornes basses** : étendue des accès `DAT_` (ou pas régulier
× nombre de lignes vues). Les blocs d'un seul jeton à adresse prise (chaînes, blobs `u8`) ne sont
pas typés : taille inconnue.

## 4. Auto-contrôle : 20 globales tirées au hasard (graine 2026)

`random.Random(2026).sample` des lignes nouvelles triées par adresse. Relecture du contexte de
l'export : **17/20** justes au premier tirage (type et lecteur), **3 corrigées** : 8C30CCA0
(`(f32 *)&DAT` : `u32` -> `f32`), 8C404C28 (`(NjsArgb *)&DAT` : `u32[5]` -> `NjsArgb`), et un bloc
dont la forme est restée à confirmer (8C50B32C, adresse stockée dans un autre bloc). La classe
« flottant lu comme `u32` » a ensuite été corrigée sur tous les blocs (44).

## 5. Impasses

- Noms précis : 280 blocs n'ont qu'un nom dérivé du lecteur. Un passage de renommage par rôle reste à faire.
- Blocs `u8` à adresse seule (385 candidats) non typés ; régions modem/Kamui/SSL de [145] § 7 inchangées.
- Reste 1 601 jetons (936 adresses), surtout modem (8C5D…), Kamui (8C5B9…), 8C4F42 (méthode de saisie `ask_*`).

## Fichiers

- `symbols/globals.csv` : +282 lignes (`analysis`, `probable`, note `docs/146`).
- `docs/146-globals-12.md` : ce document. `symbols/types/globals.h` et `docs/45` : non modifiés (aucun pattern nouveau).
- Non versionné : `build/p43-us1/` (outils, `game.txt`, `auto.json`, exports `decomp-f1`, `decomp-f2`, `ghidra-pristine`).
