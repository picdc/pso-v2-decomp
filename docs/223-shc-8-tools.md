# 223 — `permute.py` pour SHC (phase 119, US1)

_Chantier de `specs/118-shc-8/`, US1. Un sous-agent outilleur ; l'agent principal intègre.
2026-12-06._

## Bilan

- `tools/permute.py` accepte les `.c` SHC. Un fichier avec `// @compiler shc-VERSION`, ou tout
  fichier de `tests/mwshc/shc/` (5.1r13 alors), est compilé par SHC. Le compilateur passe par
  `tools/mw_compare.py`, donc par `tools/shc.sh` avec les `// @flags` du fichier. Le score reste le
  nombre d'octets différents (MATCH = 0). Les variantes sont des `.c` ; sorties `best.c`, `log.csv`,
  `match.c`.
- **MATCH revérifié** : le corps trouvé est remis dans le fichier d'origine entier, toutes ses
  `@addr` gardées (relocations vers les autres fonctions contrôlées). `mw_compare.py` doit dire MATCH
  pour la cible, et aucune fonction qui correspondait ne doit tomber. Sinon : `false-match.c`, code 1.
  Une taille différente de l'écart à la fonction suivante de `symbols/functions.csv` est signalée.
  Vaut aussi pour mwshc (`match.cpp`).
- **Pragmas** : l'enveloppe `#pragma opt_* off ... reset` (et `peephole`, `scheduling`) n'est plus
  tirée par défaut, pour les deux compilateurs. Option `--opt-pragmas`, mwshc seulement, désactivée
  par défaut : une telle correspondance est interdite dans une preuve (P8.326), elle indique
  seulement la forme à écrire. Avec SHC, l'option est refusée (code 2).
- **`volatile`** : aucune mutation ne l'introduit (contrôle à chaque pas ; types `volatile` exclus des
  temporaires). Essai : 40 280 variantes tirées sur toutes les `@addr` et `near` SHC, 0 `volatile`
  ajouté.
- **Mutations SHC en plus** : ordre des déclarations de locales (déplacer une ligne, éclater ou
  fusionner `T a, b;`, P9.641), `register` ajouté ou retiré sur une locale scalaire (P9.640),
  `p[e]` ↔ `*(p + e)`, `x = x OP e` ↔ `x OP= e`. En C89, les déclarations restent en tête du corps :
  une temporaire est déclarée à la fin du bloc de déclarations, l'affectation reste en place ;
  `T x = e;` éclaté met `x = e;` après le bloc. La recherche SHC repart de la forme de départ une
  fois sur dix (sinon la file des meilleurs l'oublie vite).
- **Pas de mutation automatique** pour l'aide en ligne qui rend une constante (P9.946) : admise avec
  commentaire, à écrire à la main.
- **Corrections communes** (les deux compilateurs ; seules des variantes fausses disparaissent) :
  `--def` saute les prototypes (`int f(...);`) et accepte les définitions K&R ; plus de
  commutation dans une déclaration (`char *d;` devenait `d * char;`) ; plus de miroir après `--i` ;
  plus de cast entier sur un pointeur ; un tableau est mis en temporaire comme pointeur ; jamais de
  temporaire pour `&x` (une copie change le sens). Arrêt quand plus aucune variante nouvelle ne sort
  (petit corps : 2 000 tours vides).
- **Trouvaille** : 8C1F7C22 `ask_dic_lookup` (`near` de 21 octets, `ask_sysdic.c`) passe en MATCH
  en 903 essais (27 s), 25/25 fonctions du fichier. Forme : `_t187 = s.len;` puis
  `if ((l = _t187) > u.len)`, avec `short _t187;` en dernière déclaration. Non intégrée (hors du
  chantier US1) : à reprendre en US2, temporaire à renommer. Le même `near` figure dans
  `ask_phrases.c`.

## Usage pour un `.c` SHC

```sh
python3 tools/permute.py tests/mwshc/shc/dricas_rc4.c 8C233ED0 \
    --sym rc4_crypt --def "void rc4_crypt(" \
    --jobs 4 --iters 1000000 --max-minutes 10 --out build/permute/8C233ED0
```

- `--sym` : sous-chaîne du symbole, comme dans une `@addr` (nom C pour SHC).
- `--def` : texte littéral de la ligne de définition. K&R : `--def "int caseD_19(p)"`.
- La fonction cible garde sa ligne `// near` ; l'outil met lui-même l'`@addr`.
- Mettre `--iters` haut : la limite par défaut (3 000) s'atteint en ~80 s avec SHC.
- Code de sortie : 0 MATCH confirmé, 1 sinon (ou MATCH refusé), 2 erreur de mise en place.
- Plafond de la phase 119 (US2) : 10 minutes par fonction.

## Portées des locales (phase 124)

Ajout de la phase 124 (docs/228-near-5-lot1.md, P8.2580). Actif par défaut, mwshc et SHC ;
`--no-scope` rend la recherche de la phase 123.

- `m_hoist_decl` : une locale de bloc (bloc interne, `for (T i = …)`, déclaration au milieu du corps)
  remonte au bloc de tête. L'initialiseur reste en place comme affectation. Une fois sur deux, les
  homonymes des autres blocs suivent (une seule locale partagée).
- `m_sink_decl` : l'inverse. Une déclaration de tête sans initialiseur descend dans le seul bloc qui
  l'utilise.
- `m_decl_move` (mwshc) : déplace une déclaration de tête sans initialiseur. SHC garde `m_decl_order`.
- Départ : chaque nom remonté avec ses homonymes, chaque paire de noms, tous les noms (80 au plus),
  essayés avant les pas au hasard.
- Garde-fous : portées calculées (commentaires masqués). Refus si le nom sert hors du bloc (paramètre,
  membre, globale), si un homonyme englobe le bloc, pour un `static`, un `const`, un tableau ou un
  agrégat initialisé. Fusion de deux homonymes : seulement si chaque bloc écrit la variable avant de la
  lire. SHC (C89) : l'affectation passe après les autres déclarations du bloc.

## Garde-fous de sens et mesure unique (phase 125)

Ajout de la phase 125 (docs/229-near-6-lot4.md). Toujours actifs, mwshc et SHC. Ils refusent avant
la compilation les formes écartées à la main aux phases 122 à 124.

- `if`/`else`/boucle sans accolades : `m_swap_lines` n'échange plus l'instruction contrôlée
  (8C168D64 : le `continue` devenait inconditionnel) ; `m_hoist` n'insère plus de temporaire à cet
  endroit.
- Temporaires `_tN` (contrôle `_temps_ok`, sur chaque variante) : une seule écriture, `_tN = e` en
  tête d'instruction, avant toute lecture ; lectures dans le même bloc et le même `case` ; jamais
  incrémentée, réaffectée ni prise par adresse (8C168D64 `_t662++`, 8C121E6C `hi--`, 8C0AF604 `_t45`
  lue dans un autre `case`, 8C0D1594 copie non initialisée).
- `m_hoist` : pas de copie d'un opérande écrit, ni depuis un en-tête de boucle, ni depuis la partie
  contrôlée d'un `if (c) instr;` sur une ligne, ni à droite de `&&`, `||`, `?`. La réutilisation de la
  copie s'arrête à la fin du bloc, à un `case`, avant une écriture de l'expression (ou d'un nom
  qu'elle lit) et, pour un membre, une globale ou un paramètre, avant un appel.
- `m_increment` : `i++` ↔ `++i` ↔ `i += 1` seulement si la valeur est inutilisée (instruction seule,
  pas d'un `for`).
- Non couverts : échange de deux instructions dépendantes, cast qui tronque, comparaison inversée.
  Relire chaque résultat.
- Mesure : les autres `@addr` du fichier restent. Les relocations vers les fonctions du fichier sont
  vérifiées comme dans `mw_compare.py` : même écart (8C226054 : 43). `--raw` rend la mesure d'avant
  (autres étiquettes retirées, ces relocations masquées : 39). Si le fichier complet ne se compare
  pas, l'outil retombe sur `--raw` et le dit.
- Test : `scratchpad/p125/scratch-4/test_guards.py` (21 cas, 0 échec ; 12 échecs avec le
  `permute.py` d'avant).

## Essais

| Essai | Fichier, fonction | Départ | Résultat |
|---|---|---:|---|
| (a) ordre de deux instructions (`ctx->x = 0;` / `ctx->y = 0;`) | copie de `dricas_rc4.c`, 8C233E58 `rc4_set_key` | 4 | MATCH en 15 essais (< 1 s), 2/2 |
| (a) type d'une locale (`unsigned char c` → `short c`) | copie de `dricas_des.c`, 8C2332EC `des_cbc_decrypt` | 52 | MATCH en 96 essais (2 s), 15/15 (`signed char c`) |
| (a) même cas, avant la reprise depuis le départ | idem, `--jobs 4` | 52 | 24 octets après 3 000 essais : bloqué |
| mwshc inchangé : type d'une locale (`long n` → `short n`) | copie de `TItemLoad.cpp`, 8C194004 | 8 | MATCH en 161 essais (4 s), `match.cpp` |
| (b) `near` réelle, 2 min | `ask_cmd.c`, 8C1F5FE4 `caseD_19` | 4 | 4 (3 754 essais) |
| (b) idem | `dricas_ssl3_rec.c`, 8C236EFA `ssl3_mac_md5` | 1 | 1 (3 756 essais) |
| (b) idem | `dricas_ssl3_rec.c`, 8C236CE2 `ssl_rc4_encrypt` | 2 | 2 (3 513 essais) |
| (b) idem | `dricas_ssl3_rec.c`, 8C237098 `ssl3_mac_sha` | 37 | 1 (4 654 essais ; temporaire `_t177 = pad1`) |
| (b) idem | `ask_sysdic.c`, 8C1F7C22 `ask_dic_lookup` | 21 | **MATCH** en 903 essais (27 s), 25/25 |
| (c) score truqué (toute variante déclarée MATCH) | `dricas_rc4.c`, 8C233ED0 | 34 | refusé : `mw_compare.py` donne 39 octets, `false-match.c`, code 1 |
| (c) contre-épreuve `@expect-fail` | copie de `xfail_shc_and.c`, 8C23C7A0 | 16 | 16, mutations épuisées en 1 s ; aucun MATCH |

Le score truqué de (c) passe par `scratch-0/c/fake_match.py` (brouillon, non versionné) : il remplace
`permute.score` et lance `main()` en mode `fork`. Tous les `match.c` produits ont été repassés à part
dans `mw_compare.py` : MATCH.

Les quatre `near` sans gain confirment les impasses notées (registres, P9.346).

## Durée par variante SHC

- Une compilation et comparaison SHC : 0,06 à 0,08 s par processus (fichiers de 3 à 25 fonctions).
- `--jobs 4` : 30 à 37 variantes par seconde (2 min : 3 500 à 4 700 essais). Trois recherches de
  `--jobs 4` en même temps sur 16 cœurs gardent ce débit.
- Variantes qui ne compilent pas : 2 sur 144 à 0 sur 132 sur trois fonctions (avant corrections :
  jusqu'à 11 sur 11 pour le miroir).

## Limites

- Recherche locale : un écart qui exige deux changements liés peut rester hors d'atteinte ; changer
  `--seed` ou `--jobs` modifie la trajectoire (essai (a) bloqué puis trouvé).
- Seul le bloc de déclarations de tête du corps est connu en C89 : une déclaration dans un bloc
  intérieur n'est ni déplacée ni prise pour un point d'insertion.
- Les mutations sont textuelles : la sémantique n'est pas garantie (miroir dans `a - b < c`,
  temporaire d'un type deviné). Le MATCH revérifié l'est sur les octets, pas sur le sens : relire la
  variante avant de l'intégrer, renommer les temporaires `_tNNN`.
- Les paramètres, les `@flags` (`-size`, `-macsave`) et l'ordre des fonctions du fichier ne sont pas
  mutés. Le balayage des options reste manuel (P9.540).
- Une `near` qui dépend d'une voisine (pool commun, taille) n'est revérifiée qu'avec l'état présent
  des voisines.
- Le comportement mwshc est inchangé hors pragmas et corrections ci-dessus ; la graine ne redonne pas
  les mêmes variantes qu'avant (le tirage des pragmas a disparu).

## Auto-contrôle

20 fonctions `@addr` SHC tirées au hasard (graine 2026, sur 1 078, contre-épreuves exclues), passées
une à une dans `permute.py` : 20/20 reconnues « la forme de départ correspond déjà » (copie, retrait
des autres étiquettes, `--def` et compilation SHC justes).

## Garde-fous de dépendance et diff aligné (phase 126)

Ajout de la phase 126 (docs/230-near-7-lot6.md). Toujours actifs, mwshc et SHC.

- Chaque instruction est lue de façon prudente : noms lus et écrits, objet nommé en mémoire (globale,
  membre, locale dont l'adresse sort), accès par pointeur, appel. Un nom inconnu compte comme mémoire.
- `m_swap_lines` : refus si l'une écrit ce que l'autre lit ou écrit ; si l'une appelle ou écrit par
  pointeur et que l'autre touche la mémoire ; si l'une écrit un objet nommé et que l'autre passe par un
  pointeur. Ni saut, ni étiquette, ni ligne qui continue une instruction.
- `m_inline_local` : locale déclarée et écrite une fois, sans `&x` ; valeur sans effet de bord (un appel
  ne descend que dans l'instruction suivante) ; entre la définition et l'usage (boucles comprises),
  aucune écriture de ce qu'elle lit, ni appel ou écriture par pointeur si elle lit la mémoire. La
  conversion au type de la locale reste en cast. L'ancienne expression prenait `id = p->x;` pour une
  déclaration de `d`.
- `m_commute`, `m_mirror_cmp` : plus de regroupement (`x - a + b`, `a + b * c`, `-a + b`,
  `(long)a + b`). `m_compound` : `x = x - a + b` ne devient plus `x -= a + b`. `m_index_form` : plus
  de `a[i][j]` → `*(a + i)[j]`.
- `m_cast` : seulement un cast qui garde la valeur et le type après promotion, sur un opérande de type
  entier connu. `m_hoist` : pas de copie d'un nom à deux types dans le fichier (8C196CA4 `short _t230 =
  d.y`). Découpe C89 et déplacement de déclarations : pas d'initialiseur réordonné avec un autre dont il
  dépend.
- Non couverts : `m_local_type` (peut tronquer), constructeur C++ déplacé avec sa déclaration.
- `mw_compare.py --diff` : une ligne par demi-mot, alignée par adresse : adresse, octets de l'image,
  octets compilés (`..` : relocation), marque (`*` écart, `r` masqué), instructions des deux côtés. Un
  pool masqué ne décale plus la colonne de l'image. Sans `--diff`, sortie et code de retour inchangés.
- Tests : `scratchpad/p126/scratch-6/test_p126.py` (77 contrôles) et `test_diff.py` (7).

## Types hors du corps (phase 127)

Ajout de la phase 127 (docs/231-near-8-lot6.md). Option `--types`, désactivée par défaut (elle dilue la
recherche du corps : 8C118EF0 en 87 s au lieu de 15 s).

- Variables de recherche : type de retour et types entiers des paramètres des aides en ligne, méthodes et
  constructeurs `inline` du fichier appelés par la cible (directement ou par une autre aide), et des
  prototypes de ses appelés. Les déclarations d'une même fonction (prototype, déclaration dans la classe,
  définition en ligne) changent ensemble. Un pas sur dix ; chaque type admis est d'abord essayé seul.
- Valeur gardée : l'expression rendue (ou chaque argument, aux appels de la cible et des aides) a une plage
  connue (littéral, cast, `& MASQUE`, comparaison ou `!` : 0 ou 1, nom, `*p`, `*p++`, `p[i]`, `p->f`) contenue dans l'ancien et le nouveau
  type. Prototype : retour élargi seulement. Pas de changement de signe après promotion là où la valeur
  touche `< > <= >= / %`.
- Refus : fonction avec une `@addr` dans le fichier, définition non `inline`, surcharges de même longueur,
  la cible elle-même ; en C++, paramètres d'un prototype dont une entrée `@sym` donne le nom décoré entier.
- Mesure : une variante à types changés qui fait tomber une autre fonction du fichier est refusée à chaque
  essai (avant : seulement au contrôle final). Après un MATCH, les types inutiles sont retirés.
- Ordre des déclarations de tête : déjà muté (`m_decl_move`, `m_decl_order`), pas doublé.
- Essais : 8C1188F0 (forme d'avant, `pvm_read8` en `unsigned char`) : MATCH en 16 essais (1 s), `pvm_read8`
  en `unsigned long` ; sans `--types` : 12 après 3 minutes. Tests : `scratchpad/p127/scratch-6/test_types.py`
  (33 contrôles) et `test_guard.py` (3). Essai court sur trois `near` du jeu (8C120550, 8C173400,
  8C105264) : aucun gain.
