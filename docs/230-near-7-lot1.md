# 230 — Phase 126, lot 1 : constructeurs `near` du jeu

_Chantier de `specs/125-near-7/` (US1, lot 1). Cinq `near` : trois constructeurs `TObjPlayerBase` (28 octets
chacun), `TObjAction` (14), `TObjNpcBase` (10). Méthode : lire l'écart instruction par instruction
(`mw_compare.py --diff`), nommer une hypothèse, puis l'essai ciblé. 2026-12-07._

## Bilan

- **Aucune fonction gagnée.** Les cinq `near` gardent leur écart : 28, 28, 28, 14, 10.
- **Cause nouvelle lue** pour `TObjAction` (P8.2720) : une boucle du corps relit la base `0x2C0` du tableau
  `status` ; ce lien fait remonter le littéral `0x2C0` en tête du bloc de `__construct_array`. Rompre le lien remet
  l'appel dans l'ordre de l'image, mais déplace l'écart ailleurs (25 octets, ou 4 octets avec une forme lourde).
- **Pattern** : P8.2720 (docs/45, index et section).
- **Fichiers** : une ligne « Phase 126 » sous chaque `near`, aucun code changé.
- Aucun pragma, aucun `volatile`, aucun `@flags` changé, aucune structure locale, aucune écriture morte.

## Tableau

Écart en octets (`mw_compare.py`, copie avec la seule `near` en `@addr`). « Var. » : formes écrites une à une.
« Bal. » : compilations par script (comptées à part). « Perm. » : minutes de `permute.py` (`--jobs 2`).

| Adresse | Nom | Écart avant → après | Var. | Bal. | Perm. | Cause |
|---|---|---|---:|---:|---|---|
| 8C01E920 | ctor `TObjPlayerBase` (id, type, data) | 28 → 28 | 15 | 199 | 0 (voir ci-dessous) | ordre et registres de +0x5D8 à +0x5F8 |
| 8C01EF50 | ctor `TObjPlayerBase` (spawn) | 28 → 28 | (commun) | (commun) | 15 (graine 22) | idem (début commun) |
| 8C01F4F0 | ctor `TObjPlayerBase` (VisualConfig) | 28 → 28 | (commun) | (commun) | 15 (graine 21) | idem (début commun) |
| 8C043774 | ctor `TObjAction` | 14 → 14 | ~95 | 273 | 31 | lien de `0x2C0` avec la boucle (P8.2720) ; rompu : registres de `crypt.init` (25) ou `l_314` (4) |
| 8C120550 | ctor `TObjNpcBase` | 10 → 10 | 7 | 64 | 25 | registre du zéro (r4 contre r6) |

## 8C01E920, 8C01EF50, 8C01F4F0 : constructeurs de `TObjPlayerBase` (28)

- **Écart lu** (bloc entre l'appel de `PcZero3` et celui de `PcSpawnList`) : mêmes instructions, ordre et registres
  différents à partir du rangement de `warp.delay` (+0x5D8). L'image charge `0x5D8` dans r0 avant de relire `this`,
  met `0x5EC` en r3, l'adresse de `scale.x` en r4, charge `0x5F8` dans r0 **avant** le rangement de `scale.x`, puis
  prend r8 (préservé) pour l'adresse de `scale.y`. mwshc relit `this` d'abord, calcule l'adresse de `scale.x` dans
  r0 (libre chez lui), donc `0x5F8` vient après. Les trois constructeurs ont exactement le même écart.
- **H1 : frontières des structures membres.** Les champs à l'offset 0 de leur structure (`delay`, `scale.x`,
  `leader`) sont ceux de l'écart. Essais : `PcWarp`+`PcScale`+`PcNpc` en une structure, `PcScale`+`PcNpc`,
  `PcWarp`+`PcScale`, `PcZero3` dans `PcWarp`. **Rejetée** : le bloc compilé est identique octet pour octet (le
  reste de la fonction change ailleurs : 183 à 184, ou 34).
- **H2 : forme des initialisations.** Littéraux (`0.0f`, `0`, `0L`, `1.0f`, `1.0`, `1`, `0xFFFF`, `65535`,
  `(unsigned short)-1`), corps ou liste d'initialisation, ordre écrit `z, y, x` : 100 combinaisons (script).
  **Rejetée** : 28 partout.
- **H3 : types des champs** (`delay`, `angle_y`, `index` en `long`, `unsigned long`, `int`, `unsigned int`) :
  64 combinaisons, 28 partout. `delay = angle_y = 0` en chaîne : 390.
- **H4 : option du greffon.** Les sept octets de panneaux qui changent le code (docs/229-lot1), valeurs 0 à 5 :
  35 compilations, toutes pires (522 à 1 185). `#pragma exceptions on` autour des trois constructeurs : 1 054.
- **H5 : littéral « lié » à une boucle** (mécanisme de P8.2720 : un littéral partagé avec une boucle passe en tête de
  son bloc ; l'image semble traiter `0x5D8` et `0x5F8` ainsi). Diagnostic seulement (le sens change) : une boucle en fin
  de 8C01E920 qui écrit `npc.leader`, `warp.delay` ou `npc.index` ne change rien au bloc ; sur `scale.y`, `scale.z`
  ou `warp.angle_y`, le bloc change mais s'éloigne de l'image. La boucle de `PcEquip` ôtée : bloc identique.
  **Rejetée** : aucune boucle des trois constructeurs n'explique le lien.
- **`permute.py`** : il ne mute que le corps ; l'écart est dans les constructeurs des membres, avant le corps.
  15 minutes sur 8C01EF50 et 15 sur 8C01F4F0 (corps courts) : 28 (§ Permute des constructeurs).
  Rien sur 8C01E920 (5 109 essais sans gain en phase 122).
- **Cause de l'impasse** : ordonnancement avant allocation (le choix de r8 montre que l'image avait chargé tous
  les littéraux du bloc avant l'adresse de `scale.y`). Aucune forme de source connue ne déplace ce bloc vers
  l'image ; seules les boucles de diagnostic (sens changé) le bougent.

## 8C043774 : constructeur de `TObjAction` (14)

- **Écart lu** : seul le bloc de l'appel de `__construct_array(status, StatusSlot::StatusSlot, 0, 12, 5)` diffère.
  L'image : `mov #5,r0 ; mov.l r0,@-r15 ; mov.l @(4,r15),r4 ; mov #12,r7 ; mov.l 0x2C0,r1 ; mov #0,r6 ; mov.l ctor,r5`.
  mwshc : `mov.l 0x2C0,r1` en premier, puis `r5` avant `r6`.
- **Comparaison** : `TObjEneRe4Sorcerer` (8C0C8F6C, prouvé) et `TProtocol` (8C02CC88, prouvé) ont le même appel
  dans l'ordre de l'image, après un appel de constructeur de membre comme ici. Différence : pas de boucle sur le
  tableau.
- **H1 : la boucle de `status` crée le lien.** Diagnostics : sans la boucle de `status` (d1), ou sans la seule
  écriture de `type` (base `0x2C0`, d2), l'appel prend l'ordre de l'image ; sans `mult`/`frames`, ou avec la seule
  écriture de `type` (d3), la remontée reste. Une lecture de `0x2C0` hors boucle (d5) ou un rangement en
  `this + 0x2C0` hors boucle (d6) ne la provoquent pas. La boucle de `b_2FC` ou l'appel de `crypt.init` ôtés : la
  remontée reste. **Confirmée** (P8.2720).
- **H2 : rompre le lien sans changer la boucle émise.**
  - Indice signé : `status[(long)j].type` ou `long k = j;` (avec `j` non signé ; `unsigned long k` : 14), ou `long j`
    pour toute la boucle : **appel dans l'ordre de l'image**, mais l'appel de `crypt.init(entity_id)` change de
    registres (adresse de `entity_id` dans r0 au lieu de r3, `0x1D4` dans r0 au lieu de r1) et la copie `mov r4,r3`
    de la boucle de `b_2FC` sort du délai du `bra` : **25 octets**. Balayages : types de `i`, `j`, `k`, conditions,
    ordre des déclarations (64), forme de l'appel de `crypt.init` (10) : 25 au mieux.
  - Argument de l'appel : `(char *)this + 0x2C0` dans un appel explicite (le tableau sans constructeur, appel écrit dans
    le corps) rompt le lien ; `status`, `&status[0]`, `(char *)status`, une structure enveloppe (vide, avec
    `operator[]`, avec ou sans corps, englobant `attribute_flags` ou jusqu'à `l_314`) ne le rompent pas.
  - Forme la plus proche (brouillon `scratch-1/pta2/best.cpp`, **4 octets**) : membre
    `StatusArr { StatusSlot s[5]; StatusArr(void *p) { __construct_array(p, ctor, 0, sizeof(StatusSlot), 5); } }`
    initialisé par `blk((char *)this + 0x2C0)`, `StatusSlot` sans constructeur déclaré, plus `long _t413 = j;` dans la
    boucle et `long i` déclaré après `j` (ces deux derniers trouvés par `permute.py`, 985 essais). Reste le rangement de
    `l_314` juste après l'appel : `this` relu avant le littéral `0x314` (l'image fait l'inverse). Avec un appel
    explicite, ce rangement prend toujours cet ordre (sept formes : `ZeroLong` en liste d'initialisation, à argument,
    `l_314` rangé dans le constructeur de l'enveloppe, prototypes de `__construct_array`) ; avec l'appel engendré par
    le compilateur, il est juste. **Non gardée** : 4 octets restent, et la forme demande de renommer tous les
    `status[` du fichier (le brouillon passe par un `#define`).
- **H3 : options.** Sept octets de panneaux, valeurs 0 à 5 (35) : 14 au mieux. `-O3` : 39 ; `-O2` : 501.
- **`permute.py`** : 31 minutes en tout. Fichier (graine 31) : 7 993 essais, 14. Forme `StatusArr` (graine 5) :
  1 910 essais, 22 → 4. Formes à 25 (`long k = j`, graine 11 ; `long j`, graine 12) : retour à 14 en 1 413 et 1 266
  essais (la recherche préfère la forme liée).
- **Cause de l'impasse** : deux ordres incompatibles. L'appel engendré par le compilateur donne le bon rangement de
  `l_314`, mais il est lié à la boucle ; l'appel explicite (ou l'indice signé) rompt le lien, mais déplace
  l'écart (`l_314`, ou les registres de `crypt.init`).

## 8C120550 : constructeur de `TObjNpcBase` (10)

- **Écart lu** (forme du fichier : `use_second_vm` écrit avant `entity_flags`) : `0x3A8` en r5, `0x44000000` en r1,
  `this` en r3, comme l'image ; seul le zéro diffère (r4 chez mwshc, r6 dans l'image). Dans l'image, le rangement de
  `use_second_vm` vient après `entity_flags` et après le chargement de `0x374` : le zéro vit au-delà de r4 (0x374)
  et de r5 (0x3A8), d'où r6. Dans l'ordre de l'image (12), mwshc fait tourner tous les registres (zéro r5, `0x3A8`
  r1, `this` r4, `0x44000000` r3).
- **H1 : types des champs** (`use_second_vm`, `entity_flags`, `phase`), dans les deux ordres : 64 combinaisons,
  10 au mieux (forme du fichier).
- **H2 : écriture par une aide en ligne** (`set_flags`, `set_vm`, `set_phase`, une à la fois, dans les deux ordres) :
  10 et 12, inchangé.
- **H3 : lien de littéral** (P8.2720) : `0x374` et `0x3A8` sont déjà mis en commun dans les deux formes ; rien à
  rompre.
- **`permute.py`** : 25 minutes depuis l'ordre de l'image (graine 7) : 13 808 essais, retour à la forme du fichier
  (10).
- **Cause de l'impasse** : allocation. Aucune forme ne prolonge la vie du zéro sans faire tourner les autres
  registres.

## Points à trancher

1. **TObjAction, forme à 4 octets** : à garder comme point de départ d'une phase future ? Elle remplace la
   construction engendrée du tableau par un appel explicite de `__construct_array` dans un membre enveloppe, et
   demande de réécrire tous les accès `status[…]` en `blk.s[…]` (ou équivalent). Même sens, mais pas un gain.
2. **P8.2720** : le lien « littéral d'adresse de membre relu dans une boucle » peut expliquer d'autres `near` où un
   littéral monte en tête de bloc (famille P8.2680). À vérifier sur 8C0475C4 (`TObjAction::reset_all_status`, même
   classe, `mov r4,r1` avant `mov.l 0x2EC`).
3. **TObjNpcBase** : `#pragma opt_common_subs off` reste dans `units/TObjNpcBase.cpp` devant `run_task` (8C12073C,
   `@addr`). Hors de mon chantier ; P8.326 l'interdit dans une preuve. À relire par l'agent principal.

## Permute des constructeurs de `TObjPlayerBase`

- 8C01EF50 (graine 22) : 15 minutes, 8 078 essais, 28.
- 8C01F4F0 (graine 21) : 15 minutes, 7 791 essais, 28.
- Le corps ne touche pas le bloc fautif : résultat attendu.

## Écarts aux consignes

- `permute.py` sur `TObjAction` : 31 minutes cumulées (plafond 30), deux recherches en parallèle au plus.
- Variantes écrites sur `TObjAction` : environ 95 (plafond 100), dont une vingtaine de diagnostics qui changent le
  sens (jamais gardés).
- Aucun autre écart. Brouillon : `/tmp/essai/p126/scratch-1` (variantes `v/`,
  mesures `scores.txt`, recherches `pta*`, `pk1`, `plj`, `pnb`, `pp2`, `pp3`).

## Auto-contrôle

20 variantes tirées au hasard (graine 2026) parmi les 91 mesurées du brouillon (`scores.txt`), recompilées :
**20/20** donnent l'écart noté. Preuves : `tools/run_proofs.sh` sur les trois fichiers, 3/3 conformes,
452 fonctions identiques ; `mw_compare.py` : 347/347, 88/88, 17/17. Aucun processus laissé en arrière-plan.
