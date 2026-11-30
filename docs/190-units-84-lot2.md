# Phase 87, lot 2 : îlot SHC `dricas_auth`, grands entiers

Spec : `specs/086-mix-4/`. Worktree `phase87-2`. SHC 5.1r13, `-cpu=sh4 -endian=little -fpu=single`,
plus `-macsave=0` pour les objets qui multiplient. Suite de [186](186-units-80-lot4.md) et
[187](187-units-81-lot2.md).

## 0. Résumé

- Grands entiers (8C22F498-8C230193 et 8C2326E4-8C232827) découpés en objets. **16 fonctions
  prouvées** en contexte d'objet, dont **10 nouvelles** (`ssl_init_once`, `ssl_bn_init`, `ssl_bn_new`,
  `ssl_bn_free`, `ssl_bn_copy`, `ssl_bn_cmp_words`, `ssl_bn_cmp`, `ssl_bn_lshift_self`,
  `ssl_bn_rshift_self`, `ssl_bn_from_bytes`). Les 6
  autres étaient déjà prouvées seules dans `dricas_bn.c`.
- **Objet entier** : 8C22FBF4-8C22FD9B, 13/13 (dont deux fonctions absentes de `functions.csv`,
  vérifiées à l'octet avec un `@addr` provisoire au brouillon).
- `-macsave=0` confirmé sur un objet qui multiplie (P9.244).
- ASN.1/X.509, magasin racine, ASK et netinfus : non tentés (usage, §4).
- docs/45 : **P9.240 à P9.247** et 8 lignes d'index (après la ligne P9.204).

## 1. Fichiers (`tests/mwshc/shc/`)

| Fichier | Objet | Prouvées | dont nouvelles | near |
|---|---|---:|---:|---:|
| `dricas_bn_base.c` | base 8C22FBF4-8C22FD9B | 11 (+2 sans ligne) | 7 | 0 |
| `dricas_bn_shift.c` | décalages 8C22FF0C-8C2300D3 | 3 | 2 | 3 |
| `dricas_bn_bytes.c` | octets 8C2326E4-8C232827 | 1 | 1 | 1 |
| `dricas_bn_dword.c` | mots doubles 8C22F90C-8C22FAD3 | 1 | 0 | 4 |
| `dricas_bn_modexp.c` | exponentiation 8C22FAD4-8C22FBF3 | 0 | 0 | 1 |
| `dricas_bn_mul.c` | multiplication 8C22FD9C-8C22FF0B | 0 | 0 | 2 |
| `dricas_bn_sub.c` | soustraction 8C2300D4-8C230193 | 0 | 0 | 2 |
| **Total** | | **16** | **10** | **13** |

`dricas_bn.c` est modifié seulement dans deux commentaires `near` (`ssl_bn_copy`,
`ssl_bn_cmp_words`), qui renvoient à la preuve de `dricas_bn_base.c`. Les fonctions déjà prouvées
gardent leur preuve de `dricas_bn.c` ; elles portent aussi un `@addr` dans l'objet (adresse prouvée
par deux fichiers, cas prévu par `check_proofs_symbols.py`). Les fichiers sans preuve
(`modexp`, `mul`, `sub`) documentent la forme et les écarts. Noms : ceux de `functions.csv`.
`symbols/proofs.csv` n'est pas touché.

## 2. Faits établis

- **Objets** (pools, `bsr` internes, `jsr` vers les autres) :
  - 8C22F498-8C22F90B : `mp_add` à `ssl_bn_mod_word` (pool 8C22F8E0 ; `bsr` vers `ssl_bn_div_word`
    et `ssl_bn_norm_bits`). Non écrit : `ssl_bn_divmod` (450 octets) en tête.
  - 8C22F90C-8C22FAD3 : mots doubles (pool 0x10000 et `_divlu`).
  - 8C22FAD4-8C22FBF3 : `ssl_bn_mod_exp`, seul (pool propre).
  - 8C22FBF4-8C22FD9B : base. Pool vidé au milieu de `ssl_bn_cmp` (P9.48) ; reproduit.
  - 8C22FD9C-8C22FF0B : `ssl_bn_mul`, `ssl_bn_mul_word`.
  - 8C22FF0C-8C2300D3 : décalages ; 8C2300D4-8C230193 : soustraction.
  - 8C2326E4-8C232827 : `ssl_bn_from_bytes`, `ssl_bn_to_bytes`. Le magasin racine finit avant
    (pool de `ssl_castore_scan_expiry` en 8C2326D2-8C2326E3).
  - SHC utilise `bsr` pour une fonction du même fichier dans les deux sens (`ssl_bn_divmod` appelle
    `ssl_bn_div_word`, placée après) : un `jsr` vers une voisine marque bien un autre objet.
- **Fonctions absentes de `functions.csv`** :
  - 8C22FC4A (16 octets) : libère les mots puis l'en-tête (`ssl_bn_free(a); ssl_free(a);`).
  - 8C22FD84 (24 octets) : 72 mots à zéro, `top = 1`.
  - 8C22FFC4 (46 octets) : décalage par mots de BN à BN, cible du `bra` final de `ssl_bn_lshift`
    (P9.245) ; `functions.csv` l'inclut dans `ssl_bn_lshift` (taille 178).
  - 8C2300D4 (80 octets) : soustraction d'un mot avec emprunt sur 72 mots au plus.
- BN = {`unsigned long *d`, `int top`} ; tableau de 0x128 octets alloué, 72 mots utilisés
  (0x120 octets au plus pour `ssl_bn_from_bytes`, `memset` de 0x120 dans `ssl_bn_mul`).
- `ssl_bn_rshift` lit `a->d[i + words]` pour i de `top - 1` à 0 : lecture au-delà de `top` (dans le
  tableau alloué). Comportement de la source, pas de la décompilation.
- `-macsave=0` : sans l'option, `ssl_word_mul` et `ssl_dw_div_word` gagnent `sts.l macl`. Les
  objets sans multiplication sont identiques avec ou sans.

## 3. Impasses (formes essayées)

- **`ssl_bn_lshift`** (taille juste) : 45 octets de registres. L'image sort le test `bits == 0` de la
  boucle (P9.246). Essais : drapeau explicite (89 → 45), compteurs séparés, boucles montantes,
  ternaire ou `if`, 150 ordres de déclarations.
- **`ssl_bn_rshift`** : pas de réduction en pointeurs (P9.123), `len` en pile ; 16 octets de plus.
- **8C22FFC4** : 5 octets (lecture de `a->d` avant la somme) ; 24 ordres et types d'instructions.
- **`ssl_dw_add`** (30 contre 32), **`ssl_dw_sub`** : l'image recopie la retenue dans r0. 13 formes
  (temporaires, retour direct, écritures par pointeur). La taille fausse décale les `bsr` de
  `ssl_dw_div_word` vers `ssl_dw_sub`.
- **`ssl_word_mul`** : taille juste ; l'image garde les moitiés hautes dans r12/r13 et range `u << 16`
  en pile. 12 formes (demi-mots `unsigned short` comme RSAREF `NN_DigitMult`, ordres, retenue en
  variable).
- **`ssl_dw_div_word`** : structure juste (deux chiffres de 16 bits estimés par `_divlu`, corrigés
  par `ssl_dw_cmp`/`ssl_dw_sub`), 2 octets de plus. Emplacements de pile de `mh/ml` et `q/rem`
  permutés : ordre des déclarations sans effet, tableaux `m[2]` pires (60 ordres de registres).
- **`ssl_bn_mod_exp`** : 4 octets de plus ; l'image garde le compteur de bits dans r13 et range
  `acc.top` en pile. `for`, `do/while (--k)`, `register` essayés.
- **`ssl_bn_mul_word`** : taille juste, 37 à 39 octets (r et a permutés en pile, r9/r10 échangés) ;
  80 ordres de déclarations, quatre formes de boucle, K&R. **`ssl_bn_mul`** : forme seulement.
- **`ssl_bn_sub_words`** : taille juste, 45 octets (pointeur de sortie dans r11 relu de la pile) ;
  120 ordres de déclarations, 8 ordres d'instructions. **8C2300D4** : 12 octets (ordre des
  constantes 72 et 1), 16 ordres.
- **`ssl_bn_to_bytes`** : 5 octets, zéro dans r13 au lieu de r14, même compilée seule.
- **`ssl_malloc`** (reprise de 186) : le prologue et l'écriture du paramètre dans le créneau du
  `jsr` sont reproduits par `if ((p = ssl_heap_alloc(n)) == 0) { ... n ... }`, mais une relecture
  de `n` reste (P9.247).
- **Non tentés** : objet 8C22F498 (`ssl_bn_divmod` en tête), ASN.1/X.509 (8C2301C8-8C231F13 : pools
  au milieu des fonctions et `bsr` croisés sur ~40 fonctions, un seul grand objet probable),
  magasin racine (ses `bsr` vers `ssl_memfile_*` suggèrent un objet commun 8C231F14-8C2326E3),
  ASK (`access_ppp_tcp`), netinfus (aucune piste nouvelle).

## 4. Points à vérifier par l'agent principal

- **functions.csv** : quatre fonctions sans ligne (8C22FC4A, 8C22FD84, 8C22FFC4, 8C2300D4) ;
  `ssl_bn_lshift` doit finir en 8C22FFC3 (taille 132).
- **translation-units.csv / source-layout** : les bornes d'objets du §2.
- **Bornes ASK** : un découpage automatique (aucun `bsr`, branchement ni pool qui franchit
  l'adresse) ne trouve que 8C1F30F8, 8C1F3834, 8C1F384C, 8C1F3A84 et 8C1F5BE0 entre 8C1F30F8 et
  8C1F5C28 ; des mots de pool lus comme `bsr` (8C1F4F5C, 8C1F5078, 8C1F5080) masquent sans doute les
  bornes prouvées 8C1F5820 et 8C1F5AB8. À filtrer avant usage.
- `dricas_bn_modexp.c`, `dricas_bn_mul.c`, `dricas_bn_sub.c` n'ont aucune preuve : à garder pour la
  forme ou à retirer selon la convention.
- Deux preuves par adresse pour `ssl_bn_set_word`, `ssl_bn_is_nonzero`, `ssl_bn_fix_top`,
  `ssl_bn_fix_len`, `ssl_bn_lshift_words`, `ssl_dw_cmp` : `proofs.csv` peut pointer vers le fichier
  d'objet.

## 5. Contrôles et auto-contrôle (graine 2026)

- `tools/run_proofs.sh` complet depuis le worktree : `files: 1303 as expected: 1303 failed: 0
  errors: 0` ; `recompiled 13777` ; 30 contre-épreuves ; relocations 62 279 / 63 709.
- `python3 tools/check_proofs_symbols.py -v` : 13 736 fonctions prouvées, **0 contradiction**,
  0 exception périmée ; aucune ligne « à relire » dans l'îlot.
- Auto-contrôle : 20 éléments tirés parmi les 29 `@addr` et `near` des sept fichiers
  (`random.seed(2026)`, `random.sample`), relus contre `functions.csv` (adresse, nom) et recomparés
  (`MATCH` pour un `@addr`, écart pour un `near`) : **20/20** conformes (19 par nom ; 8C22FFC4 est
  absente de `functions.csv`, comme annoncé). Tirage : `ssl_bn_free`, `ssl_bn_fix_len`,
  `ssl_word_mul`, `ssl_bn_rshift`, `ssl_bn_mul_word`, `ssl_bn_sub_words`, `ssl_bn_cmp`, `ssl_bn_mul`,
  `ssl_bn_lshift_self`, `ssl_dw_div_word`, `ssl_dw_cmp`, `ssl_bn_lshift_words`, `ssl_dw_sub`,
  `ssl_dw_add`, 8C22FFC4, `ssl_init_once`, `ssl_bn_fix_top`, `ssl_bn_init`, `ssl_bn_from_bytes`,
  `ssl_bn_set_word`.

## 6. Usage

Environ 0,9 M jetons (estimation), ~130 appels d'outils. Coût dominé par les essais de registres
sur les objets qui rangent leurs variables en pile.
