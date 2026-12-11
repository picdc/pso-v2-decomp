# 33 — Objets, inventaire, banque, boutiques, tekker (lot 3, phase 138)

_Rédigé le 2026-12-11 (phase 138, US3, lot 3). Sous-document de `docs/arch/30-jeu.md`._

## 1. Rôle

Ce document décrit le système d'objets du jeu : le format d'un objet (`ItemData`, 0x14 octets), les
classes d'objets en mémoire (`TItem` et ses filles), l'inventaire du joueur (`TPlyItem`), les objets
au sol, la génération des objets laissés par les ennemis et les caisses (`TItemDrop`), la banque, les
boutiques (armes, armures, outils), le tekker (expertise des armes) et les tables de paramètres.

Ce qui n'est pas ici :

- le bonus d'arme dans le calcul des dégâts, les spéciaux en combat : [34-combat.md](34-combat.md) ;
- les fenêtres d'inventaire, de boutique et de banque (dessin, curseurs) : [37-menus.md](37-menus.md) ;
- l'envoi et la réception des sous-commandes 6x (file, chiffrement) : [20-reseau.md](20-reseau.md) (lot 2).
  On cite ici les traitants 6x propres aux objets, sans détailler le transport.

**Domaine patché.** Les objets font partie des domaines modifiés par les patchs client de newserv dans
22 des 23 dumps (`docs/84-newserv-patched-dumps.md`). Rien ici ne vient seulement des dumps. Les faits
viennent des preuves `tests/mwshc/units/*.cpp` (identiques à l'octet) ou de l'analyse de `build/src/`.
Les noms de provenance newserv déjà versionnés dans `symbols/` sont cités tels quels.

Niveaux employés : **prouvé** (la fonction citée a une preuve identique à l'octet ; son source fait
foi), **analyse certaine**, **probable**, **hypothèse**.

## 2. Schémas d'appel

### 2.1 Démarrage du système d'objets

```
item_scene_init 8C073550                       (entrée en jeu)
├── item_table_clear 8C0746B8                   table triée des TItem vivants (1024 places)
├── item_id_counters_create 8C1951DC            compteurs d'identifiants par joueur
└── item_system_init 8C1630BC
    ├── contrôle low_ram_guard 8C004000 (boucle infinie si un mot est non nul)
    ├── item_name_buffers_alloc 8C263470
    ├── item_models_load 8C193468               item.bml, textures
    ├── load_prs_file 8C193BC0 ("ItemDLL.dll")  -> item_dll_file 8C4EBD5C
    └── shuffled_init_table_create 8C218BB0 (table 8C322A58)
        └── item_drop_system_init 8C15838C      (paire init/libération n° 0)
            ├── item_pmt_load 8C1583D4          "ItemPMT.prs" -> item_pmt 8C4EB5A0, item_pmt_root 8C4EB5A4
            └── TItemDrop_create 8C218DCC       -> item_drop 8C4EB5A8
                └── TItemDrop_ctor 8C218E2C     17 générateurs, lecteurs ItemPT/ItemRT/ItemCT.afs,
                                                table item_drop_init_funcs 8C341DBC
```

Preuves : `tests/mwshc/units/item_scene.cpp`, `tests/mwshc/units/areas_8C1630BC.cpp`,
`tests/mwshc/units/unit_8C15838C.cpp`, `tests/mwshc/units/TItemDrop.cpp`. Niveau : prouvé pour chaque
fonction ; l'ordre réel d'exécution de la table mélangée 8C322A58 n'est pas étudié (voir §11).

### 2.2 Création d'un objet à partir de ses données

```
item_create_from_item_data 8C1635AC (ItemData *)
├── item_decode_v2_data 8C1C9C98         copie locale décodée (compatibilité v1/v2)
├── item_data_is_valid 8C1CA118          id libre, entrée ItemPMT existante
├── item_id_note_used 8C195A24
└── table par type 8C322D40 [data1[0]], 5 entrées :
    [0] item_create_weapon_by_code 8C16351C -> weapon_create_funcs 8C322AD0 [data1[1] < 0x89]
                                           sinon weapon_v2_create_funcs 8C322CF4 [type v2 < 15]
    [1] item_create_armor_by_subtype 8C16357C -> item_armor_subtype_handler_table 8C322D30 [data1[1]]
            [1] TItemProArmor_create 8C0E6FB8  [2] TItemProShield_create 8C0E85D8
            [3] TItemProUnit_create 8C17B728
    [2] TItemMag_create 8C07D37C
    [3] TItemObject_create_by_type 8C0E74A8 -> item_object_create_funcs 8C313A34 [data1[1] < 0xF]
    [4] TItemMoney_create 8C1036DC
```

Preuve : `tests/mwshc/units/areas_8C1630BC.cpp` (8C1635AC, 8C16351C, 8C16357C). Le contenu des tables
a été relu dans `build/baserom.bin` (mots de 8C322D30 à 8C322D50 et de 8C313A30 à 8C313A6C) :
analyse certaine. La table 8C322D40 n'a pas de nom dans `symbols/` ; la preuve l'appelle localement
`item_class_create_funcs_8C322D40`.

Tous les constructeurs passent par 8C0735E4 `TItem_ctor` (prouvé, `tests/mwshc/units/TItem.cpp`), qui :
recopie `id` et les octets 0..2 de l'`ItemData`, masque le code (8C0751A4 `TItem_init_code_xor`),
choisit le modèle, place l'objet (sol si 8C4EBD40 `item_creating_set_entry` est posé, sinon « nulle
part ») et l'insère dans 8C4794F8 `item_table` par 8C0746E0 `item_table_insert`. Si l'`id` vaut -1,
il en alloue un : 8C195A7C `make_drop_item_id` en séquence 16, sinon 8C1952C8 `alloc_item_id`.

### 2.3 Objet laissé par un ennemi ou une caisse

Seul le chef de partie (« leader ») tire l'objet. Les autres clients envoient une demande.

```
ennemi mort : enemy_request_item_drop 8C1633A0          caisse : box_request_item_drop 8C163278
   (garde area_allows_item_drops 8C164104 ; chef sur un autre étage ou moi = chef)
   └── 6x60 -> send_to_leader_or_dispatch_offline 8C036CA8
chez le chef : sub6x60_handler 8C19547C
├── rt_index != 0x30 : drop_enemy_item_6x5F 8C19550C
│   ├── make_drop_item_id 8C195A7C, état map_enemy_states 8C47F810 [entité].drop = 0xFFFF
│   └── item_drop_enemy_item_in_area 8C158D1C
│       ├── item_drop_resolve_area 8C1642C4        (pointeur de fonction de ItemDLL.dll)
│       └── item_drop_generate_enemy_item 8C219B04 (TItemDrop, zone - 1)
├── rt_index == 0x30 et ignore_def : drop_box_random_item_6x5F 8C19569C
│   └── item_drop_box_item_in_area 8C158CDC -> item_drop_generate_box_item 8C2199F0
└── rt_index == 0x30 sinon : drop_box_defined_item_6x5F 8C195884
    └── item_drop_common_variances_in_area 8C158C9C -> item_drop_generate_common_variances 8C21979C
puis item_data_is_valid, item_encode_v2_data 8C1C9980, envoi 6x5F (send_subcommand 8C036BEC)
tous les clients : sub6x5F_handler 8C1953B0
└── floor_item_create_from_drop 8C1631C8
    ├── item_create_from_item_data 8C1635AC (si l'étage est le courant)
    ├── item_object_place_on_floor 8C073A6C
    └── floor_item_register 8C195318 -> floor_item_list_insert 8C1928C8
```

Preuves : `tests/mwshc/units/areas_8C1630BC.cpp`, `tests/mwshc/units/subcommand_handlers_8C1951DC.cpp`
(8C1953B0, 8C19550C, 8C19569C, 8C195884), `tests/mwshc/units/unit_8C15838C.cpp`. 8C19547C
`sub6x60_handler` n'a pas de ligne dans `symbols/proofs.csv` : analyse certaine
(`build/src/game/units/subcommand_handlers.c`). Le format exact des paquets 6x60 et 6x5F est au lot 2.

### 2.4 Tirage dans `TItemDrop` (ennemi)

```
item_drop_generate_enemy_item 8C219B04 (d, type = rt_index, zone, item)
├── ItemData_clear 8C1C833C ; type > 51 -> rien
├── item_drop_rand_int(100, flux 0) < ItemPT.enemy_drop_rate[type] ?   sinon rien
├── rare : item_drop_rare_allowed 8C21A284 et table rare 8C516410 -> item_drop_create_rare_item 8C219200
├── genre : défi -> 1 + rand(2) ; sinon rand(3) : 0 meseta, 1 outil, 2 ItemPT.enemy_item_kind[type]
├── meseta : plage ItemPT.enemy_meseta[type]
└── item_drop_generate_common_variances 8C21979C (switch data1[0])
    ├── arme : item_drop_generate_weapon 8C219308 (type, grind, bonus, spécial, non identifié)
    ├── armure : item_drop_generate_armor_slots_and_bonuses 8C219680, unités item_drop_generate_unit 8C21A0E8
    ├── mag : item_drop_generate_mag_variances 8C219718
    └── outil : poids ItemPT +0x3C/+0x40/+0x44
    puis item_drop_apply_mode_restrictions 8C21A2E8 (quête, défi, règles de bataille)
```

Preuve : `tests/mwshc/units/TItemDrop.cpp` (toutes les fonctions citées sauf
item_drop_apply_mode_restrictions, prouvée dans le même fichier en fin d'unité).

### 2.5 Ramassage

```
joueur local près de l'objet : TItem_on_player_action 8C073C5C (slot 14)
└── player_can_receive_item_obj 8C02300C ; envoi 6x5A au chef
chef : sub6x5A_handler 8C195824 : floor_item_find_by_id 8C192A28 -> envoi 6x59
tous : sub6x59_handler 8C073CFC
├── objet vivant : get_item_by_id 8C074838 -> floor_item_handle_pickup 8C073DF4
└── objet seulement listé : item_create_from_item_data 8C1635AC puis floor_item_handle_pickup
    └── méthode +0x4C du joueur (accepte) ; item_set_location 8C074BA8 (1 = sac)
        TObjPlayer_pick_up_item 8C0230E4 (slot 74 de TObjAction) range l'objet dans le TPlyItem
```

Preuves : `tests/mwshc/units/TItem.cpp`, `tests/mwshc/units/subcommand_handlers_8C1951DC.cpp`,
`tests/mwshc/units/TObjPlayer_8C01E5C0.cpp`. La meseta (`data1[0] == 4`) saute le test de place.

### 2.6 Équipement, usage, mag

```
équiper : player_send_equip_item 8C02231C (6x25) ; tous : sub6x25_handler 8C022388
          -> player_on_item_equipped 8C022428 -> TItem slot 19 equip (TItemEquipBase_equip 8C209F6C)
             -> slot 21 apply_bonuses (TItemEquipBase_apply_bonuses 8C20A0DC) -> slot 44, slot 42 on_equip
déséquiper : player_send_unequip_item 8C022538 (6x26) ; sub6x26_handler 8C022594
          -> slot 20 unequip (TItemEquipBase_unequip 8C20A348) -> slot 22, slot 45, slot 43
utiliser : sub6x27_handler 8C0241D0 -> TItem slot 28 use -> TItemObject slot 42 (ex. TItemObjHpRecover_use 8C2584D8)
nourrir le mag : sub6x28_handler 8C02432C -> slot 37 TItemMag_feed 8C07E210 -> slot 38 TItemMag_feed_item_data 8C07E250
jeter : sub6x2A_handler 8C023884 -> TPlyItem_drop_item_to_floor 8C16AFEC
supprimer (vente, consommation) : player_send_delete_inventory_item 8C02330C (6x29) ; sub6x29_handler 8C0233E8
créer dans le sac (quête, échange) : sub6x2B_handler 8C023C74 -> item_create_from_data 8C0735D8
```

Preuves : `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp`, `tests/mwshc/units/TItemEquipBase_8C209D30.cpp`,
`tests/mwshc/units/TItemMag.cpp`, `tests/mwshc/units/TItemObjHpRecover.cpp`, `tests/mwshc/units/TPlyItem.cpp`.
Les numéros de slot viennent de `symbols/slot-names.csv` (niveau probable, rôle tiré des appelants).

### 2.7 Boutiques, banque, tekker

```
boutique d'armes : TShopEquipmentListWindow_ctor 8C10598C -> shop_generate_equipment_list 8C18B540 (une fois)
                   -> shop_generate_weapon 8C18B788 (table WeaponRandom*.rel weapon_random_rel 8C4EC780)
boutique d'armures : TShopArmorListWindow_ctor 8C189458 -> shop_generate_armor_list 8C18F41C
                   -> shop_generate_armor_frames 8C18F490, shop_generate_armor_shields 8C18F654, shop_generate_armor_units 8C18F814
boutique d'outils : TShopItemListWindow_ctor 8C188A6C -> shop_generate_tool_list 8C190068
                   -> shop_generate_fixed_tools 8C1900FC, shop_pick_random_tools 8C1901C0, shop_generate_tech_disks 8C190350
achat : player_buy_item 8C023A44 -> player_take_meseta 8C04AD20 -> item_buy_with_new_id 8C074044 -> send_buy_item_6x5E 8C074074
        tous : sub6x5E_handler 8C0740BC
banque : TCheckRoomSequence_ctor 8C15BEA0 ; bank_deposit_item 8C15B718, bank_get_item 8C15B82C,
         bank_remove_item_amount 8C15B9C8 ; bank_items 8C4EB680 (60 x 0x18)
tekker : TShopJudgmentItemWindow_handle_judge_confirm 8C19BC78 -> tekker_judge_weapon 8C19CFE4
         -> tekker_adjust_special 8C19D050, tekker_adjust_grind 8C19D198, tekker_adjust_bonuses 8C19D2DC
```

Preuves : `tests/mwshc/units/str_TWeaponRandom.cpp`, `tests/mwshc/units/str_TArmorRandom.cpp`,
`tests/mwshc/units/str_TToolRandom.cpp`, `tests/mwshc/units/TCheckRoomSequence.cpp`,
`tests/mwshc/units/str_TJudgeItem.cpp`, `tests/mwshc/units/TShopJudgmentItemWindow.cpp`,
`tests/mwshc/units/TObjPlayer_8C01E5C0.cpp`, `tests/mwshc/units/TItem.cpp`.

## 3. Le format `ItemData` (0x14 octets)

Structure de `symbols/types/commands.h` (provenance newserv, 0x14 octets). Le jeu la manipule comme un
tableau d'octets `data1[12]`, un mot `id` en +0x0C et un mot `data2` en +0x10. Les offsets par type
ci-dessous sont lus dans les preuves (analyse certaine sauf mention).

| Octets | Arme (`data1[0]` = 0) | Armure/bouclier/unité (= 1) | Mag (= 2) | Outil (= 3) | Meseta (= 4) |
|---|---|---|---|---|---|
| +0x00 | 0 | 1 | 2 | 3 | 4 |
| +0x01 | groupe d'arme (1..0x88 ; > 0x88 : v2) | 1 armure, 2 bouclier, 3 unité | type de mag | sous-type (2 = disque) | — |
| +0x02 | variante dans le groupe | index dans la table ItemPMT | niveau (`mag_stats_to_item_data`) | index ; niveau du disque | — |
| +0x03 | grind (meulage) | — | (voir 8C1C92F8) | — | — |
| +0x04 | spécial (bit 0x80 : non identifié) | — | — | technique du disque | — |
| +0x05 | type v2 encodé (compat. v1) | nombre d'emplacements (armure) | — | quantité (empilables) | — |
| +0x06..+0x0B | 3 paires {attribut, valeur} ; nom des armes de rang S | s16 +6 bonus DFP (unité : modificateur), s16 +8 bonus EVP | statistiques compactées | — | — |
| +0x0C | `id` (identifiant d'objet, u32) | idem | idem | idem | idem |
| +0x10 | `data2` | | stats du mag | | montant ; en boutique : prix |

Sources : 8C219308 `item_drop_generate_weapon` (octets 1, 2), 8C21943C
`item_drop_generate_weapon_grind` (octet 3), 8C2195EC `item_drop_generate_weapon_special` (octet 4),
8C219594 `item_drop_set_unidentified_flag` (bit 0x80), 8C219488 `item_drop_generate_weapon_bonuses`
(octets 6..11 : type puis valeur), 8C21A258 `item_drop_generate_armor_slot_count` (octet 5),
8C1C989C `item_armor_set_dfp_bonus` et 8C1C98A8 `item_armor_set_evp_bonus` (s16 +6/+8),
8C1C98B4 `item_unit_set_modifier` (s16 +6), 8C1C7A10 `item_set_stack_count` (octet 5),
8C21976C `item_drop_clear_tool_if_invalid` (disque : octet 4 technique < 19, octet 2 niveau < 30),
8C1C7A68 `item_make_meseta` (+0x10), 8C023A44 `player_buy_item` (prix = `data2` x quantité),
8C1C9F14 `srank_name_decode` (octets 6..11). Toutes prouvées (`tests/mwshc/units/TItemDrop.cpp`,
`tests/mwshc/units/item.cpp`, `tests/mwshc/units/item_8C1C7A10.cpp`,
`tests/mwshc/units/TObjPlayer_8C01E5C0.cpp`).

Règles utiles :

- 8C074894 `item_code_is_stackable` : empilable = meseta, ou outil de sous-type < 9 (prouvé,
  `tests/mwshc/units/TItem.cpp`). Pile maximale de 10 en banque (8C15BCB0 `bank_get_deposit_capacity`).
- 8C1C7A8C `item_is_identified` : faux pour une arme dont le bit 0x80 de l'octet 4 est posé.
- 8C1C8564 `item_is_rare` : vrai si la valeur d'étoiles ItemPMT dépasse 8 (prouvé,
  `tests/mwshc/units/item_8C1C82B0.cpp`).
- 8C1C9980 `item_encode_v2_data` / 8C1C9C98 `item_decode_v2_data` : conversion vers et depuis un
  format compatible v1 (armes > 0x26, etc.), appliquée à chaque envoi et à chaque réception
  (prouvé, `tests/mwshc/units/item.cpp`).

### Identifiants d'objet

| Forme | Origine | Fonction |
|---|---|---|
| compteur du joueur | objet créé par un client hors séquence 16 | 8C1952C8 `alloc_item_id` (compteurs 8C4ECE48 `item_id_counters`, lobby 8C4ECE4C `item_id_counters_lobby`) |
| `0x6010000 | n` (0x6030000 en quête, 0x6020000 en mode 8C4ECE44) | objet tiré par le chef | 8C195A7C `make_drop_item_id` |
| `0x4000000 | n` ou `0x4010000 + compteur` | objet posé par le fichier de set de la carte | 8C1957F4 `item_id_from_set_or_new` |

8C195A24 `item_id_note_used` avance le compteur du joueur `id >> 21` quand un objet reçu porte un id
de sa plage. Preuves : `tests/mwshc/units/subcommand_handlers_8C1951DC.cpp`,
`tests/mwshc/units/make_drop_item_id.cpp`. Le sens de « séquence 16 » vient de
8C195A7C `make_drop_item_id` (test `get_current_sequence() == 16` puis `is_in_quest`) : probable
qu'il s'agisse du jeu en ligne.

## 4. Classes

Hiérarchie (`symbols/class-hierarchy.csv`, colonnes ctor et dtor) :

```
TObjColli 8C26D6EC
└── TItem 8C26E500                 ctor 8C0735E4, dtor 8C073870
    ├── TItemEquipBase 8C283678     ctor 8C209D30, dtor 8C209E10
    │   ├── TItemWeapon 8C26E5CC    ctor 8C0756F4 ; ~150 filles TItemWpn* (weapon_create_funcs)
    │   ├── TItemMag 8C26F744       ctor 8C07D3C8
    │   ├── TItemProArmor 8C2731DC  ctor 8C0E7080
    │   ├── TItemProShield 8C273358 ctor 8C0E86C4
    │   └── TItemProUnit 8C27D240   ctor 8C17B774
    ├── TItemObject 8C2732A4        ctor 8C0E752C ; 12 filles TItemObj* (item_object_create_funcs)
    └── TItemMoney 8C274AF8         ctor 8C103728
TObject 8C26CAA4
├── TPlyItem 8C27B6C8              ctor 8C16A440 (inventaire d'un joueur)
├── TItemList 8C27B6F0             ctor 8C1698B0 (nœud de liste : un objet par nœud)
├── TItemDrop 8C283874             ctor 8C218E2C (tirage des objets)
├── TItemDropSub 8C28D018          ctor 8C264B5C (zone de tirage en quête)
├── TItemDropTask 8C27B6AC         ctor 8C16B774 ; filles TItemDropFromPlayer 8C27B674, TItemDropFromData 8C27B658
├── TWeaponRandom 8C27DB38, TArmorRandom 8C27DBC0, TToolRandom 8C27DC20, TJudgeItem 8C27DF30
└── TShopWindowBase 8C274D0C -> TShop*Window, TShopSequence 8C274CE4 -> TShop*Sequence, TJudgmentSequence 8C27D630
```

Les vtables citées sont dans `symbols/vtables.csv`. Niveau : celui de la colonne `confidence` de
`symbols/class-hierarchy.csv` (certain pour TItemMag, TItemProArmor, TItemProShield, TItemMoney,
TPlyItem, TItemList, TItemDrop ; probable pour les autres). Le nom d'exécution d'une `TItemWeapon`
est celui de `TItemEquipBase` (note de `symbols/class-hierarchy.csv`).

### 4.1 Slots de la vtable de `TItem` (8C26E500)

Source : `symbols/slot-names.csv` et `symbols/method-names.csv` (niveau probable pour les rôles). Offset dans la vtable = 8 + slot x 4 : la vtable mwshc commence par deux mots nuls (relu dans `build/baserom.bin` : 8C26E500 +0x08 = 8C073870, +0x84 = 8C0741B8 ; analyse certaine).

| Slot | Off. | Nom | Implémentation de base | Redéfinitions notables |
|---:|---:|---|---|---|
| 0 | +0x8 | dtor | 8C073870 `TItem_dtor` | une par classe |
| 1 | +0xC | run_task | 8C0738D4 `TItem_run_task` | — |
| 2 | +0x10 | render | 8C0739D4 `TItem_render` | — |
| 14 | +0x40 | on_player_action | 8C073C5C `TItem_on_player_action` | — |
| 15 | +0x44 | validate | 8C073B94 `TItem_validate` | 8C0762E8 `TItemWeapon_validate`, 8C07D928 `TItemMag_validate`, 8C0E7414 `TItemProArmor_validate` |
| 16 | +0x48 | update_in_inventory | 8C0739D0 `TItem_update_in_inventory` | 8C07D9B8 `TItemMag_update_in_inventory` |
| 17 | +0x4C | update_equipped | 8C0739CC `TItem_update_equipped` | 8C076318 `TItemWeapon_update_equipped`, 8C07D9C4 `TItemMag_update_equipped` |
| 18 | +0x50 | set_equip_slot | 8C022534 `TItem_set_equip_slot` | TItemEquipBase |
| 19 | +0x54 | equip | 8C02252C `TItem_equip` | 8C209F6C `TItemEquipBase_equip` |
| 20 | +0x58 | unequip | 8C0226C0 `TItem_unequip` | 8C20A348 `TItemEquipBase_unequip` |
| 21 | +0x5C | apply_bonuses | 8C024C80 `TItem_apply_bonuses` | 8C20A0DC `TItemEquipBase_apply_bonuses` |
| 22 | +0x60 | remove_bonuses | 8C024C84 `TItem_remove_bonuses` | 8C20A474 `TItemEquipBase_remove_bonuses` |
| 27 | +0x74 | discard | 8C074D10 `TItem_discard` | 8C20A56C `TItemEquipBase_discard` |
| 28 | +0x78 | use | 8C022C9C `TItem_use` | TItemObject (appelle son slot 42) |
| 29 | +0x7C | get_attack_flags | 8C027388 `TItem_get_attack_flags` | 8C07684C `TItemWeapon_get_attack_flags` |
| 31 | +0x84 | get_item_data | 8C0741B8 `TItem_get_item_data` | 8C075F48 `TItemWeapon_get_item_data`, 8C07D754 `TItemMag_get_item_data`, 8C0E73B4 `TItemProArmor_get_item_data`, 8C103778 `TItemMoney_get_item_data` |
| 33 | +0x8C | is_identified | 8C075698 `TItem_is_identified` | 8C077440 `TItemWeapon_is_identified` |
| 35 | +0x94 | remove_count | 8C07569C `TItem_remove_count` | 8C0E76D4 `TItemObj_remove_count` |
| 36 | +0x98 | add_count | 8C023308 `TItem_add_count` | 8C0E7714 `TItemObj_add_count` |
| 37 | +0x9C | feed | 8C0243E8 `TItem_feed` | 8C07E210 `TItemMag_feed` |
| 38 | +0xA0 | feed_item_data | 8C0756A0 `TItem_feed_item_data` | 8C07E250 `TItemMag_feed_item_data` |
| 39 | +0xA4 | trigger_effect | 8C074E1C `TItem_trigger_effect` | 8C0775D0 `TItemWeapon_trigger_effect`, 8C07DF50 `TItemMag_trigger_effect` |
| 42 | +0xB0 | on_equip (TItemEquipBase) / use (TItemObject) | 8C20A0D8 `TItemEquipBase_on_equip` | 8C075CC4 `TItemWeapon_on_equip`, 8C07D5A4 `TItemMag_on_equip`, 8C0E71E4 `TItemProArmor_on_equip` ; TItemObject : 8C0E76D0 `TItemObject_use` |
| 43 | +0xB4 | on_unequip | 8C0E74A4 `TItemEquipBase_on_unequip` | 8C075E84 `TItemWeapon_on_unequip`, 8C07D680 `TItemMag_on_unequip` |
| 46 | +0xC0 | apply_extra_bonuses | 8C0800BC `TItemEquipBase_apply_extra_bonuses` | 8C075E24 `TItemWeapon_apply_extra_bonuses`, 8C17BA14 `TItemProUnit_apply_extra_bonuses` |
| 47 | +0xC4 | remove_extra_bonuses | 8C0800C0 `TItemEquipBase_remove_extra_bonuses` | 8C075EEC `TItemWeapon_remove_extra_bonuses` |

**Offsets.** Les notes de `symbols/slot-names.csv` (« slot 31 (+0x84) ») suivent la même convention
8 + 4 x slot. Pour remplacer une méthode, écrire le nouveau pointeur à `vtable + 8 + 4 x slot` dans
1ST_READ (zone `game_vtables` de `symbols/memory-map.csv`, lecture seule à l'exécution mais modifiable
dans le fichier). Une fille qui hérite sans redéfinir a sa propre copie du pointeur : patcher la vtable
de chaque classe visée (voir aussi [40-patch-sh4.md](40-patch-sh4.md), lot 4).

### 4.2 Sous-classes concrètes : fabriques

| Table | Adresse | Entrées | Contenu | Niveau |
|---|---|---:|---|---|
| armes v1 | 8C322AD0 `weapon_create_funcs` | 137 lues (0x89) | [0] nul, [1] `TItemWpnSaber_create`… indexé par l'octet 1 | certain (`symbols/data-tables.csv`) |
| armes v2 (`weapon_v2_create_funcs`, nom local de la preuve) | 8C322CF4 | 15 | indexé par le type v2 encodé | analyse certaine (preuve 8C16351C) |
| armures | 8C322D30 `item_armor_subtype_handler_table` | 4 | [0] nul, [1] armure, [2] bouclier, [3] unité | analyse certaine (relu) |
| type d'objet | 8C322D40 (sans nom) | 5 | arme, armure, mag, outil, meseta | analyse certaine (relu) |
| outils | 8C313A34 `item_object_create_funcs` | 15 | HP, TP, disque, Sol, Moon, Star, Recovery, Teleport, TrapVision, (défaut), WpnPowerUp, StatusUp, MagChanger, (défaut), (défaut) | certain |

`symbols/data-tables.csv` donne 152 entrées pour 8C322AD0 : elle compte aussi la table v2 qui suit
(8C322AD0 + 0x89 x 4 = 8C322CF4). Le code lit au plus 0x89 entrées (8C16351C).

## 5. Structures et offsets

### 5.1 `TItem` (champs propres, `symbols/class-fields.csv`)

| Off. | Taille | Nom | Rôle | Niveau |
|---:|---:|---|---|---|
| +0x20 | 2 | (TObjColli) entity_id | id d'entité au sol, -1 sinon | probable |
| +0xE4 | 2 | hold_state | 0 sol, 1 sac, 2 équipé, 3 nulle part (switch de 8C0738D4 `TItem_run_task`) | prouvé |
| +0xE6 | 2 | owner_id | id du joueur propriétaire, 0xFFFF sinon | prouvé |
| +0xE8 | 4 | item_id | identifiant (clé de 8C4794F8 `item_table`) | certain |
| +0xEC | 4 | inventory_flags | bits 4 et 8 : équipé ; 0x40 : caché | probable |
| +0xF0 | 4 | discarded | 1 après slot 27 | prouvé |
| +0x120 | 4 | claim_frames | délai de la demande de ramassage | probable |
| +0x124 | 4 | item_texlist | | spéculatif |
| +0x128 | 4 | item_mesh | | spéculatif |
| +0x130 | 4 | encoded_item_code | `(b0 << 16 | b1 << 8 | b2) XOR adresse` (8C0751A4 `TItem_init_code_xor`) | prouvé |
| +0x134 | 1 | item_data1_0 | type (octet 0) | prouvé |
| +0x135 | 1 | f_0135 | octet aléatoire | prouvé |
| +0x136 | 1 | item_data1_1 | octet 1 | prouvé |
| +0x138 | 1 | item_data1_2 | octet 2 | prouvé |
| +0x13C | 4 | owner | `TObjPlayer *` du propriétaire (recalculé à chaque trame) | prouvé |

Les champs prouvés le sont par 8C0735E4 `TItem_ctor` et 8C0738D4 `TItem_run_task`
(`tests/mwshc/units/TItem.cpp`).

### 5.2 `TItemEquipBase`, `TItemWeapon`, `TItemMag`, `TItemObject`

| Classe | Off. | Nom | Rôle |
|---|---:|---|---|
| TItemEquipBase | +0x140 | equip_slot | 1 mag, 2 armure, 3 bouclier, 6 arme, 9..12 unités (note du slot 18) |
| TItemEquipBase | +0x144..+0x150 | bonus_stat_atp…lck | bonus de stats ajoutés au porteur |
| TItemEquipBase | +0x168..+0x16C | bonus_min_atp, bonus_max_atp, bonus_min_ata | |
| TItemEquipBase | +0x198..+0x1A2 | bonus_resist_* | résistances |
| TItemEquipBase | +0x1B8, +0x1BA | bonus_hp_materials, bonus_tp_materials | |
| TItemEquipBase | +0x1C0 | equip_flags | bit 1 : actif (slots 44/45) |
| TItemWeapon | +0x1E4 | grind | |
| TItemWeapon | +0x1E5 | max_grind | |
| TItemWeapon | +0x1E6 | special | |
| TItemWeapon | +0x1E7 | weapon_kind | |
| TItemWeapon | +0x228..+0x230 | create_hit_effect, create_shot, create_effect | pointeurs de fonction d'effet |
| TItemMag | +0x1E4..+0x1EE | mag_iq, mag_synchro, mag_def, mag_pow, mag_dex, mag_mind | statistiques |
| TItemMag | +0x1F0, +0x1F1 | photon_blast_flags, photon_blasts | |
| TItemMag | +0x204 | pmt_feed_table | indice de table de repas (8C07FDA8 `TItemMag_load_pmt_params`) |
| TItemMag | +0x209..+0x20C | on_pb_full_effect, on_low_hp_effect, on_death_effect, on_boss_effect | |
| TItemObject | +0x140 | effect_amount | quantité soignée, etc. |
| TItemObject | +0x141 | technique_id | |
| TItemObject | +0x144 | count_xor | quantité masquée (slots 35/36) |

Source : `symbols/class-fields.csv` (provenance `code+analysis`, niveau probable sauf `count_xor`
certain). Les filles d'arme (`TItemWpn*`) ajoutent leurs propres champs ; voir [34-combat.md](34-combat.md).

### 5.3 Inventaire : `TPlyItem`, `TItemList`, entrée d'inventaire

```
TObjPlayer +0xBC8 ply_item ──> TPlyItem (0x1B4)
                               +0x1AC item_list ──> TItemList racine (0x24)
                                                    enfants TItemList (un par objet) +0x20 item ──> TItem
TObjPlayer +0xBCC [13]  objets équipés par emplacement (8C03B8A0 `TObjPlayer_get_equipped_item`)
           +0xBD0 mag, +0xBD4 armure, +0xBD8 bouclier, +0xBE4 arme
```

| Structure | Off. | Nom | Rôle | Source |
|---|---:|---|---|---|
| TPlyItem | +0x20 | item_count | | `symbols/class-fields.csv` |
| TPlyItem | +0x48 | drop_queue_vptr | sous-objet file de largage (8 places, 8C16C24C `item_drop_queue_add`) | prouvé |
| TPlyItem | +0x1AC | item_list | racine de la liste | prouvé (8C023D38 `TObjPlayer_create_inventory`) |
| TItemList | +0x20 | item | l'objet du nœud | prouvé |
| entrée d'inventaire (0x1C) | +0x00 | hold | état (= `hold_state`) | prouvé (8C16B610 `TItem_to_inventory_entry`) |
| | +0x04 | flags | = `inventory_flags` (bit 8 : équipé) | prouvé |
| | +0x08 | data | `ItemData` (0x14) | prouvé |

Capacité : 30 objets (8C16B320 `TPlyItem_build_sort_array` borne 1..30 ; 8C0744D0
`char_file_upgrade_inventory` alloue 30 entrées de 0x1C). Dans le fichier de personnage
(8C4EC4E0 `char_file_part1`), l'inventaire est : octet 0 = nombre, entrées de 0x1C dès +4
(8C16B65C `char_inventory_remove_by_id`, prouvé). Les données de joueur reçues du réseau portent le
nombre en +0x13C et les entrées en +0x140 (8C07424C `player_data_encode_items_v2`, prouvé).

Les parcours de liste utilisent des globales de travail (pas de paramètre) : 8C4EBEA8
`item_search_id`, 8C4EBEB0 `item_list_search_counter`, 8C4EBEB8 `item_list_collect_cursor`,
8C4EBEC0 `item_list_export_cursor`, 8C4EBED8 `item_list_remove_type`. Ces fonctions ne sont pas
réentrantes (voir Pièges).

### 5.4 Banque

| Adresse | Nom | Contenu |
|---|---|---|
| 8C4EB680 | `bank_items` | 60 entrées de 0x18 : `ItemData` (0x14), u16 +0x14 quantité, u16 +0x16 présence |
| 8C4EBC20 | `bank_item_count` | nombre d'objets (< 60 : 8C15BE38 `bank_has_free_slot`) |
| 8C4EBC24 | `bank_meseta` | meseta en banque |

Copie depuis et vers le fichier de personnage : 8C15B640 `bank_load_from_char_file` et 8C15B6C4
`bank_save_to_char_file` (8C4EC4E4 `char_file_part2` +0x244 nombre, +0x248 meseta, +0x24C 0x5A0 octets
d'entrées). Preuve : `tests/mwshc/units/TCheckRoomSequence.cpp`. Niveau : prouvé pour le code ;
noms des globales probables (`symbols/globals.csv`). Le fichier de personnage est un domaine patché :
ces offsets viennent du code, pas des dumps.

### 5.5 Objets au sol

| Adresse | Nom | Contenu |
|---|---|---|
| 8C4794F8 | `item_table` | `TItem *[1024]` triés par `item_id` (recherche dichotomique 8C074838 `get_item_by_id`) |
| 8C4794EC | `item_table_count` | nombre d'entrées utiles |
| 8C4794E0 | `item_object_parent` | parent `TObject` des objets créés au sol |
| 8C4ECDC0 | `floor_items_array` | tableau de 0x6C0 entrées de 0x24 (objets listés par étage, vivants ou non) |
| 8C4ECDC4 | `floor_items_table0` | tables par étage (0x48 octets) |

Entrée d'objet au sol (0x24 octets, 8C195670 `floor_item_entry_init_8C195670`, 8C1631C8
`floor_item_create_from_drop`) : +0x00 étage (s8), +0x04 x, +0x08 z, +0x0C salle (s16), +0x10
`ItemData` (l'id est donc en +0x1C, clé de 8C1928C8 `floor_item_list_insert`). Niveau : analyse
certaine pour les offsets lus dans les preuves.

### 5.6 `ItemPMT` (paramètres des objets, fichier du disque)

`ItemPMT.prs` est chargé dans le tas au démarrage (8C1583D4 `item_pmt_load`, 0x6800 octets). Sa racine
`ItemPMTRoot` (`symbols/types/globals.h`, 0x44 octets, provenance newserv RootV2, niveau certain) est
dans 8C4EB5A4 `item_pmt_root`.

| Off. racine | Champ | Accesseur | Entrée |
|---:|---|---|---|
| +0x04 | weapon_table | 8C158550 `item_pmt_get_weapon` | 0x18 octets, par groupe 1..0x88 |
| +0x08 | armor_table | 8C1584B4 `item_pmt_get_armor_or_shield` | 0x18 octets (+0x12 plage DFP, +0x13 plage EVP) |
| +0x0C | unit_table | 8C1584F4 `item_pmt_get_unit` | 0x0C octets |
| +0x10 | tool_table | 8C158520 `item_pmt_get_tool` | 0x10 octets, 15 sous-types |
| +0x14 | mag_table | 8C158590 `item_pmt_get_mag` | 0x14 octets |
| +0x18 | weapon_kind_table | 8C158810 `item_pmt_get_weapon_kind` | octet par groupe < 0x89 |
| +0x1C | photon_color_table | 8C158494 `item_pmt_get_photon_color` | 0x24 octets |
| +0x20 | weapon_range_table | 8C1585BC `item_pmt_get_weapon_range` | 0x14 octets |
| +0x24, +0x28 | sale divisors | 8C158834 `item_pmt_get_sale_divisor` | flottant |
| +0x2C | mag_feed_table | 8C158904 `item_pmt_get_mag_feed_entry` | 8 tables, entrées de 8 octets |
| +0x30 | star_value_table | 8C15892C `item_pmt_get_star_value` | octet |
| +0x34 | special_table | 8C158954 `item_pmt_get_special` | 2 mots par spécial (< 0x29) |
| +0x3C | stat_boost_table | 8C158BC8 `item_pmt_get_stat_boost` | 6 octets |

Toutes les fonctions sont prouvées (`tests/mwshc/units/unit_8C15838C.cpp`). Point d'entrée commun par
objet : 8C1C7BC0 `item_get_pmt_entry` (switch sur l'octet 0, prouvé).

### 5.7 `TItemDrop` et l'ItemPT

`TItemDrop` (vtable 8C283874) : +0x20 table d'init mélangée, +0x24 tableau de 17 générateurs
`PSOV2Encryption` (0xE8 octets chacun). 8C219CC8 `item_drop_rand_int` prend le flux n° s (< 16,
sinon le 17e) ; graine tirée de `rand()` à la construction. Fichiers : `ItemPT.afs` (lecteur
8C516400 `item_drop_afs0`), `ItemRT.afs` (8C516404 `item_drop_afs1`), `ItemCT.afs` (mode défi,
8C516408 `item_drop_afs2`). Indice de fichier = section id + 10 x difficulté (0..40) ; en défi,
10 x difficulté. Données courantes : 8C51640C `item_drop_pt_data`, 8C516410 `item_drop_rare_table`.
Rechargement si la difficulté, la section id ou le mode défi changent : 8C219F28
`item_drop_tables_reload`. Tout est prouvé (`tests/mwshc/units/TItemDrop.cpp`).

Disposition de l'ItemPT (structure locale de la preuve, écrite d'après le désassemblage) :

| Off. | Contenu | Utilisé par |
|---:|---|---|
| +0x00 | poids des 12 groupes d'armes | 8C219308 `item_drop_generate_weapon` |
| +0x04, +0x08 | base et pas de variante par groupe | idem |
| +0x0C | poids du grind | 8C21943C `item_drop_generate_weapon_grind` |
| +0x10 | poids des types d'armure | |
| +0x14 | poids du nombre d'emplacements | 8C21A258 `item_drop_generate_armor_slot_count` |
| +0x18 | plages de meseta par type d'ennemi | 8C219B04 `item_drop_generate_enemy_item` |
| +0x1C | taux de largage (%) par type d'ennemi | idem |
| +0x20 | genre d'objet par type d'ennemi | idem |
| +0x24 | plages de meseta des caisses par zone | |
| +0x28, +0x2C, +0x30 | valeurs, zones et types des bonus d'arme | 8C219488 `item_drop_generate_weapon_bonuses` |
| +0x34, +0x38 | multiplicateur et pourcentage de spécial par zone | 8C2195EC `item_drop_generate_weapon_special` |
| +0x3C, +0x40, +0x44 | poids des outils, des techniques, niveaux des disques | 8C21979C `item_drop_generate_common_variances` |
| +0x4C | étoiles des unités par zone | 8C21A0E8 `item_drop_generate_unit` |
| +0x50 | genre d'objet des caisses (7 x 10) | 8C2199F0 `item_drop_generate_box_item` |

Table rare (8C516410) : +0x00 4 octets par type d'ennemi {probabilité codée, octets 0..2 de l'objet},
+0x04 nombre d'entrées de caisse, +0x08 zones, +0x0C objets. Probabilité : `(2 << max(0, (p >> 3) - 4))
x ((p & 7) + 7)` comparée à un tirage sur 2^32 (8C219200 `item_drop_create_rare_item`, prouvé).

## 6. Fonctions clés

### 6.1 Objets et données

| Adresse | Nom | Rôle | Niveau | Preuve |
|---|---|---|---|---|
| 8C0735E4 | `TItem_ctor` | construit tout objet ; id ; insertion dans la table | prouvé | `tests/mwshc/units/TItem.cpp` |
| 8C0738D4 | `TItem_run_task` | switch sur `hold_state` : sol (ramassage), sac, équipé | prouvé | idem |
| 8C1635AC | `item_create_from_item_data` | fabrique par type | prouvé | `tests/mwshc/units/areas_8C1630BC.cpp` |
| 8C163620 | `item_object_create_from_set` | objet posé par le set de la carte (aléatoire si +0x2C nul) | prouvé | idem |
| 8C163B1C | `area_create_item_objects` | création des objets de la zone à l'entrée | prouvé | idem |
| 8C16380C | `player_check_item_requirements` | classe, niveau, stats requis | prouvé | idem |
| 8C0741B8 | `TItem_get_item_data` | reconstruit l'`ItemData` depuis l'objet | prouvé | `tests/mwshc/units/TItem.cpp` |
| 8C074BA8 | `item_set_location` | 0 sol (entité enregistrée), 1 sac, 2 équipé, 3 rien | prouvé | idem |
| 8C1C833C | `ItemData_clear` | remise à zéro (0x14 octets) | prouvé | `tests/mwshc/units/item_8C1C82B0.cpp` |
| 8C1C7BC0 | `item_get_pmt_entry` | entrée ItemPMT de l'objet | prouvé | `tests/mwshc/units/item_8C1C7A10.cpp` |
| 8C1C7AB0 | `item_get_star_count` | étoiles (rareté) | prouvé | idem |
| 8C1C8370 | `item_compute_price` | prix de vente (arme : `(atp_max + grind)^2 / diviseur x somme(100 + attributs) / 100 + étoiles_spécial^2 x 1000`) | prouvé | `tests/mwshc/units/item_8C1C82B0.cpp` |
| 8C1C93B8 | `item_test_usage_flags` | drapeaux d'usage pour le menu (équipable, utilisable…) | prouvé | `tests/mwshc/units/item.cpp` |
| 8C1CA118 | `item_data_is_valid` | id libre et entrée ItemPMT existante | prouvé | idem |
| 8C1C7C74 | `item_get_display_name` | nom affiché | prouvé | `tests/mwshc/units/str_d_s.cpp` |
| 8C075444 | `player_learn_technique` | disque de technique : apprend (technique < 0x13, niveau < 0x1E) | prouvé | `tests/mwshc/units/TItem.cpp` |

### 6.2 Inventaire et équipement

| Adresse | Nom | Rôle | Niveau | Preuve |
|---|---|---|---|---|
| 8C023D38 | `TObjPlayer_create_inventory` | alloue TPlyItem (0x1B4) et la TItemList racine | prouvé | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 8C023E44 | `TObjPlayer_equip_item` | équipe une entrée d'inventaire au chargement | prouvé | idem |
| 8C0230E4 | `TObjPlayer_pick_up_item` | range un objet ramassé (slot 74) | prouvé | idem |
| 8C02303C | `player_can_receive_item` | place libre, pile, meseta < 999999 | prouvé | idem |
| 8C023BB4 | `player_create_inventory_item` | crée un objet dans le sac (id alloué si -1) | prouvé | idem |
| 8C02349C | `player_drop_inventory_item` | jette un objet (file de largage) | prouvé | idem |
| 8C0235B4 | `player_drop_meseta` | jette de la meseta | prouvé | idem |
| 8C04ACF8 | `player_add_meseta` | meseta += n, borne 999999 (stats +0x20) | prouvé | `tests/mwshc/units/TObjAction_8C043774.cpp` |
| 8C04AD20 | `player_take_meseta` | retire si possible | prouvé | idem |
| 8C16A5B8 | `TPlyItem_find_item_by_id` | entrée d'inventaire par id | prouvé | `tests/mwshc/units/TPlyItem.cpp` |
| 8C16AF34 | `TPlyItem_consume_item` | retire n ; détruit l'objet à 0 (slot 27) | prouvé | idem |
| 8C16AFEC | `TPlyItem_drop_item_to_floor` | réception 6x2A : objet du sac au sol | prouvé | idem |
| 8C16B0F4 | `TPlyItem_export_inventory` | entrées de 0x1C (sauvegarde, envoi) | prouvé | idem |
| 8C209F6C | `TItemEquipBase_equip` | slot 19 : état 2, bonus, activation | prouvé | `tests/mwshc/units/TItemEquipBase_8C209D30.cpp` |
| 8C20A0DC | `TItemEquipBase_apply_bonuses` | slot 21 : stats, résistances, matériaux | prouvé | idem |

### 6.3 Tirage et sol

| Adresse | Nom | Rôle | Niveau | Preuve |
|---|---|---|---|---|
| 8C1633A0 | `enemy_request_item_drop` | demande 6x60 à la mort d'un ennemi | prouvé | `tests/mwshc/units/areas_8C1630BC.cpp` |
| 8C163278 | `box_request_item_drop` | demande 6x60 d'une caisse | prouvé | idem |
| 8C19547C | `sub6x60_handler` | aiguillage chez le chef | analyse certaine | `build/src/game/units/subcommand_handlers.c` |
| 8C19550C | `drop_enemy_item_6x5F` | tire et diffuse l'objet d'ennemi | prouvé | `tests/mwshc/units/subcommand_handlers_8C1951DC.cpp` |
| 8C219B04 | `item_drop_generate_enemy_item` | taux, rare, genre, variances | prouvé | `tests/mwshc/units/TItemDrop.cpp` |
| 8C2199F0 | `item_drop_generate_box_item` | objet de caisse | prouvé | idem |
| 8C21A2E8 | `item_drop_apply_mode_restrictions` | filtre quête, défi, bataille | prouvé | idem |
| 8C21A284 | `item_drop_rare_allowed` | rares : hors quête, hors défi, pas tricheur (8C4EBD54 `cheater_flag`) | prouvé | idem |
| 8C1953B0 | `sub6x5F_handler` | création chez tous les clients | prouvé | `tests/mwshc/units/subcommand_handlers_8C1951DC.cpp` |
| 8C1631C8 | `floor_item_create_from_drop` | objet vivant + entrée de liste | prouvé | `tests/mwshc/units/areas_8C1630BC.cpp` |
| 8C192A28 | `floor_item_find_by_id` | recherche par étage et id | prouvé | `tests/mwshc/units/str_TItemCondition.cpp` |

### 6.4 Boutiques, banque, tekker

| Adresse | Nom | Rôle | Niveau | Preuve |
|---|---|---|---|---|
| 8C1A09E8 | `shop_params_init` | section, difficulté, drapeaux « liste générée » à 0 | prouvé | `tests/mwshc/units/unit_8C1A09E8.cpp` |
| 8C18B47C | `weapon_random_table_load` | `WeaponRandom{Normal,Hard,VeryHard,Ultimate}.rel` | prouvé | `tests/mwshc/units/str_TWeaponRandom.cpp` |
| 8C18B540 | `shop_generate_equipment_list` | liste d'armes (10, 12 ou 16 articles selon le niveau) | prouvé | idem |
| 8C18BCCC | `shop_item_count_for_level` | nombre d'articles par niveau (constantes dans le code) | prouvé | idem |
| 8C18F3D8 | `armor_random_table_load` | `ArmorRandom.rel` | prouvé | `tests/mwshc/units/str_TArmorRandom.cpp` |
| 8C190024 | `tool_random_table_load` | `ToolRandom.rel` | prouvé | `tests/mwshc/units/str_TToolRandom.cpp` |
| 8C023A44 | `player_buy_item` | place, meseta, id, 6x5E | prouvé | `tests/mwshc/units/TObjPlayer_8C01E5C0.cpp` |
| 8C15B718 | `bank_deposit_item` | empile (outils) ou prend un emplacement libre | prouvé | `tests/mwshc/units/TCheckRoomSequence.cpp` |
| 8C15BB2C | `bank_stack_tool` | empilement des outils | prouvé | idem |
| 8C19CFA0 | `judge_item_table_load` | `JudgeItem.rel` -> 8C4ECFA0 `judge_item_rel` | prouvé | `tests/mwshc/units/str_TJudgeItem.cpp` |
| 8C19CFE4 | `tekker_judge_weapon` | ajuste spécial, grind, bonus | prouvé | idem |
| 8C19D198 | `tekker_adjust_grind` | grind += `tekker_delta_values`[tirage], borné par le max ItemPMT | prouvé | idem |

## 7. Globales clés

| Adresse | Nom | Type | Rôle | Niveau |
|---|---|---|---|---|
| 8C4EB5A0 | `item_pmt` | RelFile * | fichier ItemPMT chargé | certain |
| 8C4EB5A4 | `item_pmt_root` | ItemPMTRoot * | racine des tables de paramètres | certain |
| 8C4EB5A8 | `item_drop` | TItemDrop * | instance unique du tirage | probable |
| 8C51640C | `item_drop_pt_data` | ItemPT * | ItemPT courante (section, difficulté) | probable |
| 8C516410 | `item_drop_rare_table` | | table rare courante | probable |
| 8C341DB8 | `item_drop_section_id` | s32 | section id du tirage | probable |
| 8C480EC0 | `difficulty` | u32 | 0 Normal … 3 Ultimate | probable |
| 8C4EBD54 | `cheater_flag` | u32 | 1 : plus de rares | probable |
| 8C4EBD5C | `item_dll_file` | | `ItemDLL.dll` (fonctions de comparaison et de zone) | probable |
| 8C4794F8 | `item_table` | TItem *[1024] | objets vivants triés par id | probable |
| 8C4EB680 | `bank_items` | u32[60][6] | banque | probable |
| 8C4EC780 | `weapon_random_rel` | | table de boutique d'armes | probable |
| 8C4ECA64 | `armor_random_rel` | | table de boutique d'armures | probable |
| 8C4ECD94 | `tool_random_rel` | | table de boutique d'outils | probable |
| 8C4EC784 | `shop_equipment_list` | u32[16][5] | articles d'armes (ItemData, prix en +0x10) | probable |
| 8C4ED0A0 | `shop_section_id` | s32 | section id des boutiques et du tekker | probable |
| 8C4ED0A4 | `shop_player_level` | s32 | niveau + 1 | probable |
| 8C4ECFA8 | `tekker_judge_delta` | s32 | somme des ajustements (message du tekker) | probable |
| 8C42D980 | `death_drop_items` | u8[9][28] | objets équipés relevés à la mort (rempli dans `player_drop_items_on_death` ; tableau construit par `sinit_battle_rules`) | probable |
| 8C004000 | `low_ram_guard` | u32[4096] | zone qui doit rester nulle (contrôle d'intégrité) | probable |

Source : `symbols/globals.csv`. Les valeurs `pso-ram.bin` y figurent ; elles ne sont pas utilisées ici.

## 8. Tables de données : binaire ou disque

La plupart des paramètres d'objets **ne sont pas dans 1ST_READ** : ils viennent de fichiers du disque
chargés dans le tas.

| Donnée | Où | Lien dans le code |
|---|---|---|
| stats des armes, armures, unités, outils, mags ; étoiles ; spéciaux ; repas de mag | `ItemPMT.prs` (disque) | 8C1583D4 `item_pmt_load`, accesseurs §5.6 |
| taux de largage, poids, plages | `ItemPT.afs` (41 fichiers), `ItemCT.afs` (défi) | 8C219DE0 `item_drop_item_pt_load` |
| rares par section et difficulté | `ItemRT.afs` | 8C219E60 `item_drop_rare_table_load` |
| inventaire des boutiques | `WeaponRandom*.rel`, `ArmorRandom.rel`, `ToolRandom.rel` | §6.4 |
| tekker | `JudgeItem.rel` | 8C19CFA0 `judge_item_table_load` |
| comparaison d'objets, zone de tirage | `ItemDLL.dll` (code chargé !) | 8C163C7C `item_dll_compare`, 8C1642C4 `item_drop_resolve_area` |

Tables **dans le binaire** (modifiables par patch de 1ST_READ) :

| Adresse | Nom | Contenu | Niveau |
|---|---|---|---|
| 8C292F10 | `tekker_delta_values` | s8[11] : -10 -5 -3 -2 -1 0 1 2 3 5 10 (relu) | certain |
| 8C3288E8 | `section_favored_group` | u32[10] : groupe d'arme favori par section id (tekker, boutique) | probable |
| 8C2918F0 | `special_drop_ranges` | u32[4] : {8, 10, 11, 11} bornes de rang de spécial par palier (relu) | probable |
| 8C292AF0 | `shop_fixed_tool_item_table` | outils fixes de la boutique | probable |
| 8C322AD0 | `weapon_create_funcs` | fabriques d'armes | certain |
| 8C313A34 | `item_object_create_funcs` | fabriques d'outils | certain |
| 8C2EE5A0 | `enemy_names_by_rt_index` | noms des ennemis par rt_index (index de l'ItemPT et de la table rare) | probable |

Constantes en dur à connaître : borne de meseta 999999 (8C04ACF8 `player_add_meseta`), 30 places de
sac, 60 places de banque, pile max 10, soins Ultimate de Monomate/Dimate fixés à 200/400 dans
8C2584D8 `TItemObjHpRecover_use` (prouvé, `tests/mwshc/units/TItemObjHpRecover.cpp` : hors Ultimate,
la quantité vient de `effect_amount` +0x140).

## 9. Points d'accroche

1. **Changer une valeur de table du binaire.** Ex. les deltas du tekker : écrire les 11 octets de
   8C292F10 `tekker_delta_values` dans 1ST_READ (offset fichier = adresse - 8C010000). Lu seulement par
   8C19D198 `tekker_adjust_grind` et 8C19D2DC `tekker_adjust_bonuses` (indice tiré dans
   `JudgeItem.rel`). Même méthode pour 8C3288E8 `section_favored_group` (lu aussi par 8C18B788
   `shop_generate_weapon`).
2. **Changer un paramètre d'objet (ATP, prix, étoiles).** Il est dans `ItemPMT.prs`, pas dans le
   binaire. Deux voies : modifier le fichier du disque ; ou patcher après 8C1583D4 `item_pmt_load` (un
   seul appelant : 8C15838C `item_drop_system_init`) en écrivant dans les tables visées par
   8C4EB5A4 `item_pmt_root`. Accès centralisé : accrocher 8C1C7BC0 `item_get_pmt_entry` ou l'accesseur
   du §5.6 suffit pour tous les lecteurs qui passent par lui.
3. **Changer les taux de largage.** ItemPT est rechargée à chaque changement de section ou de
   difficulté (8C219F28 `item_drop_tables_reload`) : un patch des données doit se faire après
   8C219DE0 `item_drop_item_pt_load`. Plus simple : accrocher 8C219B04 `item_drop_generate_enemy_item`
   (seul appelant 8C158D1C `item_drop_enemy_item_in_area`) ou la comparaison au taux.
4. **Forcer un objet à la mort d'un ennemi.** Remplacer l'appel de 8C158D1C
   `item_drop_enemy_item_in_area` dans 8C19550C `drop_enemy_item_6x5F` : l'`ItemData` résultat est
   ensuite validée (8C1CA118 `item_data_is_valid`), encodée et diffusée en 6x5F à tous. Ne marche que
   chez le chef de partie.
5. **Ajouter une classe d'arme ou d'outil.** Écrire une fabrique dans une entrée libre :
   8C322AD0 `weapon_create_funcs` (entrée 0 nulle, entrées nulles = groupe sans classe),
   8C313A34 `item_object_create_funcs` (entrées 9, 13, 14 = `TItemObject_create` générique).
6. **Remplacer une méthode de vtable d'objet.** Ex. le slot `use` (42) de `TItemObject` pour un outil
   (vtable propre à chaque `TItemObj*`, `symbols/vtables.csv`), ou `feed_item_data` (38) de `TItemMag`
   (8C26F744, entrée en +0xA0). Offset = 8 + 4 x slot (§4.1).
7. **Changer le prix de vente.** 8C1C8370 `item_compute_price` (appelé par
   8C074CDC `item_object_compute_price`). Le prix d'achat en boutique est porté par `data2` de l'article
   généré (8C4EC784 `shop_equipment_list` +0x10).
8. **Intercepter toute création d'objet.** 8C1635AC `item_create_from_item_data` (largage, ramassage
   d'objet non vivant, 6x2B) et 8C0735E4 `TItem_ctor` (toutes les classes).
9. **Débloquer les rares partout.** 8C21A284 `item_drop_rare_allowed` (3 conditions) ; noter qu'elle est
   aussi dépliée dans 8C21A2E8 `item_drop_apply_mode_restrictions` (deux endroits à patcher).

## 10. Pièges

- **Zone 8C004000..8C008000.** 8C1630BC `item_system_init`, 8C163158 `item_system_release`,
  8C15838C `item_drop_system_init` et d'autres (`symbols/globals.csv`, `low_ram_guard`) vérifient que
  ces 0x1000 mots sont nuls et **bouclent à l'infini** sinon. Ne pas y loger de code ni de données.
- **Code chargé `ItemDLL.dll`.** 8C163C7C `item_dll_compare`, 8C163C6C `item_dll_compare_ex` et
  8C1642C4 `item_drop_resolve_area` appellent des pointeurs de fonction lus dans ce fichier
  (8C4EBD5C `item_dll_file`). Ce code n'est pas dans 1ST_READ ni dans `symbols/` : inconnu.
- **Code masqué.** Les octets 0..2 d'un objet vivant sont recopiés en +0x134/+0x136/+0x138 et protégés
  par `encoded_item_code` (+0x130, XOR avec l'adresse de l'objet). 8C075220 `item_set_code_byte1` et
  8C075310 `item_set_code_byte2` vérifient la copie avant d'écrire. Écrire directement +0x136 sans
  mettre à jour +0x130 casse la vérification (effet exact de l'échec : non étudié).
- **Quantité masquée.** `count_xor` (+0x144 de `TItemObject`) ; passer par les slots 35/36.
- **Encodage v1/v2.** Les `ItemData` circulent encodées (8C1C9980 `item_encode_v2_data`) et sont
  décodées à la réception. Une arme de groupe > 0x26 a son vrai type en octet 5 pendant le transport.
  Un patch qui lit un paquet doit décoder d'abord.
- **Le chef tire seul.** Les tirages (8C219B04 `item_drop_generate_enemy_item`) n'ont lieu que chez le
  chef ; un patch d'un client non chef n'a aucun effet en ligne. Hors ligne, 8C036CA8
  `send_to_leader_or_dispatch_offline` traite localement.
- **Générateurs du tirage.** 17 flux `PSOV2Encryption` ; chaque étape tire dans un flux fixe (0 pour le
  taux, 1 pour le genre, 6 pour les rares…). Ajouter un tirage dans un flux décale tous les suivants.
- **Globales de parcours.** Les recherches dans l'inventaire (8C16990C `TItemList_find_entry_by_id` et
  les fonctions `item_list_*_recursive`) passent leurs paramètres par des globales (8C4EBEA8
  `item_search_id`…). Elles ne sont pas réentrantes : ne pas les appeler depuis un rappel de parcours.
- **Table des objets bornée.** 8C4794F8 `item_table` a 1024 places ; 8C0746E0 `item_table_insert`
  échoue sur un id -1 et pose 8C52A860 `item_ctor_flag`.
- **Deux noms pour une table.** 8C322AD0 `weapon_create_funcs` est notée 152 entrées dans
  `symbols/data-tables.csv` ; le code n'en lit que 0x89, la suite est 8C322CF4 (table v2).
- **Domaine patché.** Les dumps en ligne (sauf `dumps/pso-ram.bin`) ont un inventaire, une banque et un
  fichier de personnage écrits par newserv : ne pas en déduire des formats.

## 11. Inconnues

- Contenu et rôle exact de `ItemDLL.dll` (fonctions `compare`, `compare_ex`, `resolve`) : à lire dans le
  fichier du disque (non versionné).
- Ordre réel d'appel des paires init/libération des tables mélangées 8C322A58 et 8C341DBC
  (8C218BB0 `shuffled_init_table_create`) : non étudié.
- Champs de `TPlyItem` entre +0x24 et +0x1AC (hors file de largage) : non nommés.
- Effet d'un échec de vérification de `encoded_item_code`.
- Format interne de `WeaponRandom*.rel`, `ArmorRandom.rel`, `ToolRandom.rel`, `JudgeItem.rel` : seuls
  les offsets lus par le code sont connus (ex. `JudgeItem.rel` +0xC et +0x10 : paires {clé, delta}).
- Sens précis de la séquence 16 et du mode 8C4ECE44 `item_id_alt_prefix` dans 8C195A7C
  `make_drop_item_id` : probable (en ligne, autre mode de jeu).

## 12. Modifier X → regarder Y

- Modifier les stats ou le prix d'un objet → `ItemPMT.prs` (disque), 8C1583D4 `item_pmt_load`, 8C1C7BC0 `item_get_pmt_entry` (§5.6).
- Modifier les taux de largage ou les rares → `ItemPT.afs`/`ItemRT.afs`, 8C219B04 `item_drop_generate_enemy_item`, 8C21A284 `item_drop_rare_allowed` (§2.4).
- Modifier le tekker → 8C292F10 `tekker_delta_values`, 8C19CFE4 `tekker_judge_weapon`, `JudgeItem.rel` (§2.7).
- Ajouter une arme ou un outil → 8C322AD0 `weapon_create_funcs`, 8C313A34 `item_object_create_funcs`, 8C1635AC `item_create_from_item_data` (§2.2).
- Modifier l'effet d'un consommable → slot 42 de la vtable `TItemObj*`, ex. 8C2584D8 `TItemObjHpRecover_use` (§4.1).

## 13. Auto-contrôle

20 éléments tirés au hasard (graine 2026, `random.sample` sur les lignes de tableau des §4 à §8 qui
citent une adresse), relus contre le code, l'image ou les CSV.

Lignes tirées et vérification :

| # | Élément | Contrôle | Résultat |
|---:|---|---|---|
| 1 | 8C313A34 `item_object_create_funcs` (15 fabriques) | mots relus dans `build/baserom.bin` | exact |
| 2 | 8C1CA118 `item_data_is_valid` | note de `symbols/function-names.csv` | exact |
| 3 | 8C480EC0 `difficulty` (0 à 3) | note de `symbols/globals.csv` | exact |
| 4 | 8C4794F8 `item_table` | note de `symbols/globals.csv`, preuve 8C0746E0 | exact |
| 5 | 8C322AD0 `weapon_create_funcs` ([1] Saber, borne 0x89) | relu ; preuve 8C16351C | exact |
| 6 | 8C158954 `item_pmt_get_special` | note (indice & 0x7F < 0x29, 2 mots) | exact |
| 7 | 8C2EE5A0 `enemy_names_by_rt_index` | `symbols/data-tables.csv` ; rt_index = type de 8C219B04 | exact |
| 8 | `ItemPMT.prs` et 8C1583D4 `item_pmt_load` | preuve `tests/mwshc/units/unit_8C15838C.cpp` | exact |
| 9 | 8C1953B0 `sub6x5F_handler` | preuve | exact |
| 10 | `ItemDLL.dll`, 8C163C7C, 8C1642C4 | preuves (pointeurs de fonction du fichier) | exact |
| 11 | 8C42D980 `death_drop_items` | note de `symbols/globals.csv` | **imprécis** (« mode bataille ») : corrigé |
| 12 | 8C51640C `item_drop_pt_data` | preuve 8C219DE0 | exact |
| 13 | 8C292AF0 `shop_fixed_tool_item_table` | note de `symbols/globals.csv` | exact |
| 14 | 8C18B540 (10/12/16 articles) | note de 8C18BCCC | exact |
| 15 | ItemPT +0x14 et 8C21A258 | preuve | exact |
| 16 | slot 0 en +0x8 | vtable 8C26E500 relue | exact |
| 17 | slot 38 en +0xA0 = 8C0756A0 | vtable 8C26E500 relue | exact |
| 18 | 8C322D30 `item_armor_subtype_handler_table` | mots relus | exact |
| 19 | 8C16380C `player_check_item_requirements` | note (classe, ATP/ATA/MST, niveau) | exact |
| 20 | slot 47 en +0xC4 | vtables 8C283678 et 8C26E5CC relues (+0xC4 = 8C0800C0 et 8C075EEC) | exact |

Résultat : **19/20 exacts, 1 imprécis corrigé, 0 faux.** Contrôle complémentaire : la convention
d'offset des slots (8 + 4 x slot) a été corrigée pendant la rédaction après relecture de la vtable.
