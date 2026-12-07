# 230 — `near` SHC à écart moyen, lot 4 : ASK, MD5, SSL3 (phase 126)

_Chantier de `specs/125-near-7/`, US1, lot 4. Sous-agent SHC ; l'agent principal intègre. 2026-12-07._

Cibles : dix `near` SHC de 11 à 93 octets (`t4.txt`), dans sept fichiers (`lot4.txt`). La colonne d'écart de
`t4.txt` lisait 86 pour `ssl3_send_change_cipher_spec` : c'est sa taille ; l'écart est de 11 octets (en-tête
remis à la règle).

## Bilan

| Mesure | Valeur |
|---|---:|
| `near` passées en `@addr` | **1** : 8C1F49BE `ask_reading_to_codes` (36 → MATCH, `ask_reading.c` 4/4) |
| `near` en baisse | 1 : 8C1F9E7E `ask_extend_phrases` 32 → 18 (toujours un artifice) |
| Preuves perdues | 0 (voir l'auto-contrôle) |
| Recherches `permute.py` (`--jobs 2`, `--no-scope`, deux au plus) | 6 (117 min) : `ssl_md5_transform` 30 min (graine 12641) ; `ask_dic_parse_words` 13 + 3 + 14 min (graines 12642 à 12644, trois formes de départ) ; `ask_sysdic_lookup` 15 min (12645, depuis la fin réordonnée) ; `ask_extend_phrases` 15 min (12646, depuis la forme à 18) |
| Variantes écrites à la main | ~200 (détail par fonction) ; balayages de script : 1 033 (au plus 433 par fonction, plafond dépassé pour `ask_dic_parse_words`) |
| Essais minimaux hors fichier (brouillon `t/`) | 7 fichiers, ~30 fonctions (adressage d'octets, pool, copies de paramètres) |
| Patterns versés | P9.1360 (essai), P9.1361 et P9.1362 (prouvés) |
| Début de fonction nouveau | aucun (8C1F49BE est dans `functions.csv`) |

## Méthode

- Mesure : `dd.py` de la phase 125 (brouillon, chemin du worktree corrigé) pour l'écart aligné instruction par
  instruction, et `mw_compare.py` sur une copie où la `near` devient `@addr` (mesure officielle, pool compris).
- Pour chaque fonction : lecture de l'écart, hypothèse nommée, essai ciblé. Quand SHC canonise (ordres de
  termes, formes de macro), essais minimaux dans un fichier jetable compilé par `tools/shc.sh` avec les
  options du fichier, pour isoler la règle.

## Gain

### 8C1F49BE `ask_reading_to_codes` (36 → MATCH)

- Écart lu : deux causes. (1) Prologue : l'image range `out` en pile puis relit `d` depuis la case
  (`mov.l r6,@(8,r15) ; … ; mov.l @(8,r15),r14`) ; la forme gardée copie r6 (`mov r6,r14`). (2) Pool : l'image
  range `ask_rcode_end`, `ask_char_to_codes`, puis `ask_reading_buffer` ; la forme gardée met
  `ask_reading_buffer` en premier (ordre du texte). L'ancienne note supposait déjà « la borne est un invariant
  créé après ceux de la boucle intérieure ».
- Hypothèse 1 (copie après une instruction qui reprend r6) : `at = 0; d = out;` au lieu de `d = out; at = 0;`.
  `at` prend r6 ; SHC relit alors `out` dans sa case. Confirmé par un essai minimal (P9.1361). Seule : 38 octets
  (le prologue est juste, le pool non ; l'ancienne note donnait déjà 38 pour cet ordre).
- Hypothèse 2 (ordre du pool) : essai minimal à trois symboles (tableau parcouru, borne globale de la boucle
  intérieure, fonction appelée). Six formes de boucle : seule la borne dans une locale posée dans le `for`
  (`e = &A[n + s]`) range le tableau en dernier (P9.1362). Dans le fichier : `register e` ou `e = p + count`
  changent le code (229 à 297) ; `e` simple : **MATCH**, avec `count + start` comme avec `start + count`.
- Forme gagnante : `ASK_RCHAR *e;`, `at = 0; d = out;`,
  `for (p = &ask_reading_buffer[start], e = &ask_reading_buffer[count + start]; p < e; p++)`. Même sens :
  `start` et `count` ne changent pas dans la boucle. Sans la copie `d = out` déplacée : 15 octets.
- Essais avant le gain (38 écrits, 128 par script) : `count += start` (en tête, dans le `for`), boucle par
  indice (`i` de `start` à `start + count`, avec ou sans `p` à côté : 243 à 254), casts de `d`, `&out`
  (P9.346 : 239), opérandes de la borne, `while`, 64 jeux de `register` sur deux bases (sans effet).

## Impasses

Écart mesuré au début de la phase. « Var. » : variantes écrites à la main ; « Script » : balayages ;
« Perm. » : minutes de `permute.py`. Cause : structure, registres, pile, ordre, autre.

| Adresse | Nom | Avant → après | Var. | Script | Perm. | Cause de l'impasse |
|---|---|---|---:|---:|---|---|
| 8C1F7ECC | `ask_dic_parse_words` | 32 → 32 | 55 | 433 | 30 (12642 à 12644) | structure lue (P9.1360), forme juste à 37 ; restent trois registres sauvés en rotation |
| 8C1F9E7E | `ask_extend_phrases` | 32 → **18** | 12 | 114 | 15 (12646) | adressage : l'image lit `conj` par `mov #3,r3 ; add r12,r3 ; mov.b @r3,r5` |
| 8C1F7D88 | `ask_sysdic_lookup` | 33 → 33 | 22 | 16 | 15 (12645) | pile : deux paires de cases échangées ; registres r9/r10/r11 |
| 8C1F49BE | `ask_reading_to_codes` | 36 → **MATCH** | 38 | 128 | 0 | levée (P9.1361, P9.1362) |
| 8C1F560C | `ask_can_connect` | 68 → 68 | 0 | 0 | 0 | lecture seule (hin brut en r14, conj en octet à `@r15`) |
| 8C1F91A8 | `comkan_henkan` | 68 → 68 | 3 | 0 | 0 | pile : cadre de 120 dans l'image, `cnt` en mot à `@r15`, `strcpy` dans r8 |
| 8C236882 | `ssl3_send_change_cipher_spec` | 11 → 11 | 15 | 140 | 0 | registres : `p` dans r5 (argument repris ensuite), ordre `add #3` / `mov #0` |
| 8C1F8D4C | `ask_number_format` | 88 → 88 | 4 | 0 | 0 | pile et registres (cases de `t`, `&tables[t]`) |
| 8C1F46FC | `ask_reading_to_form` | 92 → 92 | 0 | 0 | 0 | lecture seule après le gain voisin : inchangée |
| 8C23356A | `ssl_md5_transform` | 93 → 93 | 26 | 108 | 30 (12641) | ordre : pas 1 et 4 de la première boucle, cases de `aa` et `cc` |

### Détail des hypothèses

- **`ask_dic_parse_words`** (32). Écart lu : la forme gardée a un cadre de 12 octets (`add #-12,r15`), l'image
  8. L'image n'a que deux cases : `n` en `@r15` (rangé au prologue, relu pour `list += n`, incrémenté et rendu
  depuis la case) et `maxp` en `@(4,r15)`. Il n'y a donc pas de compteur `k` : le paramètre `n` compte. Elle
  étend aussi la taille d'entrée par `extu.w` (`(unsigned short)((b[1] << 8) + b[0])`, cast retiré en phase 119
  « même valeur »).
  Hypothèses et résultats : (a) `n` compteur, `&n; &maxp;` : 45 à 64, cases échangées (`n` en `@(4,r15)`) quel
  que soit l'ordre des `&`, des déclarations K&R (24) ou une définition ANSI ; (b) copie locale `k = n`
  avec `&k` ou en pile par pression : cases justes mais `list + k` calculé depuis r6 (45 à 62) ; 80 ordres
  des six instructions de tête : canonisés ; (c) **sans aucun `&`**, `n` compteur, `register` sur `p`, `end`,
  `l`, `b` : `n` et `maxp` restent dans leurs cases de paramètre (relecture comme l'image) ; avec
  `if (++n >= 32)` les cases sont échangées (64), avec `n++; if (n >= 32)` elles sont justes (50, P9.1360).
  Restent la rotation des registres sauvés (image : fin r8, liste r9, 11 r10, 32 r11, 0 r12, `l` r13 ; ici liste
  r8, 32 r9, 11 r10, 0 r11, `l` r12, fin r13) et l'ordre du prologue. 16 jeux de `register` et 24 ordres de
  déclarations sur (c) : seul « tout `register` » garde la taille. Indexation `list[n]` (réduction en
  pointeur ?) : 179 à 211. `permute.py` : depuis (a) 13 min, 45 ; depuis (b) 3 min, 45 ; depuis (c) 14 min, **37**
  (`l` sans `register`, `p` calculé avant `l = list`, retour par deux copies `_t997 = n; _t522 = _t997;` ;
  `return n` seul : 41). Restent trois registres en rotation (liste r8, `l` r9, fin r13 ; image r9, r13, r8).
  192 combinaisons (`register` × ordres des quatre instructions de tête) autour de cette forme : 37 au mieux.
  La forme gardée (32) reste, mais sa structure est fausse ; la forme à 37 est décrite dans le fichier pour un
  prochain passage.
- **`ask_extend_phrases`** (32 → 18). Écart lu : l'appel `ask_can_end_phrase(cls, conj)` ; l'image calcule
  chaque adresse à part dans r3 (`mov #3,r3 ; add r12,r3 ; mov.b @r3,r5`, puis `#2` pour `cls` dans r4),
  charge l'adresse de la fonction ensuite et laisse `nop` dans le créneau du `jsr`. Grille de 13 formes de
  `cls` sur 7 de `conj` (avec et sans l'octet du tampon lu en `char`, P9.600) : `(&w->conj)[-1]` pour `cls`
  donne `mov r12,r4 ; add #2,r4 ; mov.b @r4,r4` (adresse à part, lecture `@r4`) : 18 octets. `conj` par
  `(&w->len)[1] >> 8` : 16 (un mot lu à cheval sur deux champs : écarté). Essais minimaux : champs, tableau
  membre `c[2]`, sous-structure, casts entiers, `3 + p`, pointeur local `&w->cls`, `-speed`, sans `-size` :
  aucune forme ne donne `mov #k,rX ; add rB,rX`. Nouvelle forme gardée (même sens, toujours un artifice).
  `permute.py` 15 min depuis elle : rien sous 18.
- **`ask_sysdic_lookup`** (33). Écart lu : cases de pile échangées par paires (image : `ent` `@(4)`, `klen`
  `@(12)`, `found` `@(16)`, `best` `@(24)` ; ici l'inverse dans chaque paire) ; à la fin l'image écrit
  `d->len` puis `d->plen` (même ordre mémoire que la forme gardée si les cases étaient justes : 35 seul) ;
  `d` dans r9 (ici r10), `s` et `kl` tournent. Essais : ordre de fin, `klen` avant `flag`, `&klen` après
  `flag = 1`, `best = 0` dans le `for`, `d->entry` déplacé, `ent` avant `found`, `klen = pre - 1` à part (293),
  `best = 1 + r`, `r + 1 > best`, `&ent`, `&found`, sans `&klen` (234 à 309), sans `t` ; 16 combinaisons de
  quatre choix : 33 au mieux, cases inchangées. `permute.py` 15 min depuis la fin réordonnée (35) : retour à
  l'ordre gardé (33), rien de mieux.
- **`ssl3_send_change_cipher_spec`** (11). Écart lu : l'image met `p = buf + 3` dans r5 (registre de
  l'argument `buf`, repris par `mov r14,r5` avant l'appel) et écrit `buf[5]` par r14 ; la forme saine
  (`buf[5] = 1`) met `p` dans r4 (23). Essais : `*p++` en trois formes (taille 88 à 90), `p[2] = 1`,
  `buf[5] = p[1] = 1`, `p[1] = buf[5] = 1`, `p += 2`, `register p` (31), `char` sur `p` et `buf`, `&buf[3]`,
  ordre des déclarations, `p = buf; p[3]…` (61) ; 140 ordres valides des sept écritures : 20 au mieux.
- **`ssl_md5_transform`** (93). Écart lu : (1) pas 1 de la première boucle : l'image somme `T + x + F + a`
  (adresse de `x[j]` calculée tôt), la forme gardée `T + F + x + a` ; (2) pas 4 : l'image `F + T + x + b`
  avec `c & d` avant `~c & a` ; (3) cases de `aa` (`@(12)`) et `cc` (`@(8)`) échangées. Hypothèses : macro de
  tour mal formée (forme RSAREF `a += F + x + T; a = ROTL(a, s); a += b;` et cinq variantes, sur la première
  boucle ou partout : 93 à 1066) ; ordre des termes (24 ordres pour chacun des pas 1 à 4 : 93 ou 94, SHC
  canonise) ; forme de F (12 : canonisées) ; types (`i`, `j` en `int` ou non signés : taille fausse ; `x`,
  `T`, variables en `int`/`long` : 93 ; `T` signé : 227). `permute.py` 30 min : 72 avec `F(c, (short)d, a)`
  (troncature : sens changé) et `register unsigned long x[16]` ; sans le cast, 94. Le cast montre que l'ordre
  du pas 4 dépend du poids du premier opérande de `&` ; aucune forme saine trouvée.
- **`comkan_henkan`** (68). Écart lu : cadre de 120 octets dans l'image (116 ici) ; `cnt` en mot à `@r15`
  (`mov.l`), l'adresse de `strcpy` hissée dans r8, copies de `a` et `b` en pile (`@(4)`, `@(24)`). `cnt` en
  `int` ou `long` (P9.346) : `cnt` passe en r8 et le cadre fait 112 (345 octets). Sans suite.
- **`ask_number_format`** (88). Écart lu : cases de pile de `t`, de `&tables[t]` et des copies ; l'image
  calcule `t` (`kind - 1` ou 1) dans r2 puis le range. Ternaire, `k` sans `t`, `if/else` sur `k` : 156 à 313.
- **`ask_can_connect`**, **`ask_reading_to_form`** : écart relu, aucune hypothèse neuve hors de celles des
  fichiers ; `ask_reading_to_form` garde `kind` dans sa case de paramètre (P9.1360) et sa copie `k` en r2.

## Points à trancher

1. `ask_reading_to_codes` : la locale `e` et l'ordre `at = 0; d = out;` sont des formes ordinaires ; à
   accepter. Le fichier n'a plus qu'une `near` (`ask_reading_to_form`) : l'en-tête reste `@unit-partial`.
2. `ask_extend_phrases` : la nouvelle forme garde un artifice (`(&w->conj)[-1]` pour lire `cls`) ; elle
   remplace l'ancien (`(&w->cls)[0]`), même sens. À garder ou à remettre en forme saine (`w->cls`, 95).
3. `ask_dic_parse_words` : la forme gardée (32) a un cadre faux ; la forme à structure juste (37, trouvée par
   `permute.py` depuis celle à 50) est décrite dans le commentaire. Un prochain passage devrait partir d'elle (registres seulement).
4. P9.1360 contredit en partie P9.346 (« variables auto jamais en registre ») pour les paramètres : ils
   restent dans leur case de paramètre quand les sept registres sauvés sont pris, sans `&`. À relier.

## Écarts aux consignes

- **Plafond de balayage dépassé** : `ask_dic_parse_words` 433 balayages de script (plafond 300) ; le dernier
  (192) a suivi le résultat de `permute.py` à 37. Les autres fonctions restent sous 300 (total 1 033).
- Essais minimaux hors fichier (brouillon `t/`) : non comptés comme variantes ; ils ne touchent aucune preuve.
- `permute.py` : 30 minutes pour `ask_dic_parse_words` réparties sur trois formes de départ (deux recherches
  arrêtées par PID pour repartir d'une forme meilleure).
- Aucun pragma, aucun `volatile`, aucun `@flags` changé, aucune structure locale, aucune écriture morte.

## Auto-contrôle

- `tools/run_proofs.sh` sur les 7 fichiers du lot : 7/7 comme attendu, 64 fonctions identiques, 0 échec
  (`ask_reading.c` 4/4, `ask_phrases.c` 13/13, `ask_sysdic.c` 28/28 ; aucune `@addr` perdue).
- `tools/check_proofs_symbols.py -v` : 0 contradiction.
- Tirage de 20 étiquettes `@addr` au hasard (graine 2026) parmi les 64 des 7 fichiers, chacune lue dans la
  sortie de `mw_compare.py` : **20/20 MATCH**.
- Relecture du sens de la forme gagnante : `e` vaut `&ask_reading_buffer[count + start]`, la borne testée avant ;
  `start` et `count` ne sont pas écrits dans la boucle ; `at = 0` et `d = out` sont indépendants.
- Aucun processus laissé : les six recherches sont finies ou arrêtées par PID.
