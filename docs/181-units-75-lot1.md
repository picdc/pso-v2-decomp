# Phase 78, lot 1 : TObjPlayer (8C01E5C0-8C02CC58, neuve)

Spec : `specs/077-units-94/`. Worktree `../wt/p78-1` (branche `phase78-units-1`).
Compilateur : `r3ide`, `-O4`. Aucun script Ghidra.

## Bilan

| Unité | Avant | Après | Nouvelles preuves | Gardées en `near` | Non tentées |
| --- | --- | --- | --- | --- | --- |
| TObjPlayer (8C01E5C0-8C02CC58) | 67/419 | 269/419 | 202 | 21 | 129 |

Total : 202 fonctions prouvées (`@addr`), toutes de 4 à 130 octets. Les 129 non tentées sont
surtout les grosses (plus de 130 octets : constructeurs 8C01E920 et 8C01EF50, mise à jour, rendu,
états, sauvegarde du personnage) et une dizaine de moyennes de la fin de l'unité (8C02A438 et
suivantes). `tools/run_proofs.sh` et `check_proofs_symbols.py -v` : voir « Contrôles ».

Fichier créé : `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` (`@unit-partial`, 202 `@confirms`,
21 lignes `// near`). Les fonctions déjà prouvées ailleurs (families_*.cpp, tobjplayer.cpp,
player_handlers.cpp, misc_small.cpp, player_o2.cpp) ne sont pas recopiées ; elles sont appelées
comme externes (`get_player_by_id` 8C021EF8, `TObjPlayer_get_equipped_item` 8C03B8A0…).

## Forme du fichier

- **Réglage d'unité** (P8.1060, nouveau) : `#pragma auto_inline off` et `#pragma inline_depth(2)`
  en tête. L'image appelle des fonctions courtes définies plus haut (8C026058, 8C026104,
  8C022BBC) ; les corps dépliés viennent d'aides `static inline` (`active_entry`, `palette_page`,
  `force_interaction_phase`, `clear_phase_request`, `active_palette` et ses prédicats).
- **Ordre** : fonctions dans l'ordre des adresses (le script de travail trie les blocs) ; types,
  externes et aides en tête, puis un bloc de déclarations des fonctions de l'unité appelées avant
  leur définition.
- **Classe** : `TObjPlayer : TObject` avec la macro `V(n)` (slots 17 `get_level`, 19 `snap_to`,
  64 `reset_state`, 76 `get_node_point`) et un bloc de champs à offsets commentés (`// +0x…`),
  rembourrage recalculé par le script. Sous-objets reconnus : configuration visuelle 0x50 octets
  en +0x7E4 (classe en +0x31, drapeaux de classe en +0x34), deux palettes d'actions de 9 mots en
  +0x4C0 (mot 0 = page, pages de 4 entrées en +4 et +0x14), bloc 0x418 (entrée active +0x3C,
  jauge de chaîne +0x40, entrées +0x48), traqueur de pièges +0x74C, historique de positions
  (+0x62C, 16 paires en +0x638).
- **Sous-commandes 6x** (P8.1063, nouveau) : constructeur inline plat qui écrit 0x1A / 1 puis les
  défauts propres à chaque forme (8, 12, 12 à -1, pièges, maintien, état).
- **Garde de la mémoire basse** 8C004000 : macro `CHECK_LOW_RAM_GUARD` (indice `short`, boucle
  infinie si un mot est non nul), même forme que `units/areas_8C1630BC.cpp`.
- **Joueur par identifiant** : aide `player_by_id` (0xFFFF puis `>= 12`), `local_player` pour
  `local_slot`.

Formes notables (voir docs/45) :

- `is_player_type(p, t)` inline (`movt`) pour tous les tests `player_type == t` des envois
  (`!p || !is_player_type(p, 2)`), de 8C0200EC, 8C02452C, 8C020D1C (P7.31 confirmé).
- `long remote = !local;` (P8.1061, nouveau) ; `long online = challenge_mode_ctrl != 0;` dans
  l'étage effectif (8C02C0C4, 8C02C100).
- `e = page + col; e->id` (P8.1062, nouveau) ; `page_entry(s, 0)` laisse `add #0,r0` (P8.14
  confirmé).
- `d[i] & 0xFF` sur `signed char` (P8.1064, nouveau).
- Locales déclarées en tête dans l'ordre des registres (P8.406 confirmé : 8C023F00, 8C02A94C,
  8C027CD4, 8C027B20 ; puis 8C02C7F4, 8C02B9E4, 8C027614, 8C027998, repris après le premier
  passage : `long i;` puis le joueur courant, avant le pointeur de tableau).
- Branches : condition inverse en premier pour le chemin de l'image (8C02A980, 8C02C30C,
  8C021FCC, 8C023A44, 8C01E888 `if (kind != -1) … else switch`).
- `area_dispatch` 8C4809C0 est un objet (adresse passée), `char_file_part1` 8C4EC4E0 un pointeur,
  `player_motion_data` 8C42D830 un `void **`.
- Chaîne `"j_levelup.adx"` : pool 8C2F3014 + 45 (`add #45` dans le délai du `jsr`).

## Impasses (21 `near`)

Chaque ligne : forme gardée dans le fichier, écart restant, essais.

- **8C021E84 `sub6x20_handler`** : 4 octets, ordre `mov r4,r14` / `sts.l pr` du prologue.
  Essais : ordre des locales `p` / `ok`.
- **8C022388 `sub6x25_handler`** : r13/r14 inversés (commande et joueur). Essais : `p` déclaré
  avant `id`, puis après, toutes les locales en tête.
- **8C0236B0 `sub6x83_handler`** : r5/r6/r7 permutés pour les trois drapeaux. Essai : ordre de
  déclaration des drapeaux tiré du code.
- **8C0243EC, 8C02445C `player_find_item_id_by_*`** : l'image place le chemin `-1` avant la lecture
  de `item_id`. Essais : `if (it) return id; return -1;`, `if (!it) return -1; else …`, variable
  de résultat.
- **8C02452C `player_swap_inventory_items`** : `bf ; bra` pour le test `b != -1`. Essais : condition
  unique, `if (b == -1) return;` imbriqué.
- **8C024840 `player_record_position_history`** : ordre des adresses de l'historique (72 octets).
  Un seul essai.
- **8C025764 `s16_add_clamped`** : registre de la somme (r0 contre r1/r3). Essais : `over` déclaré
  en tête ; permute.py (5 octets, variante rejetée).
- **8C025F7C `player_get_active_palette_set`** : l'image recalcule `&entries[active]` avec
  `add #72` et un booléen `subc`. Non repris avec l'aide `uses_alt`.
- **8C026144 `player_palette_set_entry`** : cinquième et sixième arguments sur la pile, ordre des
  écritures. Essais : indexé puis pointeur avancé.
- **8C0263A4 `player_lock_on_find_target_entry`** : registres de l'entrée et du compteur.
  Essais : trois ordres de déclaration.
- **8C02668C `player_mark_motion_table_entries`** : l'image garde l'adresse de chaque ligne de la
  table 8C2F2D38 dans un littéral ; notre forme prend la base + 120. Essai : tableau `[][15]`.
- **8C026934 `player_is_outside_hold_area`** : base +0x6B0 de la zone de maintien dans l'image.
  Essai : `is_busy` inline.
- **8C027138 `local_player_get_lock_on_target_id`** : fin (13 octets) : retours `0xFFFF`.
- **8C0277BC `TObjPlayer_charge_photon_blast`** : chaîne de conditions. Un essai.
- **8C027C80 `char_palette_init_defaults`** : l'image avance deux pointeurs (+4, +0x14). Essais :
  octets indexés, deux pointeurs `PalEntry`.
- **8C027F48** : le joueur reste en r0 après la recherche ; notre forme le sauve en r13.
- **8C028430 `inventory_copy_items`** : extension des octets copiés. Un essai.
- **8C028E74 `player_can_use_palette_recovery_item`** : fin (aides `has_window_lock` /
  `actions_enabled`).
- **8C029A48 `player_get_display_stats`** : pool de littéraux décalé d'un mot.
- **8C02C148 `TObjPlayer_is_in_current_area`** : opérandes de `cmp/eq` (2 octets). Essais : deux
  ordres ; permute.py.

## permute.py

Trois recherches (`--jobs 2 --max-minutes 3`), aucune correspondance nouvelle :

- 8C025764 `s16_add_clamped` : 15 → 5 octets en 2 620 essais, par une variante absurde (lecture
  de `over` avant son affectation) : rejetée.
- 8C02C148 `TObjPlayer_is_in_current_area` : 2 octets au départ, 2 après 2 390 essais.
- 8C02B9E4 `count_players` : lancée après la reprise à la main (`long i;` en tête, P8.406), la
  forme de départ correspondait déjà.

## Points à vérifier par l'agent principal

- Le réglage `auto_inline off` + `inline_depth(2)` en tête (P8.1060) vaut pour tout le fichier ;
  les futures preuves de l'unité doivent le garder.
- Les champs ajoutés au joueur (bloc 0x418, palettes, configuration visuelle, pièges, maintien)
  sont nommés par leur rôle dans le code ; aucun ne vient des dumps. `symbols/proofs.csv` n'est
  pas mis à jour ici.
- Noms d'`@addr` identiques à `symbols/functions.csv` (préfixe `_` des symboles `extern "C"`).
- La table 8C2EF440 (inventaires par classe) et le pool 8C2F3014 n'ont pas de nom dans
  `globals.csv` : noms de position dans la preuve.

## Contrôles

- `tools/run_proofs.sh` complet (worktree, version finale) : 1 222 fichiers, 0 échec, 0 erreur ;
  12 267 fonctions identiques à l'octet ; `units/TObjPlayer_8C01E5C0.cpp` 202/202.
- `python3 tools/check_proofs_symbols.py -v` : 12 228 fonctions prouvées lues, 0 contradiction (il
  lit `symbols/proofs.csv`, non mis à jour ici : les nouvelles preuves n'y entrent qu'à
  l'intégration).

## Auto-contrôle (graine 2026)

20 preuves tirées au hasard (`random.seed(2026)`, `random.sample` sur les 202 `@addr` triés) : pour
chacune, `MATCH` dans la sortie de `mw_compare.py`, nom identique à `functions.csv`, adresse dans
l'unité, ligne `@confirms` présente. Résultat : **20 / 20** (8C021C4C, 8C025FCC, 8C027D54,
8C028814, 8C02A70C, 8C020DBC, 8C024260, 8C029B3C, 8C029FA4, 8C02935C, 8C026E24, 8C02CC30,
8C02947C, 8C029294, 8C02C100, 8C02C984, 8C02C714, 8C027CD4, 8C02C320, 8C02C7F4).
