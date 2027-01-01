# Architecture of PSO Ver.2 DC, for patching the binary in SH-4

The documents linked from this page are in French. French version of this page: [README.md](README.md).

_Phase 138 (`specs/137-arch-1/`). Reading documentation: nothing here changes `symbols/`, `tests/` or
`build/`. Intended audience: an agent that must propose an SH-4 patch of 1ST_READ (loaded at 8C010000) without
reading 20,000 functions._

## Where to start

1. [00-index-modifier.md](00-index-modifier.md): "I want to modify X → I look at Y".
2. [40-patch-sh4.md](40-patch-sh4.md): memory, mwshc and SHC ABI, FPSCR, code shapes, patch methods,
   pitfalls. Then [41-patch-recette.md](41-patch-recette.md): step-by-step patch from a recompilable proof.
3. The document for the target subsystem.

## Documents

| Doc | Topic |
|---|---|
| [10-moteur.md](10-moteur.md) | startup, game modes, frame functions, `TObject` tasks, layers, heap |
| [11-fichiers.md](11-fichiers.md) | gdFs, ADXF, GSL archives, asynchronous reader, PRS, REL, AFS |
| [12-rendu.md](12-rendu.md) | Ninja, camera, scene, lights, textures, FPSCR |
| [13-peripheriques.md](13-peripheriques.md) | controllers, keyboard, sound, VMU |
| [20-reseau.md](20-reseau.md) | network layers, sockets, peer-to-peer UDP, lobby, identifiers |
| [21-reseau-commandes.md](21-reseau-commandes.md) | `TProtocol`, 61 server commands, sending, connection, encryption |
| [22-reseau-sous-commandes.md](22-reseau-sous-commandes.md) | 6x subcommands: 146 handlers, filters, local sending, sync |
| [23-reseau-pile-basse.md](23-reseau-pile-basse.md) | `AT_apiCall`, TCP/IP, PPP, modem, `dl_*` LAN driver, Dricas |
| [30-jeu.md](30-jeu.md) | overview of the game: modes 15 and 16, entities, `TObjAction`, game globals |
| [31-joueurs.md](31-joueurs.md) | `TObjPlayer`, phases, stats, level, remote players |
| [32-ennemis.md](32-ennemis.md) | hierarchy, creation tables, BattleParam, state machines, drops, bosses |
| [33-objets.md](33-objets.md) | ItemData, inventory, bank, ItemPMT, drops, shops, tekker |
| [34-combat.md](34-combat.md) | damage, accuracy, criticals, status effects, techniques, Photon Blast |
| [35-cartes.md](35-cartes.md) | areas, floors, placements, doors, teleporters, collisions |
| [36-quetes.md](36-quetes.md) | quest virtual machine: opcode table, registers, threads, loading |
| [37-menus.md](37-menus.md) | windows, menus, text, HUD, chat, `TAd*` screens |
| [38-pnj-equipiers.md](38-pnj-equipiers.md) | NPC teammates: `TNpcPlayer` AI, following, combat, healing, lines, settings |
| [40-patch-sh4.md](40-patch-sh4.md) | SH-4 patch guide |
| [41-patch-recette.md](41-patch-recette.md) | recipe and complete example (8C03B6B8 `sub6x87_handler`) |

## Levels of certainty

- **proven** (French: *prouvé*): the function has a byte-identical proof (`symbols/proofs.csv`, `tests/mwshc/`).
- **certain analysis** (*analyse certaine*): read in the code or in a table of the image, without doubt.
- **probable** (*probable*), **hypothesis** (*hypothèse*): to check before a patch.

## Check

`python3 tools/arch_check.py` checks each cited address (known to `symbols/` or inside a
function), the name written right after an address, and the cited paths. `--where ADDR…` gives the area, the
enclosing function, the names, the proof and the words of `build/baserom.bin` that point to the address.
End of phase 138: 0 errors across all documents.

## What these documents do not say

- The patched dumps (docs/84) were not used for any name or behavior; newserv and the other decompilation
  of PSO: facts only.
- Each document ends with its unknown areas. The most useful for a patch: actual frame rate (30 or 60
  frames/s), context of the VSync callbacks, value of FPSCR in the main program, atomicity of a detour
  with respect to interrupts, readers of the +0xB120 and +0xB18C callbacks of `TProtocol`.
- Fixes to `symbols/` found in phase 138, made in phase 139 (`docs/242-cloture-lot1.md`):
  vtables 8C26D6EC (`TObjColli`), 8C26D23C (`TObjAction`), 8C26C4FC (`TObjEnemy`) and seven others
  (`symbols/vtable-class-fixes.csv`); `item` column of `symbols/proofs.csv` aligned with the current
  names; fields of `TQuestThread`; named tables (8C31BC48 `online_game_init_table`,
  8C313BE8 `offline_game_init_table`, 8C31BD50 `online_floor_change_init_table`, 8C3235C8
  `quest_opcode_table`, 8C325BC0 `main_menu_root_page`, 8C2FA8F4 `area_enemy_asset_lists`,
  8C322D40 `item_class_create_funcs`); 8C290020 `text_escape_value_table` moved.
- Adversarial review in phase 139 (`docs/242-cloture-lot2.md`): 60 claims sampled, 53 correct,
  6 imprecise, 1 wrong; all fixed.
