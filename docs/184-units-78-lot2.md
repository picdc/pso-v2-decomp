# Phase 81, lot 2 : TCharaMaking, TOContainerAncientEnemy, TFogCtrl, TItemDrop

Décompilation non-matching documentée, spec `specs/080-units-100/`. Sous-agent d'unités du lot 2,
worktree `phase81-units-2`. Aucune unité n'est complète ; 21 fonctions nouvelles prouvées.

## Bilan par unité

| Unité | Avant | Nouvelles | Après | Fichier |
|---|---|---|---|---|
| `TCharaMaking` (8C034274-8C0354CC) | 30/42 | 1 | 31/42 | `units/TCharaMaking.cpp` |
| `TOContainerAncientEnemy` (8C1E42A0-8C1E5510) | 19/30 | 7 | 26/30 | `units/TOContainerAncientEnemy.cpp` |
| `TFogCtrl` (8C1216FC-8C1229E4) | 14/26 | 7 | 21/26 | `units/TFogCtrl.cpp` |
| `TItemDrop` (8C218DCC-8C21A2D4) | 24/35 | 6 | 30/35 | `units/TItemDrop.cpp` |

### TFogCtrl (+7)

`fog_system_release` 8C121928, `fog_area_load` 8C1219E4, `fog_switch_entry` 8C1225D8,
`fog_push_entry` 8C122690, `fog_push_params` 8C122748, `fog_pop_entry` 8C1227D8,
`fog_build_density_table` 8C122890. Champ `FogSlot::f_0048[3]` (+0x48, mis à zéro à chaque bascule).
Ordre des affectations finales = ordre du pool (précédente, transition, suivante). La table de densité
garde le compteur du mode 4 dans un local de bloc (P8.1360, trouvé par `permute.py` sous pragma puis
recopié en forme ordinaire).

Restent : `fog_system_init` 8C1216FC (422), 8C121AFC (680), `fog_entry_animate` 8C121E6C (1 514),
et les deux impasses connues 8C12252C, 8C1225BC.

### TOContainerAncientEnemy (+7)

Classes réelles ajoutées à côté de la vue `ContainerView` : `TObjContainerBase` (déclarée,
constructeur 8C084208 et destructeur 8C0845B4 hors fichier), `TOContainerAncientItem` (vt 8C28325C),
`…ItemCommon` (8C2830F0), `…ItemRare` (8C282F84), `…ItemNone` (8C282E18), `TOContainerAncientEnemy`
(8C282CAC), `…EnemyCommon` (8C282B40), `…EnemyRare` (8C2829D4). Noms de classe par des pointeurs
8C3370D4..8C3370E8 (`@sym`), éclats 8C3370EC/8C337138/8C337184/8C3371D0.

Prouvées : `open` Item 8C1E46F8 et Enemy 8C1E50D4 (P8.1361 pour le test du nom Rare), créations
Common 8C1E493C et EnemyCommon 8C1E535C (deux branches identiques, test du mode défi par aide inline,
P8.1361), destructeur None 8C1E4C08 et création None 8C1E4C78 (P8.1362), `take_physical_damage`
8C1E4FF8 (forme de `TObjContainerEnemy`).

### TItemDrop (+6)

Constructeur 8C218E2C (P8.1365), destructeur 8C218FD0 (`delete` virtuel des trois lecteurs AFS,
vptr +0x14), `item_drop_create_rare_item` 8C219200 (taux étendu `(2 << max(pc/8 - 4, 0)) * (pc % 8 + 7)`,
du premier coup), `item_drop_generate_weapon_bonuses` 8C219488 (P8.1363),
`item_drop_generate_weapon_special` 8C2195EC, `item_drop_generate_box_item` 8C2199F0 (P8.1364 ;
recherche rare dans une aide inline).

Champs d'`ItemPT` nommés par l'usage du code (+0x00, +0x04, +0x08, +0x18 à +0x38, +0x50) ; table rare
`RareTable` (+0x00 objets d'ennemis, +0x04 nombre, +0x08 zones, +0x0C objets de boîtes). Les noms
viennent du code (indices, tailles de pas) et des noms existants de `functions.csv` ; rien n'est tiré
des dumps.

### TCharaMaking (+1)

`cnk_scroll_uv_by_texture_id` 8C0344F0 (P8.1366).

## Impasses (formes gardées sans `@addr`)

- **Quatre constructeurs de conteneurs** (8C1E44B8, 8C1E4A38, 8C1E4D30, 8C1E5408) : 21 octets
  chacun, r3/r4 échangés entre la constante 0x324 (centre) et l'adresse du modèle 8C4F3BC0 ;
  8C1E5408 garde en plus r11. Formes essayées : ordre `center`/`effect_pos`, `y` avant `center`,
  `texlist` avant `model`, pointeur local sur le modèle, global typé `BinModelView *`, pointeur
  local sur `pos`, `y = y + …`, `->y`. `permute.py` : 21 octets (8C1E44B8, 3 000 essais ;
  8C1E4D30, sans progrès).
- **`item_drop_generate_weapon` 8C219308** : 10 octets (`area + base` contre `neg ; sub`) ; la
  forme `area - -base` donne neg/sub mais ajoute une entrée de pool et déplace un `extu.b`. Formes :
  ordre des déclarations `span`/`base`, locaux en tête, `area -= -base`. `permute.py` : 31 → 10 octets
  (span déclaré avant base) puis 36 octets depuis la forme `- -base`.
- **`item_drop_generate_enemy_item` 8C219B04** : tout correspond sauf le bloc des mésetas
  (`shll ; shll` et double `extu.w` dans l'image). Formes : struct `RangeU16`, tableau `u16` indexé
  `type * 2`, résultat par variable, aide à paramètres `unsigned short` (seule ou sous
  `inline_depth(2)` local).
- **`load_platex_afs_tables` 8C034A70** : non tentée à fond ; la chaîne est `@stringBase0 + 0x46E`
  (8C2F7AF8), il faut tout le pool de l'unité.
- Non tentées (grosses) : 8C1216FC, 8C121AFC, 8C121E6C ; TItemDrop 8C21979C (510), 8C21A0E8 (310) ;
  TCharaMaking 8C034618, 8C034B20, 8C034D28, 8C034E20, 8C035028, 8C0354CC.

## `tools/permute.py`

| Adresse | Départ | Meilleur | Résultat |
|---|---|---|---|
| 8C122890 `fog_build_density_table` | 6 | 0 | MATCH sous `opt_lifetimes off` ; forme ordinaire trouvée (P8.1360) |
| 8C1E44B8 constructeur Item | 21 | 21 | — |
| 8C1E4D30 constructeur Enemy | 21 | — | sans progrès |
| 8C219308 `item_drop_generate_weapon` | 31 | 10 | indice repris à la main, reste 10 |
| 8C219308 (forme `- -base`) | — | 36 | — |

## Patterns versés dans docs/45

P8.1360 à P8.1366 (tous prouvés).

## Points à vérifier par l'agent principal

- `item_drop_rare_allowed` 8C21A284 et `item_drop_not_in_challenge` 8C21A2C0 prennent maintenant
  `TItemDrop *d` (r4 posé par les appelants 8C2199F0 et 8C219B04 ; code identique, `d` inutilisé) :
  `signatures.csv` les donne `(void)`, à mettre à jour (contrôle `proto` après régénération).
- `TOContainerAncientEnemy.cpp` porte `#pragma inline_depth(2)` au fichier et deux
  `push / inline_depth(1) / pop` locaux (pragmas d'inlining, pas `opt_*`).
- Globales par `@sym` hors `globals.csv` : noms de classe 8C3370D4, 8C3370D8, 8C3370DC, 8C3370E0,
  8C3370E4, 8C3370E8 ; éclats 8C3370EC, 8C337138, 8C337184, 8C3371D0 ; `TItemDrop_name` 8C341DDC,
  `item_drop_init_funcs` 8C341DBC, chaînes 8C2ECCF0/8C2ECCFB/8C2ECD06.
- Méthodes externes déclarées par `@sym` : `ShuffledTable::~` 8C218C40, `ItemRng::ItemRng` 8C0380B8,
  `AfsReader::AfsReader` 8C1939D8, `syFree_wrap` 8C011ED8.
- `symbols/proofs.csv` n'est pas mis à jour (consigne).

## Contrôles

- `tools/run_proofs.sh` (suite complète) : 1 229 fichiers conformes, 0 échec, 0 erreur ; 13 112 fonctions recompilées.
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction ; aucune ligne « À RELIRE » pour les quatre fichiers du lot.

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 21 nouvelles, relues contre `symbols/functions.csv` (adresse, taille,
nom) et le code : 20/20 conformes (même rôle que le nom appliqué ; les méthodes `open`,
`take_physical_damage`, `__ct`, `__dt` correspondent aux noms `Classe_open`, `Classe_ctor`…).
