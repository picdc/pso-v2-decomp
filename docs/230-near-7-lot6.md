# 230 — Phase 126, lot 6 : garde-fous de dépendance de `permute.py`, diff aligné de `mw_compare.py` (US3)

_Lot outilleur de la phase 126 (`specs/125-near-7/`, US3). Worktree `wt/p126-6`, branche `phase126-6`,
base `c9327e12`. Un sous-agent Opus. 2026-12-07._

## Bilan

| Point | Résultat |
|---|---|
| 1. `m_swap_lines` | refus des échanges dépendants (noms, mémoire nommée, pointeur, appel), des sauts, des étiquettes, des lignes qui continuent une instruction |
| 2. `m_inline_local` | une seule écriture, valeur sans effet de bord, rien entre la définition et l'usage qui écrive ce qu'elle lit (boucles comprises) ; conversion gardée en cast ; bogue de l'expression des candidats corrigé |
| 3. Autres mutations | 7 corrigées (`m_commute`, `m_mirror_cmp`, `m_compound`, `m_index_form`, `m_cast`, `m_hoist`, découpe C89 et déplacements de déclarations) ; 3 notées |
| 4. `mw_compare.py --diff` | une ligne par demi-mot, alignée par adresse ; sortie sans `--diff` identique |
| Tests | `test_p126.py` : 77 contrôles, 0 échec ; `test_diff.py` : 7, 0 échec ; test de la phase 125 : 20/21 (le 21ᵉ attend un échange dépendant, voir § 5) |
| Non-régression | `run_proofs.sh` : 1 397 fichiers, 0 échec, mêmes comptes que la base ; trois preuves de la phase 124 retrouvées (MATCH), 8C118EF0 plus vite (216 essais contre 709) |

Aucune preuve, aucun fichier de `symbols/`, aucun pattern de docs/45 touchés.

## 1. Lecture prudente d'une instruction

Nouvelles fonctions de `tools/permute.py` (bloc « dependence guards (phase 126) ») :

- `_effects(code, loc)` rend un `Eff` : noms lus (`r`) et écrits (`w`) ; objet nommé en mémoire lu ou
  écrit (`mr`, `mw` : globale, membre de `this` par son nom ou par `this->x`, champ d'un agrégat non
  local, locale dont l'adresse sort) ; accès par pointeur, index ou déréférence (`ir`, `iw`) ; appel
  (`call` : fonction, méthode, pointeur de fonction, `new`, `delete` ; un cast `(T)(e)` n'en est pas
  un). Les écritures : `=`, `op=`, `++`, `--`, déclarations. Un `volatile` ou un `asm` compte comme
  accès par pointeur lu et écrit. Un nom inconnu (ni local ni paramètre) compte comme mémoire.
- `_body_ctx(body)` : noms qui ne portent qu'une valeur. Locales (lignes de déclaration, `T a, b;`
  compris, portées de la phase 124) et paramètres simples (`param_names`, rempli par `main` ; `T &r`
  et tableaux exclus), moins les `static`, les tableaux et les noms dont l'adresse sort (`&x`, référence
  liée à `x` ; `&p->f` et `&p[i]` ne font pas sortir `p`).
- `_conflict(a, b)` : vrai si l'une écrit un nom que l'autre lit ou écrit ; si l'une appelle ou écrit
  par pointeur et que l'autre touche la mémoire ; si l'une écrit un objet nommé et que l'autre passe
  par un pointeur. Deux objets nommés différents sont distincts. Deux lectures ne s'opposent jamais.

C'est la règle de la mission (« refuse si l'une écrit ce que l'autre lit ou écrit, ou si l'une contient
un appel ou un accès indirect et l'autre un accès mémoire »), sauf un point : deux **lectures** par
pointeur s'échangent (aucune écriture, pas de `volatile` sur la ligne). Point à trancher 1.

## 2. `m_swap_lines`

Refus, en plus du garde-fou de la phase 125 (instruction contrôlée par un en-tête sans accolades) :

- deux instructions en conflit (`_conflict`) ;
- un saut ou une étiquette (`goto`, `continue`, `break`, `return`, `throw`, `lbl:`) ;
- une ligne qui ne commence pas une instruction (ligne précédente non finie par `;`, `{`, `}`, `:`) ;
- une ligne `else …`.

Cas réels : 8C168D64 (`info.type = 9;` passé après l'appel qui lit `&info`, phase 125) et 8C196CA4
(`pos2.x = e` avant l'appel qui lit `pos2`, phase 124) sont refusés : écriture d'un nom lu par l'autre.

## 3. `m_inline_local`

- **Bogue corrigé** : l'expression des candidats acceptait `id = p->x;` comme déclaration de `d` de
  type `i` (pas de séparateur exigé). `best = d;` devenait `best = p->x;` et la ligne `id = …`
  disparaissait. Vu sur TObjAction (relecture des refus, § 6).
- `_inline_ok` : la locale est déclarée une fois (pas d'homonyme) et jamais réécrite ni prise par
  adresse ; la valeur n'a ni écriture ni `++` ; zone surveillée : de la définition à l'usage, étendue à
  la fin du bloc le plus externe ouvert entre les deux (une boucle rejoue la zone) et au corps d'une
  boucle dont l'en-tête porte l'usage. Dans cette zone : aucune instruction en conflit avec la valeur.
  Ligne d'usage : les appels qui ne prennent pas la valeur en argument sont refusés ; une écriture
  n'est admise que pour `lv = … x …;`.
- Valeur avec appel : seulement si l'usage est dans l'instruction suivante, hors boucle, pas à droite
  de `&&`, `||`, `?`, et si cette instruction ne touche la mémoire que par les appels qui prennent la
  valeur (`pl->tp - t->cost` pourrait lire `pl->tp` avant l'appel : refusé).
- **Conversion** : `short t = a + b; use(t);` ne devient plus `use((a + b))` (la troncature à `short`
  disparaissait) mais `use(((short)(a + b)))`. Pas de cast si la valeur est un nom du même type, ou un
  entier décimal pour `int`/`long`.

## 4. Autres mutations

Relecture de toutes les mutations. Celles qui pouvaient changer le sens :

| Mutation | Risque | Suite |
|---|---|---|
| `m_commute` | `x - a + b` → `x - b + a`, `a + b * c` → `b + a * c`, `-a + b` → `-b + a`, `(long)a + b` → `(long)b + a`, `a + p->f` → `p + a->f` (après retour arrière de l'expression), `T *p = …` → `p * T = …` | corrigé : `_binop_ok` exige que les deux opérandes ne se lient qu'à l'opérateur (précédence à gauche strictement plus faible, à droite plus faible ou égale, ni unaire ni cast ni `::`) |
| `m_mirror_cmp` | `x + a < b` → `x + b > a`, `a < b + c` → `b > a + c` | corrigé : même contrôle |
| `m_compound` | `x = x - a + b` → `x -= a + b` | corrigé : la valeur doit se lier plus fort que l'opérateur (`_min_prec`) |
| `m_index_form` | `a[i][j]` → `*(a + i)[j]` (compile, autre case) ; `*(p + e)[1]` → `p[e][1]` | corrigé : pas devant `[ . -> ++ -- (` |
| `m_cast` | ajout de `(char)`, `(short)` sur un `long` (troncature), `(unsigned long)` (signe), cast sur un flottant ; retrait de `(short)x` | corrigé : seulement un cast qui garde la valeur et le type après promotion, sur un opérande de type entier connu (`_cast_keeps`) ; idem pour un retrait |
| `m_hoist` | type deviné faux pour un nom à deux types (8C196CA4 `short _t230 = d.y`, un flottant) | corrigé : `AMBIG` (noms à deux types dans le fichier ou ses en-têtes) ; pas de copie, pas de cast |
| `_c89_split` (SHC) | `int a = f(); int b = a + 1;` → `int a; int b = a + 1; a = f();` | corrigé : refus si un initialiseur suivant du bloc est en conflit |
| `m_decl_order`, `m_decl_move` | `int a = 1; int b = a;` → `b` avant `a` (lit une globale `a`, ou ne compile pas) ; deux initialiseurs à appel réordonnés | corrigé : `_decl_move_ok` (pas de conflit avec les lignes franchies) |
| `m_local_type` | `long n` → `char n` tronque | **noté** : c'est le levier même de la recherche ; la plage des valeurs n'est pas connue du texte |
| `m_hoist_decl`, `m_decl_move` (C++) | un objet à constructeur déplacé avec sa déclaration ; `TFoo x = y;` → `TFoo x; x = y;` | **noté** (déjà dans docs/228) : aucun cas dans les `near` balayées |
| `m_truth`, `m_increment`, `m_split_decl` (mwshc), `m_register`, `m_sink_decl` | aucun trouvé | inchangées |

Effet sur le nombre de variantes produites (`fuzz.py` : 614 corps de 55 fichiers tirés avec la graine
2026, 40 `.cpp` et 15 `.c`, 20 graines par mutation et par corps ; aucune exception) :

| Mutation | Avant | Après |
|---|---:|---:|
| `m_swap_lines` | 8 400 | 4 120 (938 paires sur 3 869 gardées) |
| `m_inline_local` | 1 240 | 136 |
| `m_cast` | 4 489 | 1 130 |
| `m_commute` | 6 494 | 4 450 |
| `m_mirror_cmp` | 4 380 | 3 864 |
| `m_hoist` | 10 214 | 8 202 |
| `m_index_form` | 566 | 333 |
| `m_compound` | 884 | 854 |
| `m_decl_order` | 1 360 | 1 305 |
| `m_decl_move` | 2 060 | 2 020 |
| autres | inchangées | inchangées |

## 5. Tests

- `scratchpad/p126/scratch-6/test_p126.py WORKTREE` (charge `tools/permute.py`) : **77 contrôles,
  0 échec**. Échange : 20 refus (dont 8C168D64, appel/appel, appel/globale, `continue`, `goto`, ligne
  de suite, deux initialiseurs à appel, locale dont l'adresse sort, membre nommé contre pointeur) et
  7 acceptations (deux locales, appel et calcul local, deux lectures de membres, deux membres nommés,
  `this->a`/`this->b`). Inlining : 16 refus (écriture intermédiaire d'un membre, d'une variable, appel,
  écriture par pointeur, appel ou `++` dans la valeur, usage dans une boucle qui écrit, dans un en-tête
  `for`, appel avant l'usage, adresse prise, appel sous `&&`, appel après un autre argument, appel à côté
  d'une lecture mémoire, homonyme, ancien bogue `id = p->a;`) et 7 acceptations. Autres mutations :
  27 contrôles (refus et formes saines encore produites).
- `scratchpad/p126/scratch-6/test_diff.py WORKTREE` : 7 contrôles, 0 échec (une ligne par demi-mot,
  adresses en ordre, écart marqué, relocation marquée `r`, zéros sans décalage).
- Test de la phase 125 (`scratchpad/p125/scratch-4/test_guards.py`) : 20/21. Le contrôle « swap:
  other swaps still produced » échoue **voulu** : dans son corps, le seul échange possible est
  `info.amount = 5;` / `apply(e, &info);`, exactement le cas dépendant que la phase 126 refuse.

## 6. `mw_compare.py --diff`

- Cause du décalage : `objdump -D` résume une suite de zéros par `...`. Les mots masqués d'une
  relocation valent zéro du côté compilé : la colonne compilée perd des lignes, et les deux listes
  appariées par rang glissent.
- Correctif : `disasm_map` (objdump avec `-z`, dictionnaire adresse → instruction) et `aligned_diff`.
  Une ligne par demi-mot, clé = adresse : adresse, octets de l'image, octets compilés (ordre en
  mémoire ; `..` : masqué par une relocation), marque (`*` écart, `r` masqué), instruction de l'image
  | instruction compilée (`(relocation)` si masquée).
- Essai : 8C226054 (`TWindowMessageInfomation.cpp`, copie avec l'`@addr`) : même en-tête, même écart
  (43), même code de retour (1). Avant : la dernière ligne de l'image tombait seule (`*  | c0 41`),
  après le pool `.word 0x0000` de 8C2260BC. Après : 54 lignes de 8C226054 à 8C2260BE, les deux côtés
  à la même adresse.
- Sans `--diff` : sortie identique octet pour octet (`cmp`) et même code de retour sur ce fichier ;
  `run_proofs.sh` inchangé (§ 7). L'ancienne fonction `disasm` reste (inutilisée).

## 7. Non-régression et mesures

- `tools/run_proofs.sh` : base (avant tout changement) : 1 397 fichiers, 1 397 conformes, 0 échec,
  0 erreur ; 15 041 fonctions recompilées, 3 874 de bibliothèque, 30 contre-épreuves ; 82 604 relocations
  vérifiées sur 86 838 (1 min 51). Après : **identique** (2 min 42, machine chargée).
- Trois preuves de la phase 124 (docs/228-near-5-lot1.md, P8.2580), depuis leur forme d'avant
  (`git show 81bf7380:…`), `--jobs 2 --max-minutes 10`, graine 2026 :

| Adresse | Avant (base) | Après |
|---|---|---|
| 8C118EF0 `TAttackTrace_Polygon::run_task` | MATCH, 709 essais, 49 s | MATCH, 216 essais, 15 s |
| 8C119140 `TAttackTrace_Texture::run_task` | MATCH, 12 essais, 1 s | MATCH, 12 essais, 1 s |
| 8C1ED880 `sub6x49_handler` | MATCH, 24 essais, 5 s | MATCH, 24 essais, 5 s |

Formes trouvées : 8C119140 identique ; 8C118EF0 : `c0` déclaré en tête puis affecté (même sens) ;
8C1ED880 : `long n = cmd->count;` reste dans son bloc et le `(unsigned short)9` superflu de la base
n'apparaît plus. Chaque `match.cpp` est revérifié par `mw_compare.py` sur le fichier entier (fait par
l'outil). Le débit par essai est le même (la lecture des effets coûte quelques millisecondes par
mutation, face à ~0,1 s de compilation).

Essai réel en plus : 8C168D64 (`TPhotonLine.cpp`, 2 minutes, `--jobs 2`). Base : 332 → 330 en
1 253 essais, par l'échange `info.type = 9;` / `e->receive_attack(…, info)` (dépendant : écarté à la
main en phase 125) et une ligne `snd_play_se` coupée. Après : 332, 1 168 essais ; cet échange n'est
plus produit.

## 8. Mutations encore risquées

- `m_local_type` : peut tronquer ou changer le signe (levier voulu, à relire).
- C++ : constructeur déplacé avec sa déclaration (`m_hoist_decl`, `m_decl_move`, `m_decl_order`
  sur une ligne sans initialiseur) ; `TFoo x = y;` → `TFoo x; x = y;`.
- Lecture prudente, pas d'analyse d'alias : un nom inconnu compte comme mémoire, une macro en
  minuscules aussi. Un champ nommé d'un agrégat local non échappé est une écriture de toute la
  locale.
- Non vu par l'analyse : un appel caché dans une macro en majuscules (`FOO(x)` est vu comme appel,
  `FOO` seul comme constante), un `volatile` porté par le type d'une variable et non écrit sur la
  ligne (registres matériels : le texte `volatile` est sur la ligne dans les preuves vues).

## Points à trancher

1. **Deux lectures par pointeur** s'échangent (`x = p->a; y = q->b;`), contre la lettre de la mission
   (« accès indirect » contre « accès mémoire »). Aucune écriture : même sens, sauf `volatile` caché
   dans un type. Le refus coûterait ~20 % des échanges restants. À confirmer.
2. **Cast ajouté par `m_inline_local`** (`((short)(a + b))`) : garde le sens mais n'est pas toujours
   la forme du jeu ; le relecteur peut l'ôter quand le type est le même.
3. **`m_cast` restreint** aux casts sans effet sur la valeur (production / 4) : un cast qui tronque
   à dessein (`(short)` sur une valeur connue petite) n'est plus essayé ; à écrire à la main.
4. Test de la phase 125, contrôle 8b : à mettre à jour (son corps n'offre qu'un échange dépendant).

## Auto-contrôle

Tirage au hasard (graine 2026) sur les 55 fichiers du § 4 : 20 échanges acceptés (sur 1 010) et les
8 inlinings distincts produits (30 graines par corps), relus contre le code.

- Échanges : 20/20 sains (déclarations entre elles, membres nommés distincts `s_1CC`/`s_1CA`,
  `lappy_flags |= 2`/`run_frames = 0`, locales de calcul, `blocked[j] = 1`/`nblocked++` avec
  `nblocked` locale, lectures seules).
- Inlinings : 8/8 sains (`&v`, `&tg->action` : adresses sans lecture ; `entry_param6`, `cur->m_name`,
  `owner->f_0310` lus dans l'instruction suivante ; `cmd`, paramètre jamais écrit, lu quatre lignes plus
  bas dans une boucle ; `char *r = d; return r;`). Une première version en laissait passer un faux
  (`t->cost` à côté de `pl->tp`, TLockOnCursor) : règle de l'appel corrigée (§ 3), test ajouté.
- Résultat : 28/28.

## Fichiers modifiés

- `tools/permute.py` : bloc « dependence guards (phase 126) » (`Eff`, `_effects`, `_body_ctx`,
  `_conflict`, `_swappable`, `_decl_names`, `_lvalue_before`, `_calls`…), `m_swap_lines`,
  `_region_end`, `_inline_ok`, `m_inline_local`, `PREC`, `_binop_ok`, `_min_prec`, `m_commute`,
  `m_mirror_cmp`, `RANGE`, `_cast_keeps`, `_operand_type`, `m_cast`, `m_compound`, `m_index_form`,
  `_c89_split`, `_decl_move_ok`, `m_decl_order`, `m_decl_move`, `m_hoist`, `field_types` (`AMBIG`),
  `param_names`, `main` (`PARAMS`, `AMBIG`, `TYPE_WORDS`), docstring et épilogue de `--help`.
- `tools/mw_compare.py` : `disasm_map`, `aligned_diff`, branche `--diff` de `main`, aide.
- `docs/223-shc-8-tools.md` : § « Garde-fous de dépendance et diff aligné (phase 126) ».
- `docs/230-near-7-lot6.md` : ce document.
