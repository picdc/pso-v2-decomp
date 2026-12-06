# 226 — Phase 122, lot 6 : cinq fonctions jamais écrites

_Sous-agent du lot 6 (worktree `phase122-6`, base 5910b983). 2026-12-06._

## Bilan

- 1 fonction prouvée : 8C23CA08 `TFontSmallLobby_dtor` (mwshc, MATCH du premier coup).
- 0 `near` créée.
- 4 impasses confirmées : trois en assembleur écrit à la main, une adresse qui n'est pas un début
  de fonction du source.
- Pattern nouveau : P9.1210 (docs/45).
- `tools/run_proofs.sh` sur le fichier nouveau : 0 échec. `check_proofs_symbols.py` : 0 contradiction.

## Tableau

| Adresse | Nom | Compilateur | Résultat | Écart | Variantes | permute | Forme ou impasse |
|---|---|---|---|---:|---:|---|---|
| 8C23CA08 | `TFontSmallLobby_dtor` | mwshc (jeu) | **@addr** | 0 | 1 | non | `~TFontSmallLobby() {}`, forme des destructeurs nus |
| 8C078B28 | `prs_decompress` | assembleur | impasse | 244/256 | 1 | non | `rotcl r0` sur le bit de contrôle ; `dt` du compteur avec `shlr` dans le créneau, rechargement du mot de contrôle recopié quatre fois |
| 8C21A4C0 | `system_restore_bios_vectors_disabled` | assembleur | impasse | - | 0 | non | `clrt ; bf` (branche toujours prise : jamais émise par un compilateur), `ocbp` en boucle (P1.9) |
| 8C12CAF8 | `fabsf` | assembleur (libc SHC) | impasse | 73/76 | 31 (balayage) | non | P9.1210 : symboles NOTYPE et alias `_fabs` dans l'archive du SDK |
| 8C2385A0 | `ua_auth_query` | SHC (corps de `UA_Query`) | impasse | - | 0 | 10 min sur `UA_Query` : 172 → 137 | P9.85 : restaure r13/r14 sans les sauver ; pas un début de fonction |

« Variantes » compte les formes compilées. Le balayage de `fabsf` : une forme, dix versions SHC
utiles (5.0r26 à 5.1r13 ; 5.0r10 ne rend rien) et trois jeux d'options.

## Détail

### 8C23CA08 `TFontSmallLobby_dtor` (prouvée)

- Fichier : `tests/mwshc/units/TFontSmallLobby_dtor.cpp` (`@unit-partial TFontSmallLobby`).
- Le code est du mwshc : `jsr @r0`, `exts.w` du drapeau, `mov.l r1,@(24,r14)` dans le créneau. Pas de
  `bsr` ni de `mov.w @(disp,pc)`. Il appartient à TFontSmallLobby (slot 0 de la vtable 8C2844BC),
  pas à l'îlot SHC.
- Relocations : vtable 8C2844BC et destructeur parent 8C1ABB10 contrôlés (3 sur 4).
- Le fichier est séparé de `TFontSmallLobby.cpp` (consigne de la phase 122). Il peut y être fusionné
  à l'intégration.

### 8C078B28 `prs_decompress`

- Docs/87 et docs/209 la donnaient déjà pour de l'assembleur. Essai C honnête (bits tirés un à un,
  mêmes branches, copie par `do ... while (--len)`) : 256 octets contre 148, 244 faux.
- `rotcl` n'a pas d'idiome C en mwshc. La fonction n'est pas un `near` : aucune forme proche.

### 8C21A4C0 `system_restore_bios_vectors_disabled`

- Désassemblage relu : `clrt` puis `bf` vers le `rts`. Le corps (copie de 0xC00 mots de A0001000
  vers 8C001000, puis `ocbp` sur 0x180 lignes) n'est jamais atteint. Aucun compilateur n'émet ce
  saut. Rien d'écrit.

### 8C12CAF8 `fabsf`

- Sens : masque le bit de signe ; si l'exposant est plein, errno 1100 (infini) ou 1101 (NaN rendu
  avec mantisse 1).
- La forme C (union `float`/`long`, mêmes tests) compile en 80 octets avec cadre `add #-4,r15` et
  `mov.w` pour 1100/1101. L'image passe le flottant par `fmov fr4,@-r15 ; mov.l @r15+,r4`, charge
  deux fois le même littéral et range son pool sans suivre le premier usage.
- Dans `Gnu/libsh4nlfzn.a` (Katana SDK R10.1, lu sans rien copier), le membre `_fabsf` a deux
  symboles NOTYPE (`_fabsf`, `_fabs`) ; les membres compilés en C ont un symbole FUNC. C'est de
  l'assembleur malgré le nom `_fabsf.c`. Fichier d'essai retiré (pas de `near` : écart total).

### 8C2385A0 `ua_auth_query`

- `UA_Query` (8C23859C) a ses deux premières instructions remplacées par `rts ; mov #0,r0`.
  8C2385A0 continue le prologue d'origine et dépile r13/r14 qu'il n'a pas empilés (P9.85). Aucune
  source C ne commence là. Rien d'écrit à cette adresse.
- `permute.py` sur une copie de brouillon de `dricas_ua.c` (`near` 8C23859C, départ 172 octets) :
  137 octets après 11 700 essais (600 s). Le meilleur mêle plusieurs changements : temporaires
  pour `r` et `q`, `0 > ua_tcp_socket`, `q->reject_cause = X;` placé avant `ua_abort();` dans six
  sorties d'erreur. Ce dernier changement seul donne 530 octets et 272 faux (pire). Résultat non
  intégré : `UA_Query` ne peut pas correspondre (4 octets patchés), et ses temporaires `_tNNN` n'ont
  pas de sens propre. Le fichier `dricas_ua.c` n'est pas touché (autre lot).

## Points à trancher

1. **8C2385A0** : retirer `ua_auth_query` de `symbols/functions.csv` (le fondre dans `UA_Query`),
   ou le marquer impasse permanente. Ce n'est pas un début de fonction du source.
2. **Bornes** : `translation-units.csv` fait finir l'îlot `shc_misc_8C23C698` en 8C23CA08. Le
   destructeur 8C23CA08 est du code mwshc de TFontSmallLobby : l'îlot doit finir avant (8C23CA06),
   et l'unité TFontSmallLobby commencer en 8C23CA08.
3. **Fusion** : `TFontSmallLobby_dtor.cpp` peut rejoindre `TFontSmallLobby.cpp`.
4. **Impasses définitives** : 8C078B28, 8C21A4C0 et 8C12CAF8 sont de l'assembleur. À ranger avec
   8C010000 hors du compte des fonctions à écrire.

## Auto-contrôle

Cinq éléments relus contre le code (toutes les fonctions du lot) : désassemblage de chaque adresse,
résultat de `mw_compare.py` pour 8C23CA08 (MATCH) et 8C12CAF8 (DIFF 73), symboles de l'archive
relus. 5/5 conformes.
