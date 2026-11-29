# Phase 81, lot 5 : TWindowChat (complète), TWindowHelpItem, TObjEneDarkGunner

_2026-11-29. Sous-agent du lot 5 de la phase 81 (spec `specs/080-units-100/`, consigne
`docs/agents/common.txt`). Worktree `../wt/p81-5`, branche `phase81-units-5`._

## Bilan

| Unité | Avant | Ajoutées | Après | Fichier |
|---|---:|---:|---:|---|
| `TWindowChat` | 10/16 | +6 | **16/16** (`@unit`) | `tests/mwshc/units/TWindowChat.cpp` |
| `TWindowHelpItem` | 28/39 | +6 | 34/39 | `tests/mwshc/units/TWindowHelpItem.cpp` |
| `TObjEneDarkGunner` | 23/34 | +2 | 25/34 | `tests/mwshc/units/TObjEneDarkGunner.cpp` |
| `TWindowKeyBoardBase` | 57/65 | 0 | 57/65 | `tests/mwshc/units/TWindowKeyBoardBase.cpp` (8C1E2A2C : 211 → 43 octets) |
| `TItem` | 78/84 | 0 | 78/84 | non modifié |
| `gap_8C0C526C` | 23/28 | 0 | 23/28 | non modifié |
| `TWindowMenu` | 32/36 | 0 | 32/36 | non modifié |
| `TObjBoss1MokoHill_SoloM` | 16/24 | 0 | 16/24 | non repris |

Total : **+14 fonctions prouvées**, une unité complète. Patterns : P8.1420 à P8.1425 (docs/45).
`symbols/proofs.csv` n'est pas mis à jour (consigne).

## TWindowChat (complète)

Les six fonctions jamais tentées correspondent au premier essai :

- 8C1DD0D4 destructeur : verrou de fenêtre rendu si la saisie est ouverte (bit 0x40, sans le bit 2),
  bit 0x20 de `window_ctrl` effacé, fenêtres filles détruites (symboles, mots : bit 0 ; claviers :
  `TWindowBase_close_and_destroy`).
- 8C1DD234 `open_input_mode` : `switch` sur `input_mode` (`char` : l'image fait `exts.b`) ; clavier
  logiciel (`new TWindowKeyBoardSoft`, 0x74), choix de mots (`new TWindowDD`, 0x108), chat à symboles
  (`new TWindowChatSymbolCtrl`, 0x28) ; clavier commun en y = 363 ou 227, `rect_anim_frames = 3` si le
  bit 4 est posé, sinon `TWindowBase_snap_rect`.
- 8C1DD370 `handle_input` : bouton 0x200 sans le modificateur choisi par `char_options_has_flag(2)`
  (0x20000 ou 0x10000) ; condition `!(hard & 0x100) || ((f & 0x240) && press & 0x200)` puis la même
  condition pour `reset_input` (l'image teste deux fois) ; 0x400 sans texte : mode suivant modulo 3.
- 8C1DD51C `update_input` : aide inline `finish_input()` (méthode de la classe) dépliée trois fois.
- 8C1DD70C `handle_shortcut_keys` : huit raccourcis (0 à 3 sans modificateur, 4 à 7 avec).
- 8C1DD898 `close` : `close_input_windows` (défini plus haut dans le fichier) est déplié à `-O4`
  (P8.420) ; aide inline `main_menu_open()` (forme de `TWindowCtrl.cpp`).

Changements de types : `input_mode` passe de `unsigned char` à `char` ; `window_key_board_soft` et
`window_dd` prennent leurs classes ; `TWindowKeyBoardBase::rect_anim_frames` (+0x58) déclaré.

## TWindowHelpItem (34/39)

Prouvées :

- 8C1D6794 `show_weapon_stats_page` : forme de `show_armor_stats_page`, trois exigences (req0, req2,
  req3 ; v = 172, 192, 212). Premier essai.
- 8C1D6CFC `fill_armor_stats` : locales en tête dans l'ordre des registres (`a, d, b, e, c, f`,
  P8.406) et lectures `q[0], q[3], q[1], q[4], q[2], q[5]` dans l'ordre d'usage (40 → 8 → 0 octets).
- 8C1D7278 `show_resist_lines` : premier essai (champs +0x1CA à +0x1D2 du joueur, t0 t1 t2 t4 t3).
- 8C1D78A4 `refresh_mag_page` : `parts` relu à chaque ligne (pas de `q` local), locales en tête
  `total, n, g, done`, `sum++` avant l'appel virtuel (P8.1422), test final `if (sum != total->count)`.
  La jauge est une partie à vtable en +4 (`GaugePart : PartFlags`, slot 3 = +0x14).
- 8C1D7704 `fill_mag_stats` (rend `long`) : `b` déclaré avant `n` (même registre r13), test
  `n->value < (short)(v / 100)` (P8.1424).
- 8C1D64CC `refresh` : quatre tables `static` de pointeurs de membres (P8.1420), lectures avant les
  écritures de `help_flags` (P8.1421, ordre trouvé par `permute.py` sous pragma puis réécrit en forme
  ordinaire).

Quasi-correspondance nouvelle (sans `@addr`) : 8C1D74F8 `show_mag_stats_page`, 10 octets (registres de
la première ligne de niveau : image n = r11, g = r12). Formes essayées : `parts` relu par ligne,
blocs à locales propres (4 ordres), déclarations en tête (5 ordres), ordre des lectures de la ligne 4.
`permute.py` : 4 octets sous `opt_propagation off` + `opt_strength_reduction off` (non retenu,
P8.326).

Restent : 8C1D63AC, 8C1D6438 (8 octets, connus ; essais `0xFFFFFFFF == id`, test du champ, `-1 ==`
champ : sans gain), 8C1D7A7C, 8C1D7BFC (connus).

## TObjEneDarkGunner (25/34)

- 8C07ABD8 `dark_gunner_spawn_hamon_ripples` : tableau local initialisé `offs[4][2]` déclaré avant
  `DgVec3 p` (adresses de pile, P8.1321), `new TEneEffHamon(f, &p, a, b)` : le flottant est évalué
  en dernier, donc déclaré en tête (P8.821 confirmé sur un constructeur).
- 8C07AE2C `update_attach_points` : balancement (vitesse -0.98/9, hauteur bornée à 0..9 par ternaire
  imbriqué, P8.148), `njPushMatrix(_nj_unit_matrix_)`, `njRotateZ` (+0x68) puis `njRotateY` (+0x64),
  `njCalcPoint` de la pièce et, en phase 2, de quatre mains (`static DgVec3 hand_offsets[4]`).
  Premier essai.

Quasi-correspondance nouvelle : 8C079460 `load_assets`, 6 octets (r1/r3 de la première copie
`dark_gunner_object0 = m->entry->object`). La réserve de chaînes est reproduite par
`dark_gunner_pool_prefix` (20 chaînes de 8C309640, le fichier PVM à +0x1A7 : le décalage est
juste). Le chargeur BML a six paramètres (deux sur la pile). Formes essayées : temporaire locale,
pointeur d'entrée local, `(*m).entry[0]`, champ `void *`. `permute.py` : correspondance seulement
sous `#pragma opt_propagation off` (non retenue).

Non tentées : constructeur 8C0790B4, destructeur 8C0793B4 (le fichier modélise l'ennemi en
structure C ; le destructeur demande une classe à vptr en +0x18, base 8C0C272C et membre de fondu à
destructeur 8C0FC36C), 8C079610, 8C079B88, 8C07A020, 8C07A538, 8C07A860, 8C07B34C.

## Impasses des unités proches de la fin

- **TItem 8C073B98** `update_pickup` (6 octets : champ dans r0, masque dans r3) : `& 0x08000000U`,
  copie locale, `if (…) {} else`, `(unsigned long)` du masque, `(long)` du champ, quatre aides inline
  (masque, booléen, paramètre) : 6 ou 177 octets.
- **gap_8C0C526C 8C0C5648** (et les quatre autres angles) : six formes nouvelles (`int` ou `unsigned
  int`, `typedef` de 16 bits, `& 0xFFFF` dans une locale `long`) sur les trois compilateurs (18
  essais) : aucune n'émet `and lit(0xFFFF)` pour le premier angle.
- **TWindowMenu 8C1579C0** `disable_item` (21 octets) : neuf formes (copie `long` de l'indice,
  pointeurs locaux des deux tableaux dans les deux ordres, couleur en locale, pointeur d'entrée
  local) : 21 à 40 octets. L'image étend l'indice après les deux lectures de tableaux.
- **TWindowKeyBoardBase 8C1E2A2C** `commit_conversion` : 211 → 43 octets (compteur mort `n++`,
  P8.1423 ; pointeurs `unsigned short *` ; boucle de comptage `for (d = str; *d; n++) d++;`). Reste
  le caractère brut (P8.1425). 8C1E261C : douze formes (types, `& 0xFF`, aides inline) sans gain.

## permute.py (5 lancements, `--jobs 2 --max-minutes 3`)

| Fonction | Essais | Résultat |
|---|---:|---|
| 8C1E2A2C `commit_conversion` | 3 002 | 16 octets, sous `opt_common_subs off` + `char v` (sémantique fausse) |
| 8C1E261C `reading_has_voicing_marks` | 2 943 | 43 octets (variante fausse) |
| 8C1D74F8 `show_mag_stats_page` | 3 000 | 4 octets sous pragma |
| 8C1D64CC `refresh` | 220 | correspondance sous pragma ; forme ordinaire déduite et prouvée (P8.1421) |
| 8C079460 `load_assets` | 2 917 | correspondance sous `opt_propagation off` seulement |

## Points à vérifier par l'agent principal

- `TEneEffHamon` est déclaré `(float f, DgVec3 *pos, long a, long b)` dans `TObjEneDarkGunner.cpp`
  (ordre d'évaluation, P8.821) alors que `TEneEffHamon.cpp` prouve le nom décoré `FP5Vec3fllf`. L'ABI
  est la même (flottant en fr4) ; à harmoniser dans `symbols/signatures.csv` si besoin.
- Noms de champs nouveaux, propres aux fichiers de test (non versés dans `symbols/`) :
  `MagStats::level_def/pow/dex/mind` (+4 à +0xA, ordre supposé d'après les quatre lignes de la page,
  probable), `HelpStats::stat_02/stat_0C`, `HelpPlayer::res_1CA…res_1D2`, `WindowPart::count` (+0x1C),
  `TObjEneDarkGunner::bob_height/bob_speed/hand_pos/angle_y/ripple_y_offset`.
- `TWindowChat::input_mode` est un `char` (l'image fait `exts.b` dans les deux `switch`).
- Deux quasi-correspondances nouvelles sans `@addr` (8C1D74F8, 8C079460), une meilleure
  (8C1E2A2C) : formes gardées dans les fichiers.

## Auto-contrôle (graine 2026)

Vingt éléments tirés au hasard (graine 2026) parmi les 25 affirmations vérifiables de ce document
(14 preuves, 5 quasi-correspondances ou impasses avec écart, 6 types ou champs), relus contre le code
et recompilés (`random.Random(2026).sample`) : **20/20** conformes. Contrôles : `tools/run_proofs.sh`
complet 1 229/1 229 fichiers, 0 échec (13 105 fonctions recompilées) ; `check_proofs_symbols.py -v` :
0 contradiction.

Usage : environ 160 appels d'outils.
