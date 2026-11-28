# Phase 73, lot 4 : TObjEneDf2Bringer et TParticleAttract

Deux unités neuves (spec `specs/072-units-84/`, consigne `docs/agents/common.txt`). Compilateur
`r3ide`, `-O4`. Plage de patterns : P8.720 à P8.739 (quatre pris).

## Bilan

| Unité | Avant | Après | Fichier | État |
|---|---|---|---|---|
| `TObjEneDf2Bringer` (8C0F491C-8C0F74F4) | 7/37 | 32/37 | `tests/mwshc/units/TObjEneDf2Bringer.cpp` (25 fonctions) | `@unit-partial` |
| `TParticleAttract` (8C0A99BC-8C0AC244) | 7/26 | 26/26 | `tests/mwshc/units/TParticleAttract.cpp` (19 fonctions) | `@unit` complète |

Total : 44 fonctions nouvelles prouvées. `tools/run_proofs.sh` : 1 195 fichiers, 0 échec, 0 erreur
(10 866 fonctions recompilées). `check_proofs_symbols.py -v` : 0 contradiction.
`symbols/proofs.csv` n'est pas mis à jour (agent principal).

## TObjEneDf2Bringer (Chaos Bringer)

Classe fille de `TObjEneDD_ST` (vtable 8C273D94, 0x490 octets), sur le modèle de
`units/TObjEneBm3Fly.cpp` et `units/TObjEneDimedian.cpp`.

Prouvées (25) : `release_assets` 8C0F4C2C, `set_motion_speed` 8C0F4C8C, constructeur 8C0F4CAC,
`init_enemy_params` 8C0F4D30, destructeur 8C0F4FE8, `run_task` 8C0F50DC, `on_hit` 8C0F51DC,
`update_center_point` 8C0F523C, `arm_slash_hit_targets` 8C0F5288, `rush_hit_targets` 8C0F53A0,
`pick_target_in_range` 8C0F5520, `drain_players_tp` 8C0F55E8, `find_target` 8C0F56CC,
`target_attacker` 8C0F5710, `run_phase` 8C0F576C, états `start` 8C0F584C, `idle` 8C0F589C,
`appear` 8C0F5964, `lost_target_fade_out` 8C0F5C4C, `arm_slash` 8C0F65DC, `post_rush_pause`
8C0F68E4, `flinch` 8C0F6FD4, `dying` 8C0F70F4, `node_callback` 8C0F71F0, `render` 8C0F7278.

Faits établis par les correspondances :

- Membres : `TMaterialFadeColorAlpha` en +0x3E0 et `TMaterialFadeAlpha` en +0x3FC (membres de
  classe : leurs destructeurs sont appelés avec -1 par le destructeur), quatre `Vec3f` en +0x418,
  objet de dégâts `TObjEneDD_Damage` de 0xE8 octets, laser `TObjEneDf2Bringer_Eff_Laser` de 0x10C
  octets, liste d'entiers (`new` par `syMalloc_wrap`, `delete` direct : le destructeur 8C0F374C
  teste le pointeur lui-même).
- `rush_hit_targets` : le slot 25 (+0x6C) est `take_hit(src, long kind, HitInfo h)`, `h` étant une
  structure de 8 octets passée sur la pile (`{0, (float)fiche->iparam[0]}`), comme
  `TBoss3VoloptP01.cpp`. Le test `player_type == 1` passe par un prédicat inline (P7.31).
- `flinch` et `arm_slash` : `bra ; mov #1,r0` / `mov #0,r0` puis `tst` : aide inline
  `df2_bringer_check_drain` (passe à l'état 8 si `damage_count >= 5`), P7.24.
- `approach` (voir impasses) : l'aide inline `df2_bringer_track_target` rend le résultat dans r0
  au point de jonction.
- Corps des `switch (step)` : ordre 4, 3, 0, 5 dans le source (P7.13).
- Registres des locaux : le premier déclaré prend le registre sauvegardé le plus haut
  (`pick_target_in_range` : `id`, `i`, `n` ; `render` : `saved` puis `vis`).
- Bornes : `>= 60`, `>= 11` écrits tels quels donnent `cmp/ge` (P7.28).

### Impasses (5)

| Adresse | Fonction | Écart | Formes essayées |
|---|---|---|---|
| 8C0F5D8C | `state_approach` | 4 octets | Pointeur des fiches en r12 dans l'image, r13 ici. Locale déclarée dans le bloc, en tête du bloc, en tête de la fonction, avant ou après `target` ; `permute.py` 3 000 essais : 4 octets. Source gardée (`// near`). |
| 8C0F74F4 | `render_edit_mode` | 106 octets | P8.722 : l'image ajoute le +4 du champ à la base avant l'indice. Formes : champ de structure, `((long *)t)[k*4+1]`, `((long *)t + 1)[k*4]`, `k > 10` / `k >= 11`. `permute.py` 3 000 essais : 66 octets. Source gardée (`// near`). |
| 8C0F491C | `load_assets` (570) | non écrite | Boucle sur la table de points avec deux normalisations ; laissée faute de temps. |
| 8C0F601C | `state_rush` (1068) | non écrite | Booléen `bVar1` composé de quatre tests, trois sous-états ; laissée faute de temps. |
| 8C0F6A24 | `state_tp_drain` (1060) | non écrite | Laissée faute de temps. |

## TParticleAttract (unité complète)

L'unité couvre les trois particules du second tas, filles de `TParticle` (vtable 8C271234) :
`TParticleBallistic` (0xAC), `TParticleOrbit` (0xB4), `TParticleAttract` (0xA0). `operator new` et
`delete` passent par `alt_heap` (8C4EA2E4).

Prouvées ici (19) : constructeurs à 3 et à 5/6 paramètres des trois classes (8C0A99BC, 8C0A9C98,
8C0AAB44, 8C0AADE0, 8C0AB8BC, 8C0ABA64), `TParticle::TParticle` 8C0AB720, trois rendus (8C0AA020,
8C0AB0FC, 8C0ABC90), trois `run_task` (8C0AA3C8, 8C0AB1D0, 8C0ABEA8), trois tests de fin de vie
(8C0AAA0C, 8C0AB660, 8C0AC1C8), trois `create_with_params` (8C0AAAE0, 8C0AB6C4, 8C0AC244). Les sept
autres (trois destructeurs, `TParticle` 8C0AB874, trois `create`) sont prouvées dans
`alt_heap_objects.cpp` et `families_p12.cpp`.

Faits établis :

- Entrée de particule de 0x98 octets : dispersion +0x18, taille +0x24/+0x28, facteur +0x2C,
  rotation +0x30..+0x3C, durée de vie `long` +0x48/+0x4C, freinage +0x50, gravité +0x54, fondus
  +0x58/+0x5C, +0x60.. paramètres propres à chaque classe, pentes et bases de couleur +0x6C/+0x7C,
  octet de drapeaux +0x88 (1 durée = motion, 2 rebond au sol, 4 étirement, 8 retour, 0x10 image =
  vie, 0x20 seconde table de types +55, 0x40 face caméra).
- `create_with_params` : les `unsigned short` reçus en registre sont transmis sans `extu.w`,
  ceux lus sur la pile sont étendus.
- `fade_in_rate` s'écrit en ternaire (un seul `fmov` vers le champ), `fade_out_rate` par une locale.
- `spin_angle` est un `short` (`mov.w` sans `extu.w` dans `TParticleOrbit_run_task`) ;
  `anim_frame` est un `char` signé (`exts.b` avant la comparaison).
- Couleurs : aides inline de bornage et union ARGB (P8.723). Les tests de fin de vie sont appelés
  par les `run_task` : ils sont définis après eux dans le fichier (sinon mwshc les déplie, P4.35).
- Rendus : indice `effect_index + 55` (P8.721) et trois vecteurs copiés de 8C310138/44/50 pour la
  face caméra, locaux de pile dans l'ordre de déclaration (P8.30).

Aucune impasse.

## Patterns versés dans docs/45

- P8.720 Deux points locaux : tableau `Vec3f seg[2]`, adresse du second gardée entre les appels
  (prouvé, 8C0F65DC).
- P8.721 Indice + k non replié : locale `long k = i + k` (prouvé, 8C0AA020 ; forme `(T + 55)[i]`
  pour 8C0AB0FC et 8C0ABC90).
- P8.722 Champ +4 d'une table indexée : base + 4 puis indice (observé, non résolu, 8C0F74F4).
- P8.723 Composantes de couleur de particule : aides inline de bornage (prouvé, trois `run_task`).

Lignes d'index ajoutées après P8.644. Aucun pattern contredit.

## permute.py

Deux lancements (`--jobs 2 --max-minutes 3`) :

- 8C0F74F4 `render_edit_mode` : 106 → 66 octets en 3 000 essais (variantes sans intérêt : alias de
  `e`, cast `(char)`), pas de correspondance.
- 8C0F5D8C `state_approach` : 4 octets au départ et à la fin (3 000 essais).

## Points à vérifier par l'agent principal

- `@confirms` posés sur les 44 adresses prouvées (noms de `symbols/functions.csv` cohérents :
  `TParticleBallistic_ctor2`, `TParticleAttract_ctor2`, etc.).
- Types de champs qui diffèrent de `symbols/types/classes.h` : `TParticle::spin_angle` (`s16` et
  non `u16`), `TParticle::anim_frame` (`char` signé et non `u8`).
- `TObjEneDf2Bringer_render` 8C0F7278 est écrit en fonction `extern "C"` (comme
  `TObjEneBm3Fly_render`) ; les états, `run_phase`, `on_hit` aussi.
- Signature du slot 25 de `TObjEneDD_ST` : `(src, long kind, HitInfo h)` (déduite du code
  correspondant et cohérente avec `TBoss3VoloptP01.cpp`).
- `ParticleEntry` : noms de champs choisis selon l'usage de `TParticleAttract` ; l'Orbit et le
  Ballistic relisent les mêmes décalages pour d'autres rôles (vitesse +0x30/+0x34, rayon +0x60/+0x64).

## Auto-contrôle (graine 2026)

20 fonctions tirées au hasard parmi les 44 `@addr` des deux fichiers (`random.seed(2026)`,
`random.sample`) et relues : `mw_compare.py` rend MATCH et le nom de `symbols/functions.csv`
correspond à la fonction écrite pour les 20 (8C0F523C, 8C0F5288, 8C0AC244, 8C0AA020, 8C0F51DC,
8C0F68E4, 8C0AB0FC, 8C0A9C98, 8C0ABEA8, 8C0ABA64, 8C0AB6C4, 8C0F6FD4, 8C0F4C2C, 8C0F55E8, 8C0F4CAC,
8C0F4D30, 8C0F5710, 8C0ABC90, 8C0AAB44, 8C0AC1C8). Résultat : 20/20.

## Usage

Environ 230 appels d'outils, sans boucle d'essais massive (deux `permute.py` de 3 minutes).
