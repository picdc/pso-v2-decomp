# 98 — Unités recompilées, lot 15b (phase 22, US2)

Phase 22, chantier US2 (spec `021-units-x2-signatures-fields`, critère SC-001) : unités de la seconde
moitié du jeu (8C150000–8C28FFFF). Le chantier US1 (8C010000–8C14FFFF) est décrit dans
[97](97-units-15a.md). La synthèse des patterns est dans [45](45-codegen-patterns.md) (P1.19, P2.30,
P7.23, P7.24, P8.27 ajoutés ; §9 : trois écarts nouveaux).

## 1. Bilan

| Mesure | Valeur |
|---|---:|
| Fonctions recompilées à l'octet (nouvelles, lignes `symbols/proofs.csv`) | **126** |
| Octets de ces fonctions | **16 956** (objectif ≥ 16 000) |
| Unités complètes nouvelles (trous compris) | **16** (objectif ≥ 25 : non atteint) |
| Unités partielles avancées | 5 (`TAdSerialEntry` 18/20, `TAdSerialRegister` 17/19, `TAdGuideButton` 8/9, `TAdTitle` 5/7, `TObjCityElevator` 4/5) |
| Fichiers de preuve | 20 nouveaux, 1 repris (`units/vt8C283468.cpp`) |

Commandes de fin (US1 et US2 ensemble, US1 encore en cours) :

```text
tools/run_proofs.sh                     -> files: 795  as expected: 795 (un échec transitoire d'un fichier US1 en cours)
                                           byte-identical functions: recompiled 5557
python3 tools/match_units.py --check    -> 0 (aucune unité déclarée incomplète)
python3 tools/coverage.py --no-append   -> matched 5559, matched_bytes_pct 20.40, units_complete 695
python3 tools/check_proofs_symbols.py -v -> 0 contradiction
```

## 2. Méthode

1. Classement des unités non prouvées de la plage par octets restants, puis par fonctions restantes.
2. Écrans frontaux (`TAd*`) d'abord : leur forme est régulière (constructeur à `this` sur la pile,
   `run_task` à états, fenêtre de message, menu oui/non) et s'écrit d'après les preuves existantes
   (`TAdPSOConv`, `p15_menus_r3ide.cpp`). Puis les téléporteurs et l'ascenseur de la cité.
3. Jumeaux : `TAdSerialRegister` est la copie de `TAdSerialEntry` (comparaison des suites
   d'instructions normalisées) ; la source a été dérivée par remplacements (adresses, champs,
   groupe de textes) puis corrigée sur les quatre fonctions différentes.
4. Trois builds essayés au premier écart (`r3ide` lève la plupart des écarts d'ordre des
   arguments et des doubles extensions).

## 3. Unités

### 3.1 Complètes (16)

| Unité (fichier) | Fonctions nouvelles | Point notable |
|---|---:|---|
| `TAdOnlineFeeNotice` | 3 | build du 12 mai (double `extu.w`, P5.5) |
| `TAdServerRules` | 3 | copie de la précédente |
| `TAdOverwriteNotice` | 4 | compte des lecteurs VMU (`unsigned char`) |
| `TAdIspNotFound` | 3 | alpha pulsé par `njSin`, conversion flottant → `unsigned long` |
| `TAdServerNotice` | 5 | boucle sans fin en `default` |
| `TAdIspPassword` | 4 | plug-in du 2 juin (second `add_item`, §9 cas 7) |
| `TAdFloorLoad` | 3 | plug-in (ordre des arguments des émetteurs) |
| `TAdEndPlayer` | 6 | tableaux globaux de structures (P8.23), test mort (P7.23) |
| `TAdGuildCardSave` | 5 | mode de jeu 30 (init, boucle, libération) ; `return` dans le constructeur |
| `TAdIspSelect` | 7 | P8.27 (format lu avant l'appel), destructeur à erreur de copie |
| `TAdHardwareRegister` | 7 | P2.30 (`flash_reg_get_n1` appelée avec `this`) |
| `gap_8C1BF054` | 7 | modèle commun de la cité, racines des fenêtres (paramètre transmis, P2.25) |
| `TWindowCtrlMain` | 8 | gardien `TWindowCtrlMainKiller` ; `b ? 1 : 0` (P3.2) |
| `TObjCityAreaWarp` | 5 | constructeur en ligne dans la création |
| `TObjCityMapWarp` | 6 | données et pool communs aux trois téléporteurs (voir §5) |
| `TObjCityMainWarp` | 6 | `for (n = i = 0; …)` fixe l'ordre des registres |

### 3.2 Partielles

| Fichier | Prouvé | Manque |
|---|---|---|
| `units/vt8C283468.cpp` (`@unit-partial TAdSerialEntry`) | 15 nouvelles (18/20) | `handle_serial_input` 8C1E73E4, `handle_access_key_input` 8C1E764C |
| `units/TAdSerialRegister.cpp` | 17 (17/19) | 8C26705C, 8C2672C8 (même écart) |
| `units/TAdGuideButton.cpp` | 5 (8/9) | constructeur 8C1B031C |
| `units/TAdTitle.cpp` | 4 (5/7) | `run_task` 8C199DB8, `render` 8C199F98 |
| `units/TObjCityElevator.cpp` | 3 (4/5) | `render` 8C1C2F14 |

## 4. Blocages

### 4.1 Levés (recettes)

| Cible | Recette |
|---|---|
| ordre du pool `" "` / `"\n"` (`TAdSerialEntry`, `TAdSerialRegister`) | fonction de menu ordinaire, dépliée partout, éliminée par l'éditeur de liens (P1.19) |
| `this` relu dans r4 avant le `switch` (trois constructeurs) | `flash_reg_get_n1/_s1` appelée avec `this` (P2.30) |
| format relu après l'appel (`TAdIspSelect`) | format en locale avant l'appel (P8.27) ; menu gardé en r4 par une fonction inline |
| `bra ; mov #1,r0` en série | méthode inline `if (a) return 1; if (b == 1) return 1; return 0;` (P7.24) |
| `bra fin ; mov.l @r15,r0` dans un constructeur | `return;` (rend `this`) au lieu de `break` |
| `draw_text_at_depth` (`TAdGuideButton::render`) | prototype `(x, texte, couleur, y, profondeur)` (cinq ordres conviennent, P2.21) |
| `key[8] = serial[8] = 0;` | affectation en chaîne : ordre `mov #0` puis `mov #72` |
| `if (char_file_force_save() != 6) …; else …` | ordre des blocs (P7.9) |

### 4.2 Restants

| Cible | Écart |
|---|---|
| contrôles `__ctype_map` (4 fonctions, ≈ 1 180 octets) | l'image charge le caractère dans r0 puis `exts.b r0,r3` ; mwshc le charge dans r3 |
| `TAdTitle::run_task` / `render` | adresses des champs en r10..r13 ; ordre des arguments de `draw_text_at` |
| constructeur de `TAdGuideButton` | `this` r14, textes r9/r10, adresses du premier quad en r12/r13/r7/r6/r5 |
| `TObjCityElevator::render` | `bf ; bra fin ; nop` (visibilité) contre `bt fin` |

Ces cas sont dans le §9 de [45](45-codegen-patterns.md).

## 5. Points pour l'agent principal

1. **Unité de traduction à fusionner** : `TObjCityMainWarp`, `TObjCityAreaWarp` et `TObjCityMapWarp`
   (8C1BE484–8C1BF054) partagent les noms 8C3339D8..E0, les messages 8C3339E4 et le pool 8C3339EC : une
   seule unité dans le jeu. `TObjCityMapWarp.cpp` et `TObjCityMainWarp.cpp` définissent ces données pour
   retrouver les déplacements du pool ; `TObjCityAreaWarp.cpp` les déclare `extern`.
2. Noms proposés (non appliqués) : 8C267594 `TAdSerialRegister_leave_done` (la preuve garde
   `FUN_8c267594` pour éviter la contradiction `nom-generique`), 8C26746C `TAdSerialRegister_leave_cancel`,
   8C2674D0 `TAdSerialRegister_reopen_serial_menu`.
3. `units/vt8C283468.cpp` porte maintenant `@unit-partial TAdSerialEntry` (classe en méthodes ; les trois
   fonctions de la phase 11 gardent leurs lignes de `proofs.csv`).
4. Régénérer `translation-units.csv` et la couverture (`tools/rebuild.sh`).
5. Aucun outil `tools/match_*.py` modifié ; aucun téléchargement ; aucun commit.

## 6. Auto-contrôle (20 fonctions, graine 2026)

`random.seed(2026); random.sample(lignes, 20)` sur les 126 lignes `phase 22, docs/98` de
`symbols/proofs.csv` ; chaque fichier est recompilé (`tools/mw_compare.py`).

| Adresse | Nom | Fichier | Résultat |
|---|---|---|---|
| 8C1BE8FC | `TObjCityAreaWarp_create` | `TObjCityAreaWarp.cpp` | MATCH (6/6) |
| 8C1BF468 | `TWindowCtrlMainKiller_dtor` | `TWindowCtrlMain.cpp` | MATCH (6/6) |
| 8C1E7854 | `serial_entry_screen_reopen_serial_menu` | `vt8C283468.cpp` | MATCH (8/8) |
| 8C267594 | `FUN_8c267594` | `TAdSerialRegister.cpp` | MATCH (6/6) |
| 8C1E7988 | `serial_entry_screen_reopen_serial_keyboard` | `vt8C283468.cpp` | MATCH (18/18) |
| 8C23B1A8 | `TAdGuildCardSave_ctor` | `TAdGuildCardSave.cpp` | MATCH (39/39) |
| 8C266A10 | `TAdSerialRegister_dtor` | `TAdSerialRegister.cpp` | MATCH (4/4) |
| 8C1BE798 | `TObjCityMainWarp_run_task` | `TObjCityMainWarp.cpp` | MATCH (2/2) |
| 8C266BA8 | `serial_register_screen_show_confirm` | `TAdSerialRegister.cpp` | MATCH (18/18) |
| 8C1BF0E4 | `city_common_get_motion` | `gap_8C1BF054.cpp` | MATCH (1/1) |
| 8C266D54 | `serial_register_screen_create_message` | `TAdSerialRegister.cpp` | MATCH (5/5) |
| 8C220C0C | `TAdEndPlayer_ctor` | `TAdEndPlayer.cpp` | MATCH (9/9) |
| 8C220DB4 | `TAdEndPlayer_apply_light` | `TAdEndPlayer.cpp` | MATCH (4/4) |
| 8C1F1CE4 | `vmu_count_ready_drives` | `TAdOverwriteNotice.cpp` | MATCH (1/1) |
| 8C1E600C | `online_fee_notice_create_message` | `TAdOnlineFeeNotice.cpp` | MATCH (6/6) |
| 8C23DDB8 | `TAdIspSelect_dtor` | `TAdIspSelect.cpp` | MATCH (4/4) |
| 8C207CE8 | `TAdFloorLoad_ctor` | `TAdFloorLoad.cpp` | MATCH (5/5) |
| 8C1F1B94 | `TAdOverwriteNotice_run_task` | `TAdOverwriteNotice.cpp` | MATCH (13/13) |
| 8C261008 | `TAdServerRules_run_task` | `TAdServerRules.cpp` | MATCH (9/9) |
| 8C23D1E0 | `hw_register_screen_has_saved_data` | `TAdHardwareRegister.cpp` | MATCH (3/3) |

Résultat : **20/20** à l'octet. Relecture des rôles : les noms décrivent le code relu ;
`FUN_8c267594` (sortie de l'écran d'enregistrement) reste sans nom appliqué (point 2).

## 7. Fichiers touchés

- `tests/mwshc/units/` : `TAdEndPlayer`, `TAdFloorLoad`, `TAdGuideButton`, `TAdGuildCardSave`,
  `TAdHardwareRegister`, `TAdIspNotFound`, `TAdIspPassword`, `TAdIspSelect`, `TAdOnlineFeeNotice`,
  `TAdOverwriteNotice`, `TAdSerialRegister`, `TAdServerNotice`, `TAdServerRules`, `TAdTitle`,
  `TObjCityAreaWarp`, `TObjCityElevator`, `TObjCityMainWarp`, `TObjCityMapWarp`, `TWindowCtrlMain`,
  `gap_8C1BF054` (nouveaux) ; `vt8C283468.cpp` (repris).
- `symbols/proofs.csv` : 126 lignes insérées à leur adresse.
- `docs/45-codegen-patterns.md` : P1.19, P2.30, P7.23, P7.24, P8.27, index (5 lignes), §9 (3 lignes), bilan.
- `docs/98-units-15b.md` : ce document.
