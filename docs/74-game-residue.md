# 74 — Reliquat des fonctions du jeu sans nom (phase 16, US3)

_2026-10-19. Suite de [58](58-analysis-names-8.md) et [59](59-bounds-units-names.md)._

## Résultat

| Mesure | Valeur |
|---|---|
| Candidats `FUN_` / `thunk_FUN_` du jeu (8C010000–8C280000, hors îlots `range:` de `source-layout.csv`) | **767** |
| dont sans aucun nom d'analyse au départ | 303 |
| dont avec un nom `speculative` (commentaire seulement) | 463 |
| dont avec un nom `probable` bloqué | 1 (8C010768, voir Points) |
| Noms produits (`build/p16-us3/names.csv`) | **325**, tous `probable` |
| — noms nouveaux sur des `FUN_` sans nom | 297 |
| — noms `speculative` promus (même nom : 18 ; renommés : 9) | 27 |
| — correction d'un nom existant (8C1C12F0) | 1 |
| `named_pct` attendu après fusion | 93,6 % → **95,1 %** (si les 324 `FUN_` sont appliqués) |
| Reliquat sans nom appliqué | 443 (classé plus bas) |

Objectif SC-003 : ≥ 250 noms du jeu (**324**) et `named_pct` ≥ 94,5 % (**95,1 %** attendu) :
**atteint**, sous réserve de la fusion.

Aucun nom `speculative` nouveau n'est produit : les candidats aux indices minces ont gardé leur nom
spéculatif existant (pas de ligne) ou restent sans nom.

## Pourquoi le réservoir n'était pas épuisé

[58](58-analysis-names-8.md) a déclaré le réservoir épuisé. Les 303 `FUN_` sans nom viennent
surtout des débuts ajoutés **après** la phase 13 par la règle `data` de `function_bounds.py`
(P1.10 : 407 débuts) : des fonctions sans appel direct, atteintes seulement par une table de
`.data`. Une lecture rapide (appelants, chaînes) n'y voit rien. Il faut lire la **table** : ses
colonnes, le partenaire de chaque entrée et la place dans l'unité.

## Méthode

Outils jetables (scratchpad, non versionnés) :

- `idx.py` : indexe l'export `build/decomp/*.c` (texte, taille), les appelants par nom et les mots
  32 bits de `baserom.bin` égaux à une adresse de fonction ;
- `dos.py` : dossier d'une fonction (corps sans commentaires, appelants avec la ligne d'appel,
  unité de `translation-units.csv`, trois voisins de chaque côté, nom d'analyse existant, et pour
  chaque référence de données les mots voisins de la table avec leur nom et qui pointe sur la
  base) ;
- `words.py` (dump d'une table), `dis.sh` (désassemblage), `classify.py` (classement du reste).

Aucun script Ghidra n'a tourné (copie `build/ghidra-p16-3` inutilisée).

Lecture : 26 lots de 30 dossiers, tous relus. Pour chaque nom `Classe_méthode` avec `this`, la
classe a été vérifiée sans fille dans `class-hierarchy.csv` (TBoss1Dragon, TObjDubParts,
TAdDrawLineCtrl, TObjWarnChime, TObjSoloPlayWin, TJudgmentSequence). Les `Classe_load_assets` /
`_release_assets` / `_create` sont des fonctions statiques sans `this` : la convention existante
du dépôt est suivie. Les ajusteurs de `this` (P4.25) ne portent **pas** de préfixe de classe.

## Tables lues

Une table de chargement est une suite de paires `{chargement, libération}` (indice pair /
impair). La table des modes est faite de triplets `{init, run, release}`.

| Table | Contenu | Utilisateurs |
|---|---|---|
| 8C2EECB0 | modes de jeu `{init, run, release}` (28 = 8C2EEE00) | `change_sequence` |
| 8C313BF0 / 8C31BC48 | ressources communes hors ligne / en ligne | `game_mode_online_init` (8C115174) |
| 8C31D7B0 | ressources de zone | `area_load_shared_assets` / `_release_` |
| 8C31D750 | ressources de la ville | `area_city_init` / `_release` |
| 8C2F7F78 .. 8C2F8C00 | objets par zone (13 tables, liste 8C2F8CA8) | chargement des objets |
| 8C2FA354, 8C2FA494 .. 8C2FA8A4 | PNJ et ennemis par zone (liste 8C2FA8F4) | chargement des ennemis |
| 8C3231DC | effets photon | `pm_mdl_load_assets` / `_release_assets` |
| 8C322A58 / 8C322A90 | système d'objets | `item_system_init` |
| 8C334B84 | modes frontaux | `frontend_mode_common_init` / `_release` |
| 8C314208, 8C34D3A8, 8C325248 | fin de partie, mode 32, test d'affichage (mode 19) | `game_mode_ending_*`, `game_mode_32_*`, `display_test_*` |
| 8C2FAA80 | éditeurs `{init, release, create}` | menu de debug |
| 8C3254F0 | actions des événements de set (par type +6) | `set_event_trigger` |
| 8C341DBC | tables de TItemDrop | ctor de TItemDrop |

Environ 240 noms viennent de ces tables, environ 85 d'une lecture directe (appelants, corps,
preuves).

## Familles de noms

| Famille | Noms | Exemples |
|---|---:|---|
| `X_load_assets` / `X_release_assets` (objets, ennemis, PNJ, photons) | 121 | `TObjEneShark_release_assets`, `npc_f00_load_assets`, `TPhotonPilla_release_assets` |
| autres chargements / libérations / remises à zéro | ~113 | `light_entries_load`, `weapon_random_table_load`, `item_drop_item_pt_load`, `fog_system_release` |
| talons vides `rts ; nop` nommés par leur colonne ou leur place miroir | 49 | `entity_ids_release_stub`, `volopt_phase1_release_battle_params_stub`, `pso_play_memory_check_release_stub` |
| modes de jeu | 8 | `game_mode_29_run`, `game_mode_30_init/run/release`, `game_mode_31_run`, `game_mode_32_run`, `game_mode_33_init`, `game_mode_34_init`, mode 19 = `display_test_*` |
| autres (lecture directe, preuves) | ~38 | `motion_key_interp_vec3_catmull_rom`, `npc_player_send_attack_combo_step`, `TAdDrawLineCtrl_spawn_line_tasks`, ajusteurs P4.25 |

Les **talons vides** : une fonction `rts ; nop` est nommée seulement si (a) elle occupe une colonne
d'une table dont le partenaire est nommé, ou (b) elle est appelée une seule fois par une libération,
à la place miroir d'une init placée juste avant elle dans l'image (P1.10, lecture). Les
13 libérations vides appariées à `check_low_memory_clear_*` (contrôle anti-modification de
8C004000, prouvé) sont nommées d'après l'écran dont le ctor les suit.

## Promotions et corrections

Promus de `speculative` à `probable` (preuve à l'octet ou indice décisif relu) :

- noms tirés des preuves `tests/mwshc` (`@addr`) : 8C267A98 `TObjWarnChime_scan_players`
  (était `_check_low_hp`), 8C26A838 `TObjSoloPlayWin_can_open`, 8C26A890 `_area_allows`, 8C188404
  `TJudgmentSequence_wait_ok`, 8C175CF4 `weapon_spawn_spread_shots`, 8C263470 / 8C2634E0 /
  8C2635F0 `item_name_buffer*`, 8C2238B8 / 8C223A20 `TItemLockCountCtrl_create_*_ctrl`,
  8C17BE60 / 8C17BF8C / 8C17C04C `display_test_init/loop/release` (unité prouvée ; init du mode
  19 et TDisplayTest_ctor), 8C17C094 `display_test_finish`, 8C1A67DC, 8C1A67A8 ;
- talons de libération en position miroir : 8C13AD80 (était `TBoss3Volopt_load_assets_stub` :
  c'est la **libération** de `volopt_phase1_load_battle_params`), 8C14240C, 8C1AB118, 8C165A9C,
  8C14BBD4, 8C104434, 8C0C7BF0 ;
- lecture : 8C037CD0 (rappel de nœud de TObjEneShark), 8C030DC4, 8C04BFA4, 8C0E90FC.

Correction : **8C1C12F0** `explosive_machine_release_uv_tables` → `city_air_car_release_assets`.
Elle libère les 5 tables 8C4F37B0 construites par 8C1C1168 (`city_air_car_load_assets`), son
partenaire dans la table de la ville 8C31D750 (indices 14 / 15), dans l'unité
TObjCityAirCar_Car.

## Reliquat classé (443)

| Raison | Nombre | Détail |
|---|---:|---|
| états d'ennemis et de boss : la phase est sûre, son sens non | 134 | TObjEneSlimeOne 13, TBoss1Dragon 12, TBoss2DeRolLe 10, TObjEnePanBARA 9, TObjEneBm5Wolf 8, TObjEneMe3Shinowa 7, TObjEnePanarms 7… |
| rôle partiel : nom spéculatif existant gardé (indice du mot du nom non décisif) | 288 | bataille 12, joueur 10, guilde 15, mode défi 9, photon 8, menu de départ 8, PNJ 7, IME 6… |
| talons vides sans colonne ni place miroir | 13 | sondes de debug de `csn*` (4), `debug_draw_*_stub` (3), talons d'édition (2), 8C011EEC, 8C051DEC / 8C051DF0, 8C07B5B4 |
| talons vides sans nom de classe possible | 3 | 8C26AE94 (classe anonyme vt8C28D304), 8C26B7DC / 8C26B7E0 (vt8C28D358) |
| indices insuffisants, sans nom | 3 | 8C1630B0 (écrit 8C4ECE40 ; corrigé en phase 17 : le compteur est lu par `item_id_from_set_or_new`, nommé `item_new_id_counter_reset`, [79]), 8C1A42B8 (test d'un octet du mag), 8C24286C (classe vt8C284570) |
| nom `probable` existant bloqué | 1 | 8C010768 `TSocket_get_read_ptr` (voir Points) |
| accesseur de 4 octets (setter dans le délai de `rts`) | 1 | 8C1698E8 `TPlyItem_set_field_20` |
| fragments mal bornés | **0** | aucun parmi les 767 (contrôles ci-dessous) |
| code mort | **0** | toute candidate a un appelant ou une référence (8C0A163C est dans le pool de `TCameraBehaiv_run_task`) |

Contrôle des bornes : recherche de `in_rN` / `unaff_` / `in_fr` / `halt_baddata` / tables de
saut non résolues dans les 767 corps, puis désassemblage des 7 cas. Tous ont un début propre :
prologue normal (8C06C5D8 : `fmov fr15,@-r15` d'abord, P1.2), feuilles (8C1C16F8 / 8C1C1704 :
accesseurs flottants `add r0,r4 ; rts ; fmov @r4,fr0`), appels virtuels terminaux `jmp @r0`
(8C151F7C, 8C1F1A00 : Ghidra croit à une table de saut), ou signature trop courte (8C0A163C,
8C262E34 : `in_r4`). `unaff_r13` de 8C267A98 est le drapeau non initialisé de la source d'origine
(preuve `TObjWarnChime.cpp`). Le seul fragment connu reste 8C04A718
(`TObjAction_receive_player_attack_tail`, [58](58-analysis-names-8.md)), déjà nommé, hors de ce
reliquat.

## Impasses

- Les 134 états de phase : sans chaîne ni table de noms, le mot du nom (« hover », « charge »…)
  reste une lecture de forme. Une table d'états à noms de débogage (P4.23) les lèverait ; aucune
  n'a été trouvée pour ces classes.
- 8C2214C4 : la preuve dit `_text_buf_init`, l'ancien lecteur `item_download_buffer_clear` ; le
  tampon 8C516740 (0x400) n'a pas de lecteur clair. Laissé spéculatif.
- Classes anonymes vt8C28D304, vt8C28D358, vt8C284570 : pas de nom de classe, donc pas de nom
  pour leurs talons.
- Les noms `game_mode_NN_*` gardent la convention numérique : le rôle des modes 29 (choix entre
  programme Dream Passport et séquence 0xD), 31 (sortie de l'entrée de série) et 33 / 34 (écrans
  frontaux) est noté, pas nommé.

## Points pour l'agent principal

1. **Fusion** : `build/p16-us3/names.csv` (325 lignes, par adresse, provenance `analysis`). 0
   collision de nom avec `functions.csv`, `function-names.csv`, `analysis-names.csv`,
   `method-names.csv`, `sdk-analysis-names.csv` (une collision trouvée et corrigée :
   `player_within_dist_sq_xz` → `any_player_within_dist_sq_xz` pour 8C1C1D64). Notes sans virgule.
2. **8C010768** : `TSocket_get_read_ptr` (`probable`) n'est pas appliqué car `method-names.csv`
   porte pour cette adresse `TSocket_packet_cursor` en `speculative` et
   `name_functions.py` saute toute adresse de `method-names.csv` (« méthode de method-names.csv »).
   Une entrée `speculative` ne devrait pas bloquer un nom `probable` ; à vérifier pour d'autres
   adresses.
3. **Noms de preuve non propagés** : des `@addr` de `tests/mwshc` portent un nom de méthode
   (`scan_players__13TObjWarnChime`…) que la règle de [69](69-proof-feedback-3.md) n'a pas repris
   pour des `FUN_` à nom spéculatif. Un balayage automatique (`@addr` → `Classe_méthode` si la
   classe est sans fille) en trouverait peut-être d'autres hors du jeu.
4. **Correction 8C1C12F0** à reporter dans la note de `docs/58` si elle cite
   `explosive_machine_release_uv_tables`.
5. **US4** : noms de classe pour vt8C28D304, vt8C28D358 (écrans frontaux) et vt8C284570 (unité
   TAreaClock).
6. 8C1C1D64 compare le mot +0x1B0 des joueurs à 0 avant la distance ; si ce champ est nommé un
   jour, la note sera à relire.

## Autocontrôle

Graine 2026, 20 lignes tirées de `names.csv` et relues contre le corps, la table et le
partenaire : 8C09D5B4, 8C165A9C, 8C219E54, 8C21E170, 8C08892C, 8C1219E4, 8C263DD0, 8C26A418,
8C23CD1C, 8C1AA82C, 8C2555BC, 8C23B488, 8C20A8FC, 8C26144C, 8C1C12F0, 8C132A58, 8C01D384,
8C267FA8, 8C083768, 8C08E12C. Résultat : **20/20**. Les parités pair / impair des colonnes ont été
vérifiées pour chaque table utilisée (premier couple connu : `quest_data_create_for_area` /
`_destroy` en tête des tables d'objets ; `text_system_init` / `language_resources_release` en
tête de 8C313BF0 ; `enemy_common_load_assets` / `_release_assets` en tête des tables d'ennemis ;
`item_drop_system_init` en tête de 8C322A58).

Patterns versés dans [45](45-codegen-patterns.md) : **P4.25** (ajusteur de `this` d'une base
secondaire, essai `tools/mwshc.sh` octet pour octet) ; **P1.10** complété (lecture des tables
appariées et des talons en position miroir).
