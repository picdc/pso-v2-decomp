# 205 — Veille : autres décompilations Dreamcast et SHC

_2026-12-04. Demande de l'utilisateur : « faire le tour des projets de décompilation de jeux
Dreamcast, pour voir s'ils n'ont pas résolu certains problèmes ». Lecture des README et des notes
publiques ; aucun code ni binaire récupéré. Faits seulement, à vérifier sur nos objets._

## Projets lus

| Projet | Cible | Compilateur | Intérêt pour nous |
|---|---|---|---|
| [reshaped/sonic-adventure](https://github.com/reshaped/sonic-adventure) | DC, SA1 JP | SHC 5.0 R10, R26, R32 | `TOOLCHAIN.md` : options par fichier, options cachées |
| [reshaped/sonic-adventure-2](https://github.com/reshaped/sonic-adventure-2) | DC, SA2 JP | SHC 5.1 R8, R11, R13 ; 5.0 R26, R32 | routes d'options par répertoire ; modem et PPP |
| [Subarasheese/powerstone-decomp](https://github.com/Subarasheese/powerstone-decomp) | DC, Power Stone US | SHC 5.0 R32 | `docs/matching.md` : registres, pile, idiomes |
| [masonc15/tgm2p-decomp](https://github.com/masonc15/tgm2p-decomp) | arcade SH-2 | SHC 5.0 R32 | notes détaillées sur l'allocation des registres |
| [gibletto/shc-5r26-decomp-sf3](https://github.com/gibletto/shc-5r26-decomp-sf3) | SHC lui-même | 5.0 R26 décompilé | passes internes de SHC (registres, pools, ordonnancement) |

- Autres projets DC repérés, non lus en détail : San Francisco Rush 2049, Marvel vs. Capcom 2,
  Boku Doraemon, Tokyo Bus Guide (équivalence fonctionnelle, pas d'octet).
- **Aucun projet n'emploie CodeWarrior (`mwshc`) sur Dreamcast** : rien à reprendre pour les
  impasses mwshc du jeu (P8.1805, fneg/float).

## Options SHC jamais essayées ici

Le balayage des phases 95 et 96 (docs/199, P9.580) n'a pas couvert :

- **`-extra=a=400`** : un `nop` après chaque `mov Rm,r0` hors créneau (contournement d'un
  erratum SH-4). Power Stone : nécessaire pour la plupart du code du jeu. SA2 : membres modem C
  (`-size -macsave=0 -extra=a=400`, SHC 5.0 R26).
- **`-extra=a=800`** (pools et code alignés sur 32), `a=c00` (les deux), `a=1800`, `a=440`.
- **`-aggressive=2`** (multiplication par l'inverse au lieu d'une division).
- **`-round=nearest`** (arrondi des constantes flottantes).
- **`-optimize=0`** : petites enveloppes avec un `jsr` non terminal.
- **`-noloop`**, **`-inline=10`**, **`-string=const`**, **`-cpu=sh3`/`sh3e`** (code de
  bibliothèque).
- **Versions par bibliothèque** (SA2) : PPP LCP en 5.1 R8 ; Ninja en 5.1 R11 ; jeu, runtime C,
  reste du SDK en 5.1 R13 ; modem C en 5.0 R26. Nous compilons tout en 5.1 R13.

## Formes de source (registres et pile)

- **Constantes sorties dans r8 à r14** : rangées par nombre d'usages ; à égalité, l'argument le
  plus à droite d'un appel gagne. Une écriture morte dans une globale (`if (0) g = 1;`) départage ;
  dans une locale, sans effet.
- **`register`** : r14, r13… dans l'ordre de déclaration (cohérent avec P9.602).
- **Pile** : `(void)&x;` force une locale en pile ; `long pad[1];` réserve un emplacement (comme
  P9.621) ; structure locale déclarée plus tard, adresse plus basse.
- **Tests** : balayer `if (x)` / `if (x != 0)` / `!x` ; `if ((p = f()))` teste r0 directement.
- **Retours** : `return;` contre `return 0;` ; `if (…) return 1; return 0;` contre `return x ? 1 : 0;`.
- **Expressions** : `x = C; x += e;` en deux instructions ; `if (c) f(A); else f(B);` contre
  `f(c ? A : B)` ; `if` imbriqués contre `&&` (comme P9.743, P9.801).
- **Alignement** : une fonction à 2 modulo 4 a un autre ordre de prologue qu'à 0 modulo 4.
- **Pools** : le bourrage de 2 octets avant un pool vaut 0x0000 dans l'original.
- **SHC décompilé** (5.0 R26) : 42 règles nommées des passes `shcmdl`, `shcgen`, `shcpep`,
  `shcasm` décrivent les choix internes (registre testé, rechargements, ordre d'éviction, place
  des pools). Utile pour comprendre une impasse, pas pour compiler (nous restons sur SHC
  d'origine).

## L'autre décompilation de PSO Ver.2 (PAL)

- **Projet** : [finalbillybong/pso_ver2_dc_decomp](https://github.com/finalbillybong/pso_ver2_dc_decomp),
  version européenne (MK-5119350, V1.000, 20020110). Décompilation qui recompile à l'octet et
  relie une image exacte, avec de l'assembleur de repli pour le reste. Aucune licence choisie
  (`NOTICE.md`) : on lit les faits, on ne reprend ni code ni nom.
- **Même compilateur** que nous pour le jeu : CodeWarrior pour Dreamcast 2.4, build du
  21 mars 2000, `-proc SH4 -endian little -mw_fp hardware -Cpp_exceptions off -O2`, aucun pragma
  ni option par module. SHC 5.1r13 pour le SDK (`-optimize=1 -macsave=0`), 5.0r28 pour une zone.
- **Avancement** (début novembre 2026) : ~12 330 fonctions exactes, 30,9 % de la plage de code.
  Pas comparable à notre mesure (fonctions recompilées à l'octet, sans édition de liens).
- **Recettes CodeWarrior** (`docs/MATCHING_COOKBOOK.md`, CW01 à CW22), à confronter à docs/45 :
  - ordre des déclarations pour r14, r13, r12 et décalage nommé déclaré là où l'image le charge
    (CW18) : touche notre impasse des registres conservés (P8.1805) ;
  - adresse d'un paramètre prise dans un bloc (`T *self = p; T **home = &self;`) pour garder
    sa place en pile ; même forme pour `this` des constructeurs inline (CW01, CW21) ;
  - barrière de cast contre la réassociation, `(char *)(int *)(o + 0xbcc) + (i << 2)` (CW19) ;
  - pointeur local de bloc vers un champ pour un lecture-modification-écriture (CW17) ;
  - flottant avant entier dans le prototype pour l'ordre des bancs (CW12) ;
  - `extern int` liés plutôt que des casts d'adresse (CW14) ; champ de structure plutôt
    qu'arithmétique d'octets (CW15) ; `(int)((unsigned)(int)x << 3)` (CW10).
  - Rien sur `fneg` ni l'ordre des comparaisons flottantes : nos impasses fneg/float restent
    sans piste.
- **Règle d'admission** : ils refusent les écritures mortes (`if (0)`, `while (0);`) qui ne
  servent qu'à orienter les registres ; 21 unités retirées ou reprises pour cette raison. Ils
  acceptent `&x;` pour une vraie place en pile et `goto L; L:` pour un branchement observé.
- **Zone SHC qu'ils n'ont pas reproduite** : en PAL, 8C3D0000–8C408000. Dans cette zone, 661
  des 686 `mov Rm,r0` sont suivis d'un `nop`. Ils l'attribuent à une version de SHC
  introuvable. **Vérifié ici** : c'est l'option cachée `-extra=a=400`. Avec nos SHC 5.1r13,
  5.0r26 et 5.0r28, elle ajoute ce `nop` après un `mov Rm,r0` hors créneau. Notre image a la
  même marque en 8C3E0000–8C408000 (~730 marques, SDK).
- **Nos îlots SHC n'ont aucune de ces marques** (0 sur 824 `mov Rm,r0` dans `access_ppp_tcp`,
  0 dans `dricas_auth`, `hitachi_libc`, `shc_misc`) : `-extra=a=400` ne sert pas à nos `near`.

## Suite proposée

- **Phase dédiée** : balayer `-aggressive=2`, `-round=nearest`,
  `-optimize=0`, et les versions de SA2 par bibliothèque, sur toutes les `near` SHC, objet par
  objet ; puis les formes `if (0) g = 1;` et `(void)&x;` sur les impasses P9.346 et P9.550.
- **Jeu (mwshc)** : essayer CW18, CW01/CW21, CW19, CW17 sur les `near` à registres conservés.
- **Écritures mortes** `if (0) g = 1;` : à trancher par l'utilisateur avant tout usage dans une
  `@addr` (l'autre projet PSO les refuse).
- Les pistes ont été transmises au sous-agent de la phase 101 (ASK).
