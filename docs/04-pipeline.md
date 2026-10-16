# 04 — Pipeline reproductible

_Mis à jour le 2026-10-16._

Tout est régénérable par une seule commande :

```bash
tools/rebuild.sh                 # ~25 min, plus l'export C complet
SKIP_DECOMP=1 tools/rebuild.sh   # sans l'export C
```

| Étape | Script | Entrées | Sorties | Durée |
|---|---|---|---|---|
| 1 | `tools/make_baserom.py` | `pso-ram.bin` | `build/baserom.bin` | 1 s |
| 2 | `tools/find_classes.py` | baserom + 23 dumps | `symbols/classes.csv` | ~1 min |
| 3 | `tools/find_vtables.py` | baserom + `classes.csv` | `symbols/vtables.csv` | ~10 s |
| 4 | Ghidra import + auto-analyse, avec `ImportLabels.java` en pré-script | baserom, `symbols/newserv-labels.txt`, `symbols/solo-enhancement-labels.txt` | `build/ghidra/psov2` | ~15 min |
| 5 | `ApplyVtables.java`, `DreamcastRE.java` (dc-re-ghidra), `ExportFunctions.java` | `vtables.csv`, `sdk-symbols.txt` | `symbols/functions.csv` | ~3 min |
| 6 | `ExportDecomp.java` | projet Ghidra | `build/decomp/8CXXxxxx.c` | long |

Les logs de chaque étape sont dans `build/logs/`.

## Ce qui est versionné et ce qui ne l'est pas

- **Versionné** : les scripts (`tools/`), la base de symboles (`symbols/`)
  et la documentation (`docs/`).
- **Non versionné** (`build/`, gitignored) : la baserom (code propriétaire
  de SEGA), le projet Ghidra et le C exporté. Tout est régénérable.

## Formats de `symbols/`

| Fichier | Format | Origine |
|---|---|---|
| `newserv-labels.txt` | `ADDR NAME function\|label` | généré par `../pso-solo-enhancement/scripts/ghidra/gen-dcv2-labels.py` depuis `newserv/notes/handler-tables.txt` |
| `solo-enhancement-labels.txt` | idem | sessions RE de `pso-solo-enhancement` (inventaire NPC, revive…) |
| `classes.csv` | `class,name_addr,vtable,n_methods,hits,stale_vtables` | `find_classes.py` |
| `vtables.csv` | `vtable,n_methods,class,installers` | `find_vtables.py` |
| `functions.csv` | `address,size,name,source` | `ExportFunctions.java`. `source` vaut `USER_DEFINED` (notes newserv, RE manuel, signatures SDK), `ANALYSIS` (nommé par nos heuristiques) ou `DEFAULT` (anonyme `FUN_…`) |

## Pièges rencontrés

- `-scriptPath` de `analyzeHeadless` prend des chemins **séparés par `;`**
  (pas `:`), et des chemins absolus de préférence. Sinon :
  `Script not found`.
- Les erreurs `Pcode error at 8c18ea88` pendant l'analyse sont bénignes : une
  donnée est désassemblée par erreur.
- `DreamcastRE.java` donne aux fonctions SDK des noms de la forme
  `r11.libshinobi.a._syMalloc` (version.bibliothèque.symbole).
