# 51 — Analyse dynamique sous Flycast : scénarios de séance

_2026-10-17. Préparé pour des séances avec l'utilisateur ; rien n'a encore été exécuté._

## Pourquoi

La lecture statique bute sur des fonctions et des classes que le code seul ne suffit pas à
nommer :

- 3 491 fonctions encore `FUN_` ;
- 484 noms de slots `Classe_vNN` ([42](42-slot-names.md)) ;
- 277 vtables sans nom de classe.

Les 23 dumps RAM existants ont été pris presque tous dans Pioneer 2 ou la Forêt.
`tools/dyn/objects.py` n'y trouve qu'**une vingtaine de vtables anonymes vivantes**, presque
toutes des classes de base.

Chaque scène nouvelle (zone, boss, comptoir, mode de jeu) montre d'autres objets vivants. Une
trace d'appels y dit aussi ce qui s'exécute réellement, avec quels arguments et quel `this`.

## Matériel (déjà présent sur la machine)

| Élément | Emplacement |
|---|---|
| Flycast compilé avec le serveur GDB | `../misc/flycast/build-new/flycast` (`Debug.GDBEnabled = yes`, port 3263, `~/.config/flycast/emu.cfg`) |
| GDB avec SH-4 | `/usr/bin/gdb` (`set arch sh4`) |
| Scripts | `tools/dyn/flycast.gdb`, `tools/dyn/pso_gdb.py`, `tools/dyn/targets.py`, `tools/dyn/objects.py` |
| Sorties | `build/dyn/` (dumps, arbres d'objets, traces : jamais versionnés) |

**Précautions.**
- `emu.cfg` ne se modifie que Flycast fermé : Flycast le réécrit en quittant. Il faut d'abord
  une sauvegarde.
- L'image de `../pso-solo-enhancement/cdi-work/` est **patchée** (mode solo). Les fonctions
  patchées y diffèrent de `build/baserom.bin`. Avec l'image d'origine `2OEF`, rien à exclure ;
  sinon, on retire des traces les fonctions touchées par les patchs (liste dans
  `../pso-solo-enhancement/docs/`).

## Commandes

```bash
# Flycast lancé, jeu démarré (Settings > Advanced > GDB Server)
gdb -q -x tools/dyn/flycast.gdb
(gdb) pso-snapshot forest1              # dump + arbre des objets + globales -> build/dyn/
(gdb) pso-objects                       # arbre des objets vivants, à l'écran
(gdb) pso-trace build/dyn/t-forest.txt 60 20   # 60 s, 20 appels au plus par fonction
(gdb) pso-watch 8C45C904 4              # qui écrit current_floor ?
(gdb) continue                          # rend la main au jeu
```

Avant la séance, les listes de cibles se préparent avec `tools/dyn/targets.py` :
- `--unnamed --range A-B` : fonctions `FUN_` d'une plage ;
- `--prefix TBoss4` : fonctions par préfixe de nom ;
- `--structural` : noms de slots `_vNN`.

Le serveur GDB ralentit le jeu quand il y a beaucoup de points d'arrêt. On travaille donc par
lots d'environ 200 fonctions, et un point d'arrêt est retiré après N passages.

**À vérifier à la première séance (scénario 0)** :
- les points d'arrêt logiciels (`Z0`) ;
- les points d'observation (`Z2`) : **non gérés** par le serveur GDB de Flycast v2.6 (seul `Z0` l'est, [66](66-flycast-setup.md)) ; `pso-watch` se rabat sur le pas-à-pas, trop lent : pour trouver l'écrivain d'un champ, préférer des points d'arrêt sur les fonctions candidates ;
- le coût en images par seconde de 200 points d'arrêt ;
- l'interruption propre de `pso-trace` à la fin du délai (signal `SIGINT`, comme un Ctrl-C).

## Déroulement d'une séance

1. Flycast lancé, GDB attaché. L'utilisateur amène le jeu dans la scène, puis dit « prêt ».
2. Je prends un `pso-snapshot`, puis je lance une ou deux traces de 30 à 90 s. Pendant ce
   temps, l'utilisateur joue l'action demandée (attaquer, ouvrir la boutique…).
3. Scène suivante.

Comptez 2 à 4 minutes par scène, soit environ 30 minutes pour le bloc A, et autant pour le
bloc B.

Après la séance, les traces sont dépouillées hors ligne. Les faits retenus sont versionnés avec
la provenance **`dynamic`** et une note qui cite la trace (scène, date). Exemples :
- « 8C0XXXXX appelé à chaque coup reçu, r4 = TObjEneBm3Fly » ;
- « vtable 8C27xxxx vivante seulement pendant la démo de Dark Falz ».

Les nouveaux dumps rejoignent les contrôles existants (globales, champs) quand l'image est
l'image d'origine.

## Scénarios

Les cibles **prioritaires** citent les impasses notées dans les docs 37, 41, 42 et 44.

### Bloc A — hors combat (environ 30 min)

| # | Scène | Action pendant la trace | Ce qu'on cherche |
|---|---|---|---|
| 0 | Écran titre | rien | Validation de l'outil (scénario de mise au point) ; le balayage de 0x1000 mots depuis 8C004000 (8C2238B8, 8C223A20, 8C263470, 8C2634E0 : contrôle anti-fraude ?) |
| 1 | Création de personnage | créer un personnage jusqu'au nom | `TCharaMaking` ; saisie clavier (`ime_history_*`, spéculatif) ; écrans vt8C2833E4 / vt8C283508 / vt8C28C938 dont le texte passe en r5 |
| 2 | Choix du personnage, chargement VMU | charger, puis sauvegarder | Variantes `char_file_save_*` ; mode 14 de `game_mode_table` |
| 3 | Pioneer 2, au repos | marcher | Arbre complet de Pioneer 2 ; caméra ; HUD ; `TRaderMapCore` +0x138 (`current_room_index` probablement faux, [44]) |
| 4 | Boutiques (armes, armures, outils) | acheter un objet, en vendre un | Automates `TShopEquipment*` ; rappels de vente +0x3A4 / +0x3A8 |
| 5 | Banque | déposer et retirer des objets et de la meseta | États de la banque ; `TItemLockCountCtrl` |
| 6 | Expert (tekker) | faire identifier une arme | `judgment_message_set_text` ; tirages |
| 7 | Guilde | accepter une quête hors ligne | `TQuestListOnline` / VM : rappels de fin 8C21DEAC… |
| 8 | Menu, mag | nourrir le mag, l'équiper | `TItemMagSub` (8C169704) ; seconde liste de photon blast +0x98 (8C185260) |
| 9 | Menu, options | changer les options, le mode vidéo, la palette d'actions | 8C42D638 (mode vidéo) ; palette (8C0261F8 / 8C0262A0, sens du booléen) |

### Bloc B — combat (environ 30 min, personnage de niveau moyen à élevé)

| # | Scène | Action pendant la trace | Ce qu'on cherche |
|---|---|---|---|
| 10 | Forêt 1 | combattre Booma, Rag Rappy, Mothmant | Slots de vt8C26D23C (base joueurs et ennemis) : 23 et 43 (bit 0x1000), 66 à 68 (phases d'IA) ; `TObjEnemyCustom` +0x3A4 |
| 11 | Forêt, mourir puis revenir | se faire tuer, revivre (Moon Atomizer) ou repartir | États de mort ; `TObjPlayer` +0x3B0 / +0x3CC (mots de drapeaux) |
| 12 | Dragon (boss Forêt) | combat entier | `TBoss1Dragon` : états restants ; `battle_stage` +0x698 |
| 13 | Caves (1 à 3) | combattre, ouvrir des portes, déclencher un piège | Ennemis des Caves (Shinowa, Canadine…) ; pièges `TOTrap*` ; slots propres à `TOMine` / `TOTrap` |
| 14 | De Rol Le | combat | `TBoss2DeRolLe` : attaques encore anonymes |
| 15 | Mines | combattre Gillchic, Dubchik, Canadine, Sinow Beat | Machines ; `vt8C26E5CC` 48 et 58 (armes) ; `TObjEneDubchik` |
| 16 | Vol Opt | combat | Volopt P02 : actions tirées au sort |
| 17 | Ruines | combattre, lancer des techniques (Foie, Jellen, Zalure, Resta) | Techniques `TTec*` ; slots de `TItem` 24, 28, 40 et 41 |
| 18 | Dark Falz | démo, puis les trois formes | Démos `TObjDFDemo*` ; actions tirées au sort ; `sinit_TBoss4DarkFalz_state_handlers` |
| 19 | Mode bataille ou challenge (si accessible hors ligne) | une manche | `TPlayerBattleCtrl` ; `battle_*_flags` ; minuteurs de challenge |

Pour les scènes 10 à 19, une trace `--structural` limitée aux classes présentes dans
l'arbre de la scène (préfixes tirés du snapshot) donne directement des rôles de slots :
appelant, `this` et moment du combat.

## Ce dont la séance a besoin de la part de l'utilisateur

Sur une autre machine, la préparation (Flycast compilé avec le serveur GDB, transfert de
`emu.cfg`, des VMU et de `dc_nvmem.bin`, sauvegarde d'un VMU Pro, personnage de test du bloc B
avec `tools/dyn/make_test_character.py`) est décrite pas à pas dans
[66](66-flycast-setup.md).

1. **L'image d'origine** (GDI ou CDI `2OEF`) si elle existe. Sinon, on utilise l'image
   patchée, avec exclusion des fonctions patchées.
2. **Des sauvegardes VMU** : un personnage débutant pour le bloc A, un personnage capable
   d'atteindre les Ruines et Dark Falz pour le bloc B (hors ligne).
3. **Jouer les scènes** pendant que je capture. Je ne peux pas piloter la manette.
4. **Accord** pour lancer Flycast dans la session Wayland et, si besoin, retoucher `emu.cfg`
   (Flycast fermé, après sauvegarde).

## Après les séances

- **Classes anonymes** : nom proposé d'après la scène, les `m_name` vus et les créateurs,
  dans le fichier d'entrée des classes de la phase 11.
- **Fonctions** : noms par lecteur, avec la trace comme indice supplémentaire. La trace seule
  ne suffit pas : il faut aussi la lecture du code.
- **Champs** : écrivains trouvés par points d'arrêt sur les fonctions candidates (`pso-watch` n'est pas utilisable sous Flycast, voir plus haut).
- **Guide [45](45-codegen-patterns.md)** : tout pattern confirmé à l'exécution est noté
  « observé à l'exécution ».
