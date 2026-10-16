# 11 — Vérification du compilateur avec `mwshc`

_2026-10-16. Décision de l'utilisateur : récupérer `mwshc` **pour vérifier seulement**, hors du
dépôt, sans viser de décompilation matching (cf. [10-pal-project](10-pal-project.md))._

## Résultat

**Le cœur du jeu USA est compilé par Metrowerks CodeWarrior for Dreamcast, `mwshc` 2.4
(Engineering Build du 21 mars 2000).** Trois méthodes de `TItemObj` sont recompilées
**à l'octet près**, code et literal pool compris, sans aucun octet masqué :

| Adresse | Fonction | Octets | Résultat |
|---|---|---|---|
| `8C0E7640` | `TItemObj::get_count()` | 16 | MATCH |
| `8C0E76D4` | `TItemObj::remove_count(long)` | 64 | MATCH |
| `8C0E7714` | `TItemObj::add_count(unsigned long)` | 64 | MATCH |

Ces fonctions couvrent des traits discriminants : ordre des sauvegardes (`r14`, puis `r13`,
puis `pr`), appel virtuel via la vtable en `+0x18`, littéraux `0x90` (slot 34) et `0x144`,
branche avec `mov #1/#0` dans le delay slot.

**Contrôle négatif** (`python3 tools/mw_compare.py tests/mwshc/item_count.cpp -O<n>`) :

| Option | Résultat |
|---|---|
| `-O0` | 0/3 |
| `-O1` | 0/3 |
| `-O2` | 3/3 |
| `-O3` | 3/3 |
| `-O4` | 3/3 |

Ces fonctions sont trop petites pour départager `-O2` à `-O4`. Le projet PAL a tranché pour
`-O2` sur d'autres fonctions (non reproduit ici).

> **Mise à jour (phase 3)** : sur la version USA, `-O2` **échoue** sur `TObject::run_tasks` et
> sur l'indexation de `player_array` (contre-épreuve `tests/mwshc/xfail_opt_level.cpp`). Le
> code USA est compilé en **`-O3` ou plus**. Aucune fonction testée ne départage `-O3` de
> `-O4`, et les preuves utilisent `@flags -O4`. Voir [14-proofs](14-proofs.md).

> **Correction (phase 6, [24-matching](24-matching.md))** : le niveau **varie selon l'unité de traduction**. Les handlers 6x (8C02Axxx–8C02Cxxx) sont en `-O2` : le « prédicat matérialisé » (`movt ; tst ; bt`) est le code `-O2` d'une condition rangée dans un `int`, et l'index de `player_array` y est écrit par décalage explicite (`tests/mwshc/player_o2.cpp`, 12 fonctions). `TObject` et `TObjRain` exigent `-O3` ou plus. La conclusion « `-O3` ou plus » ci-dessus ne vaut donc que pour les unités testées alors.


Conséquence : la conclusion de [07-compiler](07-compiler.md) passe de `probable` à `certain`.
L'en-tête de test reproduit aussi des faits établis par les chantiers US1 et US2 : un pointeur
de vtable en `+0x18` placé après les champs de `TObject`, et le mangling Metrowerks
`get_count__8TItemObjFv`. Au passage, `add_count` prend un `unsigned long` et `remove_count`
un `long` : `cmp/ge` est une comparaison signée.

## Provenance des binaires (hors dépôt)

Le Katana SDK est sous accord Sega et la licence Metrowerks interdit la redistribution. Rien
n'est donc versionné ici.

| Fichier | Emplacement local | sha256 |
|---|---|---|
| `mwshc.exe` | `../misc/codewarrior-dc/Command_Line_Tools/` | `23fd6265e00e054e7746c58859f02d841dbcbc73d7310d524e55bab5c5a0c0f3` (identique à celui du projet PAL) |
| `mwldshx.exe` | idem | `01b1e25ba407a60e3ee56e8dcaf5eabb63b3f0d770368b87b074a57cf369cbaa` |
| `mwasmshx.exe` | idem | `af5916e4def0b843ee86575e4ba41b4993e4baf3f34653a0064a978f585118bd` |
| `lmgr326b.dll` | idem | `ad92f23eade61be42076fa3cacca3f4db6843d046593c6a2221c822dacd4dfd0` |
| `license.dat` | idem | `1f210a7f9735d07918c727c73202fd21129e3b814c49be381bb892054d638fbd` |
| `MSLRuntimeDC.LIB` | `../misc/codewarrior-dc/Runtime_DC/` | (non utilisé pour l'instant) |
| `wibo` 1.2.0 x86_64 | `../misc/wibo/wibo` | `13f86a2d618f0dbe67179d349625345eabf9b46450295cb4c904e49f6aff85af` (vérifié contre le digest de la release GitHub) |

Source des fichiers du SDK : dépôt `Kochise/dreamcast-docs`, commit
`58027aeb669a80aa783a6d2cdcd2d161fd50d359`, chemin
`SDK/EXES/INSTALL KATANA SDK/INPUT/R10.1_000518/Utl/Dev/CodeWarrior/Tools/Command_Line_Tools/`
(SDK R10.1, build du 18 mai 2000). wibo : release `decompals/wibo` 1.2.0.

## Outillage versionné

- `tools/mwshc.sh` : lance `mwshc.exe` sous wibo. Les emplacements sont configurables par
  `MWSHC_DIR` et `WIBO`.
- `tools/mw_compare.py` : compile un fichier, puis compare à la baserom chaque fonction
  marquée `// @addr ADDR nom`. Le code de sortie vaut 0 si tout correspond.
- `tests/mwshc/item_count.cpp` : le test ci-dessus. Il reproduit la disposition DC (champs de
  `TObject` puis vptr en `+0x18`, 33 slots factices pour placer `get_count` au slot 34,
  `m_count` en `+0x144`).

```bash
tools/mwshc.sh -version                            # « Version 2.4 (Engineering Build) … Mar 21 2000 »
python3 tools/mw_compare.py tests/mwshc/item_count.cpp
```

Flags (ceux du projet PAL) : `-proc SH4 -endian little -mw_fp hardware -Cpp_exceptions off -O2`,
plus `-lang c++` pour les `.cpp`.

## Pièges rencontrés

- `-c` n'est pas « compiler sans lier » : `mwshc` a des options compatibles Hitachi, et `-c`
  y attend `machinecode|asmcode`. Il suffit de `-o fichier.o source`, car `mwshc` ne lie pas.
- **Un chemin absolu Linux est pris pour une option** : `/home/…` commence par `/`, le préfixe
  d'option des outils Windows. On passe des chemins relatifs depuis le répertoire de travail.
- **Une section `.text` par fonction** : il faut lire chaque fonction dans sa propre section.
  Lire seulement `.text` donnait la première fonction pour toutes, d'où de faux DIFF.
- L'ordre des opérandes compte : `m_count = c ^ &m_count` produit `xor r1,r14`, alors que
  l'original fait `&m_count ^ c` (`xor r14,r1`).

## Pistes ouvertes par cet outil

- Tester des hypothèses de **types** (taille de champ, signé/non signé) en recompilant :
  `cmp/ge` contre `cmp/hs` donne la signature exacte.
- Comparer `MSLRuntimeDC.LIB` au runtime C++ du jeu (`8C18E4A4`…), pour des noms `certain`.
- Le linker `mwldshx.exe` n'a pas été utilisé.
