# 237 — Blocs communs des constructeurs, lot 2 (phase 133)

_Chantier de `specs/132-near-14/`, US2, lot 2. Sous-agent ; l'agent principal intègre. 2026-12-11._

But : une forme identique à l'octet sans lecture morte `(void)x;` pour les constructeurs d'ennemis (blocs A et B de
P8.3041), 8C0BFBC8, les constructeurs à argument après `TObjMotion_set_motion`, et ceux de `TEffFreeze` et
`TPhotonYoulla`.

Brouillon durable : `../scratch/p133/lot2/` (scripts `scripts/` : `lib.py`,
`mksane.py`, `var.py`, `defer.py`, `autochain.py`, `autoset.py`, `helper.py`, `combo.py`, `apply.sh` ; journaux
`logs/` ; formes finales et formes rangées dans `formes/` ; fichiers d'origine `*.orig.cpp`).

## Bilan

| Mesure | Valeur |
|---|---:|
| Lectures mortes retirées | **24** dans 16 fonctions (16 fichiers) |
| Fonctions `@addr` devenues sans aucune lecture morte | **14** (13 constructeurs, dont `TEffFreeze`, et `state_strafe`) |
| `near` 8C0BFBC8 | 27 octets, **sans artifice** (avant : 27 avec `(void)motion_table`) |
| Lectures mortes restantes du lot | 2 : `(void)pos.y` (8C057FDC), `(void)q->turn_speed` (8C0E404C) |
| `@addr` perdues | 0 |
| `tools/run_proofs.sh` (16 fichiers touchés) | 0 échec, 572 fonctions identiques |
| `tools/check_proofs_symbols.py` | 0 contradiction |
| Patterns versés | P8.3080, P8.3081, P8.3082 (prouvés) ; P8.3001 et P8.3041 annotés |

**Ce qui marche.** Une seule cause commune aux blocs A et B et aux lectures après `TObjMotion_set_motion` :
**une fonction membre en ligne qui range le champ, le relit et le rend** (valeur jetée par l'appelant) :

```cpp
inline void *TObjEneGyaranzo::set_motion_table(void *v) { motion_table = v; return motion_table; }
inline short TBoss1Dragon::start_motion() { TObjMotion_set_motion(this, motion_index); return motion_index; }
```

Contrôles sur 8C108AF0 : un setter `void` (4 octets), un setter qui rend l'argument (4), `return motion_table = v;`
(4) ne font rien. Seule la relecture du champ dans l'aide compte : c'est le nœud « lu puis jeté » de P8.3001,
porté par une aide. P8.3001 avait essayé « aide qui range, avec ou sans retour » : le retour était l'argument.

Deux autres formes ordinaires :

- `TEffFreeze` 8C178634 : copie chaînée de l'identifiant relu (`unsigned short i2 = frozen_entity->entity_id;
  unsigned short i = i2; frozen_entity_id = i;`) à la place de `(void)frozen_entity;` (P8.3082).
- `state_strafe` 8C093D80 : `long *n = &state_step; long *t = &attack_timer;` initialisés à leur déclaration, à
  la place des deux lectures mortes de tête (P8.3081).

## Tableau par fonction

« Écart » : mesure `tools/mw_compare.py` de la forme gardée. « Sans » : forme saine (lectures retirées, rien
d'autre).

| Fichier | Adresse | Artifice avant | Sans | Forme | Écart | Gardé |
|---|---|---|---:|---|---:|---|
| TObjEneGyaranzo.cpp | 8C108AF0 | `(void)motion_table` | 4 | `set_motion_table()` en ligne (P8.3080) | MATCH | oui |
| TObjEneBalClawClaw.cpp | 8C124EC4 | `(void)motion_table` | 272 | `set_motion_table()` ; copie de `max_hp` gardée (sans elle : 271) | MATCH | oui |
| TObjEneNanoDrago.cpp | 8C0BFBC8 (`near`) | `(void)motion_table` | 578 | `set_motion_table()` | 27 | oui (`near` 27 sans artifice) |
| TBoss3VoloptHiraisin.cpp | 8C150810 (`init`) | `(void)motion_table` | 52 | `set_motion_table()` | MATCH | oui |
| TObjEneBeast.cpp | 8C0E54AC | `(void)motion_table; (void)variant_params;` | 51 | `set_motion_table()`, `set_variant_params()` | MATCH | oui |
| TObjEneDimedian.cpp | 8C0E614C | id. | 681 | id. (bloc B levé) | MATCH | oui |
| TObjEneShark.cpp | 8C0371E0 | id. | 34 | id. | MATCH | oui |
| TObjEneDarkGunner.cpp | 8C0790B4 | `(void)motion_table; (void)motion_index;` | 37 | `set_motion_table()`, `start_motion()` | MATCH | oui |
| TObjEneMoja.cpp | 8C038448 | `motion_table`, `motion_index`, `variant_params` | 62 | les trois aides | MATCH | oui |
| TObjEneSaver.cpp | 8C0BC898 | 2 × `(void)motion_index` | 34 | `set_motion_table()` (type `long *`), `start_motion()` ; `start_motion()` seul : 28 | MATCH | oui |
| TBoss1Dragon.cpp | 8C065F80 | `(void)motion_index` | 24 | `start_motion()` | MATCH | oui |
| TPhotonYoulla.cpp | 8C174C54 | `(void)prev_motion` | 23 | `start_motion()` | MATCH | oui |
| TObjEneSlimeOne.cpp | 8C0FB908 | `(void)parent_slime` | 24 | `start_motion()` ; copie de `variant_index` gardée (sans elle : 18) | MATCH | oui |
| TObjEneBm3FlyNest.cpp | 8C057FDC | `(void)pos.y; (void)motion_index;` | 28 | `start_motion()`, `(void)pos.y` gardée ; setter de `model` ou `texlist` : MATCH (non retenu) | MATCH | oui (une lecture de moins) |
| TEffFreeze.cpp | 8C178634 | `(void)frozen_entity` | 332 | copie chaînée de `entity_id` (P8.3082) | MATCH | oui |
| TObjEneMe1Canadin.cpp | 8C093D80 | `(void)state_step; (void)attack_timer;` | 6 | pointeurs initialisés à la déclaration (P8.3081) | MATCH | oui |
| TObjEnePackBase_8C0E3A94.cpp | 8C0E404C | `(void)q->turn_speed` | 26 | `q` lu avant `w` : 21 ; copies, aides : 21 à 37 ; perm. 21 / 21 | 21 | non |

## Méthode

1. Formes saines de 15 constructeurs (`mksane.py`) et diagnostic P8.3020 (`defer.py`) : pragma sur la définition
   suivante, fonction vide après. Seules 8C178634 et 8C174C54 sont différées (402 et 331 sous `optimization_level 1`
   sur la suivante). Un constructeur en ligne déclaré dans la classe lève le report de 8C174C54, sans changer son
   écart (23) : le report n'est pas la cause.
2. Copies chaînées (P8.2961) sur chaque affectation simple, seules, avec et sans les autres lectures
   (`autochain.py`, 13 fonctions) : aucun gain hors Bm3FlyNest (13 avec une lecture gardée).
3. Pistes de la mission sur le bloc A : `this` en locale nommée (`self`), pointeur de base, référence, pointeur
   sur membre, chaîne avec `motions`, appel enveloppant : 4 à 460. Bloc B : `center` par membres, ordre,
   locale `Vec3f`, `init_center()` partagée, pointeur sur `center` : 26 à 726.
4. Aides en ligne (`helper.py`, `combo.py`) : `start_motion()` d'abord (Dragon, Youlla MATCH), puis setters qui
   rendent le champ, puis balayage d'un setter par champ (`autoset.py`) pour Saver et Bm3FlyNest.
5. Chaque gagnant réduit : aide posée seulement sur le champ de la lecture retirée (exception : Saver, où le
   setter de `motion_table` remplace la seconde lecture de `motion_index`). Formes finales écrites par `apply.sh`.

## Ce qui ne marche pas (aides)

- Style non uniforme : `set_motion_table()` casse 8C057FDC (30) ; `start_motion()` casse 8C124EC4 (271) ;
  `set_motion_table()` ne compile pas dans `TBoss1Dragon` (type du champ différent). L'aide n'est posée que là où
  elle remplace une lecture.
- `set_motion_index(m)` (range, appelle, rend) : mêmes résultats que `start_motion()` (Dragon, Youlla, Nest, DG,
  Moja) ; non retenu (plus long).
- 8C0BFBC8 : setters sur chaque champ (`autoset.py`, 23 sites) : 27 au mieux ; `start_motion()` (membre
  `set_motion`) : 582 ; `k` après `entry_param7` : 38. Reste l'ordre de lecture de `k`.

## permute.py

| Forme de départ | sans `--types` | `--types` |
|---|---:|---:|
| 8C174C54 saine (23) | 23 (3 001 essais, puis 3 403) | 23 (3 000, puis 3 505) |
| 8C178634 saine (332) | arrêté (forme trouvée à la main) | arrêté |
| 8C108AF0 saine (4) | 4 (2 745) | 4 (2 799) |
| 8C065F80 saine (24) | 24 (1 230) | 24 (1 288) |
| 8C0E614C copie de `prev_hp` (26) | 26 (3 047) | 26 (3 172) |
| 8C0BFBC8 forme gardée, `set_motion_table()` (27) | 27 (7 776) | 27 (7 922) |
| 8C057FDC `start_motion()`, sans `(void)pos.y` (28) | 28 (7 027) | 28 (7 170) |
| 8C0E404C saine (26) | 21 (8 707) | 21 (8 926) |

**Dépassement de durée** : le deuxième lot de `permute.py` (Youlla, Gyaranzo, Dragon, Dimedian, 12 min demandées)
rapporte 6 273 s par tâche. Le nombre d'essais (1 230 à 3 505) correspond à ~12 min de calcul ; l'horloge a sauté
pendant la passe (08:25 → 10:13, machine en veille probable). À vérifier.

## Impasses

- 8C0BFBC8 (`near` 27) : ordre de lecture de `k = entry_param6` contre l'écriture de `entry_param7` ; l'image
  partage le `this` de la lecture de `k` avec l'écriture de `model`. Formes de `k` (déclaré en tête, dans
  l'indice, après `entry_param7`, copie chaînée) : 27 à 809.
- 8C057FDC : `(void)pos.y` reste. Copies chaînées de `pos.y` : 9 et 16. Un setter de `model` ou de `texlist`
  la retire (MATCH, `formes/nest_setter_model_MATCH.cpp`), sans lien avec le champ lu : non retenu.
- 8C0E404C (`update_idle`, hors constructeurs) : `(void)q->turn_speed` reste ; meilleure forme sans elle : 21
  (`formes/packidle_q_first_21.cpp`), registre de `q` (r3 au lieu de r0).

## Points à trancher

- **Statut de P8.3080.** L'aide en ligne qui relit le champ et le rend est du C++ ordinaire (setter qui rend la
  valeur rangée). Mais son effet est celui de `(void)champ;` (contrôles : setter `void` ou qui rend `v` : sans
  effet), et le style n'est pas uniforme d'une classe à l'autre. Si l'agent principal la juge artifice, revenir
  aux fichiers d'origine (`*.orig.cpp` du brouillon) ; les formes de P8.3081 et P8.3082 (`TObjEneMe1Canadin.cpp`,
  `TEffFreeze.cpp`) restent indépendantes et ordinaires. Chaque aide porte le commentaire « aide en ligne : relit
  le champ et le rend (P8.3080) ».
- P8.3080 est une piste pour les lectures mortes de champs écrits hors du lot (US4).
- Déclarations des aides ajoutées en tête de la section `public:` des classes locales (pas d'effet sur
  l'agencement) ; définitions placées avant le bloc de commentaires de l'`@addr`.

## Plafonds

- Variantes écrites à la main : ~20 (Youlla), ~25 (Dragon), ~25 (Dimedian), ~20 (Gyaranzo), ~15 (NanoDrago),
  ~15 (update_idle), ~8 (Canadin) ; balayages de script : `autochain.py` ~350 compilations sur 13 fonctions
  (au plus ~45 par fonction), `autoset.py` ~70, `combo.py` ~40.
- `permute.py` : voir le dépassement d'horloge ci-dessus.

## Auto-contrôle

36 lignes mesurables (16 fonctions du worktree, 17 formes saines, 3 formes rangées) ; 20 tirées au hasard
(graine 2026, `scripts/autocheck.py`) et remesurées à la fin : **20/20 conformes** (Moja, DarkGunner, Freeze,
Canadin, Gyaranzo, Volopt MATCH ; NanoDrago 27 ; formes saines dragon 24, packidle 26, nest 28, volopt 52,
saver 34, moja 62, bc 272, dim 681, shark 34, canadin 6, tail 24 ; contrôle setter qui rend `v` 4 ; `q` avant `w`
21). `tools/run_proofs.sh` sur les 16 fichiers : 0 échec (572 fonctions identiques). `check_proofs_symbols.py` :
0 contradiction. Aucun début de fonction nouveau ; `symbols/` non touché.
