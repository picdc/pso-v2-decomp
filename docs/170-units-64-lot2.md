# 170 (lot 2) — Unités (phase 67) : partielles, second lot

_2026-11-27. Chantier de `specs/066-units-72/`, worktree `wt/units-2`. Pas de copie Ghidra : export C et
désassemblage. Sans budget d'appels ; au plus ~6 formes par écart._

## Point d'étape

Terminé. +4 fonctions prouvées ; deux unités complètes (`TObjCityElevator` 5/5,
`TWindowSubStatusDisp` 18/18). Suite complète : 1 092 fichiers, 0 échec, 8 691 fonctions recompilées.
Deux patterns versés (P8.190 prouvé, P8.191 observé) ; P8.174 complété (variante avec épilogue).

## 1. Résultats par unité

| Unité | Avant | Après | Fonctions ajoutées | Pattern |
|---|---|---|---|---|
| `TObjCityElevator` | 4/5 | 5/5 | `render` 8C1C2F14 | P8.174 (affectation morte, `bra fin ; nop`) |
| `TWindowSubStatusDisp` | 15/18 | 18/18 | `build_status_page` 8C194848, `build_stats_page` 8C1949D0, `build_resist_page` 8C194CB4 | P8.190 |
| `TObjBoss2RaftSplash` | 2/3 | 2/3 | — (18 → 9 octets) | locale `r` |
| `TAdPSOPlay` | 10/11 | 10/11 | — (209 → 24 octets) | P8.191 |
| `unit_8C09ED28` | 1/2 | 1/2 | — (38 → 19 octets) | P8.153 |
| `TObjEneShark` | 16/17 | 16/17 | — | P8.173 sans objet |

Les autres unités du lot restent à leur état : `gap_8C0C526C` 23/28, `TTecLuker` 22/23,
`unit_8C18EFA0` 8/9, `TBoss2Joint` 25/26, `TWindowStatus` 11/12, `TWindowSubCustomSelect` 10/11.

### 1.1 `TObjCityElevator::render` (P8.174)

Bloqué depuis la phase 34 (`tst ; bf corps ; bra fin ; nop` après le prédicat, docs/128 § 4). La recette
de P8.174 s'applique telle quelle à une fonction à épilogue : `if (state == 0) return;
if (!v11(600.0f, 50.0f)) { state = state; return; }` puis le corps. Correspond au premier essai.

### 1.2 `TWindowSubStatusDisp` (P8.190)

Les trois `build_*_page` différaient par les registres des appels `window_text_set_string` (docs/169 § 2,
dix formes). Une locale morte affectée dans l'argument, `f(t = PL[k], texte, 32)`, fait charger la
partie avant le texte (r4 ou r0). La forme est choisie appel par appel, d'après l'image (liste chargée
avant ou après le littéral de `language_text`) : status `t t . ` puis `PL[3]` ; stats `t t t t . .` ;
resist `t t t . .`. La forme `TextPart *t = PL[k]; f(t, …)` ne règle que le premier appel.

## 2. Impasses (formes essayées)

- **`TObjBoss2RaftSplash` constructeur 8C185E2C** (9 octets) : la locale
  `float r = ((float)rand() / 32768.0f - 0.5f) * 2.0f + 3.0f; period = facteur * r;` charge le facteur
  après le calcul, comme l'image. Restent fr0/fr1 permutés (32768, 0,5, 3, facteur). Essais : `r`
  déclarée en tête, `r` construite en deux temps, inline `frand()`, `r * facteur`, locale du facteur,
  `long n = rand()` (P8.150), trois builds.
- **`TAdPSOPlay::build_convert_file_text` 8C266354** (24 octets) : `[unit += 8]`, `[port += 4]` gardent
  le calcul `(i + k) * 4` (P8.191). Reste `add #4` du port, hissé par mwshc. Essais : `x = x + 8`,
  `(unsigned long)`, `4L`, `++x += 3`, opérateur virgule, `#pragma scheduling/peephole/opt_lifetimes off`,
  `-O3`, build r3 (pire).
- **`unit_8C09ED28` 8C09ED28** (19 octets) : compteur et indice propres à chaque boucle (`n, i` puis
  `m, j`, P8.153) : la première boucle correspond. Seconde boucle : image m r4, e r6, -1 r5 ; ici m r6,
  e r5, -1 r4. Essais (8) : `m` ou `j` en tête, `e` en tête ou avant `m`, `enemies_offset` déplacé,
  `++m`, `j = m`, `j` hors du `for`, `n` partagé (première boucle cassée).
- **`TObjEneShark` constructeur 8C0371E0** (72 octets) : P8.173 sans objet (aucun appel à paramètres
  flottants et entiers mêlés dans le constructeur). Essais : `object(k = entry_param6)` (égal), locale
  `short hp` du PV (pire).
- **`gap_8C0C526C`, cinq angles 8C0C52F4, 8C0C532C, 8C0C5344, 8C0C5648, 8C0C5658** : l'image étend le
  premier angle par `mov.l lit(0xFFFF) ; and` et le second par `extu.w`, puis `exts.w` du résultat (retour
  `long`). mwshc replie toute extension inutile. Essais (12, sur 8C0C5648) : `long`/`unsigned long` et
  `& 0xFFFF`, retours `short`/`long`, `(short)(b - a)`, locales, champ de bits, build mars. Aucun pattern
  récent ne s'applique.
- **`TTecLuker::open_telepipe` 8C0B4758** (2 octets, r13/r12) : locales des deux `new`, `room` avant
  l'appel, `kind` réutilisé, `unsigned short kind`, cast direct, `oid = owner->id` dans l'argument
  (P8.190) : égal ou pire.
- **`unit_8C18EFA0` 8C18F270** (98 octets) : l'image divise par 60 avant le modulo (`m` avant `s`, la
  source actuelle l'inverse) et enchaîne t, m, s dans r13. Avec `m` d'abord, mwshc prend r12 pour `m`
  (225 octets). Essais : `t %= 60`, `h` réutilisé, `t = m`, `r = t % 3600`.
- **`TBoss2Joint::init` 8C175144** (29 octets) : `float *`, locale `one`, adresses brutes, `long d`,
  écriture doublée, `Color4f *` : égal ou pire.
- **`TWindowStatus::draw_polygon` 8C0E30D0** (98 octets) : trois ordres rx / z / couleurs / pc, pires dès
  le prologue.
- **`TWindowSubCustomSelect::draw_palette_icons` 8C19962C** (9 octets) : type lu avant le test, `e` hors
  du `for`, ordre type/icône, champs relus, affectations dans les arguments (P8.190), `a, b, c` déclarés
  puis affectés : égal ou pire.

## 3. Patterns (docs/45)

- **P8.190** (nouveau, prouvé) : partie affectée dans l'argument, chargée avant les autres arguments.
- **P8.191** (nouveau, observé) : indice modifié en place, `(i + k) * 4` non replié.
- **P8.174** (complété) : variante avec épilogue (`bra fin ; nop`), preuve `TObjCityElevator.cpp`.

## 4. Points pour l'agent principal

- `TObjCityElevator.cpp` : ligne `@unit-partial` retirée (unité complète).
- `TWindowSubStatusDisp.cpp` : pas de ligne `@unit-partial` ; trois `@addr` ajoutés.
- Sources non prouvées mises à jour vers la meilleure forme : `TObjBoss2RaftSplash.cpp`,
  `TAdPSOPlay.cpp`, `unit_8C09ED28.cpp` (commentaires `phase 67`).
- `check_proofs_symbols.py` : 0 contradiction.

## 5. Auto-contrôle (graine 2026)

`random.seed(2026)` puis `random.sample` de 20 éléments parmi 20 affirmations vérifiables (six
fonctions prouvées et quatorze écarts chiffrés de § 2) : chaque élément est recompilé par
`tools/mw_compare.py` sur une copie où l'étiquette `@addr` est ajoutée. Résultat : **20/20** conformes
(MATCH pour les prouvées, écart à l'octet près pour les impasses : 9, 24, 19, 98, 2, 29, 98, 9, 72 et
5/11/14/41/44 pour les angles).
