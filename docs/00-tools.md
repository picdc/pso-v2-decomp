# 00 — Outils

_Mis à jour le 2026-10-16._

Inventaire des outils nécessaires, de ceux présents sur la machine et de ceux
qui manquent, avec ce que chacun débloquerait.

## Présents et utilisés

| Outil | Version | Usage dans ce dépôt |
|---|---|---|
| Ghidra (`/opt/ghidra`) | 12.1.2 | Désassemblage et décompilation SH-4, en headless uniquement (`support/analyzeHeadless`). Scripts Java dans `tools/ghidra/` |
| OpenJDK | 21 | Requis par Ghidra (minimum 21) |
| Python | 3.14 + numpy | Scripts d'analyse directe de l'image (`tools/*.py`) : diff de dumps, RTTI/vtables, scans de motifs |
| Dumps RAM | 23 × 16 Mio | Fournis par `../pso-solo-enhancement/dumps/` (Flycast + GDB). **Seule source du code en clair** : voir [01-source-image](01-source-image.md) |
| Notes newserv | submodule de `../pso-solo-enhancement/newserv` | `notes/handler-tables.txt` : adresses DCv2USA des handlers réseau et des opcodes de quête |
| dc-re-ghidra | `../misc/dc-re-ghidra` | Signatures CRC32 des bibliothèques du SDK Katana (Ninja, Shinobi, Sofdec, réseau…) |
| pso-gc | `../misc/pso-gc` | Décompilation GameCube partielle : layouts `TObject`, `TMainTask`, `TPlyInventory`… |
| GNU Binutils SH (`sh-elf-as`, `sh-elf-objdump`, `sh-elf-ld`…) | 2.45.1 (AUR `sh-elf-binutils`, installé le 2026-10-16) | Désassemblage de référence indépendant de Ghidra, assemblage de motifs. Exemple : `sh-elf-objdump -D -b binary -m sh4 -EL --adjust-vma=0x8C000000 --start-address=0x8C01E920 --stop-address=0x8C01E940 build/baserom.bin`. Le dépôt officiel `extra` fournit aussi `sh4-elf-binutils` (binaires `sh4-elf-*`) |
| GDB | système, multiarch (`set architecture sh4` accepté) | Pour se connecter au stub GDB de Flycast et faire de nouveaux dumps |
| Flycast | `../misc/flycast/build/flycast` (compilé) | Non utilisé dans cette session. Nécessaire pour produire de nouveaux dumps ou valider dynamiquement une hypothèse |

## Manquants (par ordre d'utilité)

| Outil | Pourquoi | Bloquant ? |
|---|---|---|
| **Compilateur d'origine** | Une décompilation *matching* (le C produit recompile à l'identique) exige le compilateur exact utilisé par Sonic Team, probablement le Hitachi/Renesas SHC du SDK Katana (cf. [02-memory-map](02-memory-map.md) §Compilateur). Il est propriétaire, n'est pas distribué et n'est pas installable ici | Oui pour du *matching* : hors de portée pour l'instant |
| `sh-elf-gcc` (AUR, GCC 15.2) | Alternative non-matching : recompiler des fonctions décompilées pour les tester fonctionnellement (avec l'émulateur P-code de Ghidra ou Flycast) | Non |
| PyGhidra (`pip install pyghidra` dans un venv) | Scripter Ghidra en Python plutôt qu'en Java. Confort uniquement | Non |

## Dumps supplémentaires utiles

Les 23 dumps existants viennent de sessions axées sur les NPCs, en forêt
(Forest 1) et sur Pioneer 2. Les objets observés dans le heap, et donc les
classes associées à une vtable (cf. [03-classes-rtti](03-classes-rtti.md)),
se limitent à ce qui était vivant à ces moments-là. Il serait très rentable
d'ajouter des dumps pris dans :

- chaque zone (Caves, Mines, Ruins) et chaque boss ;
- l'écran titre, la création de personnage, le menu de quêtes, le lobby, une
  boutique, la banque, le tekker ;
- une partie offline (mode solo hors ligne).

Procédure de dump : `../pso-solo-enhancement/docs/no-weapon-drop-patch-writeup.md`
(section setup Flycast + GDB) et `docs/inventory-ram-dump-procedure.md`. Il faut
dumper **sans** patch newserv (`AutoPatches` vide), sinon le code diffère de la
baserom (sans gravité pour les données, mais à noter).
