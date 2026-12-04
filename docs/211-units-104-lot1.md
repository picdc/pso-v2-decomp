# 211 : unités 104, lot 1 (phase 107)

Le lot reprend 50 fonctions du jeu restées proches (`near`). Presque toutes ne diffèrent que par les registres.

| État | Fonctions |
|---|---:|
| Passées à `@addr` | 12 |
| Encore proches | 38 |

Huit unités passent de partielles à complètes (`@unit`). Aucune preuve existante n'est perdue.

## 1. Fonctions prouvées

L'écart est en octets, pool compris. Il vaut 0 après pour toutes.

| Fichier | Adresse | Avant | Forme | Pattern | Variantes |
|---|---|---:|---|---|---:|
| `TItemMag` | 8C07E398 | 18 | une locale par branche, déclarées en tête | P8.2320 | 19 |
| `TObjCityAirCar_Car` | 8C1C13E0 | 6 | deux flottants en deux instructions | P8.2321 | 24 |
| `str_npcplayerchar_dat` | 8C111378 | 27 | arguments de l'aide mis dans des locales | P8.2322 | 25 |
| `TPlyItem` | 8C169FA0 | 4 | `ok = a && b` | P8.2323 | 27 |
| `TPlyItem` | 8C16B320 | 31 | `return a && b` | P8.2323 | 20 |
| `TQuestThread` | 8C173B54 | 28 | étage lu par un accesseur | P8.2324 | 15 |
| `TWindowMainMenu` | 8C18D240 | 4 | étiquette créée par une fabrique inline | P8.2324 | 16 |
| `TObjPlayer_8C01E5C0` | 8C023F3C | 5 | accesseur et ordre des paramètres de l'aide | P8.2324 | 18 |
| `unit_8C05F9CC` | 8C0600D8 | 68 | `owner` copié dans un `long` | P8.2325 | 11 |
| `item` | 8C1C9900 | 9 | corps entier dans une aide inline | P8.2326 | 16 |
| `TBoss4Type3` | 8C1B798C | 594 | résultats passés en arguments, vrai tableau | P8.2309, P8.2327 | 9 |
| `TItemWpnThunderCane` | 8C24BE90 | 12 | ordre des déclarations | P8.2249 | 11 |

**Structure à un champ (P8.2340)** : aucune fonction `@addr` du lot ne l'utilise. Elle a été essayée, puis remplacée
par une forme naturelle pour les fonctions où elle marchait.

## 2. Fonctions encore proches

`permute.py` : meilleur écart, une passe de 3 minutes par fonction. Un tiret : pas de passe.

| Adresse | Avant | Après | Variantes | `permute.py` | Formes essayées |
|---|---:|---:|---:|---:|---|
| 8C19547C | 3 | 3 | 20 | 3 | locales en tête, types du pointeur, accesseurs, structure à un champ |
| 8C1957F4 | 3 | 3 | 27 | 1 | forme du compteur, aides inline, types ; (char)n donne 1 octet mais change le sens |
| 8C1D74F8 | 4 | 4 | 46 | 4 | accesseurs, locales partagées ou séparées, structure à un champ |
| 8C168A54 | 5 | 5 | 21 | 5 | place et types des locales, prédicats inline, structure à un champ |
| 8C140734 | 15 | 5 | 46 | 15 | accesseurs des champs dans les deux derniers blocs : 15 -> 5 ; premier bloc : new en r10 au lieu de r12 |
| 8C21F124 | 6 | 6 | 8 | 6 | accesseurs de la place, aides inline, pointeur long |
| 8C079460 | 6 | 6 | 15 | 6 | locales du modèle et de l'entrée, accesseurs, structure à un champ |
| 8C09EE10 | 7 | 7 | 47 | 7 | ordre des déclarations, accesseurs, structure à un champ ; le pointeur source est attribué en dernier |
| 8C118EF0 | 8 | 8 | 49 | 8 | ordre des déclarations, pas constant, aides inline, structure à un champ ; le pas prend le dernier registre |
| 8C119140 | 8 | 8 | 25 | 8 | mêmes formes que 8C118EF0 |
| 8C198E88 | 8 | 8 | 21 | 8 | calcul de z, aides inline, drapeaux en locale, structure à un champ |
| 8C087E68 | 8 | 8 | 27 | 8 | étapes du calcul, place des locales, structure à un champ ; la constante 60 reste en r4 |
| 8C19962C | 9 | 9 | 24 | 9 | place des locales, accesseurs, aides inline, structure à un champ |
| 8C0931C0 | 10 | 10 | 13 | 10 | rotation en étapes, copies, accesseurs, structure à un champ |
| 8C1188F0 | 12 | 12 | 18 | 12 | place du pragma (P8.2301), ordre des locales, types, structure à un champ |
| 8C043774 | 14 | 14 | 3 | 14 | tableau dans une structure à operator[], constructeur du mot nul |
| 8C09ED28 | 14 | 14 | 26 | 14 | r3ide (P8.2306), accesseurs, pointeurs, types, structure à un champ |
| 8C09A294 | 14 | 14 | 0 | 14 | pas reprise : 0 octet seulement avec des pragmas interdits |
| 8C173400 | 15 | 15 | 16 | 15 | accesseurs, copies, ordre des paramètres du constructeur, structure à un champ |
| 8C105264 | 19 | 19 | 21 | 6 | fabrique et accesseur du résultat du new, ordre des locales ; char size donne 6 octets mais tronque la taille |
| 8C2159D0 | 20 | 20 | 4 | 20 | structure à un champ sur les quatre locales |
| 8C01E920 | 28 | 28 | 0 | – | pas reprise : pas d'idée neuve |
| 8C01EF50 | 28 | 28 | 0 | – | pas reprise : pas d'idée neuve |
| 8C01F4F0 | 28 | 28 | 0 | – | pas reprise : pas d'idée neuve |
| 8C016340 | 29 | 29 | 17 | 26 | place et type de diff et mode, structure à un champ ; short diff et long battle : 26 |
| 8C0CC604 | 30 | 30 | 20 | 30 | compteurs séparés, ordre des locales, structure à un champ |
| 8C0258B0 | 32 | 32 | 12 | 32 | ordre du calcul de l'interpolation, structure à un champ, référence |
| 8C1C9F14 | 38 | 38 | 50 | 30 | types et ordre du mot, accesseurs, aides ; hi <<= 8 puis `octet OU hi` : un seul extu.b de trop (76 octets, code décalé) ; plafond atteint |
| 8C0BFBC8 | 38 | 38 | 6 | 38 | indice relu ou par accesseur, aide inline, modèle en locale |
| 8C04B924 | 41 | 41 | 12 | 40 | copies, accesseurs, structure à un champ |
| 8C1B4E78 | 46 | 46 | 11 | 46 | position hors de la boucle, aide du décalage, structure à un champ |
| 8C0475C4 | 47 | 47 | 15 | 47 | undo_atk_status et undo_def_status écrites sur place : 4 octets (mov.l / mov inversés), non gardé |
| 8C05F2A0 | 102 | 102 | 23 | 102 | accès direct ou par accesseur aux trois tableaux, copies par pointeur |
| 8C206E48 | 132 | 132 | 16 | 109 | compteurs séparés, pointeur sur le tampon, aides inline du masque ; corps dans une aide : 120 |
| 8C17A2FC | 143 | 143 | 24 | 21 | boucles d'un tour, switch (71), pointeur sur owner ; signed char step donne 21 octets mais tronque la valeur |
| 8C026984 | 186 | 186 | 9 | 121 | types de i, aide par élément, corps dans une aide inline ; signed char i : 45, une autre preuve cassée |
| 8C121E6C | 282 | 282 | 1 | 215 | corps entier dans une aide inline |
| 8C168D64 | 332 | 332 | 14 | 76 | treize écritures de l'aide qui rend 0 ; permute.py change le compteur de la boucle |

## 3. Impasses

- **Formes de `permute.py` écartées** : elles changent le sens. 8C105264 (6 octets, taille tronquée en `char`), 8C1957F4
  (1 octet, `(char)n`), 8C17A2FC (21 octets, `step` tronqué), 8C168D64 (76 octets, mauvais compteur de boucle).
- **8C1C9F14** : avec `hi <<= 8` puis `octet | hi`, il ne reste qu'un `extu.b` de trop. Plafond de 50 atteint.
- **8C0475C4** : 4 octets si deux aides sont recopiées sur place. Forme non gardée.
- **8C118EF0, 8C119140, 8C09EE10** : le pointeur source est toujours attribué en dernier.
- **8C026984** : le `bra ; nop` de la boucle reste.

## 4. Points à vérifier

- `unit_8C05F9CC` 8C0600D8 : la copie en `long` (P8.2325) change de type sans raison de sens. La source ne l'écrivait
  peut-être pas ainsi.
- `TBoss4Type3` : +0x440 à +0x518 est un tableau de trois `NodePoints` (72 octets). Les anciens champs `hand_points`,
  `cast_point`, `capture_pos` et `point_*` en sont des éléments. `symbols/class-fields.csv` n'est pas modifié.
- `TQuestThread`, `TObjPlayer_8C01E5C0` et `item` restent partielles.

## 5. Écarts aux consignes

- Sept formes de 8C140734 ont été lancées deux fois : le premier essai cherchait un mauvais symbole. Elles comptent une fois.
- Des variantes de 8C168A54 et 8C1D74F8 ont aussi été relancées après une sortie perdue, sans être recomptées.
- `permute.py` tournait avec `--jobs 2`, sur trois fonctions à la fois.
- Les premiers lancements de `permute.py` ont planté sans rien chercher. Ils ont été refaits.
- Aucune fonction ne dépasse 50 variantes.

## 6. Auto-contrôle

Graine 2026 : 20 fonctions tirées parmi les 50. L'écart avant est recalculé sur la version de départ, l'écart après sur
la version actuelle. Résultat : 20 sur 20 conformes aux tableaux.
