# Phase 71, lot 4 : TChallenge (clé de P8.425), TObjBoss1MokoHill_SoloM, TWindowHelpItem, TObjEneDarkGunner

## Point d'étape

- Travail terminé pour cette séance. 19 fonctions prouvées (5 reprises, 14 neuves).
- Clé de P8.425 : **pas levée**, mais avancée (P8.557) : le `and` par littéral vient d'un inline
  `x & 0xFFFF` utilisé deux fois ; il reste 13 octets (r13 et r14 échangés).

| Unité | Avant | Ajoutées | Après | Fichier |
|---|---|---|---|---|
| `TChallenge` | 35/47 | 3 | 38/47 | `tests/mwshc/units/TChallenge.cpp` |
| `TObjBoss1MokoHill_SoloM` | 16/24 | 0 | 16/24 | (non modifié) |
| `TWindowHelpItem` | 22/39 | 2 | 24/39 | `tests/mwshc/units/TWindowHelpItem.cpp` |
| `TObjEneDarkGunner` (neuve) | 9/34 | 14 | 23/34 | `tests/mwshc/units/TObjEneDarkGunner.cpp` (créé) |

Identifiants docs/45 : P8.555 à P8.558 (neufs) ; notes ajoutées à P8.326, P8.425, P8.426.

## TChallenge

- **8C24346C** `TChallenge::create_floor_windows` : l'image met `sts.l pr` avant le premier littéral,
  signe que r4 passe tel quel à la première appelée (P2.25). `cmode_spawn_tombstones` reçoit donc
  `this` (sans le lire) : prototype `extern "C" void cmode_spawn_tombstones(TChallenge *self)`.
  Hypothèse : l'appelée est peut-être une méthode ; sa preuve (8C2434B8) ne change pas.
- **8C243A78** `cmode_check_saved_record` : `return !char_file_part2 ? 0 : cmode_validate_saved_record(…);`
  (P8.555).
- **8C2443E4** `cmode_mark_retry_closed` : `switch (cmode.retry_closed) { case 0: … = 1; }` dans le
  `if (challenge_active())` (P8.555). Le ternaire `x ? (void)0 : (void)(x = 1)` ne correspond qu'à
  `-O2`.
- **Clé de P8.425** (8C2438C4, 8C243900, 8C24397C, 8C244410, et dépliée dans 8C243AA4, 8C243FBC,
  8C244134) : environ 70 formes essayées, sur fichiers d'essai. Résultats :
  - À `-O4`, le `exts.w` conservé et le `and` par littéral n'apparaissent qu'avec
    `inline long lo16l(long x) { return x & 0xFFFF; }` utilisé **deux fois** (clé et résultat).
    Écrit en clair, ou utilisé une seule fois : `extu.w`. Dans la boucle de 8C243AA4, le littéral est
    sorti de la boucle et sert aux deux `and` : deux masques dans la source.
  - Reste : r13/r14 échangés (13 octets). Essayé sans effet : ordre et types des locales (P8.406),
    copie locale de `v`, `short` intermédiaire, inline à deux paramètres (deux ordres), inline de
    décalage `hi16`, ternaire, `switch` de 4 à 12, affectation dans l'appel, `register`, `v ^ key`,
    `% 0x10000`, champ de bits, prototype `count_set_bits(unsigned short)`.
  - Erreur de méthode corrigée en cours de lot : les premiers essais tournaient sans `@flags -O4`
    (défaut `-O2`). À `-O2`, `long mask = 0xFFFF` donne le `and` et une forme `short key` arrive à
    4 octets ; mais le fichier entier à `-O2` ne garde que 23/36 preuves : ce n'est pas son niveau.
  - `tools/permute.py` : 8C2438C4 forme `-O4` à inline, 3 753 essais, 16 → 13 octets ; formes `-O2`,
    3 893 essais (4 octets, sans gain) et 3 928 essais (51 → 21).
  - La forme à 13 octets est notée en commentaire au-dessus de 8C2438C4 ; le fichier garde l'ancienne
    forme sans `@addr`.
- Non tentées : 8C243C0C, 8C243DB0 (sans la clé, mais grosses).

## TWindowHelpItem

- **8C1D79D4** `mag_lines_done` et **8C1D7E7C** `compare_item_is_equipped` : `return (f & 8) ? 1 : 0;`
  au lieu de `!= 0` (P8.556). Les deux observations à pragma `opt_propagation` de la phase 70 sont
  levées en source ordinaire.
- 8C1D63AC `set_equipped_item` (8 octets) : trois formes de plus (`(unsigned long)-1`, affectation
  dans la condition, constante dans une locale) : aucun gain. L'image compare par un registre et
  range l'identifiant dans le délai du branchement.
- Non tentées : `refresh` et les pages de statistiques (grosses).

## TObjBoss1MokoHill_SoloM

- Non repris dans cette séance (le temps est allé à la clé de P8.425). Pistes de la phase 70
  inchangées (docs/173-units-67-lot4.md).

## TObjEneDarkGunner (neuve)

- Fichier créé, écrit d'après le désassemblage. Disposition : drapeaux d'entité +0x34, position +0x3C,
  apparition +0x54, angle +0x68, motion +0xF0, phase +0x30A, centre +0x324, PV +0x330, attente
  +0x356, minuteur +0x358, PV précédents +0x35A, phases +0x390/+0x398/+0x39C, drapeaux propres
  +0x3A4, minuteur d'alerte +0x3B8, pièce attachée +0x3D0, fondu +0x424 (vptr en +0x14), centre
  +0x444.
- Prouvées : 8C079588, 8C079AE0, 8C079B38, 8C07A4C0, 8C07A774, 8C07AB4C, 8C07ACA4, 8C07ACB8, 8C07AD00,
  8C07AF64, 8C07B088, 8C07B0D8, 8C07B200, 8C07B334.
- Formes : les états (`switch (ai_state)`, `case 0` qui tombe dans `case 1`, `case -1` en dernier,
  P8.558) ; `dispatch_phase` a `case 4` avant `case 3`. Les demandes de phase sont écrites en clair
  dans `request_move` et `request_phase_by_home_distance` : ces deux fonctions sont dépliées dans les
  états (définies plus haut, P8.420), et un inline imbriqué ne l'est plus (appel gardé). Le fondu se
  lit par un pointeur local (`DgFade *f = &g->fade`). `get_enemy_by_id(unsigned short)`.
- Non tentées : constructeur 8C0790B4, destructeur 8C0793B4, `load_assets` 8C079460, 8C079610,
  `state_move` 8C079B88, `state_cast_thunder` 8C07A020, `state_flinch` 8C07A538, 8C07A860, 8C07ABD8,
  8C07AE2C, 8C07B34C.

## Vérifications

- `tools/run_proofs.sh` sur les trois fichiers modifiés et le fichier de SoloM : 0 échec.
- Suite complète : 1 182 fichiers, 0 échec (10 393 fonctions recompilées identiques).
- `check_proofs_symbols.py -v` : 0 contradiction. Huit lignes « À RELIRE » préexistantes, hors de ce
  lot (TObjSoloPlayWin, TAdHunLicence, TObjTailsTailsMove, TObjDeadListWin, TObjCMCheck).

## Auto-contrôle (graine 2026)

- Les 19 `@addr` du lot (moins de 20), tirés dans l'ordre de `random.Random(2026).sample` et relus :
  **19/19 conformes** (MATCH dans leur fichier, tag cohérent avec le nom de `functions.csv`).
  8C24346C porte le tag de méthode `create_floor_windows` (nom CSV `cmode_create_floor_windows`),
  comme les autres méthodes du fichier.
