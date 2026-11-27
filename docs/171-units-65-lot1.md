# Phase 68 — lot 1 : unités sans fichier d'unité (six unités)

**Point d'étape (fin du lot)** : six fichiers créés, **75 fonctions** prouvées à l'octet, **2 unités
complétées** (`player`, `TWindowMessage`). Suite complète : 1 098 fichiers, 0 échec.
`check_proofs_symbols` : 0 contradiction. Rien n'est commité. Environ 175 appels d'outils.

## Bilan par unité

| Unité | Avant | Ajoutées | Après | Fichier |
|---|---|---|---|---|
| `player` (8C03B778-8C03B7F2) | 1/3 | 2 | **3/3** (`@unit`) | `units/player.cpp` |
| `TObjMapCsn` (8C1A1804-8C1A228A) | 16/31 | 14 | 30/31 | `units/TObjMapCsn.cpp` |
| `TWindowMessage` (8C119838-8C11A11A) | 2/17 | 15 | **17/17** (`@unit`) | `units/TWindowMessage.cpp` |
| `TContainerAncient01` (8C129204-8C129E1C) | 11/27 | 15 | 26/27 | `units/TContainerAncient01.cpp` |
| `TNECFontEORFunction` (8C04B1F0-8C04BF28) | 2/27 | 20 | 22/27 | `units/TNECFontEORFunction.cpp` |
| `TWindowChat` (8C1DD000-8C1DDC3A) | 1/16 | 9 | 10/16 | `units/TWindowChat.cpp` |

Tous les fichiers sont en `// @compiler r3ide`, `-O4`. Aucun fichier partagé n'est modifié.

## Faits établis

- **TMapCsnCtrl** (`map_csn_ctrl`, 0x820 octets) : 0x200 pointeurs d'entrées à partir de +0x20, liste
  terminée par un pointeur nul. Une entrée fait 0x18 octets : forme (`{type, données}`), origine,
  rayon au carré, drapeaux. `TObjMapCsn` range sa forme en +0x304 (type 8, données +0xE4) et son entrée
  en +0x30C ; rayon = (sx/2)² + (sz/2)².
- **TWindowMessage** : n lignes de 8 octets (drapeaux, délai) en +0x90, une étiquette par ligne dans le
  tableau +0x30 (TWindowBase). Définition statique 8C31C080 (position, taille, demi-taille en +0x20) ;
  le mode 8C31C060 est écrit par la base 8C31C05C (`[1]`).
- **TContainerAncient01** : 0x38C octets, base `TObjAction` (8C043774). Phases 0/1/2 en +0x30A,
  délais +0x354/+0x358, distance de poussée +0x35C, points de particules +0x360/+0x36C, échelle +0x37C.
  Le joueur est poussé par son slot +0x6C avec `{15, 100.0}` passé par valeur.
- **Police** : cache de glyphes de 8 octets (code, largeur signée, trame, u, v) ; deux places directes
  (`c & 0xFF` et +0x100), 0x71 places de débordement (+0x1000), puis tout le cache.
- **TWindowChat** : l'état du menu des symboles (+0x80) passe par un accesseur inline (double `extu.w`,
  P5.5) ; `close_input_windows_and_reopen` déplie `close_input_windows` (défini avant dans le fichier).

## Patterns versés dans docs/45

- **P8.235** setter inline à trois flottants (constante du dernier argument chargée en tête) ;
- **P8.236** locale flottante diminuée sur place ;
- **P8.237** champ comparé au résultat d'un appel, lu avant l'appel par une locale ;
- **P8.238** sens du test (`!(u < k)`) et ordre des blocs d'un `if` flottant ;
- **P8.239** suite de `return 1` / `return 0` : variable de retour unique contre `movt` ;
- **P8.240** conversion `(unsigned long)` d'un champ flottant : écrire le champ, pas une locale ;
- **P8.79** complété (deux preuves de la phase 68).

## Impasses (formes gardées sans `@addr`)

- **`TContainerAncient01::TContainerAncient01`** (8C129310) : 60 octets d'écart. Les registres du bloc
  modèle/textures sont échangés, et le chargement de 2.0 se place avant la copie de la position au lieu
  d'après. Essais : `models[0]`, locale `BmlEntry *e`, copie par champs, `y = y + r / 2`, pointeur sur
  `effect_pos`, locale du rayon, compilateur mars (64 octets). Huit formes.
- **`font_glyph_merge_bitplanes`** (8C04B9F4) : 52 octets d'écart. L'image garde `m` et `bit` en
  r14/r13 (sauvegardés), mwshc met `m` en r7. Essais : ternaire, `if/else`, `v = 0; if … v = 1`
  (bon `bt.s`), déclarations en tête, `while`, `!= 0`. Six formes.
- **`font_cache_render_glyph`** (8C04B924) : 53 octets d'écart (registres conservés permutés : g/e,
  src/x). La structure est juste avec `long off = merge(...)` après le pixel (pile de 4 octets
  retrouvée). Essais : pixel en argument, octets séparés, ordre des locales, copies de g et e. Sept formes.
- **`TObjMapCsn::init_shape`** (8C1A19AC, 546 octets) : non essayé (huit triangles via la pile de
  matrices).
- Non essayés faute de temps : `font_init` (508), `draw_text` (308), `text_get_max_line_width` (224) ;
  `TWindowChat` : destructeur (198), `open_input_mode` (276), `handle_input` (360), `update_input`
  (354), `handle_shortcut_keys` (220), `close` (268).

## Points à vérifier par l'agent principal

- **Noms (P4.29)** : `TObjMapCsn_set_entries_from_table`, `_add_entry`, `_add_entity_entry`,
  `_remove_entry` et `_remove_entity_entry` prennent le contrôleur `map_csn_ctrl` (`TMapCsnCtrl`), pas un
  `TObjMapCsn`. Je les ai gardés en `extern "C"` sous leur nom actuel. Un renommage en `TMapCsnCtrl_*`
  serait plus juste.
- **`draw_text_at_depth`** (8C04B5A0) : définie ici avec `(s, color, x, y, z)`. Les registres sont les
  mêmes que pour le prototype de P8.223 `(x, y, s, color, z)`. La signature de `symbols/` n'est pas
  contredite (0 contradiction).
- **Globales nommées ici seulement** (`@sym`, absentes de globals.csv ou renommées localement) :
  8C3289B0 (`TMapCsnCtrl_name`), 8C328EB0 (`TObjInfoCol_name`), 8C328EC0 (`TObjMapCsn_name`), 8C31C058
  (`TWindowMessage_name`), 8C31C05C (base du mode), 8C31DE04 (motions du conteneur), 8C31DE34
  (`TContainerAncient01_name`), 8C2FD640 (`font_texlist`), 8C2FD944, 8C290020
  (`text_escape_value_table`), 8C336980 (`TWindowChat_name`).
- `proofs.csv` n'est pas touché : 75 lignes à ajouter à l'intégration.

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 75 (`random.seed(2026)`) ont été relues contre la sortie de
`mw_compare.py` et `symbols/functions.csv`. Les 20 sont identiques à l'octet, et leur nom correspond
à celui de la table. Résultat : **20/20 conformes**. Fonctions tirées : 8C1A1FA8, 8C129A14, 8C04BE54,
8C04BECC, 8C1A1F34, 8C119FC8, 8C04B784, 8C04BE08, 8C04BA3C, 8C11A0C0, 8C03B778, 8C1A2170, 8C1A1804,
8C119A08, 8C04B774, 8C1A1E64, 8C1DD810, 8C1DDAFC, 8C04BD38, 8C129CF4.
