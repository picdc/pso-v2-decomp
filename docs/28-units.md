# 28 — Unités de traduction recompilées en entier (phase 7, chantier US1)

_2026-10-16. Tâches T002 à T004 de `specs/006-units-signatures-debt/tasks.md` (US1, SC-001)._

Jusqu'à la phase 6, on recompilait des **fonctions** isolées ([24](24-matching.md)). Ce chantier
recompile des **unités de traduction** ([22](22-translation-units.md)) : pour une unité de
`symbols/translation-units.csv`, une source `tests/mwshc/units/<unité>.cpp` contient toutes les
fonctions de sa plage, dans l'ordre de l'image, et chacune se recompile à l'octet avec `mwshc` 2.4.
Les relocations dont la cible est connue sont vérifiées (`@sym`), comme en phase 6.

## Résultat

```text
$ tools/run_proofs.sh | tail -3
files: 169  as expected: 169  failed: 0  errors: 0
byte-identical functions: recompiled 1223, runtime library 44; counter-proofs failing as expected: 14
relocations of the passing proofs: 4003 of 4082 checked against the image (@sym), the rest masked
$ python3 tools/match_units.py --check | head -2
units: 970  complete: 93  partial: 475  untouched: 402
functions in complete units: 310, bytes: 14924
$ python3 tools/coverage.py --no-append | tail -3
matched          1223
matched_bytes_pct 3.18
units_complete   93
```

| | Avant (fin de phase 6) | Après |
|---|---:|---:|
| Unités complètes déclarées par `// @unit` (≥ 3 fonctions) | 0 | **76** (291 fonctions, 14 148 octets) |
| Unités complètes au sens de `match_units` (toutes) | 7 | 93 |
| Fonctions du jeu recompilées | 771 | **1 223** (+452) |
| … écrites à la main (cumul) | 225 | **489** (+264) |
| … rédigées avec un relevé assisté des écritures (constructeurs) | 0 | 98 |
| … famille générée (créations de 48 octets) | 0 | 90 |
| … destructeurs générés (`dtors.cpp`) | 546 | 418 (+128 déplacés dans les unités) |
| Octets du code du jeu recompilés | 32 970 (1,87 %) | **56 066 (3,18 %)** |
| Contre-épreuves | 10 | **14** (+4) |
| Relocations vérifiées | 2 488 / 2 567 | 4 003 / 4 082 |

Les mesures viennent de `tools/run_proofs.sh`, `python3 tools/match_units.py` et
`python3 tools/coverage.py --no-append` (le code du jeu compte maintenant 1 763 016 octets, les
bornes de fonctions ayant changé dans un autre chantier). Les catégories de fonctions sont
détaillées plus bas (« Ce qui est écrit à la main »).

**SC-001** : 76 unités complètes (objectif ≥ 3), 264 nouvelles fonctions écrites à la main
(objectif ≥ 250), 3,18 % des octets (objectif > 3 %).

## Méthode

1. **Mesure** (`tools/match_units.py`, T002). Pour chaque unité de `translation-units.csv` (îlots
   exclus, trous seulement avec `--gaps`), le script liste les fonctions du jeu de sa plage
   (`match_candidates.game_functions()` ; la colonne `end` est l'adresse de la **dernière
   fonction** de l'unité) et celles qui sont `@addr` d'une preuve qui passe : fichiers
   `tests/mwshc/**/*.c|*.cpp`, sans `@expect-fail` ni `@library`, et sans les fichiers que
   `build/logs/00-proofs.log` marque FAILED, ERROR ou UNEXPECTED (même règle que `coverage.py`).
   Sortie déterministe : unités complètes, puis partielles par part décroissante. `--unit NOM`
   détaille une unité (fonction par fonction, avec le fichier qui la prouve), `--check` rend 1 si
   une unité déclarée par `// @unit` n'est pas complète. `tools/coverage.py` en tire la colonne
   `units_complete`, ajoutée en fin de ligne (l'en-tête ancien de `coverage-history.csv` est
   réécrit une fois avec une cellule vide pour les lignes passées, comme en phase 6 ; vérifié sur
   une copie avec `--history=`).
2. **Choix des unités**. Les familles d'unités homogènes : les **armes** `TItemWpn*` (une unité
   par classe : `create`, constructeur, destructeur, quelques méthodes virtuelles) et les **objets
   consommables** `TItemObj*` (même schéma). `build/match-candidates.csv` et un regroupement des
   fonctions par octets de code identiques (familles) ont servi à les repérer.
3. **Écriture**. Un fichier par unité, `// @unit <nom>` en tête, fonctions dans l'ordre de
   l'image (l'appelée suit souvent son appelant ; définie avant, elle serait inlinée). Les
   déclarations partagées sont dans `tests/mwshc/include/item_weapon.h` (base des armes
   `vt8C26E5CC`, 59 slots, champs, macros `WEAPON_DECL`/`WEAPON_CREATE`) et
   `include/item_object.h` (`TItemObject`, `TItem`, porteur). Source : désassemblage
   (`sh-elf-objdump` sur la baserom) et C de Ghidra ; ni pso-gc ni le projet PAL.
4. **Déplacements**. Les fonctions déjà prouvées ailleurs qui appartiennent à une unité écrite
   sont déplacées dans le fichier de l'unité : 128 destructeurs (`dtors.cpp`), 4 fonctions
   d'`items.cpp` (les trois `init` des cannes `Rod`, le slot 53 de `TItemWpnStarCane`) et 5 de
   `floats.cpp` (slots 49/59 des `Harisen`, 50/51 de `TItemWpnIkedaSythe`). `--emit-dtors` ignore
   désormais les destructeurs étiquetés dans `tests/mwshc/units/` ; `dtors.cpp` a été régénéré
   (418 destructeurs ; sortie identique avec le `class-hierarchy.csv` de `HEAD` et celui en cours
   de modification par le chantier 5).
5. **Unités partielles**. Quand une fonction résiste, le fichier garde les fonctions qui
   correspondent et porte `// @unit-partial <nom> (manque : …)` au lieu de `@unit` : 59 fichiers,
   écarts listés plus bas.
6. **`symbols/proofs.csv`** : une ligne `functions.csv` par fonction (unité complète ou
   partielle, ou famille), une ligne `class-hierarchy.csv` par destructeur (fichier de preuve mis à
   jour pour les 128 déplacés), et deux lignes `class-fields.csv` (`vt8C26E5CC`, `TItemObject`) ;
   1 446 lignes (+590).

### Outillage modifié

- `tools/mw_compare.py` : les en-têtes partagés sont pris dans `tests/mwshc/include/` aussi pour
  une source de `tests/mwshc/units/` (copie et résolution des `@sym` des en-têtes).
- `tools/run_proofs.sh` : parcourt aussi `tests/mwshc/units/*.c|*.cpp`.
- `tools/match_candidates.py` : `proved_addresses()` lit aussi `units/` ; `--emit-dtors` saute les
  destructeurs des sources d'unités.
- `tools/coverage.py` : colonne `units_complete` (calcul partagé avec `match_units.py`, sous-
  répertoires de `tests/mwshc/` compris).
- `tools/match_units.py` : nouveau (T002).

## Unités complètes

76 unités déclarées par `// @unit`, toutes complètes (`match_units.py --check`). La colonne
« niveaux » donne les niveaux d'optimisation auxquels **toute** l'unité correspond (essai de
chaque fichier en `-O2`, `-O3` et `-O4`) ; le fichier porte le plus bas qui marche quand l'unité
l'exige (`-O2`), sinon `-O4`.

| Unité | Début | Fonctions | Octets | Niveaux qui correspondent |
|---|---|---:|---:|---|
| `TItemWpnCane` | 8C077CA8 | 4 | 182 | -O2 |
| `TItemWpnHandGun` | 8C077DA8 | 7 | 336 | -O2 -O3 -O4 |
| `TItemWpnRifle` | 8C078224 | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnRod` | 8C078300 | 4 | 178 | -O3 -O4 |
| `TItemWpnSaber` | 8C0783FC | 4 | 184 | -O2 -O3 -O4 |
| `TItemWpnSword` | 8C078954 | 4 | 184 | -O2 -O3 -O4 |
| `TItemWpnWand` | 8C078A50 | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnClaw` | 8C1758B8 | 4 | 246 | -O3 -O4 |
| `TItemWpnTwinSaber` | 8C1760D4 | 3 | 164 | -O2 -O3 -O4 |
| `TItemWpnKatana` | 8C178554 | 3 | 158 | -O2 -O3 -O4 |
| `TItemWpnCBringer` | 8C179AF8 | 4 | 176 | -O2 -O3 -O4 |
| `TItemWpnDelsabre` | 8C179E74 | 5 | 182 | -O2 -O3 -O4 |
| `TItemWpnEggman` | 8C179F70 | 3 | 164 | -O2 -O3 -O4 |
| `TItemWpnFlypan` | 8C17A060 | 3 | 140 | -O2 -O3 -O4 |
| `TItemWpnFrameVisit_8C17A124` | 8C17A124 | 3 | 164 | -O2 -O3 -O4 |
| `TItemWpnOriginalSaber` | 8C17A4D4 | 5 | 326 | -O2 -O3 -O4 |
| `TItemWpnRay` | 8C17B0C4 | 6 | 320 | -O3 -O4 |
| `TItemWpnChainSaw` | 8C17C320 | 5 | 226 | -O2 -O3 -O4 |
| `TItemWpnAx` | 8C17C464 | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnStingTip` | 8C18AE30 | 5 | 250 | -O2 -O3 -O4 |
| `TItemWpnCaduseus` | 8C18B15C | 4 | 254 | -O2 -O3 -O4 |
| `TItemWpnTechnicalCrozier` | 8C18B2B8 | 4 | 284 | -O2 |
| `TItemWpnBigHarisen` | 8C24578C | 6 | 248 | -O2 -O3 -O4 |
| `TItemWpnBindGunA` | 8C2458EC | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnBindGunB` | 8C2459C8 | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnBraveSaber` | 8C245F7C | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnBroom` | 8C246054 | 4 | 180 | -O2 |
| `TItemWpnChineseFlypan` | 8C24677C | 3 | 140 | -O2 -O3 -O4 |
| `TItemWpnChineseFlypan2` | 8C246840 | 4 | 198 | -O2 -O3 -O4 |
| `TItemWpnClub` | 8C246950 | 6 | 282 | -O2 -O3 -O4 |
| `TItemWpnFlowerCane` | 8C248610 | 4 | 180 | -O2 |
| `TItemWpnFork` | 8C24870C | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnGuiter` | 8C249064 | 3 | 140 | -O2 -O3 -O4 |
| `TItemWpnHalbert` | 8C249128 | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnHarisen` | 8C249200 | 6 | 248 | -O2 -O3 -O4 |
| `TItemWpnLeaf` | 8C249520 | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnMoonCane` | 8C24991C | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnNodachi` | 8C249B5C | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnNyoibou` | 8C249C34 | 6 | 282 | -O2 -O3 -O4 |
| `TItemWpnPikoPikoHammer` | 8C249FE0 | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnRikoGun` | 8C24A4A8 | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnRikoPartisan` | 8C24A744 | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnRikoSaber` | 8C24A81C | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnRikoSword` | 8C24AB14 | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnStarCane` | 8C24B698 | 6 | 266 | -O2 |
| `TItemWpnWataruLifle` | 8C24C434 | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnChaoBranch` | 8C2544C8 | 4 | 180 | -O2 |
| `TItemWpnIkedaSythe` | 8C254890 | 7 | 228 | -O2 -O3 -O4 |
| `TItemWpnAnoRifle` | 8C254C3C | 3 | 152 | -O2 -O3 -O4 |
| `TItemObjHpRecover` | 8C258408 | 4 | 246 | -O2 -O3 -O4 |
| `TItemObjWpnPowerUp` | 8C25855C | 4 | 190 | -O2 -O3 -O4 |
| `TItemObjTpRecover` | 8C258888 | 4 | 246 | -O2 -O3 -O4 |
| `TItemObjTeleport` | 8C2589DC | 4 | 160 | -O2 -O3 -O4 |
| `TItemObjTecBook` | 8C258AC0 | 4 | 168 | -O2 -O3 -O4 |
| `TItemObjSolAtomizer` | 8C258F38 | 4 | 164 | -O2 -O3 -O4 |
| `TItemObjRecovery` | 8C259020 | 4 | 212 | -O2 -O3 -O4 |
| `TItemObjMagChanger` | 8C259280 | 4 | 190 | -O2 -O3 -O4 |
| `TItemWpnOnClaw` | 8C25C2DC | 4 | 216 | -O2 -O3 -O4 |
| `TItemWpnOnHandGun` | 8C25C40C | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnOnHarisen` | 8C25C4E8 | 6 | 248 | -O2 -O3 -O4 |
| `TItemWpnOnKatana` | 8C25C648 | 3 | 140 | -O2 -O3 -O4 |
| `TItemWpnOnMoonCane` | 8C25C8D0 | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnOnPikoPikoHammer` | 8C25CA90 | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnOnRifle` | 8C25CB68 | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnOnRod` | 8C25D1E8 | 4 | 178 | -O3 -O4 |
| `TItemWpnOnSaber` | 8C25D2E4 | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnOnTwinSaber` | 8C25E38C | 3 | 164 | -O2 -O3 -O4 |
| `TItemWpnOnWand` | 8C25E478 | 3 | 152 | -O2 -O3 -O4 |
| `TItemWpnOnCane` | 8C25E550 | 4 | 182 | -O2 |
| `TItemWpnUnknownWand` | 8C25F310 | 3 | 140 | -O2 -O3 -O4 |
| `TItemWpnUnknownRod` | 8C25FA00 | 4 | 166 | -O3 -O4 |
| `TItemWpnUnknownSaber` | 8C25FAE8 | 3 | 140 | -O2 -O3 -O4 |
| `TItemWpnUnknownTwinSaber` | 8C260018 | 3 | 164 | -O2 -O3 -O4 |
| `TItemWpnUnknownBlade` | 8C260104 | 4 | 184 | -O2 -O3 -O4 |
| `TItemWpnBouquet` | 8C261250 | 4 | 172 | -O2 -O3 -O4 |
| `TItemWpnFamitsu` | 8C261340 | 3 | 140 | -O2 -O3 -O4 |

Les 17 autres unités complètes ne sont pas déclarées : 10 unités d'une seule fonction de création
(8C033FCC–8C034230, prouvées par `object_creates.cpp`, voir « Frontières »), 5 unités d'un seul
destructeur (`dtors.cpp`), et deux petites unités de la phase 6 (`unit_8C0DB27C`,
`TObject_8C105244`). Elles comptent dans `units_complete` mais pas dans SC-001.

Les octets des unités sont ceux de `functions.csv` (corps Ghidra sans literal pool).

## Ce qui est écrit à la main

Les 452 fonctions ajoutées au compte se répartissent ainsi (`build/p7-us1`, calcul sur les
`@addr`) :

| Catégorie | Fonctions | Octets | Part du jeu |
|---|---:|---:|---:|
| Écrites à la main (armes et objets : constructeurs, méthodes, destructeurs inline, créations via `WEAPON_CREATE`) | 264 | 12 666 | 0,72 % |
| Constructeurs et créations d'armes rédigés d'après un **relevé assisté** des écritures du constructeur, relus et compilés | 98 | 6 110 | 0,35 % |
| Famille des créations de 48 octets (`object_creates.cpp`) | 90 | 4 320 | 0,25 % |

- **À la main** : chaque corps est lu sur le désassemblage. La fonction `create` des armes est
  la même pour toutes (`if (item) return new T(item_object_parent, item); return 0;`) et
  s'écrit par la macro `WEAPON_CREATE` ; elle est comptée ici parce que l'unité où elle figure a
  été écrite à la main, mais elle ne prouve que la taille et le constructeur.
- **Relevé assisté** : pour 49 unités d'armes partielles, un petit décodeur temporaire
  (`build/p7-us1/ctordec.py`, non versionné) a proposé le corps du constructeur à partir des
  écritures (`mov.b/w/l` vers `@(r0,r14)`, `fmov`, `or` sur +0x1FC/+0x1C0), puis chaque proposition
  a été compilée et vérifiée ; 11 propositions fausses ont été écartées (voir « Écarts »). Ces 98
  fonctions ne sont pas comptées comme écrites à la main.
- **Famille** : 90 fonctions de 48 octets, octets de code identiques, `return new T(PARENT,
  arg);` ; taille allouée, tâche parente (`tl_04`…`tl_07`, `map_csn_ctrl`, `8C4ECFD4`) et
  constructeur sont relevés dans le literal pool et vérifiés par `@sym`. Comptées à part, comme
  les destructeurs générés.

## Recettes mwshc nouvelles

> Synthèse par thème de toutes les recettes : [45-codegen-patterns](45-codegen-patterns.md). Cette section reste la trace chronologique de la phase 7.

- **Niveau d'optimisation par unité, confirmé à grande échelle.** Sur 135 sources d'unités,
  122 correspondent de `-O2` à `-O4`, 7 exigent `-O2` (prédicat matérialisé des cannes :
  `TItemWpnCane`, `Broom`, `FlowerCane`, `ChaoBranch`, `OnCane`, `StarCane`,
  `TechnicalCrozier`) et 6 exigent `-O3` ou plus (`TItemWpnRod`, `OnRod`, `UnknownRod`, `Claw`,
  `Ray`, `OnWindCane`). Contre-épreuves `xfail_unit_predicate_o4.cpp` et `xfail_unit_opt_o2.cpp`.
  Les unités d'armes ne sont donc pas toutes compilées au même niveau.
- **Prédicat matérialisé par `subc`** : `int flag = (x & 0x20) != 0; if (flag) …` donne en `-O2`
  `tst r0,r0 ; subc r1,r1 ; add #1,r1 ; tst r1,r1 ; bt` (variante du `movt` de la phase 6).
- **`this` rangé sur la pile dans un constructeur** (`mov.l r4,@r15` puis relectures) : c'est le
  code de `-O3`/`-O4` quand le constructeur appelle une méthode de l'objet après avoir écrit
  nom et taille (`init()` des cannes `Rod`) ; en `-O2`, `this` reste dans r14.
- **Affectation chaînée** : `scale.x = scale.y = scale.z = 1.0f` écrit +0x23C, puis +0x238,
  puis +0x234 (évaluation de droite à gauche) — l'ordre inverse des champs dans l'image le
  signale (`Harisen`, `Nyoibou`, `Club`, `IkedaSythe`).
- **`switch` sur une globale** : `switch (dat_8C4794F0) { case 1: … case 3: … }` donne la suite
  `cmp/eq #1 ; bt ; cmp/eq #3 ; bt ; bra fin` (slot 57 des armes).
- **Octet non signé passé à un `int`** : `mov.b` puis **deux** `extu.b` (`TItemObjTecBook`, les
  comparaisons `f_0138 == 5`) ; vers un paramètre `unsigned char`, un seul
  (`xfail_u8_param.cpp`).
- **Paramètre `short`** : un `s16` passé sans `exts.w` (`mov.w @(r0,r4),r5`) révèle un
  paramètre `short` (`FUN_8c04aafc`, `FUN_8c04ac08`, `FUN_8c0344f0`).
- **Destructeur parent inline** : quand la classe mère a un destructeur vide défini dans la
  classe (`virtual ~TItemObject() {}`), le destructeur fille écrit sa vtable, teste `this`, écrit
  la vtable de la mère puis appelle le destructeur de la grand-mère (`~TItem`, 8C073870). C'est
  la signature des destructeurs de 58 octets des `TItemObj*` (`xfail_item_object_dtor.cpp`).
- **Disposition d'un `if` imbriqué** : `if (k != 2) { if (d != 3) A; else if (k == 0) B; else
  C; } else D;` reproduit l'image où le cas `k == 2` est placé en dernier (`HpRecover`,
  `TpRecover`) ; `if (k == 2) D; else if …` le place en premier.
- **Constante flottante non ronde** : le littéral de 8C24B95C vaut 0.040000010 et non 0.04f ;
  il faut l'écrire `0.04000001f` (`SunShade`, `Umbrella`).

## Contre-épreuves ajoutées

| Fichier | Changement unique | Effet |
|---|---|---|
| `xfail_unit_opt_o2.cpp` | constructeur de `TItemWpnRod` en `-O2` | `this` reste dans r14 (1 fonction) |
| `xfail_unit_predicate_o4.cpp` | slot 49 de `TItemWpnCane` en `-O4` | le prédicat matérialisé disparaît (1 fonction) |
| `xfail_u8_param.cpp` | paramètres `unsigned char` au lieu de `long` | un seul `extu.b` (1 fonction) |
| `xfail_item_object_dtor.cpp` | `~TItemObject` déclaré hors ligne | appel de `~TItemObject` au lieu de l'inline (1 fonction) |

Chaque fichier a été vérifié dans les deux sens : la variante sans le changement correspond.

## Écarts non résolus

| Cible | Essais | Statut |
|---|---|---|
| Slot 52 de `TItemWpnBlade`, `RikoBlade`, `OnBlade`, `Chacram`, `SBeat` ; slot 52 de `MachineGun` ; slot 49 de `SpreadNeedle` | appels libres avec `this` explicite, pointeur local, accesseur inline, boucle (`-O4,p`), types des paramètres, `-O0` à `-O4`, `-O*,s/p` | l'image charge `this` (`mov r14,r4`) **en dernier**, dans le délai du `jsr`, pour un appel qui suit un autre appel ; mwshc 2.4 le charge en premier. Seul cet ordre diffère. Hypothèse : autre version du compilateur ou option non trouvée |
| Slot 54 de `TItemWpnMuramasa`, `SealNodachi`, `Bag` (`new` d'un `TItemTimerEvent` dérivé à constructeur inline) | paramètre `unsigned short`/`long`/`unsigned long` dans le constructeur inline et la base, cast à l'appel | le `u16` +0xE6 est chargé dans r1 au lieu de r6 (2 octets) |
| Créations de PNJ (`TObjNpc*_create`, 206 et 212 octets, 37 fonctions) | constructeur inline de la classe dans `create`, `TObjControl` 0x24 | même problème d'ordre de `this` à l'appel du constructeur de base, et copies de `Vec3` entrelacées différemment ; abandonné |
| Constructeurs de 11 armes (`OriginalShot`, `Psychowand` : tableaux construits par `__construct_array` ; `BasyoSen`, `Fast`, `FreezeBeam`, `RocketPunch`, `OnRocketPunch`, `Tessen`, `ThunderCane`, `YasumuraShiki2`, `YasuMachineGun`) | relevé assisté, affectations chaînées | allocation des registres autour de `f_01FC \|= …` ou membres à constructeur ; non retenus |
| Slot 49 de `TItemWpnMagicalPiece` (tableau local de 11 objets construit par `__construct_array`) | non tenté | — |

## Impasses

- **Édition de liens complète avec `mwldshx`** (piste R1) : lier l'objet d'une unité et comparer
  toute la plage, literal pools et alignement compris. Non tentée : il faudrait reconstruire
  aussi les données de l'unité (noms de classes lus par `TItemWpnX_name`, vtables, `.rodata`,
  pool de chaînes), que les sources actuelles ne font que référencer (`extern` + `@sym`). La
  comparaison fonction par fonction couvre déjà code, pools et remplissage ; seule la position
  relative des fonctions dans l'unité n'est pas testée (elle l'est indirectement par l'ordre de
  définition, qui conditionne l'inlining).
- **Créations de PNJ** : voir ci-dessus.

## Frontières d'unités douteuses (non modifiées)

`symbols/translation-units.csv` appartient au chantier 5 ; ces remarques sont transmises :

1. **8C033FCC–8C034440** : dix unités d'une fonction (`TObjAreaWarpForest`, `TObjMapWarpForest`,
   `TObjWarpBoss_8C034054`, `TObjQuestCol`, `TObjQuestColA`, `TObjBgmCol_8C034120`,
   `TObjItemLight_8C034164`, `TObjCityMainWarpChallenge_8C0341A8`, `TObjRaderCol_8C0341EC`,
   `TObjContainerAbeEnemy`) puis six créations rangées dans `TCharaMaking` : ce sont seize
   fonctions de création du même modèle, consécutives, probablement d'une seule unité (une
   fabrique). L'indice `class` les a coupées par classe.
2. **`TObjRain`** (8C0800C4) contient les fonctions de `TObjTank` (8C080404–8C0805D8) ;
   **`TItemProUnit`** (8C17B444) commence par six fonctions de `TItemWpnScythe` ;
   **`TItemWpnUnknownMachineGun`** (8C25F3D4) contient `UnknownCane`, `UnknownClaw`,
   `UnknownHandGun`, `UnknownRifle` et `vt8C28BC80` : partout ailleurs, une arme = une unité
   (`create`, constructeur, destructeur, virtuelles), ce qui suggère des frontières manquantes.
   À l'inverse, `TItemWpnHandGun` contient `TItemWpnHandGunSilent` et se recompile en entier
   dans un seul fichier, ce qui reste compatible avec une seule unité.
3. **`TItemWpnFrameVisit_8C1ABE94`** : une fonction (`TItemWpnFrameVisit_create_TItemShootParticle`)
   au milieu de la zone `TItemShoot*` (8C1ABxxx) ; c'est un rappel stocké par le constructeur de
   `TItemWpnFrameVisit`, défini plus probablement dans l'unité des tirs.

## Contradictions et précisions sur les symboles existants

Fichiers d'autres chantiers, non modifiés :

1. **`TItemObject`** (`class-fields.csv`) : les octets +0x138, +0x140, +0x141 sont des `u8`
   (déjà) ; le pointeur +0x13C (porteur, un joueur) et +0x138 manquent. Le destructeur de
   `TItemObject` est **inline et vide** dans les classes filles (en plus de l'exemplaire hors
   ligne 8C0E78E8).
2. **`vt8C26E5CC`** (base des armes, nom d'exécution `TItemEquipBase`) : le slot 48 (vtable
   +0xC8) prend `(Vec3 *, long, long, long)` et rend une valeur testée ; le slot 33 (+0x8C) rend
   une valeur comparée à 1 ; le slot 23 (+0x64) est appelé sans argument. `f_0224` n'est écrit
   qu'avec de petites constantes (signe non tranché). Les champs +0x38, +0x1BC (parent des
   événements), +0x1C0 (drapeaux, `|= 0x20`), +0x1D4, +0xE6 (`u16`) sont utilisés par les armes.
3. **Paramètres** : `FUN_8c04aafc` et `FUN_8c04ac08` prennent un `short` en second paramètre,
   `FUN_8c0344f0` un `short` en second ; `FUN_8c075444` prend des entiers (promotion des `u8`).
4. **Globales sans nom** : 8C4794F0 (mode de rendu lu par le slot 57 des armes, valeurs 0 à 3),
   8C291C20 (table de 5 paramètres de tir de `TItemWpnSpreadNeedle`), 8C4ED1C0/8C4ED1C4 (lus par
   les créations de PNJ), 8C4ECFD4 (tâche parente de `TObjQuestCol`/`TObjQuestColA`).
5. **`TObjControl`** : sizeof 0x24 (allocation de 36 octets dans les créations de PNJ).
6. Les fichiers d'unités nomment `FUN_8c17302c` (nommée `float_step_toward` par analyse) d'après
   son adresse ; ce n'est pas une contradiction.
7. Aucune source de ce chantier ne nomme `current_area`.

## Commandes

```bash
python3 tools/match_units.py                 # unités complètes / partielles
python3 tools/match_units.py --unit TItemWpnRod
python3 tools/match_units.py --check         # rend 1 si une unité @unit n'est pas complète
tools/run_proofs.sh                          # suite complète (≈ 11 s)
tools/run_proofs.sh tests/mwshc/units/TItemWpnRod.cpp
python3 tools/mw_compare.py --diff tests/mwshc/units/TItemWpnBlade.cpp
python3 tools/mw_compare.py tests/mwshc/units/TItemWpnCane.cpp -O4   # autre niveau
python3 tools/coverage.py --no-append        # matched, matched_bytes_pct, units_complete
python3 tools/match_candidates.py --emit-dtors tests/mwshc/dtors.cpp \
        --skip 8C0A9FDC,8C0AB0B8,8C0ABC4C   # saute aussi les destructeurs des unités
```

## Fichiers

| Fichier | Rôle |
|---|---|
| `tools/match_units.py` | unités complètes / partielles, `--unit`, `--check` |
| `tools/coverage.py` | colonne `units_complete` |
| `tools/mw_compare.py`, `tools/run_proofs.sh`, `tools/match_candidates.py` | sources d'unités dans `tests/mwshc/units/` |
| `tests/mwshc/units/*.cpp` | 135 sources d'unités (76 complètes `@unit`, 59 partielles `@unit-partial`) |
| `tests/mwshc/include/item_weapon.h`, `item_object.h` | base des armes, `TItemObject`, macros |
| `tests/mwshc/object_creates.cpp` | famille des 90 créations de 48 octets |
| `tests/mwshc/xfail_unit_opt_o2.cpp`, `xfail_unit_predicate_o4.cpp`, `xfail_u8_param.cpp`, `xfail_item_object_dtor.cpp` | contre-épreuves |
| `tests/mwshc/dtors.cpp` | régénéré (418 destructeurs) |
| `tests/mwshc/items.cpp`, `floats.cpp` | fonctions déplacées dans les unités |
| `symbols/proofs.csv` | 1 446 lignes (+590) |
