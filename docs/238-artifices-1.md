# 238 — Phase 134 : artifices restants, `near` avec les formes nouvelles, SHC, `sdk_text`

_Chantier de `specs/133-artifices-1/`. Quatre sous-agents Opus, un worktree chacun, fichiers disjoints.
Lot 1 : artifices restants du jeu ; lot 2 : `near` du jeu avec les formes de la phase 133 ; lot 3 : SHC ;
lot 4 : `sdk_text`. 2026-12-11._

## Bilan

- **Jeu** : +1, **13 885**, **98,82 %** des octets, **1 174** unités complètes. 8C19804C
  (`TWindowSubCustomEquip::place_part_triplet`, 8 octets) passe par une écriture morte signalée dans le
  produit (P8.3140) ; l'unité `TWindowSubCustomEquip` est complète.
- **Artifices du jeu** (lot 1, 14 fichiers) : 22 → **13**. Lectures mortes `(void)x;` du jeu : 13 → **8**
  (6 fichiers). Formes ordinaires : copie chaînée dans une branche (P8.3120), tests de sortie joints par
  `||` (P8.3121), locale relue après la condition (P8.3122), adresse passée sans locale (P8.3123). La
  variable non relue de 8C17BAE0 (P8.3100) disparaît. Une écriture morte de plus avec 8C19804C.
- **Îlots SHC** : inchangés, **1 148/1 177**. Artifices : 7 → **6** (`&fd;` de `fstream_write` retiré par le
  prototype prouvé de l'appelée, P9.1600). `#pragma inline` est accepté par 5.1r13 mais pire partout
  (P9.1601).
- **`sdk_text`** : `sdk_matched` **4 752/4 912** (inchangé). `sdk_equiv` **75 → 79/4 912** (0,89 %) : pool de
  fin de membre comparé seulement s'il est lu (règle commune, `_syRtcDbgWriteLog` reste) ; 56 relocations de
  la CSG de `tcp_disp` vérifiées par nom. 7 contre-épreuves réelles et 10 mutations, toutes refusées.
- **Contrôles** : 1 410 fichiers de preuve, 0 échec ; 0 contradiction, 0 décompilation en échec, point fixe dès la passe 1, aucun type de retour changé.
- **Patterns de docs/45** : P8.3120 à P8.3123, P8.3140, P8.3141, P9.1600 à P9.1602.

## Par lot

| Lot | Document | Champ | Résultat | Patterns |
|---|---|---|---|---|
| 1 | [238-lot1](238-artifices-1-lot1.md) | artifices du jeu | 22 → 13 | P8.3120 à P8.3123 |
| 2 | [238-lot2](238-artifices-1-lot2.md) | `near` du jeu | +1 (8C19804C) | P8.3140, P8.3141 |
| 3 | [238-lot3](238-artifices-1-lot3.md) | SHC | artifices 7 → 6 ; `near` 0 | P9.1600 à P9.1602 |
| 4 | [238-lot4](238-artifices-1-lot4.md) | `sdk_text` | `sdk_equiv` 75 → 79 | — |

## Leçons

- **L'aide P8.3080 reste propre aux constructeurs d'ennemis** : posée ailleurs, elle déplace 219 à
  586 octets. Aucune nouvelle aide de ce type.
- **Joindre les tests de sortie par `||`** remplace des lectures mortes de garde (P8.3121).
- **SHC propage constantes et copies de même type** : locale réutilisée et affectation dans la condition
  n'y changent rien (P9.1602). Le prototype prouvé de l'appelée, lui, compte (P9.1600).
- **Les familles nouvelles ne lèvent presque aucune `near`** : 1 sur 41 ; les autres sont des registres
  ou du flot de contrôle.

## Décisions du coordinateur

- 8C19804C : écriture morte signalée admise (décision du 2026-12-04).
- 8C17BAE0, 8C11133C : locale lue par la condition puis relue : forme ordinaire.
- `battle_scoring_on()` : aide en ligne ordinaire (elle calcule une valeur), non signalée.
- 8C0E404C : `(void)` gardé ; l'échanger contre une variable non relue ne gagne rien.
- `volatile char dummy` (8C20594C) refusé : `dummy` n'est pas un registre matériel ; `&dummy;` reste.
- Lectures mortes de `fmtin_scan_float` : comptées comme artifices, bien que l'image ait elle-même un
  chargement mort.
- P9.1600 (prototype repris de la preuve de l'appelée) : forme ordinaire.

## Restes et pistes

- **Jeu** : 40 `near` (41 étiquettes distinctes avant la phase ; les bilans 236 et 237 en comptaient 39 et 40). 13 artifices dans les 14 fichiers du lot 1 (8 lectures mortes, 4 structures à un
  champ, une aide P8.3080, un ternaire à branches égales dans 8C09BF70).
- **SHC** : 29 non prouvées ; 19 `near` SHC non tentées en phase 134 ; 6 artifices ; `wave_align_pad`
  (fonction de calage, P9.744).
- **`sdk_text`** : 81 restes classés (38 sans membre, dont 30 `dl_*` ; 43 refusées). `njTexMemCopy` a une
  taille fausse dans `functions.csv` (26 au lieu de 10) ; deux débuts manquent (8C37577E, 8C3DD114).
