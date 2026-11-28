# Phase 73, lot 2 : TItemWeapon, TObjEneDubchik, TWindowKeyBoardBase

Sous-agent du lot 2 (worktree `../wt/p73-2`, branche `phase73-units-2`). Compilateur `r3ide`, `-O4`.
Point d'étape : travail arrêté pour l'usage. Aucune unité complétée. `TObjEneDubchik` n'est pas repris.

## 1. Bilan par unité

| Unité | Avant | Après | Nouvelles | Fichier |
|---|---|---|---|---|
| `TItemWeapon` (8C0756F4-8C077B6C) | 52/58 | **54/58** | 2 (600 octets) | `tests/mwshc/units/TItemWeapon.cpp` (`@unit-partial`) |
| `TObjEneDubchik` (8C0CDCF0-8C0D056C) | 20/28 | 20/28 | 0 | inchangé |
| `TWindowKeyBoardBase` (8C1E1490-8C1E3E50) | 12/65 | **52/65** | 40 (5 150 octets) | `tests/mwshc/units/TWindowKeyBoardBase.cpp` (neuf, `@unit-partial`) |

Total : 42 fonctions nouvelles, 5 750 octets.

### TItemWeapon

- 8C0756F4 (constructeur) et 8C075F48 (`get_item_data`) : la boucle de copie des trois paires
  correspond avec un alias `char *p = (char *)item;` pris avant la boucle (P8.680). C'est la forme
  ordinaire de la correspondance sous `opt_loop_invariants off` de la phase 72.
- 8C076E50 : 474 → 389 octets. `count()` à deux retours (`if (…) return 0; return c;`) donne la forme
  `bra ; mov #0,r0 / mov r1,r0` de l'image ; le test `if (h)` remis dans l'ordre de l'image. Reste :
  la liste en deux registres (r11 devient l'entrée, r12 garde la liste). Le nouveau `count()` ne casse
  aucune autre fonction (43/43). `TItem.cpp` n'est pas touché.
- 8C076948 : toujours 35 octets (voir §2).
- `fire_shot` 8C076A54 (840) et `add_segment` 8C077880 (576, interpolation flottante de deux segments
  sur la pile) : non tentés, faute d'usage.

### TObjEneDubchik

- Non repris (usage consacré à l'unité neuve, plus rentable). Les huit manques de la phase 72 restent :
  8C0CDCF0, 8C0CE0CC, 8C0CE94C, 8C0CEB90, 8C0CEDC4, 8C0CF0A8, 8C0CF6C4, 8C0CF9A8.

### TWindowKeyBoardBase

- Classe sur `TWindowBase` (0xC0 octets) ; les deux zones de texte sont des membres de classe
  `TextInput` à constructeur (8C04BF50) et destructeur (8C04BF6C) : le constructeur et le destructeur
  de l'unité correspondent tels quels (construction et destruction des membres implicites).
- Le nom de classe est une chaîne du fichier (`const char *TWindowKeyBoardBase_name =
  "TWindowKeyBoardBase";`) : le pool 8C33700C commence par elle, `" > "` est à +20 et `" "` à +24
  (`insert_player_name`, P1.7).
- Boucles de candidats (suivant, précédent), choix hiragana / katakana et segment précédent : méthodes
  inline de la classe (P8.687).
- Prouvées (40) : constructeur, destructeur, rendu, dessin du texte, texte Shift-JIS, curseur, début de
  conversion, test de place, recherche de candidat, mise en place, modes de saisie (4), remise à zéro,
  `has_text`, `is_converting`, taille du tampon, export, effacement, texte initial, nom du joueur,
  Entrée, Espace, espace, conversion, Échap, retour arrière, Suppr, flèches (2), conversion suivante et
  précédente, F6, F7, Début, Fin, conversion, bascule kana, annulation.
- Manquent (13, 2 946 octets) : 8C1E1938 (31 octets d'écart), 8C1E1B68, 8C1E1E3C, 8C1E1F08, 8C1E1FD4,
  8C1E2138, 8C1E21E8, 8C1E2284, 8C1E2334, 8C1E23AC, 8C1E261C, 8C1E2A2C, 8C1E2B7C (formes les plus
  proches dans le fichier, sans `@addr`).
- Déjà prouvées ailleurs (12, non dupliquées) : `run_task`, F1 à F5, F8 à F12, talons.

## 2. Impasses et formes essayées

- **8C076948** `apply_special_in_range` (35 octets) : l'image calcule `fr4` (puissance) avant
  l'argument de pile. Essais : signature du slot 58 avec le flottant en dernier, `short kind`, `short
  sphere`, `TObjPlayer *`, locale `float` après le type, pointeur sur la table, porteur en locale,
  locales en tête dans l'ordre des registres. Aucun gain.
- **8C076E50** (389 octets) : deux variables de liste (copie propagée), aide inline à paramètre
  (559 octets), `last()` inline (557), locales en tête (sans effet).
- **8C1E1E3C / 8C1E1F08 / 8C1E1FD4** (boucle de candidats ajustés) : la disposition de l'image (test de
  place en bas, échec dans la boucle) vient de `while (!segment_fits(a, b)) { next; i++; if (i > n)
  { échec; return; } }` ; restent `this` en r11 et le compte en deux registres (r13 pour la borne, r14
  pour `candidate_count`), et `cmp/ge` au lieu de `cmp/gt` (`n < i`, `!(i <= n)`, `continue` : sans
  effet). Copie `count` / `n` : propagée.
- **8C1E1938 / 8C1E261C** (caractère Shift-JIS) : l'image garde le caractère brut (`exts.b`) et refait
  `extu.w` à chaque usage ; mwshc garde l'extension en cache. Essais : 24 ordres de déclaration,
  transtypages `(unsigned short)`, `short`, masque en locale, aide inline `sjis_lead()` (pire :
  booléen matérialisé).
- **8C1E2334** `segment_remove` : l'image calcule `len + 3` deux fois (avance du pointeur, puis
  taille) ; quatre formes (affectation par indice, copie du premier octet, pointeur source sur le
  paramètre) : 82 à 97 octets.
- 8C1E1B68, 8C1E2138, 8C1E21E8, 8C1E2284, 8C1E23AC, 8C1E2A2C, 8C1E2B7C : premier jet seulement.

## 3. Patterns versés dans docs/45

P8.680 à P8.688 (plage réservée P8.680-P8.699), avec lignes d'index :

- P8.680 boucle de copie : alias `char *p` pris avant la boucle.
- P8.681 registres de travail : ordre des déclarations aussi pour r1..r7.
- P8.682 argument flottant calculé tôt : locale `float` en tête du bloc.
- P8.683 `return;` en fin de branche : `bra ; nop`.
- P8.684 test écrit par négation `!(a >= b)`.
- P8.685 octet signé masqué `c & 0xFF` (`exts.b ; extu.b`).
- P8.686 ordre des branches : test positif écrit en premier.
- P8.687 tableaux locaux des méthodes inline : ordre d'apparition, ordre inversé dans l'inline.
- P8.688 constantes non regroupées : soustractions en instructions séparées.

Confirmés sans nouvel identifiant : P8.420 / P8.574 (appelées définies après les appelants, sinon
dépliées : `segment_fits`, `seek_candidate` déplacées en fin de fichier) ; P8.30 (ordre des locales de
pile, `get_text_buffer_size`, `draw_texture`) ; P1.7 (pool de chaînes du fichier).

## 4. permute.py

| Fonction | Essais | Résultat |
|---|---|---|
| 8C076948 | 3 001 (169 s) | 35 → 30 octets, sans correspondance |
| 8C1E1938 | 2 930 (180 s) | 31 octets, aucun gain |

## 5. Points à vérifier par l'agent principal

- Noms : les méthodes portent des noms de travail (`TWindowKeyBoardBase::start_conversion`,
  `segment_fits`, `key_convert`, …) au lieu des `ime_*` et `keyboard_*` de `functions.csv`. Les
  adresses sont celles de `functions.csv` (lignes `@confirms`) ; `symbols/proofs.csv` n'est pas mis à
  jour.
- `this` des `ime_*` est bien un `TWindowKeyBoardBase` (champs +0x68..+0xBC, appelés depuis les touches).
- Champs : `+0x90` (`conversion_split` dans field-names.csv) est le curseur de la zone `+0x8C`, `+0x9C`
  sa longueur ; `+0xBC` (`default_input_mode`) est le mode de saisie courant.
- Les chaînes `str_sp_gt_sp` (8C337020) et `str_sp_7024` (8C337024) sont des littéraux du pool du
  fichier (base 8C33700C) ; globals.csv les nomme à part.
- `ime_voicing_codes` (8C336FEC) : nom de travail pour la table `u16` lue par 8C1E23AC (non prouvée).

## 6. Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 42 nouvelles (`random.seed(2026)`, `random.sample`), relues contre
`mw_compare.py` et `functions.csv` (adresse, taille, rôle) : **20/20** correspondent, adresses et rôles
conformes.

## 7. Vérifications

- `tools/run_proofs.sh` complet depuis le worktree : 1 194 fichiers, 0 échec (10 864 fonctions recompilées).
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction.
- Usage : environ 160 appels d'outils.
