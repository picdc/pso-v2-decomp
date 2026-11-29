# Phase 81, lot 3 : unités symbol_chat, action_palette, TNpcPlayer et TQuestThread

Compilateur : plug-in R3 (`// @compiler r3ide`), `-O4`. Aucun script Ghidra. Patterns versés :
P8.1380 à P8.1389 (docs/45).

## Bilan

| Unité | Fichier | Avant | Après | Nouvelles | Reste |
|---|---|---|---|---|---|
| `symbol_chat` (8C1A6B6C-8C1A6E74) | `units/symbol_chat.cpp` (neuf) | 0/9 | 9/9 (`@unit`) | 9 | 0 |
| `action_palette` (8C1ACC6C-8C1AD408) | `units/action_palette.cpp` (neuf) | 0/9 | 7/9 | 7 | 2 near |
| `TNpcPlayer` (8C10C220-8C11133C) | `units/TNpcPlayer.cpp` | 38/67 | 40/67 | 2 | 2 near neufs, 4 near anciens, 21 non tentées |
| `TQuestThread` (8C173050-8C174BAC) | `units/TQuestThread.cpp` | 31/44 | 39/44 | 8 | 2 near, 3 non tentées |

Contrôles : `tools/run_proofs.sh` 1 231 fichiers, 0 échec ; `check_proofs_symbols.py -v` :
0 contradiction.

Total : 26 fonctions prouvées, une unité complète (`symbol_chat`).

## symbol_chat

Sprites des parties d'un chat symbole : accès aux tables de parties (+0x30 de la fenêtre), coins
(objet 0xFF masqué ; UV par pas de 32 pixels ; fond selon l'objet), parties de visage (position,
taille par trois classes de type, centrage, UV, inversions), couleurs. Les deux tables de paires
d'UV demandent un pointeur d'élément en locale (P8.1380) ; le test `id <= 18` (et non `< 19`)
donne `mov #18 ; cmp/hs`.

## action_palette

Prouvées : `action_palette_entry_is_usable` (672 octets, deux `switch`, aide inline `(f & 0x10) != 0`),
constructeur (deux `__construct_array`), mise à jour du bit 0 (P8.1382, trouvée par `permute.py`
sous pragma puis réécrite en ternaire ordinaire), page vide, recherche d'entrée (aide inline et
`inline_depth(8)`, P8.1383), recherche sur les deux pages (P8.1381), effacement des photon blasts
(P8.1384).

Impasses :
- `action_palette_entry_can_use_now` 8C1ACF0C : le corps correspond aux pools près. L'image vide un
  pool après chaque `bra` de sortie ; mwshc garde un pool final (P8.1385). Formes essayées : retours
  anticipés, conditions niées, variable résultat et `break` (forme Ghidra), `default` placé comme dans
  Ghidra. Du code mort ne vide les pools qu'au-delà de ~1 300 octets.
- `action_palette_assign_photon_blast` 8C1AD360 : 12 octets. L'image écrit `type` puis `id` depuis
  la même adresse `page1 + k*4` ; mwshc utilise deux bases. Formes : pointeur d'entrée, index en
  locale, pointeur de page, `pal` en tête, test `(unsigned short)` (nécessaire pour le triple
  `extu`).

## TNpcPlayer

PNJ : dumps patchés, aucun nom ni type n'en est tiré ; tout vient du code.

Prouvées : `TNpcPlayer_check_leader_leash` 8C10CF80 (compteur relu après `++`, ordre des locales),
`TNpcPlayer_create_collider` 8C10EEE4 (initialisation du contrôleur : liste de 10 cibles de 12
octets en +4, sphère en +0xAC, `TObjColli` de tl_05). La tête du contrôleur (compteur en +0, 10
cibles en +4) est un type à part, `NpcCtrlTargets`, lu par l'aide `npc_targets(c)` : un membre de
`NpcCtrl` en +0 ouvrait 4 contradictions `this` (signatures.csv donne `TNpcPlayer` pour 8C10EB78,
8C10EC4C, 8C10EC88, 8C10F054, dont la preuve utilise `NpcCtrl`). À relire : ces quatre fonctions
reçoivent bien un contrôleur, pas un `TNpcPlayer`.

Near neufs (sans `@addr`, avec commentaire `// near`) :
- `npc_target_list_partition` 8C10F630 : 187 octets ; l'image recalcule `i*12` et `j*12` pour
  l'échange (r9 sauvegardé). Formes : temporaire local, aide inline d'échange ; `permute.py` : 129
  octets avec des types non naturels.
- `npc_ctrl_update_low_hp_flags` 8C10ECC4 : 6 à 8 octets sur le rapport PM (registres fr1/fr2 ou
  ordre des lectures). Formes : locales `tp`/`max`, réutilisation de `hp`, expression directe ;
  `permute.py` : 6 octets.

Impasses connues non reprises : 8C11133C, 8C10EE24, 8C111048, 8C110E3C (docs/179).

## TQuestThread

Quêtes : dumps patchés, aucun fait n'en est tiré.

Prouvées : les trois constructeurs de `TQuestData` (8C173050, 8C173104 avec `new TQuestThread`,
8C173260 avec la source du fichier), `quest_data_create_for_area` (P8.1386), le constructeur de
`TQuestThreadBoard` (union de l'état copié et des fenêtres +0x2C/+0x30 ; défini après
`TQuestThreadBoard_create`, P8.1387), `quest_keyboard_read_recipient_name` (`strcmp` déplié,
P8.1389), les constructeurs de `TObjItemNameEntry` (une seule `Vec2f`, P8.1388) et de
`TObjItemOKWindow` (`award_item_get_name` dépliée, `sprintf`).

Impasse : constructeur de `TObjItemNameSelect` 8C17464C. Tout correspond sauf `quest_strings_8C324814
+ 0x3D7` (« NO TYPE »), que mwshc garde dans r13 hors de la boucle ; l'image recharge
`lit(@stringBase0) + lit(0x3D7)` à chaque tour. P1.20 demande une chaîne littérale, donc les 59
chaînes du pool de l'unité dans l'ordre (noms de fichiers des tables 8C324710/8C324788 compris) :
non entrepris.

Non tentées : `quest_script_create` 8C173400 (492 octets), `run_task` de `TQuestThread` 8C173C68 et
de `TQuestThreadBoard` 8C174030.

## tools/permute.py

Sept appels (`--jobs 2 --max-minutes 3`) :
- 8C1A6D78 : 71 octets sans gain (la forme à pointeur l'a ensuite résolu à la main).
- 8C1AD28C : 6 octets sans gain (résolu à la main par `(long)-1`).
- 8C1AD164 : MATCH sous `#pragma opt_propagation off` (non retenu) ; la forme ordinaire est le
  ternaire écrit dans la boucle (P8.1382).
- 8C1AD360 (deux fois) : 20 puis 12 octets, sans gain.
- 8C10F630 : 187 → 129 octets, variantes non naturelles.
- 8C10ECC4 : 8 → 6 octets, sans correspondance.

## Points à vérifier

- `action_palette_entry_can_use_now` : chercher ce qui déclenche les pools intermédiaires (P8.1385).
- `TObjItemNameSelect` : un pool de chaînes complet de l'unité (P1.20) lèverait l'impasse et
  pourrait toucher les autres fonctions qui utilisent `quest_strings_8C324814 + k`.
- Le nom `TNpcPlayer_create_collider` (8C10EEE4) couvre l'initialisation complète d'un `NpcCtrl`
  (pas seulement le collisionneur) ; `this` est un contrôleur, pas un `TNpcPlayer` (P4.29). Nom non
  modifié ici.
- Le nom `award_item_text_ids[8]` (8C291B88) est indexé jusqu'à 25 par `TObjItemNameSelect` : la
  table est plus longue que déclarée.
- `symbols/proofs.csv` n'est pas mis à jour (consigne).

## Auto-contrôle (graine 2026)

Tirage de 20 éléments parmi les 26 fonctions prouvées, les 5 near neufs et les 10 patterns. Relus
contre le code : les 11 fonctions tirées sont MATCH (mw_compare), les 4 near tirés ont l'écart décrit,
les patterns P8.1380, P8.1381, P8.1382, P8.1384 sont conformes aux essais. Un écart trouvé et
corrigé : P8.1387 affirmait que le constructeur de `TObjItemNameEntry` était déplié s'il était
défini avant ; l'essai montre qu'il correspond dans les deux ordres. Résultat : 19/20 conformes,
1 corrigé.
