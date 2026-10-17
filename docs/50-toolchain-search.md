# 50 — Recherche des builds du compilateur et des en-têtes du Katana SDK

_2026-10-17. Phase 11, chantier US5. L'utilisateur a autorisé ce jour le téléchargement d'autres
versions de CodeWarrior for Dreamcast et du Katana SDK, **hors dépôt**. Fait suite à
[09](09-codewarrior-search.md) et [11](11-mwshc-verification.md)._

Rien de propriétaire n'entre dans le dépôt : tout est rangé dans `../misc/` (répertoire voisin,
hors de l'arbre git). Ce document ne cite que des URL, des noms de fichiers, des versions, des
empreintes et des noms d'API.

## Résumé

1. **Un second build de `mwshc` existe et tourne.** Il vient du kit japonais « Dreamcast SDK
   (SEGA Library) Ver. 2.00J » (CodeWarrior for Dreamcast **R3 Ver. 3.02**, 28 juillet 2000). Il
   s'annonce lui aussi « Version 2.4 (Engineering Build) », mais il est daté du **12 mai 2000**
   (`mwshc.exe`, sha256 `4daa8483…6a40b`). Il se lance sous wibo avec la licence livrée, sans
   rien changer.
2. **Il lève le cas 2 du blocage §9.** Les trois `create` à constructeur inline des portes
   (`TODoorAncient01/03/04`) se recompilent à l'octet avec ce build, avec la source déjà écrite
   (unités 9/9 au lieu de 8/9). C'est l'ordre `mov r0,r4 … jsr ; nop` de l'image, que le build du
   21 mars ne produisait jamais. Les cas 1, 3, 4 et 5 restent bloqués.
3. **Il retire deux artefacts de source.** Avec lui, la source « naturelle » correspond là où le
   build de mars exigeait un détour : l'accesseur `get_state()` de `TWindowSubGameEnd`
   (contre-épreuve `xfail_p8_u16_accessor.cpp`, qui passe) et le niveau `-O3` de
   `PSOV2Encryption` (l'unité passe en `-O4`, contre-épreuve `xfail_p10_o3_vs_o4.cpp`, qui passe).
4. **Mais aucun des deux builds ne couvre tout.** Avec le build de mai, 5 fonctions prouvées
   cessent de correspondre. Trois se réécrivent sous une forme qui marche (deux même avec les
   deux builds). Deux restent propres au build de mars : `TObjEneSlimeOne_draw_model_8C100470`
   et `load_texture_prs_pvm_large` (8C033D18). Bilan net du build de mai : +1 fonction, et
   un compilateur plus probable pour le jeu (voir l'indice `__sinit` ci-dessous).
5. **Les en-têtes du Katana SDK R10.1 sont récupérés.** 162 fichiers dans
   `../misc/katana-sdk-r10.1-include/Include/`, vérifiés blob par blob. 2 277 des 2 434 fonctions
   déclarées (93,5 %) sont définies dans les bibliothèques R10.1 déjà présentes. 691 noms de
   fonctions de `symbols/functions.csv` y ont un prototype.

## 1. Sources examinées

### 1.1 Archives téléchargées

| Archive | Source | Taille | Empreinte | Rangement |
|---|---|---|---|---|
| `DC-GCC-CW.tar.gz` (« Dreamcast GCC/Codewarrior Compilers », collection de 2026) | <https://archive.org/details/dc-gcc-cw.tar> | 300 726 411 | sha256 `c2f66e10758f5be47606d6d6a081d737b3d183ab9dfb166e01bc2b00792b135d` ; sha1 `1063287a…661f` (= sha1 de l'item) | `../misc/dc-gcc-cw/` (archive) et `x/CodeWarrior/` (extraction, partie GCC non extraite) |
| `SEGA Katana Dreamcast SDK R2.00J.ISO` (« Dreamcast SDK (SEGA Library) Ver. 2.00J », disque du 19 sept. 2000) | <https://archive.org/details/official-katana-sdks>, membre du zip `OFFICIAL KATANA SDKs.zip` | 464 191 488 | sha256 `bb5e276b3be9b0043846d11f5c01cedf223b9788c96dac5f5e464f6bcd4354b7` ; sha1 `da423d9f994dedae95a420dc6cb4069a1baead6f` | `../misc/katana-sdk-2.00j/` |
| `Include/` du Katana SDK R10.1 (162 fichiers, 1,5 Mo) | dépôt GitHub `Kochise/dreamcast-docs`, commit `58027aeb669a80aa783a6d2cdcd2d161fd50d359`, `SDK/EXES/INSTALL KATANA SDK/INPUT/R10.1_000518/Include/` (arbre `c9265520…e907`, non tronqué) | 1,5 Mo | chaque fichier vérifié par `git hash-object` contre l'arbre ; liste sha256 dans `SHA256SUMS` (sha256 de la liste : `61024e31…984da`) | `../misc/katana-sdk-r10.1-include/` |

Contenu de `DC-GCC-CW.tar.gz` (fichier `CodeWarrior/info.txt` de l'archive) : copies de
CodeWarrior extraites de huit kits. Les binaires du compilateur se répartissent ainsi :

| Kit | CodeWarrior for DC | `mwshc.exe` (ligne de commande) | Plug-in IDE `MW C-C++ SH.dll` |
|---|---|---|---|
| EuSDK8 | R1 | — | 1 359 360 o, PE du 1999-04-21, sha256 `71c20a88…2e84` |
| EuSDK9, Katana9 (R9), SDK1.55 (J) | R1-FC4 | — | 1 361 408 o, PE du 1999-06-16, sha256 `d13af148…ad76c` |
| Katana10, Katana10.1, **Katana11** | R2_FC4 | **identique au nôtre** : 1 249 280 o, « Mar 21 2000 », sha256 `23fd6265…c0f3` | 1 054 720 o, PE du 2000-03-28, sha256 `694d6af9…55c3` |
| **SDK2.00 (J)** | **R3 Ver. 3.02** (`readme_cw_R3002.txt`, 2000/07/28) | **nouveau** : 1 250 816 o, « May 12 2000 12:47:55 », sha256 `4daa8483a5e33e1a5644a2eed6de6644bfdae873a06e80a5527b13d53e76a40b` | 1 057 280 o, PE du **2000-06-02**, sha256 `88127549…cf62` |

Autres outils de SDK2.00 : `mwldshx.exe` nouveau (sha256 `8cc1c794…d12`) ; `mwasmshx.exe` et
`lmgr326b.dll` identiques à R10.1 ; `MSLRuntimeDC.LIB` nouveau (sha256 `c09f0d96…ec62`), sans
`startup.o` (le readme R3 le dit : « startup.src retiré » en 3.01).

Le readme japonais de R3 (lu, non recopié) dit : R3 ne vaut que pour la SEGA Library 2.xxJ ; les
utilisateurs des SDK 1.xxJ gardent R2 ; 3.00b → 3.00RC1 corrige un branchement lointain mal
calculé dans `if`/`switch` et change la section des initialiseurs statiques (`.init`, `.ctor`,
`___static_init_begin/end` dans le `.lcf`) ; 3.01 passe l'IDE en 4.07.

### 1.2 Repérées, non téléchargées

| Item archive.org | Contenu | Raison |
|---|---|---|
| `dc_sdks` (7,8 Go) | Katana R2, 4.01, 9, 10, 10.1, 11b ; SEGA Library 1.00J à 2.00J ; « CodeWarrior for SEGA Dreamcast 4.0-Koncool.zip » (23 Mo) | les SDK sont redondants avec ce qui est pris ; le zip « Koncool » est une diffusion pirate de 2003 en 11 disquettes (IDE 4.0, donc la ligne R1/R2) : écarté |
| `dreamcast-sdks`, `official-katana-sdks` (3,8 Go) | ISO de R2, R4, R9, R10.1, **R11b** (2001-02-27), 1.42J, 1.55J (3 CD), 2.00J, WinCE | R11b non pris : `Changes.txt` (lu, fichier texte seul) ne cite aucune mise à jour CodeWarrior, et la collection `dc-gcc-cw` donne pour Katana11 le même `mwshc` que R10.1 ; R11 retire en outre les en-têtes ACCESS que PSO utilise |
| `dcsdk-9e`, `sega-dreamcast-katana-sdk-r-9-installer-cd-rip.-7z`, `2016_SDK_Collection` | R9 Europe, R9, R10 | antérieurs à R10.1 |
| `cw_consoles` (6,2 Go, CodeWarrior pour consoles) | NDS, DSi, Wii, GameCube, PS1/PS2, N64 ; `updates_ftp.metrowerks.com.zip` | **aucun fichier Dreamcast** (listing du zip des mises à jour lu : CWNGPS, CWNIN1, CWPS*, CWPSNY*) |
| `dc-sdk-hdd` (10,9 Go), dev kits de studios | images de disques durs (NEC Interchannel 4,5 Go, Sting + FromSoftware…) | images brutes non listables à distance ; trop lourdes pour un indice incertain |

### 1.3 Requêtes et sites sans résultat

- Recherche web : « CodeWarrior for Dreamcast mwshc.exe download archive.org », « Katana SDK R11
  … shinobi include headers », « "Dreamcast SDK" "Sega Library" "Ver.2.00J" », « CodeWarrior for
  Dreamcast R3 Ver.3 セガ SDK 2.xxJ » : pas de page qui cite un autre build que ceux ci-dessus.
- Recherche avancée archive.org (`advancedsearch.php`) : « katana sdk », « dreamcast sdk »,
  « codewarrior dreamcast », « metrowerks dreamcast », « katana dev kit », « dreamcast development
  kit », « codewarrior sh » : les items du §1.1 et §1.2, rien d'autre.
- `sega-dreamcast-info-games-preservation.com` : pages de dev kits et de SDK anciens (Katana 0.40,
  1.0B2, source de Shinobi), sans CodeWarrior identifié.
- **Aucune version de `mwshc` postérieure au 12 mai 2000 n'a été trouvée.** Le plug-in IDE de R3
  (2 juin 2000) est le binaire de compilateur le plus récent connu.

## 2. Essais du build du 12 mai 2000

### 2.1 Lancement

```bash
export MWSHC_DIR=../misc/dc-gcc-cw/x/CodeWarrior/SDK2.00/Tools/Command_Line_Tools
tools/mwshc.sh -version        # « Version 2.4 (Engineering Build) Runtime Built: May 12 2000 »
tools/run_proofs.sh            # suite complète avec ce build
```

`tools/mwshc.sh` et `tools/run_proofs.sh` acceptaient déjà `MWSHC_DIR`. Ils rendent maintenant le
chemin absolu (`mw_compare.py` lance mwshc depuis un répertoire temporaire : un chemin relatif
donnait « Failed to resolve path to guest program »). Sans variable, rien ne change. `-help all`
donne exactement les mêmes options que le build de mars (seule la date diffère).

### 2.2 Suite de preuves

| Build | Fichiers conformes | Fonctions recompilées | Contre-épreuves |
|---|---|---|---|
| 21 mars 2000 (défaut) | 385 / 385 | 3 054 | 24 / 24 |
| 12 mai 2000 | 379 / 385 | 3 029 | 22 / 24 |

Écarts (tous les autres fichiers donnent le même résultat) :

| Fichier | Mars | Mai | Analyse |
|---|---|---|---|
| `units/TODoorAncient01/03/04.cpp`, `create` (8C0EF7B4, 8C0EFC0C, 8C0F0064), source déjà écrite | DIFF | **MATCH** | §9 cas 2 levé ; unités complètes 9/9 |
| `units/TWindowSubGameEnd.cpp` (ctor 8C198C54, `run_task` 8C198DA8) | MATCH | DIFF | avec `menu->state = (unsigned long)menu->state \| 0x10` et `unsigned long f = menu->state` (source naturelle, `build/p8-us1/w/gv.cpp`) : mai 4/4, mars 2/4 |
| `xfail_p8_u16_accessor.cpp` | échoue (attendu) | **correspond** | même constat : l'accesseur inline était un détour pour le build de mars |
| `units/TSetEvtDestroy.cpp`, `run_task` 8C187AEC | MATCH | DIFF (`exts.w r0,r1 ; mov r1,r0` contre `mov r0,r1 ; exts.w r1,r0`) | avec `if (!(event->flags & 8)) { event->flags \|= 8; …` au lieu du `short fl` local : **17/17 avec les deux builds** |
| `units/PSOV2Encryption.cpp` en `-O4` | 7/8 | **8/8** | le build de mai garde l'`extu.w` en `-O4` ; l'exception `-O3` (P3.8) disparaît |
| `xfail_p10_o3_vs_o4.cpp` | échoue (attendu) | **correspond** | idem |
| `units/TObjEneSlimeOne_8C100470.cpp` | MATCH | DIFF à +0x14 (ordre des chargements de `d->obj` et du modèle) | 5 variantes de source essayées : aucune ne correspond avec le build de mai |
| `units/unit_8C033D18.cpp`, `load_texture_prs_pvm_large` | MATCH | DIFF | l'image garde `mul.l` par `lit(0x800)`. Mars : une constante rangée dans une locale (`long sector = 0x800`) reste un `mul.l`. Mai : la constante est propagée puis réduite en `shll8 ; shll2 ; shll`. 7 variantes essayées (`<<`, masque, `short`, `unsigned`, ordre des opérandes) : aucune ne correspond avec le build de mai |

Les sources expérimentales de `build/` (166 fichiers, 4 485 fonctions marquées) donnent le même
résultat avec les deux builds, sauf les lignes ci-dessus. Les 12 fonctions « non recompilées »
des unités partielles (`// (non recompile…)`) : mars 0/12, mai 3/12 (les trois portes).

### 2.3 Les cinq cas du §9 avec le build de mai

| Cas | Fonction témoin | Résultat |
|---|---|---|
| 1 | slot 52 de `TItemWpnBlade` (8C077C24), 44 variantes de `build/p8-us1/blk/` | toujours bloqué : même sortie que mars (`mov r14,r4` en tête, `mov #35,r6` dans le délai) |
| 2 | `create` des portes | **levé** (3/3) ; créations de PNJ (37 fonctions), `TObjPlayerSet_create`, `TItemEffCane` : pas de source écrite, à tenter |
| 3 | `TSceneSora::load_assets` (8C09F48C) | bloqué |
| 4 | slot 57 de `TItemWpnRikoSlicer` (8C24AAB4) | bloqué |
| 5 | `vt8C26F888::draw_model` (8C080748) | bloqué |

Autres écarts du §9 rejoués (sources de `build/p10-us1/v/`, `build/p8-us1/w/`) : `vt8C28344C`
8C1E69D0, slot 42 de `TItemObjMoonAtomizer`, `battle_param_load`, `unit_8C18EFA0` 8C18F270,
`TItemMoney` (ctor) : inchangés.

### 2.4 Quel build pour le jeu ?

Indices pour un compilateur de la ligne R3 (mai 2000 ou plus récent) :

- les portes (cas 2), l'accesseur `u16` et le niveau unique `-O4` : la source la plus simple
  correspond avec le build de mai ;
- **sections des initialiseurs statiques** (essai : `struct A { A(); ~A(); int x; }; A a;`) : le
  build de mars range `___sinit_<fichier>` dans `.text` ; le build de mai le range dans une
  section **`.init`** et émet un pointeur `.p__sinit_<fichier>` dans `.data`. Dans l'image, les
  41 `__sinit` sont **hors du texte**, dans une petite zone de code au milieu des données
  (`8C28D390–8C28FAE4`, P1.8, P4.18), suivie de leur table (8C28FB30). C'est la disposition d'une
  section `.init` ; avec le build de mars, chaque `__sinit` serait resté dans le texte de son unité.

Indices contraires :

- les deux fonctions prouvées qui ne correspondent qu'avec le build de mars (§2.2) ;
- le **runtime** lié est celui de R2_FC4 / R10.x : `runtime_lib.c` correspond 44/44 avec le
  `MSLRuntimeDC.LIB` de R10.1, mais 38/43 avec celui de R3 3.02 (`___call_static_initializers`,
  `___ThrowHandler`, `FindExceptionHandler`, `UnwindStack`, `NextAction` diffèrent, et `startup.o`
  manque). L'image parcourt une table terminée par zéro (`___sinit__`, R2 et R3 avant RC1), pas
  l'intervalle `___static_init_begin/end` de R3 3.01+.

Hypothèse de travail : le jeu est compilé par un build de la ligne **R3 antérieur à RC1**
(3.00b, dont le `mwshc` du 12 mai serait le compilateur) ou par un build voisin, et lié avec le
runtime R2_FC4. Les deux fonctions « mars seulement » attendent une autre écriture, ou trahissent
un objet compilé plus tôt. Rien ne tranche encore : le build de défaut reste celui de mars.

## 3. Impasses et pistes

- **Plug-ins IDE** (`MW C-C++ SH.dll` R1, R1-FC4, R2_FC4, R3 du 2 juin 2000) : ce sont des
  compilateurs complets, mais ils ne tournent que dans un hôte de plug-ins CodeWarrior. Le plug-in
  importe 59 fonctions de `PluginLib3.dll` (`CWGetMainFileText`, `CWStoreObjectData`,
  `CWSecretGetNamedPreferences`, `COS_*`…) et exporte `main`, `CWPlugin_GetDropInFlags`, etc.
  `mwshc.exe` n'en charge aucun (plug-ins intégrés seulement). Piste : écrire un petit hôte Win32
  (clang + lld-link sont installés) qui fournit ces 59 fonctions, et retrouver la disposition des
  panneaux de préférences (« C/C++ Compiler », back-end SH, optimiseur global) dans le pilote de
  `mwshc.exe`. Le plug-in R3 du 2 juin est le seul compilateur plus récent que le `mwshc` de mai ;
  le readme ne lui prête qu'un correctif de branchement lointain, ce qui rend un changement
  d'ordonnancement peu probable.
- **ISO 2.00J** : `SETUP.EXE` (463 Mo) est un « InstallShield Launcher SE v2.1 » (InstallShield 3,
  compression PKWARE DCL). 7-Zip n'en lit que deux archives LZH (3 328 fichiers d'exemples
  `sample/…`, rangées dans `../misc/katana-sdk-2.00j/parts/`). Le reste (en-têtes `inc`, bibliothèques,
  CodeWarrior) est dans un format InstallShield 3 que nos outils ne lisent pas (pas de
  `unshield`, qui ne gère d'ailleurs pas la version 3). Rien n'a été exécuté. Le CodeWarrior de
  ce disque est très probablement celui de `dc-gcc-cw/SDK2.00`.
- **R11b** (`data*.cab`, InstallShield 5) : non téléchargé ; `unshield` absent.

## 4. Index des en-têtes du Katana SDK R10.1 (pour l'US3)

Emplacement : `../misc/katana-sdk-r10.1-include/Include/` (162 fichiers, SDK R10.1 « Built on
Thu May 18 10:38:16 2000 »). Ne pas copier ces fichiers dans le dépôt : s'en servir comme
référence pour les noms de structures, de champs et les prototypes.

**Concordance avec les bibliothèques** `../misc/katana-sdk-r10.1/Mwerks/` (variante CodeWarrior,
`sh-elf-nm -g --defined-only`) : 2 434 fonctions déclarées par un prototype, 2 277 définies dans
une bibliothèque (93,5 %). Les 157 restantes sont surtout des en-têtes sans bibliothèque livrée
ici (ACCESS `sockfunc.h` 40/64, PlanetWeb `PW/`, `tpapi.h` 35/56, `Nt_utl.h` 20/45,
`duck_dxl.h` 44/56) ; `sg_sm.h` (0/16) déclare des fonctions qui n'existent pas dans `shinobi`.
691 noms de `symbols/functions.csv` ont un prototype dans ces en-têtes.

**Versions.** Les en-têtes et bibliothèques sont ceux de R10.1 (mai 2000). Le jeu lie des
bibliothèques plus récentes (chaînes de l'image : `Ninja Ver 01100114 Build:Jul 03 2000`,
`gdFs Ver 1.12 … Sep 06 2000`, `bu Ver 1.51 … Aug 24 2000`, `Shinobi Ver 1.757 … Oct 31 2000` ;
R10.1 : `gdFs 1.09`, Shinobi 1.62). Les structures de base (Ninja, Kamui 2, GD-FS, sauvegarde)
changent peu d'une version à l'autre, mais un champ ajouté après mai 2000 peut manquer : à vérifier
contre le code avant de nommer.

| En-tête | Domaine | Prototypes (définis / déclarés) | Types notables |
|---|---|---|---|
| `shinobi.h` | inclut tous les `sg_*.h` | — | — |
| `sg_xpt.h`, `sg_maloc.h`, `sg_sycfg.h`, `sg_syrtc.h`, `sg_syg2.h`, `sg_syfbr.h` | système Shinobi (types de base, `syMalloc`, config, RTC, G2, fibres) | `sg_syg2.h` 25/28, `sg_syfbr.h` 21/25 | `Sint32`… (`sg_xpt.h`), `SYS_RTC_DATE` |
| `sg_gd.h` | GD-ROM, système de fichiers `gdFs*` | 45/45 | `GDFS_HANDLE`, `GDFS_DIRREC_ENT`, `GDFS_DIRINFO` |
| `sg_bup.h` | carte mémoire (`buInit`, `buSaveFile`…) | 42/43 | `BUS_TIME`, `BUS_DISKINFO`, `BUS_FILEINFO`, `BUS_BACKUPFILEHEADER` |
| `sg_pad.h`, `sg_pdkbd.h`, `sg_pdvib.h`, `sg_lcd.h` | périphériques Maple | `sg_pad.h` 22/23 | `PDS_PERIPHERAL`, `PDS_PERIPHERALINFO` |
| `sg_sd.h` | son (`sdBank*`, `sdMidi*`) | 118/118 | — |
| `ninja.h`, `njdef.h`, `ninjadef.h`, `ninjastr.h`, `ninjaapi.h`, `ninjacnk.h`, `ninjadir.h` | Ninja (3D) | `ninjaapi.h` 485/488, `ninjacnk.h` 48/48, `ninjadir.h` 25/25 | `NJS_MATRIX`, `NJS_POINT3`, `NJS_OBJECT`, `NJS_MODEL`, `NJS_MOTION`, `NJS_TEXLIST`, `NJS_TEXNAME`, `NJS_CNK_MODEL`, `NJS_CNK_OBJECT` |
| `kamui2.h`, `km2api*.h`, `km2strct.h`, `km2enum.h`, `kamuix.h` | Kamui 2 (PowerVR) | `km2vtxapi.h` 92/93, `km2api_misc.h` 32/32 | `KMSURFACEDESC`, `KMVERTEXBUFFDESC`, `KMSTRIPHEAD`, `KMPACKEDARGB` |
| `am.h`, `ac.h`, `a64*.h` | audio 64 (AICA) | 110/111, 95/96 | `AM_*`, `AC_*` |
| `cri_adxt.h`, `cri_adxf.h`, `cri_lsc.h`, `cri_san.h` | CRI ADX, flux | 69/69, 21/21, 18/18, 34/34 | `ADXT`, `ADXF`, `ADXF_PTINFO` |
| `sg_mw.h`, `sg_mwply.h`, `sfd_mw.h`, `sfdfx_mw.h` | middleware Sofdec | `sfdfx_mw.h` 62/63, `sfd_mw.h` 21/21 | `MWPLY`, `MWS_PLY_INIT_SFD` |
| `Nt_utl.h`, `mdmAPI.h`, `Access/*.h`, `PW/*.h`, `netinfus.h` | réseau (modem, PPP ACCESS, PlanetWeb) | `Access/socket.h` 24/24, `mdmAPI.h` 17/18 | `NetworkAccessInfo`, `MailAccount` |
| `nindows.h` | Nindows (interface) | 59/59 | — |
| `sj.h` | flux CRI (SJ) | — | `SJ_OBJ`, `SJ_IF` |
| `SHC/*.h` | libc Hitachi (`stdio`, `string`, `math`…) | 38/38, 20/20, 22/22 | — |

Reproduction (script non versionné, environ 50 lignes) : extraire les prototypes des en-têtes
(`nom(…);` hors commentaires et directives), les comparer à `sh-elf-nm -g --defined-only` des
`.elf.lib` de `Mwerks/`, puis aux noms de `symbols/functions.csv`.

## 5. Auto-contrôle

Tirage de 20 couples « fonction déclarée et définie » de l'index (graine 2026), relus à la main :
présence du prototype dans l'en-tête cité **et** du symbole défini dans la bibliothèque citée
(`sh-elf-nm`). Résultat : **20/20** (exemples : `njDrawScroll` `ninjaapi.h`/`ninja.elf.lib`,
`syG2DmaResumeAll` `sg_syg2.h`/`shinobi.elf.lib`, `kmUnloadDevice` `km2api_dev.h`/`kamui2.elf.lib`,
`ADXF_Finish` `cri_adxf.h`/`cri_adxs.elf.lib`, `a_strlwr` `Access/sockfunc.h`/`socket.elf.lib`).

Les résultats de compilation du §2 ont été obtenus deux fois : par la suite complète
(`run_proofs.sh` avec chaque build) puis fonction par fonction (`mw_compare.py`), avec le même
résultat. La suite par défaut reste à 385/385 après la modification des deux scripts.
