# 232 — Phase 128, lot 6 : autre build de mwshc, hygiène des pragmas d'inlining

_Chantier de `specs/127-near-9/` (US4, lot 6). Worktree `phase128-6`. Trois volets : retirer les zones
`#pragma auto_inline off` inutiles (docs/231-near-8-lot1.md), chercher un autre build de mwshc pour P8.2680,
essayer les builds sur onze petites `near` du jeu. 2026-12-07._

## Bilan

- **Hygiène** : 16 zones retirées sur 17, dans 11 fichiers. Objets identiques fonction par fonction
  (empreinte de chaque fonction, octets et relogements). Une zone gardée : `str_can_t_create_ADXT_BGM_d.cpp`
  255-260 (l'objet change, voir plus bas).
- **Builds** : aucun autre build public de mwshc trouvé. Rien téléchargé. `tools/external/` inchangé.
- **Essai des builds présents** sur les onze `near` (dix fichiers) : aucune `near` ne passe. Le build actuel
  (`r3ide`) reste le meilleur partout. Le build de mai (`r3`) fait aussi bien sur quatre `near`, mais il casse
  des preuves du même fichier.
- **Angle de la source** : `register` ne change aucun octet (pattern **P8.2840**, nouveau). L'ordre des
  fonctions dans le fichier ne baisse aucun écart. Les prototypes et les types ont été balayés en phase 127
  (docs/231-near-8-lot2.md) ; quelques formes de plus sur 8C21F124 : sans gain.
- **Conclusion sur P8.2680** : l'hypothèse d'un autre build reste ouverte mais n'est pas testable. Aucun build
  connu ne déplace l'instruction remontée.
- **Fonctions gagnées** : 0. Aucune `@addr` perdue.
- **Contrôles** : `tools/run_proofs.sh` sur les 20 fichiers touchés : 20/20, 678 fonctions justes, 0 échec.
- **Patterns** : P8.2840 (nouveau, avec sa ligne d'index) ; ligne « Phase 128 » sous P8.2680.

## 1. Hygiène des zones `auto_inline off`

Méthode : copie au brouillon sans la zone, compilation, empreinte sha1 de chaque fonction (octets et
relogements) comparée à celle du fichier d'origine (script `objhash.py`, qui reprend `compile_source` de
`tools/mw_compare.py`). Puis retrait dans le fichier et `tools/run_proofs.sh`.

| Fichier | Lignes retirées | Fonctions de l'objet | Résultat |
|---|---|---:|---|
| `TAdTitleMenu.cpp` | 585, 608 | 28 | identique, retiré |
| `TBoss2Mine.cpp` | 36 (jusqu'à la fin) | 23 | identique, retiré |
| `TBoss3VoloptP02.cpp` | 58 et `inline_depth(2)` en 59 | 42 | identique, retiré |
| `TEndingScene.cpp` | 161, 231 | 8 | identique, retiré |
| `TLoadCtrl.cpp` | 199, 277 | 9 | identique, retiré |
| `TLobby.cpp` | 1879/1896, 1971/1998, 2000/2037 (trois zones) | 106 | identique (une à une et ensemble), retiré |
| `TNpcPlayer.cpp` | 2117 et `inline_depth(4)` en 2118 | 66 | identique, retiré |
| `TObjEneBm3Fly.cpp` | 47 (jusqu'à la fin) | 27 | identique, retiré |
| `TObjEneMe1Canadin.cpp` | 828, 848 | 45 | identique, retiré |
| `TWindowSubItem.cpp` | 567, 794 | 27 | identique, retiré |
| `TWindowSubSymbolChat.cpp` | 39 (jusqu'à la fin) | 25 | identique, retiré |
| `str_can_t_create_ADXT_BGM_d.cpp` | 255, 260 | 14 → 15 | **gardé** |

- Les deux `inline_depth` (TBoss3VoloptP02, TNpcPlayer) suivaient la ligne `auto_inline off` de la même zone.
  Retirés avec elle : l'objet reste identique sans eux.
- `str_can_t_create_ADXT_BGM_d.cpp` : sans la zone, mwshc émet en plus une copie hors ligne de
  `snd_bgm_stop_all` (88 octets) et l'empreinte de `snd_play_jingle` change. Les 14 preuves passent encore
  (relogements masqués), mais l'objet n'est pas identique. Docs/231 la classait « inutile » parce que les
  `@addr` passaient ; le critère de ce lot (objet identique) la garde.
- `tools/run_proofs.sh` sur les 11 fichiers : 11/11, 386 fonctions justes (inchangé).

## 2. Builds de mwshc

### 2.1 Recensés sur la machine

Recherche de `mwshc*.exe` et de `MW C-C++ SH.dll` dans `tools/external/` (taille, sha256 tronqué).

| Build | Où | Taille | sha256 | Sélection |
|---|---|---:|---|---|
| mwshc 2.4, 21 mars 2000 (R2_FC4) | `codewarrior-dc/Command_Line_Tools/` ; aussi `dc-gcc-cw/x/CodeWarrior/Katana10`, `Katana10.1`, `Katana11` | 1 249 280 | `23fd6265e00e054e…` | défaut (`mars`) |
| mwshc 2.4, 12 mai 2000 (R3 3.02) | `dc-gcc-cw/x/CodeWarrior/SDK2.00/Tools/Command_Line_Tools/` | 1 250 816 | `4daa8483a5e33e1a…` | `// @compiler r3` |
| plug-in R3, PE du 2 juin 2000 | `dc-gcc-cw/x/CodeWarrior/SDK2.00/bin/plugins/Compiler/` | 1 057 280 | `88127549059a8624…` | `// @compiler r3ide` |
| plug-in R2_FC4, PE du 28 mars 2000 | `dc-gcc-cw/x/CodeWarrior/Katana10*/Bin/Plugins/Compiler/`, `Katana11` | 1 054 720 | `694d6af9c7b41692…` | `MWSHC_PLUGIN` |
| plug-in R1-FC4, PE du 16 juin 1999 | `Katana9`, `EuSDK9`, `SDK1.55` | 1 361 408 | `d13af14874c00286…` | `MWSHC_PLUGIN` |
| plug-in R1, PE du 21 avril 1999 | `EuSDK8` | 1 359 360 | `71c20a88968f66b1…` | `MWSHC_PLUGIN` |

Ce sont les six binaires de docs/50 (§1.1 et §6.5). Rien de neuf sur la machine.

### 2.2 Recherche publique (archive.org d'abord)

- Recherche avancée archive.org (`advancedsearch.php`), 25 requêtes : « codewarrior superh », « codewarrior
  dreamcast », « codewarrior sh », « metrowerks superh », « codewarrior hitachi », « mwshc », « codewarrior
  sega », « superh », `title:(codewarrior)`, « metrowerks », `identifier:compiler-* AND (dreamcast OR superh
  OR sh4 OR hitachi OR mwshc)`, `identifier:*mwshc*`, recherches dans les descriptions (codewarrior +
  dreamcast, superh + codewarrior, metrowerks + sega, katana + metrowerks), « CodeWarrior for SuperH »,
  « CodeWarrior for Dreamcast »… Résultats : les items déjà connus (`dc-gcc-cw.tar`, `cw_consoles`,
  `dc_sdks`, `official-katana-sdks`) et trois items neufs depuis docs/50 :
  `sega-dreamcast-katana-sdk-r10-1-inventory`, `-r11b-inventory` (2026-10-27) et `-r9-inventory`. Ce sont des
  inventaires texte, sans binaire. Lus (fichiers texte seulement) : R10.1 et R11b citent `mwshc.exe`
  « 2.4 Engineering Build » de 1 249 280 octets et le plug-in de 1 054 720 octets (donc le build de mars et
  R2_FC4) ; R9 cite le plug-in R1 (1 361 408 octets).
- La série `compiler-*` d'archive.org (Metrowerks PSP, PS2, GC/Wii, NDS, Palm ; Hitachi SHC ; Microsoft eVC
  SuperH) n'a aucun CodeWarrior SH.
- `cw_consoles` relu : dossiers NDS (`cw_ds-*` = Nintendo DS), DSi, NGC, Wii, PS ; aucun Dreamcast.
- `codewarrior-6.0` (CW Pro 6, ISO « Tools » et « Ref ») : CodeWarrior de bureau ; aucune cible SH annoncée.
  Non téléchargé (règle : seulement mwshc).
- Fil dreamcast-talk « Codewarrior Patched for Dreamcast & SuperH Development » (docs/50 §6.1) : toujours
  HTTP 403 ; aucune capture Wayback (`available` et CDX vides). L'item archive.org qu'il annonce reste
  introuvable par la recherche. Deux recherches web : rien d'autre.
- **Conclusion** : aucun autre build public de mwshc trouvé. Aucun téléchargement.

## 3. Essai des builds présents

Méthode : copie au brouillon, la seule `near` passée en `@addr`, puis compilation du fichier entier avec chaque
build (`mars` et `r3` par l'étiquette `@compiler`, plug-ins par `MWSHC_PLUGIN`). Écart en octets de la `near`
(`tools/mw_compare.py`, relogements masqués) et nombre de fonctions justes du fichier (témoins). Les dix
fichiers sont en `// @compiler r3ide`. Le plug-in R1 n'a pas été rejoué : docs/50 §6.5 le donne identique à
R1-FC4.

| `near` | Nom | `r3ide` (actuel) | `mars` | `r3` (mai) | R2_FC4 | R1-FC4 |
|---|---|---|---|---|---|---|
| 8C10ECC4 | `npc_ctrl_update_low_hp_flags` | 6 (62/63) | 6 (38/63) | 6 (48/63) | 6 (38/63) | 424 (0/63) |
| 8C10DB58 | `TNpcPlayer_choose_attack` | 6 (62/63) | 33 (38/63) | 33 (48/63) | 33 (38/63) | 491 (0/63) |
| 8C120550 | ctor `TObjNpcBase` | 10 (17/18) | 10 (11/18) | 10 (15/18) | 10 (11/18) | 394 (0/18) |
| 8C140734 | `state_request_textures` | 5 (11/12) | 17 (9/12) | 5 (9/12) | 17 (9/12) | 401 (1/12) |
| 8C215664 | `TWindowDD_WS_Func::render` | 4 (83/84) | 459 (66/84) | 459 (68/84) | 459 (66/84) | 556 (6/84) |
| 8C02DF90 | `TProtocol::cmd_0E_handler` | 6 (90/91) | 134 (78/91) | 18 (78/91) | 134 (78/91) | 182 (9/91) |
| 8C21F124 | ctor `TObjPlayerEnding` | 6 (8/9) | 24 (6/9) | 24 (6/9) | 24 (6/9) | 226 (1/9) |
| 8C1D5E64 | `vt8C2823C4::draw` | 4 (1/2) | 78 (1/2) | 78 (1/2) | 78 (1/2) | 481 (0/2) |
| 8C19547C | `sub6x60_handler` | 3 (15/16) | 3 (14/16) | 3 (15/16) | 3 (14/16) | 130 (2/16) |
| 8C124EC4 | ctor `TObjEneBalClawBody` | 4 (49/50) | 44 (30/50) | 44 (32/50) | 44 (30/50) | 570 (0/50) |
| 8C19804C | `place_part_triplet` | 8 (18/19) | 234 (15/19) | 234 (15/19) | 234 (15/19) | 209 (3/19) |

- Aucun build ne prouve une `near`. Aucun ne baisse un écart sous celui de `r3ide`.
- R2_FC4 donne partout les mêmes nombres que mars (attendu, docs/50 §6.4).
- `r3` égale `r3ide` sur 8C10ECC4, 8C120550, 8C140734 et 8C19547C, mais perd des preuves témoins dans chaque
  fichier (de 1 à 15 fonctions).
- P8.2680 : sur 8C19547C, l'écart (`add #20,r1` avant la lecture de l'étage) est le même avec mars, `r3`,
  R2_FC4 et `r3ide`. Sur 8C124EC4 et 8C215664, les autres builds font bien pire. Aucun build connu ne place
  l'instruction comme l'image. La lecture de P8.2680 tient : il faudrait un build plus récent que juin 2000
  (docs/50 §6.6 : jeu lié vers mi-2001), introuvable.
- Pas d'étiquette `// @compiler` nouvelle ni de modification d'outil : aucun gain à servir.

55 compilations par script (11 `near` × 5 builds), hors plafond des variantes écrites.

## 4. Angle de la source : `register`, ordre des fonctions, prototypes

### 4.1 `register` (P8.2840)

- 8C19547C : `register long floor, area`, `register long rt`, copie `register Cmd6x60 *c` lue pour la zone,
  paramètre `register Cmd6x60 *cmd` : empreinte de la fonction identique à la forme du fichier (3 octets).
- 8C10ECC4 : `register float tp`, `register float mx`, les deux, déclaration séparée `register float tp, mx`,
  `mx` déclaré d'abord : 6 octets ; empreinte identique pour les formes `register` seules.
- 8C21F124 : `register EndPlacement *pl` : 6 octets, identique.
- Fichier témoin au brouillon (boucle d'appels, deux locales) : objets identiques avec et sans `register`,
  mars et `r3ide`, `-O0` et `-O4`. En `-O0`, mwshc met déjà les locales en registres (r12, r13).
- Lecture : le mot-clé est ignoré. Ce n'est pas une variante.

### 4.2 Ordre des fonctions dans le fichier

Script `order.py` : le bloc de la `near` (commentaire et corps) déplacé en fin de fichier, puis avant la
première `@addr`.

| `near` | En fin de fichier | En tête |
|---|---|---|
| 8C10ECC4 | 6 | 6 |
| 8C10DB58 | erreur de compilation | erreur |
| 8C120550 | 10 | 10 |
| 8C140734 | 431 | erreur |
| 8C215664 | 1 027 | erreur |
| 8C02DF90 | 6 | 6 |
| 8C21F124 | 199 | 6 |
| 8C1D5E64 | 4 | 4 |
| 8C19547C | 3 | 3 |
| 8C124EC4 | 4 | 4 |
| 8C19804C | 8 | 8 |

- Les erreurs viennent de déclarations placées entre les fonctions (types, aides). Les hausses (431, 1 027,
  199) viennent des aides en ligne et des fonctions définies plus haut, qui s'inlinent alors autrement.
  Ailleurs l'écart ne bouge pas : mwshc ne tient pas compte de la place de la fonction dans l'unité.

### 4.3 Prototypes et autres formes

- Les prototypes des appelés, le type des paramètres et de retour des aides et de `operator==` ont été balayés
  en phase 127 (« angle des types », docs/231-near-8-lot2.md, 8 à 26 variantes par `near`). Pas refait.
- 8C21F124 (même signature que P8.2680 : littéral 0xB0 de `rot_y` chargé un cran trop tôt) : `rot_y = pl->rot_y`
  (260), `rot_y` lu avant la copie de `pos` (187), `pl` déclaré avant `f_037C = 1` (6).
- Variantes écrites : 13 (dans les plafonds). Scripts : 22 compilations d'ordre, 4 de contrôle `register`.
  Pas de `permute.py`.

## 5. Fichiers modifiés

- Hygiène : `tests/mwshc/units/` `TAdTitleMenu.cpp`, `TBoss2Mine.cpp`, `TBoss3VoloptP02.cpp`,
  `TEndingScene.cpp`, `TLoadCtrl.cpp`, `TLobby.cpp`, `TNpcPlayer.cpp`, `TObjEneBm3Fly.cpp`,
  `TObjEneMe1Canadin.cpp`, `TWindowSubItem.cpp`, `TWindowSubSymbolChat.cpp`.
- Une ligne « Phase 128 » sous chaque `near` : `TNpcPlayer.cpp` (deux), `TObjNpcBase.cpp`,
  `TObjCMLoadPlDataReq.cpp`, `TWindowDD.cpp`, `TProtocol.cpp`, `TObjPlayerEnding.cpp`, `vt8C2823C4.cpp`,
  `subcommand_handlers_8C1951DC.cpp`, `TObjEneBalClawClaw.cpp`, `TWindowSubCustomEquip.cpp`.
- `docs/45-codegen-patterns.md` : P8.2840 et sa ligne d'index ; ligne « Phase 128 » sous P8.2680.
- Ce document.
- `tools/run_proofs.sh` sur les 20 fichiers : 20/20, 678 fonctions, 0 échec.

## 6. Points à trancher

1. Zone de `str_can_t_create_ADXT_BGM_d.cpp` 255-260 : gardée (objet différent, preuves justes). La retirer
   quand même si le critère est « les `@addr` passent » ?
2. P8.2680 : sans nouveau build, rien ne départage. Les onze `near` restent des impasses de registres ou
   d'ordonnancement ; ne pas les rouvrir par la source sans fait nouveau.
3. Le fil dreamcast-talk (docs/50 §6.1) reste la seule piste : l'utilisateur peut l'ouvrir dans un navigateur
   et relever l'identifiant archive.org.

## 7. Auto-contrôle

20 mesures tirées au hasard (graine 2026) parmi les 55 du §3, recompilées : écart et nombre de fonctions
justes identiques, **20/20**. Les empreintes du §1 ont été prises avant et après chaque retrait.
