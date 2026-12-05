# 216 : débuts de fonction manquants, lot 2 (phase 112)

Le lot reprend six trous de code entre deux fonctions connues (`specs/111-bounds-1`, US3). Chaque trou
avait au moins une entrée de prologue détectée (`sts.l pr` ou `mov.l r8..r14,@-r15`).

| Trou | Octets | Verdict | Nouvelles fonctions |
|---|---:|---|---:|
| 8C0AFF1E-8C0B0150 | 562 | queue de `technique_spawn_cast_effects` (8C0AF9C4) | 0 |
| 8C117D34-8C1180A8 | 884 | queue de `TFogEditor_draw_panel` (8C117590) | 0 |
| 8C1499CA-8C149AD0 | 262 | queue de `TBoss2DeRolLe_state_spawn_photon_pads` (8C1496F8) | 0 |
| 8C1694F4-8C169548 | 84 | queue de `photon_chain_register_blast` (8C169254) | 0 |
| 8C1C7FD0-8C1C80D0 | 256 | queue de `item_get_display_name` (8C1C7C74) | 0 |
| 8C23A11A-8C23A184 | 106 | fonction SHC nouvelle (`wave_mktime`) | 1 |

Bilan : **1 début de fonction nouveau** (8C23A11A), prouvé à l'octet. Trois fonctions SHC passent à
`@addr` (8C23A0D4, 8C23A114, 8C23A11A ; 176 octets) : l'objet de l'heure wave est écrit entier. Cinq
trous ne contiennent aucune fonction : ils étaient déjà couverts par une preuve existante.

## 1. Les cinq queues de fonction (P8.2440)

Les cinq fonctions qui précèdent ces trous sont prouvées à l'octet. `mw_compare.py` rend une taille qui
atteint la fonction suivante. La taille de `functions.csv` (corps Ghidra) s'arrête plus tôt.

| Fonction | Fichier | Taille `functions.csv` | Taille compilée | Fin |
|---|---|---:|---:|---|
| 8C0AF9C4 | `units/TTecCtrl.cpp` | 1 370 | 1 932 | 8C0B0150 |
| 8C117590 | `units/TFogEditor.cpp` | 1 956 | 2 840 | 8C1180A8 |
| 8C1496F8 | `units/TBoss2DeRolLe.cpp` | 722 | 984 | 8C149AD0 |
| 8C169254 | `units/TPhotonLine.cpp` | 672 | 756 | 8C169548 |
| 8C1C7C74 | `units/str_d_s.cpp` | 860 | 1 116 | 8C1C80D0 |

Les « entrées de prologue » du brief sont des empilements d'argument : `mov.l rN,@-r15` placé 2 à 15
instructions avant un `jsr`, jamais suivi de `sts.l pr`. Les blocs sautent ensuite vers l'épilogue commun
(seul `rts` de la fonction). 8C0AF9C4 et 8C1496F8 ont une table de sauts (`jmp @r0`, `switch`) ; pour les
trois autres, la cause de l'arrêt de Ghidra n'est pas établie.

Entrées du brief vérifiées (opcode, distance au `jsr`) :

| Trou | Entrées | Opcode |
|---|---|---|
| 8C0AFF1E | 8C0AFF56, 8C0B0016, 8C0B00CC | `mov.l r13,@-r15`, `jsr` à +13 |
| 8C117D34 | 8C117D94, 8C117DE6 | `mov.l r11,@-r15`, +13 |
| 8C117D34 | 8C117ED8, 8C117F3C, 8C117FA0, 8C118004 | `mov.l r12,@-r15`, +7 |
| 8C117D34 | 8C11805E | `mov.l r8,@-r15`, +8 |
| 8C1499CA | 8C149A24 | `mov.l r10,@-r15`, +15 |
| 8C1694F4 | 8C169502 | `mov.l r8,@-r15`, +11 |
| 8C1C7FD0 | 8C1C7FF2, 8C1C8098 | `mov.l r13,@-r15`, +5 |
| 8C1C7FD0 | 8C1C8010, 8C1C80B4 | `mov.l r13,@-r15`, +2 |

### Classification des octets

Code, pool et rembourrage, lus depuis le début de la fonction (cibles des `mov.l`/`mov.w`/`mova`
relatifs au PC). Aucune donnée hors pool, aucune chaîne.

- **8C0AFF1E-8C0B0150** (code 426, pool 132, rembourrage 4) : code 8C0AFF1E-8C0AFFA9, rembourrage
  8C0AFFAA, pool 8C0AFFAC-8C0AFFD7, code 8C0AFFD8-8C0B0061, rembourrage 8C0B0062, pool
  8C0B0064-8C0B008F, code 8C0B0090-8C0B0123 (épilogue et `rts` en 8C0B0120), pool 8C0B0124-8C0B014F.
- **8C117D34-8C1180A8** (code 616, pool 256, rembourrage 12) : code 8C117D34-8C117D53, pool
  8C117D54-8C117D6F, code 8C117D70-8C117DB5, rembourrage 8C117DB6, pool 8C117DB8-8C117DC3, code
  8C117DC4-8C117E07, pool 8C117E08-8C117E13, code 8C117E14-8C117E41, rembourrage 8C117E42, pool
  8C117E44-8C117E4B, code 8C117E4C-8C117E63, pool 8C117E64-8C117E6F, code 8C117E70-8C117E99,
  rembourrage 8C117E9A, pool 8C117E9C-8C117EB7, code 8C117EB8-8C117EF9, rembourrage 8C117EFA, pool
  8C117EFC-8C117F1B, code 8C117F1C-8C117F5D, rembourrage 8C117F5E, pool 8C117F60-8C117F7F, code
  8C117F80-8C117FC1, rembourrage 8C117FC2, pool 8C117FC4-8C117FE3, code 8C117FE4-8C118023, pool
  8C118024-8C118043, code 8C118044-8C11808B (`rts` en 8C118088), pool 8C11808C-8C1180A7.
- **8C1499CA-8C149AD0** (code 188, pool 72, rembourrage 2) : code 8C1499CA-8C149A85 (`rts` en
  8C149A82), rembourrage 8C149A86, pool 8C149A88-8C149ACF.
- **8C1694F4-8C169548** (code 62, pool 20, rembourrage 2) : code 8C1694F4-8C169531 (`rts` en 8C16952E),
  rembourrage 8C169532, pool 8C169534-8C169547.
- **8C1C7FD0-8C1C80D0** (code 200, pool 52, rembourrage 4) : pool 8C1C7FD0-8C1C7FDB, code
  8C1C7FDC-8C1C8003, pool 8C1C8004-8C1C800F, code 8C1C8010-8C1C801B, pool 8C1C801C-8C1C801F, code
  8C1C8020-8C1C805D, rembourrage 8C1C805E, pool 8C1C8060-8C1C806B, code 8C1C806C-8C1C80A9, rembourrage
  8C1C80AA, pool 8C1C80AC-8C1C80B3, code 8C1C80B4-8C1C80CB (`rts` en 8C1C80C8), pool 8C1C80CC-8C1C80CF.

## 2. 8C23A11A : fin de l'objet de l'heure wave (SHC)

- **Classification** (code 72, pool 34) : code 8C23A11A-8C23A161, pool 8C23A162-8C23A183. Le pool est
  commun à 8C23A0D4, 8C23A114 et 8C23A11A : `0x76C` (1900, lu par `mov.w`), puis les tables des noms de
  mois (8C345800) et de jours (8C345830), le format (8C2ED6D8), le tampon (8C51D888), `sprintf`,
  `vsGetTickCount_wrap`, `syRtcDateToCount` et une date de base 1970-01-01 09:00 (8C34584C, mêmes
  octets que `wave_epoch_date` 8C3457E0).
- **Début** : 8C23A11A suit l'appel terminal de 8C23A114 (`jmp @r3 ; nop`) et commence par
  `sts.l pr,@-r15`. Aucun appelant : ni mot 8C23A11A dans l'image, ni `bsr` à ±4 Ko. C'est une fonction
  morte de la bibliothèque, liée avec son objet. Le début est prouvé par la recompilation.
- **Rôle** : `mktime` de la bibliothèque wave : `struct tm` vers `SysRtcDate` (année + 1900, mois + 1),
  `syRtcDateToCount` de cette date et de la date de base, différence des deux comptes. Nom choisi :
  `wave_mktime` (famille de `wave_localtime` et `wave_gmtime`).
- **Fichier** : `tests/mwshc/shc/dricas_wave_time.c`, à la suite de `wave_gmtime`, dans l'ordre de
  l'image. Le pool sort au même endroit que dans l'image : les huit fonctions de l'objet passent.

| Adresse | Fonction | Octets | État | Essais |
|---|---|---:|---|---:|
| 8C23A0D4 | `tm_format_asctime` | 64 | `@addr` | 2 |
| 8C23A114 | `vsGetTickCount_wrap_wrap` | 6 | `@addr` | 1 |
| 8C23A11A | `wave_mktime` (nouvelle) | 106 | `@addr` | 3 |

- **8C23A0D4** : `sprintf` est appelé sans prototype (P8.2441). Avec le prototype variadique, tout est
  empilé sauf le tampon : 70 octets et le pool décalé. Ces deux fonctions étaient des impasses de la
  phase 105 (docs/209-units-102-lot3.md : « code SHC, non réessayées »).
- **8C23A11A** : la différence passe par une locale (P8.2442) ; `return c - base;` laisse 14 octets.
- **Tampon** `static char buf[26]` : taille réelle inconnue (globals.csv : `char[56]`, borne par la
  globale suivante). Le code n'en dépend pas.

## 3. Points pour l'agent principal

- **8C23A11A** compte au point fixe seulement si `proof_starts()` lit `tests/mwshc/shc/*.c` (US1). Ce
  n'est pas le cas dans ce worktree. Sinon, une ligne `manual` : « début prouvé par
  `shc/dricas_wave_time.c` ; suit `jmp @r3 ; nop` de 8C23A114 ; `sts.l pr` ».
- **Tailles de `functions.csv`** trop courtes pour les cinq fonctions du §1 : 1 370, 1 956, 722, 672,
  860 octets contre 1 932, 2 840, 984, 756, 1 116. Hors de ce lot (`symbols/` non touché).
- `check_proofs_symbols` : 8C23A11A apparaît en « À RELIRE » (preuve sans fonction dans
  `functions.csv`). 0 contradiction.
- Patterns versés : P8.2440, P8.2441, P8.2442. P8.2441 et P8.2442 sont des patterns SHC numérotés dans
  la plage P8 du lot, comme demandé par la mission.

## 4. Vérifications

- `tools/run_proofs.sh` : 1 380 fichiers, 0 échec ; 14 960 fonctions identiques (14 957 avant).
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction.

## 5. Auto-contrôle (graine 2026)

20 segments tirés parmi les 57 de la classification (`random.seed(2026)`), relus contre
`sh-elf-objdump` : code 8C0AFF1E-8C0AFFA9, pool 8C0B0064-8C0B008F, code 8C0B0090-8C0B0123, pool
8C0B0124-8C0B014F, pool 8C117E08-8C117E13, code 8C117E14-8C117E41, code 8C117E70-8C117E99, code
8C117F1C-8C117F5D, pool 8C117F60-8C117F7F, pool 8C117FC4-8C117FE3, code 8C117FE4-8C118023, pool
8C11808C-8C1180A7, code 8C1499CA-8C149A85, rembourrage 8C149A86, pool 8C149A88-8C149ACF, code
8C1694F4-8C169531, pool 8C169534-8C169547, code 8C1C8020-8C1C805D, pool 8C1C80CC-8C1C80CF, pool
8C23A162-8C23A183. Chaque segment de code finit par un branchement et son délai, ou par le `rts` et
son délai. Chaque pool est lu par un chargement relatif au PC. Chaque rembourrage vaut `0x0000` et
aligne le pool qui suit. **Résultat : 20/20 conformes.**
