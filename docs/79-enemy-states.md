# 79 — États d'ennemis et de boss, noms spéculatifs promus (phase 17, US4)

_2026-10-19. Suite de [74](74-game-residue.md)._

## Résultat

| Mesure | Valeur |
|---|---|
| Lignes produites (`build/p17-us4/names.csv`) | **245**, toutes `probable`, provenance `analysis` |
| — états d'ennemis, de boss et d'objets (gestionnaires de phase ou d'état) | 104 |
| — autres noms spéculatifs promus (aides, rappels, fenêtres, bataille, défi…) | 135 |
| — noms repris d'une preuve `tests/mwshc` (`@addr`) ou corrigés par elle | 6 |
| dont renommages d'un nom spéculatif | 30 |
| dont adresses sans nom d'analyse au départ | 2 (8C1630B0, 8C1E9B8C) |
| fonctions `FUN_` nommées par la fusion | 244 (8C11E34C avait un nom de propagation) |
| `named_pct` attendu | 95,2 % → **96,4 %** (19 054 + 244 sur 20 019) |
| Échantillon (graine 2026) | **20/20** noms justes ; 1 note corrigée |

Objectif SC-004 (≥ 100 états nommés ou ≥ 100 noms promus ; `named_pct` ≥ 95,5 %) : **atteint**,
sous réserve de la fusion.

Format : celui de `symbols/analysis-names.csv` ; fusion **par adresse** (une ligne remplace la
ligne existante de même adresse). Notes sans virgule. Aucune collision de nom avec
`functions.csv`, `function-names.csv`, `analysis-names.csv`, `method-names.csv`,
`sdk-analysis-names.csv`. Aucune adresse n'est dans `method-names.csv` (pas de blocage du type
8C010768, [74] point 2).

## Règle de promotion

Un nom passe à `probable` seulement si deux indices indépendants concordent. Indices retenus :

1. **place dans une table d'états** : indice de phase dans `run_phase` (slot 93) ou dans un
   `dispatch_phase`, colonne entrée / mise à jour d'une table de pointeurs de membres (P4.16),
   nom de débogage d'une table P4.23 ;
2. **transitions écrites** : quel état mène à celui-ci, et vers lequel il sort ;
3. **motion jouée**, comparée à celle d'un état déjà nommé de la même classe (marche, vol, mort) ;
4. **son** : même SE qu'un état nommé, ou fichier ADX nommé (`draroar.adx`, `win.adx`) ;
5. **effets et objets créés** (`TObjEneBm3FlyNest_CarryFly`, `TTecResta`, `TObjDFYutai`…) ;
6. **déplacement** lu dans le code (vers la cible, recul, montée / descente, cercle) ;
7. **drapeaux** connus : `0x40000` non ciblable, `0x4000000` invincible, `0x800` mort ([42](42-slot-names.md)).

Pas d'analogie avec pso-gc : `../misc/pso-gc` ne contient aucun code de jeu (seulement les
bibliothèques Dolphin et MSL). Les noms viennent donc tous du code de l'image.

Classe du `this` : les états sont des méthodes de la classe qui porte le répartiteur
(`TObjEneMe3Shinowa_run_phase`, `TObjEneMe1Canadin_run_phase`, `TObjEnemyCustom_dispatch_phase`) ;
les filles (`TObjEneMe3ShinowaReal` / `Mirage`, `TObjEneMe1CanadinLeader`, filles de
`TObjEnemyCustom`) en héritent. `TObjEneBalClaw_update_bob` est appelée par le corps et la pince :
nom de la base commune. Aucun nom de fille n'a été posé sur une méthode de base (incident
TBoss2Mine1).

## Conventions de numérotation relevées

- **`TObjEnemyCustom` et ses filles** (NanoDrago, Dubchik, Gyaranzo, BalClaw, famille Volopt) :
  0 repos, 1 poursuite, 2 attaque, 3 attente, 4 recul, **5 mort**, 7 apparition (invincible
  `0x4000000`, `enemy_fade_start_appear`), 8 retour au point d'apparition. D'où
  `TObjEnemyCustom_state_dying` (ex `state_knockdown`) et les `state_appear` des filles.
- **Famille Volopt** : la phase 4 est le recul partout (Core, P01, Hiraisin, Monitor, P02) ; motion
  3 de recul. D'où `TBoss3VoloptCore_state_flinch` (ex `stagger`) et `TBoss3VoloptP01_state_flinch`
  (ex `hit`).
- **`TObjEneDD` (`run_phase`, slot 93)** : événement 0 image, 2 / 0xB décision du meneur, 3 fin, 4
  entrée, 9 script ; un gestionnaire peut servir plusieurs phases avec une constante (P4.27).

## Lots par classe (états)

| Classe | Lignes (états et aides de la classe) | Faits saillants |
|---|---:|---|
| TObjEneSlimeOne | 14 | caché (`0x40000`) → apparition → recherche → surgir / s'enfoncer (motions 9 / 10, même SE) ; état 11 = seule cible de `on_miss` (renommé `miss_react`) ; `update_trail_point` (ex `home_pull`) : point retardé lu par le dessin |
| TBoss1Dragon | 14 | motions partagées avec les états pilotés (0 debout, 1 marche) ; vol Y + 180 ; `draroar.adx` ; phases 0x24 / 0x25 lues : cercle de rayon 330 puis traversée de l'arène (renommées) ; `pick_sector_point` |
| TBoss2DeRolLe et tunnel | 10 | phase 2 = choix par la **manette 2** (`+0x3E8 = pad_system.pads + 1`) ; 0x1E = enfoncement de mort (marquée morte par run_task) ; bits 0x400 / 0x800 de 8C4EB100 = brouillard 0xB alterné puis rétabli (renommés `alt_fog_on/off`) ; 0x200 = fin du défilement et porte |
| TObjEnePanBARA | 12 | état 10 = **marche arrière** (vitesse −1) après l'attaque ; état 12 = attente à mi-PV avant `TTecResta` (ex `charge`) |
| TObjEnePanarms | 12 | aides de placement relues : milieu des deux moitiés, sol sur un segment, sol autour d'un point ; état 11 = fusion des moitiés |
| TObjEneBm5Wolf / Me3Shinowa | 9 | trainées de lame `TAttackTrace_reset` pour les attaques ; saut → réception (motion 8 commune) |
| Bm3Fly / Nest / Canadin / NanoDrago / Dubchik / Gyaranzo / BalClaw / Re4 / Re7 / Re2Flower | 33 | apparitions, poursuites, rotations (Berura), Bit qui monte / descend sur `request_cast` / `request_end_cast` |
| Volopt (Core, P01, Hiraisin, Monitor, P02) | 12 | secteurs hexagonaux ; Hiraisin se rétracte (inverse de l'apparition) |
| TBoss4 (Type1/2/3, Uro, DarkFalz) | 13 | 8C1BABD0 = mise à jour de l'entrée **`CAPTURE`** de la table nommée 8C333180 (P4.23) |
| Autres (CMCamera, WarpBoss, PlayerBattleCtrl, joueur) | 11 | `MODE_INIT` (nom de TObject), `win.adx` / `lose.adx` |

## Autres promotions (135)

Notes de phases antérieures relues et confrontées au corps : rappels de guilde, de consigne et
d'expert (messages et place dans le `ctor` de la fenêtre qui les pose), fenêtres de boutique,
menu de départ (`DRESSING ROOM`, `PSO______SYS`), programme Dream Passport (`maigo.bin`,
`*_dp.BIN`), sauvegardes VMU, caméra (mur, rotation au stick), verrouillage (cônes), bulles
`TWindowFukidasi`, navigation des PNJ, photon blast (liste, jauge), mode défi (`cmode_*`), tombes,
balle du lobby, `story_get_cleared_boss_count` (drapeaux 0x17 / 0x20 / 0x2A / 0x33 : les deux
premiers sont posés par `TBoss1Dragon_state_dying` et `TBoss2DeRolLe_state_dying`).

Écartés après lecture (restent spéculatifs) : `password` (texte de `language_text` invérifiable
hors exécution, sauf 8C26B9C0 nommé par sa table), `proximity_fade_*` (la valeur rendue n'est pas
« caméra à portée »), `photon_blast_set/get_chain_level` et `_can_join_chain` (le sens de
« chaîne » n'est pas prouvé), `check_room_on_done_ask_other_help` (message 0x19 d'une autre table
que 0x45), `start_menu_launch_selection`, `TDuelEffectNumber_draw_*`.

## Preuves `tests/mwshc` (point 3 de [74])

Balayage de tous les `@addr` des preuves (hors `xfail`) dont l'adresse porte encore un nom
`DEFAULT` : 31 adresses. La plupart des noms de preuve sont génériques (`_FUN_…`, `_clr8_…`,
`_empty4b_…`) : rien à reprendre. Traités :

- **8C2214C4** : la preuve dit `_text_buf_init` ; c'est la colonne **chargement** de la table du
  système d'objets 8C322A58 (indice 14, libération `memset_wrap_8C221500`), et le tampon 8C516740
  est rendu par `memset_wrap_8C2217FC` de TItemDownLoad → `item_download_buffer_init`.
- **8C1630B0** : même table (8C322A88) ; efface 8C4ECE40, **lu** par `item_id_from_set_or_new`
  (correction de [74], qui le disait jamais lu) → `item_new_id_counter_reset`.
- **8C1E9B8C** : talon `mov.l ; jmp` vers `player_check_interrupt_phases`, dans le pool de
  `player_phase_walk_handler` → `player_phase_walk_check_interrupts`. `functions.csv` affichait déjà
  le nom de la cible avec la source `DEFAULT` (artefact du thunk).
- **8C28FA90** (`__sinit` de TChallenge), **8C1E77F0** / **8C1E7918** (`serial_entry_tick_return`
  / `_done`) : noms d'analyse gardés et promus, la preuve couvre le code.
- **8C0C6828** : la preuve `TEnemyKiller.cpp` l'appelle `killed_enemies_clear`, mais la fonction
  n'est pas `FUN_` (`enemy_kill_sent_flags_reset`, probable) : laissée.

## Impasses

- Phases encore spéculatives : Bm3Fly 0 / 1 / 4, Nest 4 / 5, Wolf 10 / 12 / 14 (« buff » du hurlement :
  appel de son propre slot 25 avec le chef pour attaquant, sens non établi), Canadin 3..5 / 8 /
  0x11, Shinowa 7 / 8 / 9, Berura 3, Bringer 2 / 3 / 7, Gyaranzo 1, Sorcerer 2 / 3 (`request_hide`
  appelé par « teleport_in » : noms peut-être inversés), DeRolLe 0 / 0xD / 0x16 / 0x1C, Core 5, P02
  1 / 9, Zako 1, Bishi 1, `TBoss2LaserLight_turn_on/off`, `TObjDubParts_request_break`,
  `TObjVoloptCage_capture_player` (frappe le joueur puis se détruit : « capture » douteux).
- Talons vides `csn_debug_*`, `debug_draw_*`, `*_apply_edit_params_stub`, 8C26AE94 / 8C26B7DC /
  8C26B7E0 : rien de plus que [74].
- 8C1A42B8 (test de l'octet 5 des données du mag si +0x134 == 1 et +0x136 == 3) et 8C24286C : sans
  nom.

## Points pour l'agent principal

1. Fusion de `build/p17-us4/names.csv` par adresse ; 30 lignes changent un nom spéculatif.
2. Classes anonymes ([74] point 5), à verser dans `analysis-classes.csv` si retenu :
   vt8C28D358 = écran de saisie du mot de passe (`TPasswordEntryScreen`, table d'états 8C34D738) ;
   vt8C28D304 = écran d'effacement de la mémoire flash (`run_task` : 30 images, `flash_reg_clear`,
   60 images, retour à vt8C26D0DC ; `TFlashClearScreen`) ; vt8C284570 (unité TAreaClock) : pas de
   nom.
3. [74] dit 8C1630B0 « jamais lu » : faux (voir plus haut).
4. 21 fonctions à nom de propagation (`X_update_8C…`) ont un nom spéculatif d'état
   (`pack_enemy_state_*`, `TObjEneSaver_state_attack_combo`…) : candidates d'un lot suivant ; elles
   ne changent pas `named_pct`.

## Autocontrôle

Graine 2026, 20 lignes tirées de `names.csv`, relues contre le corps (export et désassemblage),
les appelants et les tables : 8C14820C, 8C0C2158, 8C096F64, 8C1E9B8C, 8C1E8C1C, 8C209558,
8C2523D4, 8C067314, 8C24327C, 8C11D188, 8C259BC8, 8C19C1C0, 8C208D6C, 8C15CB24, 8C150F58,
8C10FB2C, 8C188514, 8C159D6C, 8C24FBF4, 8C0CC220. Résultat : **20/20** noms justes. Une note
corrigée (8C1E8C1C : la condition est `TObjWarpBoss_online_link_error` nul, pas « hors partie en
ligne »). Les rappels 8C15CB24 et 8C188514 sont bien posés par
`TCheckRoomSequence_open_withdraw_item_window` et `TJudgmentSequence_open_item_window`.

Pattern versé dans [45](45-codegen-patterns.md) : **P4.27** (répartiteur de phases, gestionnaire
partagé avec une constante ; essai `tools/mwshc.sh` sur huit cas, mêmes blocs que 8C14581C).
