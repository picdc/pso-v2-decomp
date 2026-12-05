# 219 — Mutabilité (phase 115) : données de RAM marquées constantes

_Chantier de `specs/114-mutability-1/`. Cause trouvée en phase 114 (docs/218) : `DreamcastRE.java`
(dc-re-ghidra) marque `CONSTANT` des variables écrites par base + décalage ; le décompilateur lit
alors leur valeur de vidage. Un sous-agent Opus outilleur ; l'agent principal intègre. 2026-12-05._

## Bilan

- **`tools/ghidra/ApplyMutability.java`**, juste après `DreamcastRE.java` : remet en mutabilité
  normale les données `CONSTANT` de `data_bss` (318), `sdk_text_var*` (5) et `system` (2). Les
  littéraux de pool restent `CONSTANT` (47 dans le code d'amorce d'IP.BIN).
- **`tools/data_writes.py`** → **`symbols/data-writes.csv`** (1 908 lignes, `--check` dans
  `rebuild.sh`) : preuves d'écriture dans `game_data` (écriture directe, par indice, valeur qui varie
  entre vidages ou diffère du disque). 31 données de `game_data` repassent en mutabilité normale ;
  2 598 lues seulement restent `CONSTANT`.
- **`TLobbyBall_render`** 8C24154C retrouve son `switch` à 7 entrées sans override.
- **Effet sur le C** : 49 fonctions, 16 fichiers de `build/decomp`. Échantillon de 15 (graine 2026) :
  15 lectures plus justes. Exemples : réponse DHCP de `dhc` 8C1FA75C, bornes de `njUserClipping`,
  vecteur système 8C0000B4 appelé au lieu d'être replié.
- **Mesure inchangée** : 20 030 fonctions ; jeu 13 864, 98,30 % ; SHC 1 041/1 174, 73,91 %.
  0 contradiction, 0 décompilation en échec, contrôles verts. Point fixe dès la passe 1 dans le dépôt
  principal (`14fc1bf3`).

## Lot

| Lot | Document | Patterns | Appels | Durée |
|---|---|---|---:|---:|
| 1 (outillage) | [219-lot1](219-mutability-1-lot1.md) | P1.26 | 112 | 69 min |

## Points tranchés à l'intégration

- **Lignes `store`** (1 237, sans effet aujourd'hui : Ghidra a déjà la référence d'écriture) :
  gardées, elles documentent les écritures et protègent contre un changement d'analyse.
- **Preuve `dumps`** : les vidages servent à constater qu'un mot varie, jamais à nommer. Une variation
  due à un domaine patché pousse vers la mutabilité normale, le sens sûr.

## Restes

- Écriture faite par un appelé (`memcpy`, constructeur) non vue ; aucun cas trouvé.
- Mort du décompilateur sur override (TBoss1Dragon 8C06C5D8, 8C06E1EC) : inexpliquée.
- Avertissements du décompilateur : 145 « Could not recover jumptable », 23 « Exceeded maximum
  restarts » (phase 116).
