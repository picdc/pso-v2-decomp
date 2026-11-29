# Phase 78, lot 2 : unité TObjWarpBoss_8C1E7C88

Plage 8C1E7C88-8C1F17D0 (283 fonctions). Avant le lot : 66 prouvées ailleurs (families_p9, p12, p14,
player_handlers.cpp), 217 manques. Fichier créé : `tests/mwshc/units/TObjWarpBoss_8C1E7C88.cpp`
(`@unit-partial`, `// @compiler r3ide`, `-O4`, `#pragma inline_depth(8)`).

## Bilan

- **159 fonctions nouvelles prouvées** (MATCH), 66 + 159 = **225/283**. Restent 58 manques, listés
  dans l'en-tête `@unit-partial`.
- Aucune fonction déjà prouvée n'est recopiée.
- Patterns versés dans docs/45 : **P8.1080 à P8.1085** (P8.1085 observé, non prouvé).
- `symbols/proofs.csv` non modifié (consigne).

## Classes de la plage

1. **TObjWarpBoss** (vtable 8C283484, base TObjAreaWarp 8C2705E0) : 8C1E7C88-8C1E92F4. Prouvés :
   destructeur, `run_task`, `render`, `dispatch_state` (table de 5 états), `state_wait_switch`,
   `hold_player`, `all_players_in_range`, `local_player_if_within_dist_xz`,
   `get_local_player_in_range`, `online_link_error`, `bosswarp_option_is_disabled`, 6x6A (envoi et
   gestionnaire). Le menu (8C1E8328, 8C1E8890, 8C1E86E4…), les états de téléportation et le chargement
   des modèles restent à faire.
2. **Phases du joueur** (TObjPlayer, répartiteur 8C1E92F4) : 8C1E92F4-8C1F17D0. Chaque phase a un
   gestionnaire `switch (ev)` 0..8 ; ses blocs suivent l'ordre source 7, 2, 3, 8, 5, 0, 1, 6
   (check_interrupts, handle_input, local_update, remote_update, send, enter, update, leave ; P7.13).
   Les 21 gestionnaires de 106 octets sont générés depuis le pool de littéraux ; celui de
   set_position (114 octets) a des cas vides 7, 2, 8 et déroule deux étapes de la phase warp.
   Plage joueur : les dumps sont patchés (newserv) ; aucun nom ni type n'en est tiré. Les noms des
   fonctions viennent de `symbols/functions.csv`, les champs sont nommés par leur décalage, sauf ceux
   que le code impose (`id` +0x20, `pos` +0x3C, `vel` +0x318, `attack` +0x754, sous-objet +0x418).

## Réglages trouvés

- Fonctions définies plus haut dans le fichier : déroulées par `-O4` (stand_motion, warp_local_update,
  warp_leave, local_player_if_within, free_to_act, flags34). `player_send_set_position_6x3F`
  (8C1E96D4) est écrite **en fin de fichier**, sinon elle se déroule dans ses appelants (P8.1001).
  Attention si l'on prouve 8C1ECE98 (`player_tech_cast_conditions_met`) : elle se déroulera dans
  8C1ED378 ; la placer en fin de fichier.
- `get_effective_floor` reçoit le joueur en r4 (signature `void` dans signatures.csv) : déclaré
  `(TObjPlayer *)` pour 8C1E96D4. Point à vérifier.
- Gestionnaires dont la commande est en r14 : paramètre `void *` converti (P8.1080).
- Rangées de tables de motions : symboles séparés (P8.1082) ; adresses 8C2F2D56, 8C2F2D74,
  8C2F2DB0, 8C2F2E8A, 8C2F2EA8, 8C2F2EC6, 8C2F2EE4, 8C2F2F3E, 8C2F2F5C (rangées de
  `player_motion_ids_a/b`) et 8C2F2D30 (deux pointeurs de rangée).
- Prédicats inline : `flag_set` (subc), `id_is_local`/`id_is_remote` (6x53, 6x4D), `is_state2`,
  `is_local`. Copie de structure 4 octets pour 6x4D (`DeathFlags`).
- Effacement du bit 0 par `(x >> 1) << 1` sur `unsigned long` (+0x7E0).
- Tâche `TQuestKillPlayerTask` (8C1EFAD8) : `new` avec constructeur inline (`operator new` de
  tobject.h).

## Impasses (formes essayées)

- **8C1EAADC, 8C1EBDB4** (attack1/attack2 local_update) : test `mov r4,r0 ; add #12,r0 ; mov.l @r0`.
  Essayé : inline libre, membre, par pointeur, sous-structure à méthode : toujours `mov.l @(12,r4)`.
  `permute.py` (3 min, 3 001 essais) : 114 octets, sans progrès (P8.1085).
- **8C1EC268** (attack3 local_update) : avec un pointeur local la partie du test passe, mais
  `player_get_stand_motion` déroulé met son résultat en r5 au lieu de r4 (une constante 0xF0 hissée
  en plus). Formes `if` imbriqué et `return` anticipé : même écart.
- **8C1E9090** (TObjWarpBoss::close_windows) : `mov.w @r0,r3 ; shlr r3 ; shll r3` sur le u16 +0x20 de
  `window_ctrl`. `unsigned short` donne `extu.w ; shar` ; `short` + `(unsigned long)` donne un
  `exts.w` de trop ; champ de bits : accès octet (`mov.b`).
- **8C1E8218** (editor_apply_params) : chaînes `"<- NEXT STAGE No."` à base 8C337BC8 + 0xE9 (pool de
  chaînes de l'unité) ; le décalage dépend de toutes les chaînes précédentes (noms de fichiers de
  8C1E7C88 et nom du constructeur). Non tenté avant le chargement des modèles.
- **8C1ED4DC** (6x33) : `__construct_array` de 11 cibles sur la pile. Non tenté.
- Grosses fonctions non tentées (> 200 octets) : menu du boss, 8C1EB5B0 (786), 8C1ED880, 8C1EDC54…

## permute.py

Un appel : 8C1EAADC, `--jobs 2 --max-minutes 3` : aucun gain (114 octets).

## Points à vérifier par l'agent principal

- `@sym` locaux ajoutés pour des adresses sans nom (rangées de tables, `name_8C32FA48`,
  `warp_boss_texlist_8C4F3C58/5C`, `stand_motion_tables_8C2F2D30`) : vérifier qu'ils ne créent pas
  de conflit dans `check_proofs_symbols.py` lors de l'intégration.
- `get_effective_floor` (8C02C0C4) : paramètre `TObjPlayer *` vu par le code (r4 posé avant l'appel).
- `player_tech_cast_conditions_met` prend un `long` (exts.w à l'appel, 8C1ED378).
- `TObjPlayer` slot 10 (vtable +0x30) rend un pointeur passé à `player_spawn_hit_particle`.
- TObjWarpBoss : `warp_flags` +0x10C est signé (comparaisons `exts.w`), `model` +0x100 et `motion`
  +0x104 (NjsMotion, `nbFrame` +4 converti en non signé).

## Auto-contrôle (graine 2026)

20 fonctions tirées au hasard parmi les 159 : 20/20 MATCH (mw_compare) et nom `@addr` conforme à
functions.csv (le destructeur porte le nom décoré `__dt__12TObjWarpBossFv`, fonction
`TObjWarpBoss_dtor`).

## Usage

Environ 200 appels d'outils ; un appel de permute.py. Brouillon dans le dossier scratch-2 du lot.
