# 40 — Unités recompilées, quatrième série (phase 10, chantier US1)

_2026-10-17. Chantier US1 de `specs/009-slots-proof-feedback/` (SC-001)._

Ce chantier prolonge [28](28-units.md), [31](31-units-2.md) et [36](36-units-3.md). Il ajoute des
**unités de traduction complètes** : des unités de `symbols/translation-units.csv` dont toutes les
fonctions sont recompilées à l'octet par `mwshc` 2.4. Les sources sont écrites d'après le
désassemblage (`sh-elf-objdump` sur la baserom) et l'export Ghidra (`build/decomp`). Les patterns
de compilation utilisés sont rangés dans [45](45-codegen-patterns.md).

## Résultat

```text
$ tools/run_proofs.sh | tail -3
files: 380  as expected: 380  failed: 0  errors: 0
byte-identical functions: recompiled 3045, runtime library 44; counter-proofs failing as expected: 21
relocations of the passing proofs: 7874 of 8010 checked against the image (@sym), the rest masked
$ python3 tools/match_units.py --check | head -2     # code de retour 0
units: 960  complete: 259  partial: 558  untouched: 143
functions in complete units: 934, bytes: 52274
$ python3 tools/coverage.py --no-append | tail -2
matched_bytes_pct 6.92
units_complete   259
```

| | Avant (fin de phase 9) | Après |
|---|---:|---:|
| Unités complètes au sens de `match_units` | 238 | **259** (+21) |
| … dont 2 fonctions ou plus | — | **+20** |
| Fonctions du jeu recompilées (`@addr` des preuves) | 2 871 | **3 023** (+152) |
| … plus des fonctions absentes de `functions.csv` | — | +11 |
| Octets du jeu recompilés, total | 6,30 % | **6,92 %** (+10 914 octets) |
| … sans les familles générées (`families_p*.cpp`) | 5,13 % | **5,75 %** |
| Contre-épreuves | 19 | **21** (+2) |
| Unités partielles nouvelles (`@unit-partial`) | — | 12 |

Toutes les fonctions nouvelles sont écrites à la main (aucune famille générée nouvelle). Le jeu
compte 1 767 224 octets de code (`match_candidates.game_functions()`). Mesure :
`build/p10-us1/share.py` (même méthode que [36](36-units-3.md)).

**SC-001** :

| Objectif | Résultat | Statut |
|---|---|---|
| Nouvelles unités complètes de 2 fonctions ou plus ≥ 50 | 20 | **non atteint** |
| Nouvelles fonctions écrites à la main ≥ 250 | 163 (152 bornées) | **non atteint** |
| Part des octets hors familles générées > 6 % | 5,75 % | **non atteint** (il manque 4 400 octets) |

Les unités simples restantes sont rares : la plupart des candidates butent sur le blocage du §9 de
[45](45-codegen-patterns.md) (création à constructeur inline suivi d'appels, délais de `jsr`), ou
sur l'ordonnancement des chargements d'adresses et l'attribution des registres r10–r14. Douze
unités sont restées partielles pour une seule fonction, souvent après plusieurs dizaines d'essais.
Les initialiseurs statiques volumineux (Boss4, slime) ont été tentés : la source correcte est
trouvée, mais l'ordre des chargements diverge à la dixième entrée (voir plus bas).

## Méthode

1. **Choix.** Liste des unités incomplètes par octets restants, sans les armes ni les PNJ
   (`build/p10-us1/triage.py` : nombre d'appels, d'instructions flottantes et marqueurs SHC).
   Les classes `TObject` à automate (création, constructeur, `run_task`, états) sont les plus
   rentables ; les fenêtres à beaucoup de flottants le sont moins.
2. **Écriture.** Un fichier `tests/mwshc/units/<unité>.cpp` par unité, en tête `// @unit` ou
   `// @unit-partial … (manque : …)`, puis `@hypothesis`, `@confirms`, `@flags`, `@sym`, `@addr`.
   Les fonctions déjà prouvées ailleurs (destructeurs de `dtors.cpp`, familles `empty4`/`ret0`)
   ne sont pas réécrites ; une seule a été déplacée : `PairTable5::clear` (8C25EA04) quitte
   `misc_small.cpp` pour `units/TObjCHTimeWin.cpp`, son unité, où elle est aussi inlinée.
3. **Itération.** `build/p10-us1/C.sh` (diff), `try.py` et `fnvar.py` (variantes), scripts repris de
   la phase 9 ; plafond de quelques essais par fonction, puis `@unit-partial`.
4. **Preuves.** `symbols/proofs.csv` : +184 lignes, 1 ligne déplacée (8C25EA04)
   (`build/p10-us1/mkproofs10.py`).
5. **Contrôle.** `run_proofs.sh` conforme, `match_units.py --check` à 0, aucune adresse `@addr`
   citée deux fois hors contre-épreuves.

## Unités par famille

Notation : unités complètes en gras ; `n/m` pour les partielles.

### Tâches et objets

- **`TObjDFTenchuFuru`** (4) : effet de Dark Falz qui descend, particules 0x134.
- **`TEffGuard`** (+ création 8C0A084C, entrée dans les bornes de l'unité en phase 9).
- **`vt8C28D358`** (2 + destructeur et rendu prouvés ailleurs) : écran publicitaire, table locale de
  4 pointeurs de méthodes déclarée après un appel.
- **`TItemEffShield`** (3) : vagues de particules sur une articulation du joueur (slot 76).
- **`TObjMesBase`** (5) : déclencheur de message de quête, crée un `TQuestThread`.
- **`TObjSoloPlayWin`** (8), **`TObjDeadListWin`** (6), **`TObjCHTimeWin`** (12, dont 2 non
  bornées), **`TWindowArea`** (3) : fenêtres et bandeaux de jeu.
- **`TObjWaitEntryHairMoveSim`** (5) : table des coiffures simulées (8C30A074).
- **`TItemDownLoad`** (11) : chargement et suppression d'un fichier de carte mémoire.
- **`TObjCMCheck`** (6) : surveillance de l'apparence (copies de 0x50 octets).
- **`vt8C270D30`** (3) : tâche de création de personnage.
- **`vt8C26D0F8`** (4) : lot de sprites (listes par couche).
- **`vt8C26C4C4`** (2) et son initialiseur **8C28D3A4** : objet global de debug du tas,
  premier `__sinit` prouvé.
- Partielles : `TObjNewFloorWin` 3/4 (+ 8C25E84C, hors bornes), `TItemEffCane` 2/5,
  `TWindowChatSymbol` 2/3, `TWindowChallengeResult` 2/3, `TSetEvtDestroy` 10/11 (+7 non bornées).

### Système, données, réseau

- **`areas_8C0E792C`** (5) : aiguillage des zones par étage.
- **`str_TSetEvtScriptCore`** (12 + 1 non bornée) : fichiers d'événements `.evt`, tas dédié.
- **`vt8C27DC74`** (4 + 3 ailleurs) : vibrations (pdVibMx).
- **`subcommand_handlers_8C03B6B8`** (envoi de 6x88 ; 6x87 et 6x88 reçus dans `player_handlers.cpp`).
- **`unit_8C26BCDC`** (création conditionnelle de `TObjCMCheck`).
- Partielles : `PSOV2Encryption` 8/10 (unité en `-O3`), `unit_8C179728` 13/14 (paramètres de
  combat), `unit_8C18EFA0` 8/9 (tampon de texte), `unit_8C184B4C` 6/9 (écran LCD des VMU),
  `unit_8C16C328` 1/5 (contexte de quête), `unit_8C217F38` 1/2, `str_TWindowBase` 1/2.

## Recettes nouvelles

Synthèse dans [45](45-codegen-patterns.md) : P3.8 (corrigé), P2.5, P3.9, P4.17, P4.18, P6.4,
P7.9 à P7.11, P8.9 à P8.13.

- **`-O3` contre `-O4`** : premier cas séparé (`build_shuffle_table`, extension d'un `(unsigned
  short)(i + 1)` supprimée en `-O4`). Contre-épreuve `xfail_p10_o3_vs_o4.cpp`.
- **`if (p == 0) return 0; else return …;`** inverse l'ordre des blocs par rapport au retour
  anticipé. Contre-épreuve `xfail_p10_if_else_layout.cpp`.
- **Statique locale déclarée après un appel** : la garde est testée après l'appel.
- **`__sinit`** d'un objet global à constructeur inline et destructeur virtuel hors ligne.
- **`break` puis `return -1`** contre `return -1` dans la boucle ; `switch` à un cas avec `default`.
- **`a[i] = a[i] - x`** contre `a[i] -= x` ; affectation en chaîne de globales.
- **Lectures `char` et `signed char`** non fusionnées ; u16 rendu par une fonction inline.
- **Affectation dans la condition** (`if ((p = f()) != 0)`) : test de r0 au lieu d'une relecture.
- **Déclaration hors du `for`** (`int i; for (i = 0; …)`) : change l'attribution des registres d'une
  méthode inlinée (`PairTable5::clear`).
- **Ordre des déclarations** de `i, n, out, o` et d'une variable de résultat : appliqué partout
  (P8.7).

## Écarts (unités partielles) et impasses

| Fonction | Cause |
|---|---|
| `PSOV2Encryption` 8C0382E8, 8C038364 | `taille / 256` en `__l_divu` ; mwshc écrit `shlr8` dans toutes les formes et à tous les niveaux |
| `battle_param_load` 8C179A10 | réassociation `(tampon + K) + d * taille` |
| `TItemEffCane` (3), `vt8C28344C` 8C1E69D0 | constructeur inline suivi d'appels (§9, cas 2) ; ébauche de `vt8C28344C` dans `build/p10-us1/v/` |
| `str_TWindowBase` 8C0DB3A0 | `njSetPaletteData` : ordre r6/r4/r5 dans le délai (§9) |
| `unit_8C16C328` (4) | chargements d'adresses de globales regroupés ou non, délai de `memset` |
| `TSetEvtDestroy` 8C187D0C | extension du premier u16 avant la mise à jour du pc |
| `unit_8C18EFA0` 8C18F270, `TWindowChallengeResult` (ctor), `unit_8C184B4C` (3), `unit_8C217F38` 8C217F8C | attribution des registres |
| `TWindowChatSymbol::render` | copie du contexte en r6 avant les décalages |
| `TObjNewFloorWin::run_task` | `bra ; nop` mort après la branche sans racine de fenêtres |
| `__sinit` du slime (8C28D798) et des boss | source trouvée (`StateEntry table[15] = {{&C::a, &C::b}, …}`), ordre des chargements divergent à la dixième entrée (`build/p10-us1/v/slime.cpp`) |
| `unit_8C1F3168` | code SHC (`bsr`, `mov.w` de pool) : îlot non déclaré, hors du champ de mwshc |
| `unit_8C21D604` (`TQuestListOnline`) | héritage multiple (base à +4, deux vptr) ; non tenté |

## Contre-épreuves

| Fichier | Hypothèse | Résultat |
|---|---|---|
| `xfail_p10_o3_vs_o4.cpp` | `build_shuffle_table` en `-O4` au lieu de `-O3` | 0/1, échoue comme attendu (1/1 en `-O3`) |
| `xfail_p10_if_else_layout.cpp` | `if (!p) return 0; return &p->visual;` sans `else` | 0/1, échoue comme attendu |

## Contradictions avec les symboles existants (pour l'US4)

Fichiers de `symbols/` non modifiés par ce chantier.

- **Bornes et unités** (`translation-units.csv`, `functions.csv`) :
  - 8C226C2C–8C226C94 (`TWindowMessageInfomation`, prouvé en phase 8) est fusionné dans l'unité
    `TWindowMessageLog` (8C2259EC–8C226D14) ; l'annotation devient `@unit-partial TWindowMessageLog`.
  - Fonctions absentes de `functions.csv` : 8C25E998, 8C25E9A4 (remises à zéro de la recherche
    par choix), 8C1797BC (`battle_param_release`), 8C18702C (destruction du tas des événements),
    8C187CAC, 8C187CC0, 8C187DC4, 8C187DC8, 8C187DD4, 8C187DE0, 8C187DEC (opcodes et envoi 6x05 du
    script d'événements).
  - 8C26B9C0–8C26BBAC (`gap_8C26B9C0`, `unit_8C26BB00`) sont les méthodes d'état de `vt8C28D358`
    (table 8C34D708) : même unité que 8C26B7E4.
  - 8C25E84C (`gap_8C25E84C`) appartient à `TObjNewFloorWin`.
  - `unit_8C1F3168` (8C1F3168, 8C1F31C8) est du code SHC (îlot PPP/TCP commençant avant 8C1F3262).
  - 8C25EA04 est nommé `TWindowSubComCard_init` dans `proofs.csv` (ligne déplacée) mais efface les
    5 paires de la recherche par choix (`clear_entries_8x5`).
- **Signatures** :
  - `camera_activate_mode_and_snap` (8C0A1DDC) prend un seul `unsigned char` ; les r5–r7 vus aux
    appels sont des temporaires.
  - `TObjEZBoneRotPlayer_create` (8C08B89C) : (joueur, valeur `long`, os `long`).
  - `FUN_8c09e8b4` : (`short`, `short`, liste) ; `npc_players_say_destroy_event_line` : `long`.
  - `floor_get_map_assignment` (8C1A9F68) : (`long`, structure de 3 mots).
  - `user_search_result_get` (8C2181D0) rend un `long *` (premier mot = numéro de carte).
  - `text_get_max_line_width` (8C04BC38) rend un non signé (conversion non signée en flottant).
  - `window_text_measure` (8C0E268C) : (ligne, `float` en fr4).
  - Gestionnaires d'opcodes des scripts d'événements (table 8C3255A0, +4) : paramètres `unsigned short`.
  - `TEnemyTaskList_ctor` (8C114EA0) : (this, parent, 32) ; `TQuestThread_ctor` : (this, machine 8C4EC020, label).
- **Globales** (`globals.csv`) : manquent 8C4EBF10 (fenêtre de quête), 8C4EBF24, 8C4EBF2C,
  8C4EBFC0–8C4EBFD0 ; 8C4EC640–8C4EC64C (état, image, tic, unité occupée du LCD des VMU) ;
  8C4EC940/8C4ECA40 (tampon de texte et pointeur) ; 8C4EC450/454/458 (mouvements, difficulté,
  indice de remplacement des paramètres de combat) ; 8C4EC6A0 (18 fichiers d'événements),
  8C4EC6EC (tas des événements) ; 8C516740/8C516B40 (tampon et drapeau de téléchargement) ;
  8C4ECDA0 (port de vibration), 8C292C18 (unités de vibration) ; 8C428AF8 (affichage du tas) ;
  8C2EE530 (paramètres de combat ultimes, vaut 1) ; 8C45C91C (numéro de zone affiché).
- **Classes** : tailles vérifiées par `+0x1E` : `TObjDFTenchuFuru` 0x34, `TItemEffShield` 0x50,
  `TObjMesBase` 0xF0, `TObjSoloPlayWin` 0x2C, `TObjDeadListWin` 0x6C, `TObjCHTimeWin` 0x24,
  `TObjWaitEntryHairMoveSim` 0x24, `TItemDownLoad` 0x40, `TObjCMCheck` 0xC4, `TWindowArea` 0x6C
  (base `TWindowRoom`), `TSetEvtDestroy` 0x38 ; `vt8C28D358`, `vt8C270D30` et `vt8C26D0F8` n'écrivent
  ni nom ni taille.
- **Niveau d'optimisation** : l'unité `PSOV2Encryption` est compilée en `-O3`.

## Fichiers

- `tests/mwshc/units/` : 31 fichiers nouveaux (19 complets, dont `vt8C26C4C4.cpp` qui complète aussi
  l'unité de son initialiseur, et 12 partiels) ; `TEffGuard.cpp` étendu (21e unité) ; `TWindowMessageInfomation.cpp` (annotation `@unit-partial`).
- `tests/mwshc/misc_small.cpp` : `@addr 8C25EA04` déplacé.
- `tests/mwshc/xfail_p10_o3_vs_o4.cpp`, `tests/mwshc/xfail_p10_if_else_layout.cpp`.
- `symbols/proofs.csv` : +184 lignes, 1 déplacée.
- `docs/45-codegen-patterns.md` : P3.8 corrigé ; ajouts P7.9–P7.11, P8.9–P8.13 ; compléments P2.5,
  P3.9, P4.17, P4.18, P6.4 ; index rapide ; écarts du §9.

## Auto-contrôle

Vingt lignes nouvelles de `proofs.csv` tirées au hasard (graine 2026) ont été revérifiées : pour
chaque fonction, `mw_compare.py` sur le fichier cité donne `MATCH` à l'adresse ; pour chaque classe,
le fichier porte la vtable en `@sym` et le `@confirms`. Résultat : **20/20**.
