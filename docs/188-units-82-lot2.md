# Phase 85, lot 2 : access_ppp_tcp, partie ASK de la première moitié

Spec : `specs/084-mix-2/`. Worktree `phase85-2`. SHC 5.1r13, `-cpu=sh4 -endian=little -fpu=single
-macsave=0 -size`.

## 0. Résumé

- **35 fonctions prouvées à l'octet** en 3 fichiers, plus 1 fichier sans preuve (`ask_cmd.c`).
  41 fonctions écrites restent `// near`, chacune avec son écart.
- **Objet entier** : `ask_node.c` (8C1F5AB8-8C1F5C27), 12/12.
- **Découverte** (P9.160) : le code ASK est du C K&R avec des locales `register`. Cela donne les
  registres sauvés des feuilles (`ask_udic_bucket`), la recopie des paramètres `unsigned char` et
  l'absence d'extension des arguments. Une partie de l'impasse P9.52 s'explique ainsi.
- **`ask_dispatch`** (P9.162) : ce n'est pas un `switch`. Elle saute par `jmp @r0` dans une table
  de 63 pointeurs de fonctions (8C295620). Les `caseD_*` de l'export sont de vraies fonctions.
- **Bornes** (P9.166) : trois objets nouveaux, bornés par un pool vidé en fin de fichier et par des
  `jsr` vers des voisines.
- Katana SDK R10.1 : aucun membre ASK. `nt_utl.lib` / `nt_utl.elf.lib` contiennent `nt_inf.obj`
  (ntInf Ver 2.00), à comparer pour `shc_misc_8C23E330` (non tenté, §6).
- docs/45 : P9.160 à P9.166 et 7 lignes d'index.

## 1. Fichiers créés (`tests/mwshc/shc/`)

| Fichier | Objet | Prouvées | near |
|---|---|---:|---:|
| `ask_node.c` | nœuds, listes, classes 8C1F5AB8-8C1F5C27 | 12 | 0 |
| `ask_udic.c` | dictionnaire utilisateur 8C1F6674-8C1F6FC7 | 8 | 21 |
| `ask_dicfile.c` | fichier, en-tête, index, cache, références 8C1F6FC8-8C1F775B | 15 | 18 |
| `ask_cmd.c` | `ask_dispatch`, `caseD_f` (début de 8C1F5C28-8C1F6673) | 0 | 2 |
| **Total** | | **35** | **41** |

Tous les fichiers portent `@unit-partial access_ppp_tcp`. Noms : ceux de `symbols/functions.csv`.
`@sym` : noms de `globals.csv` quand l'adresse y est. `symbols/proofs.csv` n'est pas touché.

Prouvées : `ask_node_pool_init`, `ask_node_alloc`, `ask_node_free`, `ask_free_list_8`,
`ask_free_word_list`, `ask_free_list_c`, `ask_free_list_10`, `ask_free_list_c_b`,
`ask_char_attr_c0/80/40/20` ; `ask_udic_init`, `ask_udic_init_nodes`, `ask_udic_clear_buckets`,
`ask_udic_bucket`, `ask_udic_node_free`, `ask_udic_entry_ref`, `ask_decode_word`,
`ask_is_sjis_lead_byte` ; `ask_file_open`, `ask_file_read`, `ask_file_write`, `ask_file_close`,
`ask_file_seek`, `ask_set_dic_name`, `ask_dic_file_open`, `ask_dic_file_close`, `ask_dic_seek`,
`ask_dic_read_header`, `ask_dic_write_header`, `ask_dic_read_index`, `ask_common_prefix_len`,
`ask_dic_block_write`, `ask_word_refs_clear`.

## 2. Faits établis

- **Nœuds** : 1000 nœuds de 20 octets en 8C4F48A0, tête libre 8C4F96C0, compte 8C4F96C4.
- **ask_dispatch** : commande 1..63 (`cmp/pl`, puis `cmp/hi` non signé). Table 8C295620 : 1-14,
  17-18, 26-27 et 45-63 vers `caseD_1` (`return -1`) ; 15-16 `caseD_f` ; 19 `caseD_13` ; 20-21
  `caseD_14` ; 22-23 `caseD_16` ; 24 `caseD_18` ; 25 `caseD_19` ; 28 `caseD_1c` ; 29 `caseD_1d` ;
  30-31 `caseD_1e` ; 32-36 `caseD_20` à `caseD_24` ; 37-44 `caseD_25`. Chaque fonction relit la
  commande en `p[-1]`.
- **Dictionnaire utilisateur** : 8 pages de 1024 octets en 8C4FA8F1. Entrée : {taille u16, longueur
  de clé u8, clé, classe, valeur, drapeau facultatif, mot codé}. 80 seaux (8C4FA7A8) par premier octet
  0xA0..0xEF. 512 nœuds de 8 octets (8C4F97A4, tête libre 8C4FA7A4). Début et fin libres de la page :
  8C4FA8E8, 8C4FA8EC. Référence = (page << 12) | décalage. Chargement et sauvegarde : 0x2000 octets à
  0x1400 du fichier.
- **Fichier** : `ask_file_write` rend toujours -1 (écriture neutralisée). En-tête de 0x400 octets en
  8C4FC900 : signature comparée à 8C2961A8, nombre d'index en +46, page en +48, mot en +52. Index :
  0x1000 octets en 8C4FCD08, à 0x400 du fichier. Blocs du dictionnaire : 0x3400 + id × 0x400.
- **Cache** : 10 blocs de 0x40C octets {id, sale, suivant, données} en 8C4FDD08, liste MRU en
  8C500580.
- **Références** : 128 × 8 octets en 8C500584 {compte u8, drapeau u8, a u16, b s16, c s16}.

## 3. Impasses et formes essayées

- **`klen` u8 puis short** (`ask_udic_find`, `ask_udic_recycle_page`, `ask_udic_load`, P9.160) :
  l'image garde deux registres. SHC 5.1r13 les fusionne. Essais : `register` sur toutes les locales
  dans plusieurs ordres, `(short)klen` répété, `int klen`, K&R, affectation dans l'indice. Versions
  5.0r26 à 5.1r13 : 5.1r03 et suivantes donnent le même résultat, les 5.0 font pire. La taille fausse
  de `ask_udic_find` (-4) décale les `bsr` et les pools du reste de l'objet. 11 near de `ask_udic.c`
  ne diffèrent que d'un déplacement (1 à 4 octets).
- **`caseD_f`** : `n` est en pile dans l'image, et la base `ask_candidate_text` y est rechargée à
  chaque usage. Essais : `n` volatile (cadre juste), structure locale, boucle par indice, `register`,
  K&R. `ask_dispatch` n'en diffère que par le déplacement de son pool, placé après `caseD_f`.
- **Pool vidé ailleurs** (`ask_dic_short_word_deleted`) : l'image vide le pool au premier `bra` de
  la fonction, SHC 5.1r13 plus loin (P9.166). Les fonctions suivantes de `ask_dicfile.c` sont décalées.
- **`ask_dic_index_search`** : 3 octets, r2 contre r3 dans le test de boucle. Essais : trois formes du
  test, ordres de déclaration (`hi, mid, lo` fixe les autres registres).
- **`ask_udic_clear_pages`**, **`ask_dic_cache_init`** : deux registres permutés. Essais : pointeur
  ou indice, `register`, ordre des écritures, affectation en chaîne.
- **Références de mots** (`ask_word_ref_*`) : l'image range la base en pile sans la relire et avance
  deux pointeurs. Non retrouvé (indice, pointeur, base locale).
- Non tentés faute d'usage : scores (8C1F30F8), candidats, lecture, affichage, romaji, connexions,
  `caseD_13` à `caseD_1` et les deux fonctions intercalées, dictionnaire système (8C1F7B64), `comkan_*`,
  analyse (8C1F9674), et `shc_misc_8C23E330`.

## 4. Points à vérifier par l'agent principal

- **globals.csv** :
  - `ask_dic_index_read_state` (8C4FCD00, u32[3]) : +0 est le nombre d'index, +4 le premier ; 8C4FCD08
    commence la table d'index de 0x1000 octets.
  - `ask_dic_header_buffer` est en 8C4FC94E dans globals.csv. Le tampon d'en-tête lu est en 8C4FC900
    (0x400 octets) : nom local `ask_dic_header`. `ask_dic_header_page` (8C4FC930) est la zone de 6
    octets écrite.
  - Les tailles sont fausses pour `ask_udic_node_pool` (512 × 8 octets), `ask_udic_page_data` (8 ×
    1024), `ask_word_refs` (128 × 8) et `ask_dic_cache_buffer` (10 × 0x40C).
  - Noms locaux aux preuves : `ask_node_pool`, `ask_node_free_head`, `ask_udic_free_head`,
    `ask_udic_page_start`, `ask_udic_page_end`, `ask_cmd_table`, `ask_dic_name`, `ask_dic_magic`,
    `ask_dic_index_first`, `ask_dic_index_table`, `ask_dic_short_word_bitmap` (pointeur),
    `ask_dic_cache_head`.
- **functions.csv** : les `caseD_*` sont des fonctions ; un nom de fonction serait plus juste (non
  renommées, consigne).
- **Objets** : `ask_node.c` est un objet entier (12/12) ; l'agent principal peut le déclarer complet.
- `ask_cmd.c` n'a aucune preuve (deux `near`) : il documente la forme d'`ask_dispatch`. À garder ou
  à retirer selon la convention.

## 5. Contrôles

- `tools/run_proofs.sh` complet depuis le worktree : voir §7.
- `python3 tools/check_proofs_symbols.py -v` : voir §7.

## 6. Pistes

- `shc_misc_8C23E330` (ntInf) : `nt_inf.obj` de `nt_utl.elf.lib` R10.1 (ntInf Ver 2.00) est à
  comparer à l'image comme en P9.112 avant d'écrire le C.
- ASK : écrire chaque objet en entier. Les tailles exactes comptent plus que les registres, car les
  `bsr` et les pools d'un même fichier en dépendent.

## 7. Résultats et auto-contrôle (graine 2026)

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1288 as expected: 1288 failed: 0
  errors: 0` ; `recompiled 13623` ; 30 contre-épreuves ; relocations 61 182 / 62 582.
- `python3 tools/check_proofs_symbols.py -v` : 13 588 fonctions prouvées, **0 contradiction**,
  0 exception périmée.
- Auto-contrôle : 20 fonctions tirées parmi les 35 (`random.seed(2026)`, `random.sample`), relues
  contre `symbols/functions.csv` (adresse et nom) et recomparées : **20/20** conformes
  (`ask_free_list_c_b`, `ask_file_open`, `ask_common_prefix_len`, `ask_free_list_10`, `ask_dic_seek`,
  `ask_word_refs_clear`, `ask_dic_write_header`, `ask_is_sjis_lead_byte`, `ask_dic_file_close`,
  `ask_udic_entry_ref`, `ask_udic_init_nodes`, `ask_decode_word`, `ask_set_dic_name`,
  `ask_udic_bucket`, `ask_file_close`, `ask_udic_clear_buckets`, `ask_dic_read_header`,
  `ask_node_pool_init`, `ask_node_free`, `ask_free_list_8`).

## 8. Usage

Environ 0,5 M jetons (estimation), dominés par la lecture des désassemblages et les essais de formes.
