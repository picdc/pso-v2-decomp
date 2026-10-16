# 09 — Où trouver Metrowerks CodeWarrior for Dreamcast ?

_Recherche documentaire du 2026-10-16. Fait suite à [07-compiler.md](07-compiler.md)._

**Règle suivie :** aucun binaire, installeur ni archive n'a été téléchargé. Ont été lus :
des pages web, des listings de fichiers (API GitHub), des captures d'écran d'installeurs
et des fichiers **texte** de documentation (release notes, `readme`, `changes.txt`,
`setpaths.bat`). Les captures et textes lus sont restés dans le scratchpad, rien n'a été
ajouté au dépôt en dehors de ce document.

Légende : **[V]** vérifié (lu à l'URL citée) ; **[S]** supposé ou déduit ; **[R]** rapporté
par un tiers sans que je puisse le relire (page bloquée, extrait de moteur de recherche).

## Résumé

1. **Le compilateur existe en ligne, en clair.** Le dépôt GitHub public
   [Kochise/dreamcast-docs](https://github.com/Kochise/dreamcast-docs) (140 étoiles, dernier
   push 2019-04-08) contient l'arborescence d'entrée d'un installeur du **Katana SDK R10.1**
   (`SDK/EXES/INSTALL KATANA SDK/INPUT/R10.1_000518/`, `Buildver.txt` = « Built on Thu May 18
   10:38:16 2000 »). Elle comprend **CodeWarrior for Dreamcast** au complet : IDE, plugins,
   outils en ligne de commande `mwshc.exe` / `mwldshx.exe` / `mwasmshx.exe`, runtime C++ et
   MSL. **[V]**
2. **CodeWarrior faisait partie du Katana SDK.** Ce n'était pas un produit acheté à part :
   on le choisissait comme composant à l'installation. **[V]**
3. **Un autre projet de décompilation de PSO Ver.2 DC l'utilise déjà pour du matching.**
   [finalbillybong/pso_ver2_dc_decomp](https://github.com/finalbillybong/pso_ver2_dc_decomp)
   (version **européenne**, créé le 2026-10-07) compile avec `mwshc` **2.4 Engineering Build
   du 21 mars 2000**. Il annonce 7 475 fonctions identiques à l'octet, soit 15,2 % de l'image.
   Les tests comparatifs du projet écartent SHC 5.0r31, 5.1r01 et 5.1r13, ce qui confirme de
   façon indépendante la conclusion de 07-compiler.md. **[V]** (lu dans leurs docs ; résultats
   non reproduits ici)
4. **decomp.me ne propose pas CodeWarrior SH.** Sa plateforme `dreamcast` ne liste que Hitachi
   SHC (11 versions). **[V]**
5. **Contraintes :** outils Win32 uniquement, licence FlexLM (`lmgr326b.dll` et un
   `license.dat` livré dans le SDK), pas de dongle mentionné. Ils tournent sous Linux avec
   [wibo](https://github.com/decompals/wibo), sans contournement de licence d'après l'autre
   projet. **[V]** pour la doc, **[R]** pour wibo.

## 1. Où CodeWarrior for Dreamcast est référencé

### 1.1 segakatana.com (point de départ)

Source : <https://segakatana.com/software.php?cat=katanasdk> et ses sous-pages `&id=…`. **[V]**

La page ne propose **pas de téléchargement**. Elle ne montre que des captures d'écran
d'installation. Aucun texte n'y mentionne Metrowerks. Les captures, en revanche, sont parlantes :

| Page | Version | Date (readme à l'écran) | Composants visibles |
|---|---|---|---|
| `id=r2fc1` | Release 2 | 28 avril 1998 | Documentation, Libraries, Utilities |
| `id=r401` | Release 4.01 | 17 août 1998 | Documentation, Libraries, Utilities |
| `id=r8` | Release 8 | 30 juin 1999 | Doc, Utilities, Icons, Libraries, Samples… (liste déroulante tronquée) |
| `id=r9` | Release 9 | 5 novembre 1999 | idem (tronquée) |
| `id=r9eu` | **Dreamcast SDK 9 Europe** (2 CD) | — | **CD 1 : Shinobi 46 662 K, Sample Code 440 829 K, GNU Compiler 127 783 K, Hitachi Compiler 29 716 K, Metrowerks Compiler 66 558 K** ; CD 2 : Documents, Graphic/Sound Designer, VM Developer, Extra Value |
| `id=r101` | Release 10.1 | 3 mai 2000 | Doc, Utilities, Icons, Libraries, Samples… (tronquée) |
| `id=r11b` | Release 11 Beta | 27 février 2001 (installeur « Built on Wed Feb 28 22:20:50 2001 ») | Doc, Utilities, Icons, Libraries, Samples… (tronquée) |

La capture `sdkr9eu/setup_cd1_04.png` montre « **Metrowerks Compiler** » comme composant
coché du SDK, à côté des compilateurs Hitachi et GNU. **[V]**

### 1.2 Kochise/dreamcast-docs : l'arborescence du SDK R10.1

Listing lu via l'API GitHub (sans télécharger de fichier binaire). Racine :
`SDK/EXES/INSTALL KATANA SDK/INPUT/R10.1_000518/`. Le dossier voisin contient aussi un script
InstallShield `Katana SDK R10.1.iss`. **[V]**

`Utl/Dev/` contient `CodeWarrior`, `Hitachi`, `Gnu`, `Codescape`, `Make`, etc. Le sous-arbre
`Utl/Dev/CodeWarrior/` compte 468 entrées pour environ 68,6 Mo, ce qui s'accorde avec les
66 558 K du composant « Metrowerks Compiler » de R9 Europe. Fichiers notables :

| Chemin (sous `Utl/Dev/CodeWarrior/`) | Taille | Rôle |
|---|---|---|
| `Tools/Command_Line_Tools/mwshc.exe` | 1 249 280 | compilateur C/C++ SH en ligne de commande |
| `Tools/Command_Line_Tools/mwldshx.exe` | 438 272 | éditeur de liens |
| `Tools/Command_Line_Tools/mwasmshx.exe` | 371 712 | assembleur |
| `Tools/Command_Line_Tools/lmgr326b.dll` | 309 248 | gestionnaire de licence FlexLM |
| `Tools/Command_Line_Tools/license.dat`, `license.dat` | 83, 202 | fichiers de licence FlexLM |
| `Bin/IDE.exe` | 6 136 832 | IDE CodeWarrior |
| `Bin/Plugins/Compiler/MW C-C++ SH.dll` | 1 054 720 | même compilateur, en plugin IDE |
| `Dreamcast_Support/Runtime/Runtime_DC/MSLRuntimeDC.LIB` (+ `…DCD.LIB`) | 54 308 | **runtime C++ Metrowerks** (exceptions, new/delete, ctor/dtor) |
| `Dreamcast_Support/MSL/MSL_C++/MSL_DC/Lib/MSLCppDC.lib` (+ `…DCD.lib`) | 199 212 | MSL C++ |
| `Dreamcast_Support/MSL/MSL_C++/MSL_Common/Include/*` | — | en-têtes MSL C++ (STL) |
| `Dreamcast_Support/Runtime/Hitachi_SH_Sources/Runtime Support/l_divs.src` etc. | — | helpers de division **au format Hitachi**, en source |
| `CW Release Notes/*.txt`, `Tools/Command_Line_Tools/CLT_*.txt` | — | notes de version (lues, cf. §4) |

Le SDK livre aussi des bibliothèques Shinobi recompilées pour Metrowerks dans
`Lib/Mwerks/*.elf.lib` (`shinobi.elf.lib`, `kamui2.elf.lib`, `ninja.elf.lib`,
`sh4nlfzn.elf.lib`, `ppp.elf.lib`…), avec des objets de démarrage propres :
`strt1.obj.elf` fait 15 284 octets, contre 7 775 pour la version SHC `Lib/strt1.obj`. **[V]**

Les PDF de documentation sont présents dans le même dépôt (non lus) :
`SDK/DOCS/Doc/PDFs/MW_Gde.pdf` (7 Mo) et `Doc/Training/Slides/Metrowerks.pps`.

### 1.3 Inclus dans le SDK ou produit séparé ?

- **[V]** Le communiqué Metrowerks du 16 mars 1999
  ([Sega Retro](https://segaretro.org/Press_release:_1999-03-16:_Metrowerks_Licenses_CodeWarrior_to_Sega_for_Dreamcast_Game_Title_Development),
  déjà cité dans 07, aujourd'hui derrière un anti-bot) annonçait l'intégration au kit de
  développement Dreamcast.
- **[V]** Il était bien intégré. Le `Changes.txt` de R10.1 (« Changes from R6 to R7 ») dit :
  « C++ support was added, in the form of the Metrowerks CodeWarrior compiler and IDE
  environment ». CodeWarrior est donc **dans le SDK depuis R7**, soit vers le printemps 1999,
  R8 datant du 30 juin 1999. `setpaths.bat` (R10.1) configure les trois chaînes, `SHC`, `GNU`
  et `MWERKS`, et les makefiles du SDK acceptent `COMPILER = MWERKS`.
- **[S]** Les release notes Metrowerks renvoient au « CD » et au support Metrowerks, et la
  licence Metrowerks est un document séparé. Sega redistribuait donc le produit sous licence
  avec son SDK. Rien n'indique une vente séparée aux studios.

## 2. Versions du Katana SDK et compilateurs fournis

| SDK | Date | Hitachi SHC | GNU | Metrowerks | Source |
|---|---|---|---|---|---|
| R2, R4.01 | 1998 | (non visible) | — | — | captures segakatana **[V]** |
| R7 | ~printemps 1999 | oui | ? | **ajouté** (compilateur et IDE) | `Changes.txt` R10.1 **[V]** |
| R8 / R8.1 | 30 juin 1999 | oui | ? | oui | captures, `Changes.txt` **[V]** |
| R9 / R9 Europe | 5 nov. 1999 | « Hitachi Compiler » | « GNU Compiler » | « Metrowerks Compiler » | capture r9eu **[V]** |
| R10 / R10.1 | readme 3 mai 2000, build 18 mai 2000 | **SHC/C++ 5.1 (Release09)**, asm 4.1B | « 2.9 sh4p2final 990316 » (Cygnus GNUPro 2.0) | « 4.0.6 Build 0518 » (IDE) ; nouveaux outils en ligne de commande ; `mwshc` 2.4 du 21 mars 2000 | `Changes.txt`, `setpaths.bat` **[V]** ; version de `mwshc` lue par l'autre projet **[V]** |
| R11 Beta | 27–28 fév. 2001 | ? | ? | ? | capture (liste tronquée) **[V]** ; contenu inconnu |

Notes de version Metrowerks lues dans `CW Release Notes/` (R10.1) **[V]** :

| Version CW for DC | Date |
|---|---|
| R1-FC4 (compilateur, linker, assembleur) | 18 juin 1999 |
| R2 | 15 juillet 1999 |
| R2_FC3 | 20 décembre 1999 |
| **R2_FC4** | **2 mars 2000** |
| Linker Dreamcast 2.3.1 build 10 | 9 février 2000 |
| Notes des outils en ligne de commande (dernière entrée) | 3 mars 2000 |

Le journal des outils en ligne de commande (`CLT_Dreamcast_SH_Tools_Notes.txt`) indique, à la
date du 1999/08/20 : « Split the compiler into Embedded and Dreamcast versions. The Dreamcast
compiler is called "mwshc" and has Hitachi-C compatible options compiled in ». Le binaire
s'appelle donc **`mwshc`**, et non `mwccsh`. **[V]**

## 3. Projets publics qui l'utilisent

| Projet | Compilateur | Remarques |
|---|---|---|
| [finalbillybong/pso_ver2_dc_decomp](https://github.com/finalbillybong/pso_ver2_dc_decomp) | **`mwshc.exe` 2.4 Engineering Build, 21 mars 2000** (sha256 `23fd6265…c0f3`), `mwldshx.exe` 2.4 (3 mars 2000) en option ; flags `-proc SH4 -endian little -mw_fp hardware -Cpp_exceptions off -O2` (+ `-lang c++`) | Vise **PSO Ver.2 PAL** `MK-5119350` V1.000 (en-tête du 2002-01-10). Récupère les binaires depuis Kochise/dreamcast-docs au commit `58027aeb…` (`config/matching-packages.json`) et les lance avec wibo 1.2.0 (sur Linux). Preuve sur 5 fonctions : O2 donne 5/5, O3 et O4 4/5, exceptions activées 0/5, SHC 0/5. Progression annoncée au 2026-10-16 : 7 475 fonctions, 15,21 % de l'image. Le dépôt précise que le compilateur d'origine n'est **pas identifié de façon unique**. **[V]** (docs `BUILDING.md`, `MATCHING.md`, `FEASIBILITY.md`, `PROGRESS.md`) |
| [decomp.me](https://github.com/decompme/decomp.me) (`cromper/compilers/compilers.linux.yaml`, commit du 2026-10-14) | Dreamcast : `shc-v5.0r10`, `5.0r26`, `5.0r28`, `5.0r31`, `5.0r32`, `5.1r01`, `5.1r03`, `5.1r04`, `5.1r08`, `5.1r11`, `5.1r13`. **Aucun CodeWarrior SH.** | Aucun ticket « codewarrior dreamcast » ou « mwshc » sur decomp.me. **[V]** |
| [fmil95/recv-dc-decomp](https://github.com/fmil95/recv-dc-decomp), [boku-doraemon-decomp](https://github.com/consolesplayingconsoles/boku-doraemon-decomp), [tgm2p-decomp](https://github.com/masonc15/tgm2p-decomp) | Hitachi SHC | Pas de CodeWarrior. **[R]** (résumé de moteur de recherche) |

D'autres pistes n'ont pu être lues : deux fils de forum bloqués par Cloudflare.
[dcemulation.org t=44867](https://dcemulation.org/phpBB/viewtopic.php?t=44867) rapporterait
qu'aucune mise à jour de CW for DC ne viendrait, faute de nouvelles versions du SDK.
[dreamcast-talk t=17649](https://www.dreamcast-talk.com/forum/viewtopic.php?t=17649) décrirait
un CodeWarrior SuperH « patché » (IDE 6.0 et fichiers de CW Pro 6.1, 2024). **[R]**

## 4. Quelle version pour PSO Ver.2 (2001) ?

- **[V]** `mwshc` 2.4 du 21 mars 2000 (SDK R10.1, mai 2000) reproduit à l'octet du code de
  PSO Ver.2 PAL d'après le projet cité. C'est la **seule** version de `mwshc` dont on ait
  trouvé une copie.
- **[V]** Dates de notre image (`strings build/baserom.bin`) : `Shinobi Ver 1.757 Build:Oct 31
  2000`, `ntDic … Jun 27 2001`, `mwSfd Ver.2.28PSO2B … Apr 16 2001`. Le SDK R10.1 livre
  Shinobi 1.62. PSO v2 a donc été lié avec des bibliothèques **postérieures à R10.1** (mises à
  jour R10.x ou R11).
- **[V] Indice nouveau, absent de 07 :** l'image contient la chaîne
  **`syStartCw Ver 1.17 Build:Dec 01 1999 12:18:00`** (offset `0x400111`, soit `8C400111`).
  Le « Cw » désigne très probablement la variante CodeWarrior du module de démarrage Shinobi
  (cf. `Lib/Mwerks/strt1.obj.elf`, deux fois plus gros que la version SHC). **[S]** Si c'est
  confirmé, on a une preuve directe que le jeu a été **lié avec la chaîne Metrowerks du SDK**,
  et la confiance de 07 passerait de `probable` à quasi certaine. Pour vérifier, il faut
  chercher la chaîne dans `Lib/Mwerks/strt1.obj.elf` ou `sg_ini.obj.elf`, ce qui suppose de
  récupérer ces fichiers (décision de l'utilisateur).
- **[S]** Aucune version de `mwshc` postérieure à mars 2000 n'a été trouvée. Les notes
  Metrowerks décrivent un produit figé (dernière release R2_FC4 de mars 2000), et un message
  de forum **[R]** affirme qu'aucune mise à jour n'était prévue. Le compilateur de PSO v2
  est donc **probablement la 2.4 de R10.x**, ou une révision mineure livrée avec R11. Sur la
  « 1.x / 2.x » : il s'agit de la ligne **2.x** (produit CW for DC « R2 », compilateur 2.4,
  IDE 4.0.6). Le contenu de R11 reste inconnu.

## 5. Contraintes pratiques

- **Windows uniquement** : outils Win32 (PE), `C:\KATANA\` par défaut, hôtes Windows 95/98/NT
  d'après le communiqué. **[V]**
- **Licence FlexLM, pas de dongle** : `CLT_Usage_Notes.txt` dit « CodeWarrior plugins and
  command-line tools are licensed. This requires … the flexLM license manager DLL
  "lmgr326b.dll" … and the flexLM license information file "license.dat" ». Le fichier est
  trouvé à côté de l'exécutable, via `LM_LICENSE_FILE` (que `setpaths.bat` règle sur
  `Utl\Dev\CodeWarrior\License.dat`) ou via `--use-license-file`. Un `license.dat` est livré
  dans le SDK. **[V]** Je n'ai pas lu son contenu.
- **Ligne de commande** : `mwshc` en ligne de commande existe depuis R10 (« Version includes
  new command line compiler »), avec les options Metrowerks et des options compatibles
  Hitachi. **[V]** Il tourne sous **wibo** sur Linux sans patch ni contournement de licence,
  d'après `MATCHING.md` de l'autre projet. **[R]** Wine devrait aussi convenir. **[S]**
- **Licence juridique** : le SDK est soumis à l'accord Sega (« Confidential Information »,
  interdiction de redistribuer ou de décompiler), et la licence Metrowerks interdit
  redistribution et ingénierie inverse. L'hébergement sur GitHub n'est donc **pas** une
  autorisation. **[V]** (`Legal.txt` visible sur les captures, `license.txt` lu)
- **Linker** : l'autre projet lie avec GNU binutils 2.44, ou `mwldshx` pour les tables de
  `switch` qui demandent des addends RELA. Notre outillage (`sh-elf-*` 2.45.1) suffit pour la
  même approche. **[V]/[S]**

## 6. Prochaines étapes possibles (à décider par l'utilisateur)

1. **Acquisition du compilateur.** Récupérer depuis Kochise/dreamcast-docs (commit
   `58027aeb669a80aa783a6d2cdcd2d161fd50d359`) les seuls fichiers de
   `Utl/Dev/CodeWarrior/Tools/Command_Line_Tools/`, plus `Dreamcast_Support/` pour le runtime
   et MSL. Contrôler `mwshc.exe` avec le sha256 publié
   (`23fd6265e00e054e7746c58859f02d841dbcbc73d7310d524e55bab5c5a0c0f3`). Le statut juridique
   de cette copie est à évaluer.
2. **Confirmer `syStartCw`** dans `Lib/Mwerks/strt1.obj.elf` et `sg_ini.obj.elf` (quelques Ko).
   Si la chaîne y est, mettre à jour 07-compiler.md.
3. **Vérification octet à octet du runtime C++.** Comparer `MSLRuntimeDC.LIB` aux routines du
   runtime identifiées dans notre image (famille 4 de 07). On obtiendrait des signatures
   exactes et beaucoup de noms.
4. **Reproduire sur notre image** (dump RAM, cf. 01-source-image.md) les 5 fonctions de preuve
   du projet PAL. Leurs adresses (`8c027064`, `8c0c51c8`, `8c027cd4`, `8c029f80`,
   `8c03f0a0`) sont celles de **leur** image et peuvent différer de la nôtre.
5. **Coordination.** Un projet public cible déjà PSO Ver.2 DC avec CodeWarrior. Il vaut mieux
   choisir entre contribuer, réutiliser leur outillage (licence du dépôt non déclarée) ou
   rester sur notre version, plutôt que de dupliquer le travail.
6. **R11 Beta** : chercher un listing du SDK R11 pour savoir s'il contient un `mwshc` plus
   récent. Aucun n'a été trouvé en ligne lors de cette recherche.
