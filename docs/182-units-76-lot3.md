# Phase 79, lot 3 : TObjPlayer (suite, 8C01E5C0-8C02CC58)

Spec : `specs/078-units-96/`. Worktree `../wt/p79-3` (branche `phase79-units-3`).
Compilateur : `r3ide`, `-O4`. Aucun script Ghidra. Réglage d'unité gardé : `#pragma auto_inline
off` et `#pragma inline_depth(2)` en tête (P8.1060).

Point d'étape : travail arrêté par économie d'usage, pas par la limite. Il reste environ
75 fonctions jamais tentées, surtout grosses (voir « Reste »).

## Bilan

| Unité | Avant | Après | Nouvelles preuves | Impasses levées | Nouvelles `near` | `near` en tout |
| --- | --- | --- | --- | --- | --- | --- |
| TObjPlayer (8C01E5C0-8C02CC58) | 269/419 | 325/419 | 52 | 4 | 5 | 22 |

Le fichier `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` passe de 202 à 258 `@addr` (+56 : 52
fonctions jamais tentées et 4 impasses de la phase 78 levées). 56 lignes `@confirms` ajoutées.
`symbols/proofs.csv` n'est pas mis à jour.

### Fonctions prouvées (56)

- Moyennes de fin d'unité : 8C02A438 (envoi 6x24), 8C02A4C8 (6x24), 8C02A5A8 (envoi 6x2F),
  8C02A798, 8C02A87C (6x22/6x23), 8C02A80C (6x22), 8C02A9F8 (mouvement par phase), 8C02AD64
  (poupée d'évasion), 8C02AE70, 8C02AECC (matrices des nœuds), 8C02AF54, 8C02B014, 8C02B0EC,
  8C02B258, 8C02B818, 8C02BA08, 8C02BAD4, 8C02BF54, 8C02BFD8, 8C02C6C0, 8C02C728, 8C02C820,
  8C02C8A0, 8C02C930, 8C02C998, 8C02CA48, 8C02CAEC, 8C02CB40, 8C02CBB0.
- Autres : 8C01FA18 (destructeur), 8C020968, 8C020E38, 8C021054, 8C021DCC, 8C022CA0, 8C022CE0,
  8C022F5C, 8C02303C, 8C0233E8, 8C023BB4, 8C023C74, 8C023D38, 8C023E44, 8C0240F0, 8C02432C,
  8C024D9C, 8C025814, 8C0261F8, 8C027090, 8C028738, 8C028EF8, 8C0297BC.
- Impasses de la phase 78 levées : 8C021E84 (6x20), 8C022388 (6x25), 8C0236B0 (6x83) par le
  paramètre `void *` (P8.1080, P8.1182) ; 8C02668C par un symbole par ligne de table (P8.1181).

## Formes notables

- Gestionnaires 6x à `void *arg` (P8.1080) : commande en r14, joueur en r13.
- Une ligne de table = un `extern` (P8.1181) : `motion_row_8C2F2D74` … `motion_row_8C2F2F5C`
  (12 lignes des tables 8C2F2D38 et 8C2F2E30), `reset_vector_8C2F2FFC` (élément 2 de
  `TObjPlayer_reset_vector_table`). Noms de position, `@sym` à l'adresse exacte.
- Aide inline qui rend l'adresse d'un membre (P8.1180) : `step_effect`, `found_target`.
- Sous-commandes à constructeur dérivé (P8.1183) : `SubCreateItem` (6x2B), `SubPosAtSet` (6x3F).
- `sent_by_other` (P8.1184), borne `if … else if` (P8.1185), destructeur à nom C (P8.1186).
- `long r = 0; if (…) r = 1;` inline (`battle_mode_on`) et prédicats `!= 0` inline
  (`is_flag10_class`, `quest_active`, `in_field`, `is_stealthed`, `on_water`, `on_grass`) pour
  retrouver les `movt` et `subc` de l'image.
- Fonctions de table : `player_get_motion_for_phase` et `player_get_phase_motion` rendent `short`
  (pas d'extension après l'appel).
- `SYS_RTC_DATE` du SDK (10 octets avec `ageofmoon`) : cadre de 16 octets de 8C02CA48.

### Champs et types ajoutés (rôle tiré du code, aucun des dumps)

- `TObjPlayer` : `ground_probe` +0x94 (taille inconnue, passé à `csnVectorUnder`),
  `acting_player_id` +0xD4, `motion` +0x130, `lobby_arrow` +0x358, `teleport_angle_y` +0x390,
  `item_spare_flags_b` +0x3B4, `tech_level_cap` +0x3BC, `client_id_copy` +0x510, `step_fx`
  +0x540, `battle_scores` +0x714 (16 octets supposés), `battle_meseta_pickup` +0x724 ; slot 74
  `add_item` (+0x130).
- `ActionPalette` (+0x418) porté à 0x88 octets : `entries[12]` +0x48, `links[4]` +0x78.
- `TItem` : slots 19 `on_equip`, 34 `get_stack_count`, 37 `feed`. `TPlyItem` : `item_count`
  +0x20, `item_list` +0x1AC, `aux_task` +0x1B0, taille 0x1B4, constructeur. `TItemList` (0x24),
  `TLockOnEntry.flags`, `TLockOnCursor.candidates` +0x458, `TObjPlayerSet.pos` +0x3C et `angle`
  +0x64, `TLobbyArrow.color_index` +0x20, `TQuestKillPlayerTask` (+0x20 id, +0x24 rappel).

## Impasses (5 nouvelles `near`)

- **8C02A624 `sub6x2F_handler`** : l'image teste `ok` par `bf ; bra fin ; nop` avant le
  `switch` ; nos formes donnent `bt fin`. Essais : locales en tête, `if (!ok) return;`, deux
  retours anticipés, paramètres `short` (gardés : ils corrigent l'`exts.w`).
- **8C02C048 `player_battle_store_meseta_pickup`** : même `bf ; bra fin ; nop` sur le dernier
  `if (ok)`. Essais : booléen en ligne, aide inline `battle_mode_on`. permute.py : 53 → 27 octets.
- **8C0272D8 `local_player_can_interact`** : l'image place `return 0` avant `return 1`
  (7 octets). Essais : condition inversée, test final imbriqué. permute.py : 7 octets, sans gain.
- **8C0276C0 `player_clear_photon_chain_flags`** : constantes hissées dans d'autres registres
  (r8 = -16, r11 = 0x80000000) et double `extu.w` de l'identifiant (73 octets). Essais : accès
  direct, pointeurs `ActionPalette *`, identifiant local `unsigned short` puis `short` casté.
  La boucle relit `links[0].id` à chaque tour (lecture de l'image : constante).
- **8C023884 `sub6x2A_handler`** : ordre de chargement de `client_id` et du drapeau global
  (15 octets). Essais : trois ordres de déclaration des quatre booléens, `id` local (pire).

## permute.py

Deux recherches (`--jobs 2 --max-minutes 3`), aucune correspondance :

- 8C02C048 : 53 → 27 octets en 2 278 essais.
- 8C0272D8 : 7 → 7 octets en 2 252 essais.

## Reste (jamais tentées, ~75)

Constructeurs 8C01E920 et 8C01EF50, 8C01F4F0, mise à jour et rendu (8C021164, 8C02525C,
8C026B18, 8C028494, 8C02B2D8…), sauvegarde du personnage (8C027FF0, 8C027D68), états et
gestionnaires moyens (8C01FC94, 8C0220DC, 8C022D94, 8C021B50, 8C029900, 8C01E648, 8C02330C,
8C02B8F8, 8C02679C, 8C025020, 8C023950, 8C020300, 8C022E70, 8C0245B4, 8C029CF0…).

## Points à vérifier par l'agent principal

- Noms de position des lignes de table (`motion_row_8C2F….`, `reset_vector_8C2F2FFC`) : absents de
  `globals.csv` ; ce sont des sous-adresses de `player_motion_ids_a` / `_b` et de
  `TObjPlayer_reset_vector_table`.
- `TObjPlayer_vtable` (`@sym` 8C26C83C) et `__vt__20TQuestKillPlayerTask` (8C26CE4C) : noms de
  preuve, la vtable est connue dans `vtables.csv`.
- `SubCreateItem` (deux constructeurs) et la lecture de `links[0]` dans 8C0276C0 sont des
  hypothèses de forme, fondées sur les octets seulement.
- `player_send_change_hp` : paramètres renommés (`target`, `amount`) d'après le gestionnaire 6x2F.
- Le domaine du joueur a des dumps patchés : rien n'en a été tiré.

## Contrôles

- `tools/run_proofs.sh` complet (worktree, version finale) : 1 226 fichiers, 0 échec, 0 erreur ;
  12 669 fonctions identiques à l'octet ; `units/TObjPlayer_8C01E5C0.cpp`
  258/258.
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction (lit `symbols/proofs.csv`,
  non mis à jour ici).

## Auto-contrôle (graine 2026)

20 preuves nouvelles tirées au hasard (`random.seed(2026)`, `random.sample` sur les 56 `@addr`
nouveaux triés) : `MATCH` dans `mw_compare.py`, nom égal à `functions.csv` (préfixe `_`), ligne
`@confirms` présente, adresse dans l'unité. Résultat : **20 / 20** (8C022CA0, 8C025814,
8C02A87C, 8C02CAEC, 8C02B818, 8C022388, 8C023C74, 8C02B014, 8C02B0EC, 8C02AE70, 8C0297BC,
8C02AECC, 8C02C6C0, 8C02A80C, 8C02AF54, 8C02A4C8, 8C023D38, 8C01FA18, 8C021E84, 8C02CBB0).
