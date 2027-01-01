# pso-v2-decomp

The rest of the documentation (docs/, specs/, journal) is in French. French version of this README: [README.fr.md](README.fr.md).

An attempt to decompile **Phantasy Star Online Ver.2** for Dreamcast
(USA version, newserv code `2OEF`).

Current goal: a **documented, non-matching** decompilation. Every
function is identified, named and typed as far as possible, and the C produced
by Ghidra is readable. The original compiler (`mwshc` 2.4) is identified and
is used to **check** hypotheses by recompilation ([docs/11](docs/11-mwshc-verification.md)).
A complete *matching* decompilation is not the primary goal (a PAL project works on that,
[docs/10](docs/10-pal-project.md)), but it has progressed function by function since phase 6
([docs/24](docs/24-matching.md)): each function recompiled byte for byte proves its names and types.

This repository builds on the work of `../pso-solo-enhancement` (RAM dumps,
reverse engineering sessions, newserv notes).

## Progress

<!-- progress:begin -->
_Measurement `rebuild` of 2026-12-11 (`tools/progress.py`, from `symbols/coverage-history.csv`)._

| | Functions | % | Code bytes | % |
|---|---:|---:|---:|---:|
| Detected functions (game + SDK) | 20,087 | 100 % | 2,604,358 | 100 % |
| … named | 20,062 | 99.9 % | 2,600,750 | 99.9 % |
| … of which semantic name (known role) | 20,023 | 99.7 % |  |  |
| … with signature (prototype) | 19,498 | 97.1 % |  |  |
| Game functions (excluding SDK and runtime) | 13,928 | 100 % | 1,815,634 | 100 % |
| … recompiled byte for byte with `mwshc` | 13,886 | 99.7 % | 1,794,488 | 98.8 % |
| Complete translation units | 1,174 |  |  |  |

"Named" counts every name other than `FUN_` (structural names included). Recompiled bytes are given against the bytes of the game functions, since the Katana SDK is a library compiled separately (Hitachi SHC).
<!-- progress:end -->

## Status (end of phase 66, 2026-10-30)

| | |
|---|---|
| Reference image | RAM dump `pso-ram.bin` (`8C000000–8C5DDC20`). The code is identical to the image decoded from the disc ([15](docs/15-disc-image.md)); the 22 other dumps carry newserv client patches, so their runtime state is not a reference ([84](docs/84-newserv-patched-dumps.md), [85](docs/85-dumps-audit.md)) |
| Compiler | **Metrowerks CodeWarrior for Dreamcast `mwshc` 2.4** (`certain`); optimization level depends on the unit: `-O2` (6x handlers) to `-O3`/`-O4` (`TObject`) |
| Functions | 20,009 detected, 19,975 named (**99.8 %**, 99.8 % of bytes), of which 19,936 with a semantic name; 30 `FUN_` left, at a dead end ([133](docs/133-residue-3.md)); third-party islands named by instruction-by-instruction matching ([63](docs/63-islands-integration.md)) then by reading, with the SDK documentation ([67](docs/67-islands-reading.md)); load and release tables read ([74](docs/74-game-residue.md)); AI states of enemies and bosses ([79](docs/79-enemy-states.md), [94](docs/94-states-roles.md)); SDK area also matched against the R11b and 2.00J libraries, then instruction by instruction and by reading ([81](docs/81-sdk-residue-2.md)); MAINANA loader treated as data ([88](docs/88-residue-2.md)) |
| C++ classes | 1,147 vtables (1,138 named, of which 244 by analysis [46](docs/46-class-names.md), [55](docs/55-classes-slots.md), [65](docs/65-classes-slots-2.md), [71](docs/71-classes-slots-3.md), [75](docs/75-open-points.md), [82](docs/82-classes-slots-4.md), [95](docs/95-classes-slots-5.md)), 1,110 class layouts (`TObject` = 0x20) and 28 classes outside `TObject` ([86](docs/86-non-tobject-classes.md)), 6,679 named fields ([92](docs/92-field-roles-9.md), [96](docs/96-field-roles-10.md), [100](docs/100-field-roles-11.md), [104](docs/104-field-roles-12.md), [108](docs/108-field-roles-13.md), [115](docs/115-field-roles-14.md), [121](docs/121-field-roles-15.md)) ([76](docs/76-field-roles-7.md), [83](docs/83-field-roles-8.md)) |
| Types and data | 224 network structures, 19,354 signatures (96.7 %, [72](docs/72-signatures-3.md), types refined [77](docs/77-type-precision.md), [90](docs/90-signatures-4.md), [99](docs/99-signatures-5.md), [103](docs/103-signatures-6.md), [107](docs/107-signatures-7.md), [119](docs/119-signatures-8.md), [125](docs/125-signatures-9.md), [129](docs/129-signatures-10.md), [137](docs/137-signatures-11.md), [141](docs/141-signatures-12.md), [143](docs/143-signatures-13.md)) (of which 14 declared variadic [60](docs/60-varargs.md)); calling convention that preserves FPSCR applied to 19,676 functions and 3,524 indirect calls ([62](docs/62-fpscr-render.md), [69](docs/69-proof-feedback-3.md)) (taken from byte-exact proofs [43](docs/43-proof-feedback.md), from the Katana SDK headers [48](docs/48-typed-pointers-2.md) or from SH-4 data-flow analysis [30](docs/30-signatures.md)), 5,693 typed pointer parameters, 50 SDK structures, 5,899 globals (of which 1,214 from the SDK, taken from relocations, [111](docs/111-globals-3.md); game and SDK statics, [113](docs/113-globals-4.md), [117](docs/117-globals-5.md), [123](docs/123-globals-6.md), [127](docs/127-globals-7.md), [131](docs/131-globals-8.md), [135](docs/135-globals-9.md), [139](docs/139-globals-10.md), [145](docs/145-globals-11.md), [146](docs/146-globals-12.md), [148](docs/148-globals-rename.md), [150](docs/150-globals-13.md), [152](docs/152-globals-14.md), [154](docs/154-globals-15.md), [156](docs/156-globals-16.md); 98.3 % of `DAT_` accesses covered; parameter files, 3D models per class, current game, lobby, combat rules), 77 typed data tables |
| Identical recompilation | **13,886 functions**, **1,174 complete translation units**, 98.84 % of the game's bytes; third-party SHC islands counted separately: 1,157 functions out of 1,188 (92.50 % of their bytes; 53 proven by the Hitachi, Katana SDK and NETSDK104 libraries, [233](docs/233-near-10.md), of which 31 proven by the Katana SDK libraries, [226](docs/226-near-3.md)); `sdk_text`: 4,756 functions out of 4,924 byte-identical to the kit libraries, R10.1, R11b and NETSDK104 (96.76 % of bytes; anchoring of short functions, leading static code, link order, [227](docs/227-near-4.md), [228](docs/228-near-5.md), [230](docs/230-near-7.md), [231](docs/231-near-8.md), [232](docs/232-near-9.md), [233](docs/233-near-10.md), [234](docs/234-near-11.md)); separate indicator `sdk_equiv`: 12 other `sdk_text` functions identical to their member except for calls and literals checked by name or by section base (0.24 % of bytes, never added to `sdk_matched`, [236 batch 3](docs/236-near-13-lot3.md), [237 batch 3](docs/237-near-14-lot3.md), [238 batch 4](docs/238-artifices-1-lot4.md)); separate indicator `sdk_src`: 137 `sdk_text` functions proven by C source compiled with SHC (1.67 % of bytes, [239](docs/239-sdksrc-1.md), [240](docs/240-sdksrc-2.md), [241](docs/241-sdksrc-3.md)), 14 counter-checks; three Metrowerks compilers and Hitachi SHC chosen per file ([50](docs/50-toolchain-search.md), [64](docs/64-units-7.md), [70](docs/70-units-8.md), [73](docs/73-units-9.md), [78](docs/78-units-10.md), [80](docs/80-units-11.md), [87](docs/87-units-12.md), [91](docs/91-units-13.md), [93](docs/93-units-14.md), [97](docs/97-units-15a.md), [98](docs/98-units-15b.md), [101](docs/101-units-16a.md), [102](docs/102-units-16b.md), [105](docs/105-units-17a.md), [106](docs/106-units-17b.md), [109](docs/109-units-18.md), [112](docs/112-units-19.md), [114](docs/114-units-20.md), [116](docs/116-units-21.md), [118](docs/118-units-22.md), [120](docs/120-units-23.md), [122](docs/122-units-24.md), [124](docs/124-units-25.md), [126](docs/126-units-26.md), [128](docs/128-units-27.md), [130](docs/130-units-28.md), [132](docs/132-units-29.md), [134](docs/134-units-30.md), [136](docs/136-units-31.md), [138](docs/138-units-32.md), [140](docs/140-units-33.md), [142](docs/142-units-34.md), [144](docs/144-units-35.md), [147](docs/147-units-37.md), [149](docs/149-units-39.md), [151](docs/151-units-41.md), [153](docs/153-units-43.md), [155](docs/155-units-45.md), [157](docs/157-units-47.md), [158](docs/158-units-49.md), [159](docs/159-units-51.md), [160](docs/160-units-53.md), [161](docs/161-units-55.md), [162](docs/162-units-56.md), [163](docs/163-units-57.md), [164](docs/164-units-58.md), [165](docs/165-units-59.md), [166](docs/166-units-60.md), [167](docs/167-units-61.md), [168](docs/168-units-62.md), [169](docs/169-units-63.md), [170](docs/170-units-64.md), [171](docs/171-units-65.md), [172](docs/172-units-66.md), [173](docs/173-units-67.md), [174](docs/174-units-68.md), [175](docs/175-units-69.md), [176](docs/176-units-70.md), [177](docs/177-units-71.md), [178](docs/178-units-72.md), [179](docs/179-units-73.md), [180](docs/180-units-74.md), [181](docs/181-units-75.md), [182](docs/182-units-76.md), [183](docs/183-units-77.md), [184](docs/184-units-78.md), [185](docs/185-units-79.md), [186](docs/186-units-80.md), [187](docs/187-units-81.md), [188](docs/188-units-82.md), [189](docs/189-units-83.md), [190](docs/190-units-84.md), [191](docs/191-units-85.md), [192](docs/192-units-86.md), [193](docs/193-units-87.md), [194](docs/194-units-88.md), [195](docs/195-units-89.md), [196](docs/196-units-90.md), [197](docs/197-units-91.md), [198](docs/198-units-92.md), [199](docs/199-units-93.md), [200](docs/200-units-94.md), [201](docs/201-units-95.md), [202](docs/202-units-96.md), [203](docs/203-units-97.md), [204](docs/204-units-98.md), [205](docs/205-veille-decomp-dreamcast.md), [206](docs/206-units-99.md), [207](docs/207-units-100.md)); proofs ↔ symbols check at every rebuild, 0 contradictions ([89](docs/89-proof-consistency.md)); compiler patterns: [45](docs/45-codegen-patterns.md) (≈ 120 patterns) |
| Sources | `build/src/`: 934 reconstructed translation units; 95.4 % of functions classified (class, topic, unit, SDK) |
| Coverage history | `symbols/coverage-history.csv` |

The specification and plan of each phase are in `specs/` (speckit). The project's
principles are in `.specify/memory/constitution.md`.

## Quick start

```bash
tools/rebuild.sh               # rebuilds baserom, symbols, Ghidra project and C export
less build/src/INDEX.md        # browsable source tree (classes, modules, SDK)
```

Requirements: Ghidra ≥ 12 in `/opt/ghidra`, Java 21, Python 3 + numpy, SH binutils
(`sh-elf-*`), the dumps in `dumps/` (see below), dc-re-ghidra in
`tools/external/dc-re-ghidra`, and `gcc -m32` for `check_types.py`. Optionally, to check by
recompilation: `mwshc` and wibo in `tools/external/` (ignored by git; provenance in `docs/journal.md` at 2026-11-27 and in [11](docs/11-mwshc-verification.md)).

## Files to provide

The published repository contains no game, no memory dump, no compiler, no SDK and no Ghidra output. Without them, the
documents and symbols can be read, but the tools stop and name what is missing.

It does not contain `tests/mwshc/` either: the game sources recompiled byte for byte, which serve as proofs. They are not
distributed, so the documents and tables that cite them point to missing files. Without them, `rebuild.sh` keeps the versioned
tables derived from them (`symbols/proofs.csv`, `proof-signatures.csv`, `translation-units.csv`…); the proofs, the coverage and
`relink.sh` cannot be redone. The figures in this README were measured with them.

| Path | Contents | Needed for |
|---|---|---|
| `dumps/pso-ram.bin` | dump of main memory (16 MiB), offline game, unpatched code ([01](docs/01-source-image.md)) | `make_baserom.py`, so almost everything |
| `dumps/*.bin` | other 16 MiB dumps ([85](docs/85-dumps-audit.md)) | `rebuild.sh`: classes, written areas, `check_globals.py` |
| track 2 of the CDI, via `--iso` (or `ISO=`) | "Enhancement Pack" disc ([15](docs/15-disc-image.md)) | `decode_disc_image.py`, then `relink.sh` |
| `tools/external/dc-re-ghidra`, Ghidra 12.1.2 | SDK signatures, decompiler ([00](docs/00-tools.md)) | `rebuild.sh` |
| `tools/external/pso-gc`, `tools/external/pso-solo-enhancement/newserv` | separate clones of pso-gc and newserv: facts only | `rebuild.sh` |
| `tools/external/wibo`, `codewarrior-dc`, `dc-gcc-cw`, `shc`, `katana-sdk-*`, `netsdk104` | period compilers and libraries ([11](docs/11-mwshc-verification.md), [50](docs/50-toolchain-search.md)) | proofs (`run_proofs.sh`), `relink.sh`: only with `tests/mwshc/` |

`rebuild.sh` redoes all of `build/`: `build/decomp/` and `build/src/`, cited in the documents, come from there.

## Documentation

**Project review**: [docs/243-bilan-projet.md](docs/243-bilan-projet.md). **To patch the binary in SH-4**: start with [docs/arch/](docs/arch/README.en.md) (architecture of the engine, network and game, "modify X → look at Y" index, SH-4 patch guide; phase 138).

Reading order:

1. [00-tools](docs/00-tools.md) — tools present, missing, and what they unlock
2. [01-source-image](docs/01-source-image.md) — where the binary comes from, and why this dump
3. [02-memory-map](docs/02-memory-map.md) — memory map of the image
4. [03-classes-rtti](docs/03-classes-rtti.md) — C++ classes, vtables, method naming
5. [04-pipeline](docs/04-pipeline.md) — reproducible pipeline and file formats
6. [05-class-hierarchy](docs/05-class-hierarchy.md) — origin of class names, inheritance tree
7. [06-semantic-names](docs/06-semantic-names.md) — method names taken from pso-gc
8. [07-compiler](docs/07-compiler.md) — compiler identification
9. [08-types](docs/08-types.md) — structures and signatures
10. [09-codewarrior-search](docs/09-codewarrior-search.md) — where to find CodeWarrior for Dreamcast
11. [10-pal-project](docs/10-pal-project.md) — the existing PAL decompilation project
12. [11-mwshc-verification](docs/11-mwshc-verification.md) — checking the compiler by recompilation
13. [12-function-names](docs/12-function-names.md) — names of non-virtual functions (creation tables…)
14. [13-globals](docs/13-globals.md) — typed global variables
15. [14-proofs](docs/14-proofs.md) — proof suite by recompilation
16. [15-disc-image](docs/15-disc-image.md) — decoding the executable from the disc
17. [16-sdk-libraries](docs/16-sdk-libraries.md) — exact naming of the Katana SDK
18. [17-class-layouts](docs/17-class-layouts.md) — class layouts, TObject header
19. [18-source-tree](docs/18-source-tree.md) — browsable source tree
20. [19-open-points](docs/19-open-points.md) — open points settled, function bounds
21. [20-field-names](docs/20-field-names.md) — class field names
22. [21-data-tables](docs/21-data-tables.md) — typed data tables
23. [22-translation-units](docs/22-translation-units.md) — reconstructed translation units
24. [23-name-propagation](docs/23-name-propagation.md) — controlled name propagation
25. [24-matching](docs/24-matching.md) — identical recompilation at large scale
26. [25-analysis-names](docs/25-analysis-names.md) — functions named by reading the code
27. [26-field-roles](docs/26-field-roles.md) — field roles
28. [27-globals](docs/27-globals.md) — game globals and parameter files
29. [28-units](docs/28-units.md) — translation units recompiled in full
30. [29-analysis-names-2](docs/29-analysis-names-2.md) — names by reading, two readers
31. [30-signatures](docs/30-signatures.md) — prototypes inferred by data-flow analysis
32. [31-units-2](docs/31-units-2.md) — recompiled units (continued), blocking on the order of `this`
33. [32-analysis-names-3](docs/32-analysis-names-3.md) — names by reading, readers C and D
34. [33-field-roles-2](docs/33-field-roles-2.md) — field roles (continued)
35. [34-typed-pointers](docs/34-typed-pointers.md) — typed pointers in prototypes
36. [35-globals-2](docs/35-globals-2.md) — globals (continued)
37. [36-units-3](docs/36-units-3.md) — recompiled units (third batch)
38. [37-analysis-names-4](docs/37-analysis-names-4.md) — names by reading, readers E and F
39. [38-field-roles-3](docs/38-field-roles-3.md) — field roles (third batch)
40. [39-sdk-residue](docs/39-sdk-residue.md) — SDK residue named by analysis
41. [40-units-4](docs/40-units-4.md) — recompiled units (fourth batch)
42. [41-analysis-names-5](docs/41-analysis-names-5.md) — names by reading, readers G and H
43. [42-slot-names](docs/42-slot-names.md) — roles of virtual slots
44. [43-proof-feedback](docs/43-proof-feedback.md) — feeding proofs back into the symbols
45. [44-field-roles-4](docs/44-field-roles-4.md) — field roles (fourth batch)
46. [46-class-names](docs/46-class-names.md) — anonymous classes named
47. [47-analysis-names-6](docs/47-analysis-names-6.md) — names by reading, readers I and J
48. [48-typed-pointers-2](docs/48-typed-pointers-2.md) — typed pointers, SDK structures and prototypes
49. [49-slots-units](docs/49-slots-units.md) — remaining slots and units (phase 11)
50. [50-toolchain-search](docs/50-toolchain-search.md) — search for the compilers and the SDK
51. [52-units-5](docs/52-units-5.md) — units by compiler (phase 12)
52. [53-analysis-names-7](docs/53-analysis-names-7.md) — names by reading, readers K and L
53. [54-field-roles-5](docs/54-field-roles-5.md) — field roles (fifth batch)
54. [55-classes-slots](docs/55-classes-slots.md) — remaining classes and slots
55. [56-proof-feedback-2](docs/56-proof-feedback-2.md) — feeding proofs back, recent SDK
56. [57-units-6](docs/57-units-6.md) — units (phase 13)
57. [58-analysis-names-8](docs/58-analysis-names-8.md) — names by reading, readers M and N (pool exhausted)
58. [59-bounds-units-names](docs/59-bounds-units-names.md) — starts from data pointers, proven units, gaps named
59. [60-varargs](docs/60-varargs.md) — variadic functions in Ghidra
60. [61-kochise-docs](docs/61-kochise-docs.md) — SDK documentation (Kochise repository), third-party islands
61. [62-fpscr-render](docs/62-fpscr-render.md) — FPSCR calling convention, Ghidra rendering
62. [63-islands-integration](docs/63-islands-integration.md) — third-party islands and SDK area integrated
63. [64-units-7](docs/64-units-7.md) — units (phase 14)
64. [65-classes-slots-2](docs/65-classes-slots-2.md) — slots and classes (phase 14)
65. [66-flycast-setup](docs/66-flycast-setup.md) — installing Flycast with GDB, transferring the configuration, VMU Pro, test character
66. [67-islands-reading](docs/67-islands-reading.md) — third-party islands named by reading (PPP/TCP, Dricas/SSL, kana-kanji)
67. [68-field-roles-6](docs/68-field-roles-6.md) — field roles (sixth batch)
68. [69-proof-feedback-3](docs/69-proof-feedback-3.md) — feeding proofs back, FPSCR of indirect calls, `(this, ...)`
69. [70-units-8](docs/70-units-8.md) — units (phase 15)
70. [71-classes-slots-3](docs/71-classes-slots-3.md) — last slots and classes (phase 15)
71. [72-signatures-3](docs/72-signatures-3.md) — signatures (third batch), rules calibrated on the proofs
72. [73-units-9](docs/73-units-9.md) — units (phase 16)
73. [74-game-residue](docs/74-game-residue.md) — remaining game functions, in-depth reading
74. [75-open-points](docs/75-open-points.md) — open points from phase 15, `(this, ...)`, FPSCR, role classes
75. [76-field-roles-7](docs/76-field-roles-7.md) — field roles (seventh batch)
76. [77-type-precision](docs/77-type-precision.md) — precision of signature types
77. [78-units-10](docs/78-units-10.md) — units (phase 17)
78. [79-enemy-states](docs/79-enemy-states.md) — AI states of enemies and bosses, names promoted
79. [80-units-11](docs/80-units-11.md) — units (phase 18), debug editors
80. [81-sdk-residue-2](docs/81-sdk-residue-2.md) — remainder of the SDK area, matching and reading
81. [82-classes-slots-4](docs/82-classes-slots-4.md) — role classes, `this` of classes outside `TObject`
82. [83-field-roles-8](docs/83-field-roles-8.md) — field roles (eighth batch)
83. [84-newserv-patched-dumps](docs/84-newserv-patched-dumps.md) — dumps taken under newserv with patches: scope and limits
84. [85-dumps-audit](docs/85-dumps-audit.md) — audit of facts taken from the dumps (clean, patched, independent)
85. [86-non-tobject-classes](docs/86-non-tobject-classes.md) — classes outside `TObject`: layouts and typed `this`
86. [87-units-12](docs/87-units-12.md) — units (phase 19), editors and `__sinit`
87. [88-residue-2](docs/88-residue-2.md) — remainders: MAINANA loader, runtime, `__sinit`
88. [89-proof-consistency](docs/89-proof-consistency.md) — proofs ↔ symbols consistency (tool-based check)
89. [90-signatures-4](docs/90-signatures-4.md) — signatures (fourth batch), slot families
90. [91-units-13](docs/91-units-13.md) — units (phase 20)
91. [92-field-roles-9](docs/92-field-roles-9.md) — field roles (ninth batch), game classes
92. [93-units-14](docs/93-units-14.md) — units (phase 21), `TAdVmuSaveCheck`, multiple inheritance
93. [94-states-roles](docs/94-states-roles.md) — enemy states, remaining roles, modem
94. [95-classes-slots-5](docs/95-classes-slots-5.md) — role vtables (phase 21)
95. [96-field-roles-10](docs/96-field-roles-10.md) — field roles (tenth batch)
96. [97-units-15a](docs/97-units-15a.md) — units (phase 22), first half of the game
97. [98-units-15b](docs/98-units-15b.md) — units (phase 22), second half of the game
98. [99-signatures-5](docs/99-signatures-5.md) — signatures (fifth batch)
99. [100-field-roles-11](docs/100-field-roles-11.md) — fields, `handler-flow` seed, helper methods
100. [101-units-16a](docs/101-units-16a.md) — units (phase 23), first half of the game
101. [102-units-16b](docs/102-units-16b.md) — units (phase 23), second half of the game
102. [103-signatures-6](docs/103-signatures-6.md) — signatures (sixth batch), `switch` tables
103. [104-field-roles-12](docs/104-field-roles-12.md) — field roles (twelfth batch)
104. [105-units-17a](docs/105-units-17a.md) — units (phase 24), first half of the game
105. [106-units-17b](docs/106-units-17b.md) — units (phase 24), second half of the game
106. [107-signatures-7](docs/107-signatures-7.md) — signatures (seventh batch), virtual calls
107. [108-field-roles-13](docs/108-field-roles-13.md) — field roles (thirteenth batch), fields shared between states
108. [109-units-18](docs/109-units-18.md) — units (phase 25), interrupted work finished by the main agent
109. [111-globals-3](docs/111-globals-3.md) — globals (third batch), SDK relocations, writers and readers
110. [112-units-19](docs/112-units-19.md) — units (phase 26)
111. [113-globals-4](docs/113-globals-4.md) — game globals (fourth batch), 55 % of accesses covered
112. [114-units-20](docs/114-units-20.md) — units (phase 27), local names of globals aligned
113. [115-field-roles-14](docs/115-field-roles-14.md) — field roles (fourteenth batch)
114. [116-units-21](docs/116-units-21.md) — units (phase 28)
115. [117-globals-5](docs/117-globals-5.md) — globals (fifth batch), SDK statics, proof headers aligned
116. [118-units-22](docs/118-units-22.md) — units (phase 29)
117. [119-signatures-8](docs/119-signatures-8.md) — signatures (eighth batch), mangled names, stubs, return values
118. [120-units-23](docs/120-units-23.md) — units (phase 30), bounded attempt on the constructor-register dead end
119. [121-field-roles-15](docs/121-field-roles-15.md) — field roles (fifteenth batch), menu quads, pool exhausted
120. [122-units-24](docs/122-units-24.md) — units (phase 31), units never attempted
121. [123-globals-6](docs/123-globals-6.md) — globals (sixth batch), method pointer tables, Kamui, modem
122. [124-units-25](docs/124-units-25.md) — units (phase 32), techniques
123. [125-signatures-9](docs/125-signatures-9.md) — signatures (ninth batch), freshness of fr0
124. [126-units-26](docs/126-units-26.md) — units (phase 33), `TTecLuker`, `TTecCtrl`
125. [127-globals-7](docs/127-globals-7.md) — globals (seventh batch), library statics, proof names
126. [128-units-27](docs/128-units-27.md) — units (phase 34)
127. [129-signatures-10](docs/129-signatures-10.md) — signatures (tenth batch), unread arguments
128. [130-units-28](docs/130-units-28.md) — units (phase 35), LZSS, diagnosis of the `TOMineIcon` constructors
129. [131-globals-8](docs/131-globals-8.md) — globals (eighth batch), data tables excluded
130. [132-units-29](docs/132-units-29.md) — units (phase 36)
131. [133-residue-3](docs/133-residue-3.md) — naming residue (third batch), 91 of the 121 `FUN_`
132. [134-units-30](docs/134-units-30.md) — units (phase 37), base of the `TItemWpnOn*` weapons
133. [135-globals-9](docs/135-globals-9.md) — globals (ninth batch), string literals, 90 % of accesses
134. [136-units-31](docs/136-units-31.md) — units (phase 38)
135. [137-signatures-11](docs/137-signatures-11.md) — signatures (eleventh batch), large frames and `braf`
136. [138-units-32](docs/138-units-32.md) — units (phase 39)
137. [139-globals-10](docs/139-globals-10.md) — globals (tenth batch), 92.7 % of accesses
138. [140-units-33](docs/140-units-33.md) — units (phase 40), end of `TQuestListOnline`
139. [141-signatures-12](docs/141-signatures-12.md) — signatures (twelfth batch), structures by value
140. [142-units-34](docs/142-units-34.md) — units (phase 41), `TGStream`, title screen demos
141. [143-signatures-13](docs/143-signatures-13.md) — signatures (thirteenth batch), 8-byte structures by value
142. [144-units-35](docs/144-units-35.md) — units (phase 42), front-end menus, main loop
143. [145-globals-11](docs/145-globals-11.md) — globals (eleventh batch), 94 % of accesses
144. [146-globals-12](docs/146-globals-12.md) — globals (twelfth batch), 96.5 % of accesses, 280 position names to rename
145. [147-units-37](docs/147-units-37.md) — units (phase 44, Sonnet trial)
146. [148-globals-rename](docs/148-globals-rename.md) — renaming of 152 position globals by role
147. [149-units-39](docs/149-units-39.md) — units (phase 46), partial units and gaps
148. [150-globals-13](docs/150-globals-13.md) — globals (thirteenth batch), floats retyped, 97 % of accesses
149. [151-units-41](docs/151-units-41.md) — units (phase 48), collisions, controllers
150. [152-globals-14](docs/152-globals-14.md) — globals (fourteenth batch), 97.5 % of accesses
151. [153-units-43](docs/153-units-43.md) — units (phase 50), input and shop windows, constructors included
152. [154-globals-15](docs/154-globals-15.md) — globals (fifteenth batch), names from proven sources, 98 % of accesses
153. [155-units-45](docs/155-units-45.md) — units (phase 52), start menu, VM reader, test screen
154. [156-globals-16](docs/156-globals-16.md) — globals (sixteenth batch), 98.3 % of accesses
155. [157-units-47](docs/157-units-47.md) — units (phase 54), no unit left that was never attempted
156. [158-units-49](docs/158-units-49.md) — partial units (phase 55), equipment and technique windows
157. [159-units-51](docs/159-units-51.md) — partial units (phase 56), end credits, census of never-attempted functions
158. [160-units-53](docs/160-units-53.md) — partial units (phase 57), symbol chat
159. [161-units-55](docs/161-units-55.md) — partial units (phase 58), simple mail, mag, Slicer
160. [162-units-56](docs/162-units-56.md) — partial units (phase 59), mag, cave ceiling, boss 2 mine
161. [163-units-57](docs/163-units-57.md) — partial units (phase 60), symbol chat, Bm3Fly, Volopt
162. [164-units-58](docs/164-units-58.md) — partial units (phase 61), Volopt, techniques, welcome screens
163. [165-units-59](docs/165-units-59.md) — partial units (phase 62), footprints, action palette, demo camera, butterfly
164. [166-units-60](docs/166-units-60.md) — partial units (phase 63), technique effects, container, camera
165. [167-units-61](docs/167-units-61.md) — partial units (phase 64), quest board, DarkGun, boss 4 bird
166. [168-units-62](docs/168-units-62.md) — partial units (phase 65), rope, shops, census of 127 partial units
167. [169-units-63](docs/169-units-63.md) — partial units (phase 66), traps, VS2 walls, enemies, model accessors
168. [170-units-64](docs/170-units-64.md) — partial units (phase 67), four subagents in parallel, R3 plug-in on old dead ends ([batch 1](docs/170-units-64-lot1.md), [batch 2](docs/170-units-64-lot2.md), [batch 3](docs/170-units-64-lot3.md), [batch 4](docs/170-units-64-lot4.md))
169. [171-units-65](docs/171-units-65.md) — units without a unit file (phase 68), six subagents in parallel, 498 functions, measured usage ([batch 1](docs/171-units-65-lot1.md), [batch 2](docs/171-units-65-lot2.md), [batch 3](docs/171-units-65-lot3.md), [batch 4](docs/171-units-65-lot4.md), [batch 5](docs/171-units-65-lot5.md), [batch 6](docs/171-units-65-lot6.md))
170. [172-units-66](docs/172-units-66.md) — units without a unit file (phase 69), 711 functions, `tools/permute.py` in the batches ([batch 1](docs/172-units-66-lot1.md), [batch 2](docs/172-units-66-lot2.md), [batch 3](docs/172-units-66-lot3.md), [batch 4](docs/172-units-66-lot4.md), [batch 5](docs/172-units-66-lot5.md), [batch 6](docs/172-units-66-lot6.md))
171. [173-units-67](docs/173-units-67.md) — units without a unit file (phase 70), 464 functions, larger units, resumed after a usage limit ([batch 1](docs/173-units-67-lot1.md), [batch 2](docs/173-units-67-lot2.md), [batch 3](docs/173-units-67-lot3.md), [batch 4](docs/173-units-67-lot4.md), [batch 5](docs/173-units-67-lot5.md), [batch 6](docs/173-units-67-lot6.md))
172. [174-units-68](docs/174-units-68.md) — mixed batches (phase 71): resumptions from phase 70 and new units, 215 functions, 4 units ([batch 1](docs/174-units-68-lot1.md), [batch 2](docs/174-units-68-lot2.md), [batch 3](docs/174-units-68-lot3.md), [batch 4](docs/174-units-68-lot4.md), [batch 5](docs/174-units-68-lot5.md), [batch 6](docs/174-units-68-lot6.md))
173. [175-units-69](docs/175-units-69.md) — three batches instead of six (phase 72): six new units, 233 functions, half the usage ([batch 1](docs/175-units-69-lot1.md), [batch 2](docs/175-units-69-lot2.md), [batch 3](docs/175-units-69-lot3.md))
174. [176-units-70](docs/176-units-70.md) — four batches (phase 73): 171 functions, `TRaderMapCore` and `TParticleAttract` complete ([batch 1](docs/176-units-70-lot1.md), [batch 2](docs/176-units-70-lot2.md), [batch 3](docs/176-units-70-lot3.md), [batch 4](docs/176-units-70-lot4.md))
175. [177-units-71](docs/177-units-71.md) — four batches (phase 74): eight new units, 215 functions, 7.5 k tokens per function ([batch 1](docs/177-units-71-lot1.md), [batch 2](docs/177-units-71-lot2.md), [batch 3](docs/177-units-71-lot3.md), [batch 4](docs/177-units-71-lot4.md))
176. [178-units-72](docs/178-units-72.md) — finishing the units of phase 74 (phase 75): 138 functions, four units one or two functions from the end ([batch 1](docs/178-units-72-lot1.md), [batch 2](docs/178-units-72-lot2.md), [batch 3](docs/178-units-72-lot3.md), [batch 4](docs/178-units-72-lot4.md))
177. [179-units-73](docs/179-units-73.md) — two new units per batch (phase 76): 335 functions, 68.48 % of bytes ([batch 1](docs/179-units-73-lot1.md), [batch 2](docs/179-units-73-lot2.md), [batch 3](docs/179-units-73-lot3.md), [batch 4](docs/179-units-73-lot4.md))
178. [180-units-74](docs/180-units-74.md) — large units without their own file (phase 77): 384 functions, 71.41 % of bytes ([batch 1](docs/180-units-74-lot1.md), [batch 2](docs/180-units-74-lot2.md), [batch 3](docs/180-units-74-lot3.md), [batch 4](docs/180-units-74-lot4.md))
179. [181-units-75](docs/181-units-75.md) — large units, small functions first (phase 78): 548 functions, 73.91 % of bytes ([batch 1](docs/181-units-75-lot1.md), [batch 2](docs/181-units-75-lot2.md), [batch 3](docs/181-units-75-lot3.md), [batch 4](docs/181-units-75-lot4.md))
180. [182-units-76](docs/182-units-76.md) — five batches (phase 79): 239 functions, 76.13 % of bytes ([batch 1](docs/182-units-76-lot1.md), [batch 2](docs/182-units-76-lot2.md), [batch 3](docs/182-units-76-lot3.md), [batch 4](docs/182-units-76-lot4.md), [batch 5](docs/182-units-76-lot5.md))
181. [183-units-77](docs/183-units-77.md) — small functions of open units (phase 80): 239 functions, three complete units, 78.21 % of bytes ([batch 1](docs/183-units-77-lot1.md), [batch 2](docs/183-units-77-lot2.md), [batch 3](docs/183-units-77-lot3.md), [batch 4](docs/183-units-77-lot4.md), [batch 5](docs/183-units-77-lot5.md))
182. [184-units-78](docs/184-units-78.md) — finishing open units (phase 81): 108 functions, four complete units, 79.72 % of bytes ([batch 1](docs/184-units-78-lot1.md), [batch 2](docs/184-units-78-lot2.md), [batch 3](docs/184-units-78-lot3.md), [batch 4](docs/184-units-78-lot4.md), [batch 5](docs/184-units-78-lot5.md))
183. [185-units-79](docs/185-units-79.md) — Hitachi SHC and large mwshc functions (phase 82): 76 functions of which 32 SHC, 81.20 % of bytes ([batch 1](docs/185-units-79-lot1.md), [batch 2](docs/185-units-79-lot2.md), [batch 3](docs/185-units-79-lot3.md), [batch 4](docs/185-units-79-lot4.md), [batch 5](docs/185-units-79-lot5.md))
184. [186-units-80](docs/186-units-80.md) — SHC islands (phase 83): 238 SHC functions, 10.7 % of island bytes ([batch 1](docs/186-units-80-lot1.md), [batch 2](docs/186-units-80-lot2.md), [batch 3](docs/186-units-80-lot3.md), [batch 4](docs/186-units-80-lot4.md))
185. [187-units-81](docs/187-units-81.md) — two SHC batches, two mwshc batches (phase 84): 75 functions, 81.81 % of the game, 14.80 % of SHC islands ([batch 1](docs/187-units-81-lot1.md), [batch 2](docs/187-units-81-lot2.md), [batch 3](docs/187-units-81-lot3.md), [batch 4](docs/187-units-81-lot4.md))
186. [188-units-82](docs/188-units-82.md) — two SHC batches, two mwshc batches (phase 85): 109 functions, 83.07 % of the game, 19.50 % of SHC islands ([batch 1](docs/188-units-82-lot1.md), [batch 2](docs/188-units-82-lot2.md), [batch 3](docs/188-units-82-lot3.md), [batch 4](docs/188-units-82-lot4.md))
187. [189-units-83](docs/189-units-83.md) — two SHC batches, two mwshc batches (phase 86): 64 functions, 83.78 % of the game, 22.73 % of SHC islands ([batch 1](docs/189-units-83-lot1.md), [batch 2](docs/189-units-83-lot2.md), [batch 3](docs/189-units-83-lot3.md), [batch 4](docs/189-units-83-lot4.md))
188. [190-units-84](docs/190-units-84.md) — two SHC batches, two mwshc batches (phase 87): 59 functions, 84.73 % of the game, 24.36 % of SHC islands ([batch 1](docs/190-units-84-lot1.md), [batch 2](docs/190-units-84-lot2.md), [batch 3](docs/190-units-84-lot3.md), [batch 4](docs/190-units-84-lot4.md))
189. [191-units-85](docs/191-units-85.md) — two SHC batches, two mwshc batches (phase 88): 66 functions, 85.33 % of the game, 26.65 % of SHC islands ([batch 1](docs/191-units-85-lot1.md), [batch 2](docs/191-units-85-lot2.md), [batch 3](docs/191-units-85-lot3.md), [batch 4](docs/191-units-85-lot4.md))
190. [192-units-86](docs/192-units-86.md) — two SHC batches, two mwshc batches (phase 89): 42 functions, 86.07 % of the game, 28.00 % of SHC islands ([batch 1](docs/192-units-86-lot1.md), [batch 2](docs/192-units-86-lot2.md), [batch 3](docs/192-units-86-lot3.md), [batch 4](docs/192-units-86-lot4.md))
191. [193-units-87](docs/193-units-87.md) — two SHC batches, two mwshc batches (phase 90): 34 functions, 86.33 % of the game, 29.67 % of SHC islands ([batch 1](docs/193-units-87-lot1.md), [batch 2](docs/193-units-87-lot2.md), [batch 3](docs/193-units-87-lot3.md), [batch 4](docs/193-units-87-lot4.md))
192. [194-units-88](docs/194-units-88.md) — never-attempted targets (phase 91): 32 functions, 86.92 % of the game, 30.52 % of SHC islands ([batch 1](docs/194-units-88-lot1.md), [batch 2](docs/194-units-88-lot2.md), [batch 3](docs/194-units-88-lot3.md), [batch 4](docs/194-units-88-lot4.md))
193. [195-units-89](docs/195-units-89.md) — never-attempted targets, strict census (phase 92): 46 functions, 87.19 % of the game, 31.93 % of SHC islands ([batch 1](docs/195-units-89-lot1.md), [batch 2](docs/195-units-89-lot2.md), [batch 3](docs/195-units-89-lot3.md), [batch 4](docs/195-units-89-lot4.md))
194. [196-units-90](docs/196-units-90.md) — never-attempted targets, continued (phase 93): 32 functions including `TWindowSubComCard::run_task` (4.4 KB), 87.41 % of the game, 33.70 % of SHC islands ([batch 1](docs/196-units-90-lot1.md), [batch 2](docs/196-units-90-lot2.md), [batch 3](docs/196-units-90-lot3.md), [batch 4](docs/196-units-90-lot4.md))
195. [197-units-91](docs/197-units-91.md) — revisiting close `near` matches (phase 94): 30 functions (13 of 54 game `near` resolved), 87.62 % of the game, 34.78 % of SHC islands ([batch 1](docs/197-units-91-lot1.md), [batch 2](docs/197-units-91-lot2.md), [batch 3](docs/197-units-91-lot3.md), [batch 4](docs/197-units-91-lot4.md))
196. [198-units-92](docs/198-units-92.md) — targeted unblocking (phase 95): 25 functions, X.509 object under `-size`, 87.80 % of the game, 36.73 % of SHC islands ([batch 1](docs/198-units-92-lot1.md), [batch 2](docs/198-units-92-lot2.md), [batch 3](docs/198-units-92-lot3.md))
197. [199-units-93](docs/199-units-93.md) — targeted unblocking, continued (phase 96): 17 functions, `TObjEnePanarms` complete, sweep of SHC options, 87.86 % of the game, 38.08 % of SHC islands ([batch 1](docs/199-units-93-lot1.md), [batch 2](docs/199-units-93-lot2.md), [batch 3](docs/199-units-93-lot3.md))
198. [200-units-94](docs/200-units-94.md) — SHC islands only (phase 97): 43 SHC functions (all of X.509, ASK dispatch, DHCP), game unchanged at 87.86 %, 42.42 % of SHC islands ([batch 1](docs/200-units-94-lot1.md), [batch 2](docs/200-units-94-lot2.md), [batch 3](docs/200-units-94-lot3.md))
199. [201-units-95](docs/201-units-95.md) — SHC islands only, continued (phase 98): 32 SHC functions (ASK dictionary, modem and PPP `near`, SSL 3), game unchanged at 87.86 %, 46.75 % of SHC islands ([batch 1](docs/201-units-95-lot1.md), [batch 2](docs/201-units-95-lot2.md), [batch 3](docs/201-units-95-lot3.md))
200. [202-units-96](docs/202-units-96.md) — SHC islands, revisiting close `near` matches (phase 99): 39 SHC functions (all of CHAP, `ask_dicfile.c`, MD2), game unchanged at 87.86 %, 49.47 % of SHC islands ([batch 1](docs/202-units-96-lot1.md), [batch 2](docs/202-units-96-lot2.md), [batch 3](docs/202-units-96-lot3.md))
201. [203-units-97](docs/203-units-97.md) — SHC islands, close `near` matches (phase 100): 21 SHC functions (`ask_display.c`, `ask_dicfile.c` complete), game unchanged at 87.86 %, 51.03 % of SHC islands; yield dropping (~310 k tokens per function) ([batch 1](docs/203-units-97-lot1.md), [batch 2](docs/203-units-97-lot2.md), [batch 3](docs/203-units-97-lot3.md))
202. [204-units-98](docs/204-units-98.md) — ASK only, one batch (phase 101): 8 SHC functions, game unchanged at 87.86 %, 51.31 % of SHC islands ([batch 1](docs/204-units-98-lot1.md))
203. [205-veille-decomp-dreamcast](docs/205-veille-decomp-dreamcast.md) — survey of other Dreamcast decompilations and of the other PSO Ver.2 decompilation (PAL): hidden SHC options, CodeWarrior recipes
204. [206-units-99](docs/206-units-99.md) — game, CodeWarrior recipes (phase 102): 35 game functions (31 `near` resolved; De Morgan, CW18, `(void)v;`), **88.11 %** of the game ([batch 1](docs/206-units-99-lot1.md), [batch 2](docs/206-units-99-lot2.md), [batch 3](docs/206-units-99-lot3.md))
205. [207-units-100](docs/207-units-100.md) — game, forms from phase 102 (phase 103): 19 game functions, fneg/float dead end of `TObjAction` resolved, **88.33 %** of the game ([batch 1](docs/207-units-100-lot1.md), [batch 2](docs/207-units-100-lot2.md), [batch 3](docs/207-units-100-lot3.md))
206. [208-units-101](docs/208-units-101.md) — game, remaining `near` (phase 104): 56 game functions, structure re-read from the image, **90.26 %** of the game ([batch 1](docs/208-units-101-lot1.md), [batch 2](docs/208-units-101-lot2.md), [batch 3](docs/208-units-101-lot3.md))
207. [209-units-102](docs/209-units-102.md) — game, old dead ends (phase 105): 237 game functions, **95.96 %** of the game ([batch 1](docs/209-units-102-lot1.md), [batch 2](docs/209-units-102-lot2.md), [batch 3](docs/209-units-102-lot3.md))
208. [210-units-103](docs/210-units-103.md) — game, last functions (phase 106): 70 game functions, **97.17 %** of the game ([batch 1](docs/210-units-103-lot1.md), [batch 2](docs/210-units-103-lot2.md), [batch 3](docs/210-units-103-lot3.md))
209. [211-units-104](docs/211-units-104.md) — game, permuted registers (phase 107): 24 game functions, **97.69 %** of the game ([batch 1](docs/211-units-104-lot1.md), [batch 2](docs/211-units-104-lot2.md))
210. [212-units-105](docs/212-units-105.md) — SHC islands, trial batch from scratch (phase 108): 72 functions, **62.50 %** of the islands ([batch 1](docs/212-units-105-lot1.md))
211. [213-units-106](docs/213-units-106.md) — SHC islands, remaining `near` (phase 109): 87 functions, **72.48 %** of the islands ([batch 1](docs/213-units-106-lot1.md), [batch 2](docs/213-units-106-lot2.md), [batch 3](docs/213-units-106-lot3.md))
212. [214-units-107](docs/214-units-107.md) — SHC islands, small differences (phase 110): 15 functions, **74.54 %** of the islands ([batch 1](docs/214-units-107-lot1.md), [batch 2](docs/214-units-107-lot2.md))
213. [215-units-108](docs/215-units-108.md) — game, last `near` (phase 111): 15 functions, **98.27 %** of the game ([batch 1](docs/215-units-108-lot1.md), [batch 2](docs/215-units-108-lot2.md), [batch 3](docs/215-units-108-lot3.md), [batch 4](docs/215-units-108-lot4.md))
214. [216-bounds-1](docs/216-bounds-1.md) — missing function starts (phase 112): 22 SHC functions added to the database, 15 proven; 572 bodies truncated by jump tables ([batch 1](docs/216-bounds-1-lot1.md), [batch 2](docs/216-bounds-1-lot2.md))
215. [217-jumptables-1](docs/217-jumptables-1.md) — jump tables (phase 113): 499 tables read from the image and applied to Ghidra; truncated bodies 62 → 3 ([batch 1](docs/217-jumptables-1-lot1.md))
216. [218-jumptables-2](docs/218-jumptables-2.md) — jump tables, continued (phase 114): false start removed, 25 SDK tables, body check `check_bodies.py` ([batch 1](docs/218-jumptables-2-lot1.md))
217. [219-mutability-1](docs/219-mutability-1.md) — mutability (phase 115): RAM variables marked constant given back to the decompiler, 49 functions read better ([batch 1](docs/219-mutability-1-lot1.md))
218. [220-decomp-warnings-1](docs/220-decomp-warnings-1.md) — decompiler warnings (phase 116): FPSCR noise removed (97,093 lines), tail jumps read as such, 102 functions read better ([batch 1](docs/220-decomp-warnings-1-lot1.md))
219. [221-decomp-warnings-2](docs/221-decomp-warnings-2.md) — warnings, continued (phase 117): busy-waits as `volatile`, `shld`/`shad`/`div1` noise removed, `ram` dead-code delay at 3, 63 functions changed ([batch 1](docs/221-decomp-warnings-2-lot1.md))
220. [222-decomp-warnings-3](docs/222-decomp-warnings-3.md) — warnings, end (phase 118): per-function stack delay (37), `atcom_cmd_answer`, Heritage 32 → 2, Exceeded 22 → 3 ([batch 1](docs/222-decomp-warnings-3-lot1.md))
221. [223-shc-8](docs/223-shc-8.md) — SHC islands (phase 119): `permute.py` for SHC, +26 functions (1,067/1,175, 78.1 %), miniwave object reassembled ([tools](docs/223-shc-8-tools.md), [batch 1](docs/223-shc-8-lot1.md), [batch 2](docs/223-shc-8-lot2.md), [batch 3](docs/223-shc-8-lot3.md), [batch 4](docs/223-shc-8-lot4.md))
222. [224-shc-9](docs/224-shc-9.md) — SHC islands, second pass (phase 120): +13 functions (1,080/1,175, 80.0 %), 73 SHC `near` left ([batch 1](docs/224-shc-9-lot1.md), [batch 2](docs/224-shc-9-lot2.md), [batch 3](docs/224-shc-9-lot3.md), [batch 4](docs/224-shc-9-lot4.md))
223. [225-cw-8](docs/225-cw-8.md) — game, second pass on the `near` (phase 121): +7 functions (13,871, 98.52 %), 4 complete units, 49 `near` left ([batch 1](docs/225-cw-8-lot1.md), [batch 2](docs/225-cw-8-lot2.md), [batch 3](docs/225-cw-8-lot3.md), [batch 4](docs/225-cw-8-lot4.md))
224. [226-near-3](docs/226-near-3.md) — `near` from the clean form and proofs by the library (phase 122): game +3 (13,874, 98.60 %), SHC 1,115/1,176 (84.53 %), `@library katana:` ([batch 1](docs/226-near-3-lot1.md), [batch 2](docs/226-near-3-lot2.md), [batch 3](docs/226-near-3-lot3.md), [batch 4](docs/226-near-3-lot4.md), [batch 5](docs/226-near-3-lot5.md), [batch 6](docs/226-near-3-lot6.md), [batch 7](docs/226-near-3-lot7.md))
225. [227-near-4](docs/227-near-4.md) — `near`, third pass, and `sdk_text` by the library (phase 123): game +5 (13,879, 98.68 %, 1,168 units), SHC 1,115/1,174 (84.85 %), `sdk_matched` 3,380/4,894, block locals hoisted (P8.2580) ([batch 1](docs/227-near-4-lot1.md), [batch 2](docs/227-near-4-lot2.md), [batch 3](docs/227-near-4-lot3.md), [batch 4](docs/227-near-4-lot4.md), [batch 5](docs/227-near-4-lot5.md), [batch 6](docs/227-near-4-lot6.md), [batch 7](docs/227-near-4-lot7.md))
226. [228-near-5](docs/228-near-5.md) — scope of locals in `permute.py`, `near` (fourth pass), `sdk_text` in slices (phase 124): SHC +3 (1,118/1,174, 85.59 %), `sdk_matched` 3,799/4,894 (88.18 %), game unchanged ([batch 1](docs/228-near-5-lot1.md), [batch 2](docs/228-near-5-lot2.md), [batch 3](docs/228-near-5-lot3.md), [batch 4](docs/228-near-5-lot4.md), [batch 5](docs/228-near-5-lot5.md), [batch 6](docs/228-near-5-lot6.md))
227. [229-near-6](docs/229-near-6.md) — small-difference `near` in depth, `permute.py` safeguards, single measurement (phase 125): game +1 (13,880, 98.73 %, 1,169 units), SHC +1 (`mdmOpen`, 1,119/1,174, 85.79 %) ([batch 1](docs/229-near-6-lot1.md), [batch 2](docs/229-near-6-lot2.md), [batch 3](docs/229-near-6-lot3.md), [batch 4](docs/229-near-6-lot4.md))
228. [230-near-7](docs/230-near-7.md) — medium-difference `near`, `sdk_text` by the Katana SDK R11b, dependency safeguards in `permute.py` (phase 126): game +2 (13,882, 98.77 %, 1,171 units), SHC +3 (1,122/1,174, 86.19 %), `sdk_matched` 4,141/4,894 (93.46 %) ([batch 1](docs/230-near-7-lot1.md), [batch 2](docs/230-near-7-lot2.md), [batch 3](docs/230-near-7-lot3.md), [batch 4](docs/230-near-7-lot4.md), [batch 5](docs/230-near-7-lot5.md), [batch 6](docs/230-near-7-lot6.md))
229. [231-near-8](docs/231-near-8.md) — proofs without pragmas, `near` through types, R11b renamings, 8-byte threshold, `permute.py --types` (phase 127): game and SHC unchanged (13,882, 98.77 %; 1,122/1,174, 86.19 %), `sdk_matched` 4,608/4,894 (93.87 %) ([batch 1](docs/231-near-8-lot1.md), [batch 2](docs/231-near-8-lot2.md), [batch 3](docs/231-near-8-lot3.md), [batch 4](docs/231-near-8-lot4.md), [batch 5](docs/231-near-8-lot5.md), [batch 6](docs/231-near-8-lot6.md))
230. [232-near-9](docs/232-near-9.md) — large-difference `near`, mwshc builds, remaining `sdk_text`, pragma hygiene (phase 128): game unchanged (13,882, 98.77 %), SHC +2 (1,124/1,174, 86.48 %), `sdk_matched` 4,712/4,894 (96.41 %) ([batch 1](docs/232-near-9-lot1.md), [batch 2](docs/232-near-9-lot2.md), [batch 3](docs/232-near-9-lot3.md), [batch 4](docs/232-near-9-lot4.md), [batch 5](docs/232-near-9-lot5.md), [batch 6](docs/232-near-9-lot6.md))
231. [233-near-10](docs/233-near-10.md) — NETSDK104 (SYSROF reader), `sdk_text` bounds, `near` through other forms (phase 129): game unchanged (13,882, 98.77 %), SHC +24 (1,148/1,177, 92.66 %), `sdk_matched` 4,752/4,912 (96.77 %) ([batch 1](docs/233-near-10-lot1.md), [batch 2](docs/233-near-10-lot2.md), [batch 3](docs/233-near-10-lot3.md), [batch 4](docs/233-near-10-lot4.md), [batch 5](docs/233-near-10-lot5.md), [batch 6](docs/233-near-10-lot6.md))
232. [234-near-11](docs/234-near-11.md) — NETSDK104 names (242 SHC functions, 86 globals), proof tricks, remaining `near` (phase 130): game, SHC and `sdk_text` unchanged (13,882, 98.77 %; 1,148/1,177, 92.66 %; 4,752/4,912, 96.77 %); 26 tricks removed ([batch 1](docs/234-near-11-lot1.md), [batch 2](docs/234-near-11-lot2.md), [batch 3](docs/234-near-11-lot3.md), [batch 4](docs/234-near-11-lot4.md), [batch 5](docs/234-near-11-lot5.md))
233. [235-near-12](docs/235-near-12.md) — game `near`, `(void)` reads in constructors, SHC, NETSDK104 data (phase 131): game +1 (13,883, 98.78 %, 1,172 units), SHC and `sdk_text` unchanged (1,148/1,177; 4,752/4,912); 64 globals; a pragma acts on the previous function ([batch 1](docs/235-near-12-lot1.md), [batch 2](docs/235-near-12-lot2.md), [batch 3](docs/235-near-12-lot3.md), [batch 4](docs/235-near-12-lot4.md), [batch 5](docs/235-near-12-lot5.md))
234. [236-near-13](docs/236-near-13.md) — P8.2960 bounded, constructors without tricks, `sdk_equiv` indicator, `AskDicHeader` (phase 132): game +1 (13,884, 98.81 %, 1,173 units), SHC and `sdk_matched` unchanged (1,148/1,177; 4,752/4,912), `sdk_equiv` 66/4,912 ([batch 1](docs/236-near-13-lot1.md), [batch 2](docs/236-near-13-lot2.md), [batch 3](docs/236-near-13-lot3.md), [batch 4](docs/236-near-13-lot4.md))
235. [237-near-14](docs/237-near-14.md) — dead reads in constructors (helper that re-reads the field, P8.3080), `sdk_equiv` by section base, `PdDisp` (phase 133): game, SHC and `sdk_matched` unchanged (13,884, 98.81 %; 1,148/1,177; 4,752/4,912), dead reads 48 → 13, `sdk_equiv` 75/4,912 ([batch 1](docs/237-near-14-lot1.md), [batch 2](docs/237-near-14-lot2.md), [batch 3](docs/237-near-14-lot3.md), [batch 4](docs/237-near-14-lot4.md))
236. [238-artifices-1](docs/238-artifices-1.md) — remaining tricks, `near` with the new forms, SHC, end-of-member pool (phase 134): game +1 (13,885, 98.82 %, 1,174 units), SHC and `sdk_matched` unchanged (1,148/1,177; 4,752/4,912), batch 1 tricks 22 → 13, `sdk_equiv` 79/4,912 ([batch 1](docs/238-artifices-1-lot1.md), [batch 2](docs/238-artifices-1-lot2.md), [batch 3](docs/238-artifices-1-lot3.md), [batch 4](docs/238-artifices-1-lot4.md))
237. [239-sdksrc-1](docs/239-sdksrc-1.md) — C sources for the rest of `sdk_text` (`sdk_src` indicator), bounds (`trim`), `_START_SYS` (phase 135): game +1 (13,886, 98.84 %), SHC 1,157/1,188, `sdk_matched` 4,756/4,917, `sdk_src` 72, `sdk_equiv` 51 ([batch 1](docs/239-sdksrc-1-lot1.md), [batch 2](docs/239-sdksrc-1-lot2.md), [batch 3](docs/239-sdksrc-1-lot3.md), [batch 4](docs/239-sdksrc-1-lot4.md))
238. [240-sdksrc-2](docs/240-sdksrc-2.md) — C sources for `sdk_text`, second pass (phase 136): whole `mwsfd` object (68 identical), gdfs, TCP; `sdk_src` 72 → 125, `sdk_equiv` 51 → 16; seven starts, +29 globals ([batch 1](docs/240-sdksrc-2-lot1.md), [batch 2](docs/240-sdksrc-2-lot2.md), [batch 3](docs/240-sdksrc-2-lot3.md), [batch 4](docs/240-sdksrc-2-lot4.md))
239. [241-sdksrc-3](docs/241-sdksrc-3.md) — last `sdk_text` `near` as C source; symbols (phase 137): 12 of 43 pass, `sdk_src` 125 → 137, `sdk_equiv` 16 → 12; `mwl_chk_dfno_state` split into three words, `syExtChkConnect`, signatures returning `f32` ([batch 1](docs/241-sdksrc-3-lot1.md), [batch 2](docs/241-sdksrc-3-lot2.md), [batch 3](docs/241-sdksrc-3-lot3.md), [batch 4](docs/241-sdksrc-3-lot4.md))
240. [arch/](docs/arch/README.en.md) — architecture for SH-4 patches (phase 138): engine (10 to 13), network (20 to 23), game (30 to 37), patch guide (40, 41), "modify X → look at Y" index (00); 5,755 addresses cited, checked by `tools/arch_check.py` (0 errors)
241. [242-cloture](docs/242-cloture.md) — closing (phase 139): symbol fixes found through docs/arch (10 vtables, `proofs.csv`, named tables), adversarial review of docs/arch (60 samples, 1 wrong, fixed), identical rebuild from a fresh clone ([batch 1](docs/242-cloture-lot1.md), [batch 2](docs/242-cloture-lot2.md), [batch 3](docs/242-cloture-lot3.md))
242. [243-bilan-projet](docs/243-bilan-projet.md) — **project review** (phases 1 to 139): final state, method, what is left, how to resume
243. Game modification and port of PSO Ep1&2 (phases 140, 142–149; docs 244, 245, 247–251, 253, 254, disc part of 252): **moved on 2026-12-12 to the sibling repository `pso-v2-ep2`** (`docs/dc/`, `tools/dc/`, `ext/`). This repository keeps only the decompilation.
244. [246-relink-1](docs/246-relink-1.md) — full relink A (phase 141): `tools/relink.sh` links the objects of all proofs (mwshc, SHC, `sdk_src`, Katana, NETSDK104, MSL) with `sh-elf-ld` and blobs from `dp_address.dec`; identical sha1, 77.17 % of the file coming from objects; name conflicts and `R_SH_DIR32` addends handled in the tool
245. [252-pointeurs-1](docs/252-pointeurs-1.md) — pointer table (phase 147, L4): `tools/pointers.py` classifies the 136,185 words with a value in 8C000000..8D000000 (135,236 pointers, 949 non-pointers, 0 unclassified; 2,625 by hand through families and blobs), table `symbols/pointers.csv`, counter-check on `pso-ram.bin` with no disagreement, `refs ADDR-END` (3 references for `area_table`)
172. [45-codegen-patterns](docs/45-codegen-patterns.md) — `mwshc` code patterns (reference guide, disassembly ↔ source)
173. [51-flycast-scenarios](docs/51-flycast-scenarios.md) — dynamic analysis under Flycast: tools and session scenarios
174. [journal](docs/journal.md) — full chronology, dead ends included

## Directory layout

```
tools/            Python scripts (direct analysis) and tools/ghidra/ (headless Java scripts)
tests/mwshc/      (not distributed) functions recompiled with mwshc and compared byte for byte (tools/mw_compare.py)
specs/            speckit specifications per phase
symbols/          versioned symbol database (labels, classes, vtables, functions)
docs/             documentation
build/            (gitignored) baserom, Ghidra project, C export, logs
```
