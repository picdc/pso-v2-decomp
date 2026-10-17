# 50 — Recherche des builds du compilateur et des en-têtes du Katana SDK

_2026-10-17. Phase 11, chantier US5. L'utilisateur a autorisé ce jour le téléchargement d'autres
versions de CodeWarrior for Dreamcast et du Katana SDK, **hors dépôt**. Fait suite à
[09](09-codewarrior-search.md) et [11](11-mwshc-verification.md)._

Rien de propriétaire n'entre dans le dépôt : tout est rangé dans `../misc/` (répertoire voisin,
hors de l'arbre git). Ce document ne cite que des URL, des noms de fichiers, des versions, des
empreintes et des noms d'API.

## Résumé

> **Phase 11, recherche exhaustive (§6)** : le plug-in IDE de CodeWarrior for Dreamcast R3 du
> **2 juin 2000** compile maintenant, grâce à un hôte de plug-ins écrit pour le projet
> (`tools/cw_plugin_host/`, `// @compiler r3ide`). Il lève les cas 1, 5 et 7 du §9 et une
> vingtaine d'écarts d'ordonnancement ou de registres : +17 fonctions dans la suite (3 202).
> Koncool, R11b et l'ISO 2.00J extraite ne contiennent que des compilateurs déjà connus.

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

## 6. Phase 11, recherche exhaustive

_2026-10-17, suite de la même journée. Consigne : « il ne faut rien écarter ». Toutes les pistes
écartées en §1.2 et §3 ont été reprises jusqu'au téléchargement ou jusqu'à un refus d'accès._

**Point d'étape (fin de séance).** Le plug-in IDE R3 du 2 juin 2000 compile maintenant. Il passe
par un hôte de plug-ins écrit pour le projet (`tools/cw_plugin_host/`). Il lève les cas 1, 5 et 7 du §9 de
[45](45-codegen-patterns.md) et fait correspondre 17 fonctions de plus dans la suite. 15 fichiers de
`tests/mwshc` portent maintenant `// @compiler r3ide`. La suite par défaut passe 412/412 et compte
**3 202** fonctions recompilées (3 185 avant). Sans le plug-in ou sans l'hôte, ces 15 fichiers sont
« SKIPPED » et le code de sortie reste 0. Toutes les autres sources trouvées (Koncool, R11b, ISO
2.00J extraite, disques durs de kits) contiennent des compilateurs déjà connus.

### 6.1 Liens à récupérer par l'utilisateur

| Lien | Contenu annoncé | Pourquoi inaccessible | Que faire |
|---|---|---|---|
| <https://www.dreamcast-talk.com/forum/viewtopic.php?t=17649> « Codewarrior Patched for Dreamcast & SuperH Development » (juillet 2024) | CodeWarrior IDE 6.0 « for SuperH & Sega Dreamcast » complété de fichiers de CodeWarrior Pro 6.1. L'auteur dit l'avoir déposé sur archive.org. Le compilateur SH qu'il contient peut être plus récent que 2000 | défi Cloudflare (HTTP 403 pour curl et WebFetch) ; l'identifiant archive.org n'apparaît pas dans les recherches `advancedsearch` | ouvrir la page dans un navigateur, relever le lien archive.org, ou déposer l'archive dans `../misc/<nouveau répertoire>/` |
| <https://dcemulation.org/phpBB/viewtopic.php?t=44867> « Code Warrior for Dreamcast » | d'après le résumé du moteur : un développeur aurait utilisé une « Release 10.3 » de CodeWarrior et Metrowerks aurait annoncé qu'il n'y aurait plus de mise à jour | HTTP 403 (anti-robot) | lire le fil ; s'il nomme une version ou un fichier, le signaler |
| `ftp://ftp.metrowerks.co.jp/pub/demos/SuperH_V2_1.ZIP` (lien de <http://www.metrowerks.co.jp/Products/Embedded/Eval.html>, Wayback 2001-12-25) | **CodeWarrior for Hitachi SuperH, version japonaise 2.1, version d'évaluation** (environ 36 Mo, 2001), même famille de compilateurs que mwshc (SH-3/SH-4, « flottants SH-4 en 32 bits seulement ») | le serveur FTP n'existe plus ; l'index CDX de la Wayback Machine pour `ftp.metrowerks.co.jp/*` renvoyait « Temporarily Offline » à l'essai | chercher `SuperH_V2_1.ZIP` (ou un CD d'évaluation « CodeWarrior for SH », 2001) dans des archives personnelles ou des collections de CD japonais ; réessayer plus tard `https://web.archive.org/cdx/search/cdx?url=ftp.metrowerks.co.jp/*` |
| CodeWarrior for Hitachi SuperH **Version 2.0** (sortie le 1er juin 2001) et CodeWarrior for Solution Platform/SH-4 Edition (pages <http://www.metrowerks.co.jp/Products/Embedded/Embedded_SuperH.html>, Wayback 2001-06-29) | compilateur SH de Metrowerks de 2001, de l'époque de la compilation de PSO Ver.2 (voir §6.6) | produit commercial, aucune copie trouvée en ligne | CD ou installeur à rechercher hors ligne (collectionneurs, eBay) |

### 6.2 Sources nouvelles

| Source | Version, date | Taille | Empreinte | Rangement | Issue |
|---|---|---|---|---|---|
| `CodeWarrior for SEGA Dreamcast 4.0-Koncool.zip` (<https://archive.org/details/dc_sdks>) | diffusion de 2003 (11 RAR auto-extractibles, lus par 7-Zip sans rien exécuter) ; fichiers du 18 mai 2000, release notes « CW for DC R2_FC4 » | 23 183 265 | sha256 `562d746b702fd8686e6cef33eb6d32e3ef8bbe79fb2ae0767fff5f787432b32b` | `../misc/koncool-cw-dc-4.0/` | **R2_FC4, identique** : `mwshc.exe` = `23fd6265…` (21 mars), plug-in = `694d6af9…`, `MSLRuntimeDC.LIB` = `dd93a332…` (R10.1) |
| `Sega Katana Development Software - Release 11b.zip` (<https://archive.org/details/dc_sdks>) | R11b, « Built on Wed Feb 28 22:20:50 2001 » ; InstallShield 6 (`data1.hdr` + 108 `.cab`), extrait par `unshield` 1.6.2 compilé depuis les sources | 557 658 058 | sha256 `d5c206abc35a5c2217e48299edbb1f89ab4d218861c17fe597d68f8bc7c1df15` | `../misc/katana-sdk-r11b/` (`x/` : 4 708 fichiers) | **R2_FC4, identique** (mêmes trois empreintes). Bibliothèques : Ninja `01100114 Build:Jul 03 2000 18:12:08`, **exactement celle du jeu** ; Shinobi 1.73, gdFs 1.11, bu 1.51 (février 2001). En-têtes R11b dans `x/Include/` (pour l'US3) |
| ISO SEGA Library 2.00J, `SETUP.EXE` (§1.1) | InstallShield 3 : trois archives `.Z` (signature `8C655D13`) dans l'overlay, aux décalages `0xCC36`, `0x8F79E` et `0x429C5D0` (4 210 fichiers, 262 groupes) ; données compressées en PKWARE DCL | — | 4 228 fichiers extraits, tailles toutes conformes à la table | `../misc/katana-sdk-2.00j/is3/` | **mêmes binaires que `dc-gcc-cw/SDK2.00`** : `mwshc.exe` du 12 mai (`4daa8483…`), plug-in du 2 juin (`88127549…`), `MSLRuntimeDC.LIB` du 1er août 2000 (`c09f0d96…`). En-têtes SEGA Library 2.20 dans `Group2/` (`shinobi.h`…), bibliothèques `shinobi2.lib` (Shinobi 2.20, gdFs 2.03 du 6 sept. 2000, bu 2.11 du 24 août 2000 : **mêmes dates de build** que gdFs 1.12 et bu 1.51 du jeu, branche japonaise) |
| `SDKAPIRM.pdf` « CodeWarrior IDE 5.1 SDK API Reference » (2003), <https://www.nxp.com/docs/en/reference-manual/SDKAPIRM.pdf> | API des plug-ins (prototypes, codes de requête et d'erreur, structures) | 7 028 974 | sha256 `f98cf006b86e12f9f951f040a72108202f9884f1839a98b2861f452a8953acf6` | `../misc/cw-sdk-docs/` (+ `.txt`) | documentation publique ; curl reçoit une page 404 anti-robot, le fichier a été obtenu par WebFetch |
| `mwccwrap` (<https://github.com/jype0/mwccwrap>, MIT, Luke Street 2026), commit `0ec31adb265a13cbb49dbed24a5ad0de11e320b6` | hôte de plug-ins CodeWarrior (PS1, GameCube) | — | — | `../misc/ref-mwccwrap/`, version modifiée dans `../misc/cw-plugin-host-build/` | **référence seulement** : dispositions Win32 des structures. Le dépôt contient un hôte écrit pour le projet (§6.4) |
| `llvm-mingw` 20260922 (msvcrt, x86_64) | compilateur Win32 i686 pour l'hôte | 83 160 980 | sha256 `17bbc667b96f7b1f02ce4a172d8cac4fa480927a1f649e788dee5914919566a1` | `../misc/llvm-mingw/` | outil libre |
| `isextract` (<https://github.com/OmniBlade/isextract>, commit `d9350dadbec6cd6cc86ffce0e0f253987fa5cd68`) et `unshield` 1.6.2 (`51de441ba6893f11026d4671ccef9e8e2a4634fa`) | format InstallShield 3 et décompresseur `blast` (Mark Adler) ; InstallShield 5/6 | — | — | `../misc/ref-isextract/`, `../misc/unshield/` | outils libres. Le lecteur IS3 (script de 40 lignes) et `blast` ont été lancés sur les données ; l'installeur n'a jamais été exécuté |

### 6.3 Pistes reprises

| Piste (écartée avant) | Issue |
|---|---|
| Koncool / IDE 4.0 | téléchargé : R2_FC4, identique au nôtre (§6.2) |
| Katana R11b | téléchargé, extrait : CodeWarrior R2_FC4 identique. Pas de mise à jour du compilateur jusqu'en février 2001 dans la ligne Katana |
| Katana R2, 4.01, 9, 10, 10.1 et SEGA Library 1.00J–1.55J | antérieurs : leurs CodeWarrior sont les R1, R1-FC4 et R2_FC4 de la collection `dc-gcc-cw` (même ensemble, `info.txt`). Non retéléchargés |
| ISO 2.00J (InstallShield 3) | extraite sans exécuter l'installeur (§6.2) : mêmes compilateurs que `dc-gcc-cw/SDK2.00` |
| « Release 11a », Katana « 10.3 » | cités dans des forums (liste de Blai sur Assembler Games, fil dcemulation), aucune copie trouvée |
| Disques durs de kits (`dc-sdk-hdd`, 10,9 Go) | lus en flux sans les stocker (`hddscan.py` : décompression à la volée, recherche de « AFTER PEEPHOLE OPTIMIZATION », chaîne du cœur du compilateur, de « CodeWarrior for Dreamcast » et de « mwshc ») : Tower of Babel, Eurocom, Sting + FromSoftware, Appaloosa (images de 4,55 Go) sans aucune occurrence. No Cliché (1,4 Go), NEC Interchannel (4,55 Go) et MS Combat Flight Simulator (2,1 Go) relus après des erreurs HTTP 500 : aucune occurrence non plus. Les archives imbriquées (Horny Dog 1 et 2, Rage, Smoking Gun, Artificial Mind) ont été listées (7-Zip) : aucun binaire CodeWarrior (Horny Dog utilisait CodeWarrior : projet `Hellgate.mcp`, mais l'outil n'est pas dans l'archive). Limite : une image NTFS compressée échapperait à la recherche de chaînes ; aucun contrôle positif possible |
| `cw_consoles`, miroirs FTP Metrowerks | aucun fichier Dreamcast (§1.2). La Wayback Machine ne garde rien de `ftp.metrowerks.com` ; `metrowerks.co.jp` garde les pages de CodeWarrior for Hitachi SuperH (v1, v2.0 du 1er juin 2001, v2.1 d'évaluation), sans les fichiers |
| CodeWarrior for Windows CE (SuperH annoncé en 1997–1998), CodeWarrior Pro 4/5/6 | pas de cible SH dans les Pro 4/7/8 d'archive.org (listes lues) ; aucune copie de CodeWarrior for Windows CE trouvée |
| Sega Retro, TCRF, Hidden Palace, Assembler Games, `sega-dreamcast-info-games-preservation.com`, recherche avancée archive.org (12 requêtes) | rien d'autre que les items déjà listés. Nouvel item `sega-dreamcast-katana-sdk-r9-inventory` (inventaire de R9, sans fichiers) |
| Autres projets de décompilation | `mwccwrap` (hôte de plug-ins), décompilations de mwcc PowerPC (`rayanht/mwcc`, `encounter/MWCC`, miroir git.axiodl.com en erreur 502) : utiles pour l'API, aucun ne cite de build SH |

### 6.4 L'hôte de plug-ins (`tools/cw_plugin_host/`)

Fichiers : `pluginlib3.c` (la DLL `PluginLib3.dll` : les 58 routines que le plug-in importe, plus
`host_compile`), `cwhost.c` (ligne de commande), `Makefile`, `cwplug.py` (frontal aux options de
mwshc). Construction : `make -C tools/cw_plugin_host CC=…/llvm-mingw-…/bin/i686-w64-mingw32-clang` ;
binaires dans `build/cw_plugin_host/` (non versionnés). Exécution sous wibo 1.2.0 (msvcrt intégré),
sans wine.

**API.** Le plug-in exporte `main` (`short __stdcall main(CWPluginContext)`), appelé trois fois :
`reqInitialize` (-2), `reqCompile` (0), `reqTerminate` (-1). Le contexte est opaque : le plug-in
le repasse à chaque rappel (`CWGetPluginRequest`, `CWGetMainFileText`, `CWFindAndLoadFile`,
`CWSecretGetNamedPreferences`, `CWStoreObjectData`…, en `__stdcall`) et aux routines `COS_*`
(`__cdecl`, poignées à la Mac : premier champ = pointeur maître). Sous Win32, `CWFileSpec` est
`char path[MAX_PATH]` et les structures sont alignées sur 2 octets (référence NXP, §6.2). L'objet
ELF arrive par `CWStoreObjectData` dans une `CWMemHandle`. La licence (`CWCheckoutLicense
("Win32_Plugins_SH_None", "1.0")`) est demandée à l'hôte, qui répond oui.

**Préférences.** Le plug-in demande cinq panneaux : « C/C++ Compiler » (62 octets, version 12),
« C/C++ Warnings » (14), « SH Global Optimizer » (12, niveau à l'octet 2), « SH CodeGen » (28),
« SH Project » (38). Ce sont les blocs que `mwshc.exe` donne lui-même à son compilateur intégré :
table des panneaux du pilote (`"C/C++ Compiler"` → `0x4E4B28` dans le build de mars, `0x4E5B28`
dans celui de mai ; mêmes tailles, mêmes versions), lue dans `/proc/<pid>/mem` pendant que mwshc
attend sa source sur un tube nommé, pour chaque option utilisée (`-O0` à `-O4`, `-lang c++`,
`-cw_inline noauto`, `-sym on`). Octets variables : optimiseur +2 (niveau), compilateur +2
(C++), +0x2C (exceptions), +0x33 (inline automatique). `cwplug.py` reconstruit ces blocs à partir
des options de mwshc et accepte `CWPLUG_SET="panneau:octet=valeur;…"` pour les essais.

**Piège : C ou C++.** Les plug-ins SH lisent le nom du fichier principal comme un `FSSpec` Mac
(chaîne Pascal à l'octet 6 de `CWFileSpec`), pas comme le chemin Win32. Si l'extension lue est
`.c`, le panneau décide ; sinon le fichier est compilé en C++. Avec le nom relatif `in.c`, tout
partait en C++. L'hôte rend donc `.//////in.c` : l'octet 6 vaut `/` (47) et couvre le nom
(fonction `0x10058250` du plug-in R3). Code : `CWGetMainFileSpec` de `pluginlib3.c`.

**Contrôle.** Le plug-in R2_FC4 (PE du 28 mars 2000, `694d6af9…`) donne les **mêmes résultats
fonction par fonction que mwshc du 21 mars** sur toute la suite (412 fichiers ; seuls les 6
fichiers `@compiler r3` diffèrent, comme avec mwshc de mars) et sur les 166 sources
expérimentales de `build/`. L'hôte de `mwccwrap` modifié et l'hôte du dépôt donnent des résultats
identiques. Le code machine produit ne dépend donc que du compilateur, pas de l'hôte.

**Sélection.** `MWSHC_PLUGIN=<chemin du plug-in> tools/run_proofs.sh` (ou `tools/mwshc.sh`) remplace
mwshc par un plug-in pour tous les fichiers. Annotation `// @compiler r3ide` : plug-in R3 du 2 juin
(`MWSHC_R3IDE_PLUGIN`, défaut `../misc/dc-gcc-cw/x/CodeWarrior/SDK2.00/bin/plugins/Compiler/MW C-C++ SH.dll`).
Défaut inchangé : mwshc du 21 mars.

### 6.5 Essais par compilateur

Suite complète (412 fichiers, état avant le marquage `r3ide`) puis sources expérimentales de
`build/` (166 fichiers, 4 485 fonctions marquées) :

| Compilateur | Date | Suite : fonctions recompilées | Expérimental : correspond |
|---|---|---|---|
| mwshc 2.4 (défaut, fichiers `r3` avec le build de mai) | 21 mars 2000 | 3 185 (412/412) | 4 294 |
| mwshc 2.4, build R3 pour tout | 12 mai 2000 | 3 147 (403/412) | 4 293 |
| plug-in R1 (`71c20a88…`) | PE 21 avril 1999 | 819 (55/412) | — |
| plug-in R1-FC4 (`d13af148…`) | PE 16 juin 1999 | 819, mêmes résultats que R1 | — |
| plug-in R2_FC4 (`694d6af9…`) | PE 28 mars 2000 | 3 150 = mwshc de mars sans le build R3 | 4 294 |
| **plug-in R3 (`88127549…`)** | **PE 2 juin 2000** | 3 120 (400/412) | **4 336 (+44)** |

Le plug-in de juin reproduit le build de mai (mêmes 9 pertes : `TObjEneSlimeOne_draw_model_8C100470`,
8C033D18, `TSetEvtDestroy` 8C187AEC, `TWindowSubGameEnd`, `TItemObject` 8C0E7760,
`TItemProArmorParticle` 8C260BC8, et les trois contre-épreuves `r3`), garde les créations du
cas 2 et y ajoute un ordonnancement différent des délais de `jsr`. Il perd seulement les trois
`render` des portes (8C0EF8DC, 8C0EFD34, 8C0F018C) : il range l'adresse de l'appelée dans r1
et place le chargement de l'argument dans le délai (`jsr @r1 ; mov.l @(r0,r3),r4`), ce que
l'image ne fait pas à cet endroit. **Essai** : avec l'index écrit `door01_tex[(f_0108 & 1) ? 1 : 0]`
au lieu de `[(f_0108 & 1) != 0]`, les trois unités de portes passent **9/9 avec le plug-in de juin
et avec le build de mai** (8/9 avec mars, comme avant). Sources d'essai hors dépôt, non appliquées
(changement de source hors du mandat de ce chantier).

**Fonctions qui ne correspondent qu'avec le plug-in de juin** (source déjà écrite, inchangée) :

| Fonction | Ancien écart | Où |
|---|---|---|
| slot 52 de `TItemWpnBlade` 8C077C24 (**§9 cas 1**) | `mov r14,r4` dans le délai | `build/p8-us1/blk/` : 28 variantes sur 44, dont la plus simple (`v1.cpp` : `snd(48); FUN_8c077324(1); snd(35); FUN_8c077324(0);`) |
| `vt8C26F888::draw_model` 8C080748 (**cas 5**) | r5, r7 puis r6 dans le délai | `tests/mwshc/units/TObjBattery_8C0806BC.cpp` |
| `TAdHunLicence::create_menu` 8C26AC78 (**cas 7**) | texte r5 dans le délai | `TAdHunLicence.cpp` |
| `land_hit_particles` 8C1C65C0 | relecture `@(r0,r15)` après `mova` | `TItemEffLandHit.cpp` |
| `render` de vt8C271D08 8C0C4C48 | allocation r0/r1 | `vt8C271CEC.cpp` |
| slot 5 de vt8C271074 8C0A4894 | registres d'adresse | `vt8C271074.cpp` |
| ctor de vt8C283B84 8C21E5DC | ordre des chargements | `vt8C283B84.cpp` |
| `TOAirconCave02_create` 8C10773C, `TObjEvtCollision_create` 8C188688 | r1/r3 permutés | unités du même nom |
| ctor de `TWindowMeseta` 8C1BD3C4, `vt8C27D69C::run_task` 8C188980, `FUN_8c0c798c` | fin de suites d'écritures | unités du même nom |
| `TKomorebi::render` 8C081C14 | délai de `jsr` | `TKomorebi.cpp` |
| `language_load_font_textures` 8C04C834 | — | `str_TextJapanese.cpp` |
| `draw_8C0DB3A0` (`njSetPaletteData`) | r6 avant r4, `exts.w` dans le délai | `str_TWindowBase.cpp` |
| `quest_context_init/load/save` 8C16C328, 8C16C3AC, 8C16C4B4 | adresses de globales, délai du `memset` | `unit_8C16C328.cpp` |
| `FUN_8c187d0c` (`TSetEvtDestroy`) | extension du u16 | voir ci-dessous |
| 8C28D798 (`__sinit` du slime), 8C19A4B4, 8C221014, 8C2210D4, 8C2213F4 | ordre des chargements | `build/p10-us1/v/slime*.cpp`, `build/p9-us1/v/lab*.cpp`, `build/p9-us1/v/tt.cpp` (sources expérimentales) |

**Cas 6 (essai, sources hors dépôt)** : en déclarant le paramètre de l'appelée `unsigned short`
(`get_entity_by_id(unsigned short)`, `TParticleCtrl_set_owner_id(…, unsigned short)`),
`TTecJelin::run_task` 8C0B3EA0 et `TItemObject::use_effect` 8C0E7650 correspondent avec le
plug-in de juin **et** le build de mai (pas avec mars) : `mov.w @(r0,r14),r4 ; jsr ; extu.w r4,r4`.
Non appliqué (changement de prototype, et `TItemObject` perd alors 8C0E7760 avec ces builds).
`TItemProArmorParticle::on_equip` 8C260B30 reste différent (essayé aussi avec le constructeur de
`TItemTimerEvent` en `unsigned short`).

Restent bloqués avec tous les compilateurs : cas 3 (`TSceneSora::load_assets` 8C09F48C), cas 4
(slot 57 de `TItemWpnRikoSlicer`), `TItemProArmorParticle` 8C260B30, slot 42 de `TItemObjMoonAtomizer`, `battle_param_load`,
`TObjNewFloorWin` 8C25E710, `TWindowChallengeResult`, `TWindowChatSymbol::render`,
`unit_8C184B4C` (3), `unit_8C18EFA0` 8C18F270, `unit_8C217F38` 8C217F8C, `quest_thread_execute`
8C16C658, `TObjEneSlimeOne_draw_model_8C100470` et 8C033D18 (mars seulement).

**Marquage (`// @compiler r3ide`)** : 15 fichiers, dont 13 unités complètes :
`TItemEffLandHit`, `TObjBattery_8C0806BC`, `vt8C271CEC`, `vt8C271074`, `vt8C283B84`,
`str_TextJapanese`, `TAdHunLicence`, `TKomorebi`, `TOAirconCave02`, `TObjEneDD_ST_8C0C798C`,
`TObjEvtCollision`, `TWindowMeseta`, `vt8C27D69C`, `str_TWindowBase`, et
`unit_8C16C328` (4/5). Les lignes « (non recompile) », « (non compare) » ou « (non prouve) » de
ces fonctions sont devenues des `@addr` ; aucune ligne de source n'a changé. Total : +17
fonctions dans la suite par défaut (3 185 → 3 202).

**Prêt, non fait (sources à modifier, hors du mandat de ce chantier)** :
- portes `TODoorAncient01/03/04` : index `? 1 : 0` (ci-dessus), puis `@compiler r3ide`.
- `TSetEvtDestroy` : avec l'écriture `if (!(event->flags & 8)) { event->flags |= 8; …` (déjà
  validée avec mars et mai, §2.2), le plug-in de juin donne **18/18** (8C187D0C compris).
- slot 52 de `TItemWpnBlade` et de sa famille (une quarantaine d'unités `TItemWpn*`
  « slot 52 non recompile ») : la source `build/p8-us1/blk/v1.cpp` correspond avec `r3ide`.
- les sources expérimentales listées ci-dessus (slime, `lab`, `tt`).

### 6.6 Quel compilateur pour le jeu ? (mise à jour)

- Le jeu n'est compilé ni par le build de mars, ni par celui de mai, ni par le plug-in de juin
  tels quels : chacun reproduit des fonctions que les autres manquent. Le plug-in de juin
  couvre le plus grand nombre de cas du §9 (1, 2, 5, 7 et les variantes r0/r1, r1/r3, fin de
  suites d'écritures). Les `render` des portes passent avec lui sous une autre écriture de l'index (`? 1 : 0`), qui
  convient aussi au build de mai : le plug-in de juin fait donc tout ce que fait le build de mai. Le build de mars seul
  fait `TObjEneSlimeOne` 8C100470 et 8C033D18, et des écritures « naturelles » de
  `TWindowSubGameEnd`, `TSetEvtDestroy` 8C187AEC et `PSOV2Encryption`.
- Les chaînes de l'image montrent des bibliothèques construites **jusqu'en 2001** : `ntDic Ver 1.05
  Build:Jun 27 2001`, `mwSfd Ver.2.28PSO2B Build:Apr 16 2001`, `ntInf … Nov 16 2000`. Le jeu a donc
  été lié vers mi-2001, après tous les compilateurs trouvés. Un CodeWarrior pour Dreamcast plus
  récent que juin 2000 (patch, R3 3.0x, ou compilateur de CodeWarrior for Hitachi SuperH 2.x de
  2001) reste la meilleure hypothèse, sans copie trouvée (§6.1).
- Hypothèse de travail : choisir le build par unité (`mars`, `r3`, `r3ide`), la source restant la
  plus simple. Le build par défaut reste mars, pour ne rien casser.

### 6.7 Pistes restantes

1. Les liens du §6.1 (fil dreamcast-talk et son dépôt archive.org, `SuperH_V2_1.ZIP`).
2. (fait) Toutes les images de `dc-sdk-hdd` ont été lues ou listées, après de nouvelles tentatives
   pour celles qui renvoyaient HTTP 500.
3. Retenter le cas 6, `TObjEneSlimeOne` 8C100470 et 8C033D18 avec le plug-in de juin (autres
   écritures) : si elles passent, un seul build (`r3ide`) suffirait à toute la suite.
4. Explorer les autres octets des panneaux « SH CodeGen » et « SH Project » avec `CWPLUG_SET` :
   23 bascules d'octets essayées sur la porte, sans effet sur le `jsr @r1`.
