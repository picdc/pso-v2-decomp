# 170-lot1 — Unités (phase 67), lot 1 : partielles à un ou deux manques

_2026-11-27. Sous-agent d'unités, worktree `wt/units-1`, chantier de `specs/066-units-72/`. Pas de copie
Ghidra : export C et désassemblage. Au plus ~6 formes par écart (un peu plus quand une piste avançait)._

## Point d'étape

Terminé. Deux unités complètes : `TWindowAddition` 6/6 et `TObjNpcBringer` 4/4 (+2 fonctions,
120 + 292 octets). Douze manques restent en impasse ; un écart réduit (`TObjCMHexTile`, 48 → 27 octets).

## 1. Fonctions ajoutées

| Unité | Fonction | Clé |
|---|---|---|
| `TWindowAddition` 5/6 → **6/6** | `get_draw_rect` 8C1196B0 | la fonction rend le pointeur (P8.175) ; fichier passé à `r3ide` |
| `TObjNpcBringer` 3/4 → **4/4** | constructeur 8C1781A0 | `r3ide` + accesseurs `object(0)` / `texlist(0)` (P8.168) ; `entity_alloc_collision_spheres(…, 2)` |

- `TWindowAddition.cpp` : `@unit-partial` → `@unit`, `// @compiler r3ide`, `@confirms` 8C1196B0.
  Les quatre autres fonctions correspondent aussi avec `r3ide`.
- `TObjNpcBringer.cpp` : `@unit-partial` → `@unit`, `// @compiler r3ide`. L'ancien source avait une
  erreur : une sphère de collision au lieu de deux (`mov #2,r6` dans l'image). `@hypothesis` corrigée.
- Même recette que `TObjNpcMoja` 8C177EC0 (lot 4, P8.221 de sa copie de docs/45 : accesseurs inline
  et `r3ide`), trouvée ici de façon indépendante ; Bringer s'y ajoute comme seconde preuve.
- Leçon : les impasses des phases 16 à 23 notées « trois builds » datent d'avant `r3ide`. Le passage à
  `r3ide` a levé deux impasses ici. Il n'a rien changé pour `TMovie`, `THeap`, `PSOV2Encryption`,
  `offline_quest`, `TItemWpnThunderCane` (pires ou égaux).

## 2. Impasses (sans étiquette `@addr`)

- `TOVS2Wall01` gestionnaire 6x86 8C25809C (16 octets) : impasse de 169 §2 (10 formes). P8.165 déjà
  essayé ; P8.166/P8.173/P8.174 ne s'appliquent pas. Non retenté.
- `TObjEneDimedian` constructeur 8C0E614C : le littéral 0x35A de `prev_hp` (et 0x42C du modèle) est
  chargé plus tôt ici. P8.173 ne touche pas ce bloc (aucun appel à flottants). Formes (6) :
  `dimedian_variant_params + variant`, locale `long v`, pointeur local `vp`, temporaire `short h`,
  builds mars et r3 (pires), `-O3` (pire). Écart inchangé.
- `THeap::heap_free` 8C122B3C (32 octets) : l'image garde -8 dans r6 et recalcule `ptr - 8` après la
  première fusion. Formes (7) : locale `b` unique, `(char *)ptr - 8`, accès `((long *)ptr)[-1]`,
  `h[-1]`, `b` réaffecté entre les fusions, source de pso-gc (macros `heap_ptr`/`ptr_heap`), boucle
  `n = p->next, n < …` ; builds r3 et `r3ide`. Aucune ne fait mieux que l'actuelle.
- `get_internet_time_beats` 8C087E68 (8 octets, 60 dans r4 au lieu de r3) : 5 formes de plus que
  168 §2 (locale du résultat, expression en une ligne, locales h/m/s, `RtcDate` déclaré d'abord,
  `t += off`). Inchangé.
- `TItemWpnHand::v49` 8C17A2FC : avec `r3ide`, le double `extu.b` de +0x138 apparaît (seul). Reste
  l'offset 0x13C gardé dans r12 et `mov r15,r6` dans le délai. Formes : locale `node`, index permuté,
  pointeur `HandOwner *o`, `Vec3 pos` en tête, accesseur inline `own()`, accesseur `mode()` sous mars.
  Fichier laissé sous mars (aucune fonction gagnée).
- `TObjRaderCol::run_task` 8C1C47C4 (bloc mort `bra fin ; nop`) : piste P8.174 (affectation morte)
  essayée, 10 formes : `p = p;` / `delay = delay;` dans `default`, après `break`, après le `switch`,
  dans un `else`, `default: …; return;`, `if (hidden) { p = p; break; }` (et `return`). Une forme
  `case 1: p = p; break;` donne la bonne taille mais `cmp/eq #1 ; bt fin` à la place du bloc mort.
- `TMovie::render_shadows` 8C08B4C4 : ms et minutes partagent r13 dans l'image. `r3ide` et r3 pires ;
  formes : f après `rem -=`, `ms %= 1000`, temporaire `f`. Inchangé (13 lignes).
- `TItemWpnThunderCane::v49` 8C24BE90 (r3/r5) : `r3ide` identique ; formes : `t` avant `l`, lectures
  `l->entries[i]` directes, pointeur `d = t++`, `owner + 0x784`. Inchangé ou pire.
- `PSOV2Encryption` 8C0382E8 / 8C038364 : l'image appelle `__l_divu` (8C18ED70) pour `size / 256`,
  avec le littéral 0x100 partagé avec la borne de boucle. Toutes les écritures donnent `shlr8` : locale,
  `volatile`, `const`, `(1 << 8)`, `sizeof`, `(unsigned long)256.0f`, fonction inline à paramètre de
  taille, `-O0` à `-O4`, trois builds.
- `offline_quest` `mp_add` 8C22F498 / `mp_add_word` 8C22F530 : l'image ne ressemble pas au code mwshc.
  `<` est codé `cmp/hs ; movt ; add #-1 ; neg` ou `cmp/hs ; movt ; xor #1`, `(u < u)` n'est pas
  replié, registres sauvés dans une feuille. Indice : `mp_add_word` est `mp_add` avec `b = &w`,
  `blen = 1` (premier tour déroulé). Formes : `-O0` à `-O4`, trois builds, `mp_add` inline appelé par
  `mp_add_word`. Bibliothèque d'un autre compilateur probable (observé, non prouvé).
- `TObjCMHexTile` constructeur 8C09AB58 : **réduit** de 48 à 27 octets par `a = (long)(…); ends[2] = a;`
  pour le troisième tirage (au lieu de `ends[2] = (long)(…)`). Reste : dans le troisième bloc, l'image
  convertit `a` avant le tirage. Formes : `frand()` inline (pire), opérandes permutés, `float f = a`,
  `7.0f * x`. Source du fichier non modifié (pas de fonction gagnée).
- `TEffStarLight2D::draw_polygon` 8C251500 : l'ordre « couleur A, pc, couleur B » avec lectures
  `params.*` directes donne le bon prologue (r9 sauvé) et l'écart commence à +0x54 au lieu de +0x4,
  mais r9 sert à recharger `params.g` au lieu du zéro de `tex`. Formes : A-B-P, P-A-B, A-P-B, locales
  affectées dans A (`r = params.r`), copie `cb = ca.*`, locales entre écritures.

## 3. Patterns (docs/45)

- **P8.175** (nouveau) : pointeur rendu par une fonction vue `void` ; r0 intact jusqu'au `rts`
  (`units/TWindowAddition.cpp` 8C1196B0, contre-épreuve en `void` : 60 octets).
- P8.168 complété : `TObjNpcBringer` prouvé avec `r3ide` ; tableau de la section 9 mis à jour
  (`get_draw_rect` et `TObjNpcBringer` résolus).

## 4. Fichiers

- Modifiés : `tests/mwshc/units/TWindowAddition.cpp`, `tests/mwshc/units/TObjNpcBringer.cpp`,
  `docs/45-codegen-patterns.md`.
- Créé : ce document.
- `symbols/proofs.csv` non touché : l'agent principal ajoute les lignes de 8C1196B0 et 8C1781A0.

## 5. Auto-contrôle

Voir le rapport final (20 éléments, graine 2026).
