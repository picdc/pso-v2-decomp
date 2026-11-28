# Phase 72, lot 2 : unités TItemWeapon et TObjEneDubchik

Sous-agent du lot 2 (worktree `../wt/p72-2`, branche `phase72-units-2`). Compilateur `r3ide`, `-O4`.
Point d'étape : travail fini, sauf les reprises (essais courts, sans gain).

## 1. Bilan par unité

| Unité | Avant | Après | Nouvelles | Fichier |
|---|---|---|---|---|
| `TItemWeapon` (8C0756F4-8C077B6C) | 11/58 | **52/58** | 41 | `tests/mwshc/units/TItemWeapon.cpp` (neuf, `@unit-partial`) |
| `TObjEneDubchik` (8C0CDCF0-8C0D056C) | 6/28 | **20/28** | 14 | `tests/mwshc/units/TObjEneDubchik.cpp` (neuf, `@unit-partial`) |
| `TObjEnePackBase_8C0E3A94` | 29/31 | 29/31 | 0 | inchangé |
| `TObjEneGyaranzo` | 30/32 | 30/32 | 0 | inchangé |

Total : 55 fonctions nouvelles, environ 9,6 Ko de code prouvé.

### TItemWeapon

- Classe écrite à part (`TItem`, `TItemEquipBase`, `TItemWeapon`, `TItemEffectWeapon`,
  `TObjPlayer`) ; l'en-tête `include/item_weapon.h` (vt8C26E5CC) n'est pas utilisé ni modifié.
  `TItem.cpp` n'est pas touché.
- Prouvées : init/activate/deactivate, dessin au noeud du porteur, point de noeud, equip/unequip,
  bonus annexes, couleur photon (retour de structure), rappel de noeud, chargement du modèle, mise à
  jour équipée, dessin, attaque, impact, drapeaux d'attaque, affûtage, attaque du porteur, couleur ARGB,
  création de la traîne, mise à jour de traîne, effets spéciaux, minuterie d'équipement, pool des
  traînes, et toute la classe `TItemEffectWeapon` sauf `add_segment`.
- Manquent :
  - 8C0756F4 constructeur : 16 octets (registres de la boucle de copie des paires +0x1E8).
  - 8C075F48 `get_item_data` : 11 octets, même boucle.
  - 8C076948 `apply_special_in_range` : 35 octets (fr4 calculé avant l'argument de pile).
  - 8C076E50 `spawn_attacker_at_target` : premier jet, 474 octets d'écart.
  - 8C076A54 `fire_shot` (840 octets) et 8C077880 `add_segment` (576 octets) : non tentés.

### TObjEneDubchik

- Modèle : `units/TObjEneGyaranzo.cpp` (fonctions `extern "C"` à `e` explicite ; destructeur,
  `run_task` et `render` en méthodes).
- Prouvées : destructeur, libération des ressources, `run_task`, distribution des phases, rendu,
  états idle, apparition et retour, drapeau détruit, paramètres de variante, positions des pièces,
  visibilité des pièces, fin d'apparition, éclatement.
- Manquent (non tentés, faute d'usage) : constructeur 8C0CDCF0 (588), `load_assets` 8C0CE0CC (660),
  `select_phase` 8C0CE94C (486), états chase 8C0CEB90 (440), flinch 8C0CEDC4 (560), death 8C0CF0A8
  (1 124), attack 8C0CF6C4 (574), laser 8C0CF9A8 (912).

### Reprises

- 8C0E5360 `TObjEnePackBase::update_near_target_flag` : trois formes de plus (copie locale du mot de
  drapeaux, `!= 0` explicite, opérandes inversés) et le masque en locale de P8.625 : toujours 18
  octets (r1 / r3). Aucune modification du fichier.
- 8C0E404C, 8C108AF0, 8C10A294 : non repris (usage).

## 2. Impasses et formes essayées

- **Boucle de copie des trois paires** (8C0756F4, 8C075F48). Image : base destination dans r5,
  compteur r7, `2i` r6 ; source : r7 / r6 / r5 dans l'ordre inverse. Essais : copie de structure
  `WeaponExtra`, champ `extra[3]` d'une structure d'objet, copie octet par octet (trois formes),
  pointeurs `dst` / `src` en locales (deux ordres), compteur déclaré dans le `for`, `do … while`.
  `permute.py` trouve la correspondance sous `#pragma opt_loop_invariants off` seulement (P8.326,
  non retenue) : la forme ordinaire reste à trouver.
- **8C076948** : `short type` en locale, puissance en locale, porteur en locale, ordre du paramètre
  flottant dans le slot 58 : 35 octets ; sans locale de type, 127 octets.
- **8C076E50** : écart dans l'usage des registres de la liste (copie en r11 et r12) et une forme de
  `count()` à `bra ; mov #0,r0 ; mov r1,r0`. Une seule passe.

## 3. Patterns versés dans docs/45

P8.620 à P8.629 (plage réservée P8.620-P8.639), avec lignes d'index :

- P8.620 accesseur inline borné du porteur (porteur chargé avant le test).
- P8.621 octet d'un slot rangé dans un `u16` : locale `long` et `& 0xFF`.
- P8.622 conversion ARGB dépliée depuis une fonction définie avant.
- P8.623 retour de structure modifiée sur place.
- P8.624 `switch` à table de sauts : ordre des `case` = ordre des blocs.
- P8.625 masque de drapeau en locale.
- P8.626 `delete` d'un membre à destructeur virtuel sans test explicite.
- P8.627 deux tableaux globaux révélés par des littéraux de base distincts.
- P8.628 booléen `1` puis `0` sous condition (essai).
- P8.629 décalages non fusionnés par `char *` (idiome d'origine non établi).

## 4. permute.py

| Fonction | Essais | Résultat |
|---|---|---|
| 8C0756F4 | 3 001 (138 s) | 16 → 15 octets |
| 8C075F48 | 4 | MATCH sous `opt_loop_invariants off` (non retenu) |
| 8C076948 | 3 000 (175 s) | 35 octets, aucun gain |

## 5. Points à vérifier par l'agent principal

- Noms : les méthodes portent des noms de travail (`TItemWeapon::photon_argb`,
  `TItemEffectWeapon::draw`, `push_points`, `enable`, …) différents de `functions.csv`
  (`weapon_photon_color_to_argb`, `swing_trail_draw`, …). Les adresses sont celles de functions.csv
  (lignes `@confirms`) ; `symbols/proofs.csv` n'est pas mis à jour.
- `this` des fonctions `swing_trail_*` est bien un `TItemEffectWeapon` (vtable 8C26E5B0 posée par
  8C077654) ; celui des `weapon_*` est le `TItemWeapon` (champs +0x1D8..+0x230).
- Globale 8C3124BC lue comme `dubchik_params_8C3124BC` (dans la table `TObjEneDubchik_enemy_params`
  8C3124AC) ; 8C3124AC et 8C3124B4 lus comme vitesse et motion de retour par variante.
- `dubchik_motion_points` (globals.csv `u32[5]`) : l'image l'adresse comme trois objets (8C480728,
  8C48072C[2], 8C480734[2], P8.627).
- 8C077AD4 : forme `char *` retenue faute de mieux (P8.629).

## 6. Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 55 nouvelles (`random.seed(2026)`, `random.sample`), relues contre la
sortie de `tools/mw_compare.py` et `symbols/functions.csv` (adresse, taille de l'image ≤ taille
compilée, MATCH) : **20/20 conformes**. Tirage : 8C075E24, 8C0768DC, 8C0775DC, 8C0CFEE4, 8C0CE01C,
8C075CC4, 8C076318, 8C077AD4, 8C077B44, 8C0776CC, 8C077478, 8C077740, 8C0CE768, 8C0775D0, 8C0777E4,
8C077520, 8C0764D8, 8C075960, 8C075BF0, 8C0D007C.

## 7. Vérifications

- `tools/run_proofs.sh` complet depuis le worktree : 1 189 fichiers, 0 échec, 0 erreur (10 644 fonctions recompilées).
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction.
