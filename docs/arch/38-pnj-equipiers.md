# PNJ équipiers (`TNpcPlayer`) : comportement dans le groupe

_2026-12-20. Lecture du code d'origine ; rien n'a été essayé en jeu pour ce document._

Un PNJ équipier est un vrai joueur (`TObjPlayer`, `player_type` 3) dont la manette est remplacée par une tâche
d'IA, `TNpcPlayer`. Il occupe une des quatre places du groupe. Ne pas confondre avec les habitants de la ville
(`TObjNpc*`, des « ennemis » de la zone 0, [35-cartes.md](35-cartes.md)).

Source : `tests/mwshc/units/TNpcPlayer.cpp`, `tests/mwshc/units/unit_8C10BEB8.cpp`,
`tests/mwshc/units/str_npcplayerchar_dat.cpp`. Tout est **prouvé** sauf mention. Deux fonctions ne diffèrent de
l'image que par 6 octets de registres (8C10ECC4 `npc_ctrl_update_low_hp_flags`, 8C10DB58
`TNpcPlayer_choose_attack`) : leur logique est sûre.

Distances en unités du jeu, durées en images (cadence réelle non mesurée ici).

## 1. Création

8C110984 `sub6x69_handler` (6x69 : meneur +4, place +6, mode +8, modèle +0xA) :

| Mode | Effet |
|---|---|
| 0 | équipier : suit le meneur |
| 1 | le PNJ +4 s'arrête (`npc_leader_client_id` = 0xFFFF) |
| 2 | **tous** les PNJ repartent, derrière le joueur +4 |
| 3 | PNJ **hostile** : mode PK, champ `busy` à 1, sa cible est le meneur |

- Le client du meneur crée le joueur (type 3) et l'IA. Les autres clients créent un joueur distant (type 2).
- 8C10C04C `npc_prepare_template` : apparence lue dans `npcplayerchar.dat`, 5 objets selon la difficulté (arme,
  armure, bouclier, mates, fluids). Niveau interne = base + 0 / 25 / 50 / 150, plafond 198 (affiché + 1).
- Les objets viennent de quatre tables de l'exécutable (8C319CF8, 8C31B218, 8C31B318, 8C31B418). Jamais de poupée,
  d'atomiseur ni d'antidote. Les modèles ont 1 à 10 mates et 0 à 10 fluids ; un seul modèle (1, CICIL) n'a pas de mate.

## 2. Une image d'IA

8C10C8C0 `TNpcPlayer_run_task` :

1. PNJ ou meneur disparu : l'IA se détruit. PNJ arrêté : rien.
2. **Meneur mort : l'IA ne fait plus rien.**
3. PNJ mort : compteur, répliques 4 puis 5 (après 1 024 images), mode 0.
4. Sinon : observer le meneur (8C10DEF4), s'observer (8C10DFCC), décider (8C10CA18), naviguer (8C10CECC).
5. Exécuter (8C10D7F4), seulement si le joueur est en phase 1 (debout). Un pas, un coup ou une technique en cours
   n'est donc jamais interrompu par l'IA.

| Mode (+0x80) | Action |
|---|---|
| 0 | attendre sur place |
| 1 | aller vers l'ancre |
| 2 | attaquer |
| 8 | soigner |

## 3. Suivre

- En ville (zone 0) : suivre le meneur, rien d'autre.
- Ancre = position du meneur. Le PNJ s'arrête à `min(anchor_slack + 12, 40)` : 25 à 40 selon le modèle.
- Il court si la cible est plus loin que `anchor_slack` (13 à 80), sinon il marche.
- Laisse (8C10CF80) : en combat, au-delà de `leader_leash_range` (20 à 70) il quitte l'ennemi et revient, **sauf** s'il y
  a un ennemi à moins de 30 du meneur. PV bas (§5) : il revient aussi. Il peut quand même frapper, au retour,
  l'ennemi le plus proche à moins de `enemy_engage_range` (30 presque partout).
- Mur entre lui et l'ancre : il cherche un point de contournement (8C10F8C4), un pas de côté après 15 images
  bloqué, et se déclare coincé après 30 (réplique 7). **Aucune téléportation de secours** dans l'IA.
- Au premier passage, l'IA part de la position du meneur (8C10E98C).

## 4. Combattre

- Entrée en combat : un ennemi visable à moins de `search_range` **du PNJ** (60 à 300, souvent 80 ou 100).
- Cible : le plus proche sans mur entre les deux (8C10D090), parmi 9 au plus. Aucun visible : réplique 8, il reste
  où il est. Il ne tient pas compte de la cible du joueur.
- Portée : `attack_range` + 10. 25 à 60 pour le contact, 80 à 150 pour les tireurs et lanceurs de techniques.
- Rythme : tirage r entre 0 et 10 avant chaque action. Si `action_rate` / 10 > r, il agit tout de suite ; sinon
  il attend `(r − action_rate / 10) × 10` images (moins de 100). `action_rate` va de 10 (MATHA) à 100 (KAREN).
- **Aider le meneur** : meneur à 75 % de ses PV ou moins, ou à 20 % de PT ou moins, ou empoisonné, paralysé ou
  confus : toutes les 30 images, le PNJ vise l'ennemi le plus proche s'il est à moins de `enemy_engage_range`, et
  `action_rate` compte double.
- Coup physique : 6x43, 6x44, 6x45 à tour de rôle, une cible. Chaque coup attend le retour à la phase debout :
  c'est une suite de trois coups, pas un combo enchaîné. Changer de cible remet la suite à zéro.
- Technique (modèles sans le bit 0x40) : `attack_rate` est la part de techniques, en %. Table 8C291290 :

| Bit de `ai_param_flags` | Technique normale | De groupe |
|---|---|---|
| 0x04 | Foie | Gifoie |
| 0x08 | Barta | Gibarta |
| 0x10 | Zonde | Razonde |
| 0x40 | aucune technique, soin compris | |

- La technique de groupe sort sans tirage, si au moins 3 cibles sont à portée de recherche **et** que le PNJ est à 75 % de ses PV
  ou moins. En bonne santé, il ne l'utilise jamais.
- À 20 % de PT ou moins, il n'attaque plus qu'au physique.
- Jamais de Photon Blast, de Shifta, de Deband, de piège : aucun chemin de l'IA n'y mène.

28 modèles ont 0x40 seul, 4 ont 0xC0 : **32 sur 64 n'ont aucune technique**. Le bit 0x80 (garder ses distances,
`follow_distance`) n'est lu que si `busy` vaut 1 : **sans effet pour un équipier**.

## 5. Soigner

8C10D384 `TNpcPlayer_decide_combat_state`. Un seul besoin est traité, dans cet ordre :

| Besoin du PNJ | Seuil | Réponse |
|---|---|---|
| poison, paralysie, confusion | — | Anti, si le modèle a des techniques |
| PV | 25 % en combat, 75 % hors combat | mate s'il en reste, sinon Resta |
| PT | 20 % | fluid |

| Besoin du meneur | Condition | Réponse |
|---|---|---|
| poison, paralysie, confusion | aucun ennemi dans le `search_range` du PNJ, à moins de 30 du meneur | Anti |
| PV à **10 % ou moins** | idem | Resta |

Conséquences :

- En combat, un PNJ ne soigne jamais le meneur. Hors combat, il attend qu'il soit à 10 %. Il ne lui donne pas d'objet.
- 6x47 désigne toujours le meneur pour Resta et Anti, même quand le PNJ se soigne lui-même.
- Un PNJ empoisonné, paralysé ou confus sans technique **n'utilise plus ses mates ni ses fluids** tant que l'état
  dure : le premier besoin bloque les suivants.
- Le stock de mates et de fluids descend (6x27 puis suppression) et rien ne le remplit dans l'IA.
- `TNpcPlayer_try_heal` prévoit un cas 3 qui vise l'objet **03 06** : antidote (06 00) ou antiparalysie (06 01), pas un
  atomiseur. Aucun code ne le demande. **Un PNJ ne ranime personne.**
- L'atomiseur lunaire est l'objet **03 04** (`TItemObjMoonAtomizer`). Il envoie 6x33 : 8C1ED474 `send_6x33_revive_player`
  (client, cible). Le récepteur 8C1ED4DC crée un Reverser sur la cible, si elle est sur le même étage.
- Niveau de Resta et Anti : `support_tech_level` (interne ; 9 pour la plupart).

## 6. Mort, étages, groupe

- Mort : il reste à terre et ne lâche rien (8C023950 `player_drop_items_on_death`).
- Le centre médical le ranime : 6x32 rend PV et PT à tous les PNJ (8C027998 `sub6x32_handler`). Pas de malus
  d'Ultime.
- Le PNJ reçoit Resta, Anti, Shifta et Deband des joueurs (seul le type 6 est exclu, analyse).
- Changement d'étage : il reçoit le même 6x21 que le meneur (8C110F3C `npc_players_send_warp`). Son IA est recréée
  à l'arrivée par 8C110BA8 `TNpcPlayerCtrl_ctor`. Retour en ville après la mort du joueur : il suit aussi
  (8C110FAC `npc_players_warp_along`).
- Téléportation dans l'étage : il est déplacé à 10 unités derrière le meneur (8C111048).
- Début, fin ou redémarrage de quête, retour au salon : les PNJ sont détruits (8C111630 `destroy_npc_players`).
- Les ennemis les visent comme des joueurs : 8C05A510 `find_nearest_visible_player` prend le plus proche, sans regarder le
  type.
- Expérience : `local_attacker_id` n'est écrit que par un coup du joueur local (8C04AE78). Ennemi tué par le PNJ
  seul : **0**. Ennemi touché par le joueur puis achevé par le PNJ : **80 %** (8C012884).
- Le PNJ ne monte pas de niveau (8C0249FC n'est appelé que pour le joueur local).
- Son état s'affiche dans les fenêtres des coéquipiers, sauf s'il est arrêté ou hostile (8C0DD37C, analyse).

## 7. Répliques

8C110680 `TNpcPlayer_say_ai_line` affiche `npc_texts[état]` (25 textes de 64 octets, 8C318298). **La table est vide
dans l'exécutable** et effacée par 8C10BE6C `npc_area_state_init`. Seule une quête la remplit (`npc_text`, C1). Un
PNJ créé hors quête est donc muet.

| État | Moment | État | Moment |
|---:|---|---:|---|
| 0 / 1 | 3 ennemis ou plus pendant 100 images (1 : PV bas) | 0xE / 0xF / 0x10 | perd plus de 30 / 20 / 1 % de PV |
| 2 | technique autre que 0x16 et 0x17 | 0x11 | regagne des PV (sauf par lui-même) |
| 3 | PT bientôt épuisés | 0x12 | salle nettoyée |
| 4 / 5 | mort / mort depuis longtemps | 0x13 | va se soigner |
| 7 / 0x18 | coincé / dégagé | 0x14 | veut se soigner, n'a plus rien |
| 8 | ennemi proche mais caché | 0x15 | nouvelle vague dans la salle |
| 9 | meneur empoisonné, paralysé ou confus | 0x16 | lance Resta ou Anti |
| 0xB | attend depuis 5 400 images | 0x17 | lance Foie, Barta ou Zonde |
| 0xC | PV du meneur bas, ennemi à moins de 30 de lui | 0x19 | rien |
| 0xD | troisième coup donné | | |

## 8. Réglages : `npc_ai_params_table` (8C317898, 64 × 0x28)

Copiée dans `TNpcPlayer` +0x34 à la création. Modifiable par quête : `npc_param` (DF), 8C111B90 `npc_param_set`.

| Entrée | Objet | Type | Champ |
|---|---|---|---|
| +0x02 | +0x36 | u8 | niveau de base |
| +0x04 | +0x38 | u32 | `ai_param_flags` |
| +0x08 | +0x3C | f32 | `search_range` |
| +0x0C | +0x40 | f32 | non lu dans l'unité (10 partout) |
| +0x10 | +0x44 | f32 | `anchor_slack` |
| +0x14 | +0x48 | f32 | `leader_leash_range` |
| +0x18 | +0x4C | f32 | `enemy_engage_range` |
| +0x1C | +0x50 | f32 | `attack_range` |
| +0x20 | +0x54 | u8 | `attack_tech_level` |
| +0x21 | +0x55 | u8 | `support_tech_level` |
| +0x22 | +0x56 | u8 | `action_rate` |
| +0x23 | +0x57 | u8 | `attack_rate` (part de techniques) |
| +0x24 | +0x58 | f32 | `follow_distance` (hostiles seulement) |

## 9. Modifier X → regarder Y

| But | Où |
|---|---|
| agressivité, portées, laisse d'un modèle | §8, données seules |
| soigner le meneur plus tôt | seuil 0,1 de 8C10ECC4 (sert aussi au PNJ) ou test 0x800 de 8C10D384 |
| soigner le meneur en combat | 8C10D384, sortie « bit 2 de `frame_flags` » du cas meneur |
| ranimer | 8C10C8C0 s'arrête quand le meneur est mort ; 6x33 (8C1ED474) le relève |
| mates malgré le poison | 8C10D384, ordre des tests du PNJ |
| expérience des coups du PNJ | 8C04AE78 `entity_set_last_attacker` |
| faire parler un PNJ hors quête | `npc_texts`, après 8C10BE6C |

## 10. Non vérifié

- Ce qu'un PNJ mort devient en changeant d'étage.
- Effet réel de Resta et Anti quand le PNJ se soigne (la cible écrite est le meneur).
- Type de coup (normal, fort, spécial) des attaques du PNJ, et butin d'un ennemi qu'il tue seul.
- Comportement dans les salles de boss.
