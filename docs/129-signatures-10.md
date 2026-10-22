# 129 — Signatures, dixième passe (phase 34, US2)

_Rédigé le 2026-10-22. User story 2 de `specs/033-units-signatures-10/` (tâche T003)._

**Point d'étape** : chantier terminé, **objectif SC-002 atteint**. `symbols/signatures.csv` passe
de **18 888 à 19 120** prototypes (94,4 % → **95,6 %** des 20 009 fonctions ; seuil : 19 090).
`symbols/analysis-signatures.csv` passe de 18 113 à 18 387 lignes. **Aucune signature perdue.**
`check_types` : 0 erreur. `symbols/types/` inchangé. Point fixe au deuxième tour
(`infer_signatures` + `gen_types` rejoués sur leurs propres sorties : identiques ; `--check` des
deux outils : identiques). `check_proofs_symbols` : 0 contradiction, 0 exception périmée. Copie
Ghidra `build/ghidra-p34-2` : 20 009 décompilées, 0 échec (§6). Échantillon de 20 (graine 2026) :
20/20 conformes.

**Décision à prendre par l'agent principal** : la règle Y1 tranche l'impasse « rN fixé à tous
les sites » ([125](125-signatures-9.md) §3, [119](119-signatures-8.md) §8) **contre** la forme
minimale des `def` (§2). Sans Y1 (Y2 seule), le total serait de l'ordre de 18 970 (estimation).

Suite de [125](125-signatures-9.md) (X1–X11) et [119](119-signatures-8.md) (W1–W6).

## 1. Mesure de départ

Rejets du flot au départ (1 121 fonctions sans signature) :

| Motif | Jeu | SDK | Autre |
|---|---:|---:|---:|
| rN fixé à tous les sites (paramètre non lu possible) | 191 | 104 | 38 |
| retour indéterminé | 35 | 157 | 23 |
| runtime (convention non standard) | — | 65 | 23 |
| rN vivant à un appel indirect | 6 | 55 | 10 |
| rN opaque (seulement relayé) | 44 | 46 | 8 |
| `fschg` / `fipr` + flottants | — | 54 | — |
| souche sans appelant direct | — | 40 | 9 |
| pile atypique | 27 | 10 | 14 |

La première classe est la plus nombreuse du jeu. Elle mélange deux cas : le registre est **écrit
pour l'appel** (écriture morte sinon) à chaque site, ou il garde la valeur de l'appelant
(souches vides, que R2 de [72] excluait).

Outillage de travail (non versionné) : `build/p34-us2/` (`final.sh`, `fast.sh`, `ghidra.sh`,
`reasons2.py`, `rejlist.py`, `fixsrc.py`, `y1cal.py`, `owncal.py`, `ycal.py`, `strict.py`,
`sigdiff.py`).

## 2. Règles ajoutées

| Règle | Où | Calibrage | Nouvelles signatures qui la citent |
|---|---|---:|---:|
| Y1 registre écrit pour l'appel à chaque site : argument non lu | `synth.py` (`all_dead_ext`) | sources contraintes par les octets 51/51 | 152 |
| Y2 R2 étendu aux souches vides (registre propre aux appelants, jamais écrit pour l'appel) | `synth.py` | souches : 5/5 hors triviales, triviales 54/55 ; domaine R2 sans écriture morte : 271/281 | 84 |

Quatre lignes citent les deux. Répartition des 232 nouvelles signatures : cœur (< 8C1F0000) 116,
jeu au-delà 44, SDK et îlots 72. Toutes de provenance `analysis`.

**Y1 — écriture morte avant le `jsr`** ([45 P2.46](45-codegen-patterns.md)). mwshc et SHC ne
laissent pas d'écriture morte. Si, à **chaque** site, rN est écrit dans le bloc linéaire qui
précède l'appel (délai compris) et relu par rien avant le `jsr`, la source passe un argument.
L'appelée ne le lit pas : paramètre `int` non lu (`void *` pour un r4 de méthode par préfixe, classe
non prouvée). Gardes : état `fresh` ou `own` à chaque site ; pas d'implémentation de slot (arité
de la famille) ; pas de franchissement d'un branchement conditionnel en remontant (compteur de
boucle, 5 cas écartés : 8C08B704, 8C09C04C, 8C16B65C, 8C20A9E0, 8C3E0EA6) ; registre cible d'un
`jsr @rN` exclu (4 cas écartés, dont `TObjEneShark_init_variant` 8C037DAC appelée par `jsr @r5`).

Calibrage de Y1 sur toutes les fonctions où la règle s'applique :

| Source | Arité étendue | Forme minimale |
|---|---:|---:|
| noms décorés C++ | 25 | 0 |
| en-têtes Katana | 6 | 0 |
| `decl` des appelants prouvés | 20 | 0 |
| `def` non triviales de l'appelée | 41 | 66 (dont 1 intermédiaire) |
| `def` triviales | 0 | 59 |

Les trois premières sources contraignent les octets : une `decl` d'appelant prouvé doit produire
l'écriture de rN, un nom décoré déclare l'arité. Une `def` de l'appelée ne la contraint pas : le
corps ne lit pas rN, la source compile à l'identique avec ou sans le paramètre (comme `triviale`,
que `gen_types` ignore déjà pour l'arité). Les `def` gardent tantôt l'argument (41), tantôt la
forme minimale P2.9 (66). Exemple : `TObjPlayer_init_8C01FF5C` (preuve `def (this)`) est appelée
dans une suite de sept `jsr` qui posent tous `mov r14,r5` dans le délai (8C01F28A..8C01F2BA).
Dans `signatures.csv`, la preuve garde la main sur ces fonctions (aucune arité de `def` changée).

**Y2 — souches vides.** R2 ([72]) donne la forme minimale quand chaque appelant laisse dans rN son
propre rN. Elle excluait les souches (« corps qui ne prouve aucune arité ») ; or R2 lit les
appelants, pas le corps. Y2 l'applique à une souche (≤ 4 octets) quand rN est `own` à chaque site
et jamais écrit pour l'appel ; même chose pour fr4.. (`own` à chaque site). Calibrage : `decl` 2/2,
noms décorés 2/2, en-têtes 1/1 ; preuves triviales 54/55 (l'écart, `vt8C26F888_nothing` 8C08079C,
déclare un `this` libre). Sur tout le domaine R2 sans écriture morte : noms décorés 55/55, `decl`
162/166, en-têtes 54/59.

## 3. Règles essayées et rejetées

- **Y1 avec une seule écriture morte** (au moins un site au lieu de tous) : sources contraintes
  41/43 (95,3 %), au ras du seuil ; `npc_setup_common` 8C1214DC (`decl` à 1) et
  `_v25terUpdateV25terPar__Fv` (décoré à 0) la contredisent. Non retenue.
- **Constructeurs relayant leur dernier registre** (opaque) : 249/257 sur l'ensemble des preuves,
  mais même constat qu'en [125] X5 sur les cas propres. Non repris.
- **Retours SDK indéterminés** (147) : aucune source nouvelle. Pistes : familles de tables de
  fonctions Sofdec (`SF*_GetWrite` / `AddWrite` / `GetRead` / `AddRead`, six modules), verbe du
  nom calibré sur les en-têtes. Non traitées.

## 4. Chiffres

| | Début | Fin |
|---|---:|---:|
| `signatures.csv` | 18 888 (94,4 %) | **19 120 (95,6 %)** |
| `analysis-signatures.csv` | 18 113 | 18 387 |
| nouvelles signatures | — | 232 (Y1 148, Y2 80, les deux 4) |
| perdues | — | 0 |

Rejets restants principaux : 147 retours indéterminés (SDK), 65 runtime (SDK), 60 « vivant à un
appel indirect » (SDK), 54 « fixé » (jeu, dont 26 implémentations de slot), 46 + 44 opaques,
45 `fschg`.

## 5. Lignes existantes touchées

- 9 lignes `proof probable` changent d'arité : preuves **triviales** (souches vides), que
  `gen_types` ne fait pas primer sur une ligne d'analyse. Huit gagnent `this` par Y1 (les appelants
  posent r4 : `TAdHunLicence_check_a_stub` 8C26ADAC, `TOBind_edit_mode_stub` 8C1B0C80…) ; une le
  perd par Y2 (`TObjViewCulled_render_shadows_stub` 8C08079C : r4 jamais écrit pour l'appel).
- `player_request_phase` 8C022034 : `decl` `void` → `int` (constante écrite avant chaque retour,
  V5 ; une `decl` ne prouve pas le retour). **À vérifier.**
- `TItemMagSub_draw_current_pass` 8C1F2B7C (analyse) : huit flottants fantômes retirés (X9, un
  appelé nouvellement signé ne les prend pas).
- 11 lignes `proof certain` changent de type ou de nom seulement : `this` au lieu de `p` pour
  sept `T*_reset_color` / `clear_color` (sources `extern "C"`, à surveiller au regard de P4.29),
  parents plus précis (`TNowLoading *`, `TPhotonBlastBase *`), `f32 *` au lieu de `void *`, et
  `telepipe_is_near` 8C0B4CBC : `s16 slot` → `int slot` (paramètre non lu, le type d'analyse
  l'emporte, règle existante de `gen_types`).
- 9 autres changements de type mineurs (`s32` ↔ `int`, `void *` → `int`, `TObjEneDarkGunner *`).

## 6. Ghidra

Copie `build/ghidra-p34-2` : `ApplyTypes` (types, `signatures.csv`, `this-only.csv` de la sortie
finale), `ApplyFpscrConvention`, `ApplyIndirectFpscr`, puis `ExportDecomp` vers
`build/p34-us2/f3/decomp` (hors `build/decomp`). Résultat : `ApplyTypes` 19 247 appliqués (signatures et `this`), 0 échec ; **`ExportDecomp` : 20 009 décompilées, 0 échec**.

## 7. Auto-contrôle (20 nouvelles signatures, graine 2026)

| # | Adresse | Signature | Règle | Verdict |
|---|---|---|---|---|
| 1 | 8C05A470 | `void enemy_on_destroyed_effect_stub(int)` | Y1 | juste (`mov r13,r4` / `mov r10,r4` dans le délai aux deux sites) |
| 2 | 8C1A97E8 | `void return_to_city_after_death(int)` | Y1 | juste (`jsr ; mov r13,r4`) |
| 3 | 8C1F17DC | `void player_phase_lobby_animation_leave(void)` | Y2 | juste (`jsr ; nop`, r4 non écrit) |
| 4 | 8C1F6FC8 | `int ask_file_open(char *, int)` | Y1 | juste (`mov.l lit,r4` ; `bsr ; mov.l @r3,r5`) |
| 5 | 8C357D6A | `s8 ADXB_GetFmtBps(void *)` | Y2 | juste (saut terminal `jmp @r3`, r5 propre) |
| 6 | 8C3C9A32 | `int kmDiscardVertexBuffer(void *)` | Y1 | juste (`mov.l lit,r4` avant `jsr @r3`) |
| 7 | 8C03B360 | `void TObjEneMoja_update_edit_mode_stub(TObjEneMoja *)` | Y1 | juste (`jsr ; mov r14,r4`) |
| 8 | 8C3D7696 | `int AT_init(int)` | Y1 | juste (`mov #0,r4` / `mov.l @(4,r15),r4` dans le délai) |
| 9 | 8C104434 | `void tp_absorb_release_ring_tables_stub(void)` | Y2 | juste (`jsr ; nop`) |
| 10 | 8C3DAA26 | `int TCP_RecvWindowSize(int)` | Y1 | juste (`mov r11,r4` dans le délai) |
| 11 | 8C239E70 | `int wave_day_of_year(s32, int, int)` | Y1 | juste (r5 réécrit par `extu.b`, non relu ; r6 posé) |
| 12 | 8C26835C | `TItemReverseTechPart1 * TItemReverseTechPart1_ctor(this, TItemReverseTech *, int)` | Y1 | juste (`jsr ; mov.l @r1,r6`) |
| 13 | 8C204FFE | `void mdmFinish_8C204FFE(void)` | Y2 | juste |
| 14 | 8C1EE6E0 | `void player_phase_set_angle_remote_update(void)` | Y2 | juste |
| 15 | 8C37A7F2 | `int syRtcMakeAgeOfMoon(int)` | Y1 | juste (`bsr ; mov r14,r4`) |
| 16 | 8C21DFB8 | `void quest_online_decompress_dat(void *, int)` | Y1 | juste (`mov.l @(52,r1),r5` avant le `jsr`) |
| 17 | 8C203208 | `s16 pp_pap_check_user(void *, void *)` | Y1 | juste (`mov r10,r5 ; bsr ; mov r13,r4`) |
| 18 | 8C3BFCE0 | `int fballoc_align_in_page(void *, u32, int)` | Y1 | juste (`mov.l @r15,r6`) |
| 19 | 8C368F68 | `void MPV_Finish(void)` | Y2 | juste |
| 20 | 8C372E42 | `int sfvom_OutputServer(int)` | Y1 | juste (`bsr ; mov r14,r4`) |

**20/20** conformes en arité et en retour au sens des règles. Types imprécis : paramètres non lus
typés `int` (n° 1, 2, 8, 10, 15, 20), `void *` génériques (n° 4, 6, 16, 17).

## 8. Impasses et points ouverts

- **Y1 contre P2.9** : la forme minimale des `def` (66 cas) n'est pas contredite par les octets
  mais diffère de Y1. À trancher : garder Y1 (sources contraintes 51/51) ou la désactiver.
- 54 « fixé » restants dans le jeu : 26 implémentations de slot (arité de la famille bloquée en
  amont), 6 écartés par les gardes de Y1 (cible `jsr @r5`, boucle), le reste à sites mixtes
  (écriture morte à un site seulement, valeur d'un bloc antérieur). Indécidables à l'octet.
- Retours SDK `return g()`, runtime, `fschg`, paramètres opaques : inchangés ([125] §3).
- `symbols/proofs.csv` : voir le rapport (incident de contrôle).
