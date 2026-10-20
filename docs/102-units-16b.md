# 102 — Unités recompilées, lot 16b (phase 23, US2 : 8C150000–8C28FFFF)

Phase 23, chantier US2 (spec `022-units-x2-signatures-fields-2`, critère SC-001). Ce lot couvre la
seconde moitié du jeu. Ce document garde la chronologie, les recettes et les impasses. La synthèse
des patterns est dans [45](45-codegen-patterns.md) :
- ajoutés : P4.35, P5.15, P7.28, P8.32 ;
- complétés : P2.25, P2.30, P5.5, P8.31 ;
- §9 : quatre blocages levés, quatre écarts nouveaux ou retentés ;
- index rapide : 4 lignes.

## 1. Bilan

| Mesure | Avant (fin de phase 22) | Après (US1 + US2) | Part de l'US2 |
|---|---:|---:|---:|
| Fonctions recompilées à l'octet | 5 575 | 6 005 | **+250** |
| Octets du jeu recompilés (`coverage.py --no-append`) | 20,55 % | **22,59 %** | **+17 744 octets** (objectif ≥ 18 000, non atteint de 256 octets) |
| Unités complètes nouvelles | — | 740 au total | **+24** (objectif ≥ 20) |
| Unités partielles nouvelles | — | — | 3 |

L'objectif commun SC-001 (≥ 22,5 %) est atteint.

Lignes ajoutées dans `symbols/proofs.csv` : 253.
- 250 sont des fonctions nouvelles.
- 3 fonctions de `unit_8C16C328` (init, load et save) étaient déjà prouvées en phase 11, mais
  n'avaient pas de ligne.
- Chaque hypothèse suit la forme « unite … recompilee (phase 23, docs/102-units-16b.md, <build>) ;
  relocations verifiees par @sym ».
- Les lignes sont insérées à leur adresse. Aucune autre ligne n'est touchée : 116 inversions
  d'ordre avant comme après.

Fichiers non touchés :
- `symbols/translation-units.csv` n'est pas régénéré.
- Aucun outil `tools/match_*.py` n'est modifié.
- Aucun téléchargement.

Commandes de fin :

```text
tools/run_proofs.sh                      -> files: 842  as expected: 842  failed: 0
                                            byte-identical functions: recompiled 6005
python3 tools/match_units.py --check     -> 0
python3 tools/coverage.py --no-append    -> matched 6005, matched_bytes_pct 22.59, units_complete 740
python3 tools/check_proofs_symbols.py -v -> contradictions : 0
```

## 2. Méthode

1. Classement des unités de la plage par octets restants (unités non prouvées et `@unit-partial`
   presque complètes).
   - Écartées : les unités en code SHC (`bsr`, `mov.w` de bibliothèque) : `gap_8C23A0D4`, `scif`,
     `unit_8C206824`, `gap_8C23FCA0`.
2. Source écrite d'après le désassemblage DC (`sh-elf-objdump` sur `build/baserom.bin`).
   - La copie Ghidra `build/ghidra-p23-2` n'a pas servi : le C exporté suffisait.
   - Classes de base reprises des unités voisines prouvées.
3. Itérations :
   - distance d'édition par instruction (pools exclus) ;
   - variantes de texte essayées en lot ;
   - les trois builds (mars, `r3`, `r3ide`) sur chaque fichier.
4. Un fichier par unité de `symbols/translation-units.csv`. Une fonction bloquée est laissée en
   commentaire « (non prouve) » sous `@unit-partial`.

## 3. Unités

| Fichier (`tests/mwshc/units/`) | Première adresse nouvelle | Fonctions | Octets | Build |
|---|---|---:|---:|---|
| `unit_8C15838C.cpp` | 8C15838C | 29 | 2 136 | r3ide |
| `TObjVoloptShutter.cpp` | 8C15B374 | 5 | 416 | mars |
| `unit_8C16C328.cpp` (complétée) | 8C16C658 | 1 (+3 lignes) | 96 | r3ide |
| `quest.cpp` | 8C177AE0 | 10 | 812 | mars |
| `photon.cpp` | 8C184F7C | 12 | 950 | r3 |
| `TBoss2LaserLight.cpp` | 8C186020 | 5 | 460 | mars |
| `darkfalz_8C1AE754.cpp` | 8C1AE754 | 7 | 706 | r3ide |
| `TObjBoss2Dust.cpp` | 8C1B0C88 | 5 | 606 | r3ide |
| `TOCakeshopCave01.cpp` | 8C1BFAC4 | 4 | 616 | r3ide |
| `TOLightMachine01.cpp` (partielle) | 8C1C083C | 2 | 234 | mars |
| `TItemEffBringer.cpp` | 8C1C5974 | 4 | 544 | r3ide |
| `item_8C1C7A10.cpp` | 8C1C7A10 | 6 | 540 | mars |
| `guild_card.cpp` | 8C1DCBB8 | 13 | 796 | mars, `-O2` |
| `TOButterflyDF.cpp` | 8C1DE448 | 3 | 354 | mars |
| `TWindowPartNumber.cpp` | 8C1E6150 | 10 | 704 | r3ide |
| `TWindowSubComCardList.cpp` | 8C207378 | 8 | 666 | r3ide |
| `unit_8C20780C.cpp` | 8C20780C | 8 | 1 152 | r3ide |
| `unit_8C20A8FC.cpp` | 8C20A914 | 8 | 596 | r3ide |
| `gap_8C21C85C.cpp` | 8C21C85C | 17 | 922 | mars |
| `TWindowSubShortCutList.cpp` (partielle) | 8C21CD3C | 5 | 404 | r3ide |
| `TWindowTimer.cpp` | 8C21E1CC | 10 | 750 | r3ide |
| `unit_8C21F8E8.cpp` (complétée) | 8C21F9D8 | 2 | 66 | r3ide |
| `TItemTimerEvent.cpp` | 8C223B64 | 14 | 794 | mars |
| `str_prime_prs.cpp` (partielle) | 8C23D680 | 12 | 854 | mars |
| `battle_rules.cpp` | 8C2444F8 | 45 | 958 | r3ide |
| `TItemWpnDevilCane.cpp` (complétée) | 8C246C5C | 4 | 536 | r3ide |
| `TItemWpnRikoSlicer.cpp` (complétée) | 8C24AAB4 | 1 | 76 | mars |

## 4. Recettes notables

Les détails sont dans les hypothèses des fichiers.

- **Appel libre contre méthode (P2.25)** : slot 57 de `TItemWpnRikoSlicer`.
  - `FUN_8c075040()` appelée comme méthode transmet `this` ; le littéral de 8C4794F0 passe alors
    après `sts.l pr`.
  - Déclarée libre (`weapon_draw_push_render_state()`, signature `void(void)`), elle donne l'image.
- **Décodeur d'opcode (P2.30)** : `quest_thread_execute` 8C16C658.
  - La paire de la table 8C3235C8 est `{décodeur, handler}`.
  - Le décodeur reçoit l'opcode dans r4 : 8C16C6F0 relit le handler à +4 de la même entrée.
  - `quest_opcodes[op].decode(op)` correspond.
  - Le blocage noté en phase 10 (« ordonnancement des globales ») était en fait un argument manquant.
- **Méthode qui ne lit pas `this` (P2.30)** : le compte des cartes de guilde (8C2075C4) relit `this`
  dans r4 avant l'appel. C'est une méthode.
- **Variable réutilisée (P8.32)** :
  - constructeur de `TWindowSubComCardList` : `long pages = count_used(); pages = …;` ;
  - `darkfalz_type*_is_active` : locales déclarées en tête ;
  - `boss2_dust_init_offsets` : `long a;` sorti de la boucle, compteur `for (long k …)`.
- **Lecture directe d'un u16 avec le plug-in (P5.5)** : `(c->corners[i] & 0xFF) != 0xFF` lève les
  deux fonctions de `unit_8C21F8E8` (phase 18).
- **`r3ide` lève des écarts d'ordonnancement**, sans autre changement :
  - délai du `jsr` dans `boss2_dust_init_offsets` ;
  - `battle_rules` (réinitialisation) ;
  - les fenêtres.
- **Écritures post-incrémentées** : `njRotateX(0, *r++)` et `njCalcPoint(0, &off[j], v++)` donnent
  l'ordre des pointeurs du contrôleur de poussière (8C1B0E58).
- **Compteur modulo** : `long c = g; if (++g >= 10) g = 0; slot = c;` (8C1B0F50).
- **Bornes (P7.28)** : `!(i >= 7)` et `pages <= 0`.
- **`#pragma auto_inline off` (P4.35)** : garde appelées `shortcut_text_passthrough`,
  `simple_mail_alloc_slot` et le désembrouillage.

## 5. Blocages

### Levés

- `symbol_chat_has_corner_object` 8C21F9D8 et `symbol_chat_count_corner_objects` 8C21FA68
  (phase 18).
- Slot 57 de `TItemWpnRikoSlicer` 8C24AAB4 (phase 15).
- `quest_thread_execute` 8C16C658 (phase 10).
- Constructeur et `run_task` de `TItemEffDevilCane` (fichier `TItemWpnDevilCane.cpp`).

### Restants

Ils sont ajoutés ou mis à jour au §9 de [45](45-codegen-patterns.md).

- **`TWindowSubShortCutList_create` 8C21CE58** : registres r11/r12/r13 permutés pour la page, le
  résultat et le sélecteur.
  - Essais : types, locales, variable réutilisée, trois builds. Distance 41.
- **`serial_char_descramble` 8C23D98C** : famille `__ctype_map` de la phase 22.
- **Constructeur 8C1C05A8 de `TOLightMachine01`** : distance 22 avec `r3ide`, registres r1/r3/r4.
- **Chargement 8C1C0780 de `TOLightMachine01`** : r3/r4 permutés, comme
  `TOBarrierEnergy01_load_assets`.
- **`battle_param_load` 8C179A10** : distance ramenée de 63 à 38.
  - Forme : `(char *)(buf + K) + d * taille`, locales déclarées puis affectées.
  - Reste : l'ordre de la première adresse et le registre du troisième produit.
- **Slot 42 de `TItemObjMoonAtomizer` 8C259210** : `add #4 ; mov.w @r0,r5` contre
  `mov.w @(4,r0),r0`. Distance 11.
- **Retentés sans succès**, distances inchangées :
  - `draw_network_wait_indicator` 8C228584 (arguments des appels 3 et 4) ;
  - `TObjCityElevator::render` (`bf ; bra ; nop`) ;
  - `TWindowChatSymbol::render` (distance 20 avec `r3ide`) ;
  - `TItemEffFlame::run_task` (adresses de y et z, distance 43).

## 6. Impasses

- `TWindowSubShortCutList_create` : `cur %= 4`, `first /= 4` et `cur = page` en tête. Aucune
  variante ne change la permutation.
- `draw_network_wait_indicator` :
  - constantes écrites en sommes (`390 - 25`) ;
  - couleur signée ;
  - `-O1`, `-O2`, `-O3` ;
  - forme `!= -1`.
- `TItemEffFlame::run_task` :
  - pointeur `float *v` ;
  - inline `frand` ;
  - temporaire `r` ;
  - vecteur de décalage.
- `battle_param_load` : structure du fichier (`BPFile`, tableaux par difficulté). Distance 52, pire.

## 7. Points pour l'agent principal

- Les fichiers modifiés hors création sont tous dans la plage et déjà suivis :
  `TItemWpnDevilCane.cpp`, `TItemWpnRikoSlicer.cpp`, `unit_8C16C328.cpp`, `unit_8C21F8E8.cpp`.
- `unit_8C16C328.cpp` : 3 fonctions de la phase 11 n'avaient pas de ligne dans `proofs.csv`. Elles en
  ont une maintenant, avec la mention de la phase 23.
- `TItemWpnRikoSlicer.cpp` déclare un second nom pour 8C075040 (`weapon_draw_push_render_state`,
  libre, `void(void)`). Il est conforme à `symbols/signatures.csv`. `include/item_weapon.h` garde la
  forme méthode `vt8C26E5CC::FUN_8c075040`.
- Signatures à corriger d'après les preuves :
  - les décodeurs `qop_getargs_*` prennent l'opcode (`long op`) ;
  - 8C2075C4 est une méthode de `TWindowSubComCardList`.
- La part de l'US2 reste sous 18 000 octets de 256 octets. Pistes pour compléter : `battle_param_load`
  (distance 38) ou le slot 42 de `TItemObjMoonAtomizer` (distance 11).

## 8. Échantillon de contrôle (graine 2026)

`random.seed(2026); random.sample(lignes de proofs.csv citant ce document, 20)`. Chaque fonction est
recomparée par `mw_compare.py` : 20/20 MATCH.

| Adresse | Fonction | Fichier | Résultat |
|---|---|---|---|
| 8C15B42C | TObjVoloptShutter_run_task | TObjVoloptShutter.cpp | MATCH |
| 8C1C083C | TOLightMachine01_render | TOLightMachine01.cpp | MATCH |
| 8C207904 | mag_stats_add_def | unit_8C20780C.cpp | MATCH |
| 8C2448A4 | battle_rules_get_lives | battle_rules.cpp | MATCH |
| 8C207AFC | mag_stats_add_mind | unit_8C20780C.cpp | MATCH |
| 8C21E1CC | TWindowTimer_run_task | TWindowTimer.cpp | MATCH |
| 8C244708 | battle_rules_set_death_tech_level_up | battle_rules.cpp | MATCH |
| 8C158D1C | item_drop_enemy_item_in_area | unit_8C15838C.cpp | MATCH |
| 8C24476C | battle_rules_get_trap_mode | battle_rules.cpp | MATCH |
| 8C1851E8 | photon_blast_find_blasting_teammate | photon.cpp | MATCH |
| 8C24479C | battle_rules_get_drop_weapon | battle_rules.cpp | MATCH |
| 8C21CBAC | chat_shortcut_is_set | gap_8C21C85C.cpp | MATCH |
| 8C21CCB4 | chat_send_text | gap_8C21C85C.cpp | MATCH |
| 8C20AB64 | simple_mail_store_received | unit_8C20A8FC.cpp | MATCH |
| 8C1DE58C | TOButterflyDF_load_assets | TOButterflyDF.cpp | MATCH |
| 8C23D96C | serial_prime_table_release | str_prime_prs.cpp | MATCH |
| 8C21C8E8 | darkfalz_drain_player_hp | gap_8C21C85C.cpp | MATCH |
| 8C20AA9C | simple_mail_clear_new_flags | unit_8C20A8FC.cpp | MATCH |
| 8C2446B4 | battle_rules_set_hide_target_reticle | battle_rules.cpp | MATCH |
| 8C223D8C | TItemTimerFreezeBeam_on_tick | TItemTimerEvent.cpp | MATCH |

## 9. Fichiers touchés

- Créés, dans `tests/mwshc/units/` (23) : `TObjVoloptShutter.cpp`, `TBoss2LaserLight.cpp`,
  `item_8C1C7A10.cpp`, `TWindowPartNumber.cpp`, `TWindowSubShortCutList.cpp`, `TItemEffBringer.cpp`,
  `battle_rules.cpp`, `gap_8C21C85C.cpp`, `guild_card.cpp`, `quest.cpp`, `str_prime_prs.cpp`,
  `photon.cpp`, `unit_8C20780C.cpp`, `TOButterflyDF.cpp`, `TOLightMachine01.cpp`, `TWindowTimer.cpp`,
  `TItemTimerEvent.cpp`, `unit_8C15838C.cpp`, `unit_8C20A8FC.cpp`, `darkfalz_8C1AE754.cpp`,
  `TOCakeshopCave01.cpp`, `TObjBoss2Dust.cpp`, `TWindowSubComCardList.cpp`.
- Modifiés, dans `tests/mwshc/units/` (4) : `TItemWpnDevilCane.cpp`, `TItemWpnRikoSlicer.cpp`,
  `unit_8C16C328.cpp`, `unit_8C21F8E8.cpp`.
- Autres : `symbols/proofs.csv` (253 ajouts), `docs/45-codegen-patterns.md` (ajouts),
  `docs/102-units-16b.md` (nouveau).
