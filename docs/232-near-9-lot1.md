# 232 — Lot 1 (phase 128) : `near` du jeu à grand écart (rendu, géométrie)

_Chantier de `specs/127-near-9/`, US1. Sous-agent du lot 1, worktree `phase128-1`. Huit fichiers, dix `near`.
2026-12-07._

## Bilan

- **Aucune fonction gagnée**, mais deux grands écarts baissent nettement :
  - `fog_entry_animate` (8C121E6C) : **286 → 83** octets.
  - `TObjCMSprCharSelBG_draw_polygon_8C196CA4` (8C196CA4) : **535 → 505** octets.
- **En-têtes faux corrigés** : `draw_tail` (8C0DF510) annonçait 143 octets, `try_place_opposite_side` (8C0E0E2C)
  236. Mesurés : **19** et **87** (écarts réduits en phase 107, en-tête jamais mis à jour). Les huit autres
  en-têtes étaient justes.
- **`gap_8C206CE0.cpp`** : la zone `#pragma auto_inline off` (ligne 10) est retirée. Les trois `@addr` restent
  justes, `word_filter_apply` reste à 114. `text_contains_banned_word` appelle toujours `word_filter_apply`
  (l'appel est vérifié par sa relocation).
- **Méthode qui a payé** : lancer `permute.py` depuis une **autre** forme que celle du fichier (forme de structure
  plus juste mais plus loin en octets), puis réduire le résultat au seul changement utile et le reporter sur la
  forme du fichier (P8.2801). Les deux gains viennent de là. Les recherches lancées depuis la forme du fichier
  (phases 122 et 124) ne les avaient pas trouvés.
- **Patterns** : P8.2800 (observé), P8.2801. Plage P8.2800 à P8.2819.
- **Preuves** : `tools/run_proofs.sh` sur les huit fichiers touchés : 0 échec (voir « Contrôles »).

## Tableau

| Adresse | Fonction | Avant | Après | Cause de l'écart restant |
|---|---|---:|---:|---|
| 8C196CA4 | `TObjCMSprCharSelBG_draw_polygon_8C196CA4` | 535 | **505** | créneau de `s3.x` (r2 contre r0), r11/r12 de la boucle des textes, copie de `poly[i]` |
| 8C121E6C | `fog_entry_animate` | 286 | **83** | `n` et `hi` permutés (r13/r9) dans la branche `mode & 4` |
| 8C168D64 | `TPhotonLine_apply_blast_to_targets` | 332 | 332 | test mort `mov #0,r0 ; tst r0,r0` sans `tst` de `p` |
| 8C168A54 | `TPhotonLine_spawn_photon_blast` | 5 | 5 | `n` dans r0 (image) contre r1 |
| 8C0DF510 | `draw_tail` | 19 (en-tête : 143) | 19 | ordonnancement de la lecture de `depth` autour de `p[2].y` |
| 8C0E0E2C | `try_place_opposite_side` | 87 (en-tête : 236) | 87 | constante 0x8000 chargée tôt ; `t.x` lu avant le produit |
| 8C206E48 | `word_filter_apply` | 114 | 114 | `mask[i]` relu par l'image (pas de sous-expression commune), indices de la double boucle |
| 8C1C47C4 | `run_task__12TObjRaderCol` | 114 | 114 | `bra fin ; nop` mort en plus dans l'image |
| 8C09C04C | `chara_proportion_blend_vertices` | 35 | 35 | `d` et `s1` permutés (r12/r9) |
| 8C1001B8 | `slime_anim_set` | 35 | 35 | registres de travail décalés (r1/r3/r5/r6) |

## Par fonction

### 8C121E6C `fog_entry_animate` : 286 → 83

- **Écart lu** : à partir de 8C1221F0 (branche `mode & 4`). `n` est en r13 chez nous, r9 dans l'image ; `hi`
  l'inverse. La boucle `njSin` du côté `d > 0` est décalée sur toute sa longueur (registres et créneaux).
- **Hypothèse** : rang des registres préservés de `n` et `hi`. Essais : un seul `hi` pour le bloc `mode & 4`
  (9 places de déclaration) : 297 partout, la place ne joue pas ; `register` sur `n` ou `hi` : 286.
- **Recherche depuis une autre forme** : `permute.py` (10 min, interrompu à 7) depuis la forme « `hi` unique »
  (297) : 93. Réduction glouton des 12 morceaux : deux suffisent, `long len` remonté en tête et le déplacement
  `s->tables[from++] = x;` après `done++; ang += step;`.
- **Report sur la forme du fichier** : le déplacement seul donne **83** (avec `len` en tête : 100). Gardé.
  La fonction fait 1 686 octets contre 1 682 dans l'image (avant : taille exacte) ; l'écart mesuré tient compte de
  ces 4 octets.
  Même sens : `x` est calculé avant ; `hi`, `from`, `done`, `ang` sont quatre variables distinctes.
- **Autres ordres des quatre instructions** : 186, 186, 83, 284, 285. L'ordre de la boucle du côté `d < 0` ne
  bouge rien d'utile (186).
- **Reste** : l'échange `n`/`hi`. `permute.py` 10 min depuis la forme à 83 : 83. Depuis la forme où `from2` et
  `hi2` de la fonction remplacent `from` et `hi` du bloc (119, 1 686 octets) : 119, aucune baisse.

### 8C196CA4 `TObjCMSprCharSelBG_draw_polygon_8C196CA4` : 535 → 505

- **Écart lu** : la pile de l'image se lit dans les décalages : `s3` +0, `s1` +8, `s4` +16, `s2` +24, `sz3` +32,
  `p` +40, `d` +48, `sz2` +56, `pos2` +64. C'est l'ordre inverse de déclarations avec `sz2` entre `pos2` et `d`.
- **Hypothèse 1** : déclarer `sz2` à cette place (portée de fonction). La pile devient exacte, mais la taille
  repasse à 1 616 (1 058 octets) : `s3.x` est rangé par `mov #0,r2 ; add r15,r2 ; fmov fr5,@r2`, l'image par
  `mov #0,r0 ; fmov fr5,@(r0,r15)` (déjà décrit par P8.2660).
- **Créneau de `s3.x`** : 18 formes à pile exacte, aucune ne donne la forme indexée : écritures séparées
  (`y` puis `x`, `x` puis `y`), `s3.x = s3.y`, `float one`, `(float)1`, tableau `float s3[2]`, pointeur
  `Vec2f *q`, `(&s3.y)[-1]`, aide en ligne qui rend le pointeur (trois corps), `s3` en bloc, initialisé
  `{1.0f, 1.0f}`. Lecture : la forme indexée demande que r0 soit libre entre le calcul du décalage et le
  rangement ; le second rangement d'une paire chevauche toujours le `mova` de la constante -250.0f. Une
  écriture seule de `s3.x` prend bien la forme indexée (essai de diagnostic, sens changé).
- **Recherche depuis la pile de l'image** : `permute.py` 15 min depuis la forme à pile exacte (1 058) : 505.
  Réduit à trois changements, reportés sur la forme du fichier :
  1. déclarations : `s4, sz3, n, s2, s3, s1, color, sz2` (`sz2` rendu à la fonction, juste avant `i`) ;
  2. `a *= 369.0f` avant l'appel 82, puis `sz2.x = a / 32.0f` avant `pos2.x = e` ;
  3. `n = cm_center_class(o)` avant `a = a * a * a`.
  Même sens : l'appel 82 lit `pos2` et `sz2`, pas `a` ; les deux affectations déplacées ne dépendent pas l'une de
  l'autre. Chacun seul : 529 (déclarations), 523 (avec 2), 511 (2 et 3 sans les déclarations). Les trois : **505**.
- **Rejeté** : la forme brute de `permute.py` gardait des déclarations mortes (`float y` en tête, masquée par la
  locale du bloc) ; sans elles : 508, puis 505 une fois la réduction refaite. Aucune déclaration morte gardée.
- `permute.py` 15 min depuis la forme à 505 : 505 (arrêtée à 5 min, aucune baisse).
- **Boucle des textes** (r11/r12) : 5 formes (`n++` en tête de l'incrément, `n++` dans l'indice, corps en bloc,
  chaîne en locale, compteur propre) : 533 à 543 depuis la forme à 535. Non gardé (2 octets, forme moins nette).

### 8C168D64 `TPhotonLine_apply_blast_to_targets` (332, inchangé)

- **Écart lu** : l'image a `mov #0,r0 ; tst r0,r0 ; bt` après `p->receive_attack(…)` (deux fois), sans test de
  `p`. La forme du fichier (`r = 0; if (p) r = 0; return r;`) laisse un `tst r10,r10` sans branche.
- **42 corps de `photon_debug`** : tout corps sans branche est replié avant le code (1 108 octets : constantes,
  `static const`, `(long)p * 0`, `p - p`, `(char)0x100`, `>> 32`, structure à un champ, tableau, pointeur sur
  la locale, `if (0) return 1;`, `do { return 0; } while (0)`, `auto_inline on` sans `inline`). Avec une branche
  sur `p` (`if (p) return 0; return 0;`, ternaire, `if/else`) : la forme de P8.271 apparaît
  (`tst p ; bt L ; bra J ; mov #0,r0 ; L: mov #0,r0 ; J: tst r0,r0`), 1 280 octets. Aide en ligne imbriquée :
  appelée (profondeur). Locale de boucle remise à 0 : déjà essayée (phase 122).
- **Forme limite non gardée** : `long r = 0; switch ((long)p) { case 0: r = 0; } return r;` : 328 (le `tst` de
  `p` passe après le `mov #0,r0`). Gain de 4 octets pour une forme plus artificielle encore.
- `permute.py` 10 min depuis cette forme (328) : 328.
- **Lecture** : il faut une jonction de deux chemins qui portent chacun 0 sans test pour l'atteindre. Ni
  constante ni branche sur `p` ne la donnent. Impasse.

### 8C168A54 `TPhotonLine_spawn_photon_blast` (5, inchangé)

- Relu : l'image charge `b->count` dans r0, `movt` dans r1 ; chez nous l'inverse. `permute.py` 10 min depuis
  « `n` déclaré avant `idx` » (34) : 5.

### 8C0DF510 `draw_tail` (19 ; en-tête corrigé)

- Relu. Forme naturelle (`p[2].y = yy;` puis `depth` dans l'appel) : 143 ; l'adresse de `depth` part tôt dans
  r1 et `p[2].y` est rangé par `@(r0,r15)`. Même mécanisme que `s3.x` de 8C196CA4 : rangement par base ou par
  indice selon que r0 est libre. `permute.py` 10 min depuis la forme naturelle : 88. Inchangé.

### 8C0E0E2C `try_place_opposite_side` (87 ; en-tête corrigé)

- **Écart lu** : `0x8000` chargé tôt dans r1 (l'image : dans r0 après `ftrc`) ; `t.x` lu avant le produit
  `r * cos` (l'image : après) ; rangement de `t.x` hors du créneau du `jsr`.
- 4 formes de l'argument (`(long)(…) + 0x8000` dans l'appel, `0x8000 + …`, `a = … + 0x8000`, `a += 0x8000`) :
  87 ou 236. `permute.py` 10 min depuis « `cos` et `sin` en locales » (87) : 87.

### 8C206E48 `word_filter_apply` (114, inchangé)

- **Écart lu** : boucle du masque. L'image relit `banned_word_mask[i]` pour l'écriture dans `out` (adresse
  rechargée du pool) ; mwshc garde la valeur dans un registre. L'indice `i` est dans r0 pour les lectures du
  masque dans l'image.
- **Hypothèse** : un rangement qui tue la sous-expression commune. Par le tableau local `buf`, la valeur reste.
  Par un pointeur local `char *b = buf;` : `mask[i]` est relu comme dans l'image (P8.2800), mais `b` prend un
  registre préservé : 159. Variantes (`b` en tête, `b + pos`, quatre écritures de l'indice) : 159 à 172. Aide
  `put_mask` : 290 (valeur en pile). `if` imbriqués, ordres des indices : 114 à 149.
- `permute.py` 10 min `--types` depuis la forme du fichier : 101 avec un indice tronqué en `signed char`
  (écarté) ; 10 min depuis la forme `char *b` : 114 avec `short _t = pos` (troncature, écarté).
- **`#pragma auto_inline off`** retiré (voir Bilan).

### 8C1C47C4 `run_task__12TObjRaderCol` (114, inchangé)

- **Écart lu** : après `TObjPlayer_is_hidden`, l'image a `bt corps ; bra fin ; nop ; bra fin ; nop`. Le second
  `bra` est mort. Hypothèse : un saut vers un bloc qui n'est pas juste après le test, enfilé ensuite vers la fin,
  le bloc restant en place.
- **Essais** (14) : retour en `unsigned char` ou `char` (188 octets, taille juste par hasard, `extu.b` en plus :
  82, et le type contredit `signatures.csv`) ; `case 1: break;` avec ou sans `default` à trois places : 4
  (`cmp/eq #1` en plus, connu) ; `switch (… != 0)`, `switch (!…)`, `== 0` : 126 à 193 (valeur matérialisée) ;
  lecture et écriture mortes dans `default`, `break` double, `goto` : 114 ; `if/else` avec `break` : 118.
- `TObjPlayer_is_hidden` rend `flags & 0x2000000` (8C02B008) : pas de plage 0/1 qui expliquerait un `case 1`
  sans comparaison.
- `permute.py` 10 min `--types` : 73 avec `(char)delay` (troncature, écarté). 10 min depuis `case 1: break;`
  (4) : 4.

### 8C09C04C `chara_proportion_blend_vertices` (35, inchangé)

- **Écart lu** : `d` en r12, `s1` en r9 (l'image : l'inverse) ; dans le bloc `rem >= 1`, l'image lit `*s1` en
  premier.
- `x1` en locale avant `x2`, `x3` (lecture de `s1` en premier, comme l'image) : le bloc devient juste mais les
  quatre curseurs tournent d'un cran (51). Avec `s1`, `s2`, `s3` affectés avant `d` : 61 ; `d += 2` en dernier :
  50 ; `d` déclaré en premier : 51. `permute.py` 10 min (interrompu à 7) depuis la forme `x1` : 50.

### 8C1001B8 `slime_anim_set` (35, inchangé)

- Relu : registres de travail décalés (`a->obj` en r1 dans l'image, r3 ici ; pointeur de modèle en r11 contre
  r1). Rien de neuf à essayer après les 238 ordres et les recherches des phases 121 à 126. Non repris.

## Formes acceptées et leur sens

- **8C121E6C** : `s->tables[hi++] = x; done++; ang += step; s->tables[from++] = x;`. Quatre instructions
  indépendantes réordonnées. Même sens.
- **8C196CA4** : ordre des déclarations (`sz2` en portée de fonction) ; `a *= 369.0f` avant un appel qui ne lit
  pas `a` ; deux affectations indépendantes échangées ; `n = cm_center_class(o)` avant `a = a * a * a`. Même
  sens.
- **`gap_8C206CE0.cpp`** : zone `#pragma auto_inline off` retirée, fichier inchangé.
- Aucun pragma, aucun `volatile`, aucune structure locale, aucun `@flags`, aucun compilateur changé. Aucune
  déclaration morte, aucune copie temporaire gardée.

## Points à trancher (formes limites)

- **8C168D64** : `switch ((long)p) { case 0: r = 0; }` dans l'aide qui rend 0 : 332 → 328. Non gardé (aide
  déjà artificielle, signalée P9.946 ; celle-ci l'est plus). À prendre si l'on veut les 4 octets.
- **8C196CA4** : la forme brute de `permute.py` à 505 contenait une déclaration morte (`float y` en tête,
  masquée) ; elle n'est pas nécessaire une fois la réduction refaite. Signalé pour mémoire : une déclaration
  inutilisée change le code de mwshc (505 contre 508 dans une forme intermédiaire).

## Impasses nommées

- **Rangement indexé du second champ d'une paire** (8C196CA4 `s3.x`, 8C0DF510 `p[2].y`) : base (`add r15,r2`)
  ou indice (`@(r0,r15)`) selon que r0 est libre ; aucune écriture de source ne libère r0 ici.
- **Test mort d'une constante sans test de pointeur** (8C168D64).
- **`bra` mort après un `switch`** (8C1C47C4).
- **Registres préservés permutés** : `n`/`hi` (8C121E6C), `d`/`s1` (8C09C04C), r0/r1 (8C168A54), travail
  (8C1001B8), indices (8C206E48).

## Dépassements de plafond

- **Variantes écrites** : sous 100 par fonction (8C168D64 : ~45 ; 8C196CA4 : ~45 ; les autres moins de 25).
- **`permute.py`** : 8C121E6C : trois recherches (7 + 10 + 10 min) = 27 min ; 8C196CA4 : 15 + 5 = 20 min ;
  8C206E48 : 20 min ; 8C1C47C4 : 20 min ; les autres 10 min ou moins. Aucun dépassement.
- **Balayages de script** : réductions gloutonnes (12, 24, 5 morceaux) et 9 places de `hi` : sous 300.

## Contrôles

- `tools/run_proofs.sh` sur `TObjCMSprCharSelBG.cpp`, `TFogCtrl.cpp`, `TPhotonLine.cpp`, `TWindowFukidasi.cpp`,
  `gap_8C206CE0.cpp`, `TObjRaderCol.cpp`, `TCMCharacter.cpp`, `slime_anim.cpp` : 0 échec.
- Aucun début de fonction nouveau, `symbols/` non touché.
