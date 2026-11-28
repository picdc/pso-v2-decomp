# Phase 69, lot 3 : unités sans fichier d'unité

**Point d'étape** (fin du lot) : 131 fonctions prouvées dans six fichiers neufs, une unité
complète (TAdTitleMenu). Suite des preuves verte, `check_proofs_symbols` sans contradiction.
Restes : 28 fonctions (impasses et grosses fonctions non tentées), listées plus bas.

## Unités

| Unité | Plage | Ajoutées | État | Fichier |
|---|---|---|---|---|
| TAdTitleMenu | 8C03F490-8C04040C | 26 | 29/29 (complète) | `units/TAdTitleMenu.cpp` |
| TBoss2Tentacle | 8C14228C-8C1433E0 | 9 | 16/20 | `units/TBoss2Tentacle.cpp` |
| areas_8C1630BC | 8C1630BC-8C164104 | 12 | 13/22 | `units/areas_8C1630BC.cpp` |
| TObjEnemyCustom | 8C0C26B8-8C0C3A38 | 28 | 37/39 | `units/TObjEnemyCustom.cpp` |
| unit_8C0C3A68 | 8C0C3A68-8C0C4BC8 | 34 | 37/39 | `units/unit_8C0C3A68.cpp` |
| TItemDrop | 8C218DCC-8C21A2D4 | 22 | 24/35 | `units/TItemDrop.cpp` |

Tout est compilé avec `r3ide` (`-O4`). Aucun fichier partagé n'est modifié. Le destructeur de
TAdTitleMenu (prouvé dans `families_p8.cpp`) est redéfini sans `@addr`.

## Faits notables

- **TAdTitleMenu** : pool de chaînes 8C2FB790 reproduit par la table des dix noms de textures
  (P1.7). Trois fonctions courtes sous `#pragma auto_inline off` (P8.113), mais
  `frontend_check_vmu_space` déplie bien deux fonctions définies plus haut.
- **unit_8C0C3A68** : `#pragma auto_inline off` sur tout le fichier, plus une copie `inline` de la
  recherche dichotomique (P8.362, P3.15). Les intrinsèques `__fsca` et `__fsrra` sont prouvées
  (P6.8 mis à jour : 8C0C3A68, 8C0C3B78, 8C0C4688).
- **TObjEnemyCustom** : machine de phases (`switch` à `case -1` écrit en dernier, P8.364) ; appels
  virtuels écrits avec de petites classes à slots (`EcVirt`, `EcTarget`, `EcView`, en-tête de
  vtable de 8 octets).
- **TItemDrop** : `f() == 0` contre `!f()` (P8.361) ; lecture directe d'un `u8` en R3 : double
  `extu.b` (P5.5).
- **areas_8C1630BC** : paramètre `unsigned char` transmis brut (P8.360). La seconde table des
  fabriques d'armes (8C322CF4, 15 types v2) est déclarée à part : l'image charge son adresse par
  un littéral propre. C'est la queue de `weapon_create_funcs` (152 entrées dans
  `data-tables.csv`) ; le nom `weapon_v2_create_funcs` n'est qu'un symbole de preuve.

## tools/permute.py

Six lancements (`--jobs 2 --max-minutes 3`) :

| Adresse | Fonction | Départ | Résultat |
|---|---|---|---|
| 8C143274 | boss2_common_load_models | 22 | MATCH avec `#pragma peephole off` ; recopié **sans** pragma (ordre des lectures) : MATCH intégré (P8.365) |
| 8C219128 | item_drop_pick_weighted_u16 | 14 | MATCH avec `opt_lifetimes off` + `scheduling off` ; recopié sans pragma (variables neuves) : MATCH intégré (P8.367) |
| 8C142410 | TBoss2Tentacle ctor | 95 | 78 octets, pas de MATCH |
| 8C163D3C | local_player_is_off_current_floor | 7 | 7 octets, pas de progrès |
| 8C0C3CFC | motion_player_bind_motion | 144 | 103 octets, pas de MATCH |
| 8C2191AC | item_drop_rand_in_byte_range | 24 | 1 octet, mais seulement sous `opt_loop_invariants off` + `opt_propagation off` (observation) ; recopié sans pragma : 24 octets |

Observation : les deux correspondances à pragma n'ont pas été retenues (P8.326), mais leurs
mutations, recopiées sans le pragma, ont suffi. Une variante à pragma peut donc indiquer la vraie
forme.

## Impasses et restes

- **8C142410** `TBoss2Tentacle::TBoss2Tentacle` : 95 octets d'écart, ordonnancement autour du second
  `rand()` (`swing_phase`). Formes essayées : `(long)(65536.0f * (rand/32768))`, produit inversé,
  `rand * 65536 / 32768`, temporaire flottante. Forme laissée sans `@addr`.
- **8C163D3C** `local_player_is_off_current_floor` : 7 octets, `mov #0` placé dans la mauvaise
  branche. Formes : ternaire, `if (p == 0) return 0`, double `if`, temporaire `r`.
- **8C0C3CFC** `motion_player_bind_motion` : `mul.l` par 4 (et non `shll2`) et deux registres
  sauvegardés en plus. Trois formes du calcul de `node_size` essayées.
- **8C2191AC** `item_drop_rand_in_byte_range` : 24 octets, retour de `lo` brut. Deux formes
  (retours anticipés, variable de résultat).
- Non tentées (grosses ou flottantes) : TBoss2Tentacle 8C14269C, 8C1428C4 (1 440 octets),
  8C143070 ; areas 8C163278 et 8C1633A0 (paquets réseau), 8C163620, 8C16380C, 8C163B1C,
  8C163D7C, 8C163EA8, 8C163FD8 ; TObjEnemyCustom 8C0C3220, 8C0C38A8 ; unit_8C0C3A68 8C0C428C
  (Catmull-Rom) ; TItemDrop 8C218E2C, 8C218FD0, 8C219200, 8C219308, 8C219488, 8C2195EC,
  8C21979C, 8C2199F0, 8C219B04, 8C21A0E8.

## Patterns versés dans docs/45

P8.360 à P8.367 (nouveaux) ; P6.8 passe de « observé » à « prouvé ».

## Auto-contrôle (graine 2026)

20 `@addr` tirés parmi les 131 et relus contre `symbols/functions.csv` (adresse, nom, taille) :
20/20 conformes (19 noms identiques, 1 constructeur `__ct__12TAdTitleMenu` = `TAdTitleMenu_ctor`).
Les 131 correspondent à l'octet (`tools/run_proofs.sh` sur les six fichiers).
