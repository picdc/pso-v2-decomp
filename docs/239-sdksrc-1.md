# 239 — Phase 135 : sources C des restes de `sdk_text`, SHC, bornes

_Chantier de `specs/134-sdksrc-1/`. Quatre sous-agents Opus, un worktree chacun, fichiers disjoints.
Lot 1 : outillage `sdk_src` et `dl_*` ; lot 2 : autres restes de `sdk_text` ; lot 3 : SHC ; lot 4 : bornes
et restes du jeu. 2026-12-11._

## Bilan

- **`sdk_text` en source C** (nouveau dossier `tests/mwshc/sdksrc/`, SHC 5.1r13 `-fpu=single`) :
  indicateur séparé **`sdk_src` : 72/4 917** (0,82 % des octets), jamais ajouté à `sdk_matched`. Il compte les fonctions de
  `sdk_text` prouvées par une source C et absentes des deux autres indicateurs.
  - Lot 1 : 19 `dl_*` sur 30 (pilote LAN d'une autre version), plus 10 `ETD_*` du même objet
    (`dl_card.c`), étiquetées à l'intégration. Contre-épreuve `dl_xfail_card.c`.
  - Lot 2 : 19 des 50 cibles (mwsfd, syRtc, sy_g2, `pd_ftp_*` à disposition de `PdDisp`, `INI_AllocateBuffer`,
    `mainana_launch`…) ; l'objet `sg_syRtc` est entier en C.
- **Bornes** (lot 4) : action `trim` dans `function_bounds.py` et `ApplyBounds.java` (corps coupé au début
  suivant) : `njTexMemCopy` 26 → 10, `_slow_strcmp1` 60 → 8. 17 lignes de `function-bounds.csv` : deux
  rappels d'interruption de `gdfs_`, trois statiques `gdctl_`, neuf débuts SHC, un faux début retiré.
  8C3DD114 est un pool, pas une fonction. Plus aucun recouvrement.
- **Jeu** : 8C010000 `program_entry_start` est l'étiquette `_START_SYS` de `strt1.obj` du kit, prouvée par
  `@library` et le pseudo-symbole `@data:` de `mw_compare.py`. `prs_decompress` et 8C21A4C0 sont de
  l'assembleur écrit à la main ; `mp_add` et `mp_add_word` appartiennent à l'îlot `dricas_auth`, qui
  commence désormais en 8C22F498.
- **SHC** (lot 3) : aucune `near` ne passe. `_xtostr` est un doublon (`// doublon`). Neuf `near` ne se
  réduisent plus qu'au choix de registre (P9.1662, P9.1663) : impasses déclarées. Arité prouvée de
  l'appelée reprise (P9.1660). 9 étiquettes SHC nouvelles du balayage de bornes.
- **Comptes** : 20 080 fonctions (20 066 avant). Jeu **13 886** (98,84 %), 1 174 unités. SHC **1 157/1 188**
  (92,50 % ; +9 étiquettes, îlot `dricas_auth` agrandi). `sdk_matched` **4 756/4 917** (96,77 % ; +4 par les
  tranches `gdctl_` et `njTexMemCopy`). `sdk_equiv` **79 → 51** : 28 fonctions passent à `sdk_src`, plus forte
  (compilation à l'octet) ; le total des deux reste 123. `handwritten_asm` 3 → 2.
- **Contrôles** : 1 425 fichiers de preuve, 0 échec ; 0 contradiction, 0 décompilation en échec, point fixe dès la passe 1 (après régénération des `.equiv`), aucun type de retour changé.
- **Patterns de docs/45** : P9.1620 à P9.1631, P9.1640 à P9.1649, P9.1660 à P9.1663, P8.3160 à P8.3162.

## Par lot

| Lot | Document | Champ | Résultat | Patterns |
|---|---|---|---|---|
| 1 | [239-lot1](239-sdksrc-1-lot1.md) | outillage, `dl_*` | 19/30 `dl_*`, 10 `ETD_*` | P9.1620 à P9.1631 |
| 2 | [239-lot2](239-sdksrc-1-lot2.md) | autres restes | 19/50 cibles | P9.1640 à P9.1649 |
| 3 | [239-lot3](239-sdksrc-1-lot3.md) | SHC | 0 ; un doublon ; 9 impasses | P9.1660 à P9.1663 |
| 4 | [239-lot4](239-sdksrc-1-lot4.md) | bornes, restes du jeu | `trim`, 17 bornes, `_START_SYS` | P8.3160 à P8.3162 |

## Leçons

- **Une fonction de bibliothèque d'une autre version se prouve en C** : SHC 5.1r13 donne les octets du
  kit ; la source se lit dans l'image, le membre proche guide la lecture sans rien verser.
- **Un objet se prouve entier** : `bsr` et pools lient les fonctions ; un second fichier du même objet
  ferait doublon. D'où les `ETD_*` étiquetées dans `dl_card.c`.
- **Bornes** : des têtes `tst/bf` comptées en trop gonflaient deux tailles ; `trim` les coupe au début
  suivant.

## Décisions du coordinateur

- `sdk_src` séparé de `sdk_matched`, comme `sdk_equiv`. Une fonction prouvée en C sort de `sdk_equiv`
  (`sdk_equiv.py` n'examine que les fonctions non prouvées) ; `.equiv` régénérés, contre-épreuve
  `mwPlyInitSfdFx` retirée (prouvée en C).
- `volatile` admis sur les variables d'interruption (`mwg_vcnt`, `sygRtcCount`, `sygRtcStat`) ; refusé
  sur `syDdsSetAppDir` (`near` 6 avec `&i;`).
- `cfg[3]` de `pd_ftp_init` : locale jamais lue, signalée comme artifice.
- Objets de `sdk_text` en `@unit-partial` : pas de ligne dans `translation-units.csv` (le compte
  `units_complete` reste celui du jeu).
- Arité prouvée de l'appelée adoptée comme règle (P9.1660) ; 9 impasses SHC déclarées.
- `tools/phase_rows.py` lit les fichiers non suivis un par un (`-uall`).

## Restes et pistes

- **`sdk_text`** : 11 `dl_*` et 11 cibles du lot 2 en `near` ; 20 non tentées (objet de tête de mwsfd,
  gdfs ~4 Ko, `TCP_Rawsend`) ; noms de travail à verser dans `globals.csv` ; débuts manquants signalés
  par le lot 2 (8C3FFF36, 8C3FFF42, 8C34F32C, 8C387186, 8C38718C, statiques de `sg_exck`) et 8C3DD424.
- **`function_bounds.py`** ne lit pas `sdksrc/` (`proof_starts`).
- **SHC** : `near` restantes hors impasses déclarées.
