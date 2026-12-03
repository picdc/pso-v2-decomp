# Phase 93, lot 4 : deux grosses fonctions mwshc jamais tentées

Mode « ciblé » : seulement des fonctions absentes de `tests/mwshc/`. Compilateur `r3ide`, `-O4`.

## 1. Bilan

| Fonction | Adresse | Octets réels | Résultat | Fichier |
|---|---|---|---|---|
| `word_select_data_load` | 8C20AD64 | 1 228 | **prouvée** | `tests/mwshc/units/TWindowDD.cpp` |
| `TWindowSubComCard::run_task` | 8C1D2C04 | 4 436 | **prouvée** | `tests/mwshc/units/TWindowSubComCard.cpp` |

Deux preuves, aucune near. Les deux unités restent partielles (`@unit-partial`) :
- TWindowDD : 3 fonctions de construction de texte de 1 à 4 ko (8C20BFE0, 8C20C89C, ...) et
  plusieurs near connues restent à faire.
- TWindowSubComCard : `show_search_result_info` 8C1D49F4 reste une impasse (docs/174 : correspond
  seulement sous `opt_propagation off`). `create_confirm` 8C1D41F4, `create_yes_no` 8C1D4278,
  `create_message_window` 8C1D43F4 et `create_message_window2` 8C1D4804 sont seulement déclarées ici.

Tailles : functions.csv sous-estime les deux fonctions. 8C1D2C04 fait 4 436 octets (pas 3 418) :
l'épilogue commun est en 8C1D3D38 et le pool final va jusqu'à 8C1D3D56.

## 2. word_select_data_load 8C20AD64

Chargement du dictionnaire de saisie par mots : mise à zéro de 13 globales (8C515D00 à 8C515D38),
langue bornée à 0..4, `switch` de langue (cas 0, 1/défaut, 4, 2, 3 dans l'ordre de l'image), un
fichier `ws_data_*.bin` par langue, tampons (`new[]` + `memset`), table des mots des joueurs (12 × 0x18),
cinq listes de contexte, UV des six cadres (`word_select_build_frame_uvs`), puis quatre quads de la
barre de défilement (`word_select_item_table[48]`).

Réglages :
1. Chaînes : l'appel charge la base du pool de chaînes du fichier plus 22 (`add #22,r4`). Le pool
   commence par « SELECT », « NEXT » et « TWindowDD » : les trois pointeurs (8C341858, 8C34185C,
   8C341910) sont maintenant **définis** dans le fichier avec leur chaîne au lieu d'être `extern`
   (P8.1682). Les autres preuves de TWindowDD restent identiques (71/71).
2. Flottants de fin : `float u0, u1, v, dv;` dans cet ordre (P8.406), puis une locale `x` pour
   `t[6].x` lu deux fois (P8.1920). Écart avant : 18 puis 6 octets.
3. Header du fichier : lu par une locale `h = (long *)(fichier = load(...))` (relu en r0, pas
   depuis la globale).

## 3. TWindowSubComCard::run_task 8C1D2C04

Automate à 54 états (`switch (sub_state)`, table de sauts de 54 entrées, 19, 20, 53 et défaut vers
l'épilogue). Chaque état d'ouverture retombe dans l'état d'attente suivant. Deux aides inline :
activation d'un menu (`menu_flags &= ~2`, étiquette de titre +0x98) et d'une fenêtre
d'information (+0x80, titre +0x88).

Changements dans le fichier (les 27 preuves précédentes restent identiques) :
- `ConfirmMenu` : `marked_item` +0x8A et `title_label` +0x98 ; `TKeyBoardControl` : `base_keyboard`
  +0x24 ; champ `wait_frames` +0x54 ; champs de menus typés `ConfirmMenu *`, clavier typé.
- Les neuf `create_*` définis dans le fichier prennent `TWindowSubComCard *self` inutilisé : l'image
  passe this (`mov r12,r4`) (P8.1923).
- `open_card_list` et `open_mail_card` sont statiques et rendent la fenêtre créée (même code).
- `TWindowUserSort` déclarée avec sa taille 0x6C (`mov #108,r5`).

Réglages (dans l'ordre où ils ont été trouvés ; premier essai : 4 432 octets contre 4 436) :
1. `char_file_part2` lu dans une locale juste avant l'appel, aux états 51 et 52 (P8.1924) : sinon
   r11 n'est pas sauvé et `this` passe en r13. Après : taille exacte, 56 octets d'écart.
2. État 24 : `mk = m->marked_item;` avant `short_mail_swap_entries(mk, get_selected(m))` (P8.821).
   Écrit dans l'appel, l'appel est fait d'abord. Après : 34 octets.
3. État 27 : `key = (long)&user_search_current;` avant `new` (P8.1921). Après : 6 octets.
4. États 40 et 52 : locales distinctes (`m2`, `p2`) pour la coloration r13/r14 (P8.1922). MATCH.

## 4. Impasses et formes essayées

Aucune impasse restante sur ces deux fonctions. Formes essayées sans effet :
- 8C20AD64 : `(track + x)` au lieu de `(x + track)` (taille changée), `ws_texel_scale * …`,
  pointeur local `Pos2f *o` (taille changée), échelle en locale `s` (6 octets).
- 8C1D2C04 : `char *part2` déclaré avant `m` ; `m2` seul pour l'état 52 (en tête ou en fin) :
  6 octets chacun. Seule la paire `p2` (état 52) + `m2` (état 40) correspond ; la place de la
  déclaration de `m2` est alors indifférente.

permute.py : non utilisé (les écarts se sont réduits à la main).

## 5. Points à vérifier par l'agent principal

- `proofs.csv` non mis à jour (consigne) : ajouter 8C20AD64 et 8C1D2C04.
- La taille de 8C1D2C04 dans `functions.csv` (3 418) est fausse : 4 436 octets réels.
- Noms de position ajoutés en `@sym` : `word_select_header_8C515D18`, `_8C515D1C`, `_8C515D20`,
  `word_select_frame_origin_8C2ECAC0` (7 couples x y), `word_select_frame_width_8C2ECAF8`
  (6 largeurs). Nouveaux faits : 8C515D24 n'est écrite que pour l'espagnol (+0x20 de l'en-tête) ;
  8C515D10 et 8C515D14 reçoivent des constantes par langue (0x8B/6, 0x93/7, 0x91/7).
- Les quatre `create_*` non définis (8C1D41F4, 8C1D4278, 8C1D43F4, 8C1D4804) reçoivent aussi this :
  ce sont probablement des méthodes ; signatures à revoir.
- `tools/run_proofs.sh` : 1 345 fichiers, 0 échec ; `check_proofs_symbols.py -v` : 0 contradiction.

## 6. Auto-contrôle (graine 2026)

20 états de `run_task` tirés au hasard (`random.seed(2026)`) : pour chacun, les états cibles écrits
dans le source comparés à ceux de l'export Ghidra (8C1D2C04). 19/20 identiques au script ; le 20e
(état 38 : 1, 39, 41) est un artefact du script (le caractère Ghidra `'\''` = 39 lu comme 92),
correct à la relecture. Résultat : 20/20. La preuve elle-même est à l'octet (MATCH).
