# RAM dumps

**Not distributed**: the dumps contain the game. Supply your own (docs/01-source-image.md); the list below describes the
set used by this project.

The full set of Flycast RAM dumps (23 × 16 MiB, main RAM, base 0x8C000000) plus
`pso-v2-vt15-context.txt`, copied from the old machine's `../pso-solo-enhancement/dumps/` (user decision 2026-11-27)
so that the scripts work on another machine. Every tool now reads this directory by default
(`tools/rebuild.sh`: `DUMPS`, other tools: first argument).

`pso-ram.bin` is the only dump with clean code (source of `build/baserom.bin`, see
docs/01-source-image.md). Most-used dumps, with the user's approximate use counts:
pso-ram-nol-dead-6x4E.bin (~190), inv-T0.bin (~115), pso-ram-nol-dead-plain.bin (3),
pso-ram-nol-dead-plain-patched-no-anim.bin (2), inv-T1.bin (2), inv-T2.bin (2).

Caveat: 22 of the 23 dumps were taken online on a newserv server with client patches active
(docs/84-newserv-patched-dumps.md). Runtime values in the patched domains (items, exp, NPC,
death/revive, quests, character file) do not reflect the unmodified game, and a value absent
from the dumps proves nothing.
