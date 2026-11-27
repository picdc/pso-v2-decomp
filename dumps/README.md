# RAM dumps

Six Flycast RAM dumps (16 MiB each, main RAM, base 0x8C000000), copied from
`../pso-solo-enhancement/dumps/`, which still holds the full set of 24 that the tools read
by default (`DUMPS` / `DUMP_DIR`). These six are versioned so a fresh checkout has the most-used
ones (user decision 2026-11-27). The approximate use counts below are the user's figures.

| File | Uses |
|---|---|
| pso-ram-nol-dead-6x4E.bin | ~190 (the most important) |
| inv-T0.bin | ~115 |
| pso-ram-nol-dead-plain.bin | 3 |
| pso-ram-nol-dead-plain-patched-no-anim.bin | 2 |
| inv-T1.bin | 2 |
| inv-T2.bin | 2 |

Caveat: the dumps were taken online on a newserv server with client patches active
(docs/84-newserv-patched-dumps.md). Runtime values in the patched domains (items, exp, NPC,
death/revive, quests, character file) do not reflect the unmodified game, and a value absent
from the dumps proves nothing.
