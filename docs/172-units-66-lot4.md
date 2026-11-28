# Phase 69 — lot 4 : six unités sans fichier d'unité

## Point d'étape (fin de séance)

- 101 fonctions prouvées à l'octet, deux unités complétées (`str_0`, `TCheckRoomSequence`).
- Trois unités du lot ne sont pas commencées : `TItemLoad` (3/38), `TOAttackableCol` (15/34) et les
  ouvertures, constructeurs et créations de `TOContainerAncientEnemy`.
- Arrêt volontaire : usage élevé (consigne d'économie). La suite complète et `check_proofs_symbols`
  sont verts (voir « Vérifications »).

## Bilan par unité

| Unité | Avant | Ajoutées | Après | Fichier |
|---|---|---|---|---|
| `str_0` | 1/32 | 31 | **32/32** (`@unit`) | `units/str_0.cpp` |
| `unit_8C05F9CC` | 1/26 | 24 | 25/26 | `units/unit_8C05F9CC.cpp` |
| `TCheckRoomSequence` | 2/37 | 35 | **37/37** (`@unit`) | `units/TCheckRoomSequence.cpp` |
| `TOContainerAncientEnemy` | 8/30 | 11 | 19/30 | `units/TOContainerAncientEnemy.cpp` |
| `TItemLoad` | 3/38 | 0 | 3/38 | — |
| `TOAttackableCol` | 15/34 | 0 | 15/34 | — |

Toutes les fonctions sont compilées avec le plug-in `r3ide`.

## Ce que disent les sources

- **`str_0`** (configuration réseau) : trois entrées FAI de 0x124 octets en 8C472704 (l'entrée 2 est
  l'entrée choisie), configuration LAN en 8C472A70 (structure : la validité est lue en +0x7C par une
  base unique), entrées d'appel (2 × 3 numéros de 29 octets en 8C472B0C, noms 8C472BBA, mots de passe
  8C472BF4), requête DRICAS (structure de 9 mots en 8C472CAC). Deux globales distinctes non
  enregistrées : 8C472C20 (`isp_dialup_entry_status[2]`, après `isp_dialup_entry_result[2]`) et
  8C4726F4/F8/FC (trois durées de bail séparées de `lan_dhcp_lease_state` 8C4726F0). Les chaînes de
  la réserve (8C2F8D14) suivent l'ordre du fichier ; `"\0"` est un littéral de deux octets (P8.375).
- **`unit_8C05F9CC`** (son) : 54 voix (état de 32 octets en 8C478C38 : drapeaux, identifiant, position,
  minuterie, propriétaire, volume relatif, volume, panoramique `signed char` en +0x1C), volumes de
  musique et d'effets (les fonctions de remise à zéro appellent la fonction d'équilibre dépliée,
  P8.380), état du système en globales séparées (8C479304…8C47931D, pas un tableau).
- **`TCheckRoomSequence`** (banque) : `ItemData` = 6 octets + 3 paires `ItemStat` (copiées octet par
  octet) + identifiant + `data2` ; banque de 60 objets de 24 octets ; classe de 0x4C octets dérivée de
  `TShopSequence` (vtable 8C27A3C8) ; `save_if_requested` 8C106A88 est une méthode de
  `TShopSequence` (`this` en r4) ; les positions de menus de 8C32207C sont cinq globales `Vec2`
  séparées (littéral propre à chacune).
- **`TOContainerAncientEnemy`** (conteneurs des ruines) : fonctions écrites en C sur une vue de
  classe à 89 slots (ouverture au slot 86, +0x160) ; la réserve de chaînes 8C33721C commence par les
  tables de fichiers et les noms de classes (fonction de remplacement sans `@addr`, comme
  `csn_vector_all_pool_slot` en [171]).

## Points à vérifier par l'agent principal

- `str_0` est déclarée `@unit` alors que 8C0357E8 reste dans `families_p9.cpp`.
- Une fonction de remplacement sans `@addr` garde des chaînes à leur place :
  `container_ancient_pool_prefix` (19 chaînes, `TOContainerAncientEnemy.cpp`). Celle de `str_0` a été
  retirée : toutes ses chaînes sont dans leurs fonctions.
- Globales nouvelles ou redécoupées (voir ci-dessus) : à reporter dans `globals.csv` si la passe le
  demande (8C472C20, 8C4726F4/F8/FC, 8C479304…8C47931D, 8C322084…8C32209C, 8C478540).
- `TCheckRoomSequence_ask_other_help` 8C15CB48 est une fonction C (pointeur de rappel), pas une méthode.
- `#pragma auto_inline off/reset` autour de `ppp_dial_phone_numbers` 8C0357EC (P4.35) : appelée par
  `jsr` dans `online_network_start`.

## Impasses

- **`snd_play_se_for_owner` 8C0600D8** (68 octets) : `owner` (r5) est copié en r9 au premier test dans
  l'image, au prologue dans toutes les formes essayées (recherche dans une fonction `inline`, boucle
  avec `break`, retours séparés, `if (v >= 0) {…} return v;`). `id` et `owner` échangent r9 et r10.
  `tools/permute.py` : 53 octets (P8.385, observé). Meilleure forme sans `@addr`.

## `tools/permute.py`

| Fonction | Départ | Résultat | Essais |
|---|---|---|---|
| `snd_midi_play` 8C060794 | 1 octet | **MATCH** (sans pragma ; variante simplifiée à la main : `song >> 16` sans cast, P8.384) | 39 |
| `snd_system_init` 8C05F9CC | 53 | 52 (la forme exacte trouvée ensuite à la main, P8.378) | 3 508 |
| `snd_play_se_for_owner` 8C0600D8 | 68 | 53 | 3 393 |
| `snd_apply_bgm_volume` 8C0609BC | 6 | arrêté (forme trouvée à la main, P8.380) | — |

Aucune variante à pragma n'a été retenue.

## Patterns versés dans docs/45

P8.375 à P8.385 (P8.385 observé, non prouvé).

## Vérifications

- `tools/run_proofs.sh` sur les quatre fichiers : 4/4, 101 fonctions, 616 relocations vérifiées sur 628.
- Suite complète : 1 131 fichiers conformes, 0 échec, 9 300 fonctions recompilées.
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction.

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 101 et relues contre `functions.csv` et le désassemblage : 20/20
conformes (adresse, nom, taille ; les deux constructeur et destructeur sont nommés `__ct`/`__dt` comme
les fichiers voisins).
