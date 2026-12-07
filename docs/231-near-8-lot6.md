# 231 — Phase 127, lot 6 : types hors du corps dans `permute.py` (US4)

_Lot outilleur de la phase 127 (`specs/126-near-8/`, US4). Worktree `wt/p127-6`, branche `phase127-6`,
base `bde39a03`. Un sous-agent Opus. 2026-12-07._

## Bilan

| Point | Résultat |
|---|---|
| Option `--types` | types de retour et paramètres entiers des aides, méthodes et constructeurs `inline` appelés par la cible, et des prototypes de ses appelés ; désactivée par défaut |
| Règle de valeur | plage connue contenue dans l'ancien et le nouveau type ; prototype : retour élargi seulement ; pas de changement de signe promu près de `< > <= >= / %` |
| Refus | `@addr` du fichier, définition non `inline`, surcharges de même longueur, cible elle-même, paramètres C++ dont `@sym` donne le nom décoré entier |
| Garde des voisines | une variante à types changés qui fait tomber une autre fonction du fichier est refusée à chaque essai |
| 8C1188F0 depuis la forme d'avant | **MATCH en 16 essais (1 s)** avec `--types` (`pvm_read8` en `unsigned long`) ; sans : 12 après 3 minutes (2 364 essais) |
| 8C04B924 depuis la forme d'avant | MATCH en 259 essais (15 s), avec ou sans `--types` (0 emplacement : gain par le corps) |
| Tests | `test_types.py` : 33 contrôles, 0 échec ; `test_guard.py` : 3/3 ; tests des phases 125 et 126 : inchangés |
| Non-régression | `run_proofs.sh` : 1 405 fichiers, 0 échec, 0 erreur ; trois preuves de P8.2580 retrouvées, mêmes essais sans `--types` |
| Essais courts | 8C120550 : 10 ; 8C173400 : 15 ; 8C105264 : 19. Aucun gain |

Aucune preuve, aucun fichier de `symbols/`, aucun pattern de docs/45 touchés. Fichiers modifiés :
`tools/permute.py`, `docs/223-shc-8-tools.md`, ce document.

## 1. Changements de `tools/permute.py`

Bloc « types outside the body (phase 127) », avant `BODY_MUTATIONS`.

- **Variante** : `(pragmas, corps, types)`. `types` est un ensemble de paires (emplacement, type). `render`
  applique les types à la tête et à la queue du fichier (`apply_edits`) ; le corps est muté comme avant.
- **Emplacements** (`find_slots`) : appelés de la cible, puis appelés des aides en ligne qu'elle appelle
  (fermeture : `pvm_read16` mène à `pvm_read8`). Pour chaque nom, toutes les déclarations du fichier
  (prototype, déclaration dans la classe, définition) sont regroupées par nombre de paramètres. Un groupe
  change d'un bloc : `TQuestData(…, long size, …)` change dans la classe et dans `inline TQuestData::TQuestData`.
  Constructeurs `inline` : paramètres seulement.
- **Plage d'une expression** (`_expr_range`) : littéral, cast, `e & MASQUE`, comparaison, `&&`, `||` ou `!`
  (0 ou 1), nom, `*p`, `*p++`, `p[i]`, `p->f`, `s.f` de type entier connu. Les globales `extern` et `static`
  sont lues à part (`GLOBAL_TYPES` : `field_types` les saute). Une expression inconnue bloque l'emplacement.
- **Retour d'une aide** : toutes les expressions de `return` dans l'ancien et le nouveau type. Si l'ancien
  type tronque déjà, aucun changement (le changement ôterait la troncature).
- **Retour d'un prototype** : élargissement seulement (la plage de l'ancien type dans le nouveau).
- **Paramètre** : chaque argument, aux appels de la cible et des aides de la fermeture, dans l'ancien et le
  nouveau type.
- **Promotion** : si `int` devient non signé après promotion (ou l'inverse), refus quand un appel (ou le
  paramètre, dans le corps de l'aide) est opérande de `< > <= >= / %`.
- **Refus** : nom avec une `@addr` du fichier ; définition non `inline` (code réel) ; deux listes de
  paramètres de même longueur (surcharges) ; la cible ; en C++, paramètres d'un prototype dont une entrée
  `@sym` (fichier et en-têtes) commence par `nom__` (nom décoré entier, la relocation serait masquée sans
  bruit). Un `@sym` court (`get_player_by_id`, `Classe::méthode`) se résout par préfixe : les paramètres
  restent mutables.
- **Recherche** : un pas sur dix change un emplacement (autre type admis, ou retour à l'origine). Chaque type
  admis est d'abord essayé seul (120 au plus), avant les départs de portée.
- **Garde des voisines** : avec des types changés, `score` lit toute la sortie de `mw_compare.py` ; si une
  fonction qui correspondait au départ tombe, la variante est refusée. Avant, seule la cible était lue
  pendant la recherche ; les voisines n'étaient contrôlées qu'au MATCH final (qui reste).
- **Réduction** : après un MATCH, chaque type changé est retiré s'il n'est pas nécessaire. Sur les trois
  preuves de P8.2580, `fade_alpha` en `int` (inutile) était resté avant cette réduction.
- **`full_source`** : retrouve les emplacements dans le fichier d'origine par leur clé (nom, rôle, nombre de
  paramètres) ; le `match.cpp` porte donc les types.
- **Sorties** : liste des emplacements et des types admis (avec la raison d'un refus), « type changé » au
  MATCH, « type de la meilleure forme » sinon.

**Ordre des déclarations de tête** : déjà muté (`m_decl_move` en mwshc, `m_decl_order` en SHC, mutations de
portée). Pas doublé.

**Mesure unique et autres `@addr`** : confirmé. `prepare` garde les autres étiquettes ; les relocations de la
cible vers elles sont vérifiées (phase 125). La garde des voisines s'y ajoute pour les variantes à types.

## 2. Tests

- `scratchpad/p127/scratch-6/test_types.py WORKTREE` : **33 contrôles, 0 échec**. Élargissement d'un octet
  lu (admis, sans `char`) ; retour tronqué par l'ancien type (refus) ; valeur `long` ni rétrécie ni rendue
  non signée ; valeur signée jamais non signée ; expression inconnue (refus) ; appel sous `<` (pas de
  non signé) ; prototype d'une `@addr` (refus) ; prototype : retour élargi seulement, paramètre selon
  l'argument ; `@sym` décoré entier en C++ (paramètres bloqués, retour libre ; en C : libres) ; surcharge
  (refus) ; définition non `inline` et cible (refus) ; aide transitive et méthode dans la classe ;
  paramètre d'aide selon l'argument, et sous `<` dans l'aide ; `apply_edits` ; constructeur déclaré dans la
  classe et défini dehors (deux étendues changées) ; surcharges de même longueur d'une méthode (refus) ;
  comparaison rendue (0 ou 1) ; `!p - 3` (inconnu).
- `scratchpad/p127/scratch-6/test_guard.py WORKTREE DIR` : 3/3. Preuve intacte : 0 ; voisine cassée sans
  garde : 0 (la cible seule) ; avec garde : refusée.
- Tests des phases précédentes : `test_p126.py` 77 contrôles, 0 échec ; `test_guards.py` (phase 125) 20/21,
  comme à la base (le 21ᵉ attend un échange dépendant, docs/230-near-7-lot6.md § 5).

## 3. Mesures

Toutes au brouillon, `--jobs 2`.

| Essai | Départ | Sans `--types` | Avec `--types` |
|---|---:|---|---|
| 8C1188F0, forme d'avant (`git show e349fa24`) | 12 | 12 après 3 min (2 364 essais) | **MATCH, 16 essais, 1 s** : `pvm_read8` `unsigned char` → `unsigned long` (forme de la phase 126) |
| 8C04B924, forme d'avant | 41 | MATCH, 259 essais, 15 s | idem (0 emplacement) |
| 8C118EF0 (P8.2580, `81bf7380`) | 8 | MATCH, 216 essais, 15 s | MATCH, 1 269 essais, 83 s |
| 8C119140 (P8.2580) | 8 | MATCH, 12 essais, 1 s | MATCH, 20 essais, 1 s |
| 8C1ED880 (P8.2580) | 26 | MATCH, 24 essais, 4 s | MATCH, 121 essais, 17 s |

- Sans `--types`, les trois preuves de P8.2580 sont retrouvées avec les mêmes essais que la phase 126
  (216, 12, 24) : la recherche par défaut est inchangée.
- Avec `--types`, les formes trouvées sont les mêmes (déclarations remontées), sans type changé après la
  réduction. Le coût vient de la dilution : 8C118EF0 a un emplacement (`fade_alpha`, 8 types), 8C1ED880 onze
  (50 types). D'où l'option désactivée par défaut.
- 8C04B924 : la forme trouvée est celle de la phase 126 (`char *tex;` en tête, `u` en `unsigned int`), avec en
  plus `9 > y` et `5 > x` (miroirs sans effet, à retirer à la relecture).
- Lecture des emplacements : 0,1 s par fichier ; une compilation de plus au départ (fonctions gardées).

## 4. Non-régression

- `tools/run_proofs.sh` (après les changements) : **1 405 fichiers, 1 405 conformes, 0 échec, 0 erreur** ;
  15 046 fonctions recompilées, 4 216 de bibliothèque, 30 contre-épreuves ; 83 330 relocations vérifiées sur
  87 941. `run_proofs.sh` et `mw_compare.py` n'utilisent pas `permute.py` (aucune référence) : les comptes
  de la base sont les mêmes par construction ; la suite n'a pas été rejouée sur la base.

## 5. Essais courts sur trois `near` du jeu

10 minutes chacune, `--types --jobs 2 --seed 127`, copies au brouillon. Rien d'écrit dans les preuves.
8C120550 et 8C105264 ont tourné avec la version intermédiaire (un pas sur quatre ; mêmes emplacements que
la version finale). 8C173400 a tourné avec la version finale (avec les constructeurs).

| `near` | Emplacements (types admis) | Essais | Meilleur | Forme |
|---|---|---:|---:|---|
| 8C120550 ctor `TObjNpcBase` (`TObjNpcBase.cpp`) | `get_current_map_area` retour `long` → `int` (1) | 6 528 | 10 | inchangée |
| 8C173400 `quest_script_create` (`TQuestThread.cpp`) | constructeur en ligne `TQuestData` : `size` → `int`, `a` et `b` (arguments `0L`) → 8 types chacun (17) | 155 (épuisé, 53 s) | 15 | inchangée |
| 8C105264 `load_rel_file` (`TRelFileHolder.cpp`) | `gs_get_file_size` retour → `int` ; `memset` et `strncpy` (tailles littérales) (25) | 7 667 | 19 | inchangée |

- 8C173400 : le corps (un `switch` de `return new`) n'offre aucune mutation ; les 155 combinaisons de types
  du constructeur restent à 15. Confirme le lot 2 de la phase 126 (registres).
- 8C105264 : le levier vu en phase 126 (`unsigned short size`) tronque ; `--types` ne le propose pas
  (`gs_get_file_size` rend un `long` : seul `int` est admis). Attendu.
- 8C120550 : un seul emplacement ; écart de registres (docs/159).

## 6. Limites

- Analyse textuelle : déclarations sur une ligne qui commence par le type (méthodes d'une classe écrites
  sur la ligne de `struct X {` non vues) ; prototypes des en-têtes partagés jamais changés (fichier seul).
- Plage d'une expression : formes simples seulement. `return v;` d'une variable `unsigned long` qui ne
  porte que 16 bits bloque le retour (`pvm_read16`) ; c'est voulu (rien ne le prouve dans le texte).
- Promotion : seul l'opérande direct de `< > <= >= / %` est vu. `a - f() < 0` n'est pas vu : relire.
- Prototype C++ sans `@sym` : changer un paramètre change le nom décoré ; la relocation est alors masquée.
  La règle de la mission ne protège que les noms donnés en entier par `@sym`. Point à trancher 2.
- Paramètre d'aide : seuls les appels de la cible et des aides de la fermeture sont lus ; les autres appels
  du fichier sont couverts par la garde des voisines (octets identiques) mais pas les `near` voisines.
- `long` ↔ `int` (même taille sur SH-4) est proposé : sans effet attendu en mwshc, coûte des essais.
- Le corps d'une aide n'est pas muté par `--types` ; `--def` sur l'aide (phase 126, lot 2) reste le moyen.

## Points à trancher

1. **Défaut** : `--types` désactivé (dilution : 8C118EF0 83 s contre 15 s ; 8C1ED880 17 s contre 4 s). À
   lancer en seconde recherche, ou quand l'écart vient d'une conversion (P8.2740).
2. **Prototype C++ sans `@sym` décoré** : faut-il bloquer aussi tout changement de paramètre d'un prototype
   C++ hors `extern "C"` (nom décoré inexistant dans le jeu) ? Aujourd'hui admis, selon la lettre de la
   mission.
3. **`long` ↔ `int`** : retirer ces paires (même représentation) pour gagner des essais ?
4. **Promotion** : la règle admet `unsigned char` → `unsigned long` (valeur positive) même si l'arithmétique
   de l'appelant devient non signée ; seul le voisinage direct d'une comparaison ou d'une division est
   refusé. Relire chaque résultat comme pour `m_local_type`.

## Auto-contrôle

36 emplacements distincts relevés sur six fichiers (`pvm_before`, `att`, `warp`, `TQuestThread`,
`TRelFileHolder`, `TObjNpcBase`) ; 20 tirés au hasard (graine 2026), relus contre le code :

- 9 refus « argument inconnu » ou « valeur inconnue » : justes (`get_player_by_id(*c)`, tailles calculées de
  `memcpy` et `syMalloc_wrap_8C011E9C`, `sys_heap_calloc(1, n * 44 + 8)`, `pb49_cmd_valid`…). Un refus
  trop prudent : `flag_set` rend `(f & m) != 0` ; corrigé (comparaison = 0 ou 1), test ajouté.
- 11 admissions : justes (`strncpy(name, s, 16)` et `memset(name, 0, 17)` : littéraux ; `TQuestData` `a`, `b`
  avec `0L` ; `size` `long` → `int` seulement ; `slot(unsigned short i)` appelé avec un `unsigned short` :
  élargissements seulement ; retours de prototypes `long` → `int`, `short` → `long`/`int` ; `pvm_read32`
  `unsigned long` → `unsigned int`).
- Résultat : 20/20 conformes à la règle (une prudence excessive corrigée).

Aucun processus laissé en arrière-plan.
