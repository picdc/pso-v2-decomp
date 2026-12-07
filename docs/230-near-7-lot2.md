# 230 — Lot 2 (phase 126) : dix `near` du jeu à écart moyen (12 à 46 octets), mwshc

_Chantier de `specs/125-near-7/`, US1. Sous-agent du lot 2, worktree `phase126-2` (base c9327e12). 10 fichiers,
10 `near`. 2026-12-07._

## Bilan

- **Deux fonctions gagnées** : 8C1188F0 `LoadPvmFileTls` (12 → **MATCH**) et 8C04B924 `font_cache_render_glyph`
  (41 → **MATCH**). Deux unités deviennent complètes : `str_LoadPvmFileTls_s_load_er` (4/4) et
  `TNECFontEORFunction` (`@unit-partial` → `@unit` dans les deux fichiers).
- **Huit `near` restent**, écart inchangé : 8C173400 (15), 8C105264 (19), 8C09C04C (35), 8C1001B8 (35),
  8C0AF604 (39), 8C129310 (41), 8C226054 (43), 8C1B4E78 (46).
- **Patterns** : P8.2740 (prouvé, 8C1188F0) : type de retour d'une aide en ligne ; P8.2741 (prouvé, 8C04B924) :
  pointeur déclaré en tête et compteur `unsigned int`.
- **Piste nouvelle** : `permute.py` ne mute que le corps de la fonction. Tout ce qui est hors du corps (types de
  retour et paramètres des aides en ligne, corps des aides, prototypes des appelés, types des globales et des
  champs) n'a jamais été balayé à la machine. Le gain vient de là. Les balayages « hors du corps » des neuf autres
  fonctions sont notés plus bas : aucun effet.
- **`permute.py` sur le corps d'une aide en ligne** : `--def` peut désigner la définition de l'aide (constructeur en
  ligne, méthode en ligne) avec l'adresse et le symbole de la fonction mesurée : l'outil mute le corps de l'aide et
  mesure l'appelant. Essayé sur trois aides (constructeur en ligne de `TQuestData`, `relocate()`,
  `blend_vertex_kind`), 10 minutes chacune : aucune baisse.
- **Graines** : 8C04B924 avait eu cinq recherches de 10 minutes sans gain ; la graine 126 l'a trouvé (à un cast
  près). Changer de graine vaut une recherche de plus.
- **Méthode** : copie de `mw_compare.py` au brouillon (`objdump -z`, une ligne par mot, alignée par adresse :
  l'affichage `--diff` se décale sur les pools et les tables de saut) ; écart lu mot à mot ; hypothèse nommée ;
  balayage scripté (`sweep.py` du brouillon : remplacements dans une copie, mesure du fichier entier, autres `@addr`
  contrôlées) ; `permute.py` en tâche de fond (`--jobs 2`, graine 126, deux recherches au plus).

## Par fonction

### 8C1188F0 `LoadPvmFileTls` : 12 → MATCH (gagnée)

- **Écart lu** (6 mots) : lecture du nombre de textures (`h.count = pvm_read16()`), premier octet. Image :
  `mov.b @r5,r0 ; extu.b r0,r0 ; extu.b r0,r0 ; mov r4,r3 ; add #1,r3 ; mov.l r3,@r1`. Nous : l'octet en r3, le
  curseur suivant en r0, la conversion plus tard (`extu.b r3,r0`). Les lectures de la taille et des drapeaux, même
  aide, correspondaient déjà.
- **Hypothèse** : la conversion de l'octet (`unsigned char` rendu par l'aide) vers le `unsigned long` de
  `pvm_read16` est un nœud à part ; l'allocateur ne fusionne pas la temporaire du résultat avec `v`. Le type de
  retour de l'aide décide de ce nœud. `permute.py` ne pouvait pas le trouver : l'aide est hors du corps.
- **Balayage** : 7 formes de `pvm_read8` (retour `unsigned char`, `unsigned long`, `unsigned short`, `long` ;
  copie locale, pointeur local, post-incrément) × 6 formes de `pvm_read16` = 42 variantes. MATCH avec un retour
  `unsigned long` ou `long` (quatre formes de `pvm_read16` sur six) ; `unsigned short` : 398 ; copie locale de
  l'octet : 429.
- **Forme gagnante** : `static inline unsigned long pvm_read8() { return *pvm_load_cursor++; }`, rien d'autre.
  Même sens : la valeur rendue est l'octet lu (0 à 255).
- **Contrôles** : `mw_compare.py` 4/4 ; `run_proofs.sh` du fichier : 0 échec ; `match_units.py` : unité complète ;
  `check_proofs_symbols.py` : 0 contradiction. Aucun début de fonction nouveau (8C1188F0 est dans
  `symbols/functions.csv`).
- `permute.py` lancé avant la trouvaille (graine 126) : arrêté à 4 minutes (12), inutile ensuite.

### 8C173400 `quest_script_create` (15)

- **Écart lu** (15 mots) : registres conservés dans les cas 2, 3 et 4 (constructeur en ligne
  `TQuestData(parent, data, size, 0, 0)`). Image, cas 2 : objet r14, taille r13, données r12 ; cas 3 et 4 : taille
  r14, objet r13, données r12. Nous : cas 2 objet r14, données r13, taille r12 ; cas 3 et 4 taille r14, données
  r13, objet r12. Les données sont toujours au dernier rang dans l'image, un rang plus haut chez nous.
- **Hypothèses** : (a) types des globales et des paramètres du constructeur en ligne (conversion à la liaison,
  comme P8.2740) : 54 combinaisons (`char *`, `void *`, `unsigned char *` ; `long`, `unsigned long`, `int` ;
  paramètres `char *`, `void *`, `const void *`, taille `long`, `unsigned long`, `int`) : 15 ou pire ;
  (b) corps du constructeur (`n = size + 0x400`, copie des données, `header` en locale, taille recalculée) : 15 à
  493 ; (c) prototype de `syMalloc_wrap_8C011E9C` (`long`) : 15.
- `permute.py` 12 minutes (graine 126, 3 340 essais) : 15 ; sur le corps du constructeur en ligne, 10 minutes
  (graine 127, 7 500 essais) : 15 ; graine 2027, 8 minutes (3 310 essais) : 15. Total : 30 minutes.
- **Cause** : registres (rang des paramètres du constructeur en ligne) ; non résolu.

### 8C105264 `load_rel_file` (19)

- **Écart lu** (19 octets) : taille en r14 et porteur (`h`, résultat du `new`) en r13 chez nous ; l'inverse dans
  l'image. `name` en r12 des deux côtés.
- **Hypothèses** : (a) types hors du corps : retour de `gs_get_file_size`, type de la locale, champ `size`
  (27 combinaisons) ; locales de `relocate()` (`n`, `i`), `set_name(const char *)`, retour de
  `TGStream_load_file_alloc`, `current_load_file_name` (32) : 19 ou 20 ; (b) copies de la taille (test sur une
  copie, copie dans le `if`, après le `new`) : 19 (la propagation des copies les ôte).
- **Lecture du résultat de `permute.py`** : 6 octets avec `unsigned short size` et une copie pour le test : les
  registres deviennent justes, mais la taille est tronquée (`extu.w r0,r13`), sens changé, écarté. Le résultat dit
  seulement que le rang de la taille change quand sa définition n'est plus une simple copie de r0.
- `permute.py` 12 minutes (graine 126, 9 301 essais) : 6 en tronquant, écarté ; 19 sinon. Sur le corps de
  `relocate()`, 10 minutes (graine 127, 9 499 essais) : 19 ; graine 2027, 8 minutes (8 375 essais) : 19. Total :
  30 minutes.
- **Cause** : registres ; aucune forme qui garde la taille sur 32 bits.

### 8C09C04C `chara_proportion_blend_vertices` (35)

- **Écart lu** : les quatre curseurs. Image : `cnt` r14, `rem` r13, `s1` r12, `s2` r11, `s3` r10, `d` r9, `j` r8,
  soit exactement l'ordre des déclarations de la source. Nous : `d` r12 et `s1` r9 échangés, le reste juste ; puis
  les registres flottants de la dernière formule suivent.
- **Hypothèses** : (a) l'aide en ligne `blend_vertex_kind(d, &kind)` promeut `d` : signature (`void *`,
  `const`, valeur, casts : 7 formes) et switch écrit à la main dans la boucle (3) : 35 ; (b) prototypes de
  `u32_bits_to_float` et `float_bits_to_u32` (9) : 35 ; (c) types des curseurs (`long *`, 16) : 35 ou erreur ;
  (d) boucle vide : `e` lu dedans ou après, `while`, `!=`, décompte (6) : 35 à 634.
- `permute.py` 12 minutes (graine 126, 7 978 essais) : 35 ; sur le corps de `blend_vertex_kind`, 10 minutes
  (graine 127, 8 899 essais) : 35. Types de `cnt`, `rem`, `j`, `n`, `i` (`int`, `unsigned int`, 10) : 35 à 40.
- **Cause** : registres ; la boucle vide reste la seule prise connue (phases 121 à 124 : 4 octets en la rendant
  infinie, écarté).

### 8C1001B8 `slime_anim_set` (35)

- **Écart lu** : branche `anim >= 9`. Mêmes instructions ; les deux copies de `a` (`q = &a->p2`, base a+44 de
  `duration`) sortent dans l'autre ordre (image : `q` d'abord), et les temporaires suivent (adresse du modèle r11
  contre r1, constantes 0x42C/0x430 r6/r5 contre r3/r1).
- **Essais** : ordre des trois écritures finales (6) : 35 à 466.
- `permute.py` 12 minutes (graine 126, 9 536 essais) : 35.
- **Cause** : registres et ordre des copies ; non résolu.

### 8C0AF604 `player_collect_technique_targets` (39)

- **Écart lu** : `techs` r14 dans l'image, r11 chez nous ; `p` r11 contre r12 ; compteur r11 contre r14.
- **Hypothèses** : (a) accesseur en ligne `get_techs()` (retour `void *`, `char *`, `unsigned long`, référence ;
  `&p->techs` direct) : 39 ou 80 (et la fonction voisine 8C0AECD4 tombe) ; (b) prototypes
  `tech_targets_set_entry` (`short k`, `long id`), `tech_targets_set_count(long)`, retour `void *` de
  `LockOn_find_entry` (12) : 39 ou 282.
- Types de `i` et `j` (`unsigned int`) avec `techs` déclaré en tête (8) : 39.
- `permute.py` 12 minutes (graine 126, 7 418 essais) : 39 ; graine 2027, 11 minutes (9 723 essais) : 39.
- **Cause** : registres ; non résolu.

### 8C04B924 `font_cache_render_glyph` : 41 → MATCH (gagnée)

- **Écart lu** : paramètres copiés dans l'autre ordre (image `g` r8, `e` r9 ; nous `g` r9, `e` r8). La suite en
  découle : `u` prend le registre de `g` dans l'image (lu avant `v`), celui de `e` chez nous (lu après `v`).
- **Hypothèses** : (a) types de `u`, `v` et de l'indice de `src` (60) : 41 ; (b) champs de `GlyphEntry` (`width`
  `unsigned char` ou `char`, `code` et `u`/`v` signés) et cast du retour de `font_char_width` (7) : 41 (deux
  voisines tombent avec les champs signés) ; (c) type du paramètre `g` (`long`, `unsigned long`, `short`, `int`,
  avec ou sans cast au test, 6) : 41 à 147.
- **Trouvaille** : `permute.py` 10 minutes (graine 126, 10 976 essais) : 14 octets, avec trois changements de
  portée et de type (`char *tex;` et `unsigned int u;` en tête, `tex` affecté avant `src`, `pix` dans la boucle)
  et le cast `(unsigned short)(g - 0x20)` retiré. Le cast retiré change le sens si `g < 0x20` et l'image a bien
  `add #-32 ; extu.w` : remis à la main, MATCH.
- **Réduction** (24 variantes) : il faut (1) `char *tex;` en première locale, affecté avant `src`, et (2) `u` en
  `unsigned int`. Seul (2) : 54 ; seul (1) : 41 ; (1) affecté après `src` : 10 ; `pix` dans la boucle : sans effet.
- **Forme gagnante** : `char *tex;` en tête ; `unsigned int u = e->u;` ; `tex = font_texture_data;` puis `src`.
  Même sens. Pattern P8.2741.
- **Contrôles** : `mw_compare.py` 25/25 ; `run_proofs.sh` du fichier : 0 échec ; `match_units.py` : unité
  complète ; `check_proofs_symbols.py` : 0 contradiction ; 8C04B924 est dans `symbols/functions.csv`.

### 8C129310 constructeur `TContainerAncient01` (41)

- **Écart lu** : fin du constructeur. Image : copie `effect_pos = pos` (r4 source, r3 destination, r1/r0 données)
  puis seulement l'adresse du rayon et la constante 2.0f ; `effect_pos.y` chargé avant le `fdiv` (fr2). Nous : la
  constante et l'adresse sont chargées avant la copie (r0/r1 pris), la copie passe en r6/r5/r4/r3, `y` est chargé
  après le `fdiv` (fr0).
- **Hypothèses** : (a) forme de la copie (`Vec3f p` intermédiaire, aide en ligne `vcopy`, pointeurs source et
  destination, 4) : 41 ; (b) frontière de bloc entre la copie et le calcul (`do { } while (0)`, étiquette, blocs,
  `if (1)`, 5) : 41 ; (c) diagnostic seulement (pas dans la preuve) : `#pragma scheduling off`, `peephole off`,
  `opt_lifetimes off`, `opt_dead_code off`, `opt_strength_reduction off`, `opt_loop_invariants off` : 41 ;
  `opt_common_subs off` 64, `opt_propagation off` 59, niveaux 1 à 3 : 57 à 244. L'ordre vient donc de
  l'optimiseur global, pas de l'ordonnanceur.
- `permute.py` 12 minutes (graine 126, 10 779 essais) : 41 ; graine 2027, 11 minutes (12 227 essais) : 41.
- **Cause** : ordre (constantes placées avant la copie par l'optimiseur) ; non résolu.

### 8C226054 `TWindowMessageLog::scroll_to_current` (43)

- **Écart lu** : lectures flottantes. Image : largeur, `cy`, `ly`, `lh` (fr1, fr2, fr3, fr0) ; adresse de
  `clamp_scroll` chargée avant la constante 24.0 (pool 9.0, adresse, 24.0). Nous : `cy` chargé en dernier (fr3),
  `ly` en fr2 ; pool 9.0, 24.0, adresse.
- **Essais** : aides en ligne pour les lignes (`msg_line(lines, i)`, pointeurs `c` et `l`, 2) : 43 ; aide de bas de
  ligne (sens changé, diagnostic) : 72.
- `v` ou `cy` déclarés en tête, `prev` séparé (6) : 43 à 89.
- Écriture par `scroll->v` (copie d'un `Vec2f`, champs, pointeur `&scroll->v`, 3) : 43 à 133.
- `permute.py` 10 minutes (graine 126, 10 521 essais) : 43.
- **Cause** : ordre des lectures (`cy` descendu vers son usage chez nous) ; non résolu.

### 8C1B4E78 `TBoss4Type1::add_radar_markers` (46)

- **Écart lu** : copies de `pos` des marqueurs 2 et 3. Image : pointeur r3, données r1/r0 (comme au marqueur 1).
  Nous : marqueur 2 pointeur r5, données r3/r1 ; marqueur 3 pointeur r11 (le registre de `-r`, libre juste avant),
  alors que l'image ne prend r11 qu'au marqueur 4.
- **Hypothèses** : (a) prototype de `radar_add_marker_scaled` (pointeur `const`, `void *` ; couleur `unsigned
  long`, `int` ; drapeaux `int`, `unsigned short` : 27) : 46 ; (b) constante 5.0f différente au marqueur 2
  (diagnostic, mise en commun) : registres inchangés ; (c) quatrième et troisième marqueurs dans des `Vec3f`
  propres, copie remontée avant le `if`, ordre `z` puis `x`, `-=` (5) : 51 à 205.
- `s`, `c`, `p`, `i`, `r` en tête ou d'autres types (15) : 46 ou 48.
- `permute.py` 12 minutes (graine 126, 10 191 essais) : 46.
- **Cause** : registres des copies ; non résolu.

## Tableau

| Adresse | Fonction | Écart | Balayages | `permute.py` (min, essais) | Résultat |
|---|---|---:|---:|---|---|
| 8C1188F0 | `LoadPvmFileTls` | 12 → 0 | 42 | 4 (arrêté) | **MATCH** (P8.2740) |
| 8C173400 | `quest_script_create` | 15 | 67 | 30 (12 + 10 sur l'aide + 8) | registres |
| 8C105264 | `load_rel_file` | 19 | 72 | 30 (12 + 10 sur l'aide + 8 ; 6 en tronquant, écarté) | registres |
| 8C09C04C | `chara_proportion_blend_vertices` | 35 | 51 | 22 (12 + 10 sur l'aide) | registres |
| 8C1001B8 | `slime_anim_set` | 35 | 6 | 12 | registres, ordre |
| 8C0AF604 | `player_collect_technique_targets` | 39 | 37 | 23 (12 + 11) | registres |
| 8C04B924 | `font_cache_render_glyph` | 41 → 0 | 107 | 10, 10 976 (14 en retirant un cast) | **MATCH** (P8.2741) |
| 8C129310 | ctor `TContainerAncient01` | 41 | 21 | 23 (12 + 11) | ordre |
| 8C226054 | `scroll_to_current` | 43 | 12 | 10 | ordre |
| 8C1B4E78 | `add_radar_markers` | 46 | 48 | 12 | registres |

## Points à trancher

- **8C1188F0** : `pvm_read8` rend un `unsigned long`. Même valeur ; l'aide sert aussi à la taille et aux drapeaux,
  qui correspondent toujours. Proposé comme forme ordinaire.
- **8C04B924** : `char *tex;` en première locale, affecté avant `src` ; `u` en `unsigned int`. Même sens. La forme
  vient de `permute.py` réduite à la main (cast remis). Proposé comme forme ordinaire.
- **Outil** : une mutation de `permute.py` sur les types de retour et de paramètres des aides en ligne du fichier
  (et sur les prototypes des appelés) aurait trouvé 8C1188F0. À ajouter au lot outils d'une phase suivante.

## Écarts aux consignes

- Aucun pragma, aucun `volatile`, aucun `@flags` ni compilateur changé dans les preuves. Les pragmas `opt_*` n'ont
  servi qu'au diagnostic (brouillon).
- Balayages comptés à part des variantes écrites ; aucun ne dépasse 300 par fonction (107 au plus, 8C04B924).
- `permute.py` : 30 minutes au plus par fonction (8C173400 et 8C105264 : recherches de graine 2027 arrêtées à
  8 minutes pour tenir le plafond).
- **Trois recherches en parallèle pendant environ deux minutes** (02:53) : l'arrêt de la file A a échoué (le
  `pgrep -f` du script se trouvait lui-même) ; la recherche en trop (8C04B924) a été tuée par PID. Aucune autre.
- Un balayage hors de mes cibles, au brouillon seulement (8C19804C, motif du double `extu.b` de P8.2740, 6 formes :
  91 à 93, pire que 8) : rien d'écrit dans le dépôt.
- Aucun processus laissé en arrière-plan.

## Auto-contrôle

20 éléments tirés au hasard (graine 2026) parmi 24 affirmations de ce document, relus contre le code et les
sorties : **20/20 conformes**. Relus : MATCH et `@unit` de 8C1188F0 ; balayage `pvm_read8` (`unsigned short` 398,
`long` MATCH, refaits) ; registres de l'image cités pour 8C173400 (r14, r12), 8C105264 (r13), 8C09C04C (r9),
8C1001B8 (r11), 8C0AF604 (r14), 8C04B924 (`mov r5,r9`), 8C129310 (adresse du rayon après la copie), 8C226054
(pool 9.0, adresse, 24.0), 8C1B4E78 (pointeur r3) ; `scheduling off` 41 (refait) ; essais de `permute.py` dans le
journal de file ; P8.2740 dans docs/45 (index et section).
