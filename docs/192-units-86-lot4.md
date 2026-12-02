# Phase 89, lot 4 : unités mwshc (TItemMag, TObjWarpBoss, …)

Sous-agent du lot 4 (spec `specs/088-mix-6/`, patterns P8.1760 à P8.1779). Le travail a été
interrompu par la limite d'usage puis repris ; le bilan ci-dessous est final.

## 1. Bilan

| Unité | Avant | Après | Fonctions ajoutées | Octets |
|---|---|---|---|---|
| TItemMag | 51/55 | 53/55 | 8C07EDF0 `mag_evolve_level50_by_stats` (1 208), 8C07F400 `mag_load_model_data` (1 332) | 2 540 |
| TObjWarpBoss_8C1E7C88 | 263/283 | 267/283 | 8C1E8328 `TObjWarpBoss_open_menu` (956), 8C1E8C1C `state_single_warp` (240), 8C1E8D0C `show_battle_in_progress` (600), 8C1E9090 `close_windows` (188) | 1 984 |
| TWindowSubComCard | 32/34 | 32/34 | aucune | 0 |
| TObjEneMe1Canadin, TBoss2DeRolLe, TWindowDD | — | inchangées | aucune (non tentées, voir §4) | 0 |

Total : 6 fonctions, 4 524 octets. Deux nouvelles `near` : 8C07E398 (18 octets) et 8C1ED190
(24 octets). Aucune unité complète.

`tools/run_proofs.sh` : 1 311 fichiers, 0 échec, 13 898 fonctions identiques.
`check_proofs_symbols.py -v` : 0 contradiction.

## 2. Par unité

### TItemMag (`tests/mwshc/units/TItemMag.cpp`)

- **8C07EDF0** `mag_evolve_level50_by_stats` : arbre de décision (classe, statistiques dominantes,
  parité de l'identifiant de section). Comparaisons écrites `b <= a` (l'image charge l'opérande de
  droite d'abord) et `def <= 44` (`mov #44 ; cmp/ge`). Définie avant ses appelés par `jsr` (P8.420).
- **8C07F400** `mag_load_model_data` : modèles de l'objet (+0x28 texlist, +0x1C8 mouvement,
  +0x1D4 modèle équipé), couleur (`rand`), deux sous-objets `new TItemMagSub(owner, m)` (0xEC),
  données d'édition (+0x74, couleur de 16 octets en +0xBC, `switch` du stade), palettes (+0xD0,
  +0xD8, `0xE0` si absente), effet de croissance `new TItemMagGrowEff(tl_06, sub)`. Réglages :
  `long c = *subs2[i]` (rangé en pile), second compteur `j` et `pal` déclaré avant `pr` (P8.79),
  aide inline `set_model` (paramètres évalués de droite à gauche), pointeur `s` déclaré puis affecté
  (P8.1760, trouvé par `permute.py`).
- **8C07E398** `mag_check_activation_triggers` : **near, 18 octets**. Masque `signed char` des
  déclencheurs (r13), `inline_depth(4)` local (sinon `in_challenge_mode` et les aides restent en
  `jsr`), `f_0220` passé en `short`. Écart : `kind` en r11 au lieu de r13 dans les branches 2 à 4
  (la première correspond avec `long kind` déclaré en tête).
- 8C07E128 : near connue, non reprise.

### TObjWarpBoss_8C1E7C88

- **8C1E9090** `close_windows` : l'impasse de docs/181 (`shlr ; shll`) est levée : `w->flags &= ~1`
  sur le `short` correspond (P8.1762). Placée après ses appelants.
- **8C1E8C1C** `state_single_warp` : `switch` (-1, 0, 1, 2), slot virtuel +0x54 (`v19(p)`, ajouté à
  TObjAreaWarp), minuterie +0x1AC. Correspond au premier essai.
- **8C1E8D0C** `show_battle_in_progress` : aides inline `warp_block_windows` /
  `warp_unblock_windows` ; `case -1` écrit en dernier (le bloc suit les autres dans l'image).
- **8C1E8328** `TObjWarpBoss_open_menu` : `switch (state)`, rectangle oui/non copié depuis
  8C337BC0 (`extern` + `@sym`), boîte à cocher et deux boucles à compteurs propres.
  `bosswarp_option_is_disabled` reçoit désormais le `TObjWarpBoss` : l'image ne recharge `r4` qu'au
  second appel (la fonction 8C1E9240 reste prouvée).
- **8C1ED190** `sub6x48_handler` : **near, 24 octets** (P8.1761 pour la validation). L'image étend
  `tech` dans r0 (`exts.w r12,r0 ; mov r0,r12`), notre mwshc fait `exts.w r12,r12`.

### TWindowSubComCard

- 8C1D49F4 : impasse connue (docs/174, ne correspond que sous `opt_propagation off`), non reprise.
- 8C1D2C04 `run_task` (3 418 octets, 732 lignes Ghidra, environ 50 états) : non tenté, faute
  d'usage ; l'unité ne pouvait de toute façon pas être complète.

## 3. Impasses et formes essayées

| Adresse | Écart | Formes essayées |
|---|---|---|
| 8C07E398 | 18 octets (r11/r13) | inline à paramètre, aide indexée `(&on_pb_full_effect)[k]`, `kind` de tête `long`/`int`/`unsigned long`/`unsigned char`/`short`, `kind` après `max_hp`, `kind` de bloc, retours anticipés, types de `mask` (`char`, `long`, `unsigned char`, `short`) |
| 8C1ED190 | 24 octets (`exts.w` dans r0) | `long t = tech`, `switch ((long)tech)`, `switch ((int)tech)`, aide inline à paramètres `short`/`long` ; ordres des drapeaux de validation (résolus, P8.1761) |

## 4. Non tentées

- TObjEneMe1Canadin `state_discharge_attack` (1 934), `state_chase` (2 276), TBoss2DeRolLe
  constructeur 8C143A54 (1 814) : non tentés (usage).
- TObjWarpBoss : 8C1EB5B0 (786, appels virtuels multiples et P8.1085), 8C1ED880 (526, boucle à
  `break` et appels morts dans l'export) : lus, non écrits. Les autres manquantes sont des `near`
  connues (docs/182, docs/184).
- TWindowDD : `build_text_es/de/fr` font en réalité 1 à 4 Ko (tailles de functions.csv fausses) ;
  `data_load` (chaînes du pool, tailles réelles plus grandes) ; `draw_texture` et
  `update_player_words` sont des `near` de docs/181.

## 5. permute.py

| Adresse | Essais | Résultat |
|---|---|---|
| 8C07E398 | 3 001 (172 s) | 18 octets, sans gain |
| 8C07F400 | 60 | **MATCH** (déclaration séparée, P8.1760) ; forme relue et intégrée |
| 8C1ED190 | 1 922 (180 s) | 24 octets, sans gain |

## 6. Patterns (docs/45)

- P8.1760 pointeur local déclaré sans initialiseur puis affecté (prouvé, 8C07F400).
- P8.1761 chaîne de validation à drapeaux : `long a, r; r = 0; a = 0;` (essai, 8C1ED190).
- P8.1762 `x &= ~1` sur un `short` de structure : `shlr ; shll` (prouvé ; lève l'impasse 8C1E9090
  de docs/181).

## 7. Points à vérifier

- `bosswarp_option_is_disabled` prend maintenant un paramètre `TObjWarpBoss *` inutilisé : à
  reporter dans symbols/signatures si l'agent principal l'accepte (le code de 8C1E9240 est inchangé).
- Champs nouveaux (à verser dans class-fields si utile) : TItemMag +0x28 texlist, +0x1C8
  equip_motion, +0x1D4 equip_model ; TItemMagSub +0x74..+0x7C, +0x84 anim_frame, +0x88 anim_end,
  +0xBC couleur, +0xD0/+0xD8 palettes, taille 0xEC ; joueur +0x198 max_hp (TItemMag) ; TObjWarpBoss
  +0x1AC minuterie ; paramètre de technique +0x38 (durée d'incantation).
- symbols/proofs.csv non mis à jour (consigne).

## 8. Auto-contrôle (graine 2026)

20 éléments tirés au hasard parmi 32 (adresses prouvées, `near`, champs, `@sym`, `@confirms`,
patterns) relus contre les fichiers : **20/20 conformes**.
