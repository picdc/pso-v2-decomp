# 210 : unités 103, lot 2 (phase 106)

Le lot reprend les fonctions du jeu restées proches (`near`) et les cinq `word_select_build_text_*`.

| État | Fonctions |
|---|---:|
| Passées à `@addr` | 21 |
| Écrites à neuf, proches (`near`) | 2 |

Neuf unités passent de partielles à complètes (`@unit`). Aucune preuve existante n'est perdue.

La forme la plus rentable est la lecture morte `(void)champ;`, signalée en commentaire. Rien ne prouve qu'elle
était dans la source. Sa place exacte compte.

## 1. Fonctions prouvées

Les écarts sont en octets, pool compris. L'écart après est 0 pour toutes.

| Fichier | Adresse | Avant | Forme | Pattern |
|---|---|---:|---|---|
| `TWindowDD` | 8C20D7D0 (es) | à écrire | borne par aide `ws_min` ; `kind = 2` avant les appels | P8.2285, P8.2286 |
| `TWindowDD` | 8C20E8B4 (de) | à écrire | accesseurs ; recherche écrite en place | P8.2285, P8.2287 |
| `TWindowDD` | 8C20FAD8 (fr) | à écrire | accesseurs ; `gender = 0` puis `switch` sans `default` | P8.2285, P8.2287 |
| `TWindowDD` | 8C210D28 | 28 | un compteur par liste | P8.2288 |
| `gap_8C0C526C` | 8C0C52F4 | 41 | angles `long` masqués un par un | P8.2283 |
| `gap_8C0C526C` | 8C0C532C | 11 | même forme | P8.2283 |
| `gap_8C0C526C` | 8C0C5344 | 44 | même forme | P8.2283 |
| `gap_8C0C526C` | 8C0C5648 | 5 | même forme | P8.2283 |
| `gap_8C0C526C` | 8C0C5658 | 14 | même forme | P8.2283 |
| `TObjHashiBase` | 8C11A6C8 | 15 | lecture morte de toute la chaîne | P8.2281 |
| `TObjHashiBase` | 8C11A8CC | 17 | même forme | P8.2281 |
| `TObjHashiBase` | 8C11AAF4 | 29 | même forme | P8.2281 |
| `TItemObjMoonAtomizer` | 8C259210 | 12 | référence à une petite structure | P8.2284 |
| `unit_8C0C3A68` | 8C0C3CFC | 124 | `n *= 4;` seul, puis `n + n` | P5.15 |
| `TOMineIcon01` | 8C13DF34 | 51 | `(void)mine_texlist;` | P8.2280 |
| `TObjGrass` | 8C04CA48 | 22 | `(void)entry_param6;` | P8.2280 |
| `TItemLoad` | 8C193D60 | 5 | `(void)m_sectors;` | P8.2282 |
| `TObjEnePackBase_8C0E3A94` | 8C0E404C | 21 | locale, pointeur, puis lecture morte | P8.2282 |
| `TTecLuker` | 8C0B4758 | 2 | identifiant lu par un accesseur | P8.2291 |
| `TOAttackableCol` | 8C2630E4 | 16 | `(void)o->hits_left;` | P8.2290 |
| `TObjEneMe1Canadin` | 8C093D80 | 6 | deux lectures mortes, dans l'ordre | P8.2289 |

## 2. Fonctions proches

| Adresse | Avant | Après | Formes essayées |
|---|---:|---:|---|
| 8C20C89C (`build_text_en`) | à écrire | 7 | taille exacte ; registres d'une boucle permutés (r1 et r4) |
| 8C20BFE0 (`build_text_jp`) | à écrire | 58 | taille exacte ; `n` attendu en r11, obtenu en r14 |
| 8C0931C0 | 12 | 10 | indices de `node_positions` corrigés ; rotation sans gain |
| 8C0475C4 | 47 | 47 | 4 octets avec les aides écrites à la main (non gardé) ; 37 formes |
| 8C1D5E64 | 19 | 19 | adresse avant le test, compteurs, accesseur |
| 8C21CE58 | 14 | 14 | ordre des restes, locales ; 4 octets avec un pragma interdit |
| 8C09A294 | 14 | 14 | 0 octet avec des pragmas interdits |
| 8C140734 | 15 | 15 | six lectures mortes |
| 8C043774 | 14 | 14 | cinq lectures mortes |
| 8C120550 | 12 | 12 | ordre des écritures, aides inline, lectures mortes |
| 8C05C54C | 9 | 9 | accesseur de la cible, aide de validité |
| 8C1C9900 | 9 | 9 | `break`, `default` en tête ou en fin, ternaire |
| 8C126A18 | 8 | 8 | accesseur des drapeaux, prédicats inline |
| 8C198E88 | 8 | 8 | ordre des affectations, pas en deux temps |
| 8C09EE10 | 7 | 7 | locales par boucle, indice au lieu du pointeur |
| 8C02DF90 | 6 | 6 | accesseurs du compte et de l'étiquette |
| 8C168A54 | 5 | 5 | accesseurs, prédicats inline |
| 8C24AFB0 | 5 | 5 | ordre des écritures, accesseurs |
| 8C18D240 | 4 | 4 | sept lectures mortes |
| 8C215664 | 4 | 4 | six lectures mortes |
| 8C0600D8 | 68 | 68 | trois lectures mortes |
| 8C1C9F14 | 38 | 38 | quatre lectures mortes |
| 8C17A2FC | 143 | 143 | accesseur du porteur, locales |
| 8C162400 | 173 | 173 | accesseur du tableau, pointeur en locale |
| 8C088000 | 208 | 40 | trois champs lus dans l'ordre, produits intercalés (P8.2314) ; r3 et r5 permutés |
| 8C124EC4 | 280 | 4 | trois lectures mortes (P8.2307) ; deux instructions inversées |
| 8C20B6C0 | 21 | 21 | neuf lectures mortes |
| 8C107B18 | 379 | 379 | huit lectures mortes |
| 8C0DF510 | 143 | 143 | neuf lectures mortes |
| 8C19B5C8 | 216 | 216 | accesseurs de la liste et du curseur |
| 8C1001B8 | 362 | 362 | sept lectures mortes |
| 8C0D1594 | 580 | 580 | sept lectures mortes |
| 8C1B798C | 594 | 594 | huit lectures mortes |

Non reprises dans cette phase : 8C05C638, 8C0E0E2C, 8C168D64, 8C206E48 et 8C23AF30.

## 3. Impasses

- **Boucle précédée d'un `bra` à délai vide** (8C1B798C, 8C0D1594) : aucune lecture morte ne vide ce délai.
- **`build_text_jp`** : la forme exacte connue fait du troisième paramètre un `long` réutilisé comme compteur. Elle
  contredit l'appelant `word_select_show_received_message`. Elle est écartée.
- **8C09A294 et 8C21CE58** : `permute.py` descend à 0 et à 4 octets, avec des pragmas interdits.

- **Lecture morte d'une locale flottante** : aucun effet (8C20B6C0, 8C107B18, 8C0DF510, 26 formes).
- **8C17A2FC** : `permute.py` descend à 92 octets en lisant un pointeur non initialisé. Forme écartée.

## 4. Points à vérifier

- `TObjEneMe1Canadin::state_chase` (8C0931C0) lisait `node_positions[3]` et `[4]`. L'image lit `[5]` et `[6]`
  (décalages 0x46C et 0x478). La source est corrigée.
- Le lot 3 a levé 8C0371E0 et 8C0E614C par P8.2307 et P8.2308. P8.2280 (8C04CA48) est de la même famille.
- Les cinq `word_select_build_text_*` rendent un `long` dans leur prototype.
- `word_select_get_string` et `word_select_text_append` sont sous `auto_inline off` (P8.1004).
- **Plafond de variantes dépassé** : environ 164 variantes sur jp et 120 sur en, pour une cinquantaine permise.

## 5. Autocontrôle

Graine 2026 : 20 éléments tirés parmi les 50 lignes des tableaux (avant l'ajout de quatre lignes) et les 12 patterns. Pour chaque fonction, l'écart
avant est recalculé sur la version de départ, l'écart après sur la version actuelle, et la forme est relue dans le
code. Résultat : 20 sur 20 exacts.
