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

## Suite proposée

- **Phase dédiée** : balayer `-extra=a=400` (et variantes), `-aggressive=2`, `-round=nearest`,
  `-optimize=0`, et les versions de SA2 par bibliothèque, sur toutes les `near` SHC, objet par
  objet ; puis les formes `if (0) g = 1;` et `(void)&x;` sur les impasses P9.346 et P9.550.
- Les pistes ont été transmises au sous-agent de la phase 101 (ASK).
