# Phase 86, lot 4 : TObjPlayer (8C01E5C0), TObjAction (8C043774), TNpcPlayer

Lot de grosses fonctions jamais tentées (brief `lot4.txt`). Compilateur `r3ide`, `-O4`.
Aucun nom ni type tiré des dumps (joueur et PNJ : dumps patchés). Aucun pragma `opt_*`.
TObjPlayer garde `auto_inline off` + `inline_depth(2)` (P8.1060). Le travail a été interrompu
une fois par la limite d'usage, puis repris (état vérifié par `git diff` : rien de perdu).

## Bilan par unité

| Unité | Avant | Après | Prouvées (octets) | Proches nouvelles |
|---|---|---|---|---|
| TObjPlayer (8C01E5C0) | 385/419 | 385/419 | 0 | 1 (`battle_rules_apply_to_players`) |
| TObjAction (8C043774) | 78/92 | 78/92 | 0 | 1 (`take_physical_damage`) |
| TNpcPlayer | 56/67 | 57/67 | 1 (1 820, `TNpcPlayer_navigate_to_anchor`) | 0 |

Total : 1 fonction, 1 820 octets (taille compilée, pool compris ; 1 476 selon functions.csv).
Aucune unité n'est complète.

### TNpcPlayer (`tests/mwshc/units/TNpcPlayer.cpp`)

- 8C10E1E8 `TNpcPlayer_navigate_to_anchor` : prouvée. Treize `Vec3f` locales déclarées en tête dans
  l'ordre de la pile (la première à l'adresse la plus haute, P8.30/P8.1462 : milieu, impact, sortie,
  direction, normale, gabarit, segment, puis les vecteurs des branches). Le dernier bloc (`else` de
  `ai_flags & 2`) finit par un `return;` redondant : sans lui, une écriture passe dans le délai du
  `bra` (P8.1640, nouveau). Champs ajoutés d'après le code : `nav_frames` (+0x94, borné à 100),
  `bypass_dir` (+0x98), `bypass` (+0xA4). Gabarit `npc_detour_point_a` (8C31B520,
  `npc_detour_point_table[0]` de globals.csv).
- 8C110E3C `TNpcPlayer_set_mode` (proche, inchangée). Essai borné de la piste P8.1605 (une
  vingtaine de formes) :
  - `switch (*(unsigned long *)&n->ai_mode)` : même taille (256), mais le champ est relu au lieu de
    r5 (171 octets d'écart) ;
  - `case 16:` dans le `switch` (param. `unsigned long` ou `long`, avec ou sans cas vides 3..7,
    `default: break;`, cas 16 en tête) : table 0..16 (276 à 284 octets) ;
  - `if (m == 16)` après le `switch` : 208 à 224 octets ;
  - sans les cas vides : pas de table.
  Dans l'image, les valeurs négatives (`cmp/pz`) vont à la fin et non au `default` : aucune forme
  essayée ne le reproduit. Source d'origine restaurée, commentaire `near` complété.

### TObjPlayer (`tests/mwshc/units/TObjPlayer_8C01E5C0.cpp`)

- 8C02B2D8 `battle_rules_apply_to_players` : proche (1 324 octets contre 1 344). Trouvé :
  - `switch` à un seul cas pour les modes testés par `bt ; bra ; nop` + pool (arme/armure, mag,
    outil, réapparition, remplacement du personnage, arme lâchée, disque de technique) ; `if` pour
    ceux testés par `bf` (P8.1641) ;
  - `if (enabled == 1) { … } else { return; }` reproduit le `bra` mort de l'image (P8.1642) ;
  - `(unsigned char)battle_rules_get_enabled(r)` : l'unité déclare `signed char` (exigé par
    8C02B2A4 `is_battle_mode`, `exts.b`) alors que cet appel fait `extu.b` ;
  - pointeur local `unsigned char *r = battle_rules;` (r9 dans l'image ; sans locale, l'adresse
    n'est jamais sortie de la boucle, même pour un objet de type structure) ;
  - `BattleStatus` (+0x6DC, vies en tête) au lieu de `unsigned char[8]`, pour éviter la sortie de
    `p + 0x6DC` ; `sonar_count` (+0x750) ;
  - retrait des quatre états recopié en aide inline (`remove_status`, forme de 8C029E24 mais
    `base * -mult` pour l'attaque, et sans pointeur `m`) ; réanimation inline (`revive_player`).
  Reste l'allocation des registres conservés : image p r14, 0xBC8 r13, 0x3BC r12, j r11, i r10,
  règles r9, 0x2E8 r8 ; ici i r14, règles r13, p r12. Essais : 24 ordres de déclaration (aucun
  effet), types de `i` (`int`, `short`, `unsigned`), `p`/`i` dans la boucle, initialiseurs. Le
  retrait des états diffère par contrecoup (temporaires en r9/r10 libres ici).
  permute.py 3 min : 405 octets (variantes sans intérêt, non retenues).
- Constructeurs 8C01E920, 8C01EF50, 8C01F4F0 : analysés, non écrits (impasse d'usage). Ce sont de
  vrais constructeurs C++ (`this` gardé en pile, P3.5) sur la base `TObjAction` (8C043774). Ils
  demandent de dériver `TObjPlayer` de `TObjAction` dans cette unité et une quarantaine de membres
  à constructeur (inline ou non). L'ordre des écritures n'est pas celui des adresses (+0x3B0,
  +0x3CC, tableau +0x3DC, puis `player_tech_state_init(+0x3BC)`) : le découpage en membres n'est
  pas évident. Le constructeur de base lui-même reste proche (14 octets, phase 84).

### TObjAction (`tests/mwshc/units/TObjAction_8C043774.cpp`)

- 8C0477B8 `take_physical_damage` : proche, même taille que l'image (1 524 octets ; 155 octets
  d'écart, tous de registres). Trouvé :
  - `struct ElemBonus { unsigned char kind; signed char pct; } b_2FC[3]` (P8.1643) ;
    `(unsigned char)kind == k` (double `extu.b`, P8.762) ;
  - `switch (attribute_flags)` à quatre cas pour les bonus et pour les particules ;
  - total nul : `if (total <= 0.0f) { flags |= 0x100; return 0.0f; }` en tête ;
  - critique (`r <= lck`) avant le coup normal ; d'abord `d = 0.0f` puis
    `show_damage_number(&p, (short)d)` si `d < 0` (l'image fait `ftrc` du zéro) ;
  - deux compteurs distincts (`i` scratch, `j` en r13) ; locales flottantes séparées (`atk` pour la
    somme des attributs).
  Reste : attaquant en r12 (image r10 ; les constantes 0x2000000 et 0x10D sorties de la boucle
  prennent r12/r11 dans l'image), `k` en fr14 au lieu de fr12, ordre d'un `fadd` de la somme.
  Essais : 24 ordres des locales entières, 24 ordres des flottantes (171 → 155 octets), attaquant
  pris directement dans le paramètre (r10 juste, mais les bases de la première boucle sont
  recalculées). permute.py 3 min : 145 octets (variante non retenue).
  Ajouts au modèle : virtuels +0x110..+0x148 (rang seulement), `on_damaged(long)` +0x14C,
  `on_damage_ratio(float)` +0x150 (P8.1602) ; `HitSphere::f_28` ; `TObjPlayer::pk_mode` (+0x7B0).
- 8C047E80 `receive_attack` (3 276), 8C048F80 `receive_player_attack` (4 566) : non tentées (usage).
  8C04A718 : fragment, non compilable seul.

## permute.py

Deux lancements (`--jobs 2 --max-minutes 3`) : 8C02B2D8 (→ 405 octets), 8C0477B8 (155 → 145).
Aucune correspondance, rien de retenu.

## Patterns (docs/45)

P8.1640 (prouvé), P8.1641, P8.1642, P8.1643 (essais sur des proches) ajoutés. Aucun modifié.

## Points à vérifier par l'agent principal

- `symbols/proofs.csv` non mis à jour (consigne) : nouvelle `@confirms` 8C10E1E8.
- Noms de champs nouveaux (code seul) : TNpcPlayer `nav_frames` +0x94, `bypass_dir` +0x98,
  `bypass` +0xA4 ; TObjPlayer `sonar_count` +0x750, `BattleStatus::lives` +0x6DC ; TObjAction
  `ElemBonus` +0x2FC, `HitSphere::f_28`.
- `player_battle_status_reset` / `_consume_counter` prennent `BattleStatus *` dans l'unité
  TObjPlayer ; `TPlyItem::remove_items_of_type/_kind` déclarées comme méthodes (mangling de
  TPlyItem.cpp).
- `battle_rules_get_enabled` : `signed char` dans TObjPlayer (8C02B2A4) contre `unsigned char` dans
  battle_rules.cpp ; 8C02B2D8 passe par un transtypage. À trancher au niveau des signatures.
- Contrôles : `tools/run_proofs.sh` complet 1 291/1 291, 0 échec ;
  `check_proofs_symbols.py -v` : 0 contradiction.

## Auto-contrôle (graine 2026)

25 éléments (statuts MATCH/near, champs et types nouveaux, `@confirms`, pragmas, sections de
docs/45, comptes des fichiers), 20 tirés par `random.seed(2026)`, relus par script contre les
sources et `mw_compare` : 20/20 conformes.
