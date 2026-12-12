# Consignes pour l'agent principal

Décompilation non-matching documentée de PSO Ver.2 Dreamcast USA, conduite en phases
successives. Ce fichier reprend la méthode de travail et les décisions de l'utilisateur, pour
qu'un agent sur n'importe quelle machine reprenne la suite. Il remplace la mémoire locale de
l'ancienne machine. Tiens-le à jour à chaque clôture de phase, en particulier la section
« Point de reprise ».

## Point de reprise

- **L'enchaînement des phases est terminé** (phases 1 à 139, 2026-10-16 → 2026-12-11). Bilan complet :
  `docs/243-bilan-projet.md` ; chronologie : `docs/journal.md` ; clôture : `docs/242-cloture.md`.
  Une reprise commence par la fin du journal, `git log -8`, puis le §6 « Comment reprendre » de docs/243.
  Ne relance pas de phase sans demande de l'utilisateur.
- **État final** (`python3 tools/coverage.py --no-append`) : 20 087 fonctions, 99,9 % nommées, 25 `FUN_`
  (docs/133) ; 19 498 signatures (97,1 %) ; 1 138/1 147 vtables ; 6 014 globales ; 6 679 champs.
  Recompilées à l'octet : jeu 13 886/13 928 (98,84 % des octets), 1 174 unités complètes ; îlots SHC
  1 157/1 188 (92,50 %) ; `sdk_text` 4 756/4 924 par les bibliothèques (`sdk_matched`) + 137 par une
  source C (`sdk_src`) ; `sdk_equiv` 12 (jamais compté comme prouvé). 0 échec, 0 contradiction, point fixe.
- **Reste** (docs/243 §4) : 40 `near` du jeu, 31 `near` SHC, 31 `near` de `sdk_text` (docs/241), 2 fonctions
  en assembleur, 589 sans signature, 60 lignes d'artifices signalés (48 dans des `@addr`). Cause dominante :
  allocation de registres (docs/45 §9, P8.1805, P9.346). Rendement des dernières phases : +22 fonctions du
  jeu en 17 phases (121 à 137).
- **Selon le but** :
  - patch SH-4 : `docs/arch/README.md`, `docs/arch/00-index-modifier.md`, `docs/arch/40-patch-sh4.md`,
    `docs/arch/41-patch-recette.md` ; `python3 tools/arch_check.py --where ADDR` ;
  - matching : `grep -rn '^// near' tests/mwshc/units tests/mwshc/shc tests/mwshc/sdksrc`, index de docs/45,
    `python3 tools/mw_compare.py FICHIER --diff`, `tools/permute.py` depuis la forme saine ;
  - noms et types : docs/133 §5 (`FUN_`), `symbols/signatures.csv`, docs/148 (128 noms de position) ;
    `python3 tools/check_proofs_symbols.py -v` à 0 contradiction.
- **Leçons qui valent pour toute reprise** (détail : docs/243 §3.6 et §3.7) :
  - relire la structure de l'image et la taille exacte d'abord ; réessayer les vieilles impasses avec les
    formes nouvelles (phase 105 : +237) ; mettre une `near` SHC à sa taille libère ses voisines (P9.883) ;
  - `permute.py` ne rend que depuis la forme saine, puis on réduit son résultat au seul changement utile ;
  - une correspondance qui exige `#pragma opt_*` ne compte pas : elle désigne une forme à écrire (P8.326) ;
  - sortie indépendante des noms de l'export, fusion par adresse ou par vtable (sinon pas de point fixe) ;
  - Opus sans budget d'appels pour les unités ; Sonnet pour le mécanique (globales, vérifications).
- **Scripts d'intégration** : `tools/phase_passes.sh SORTIE` (passes jusqu'au point fixe, en arrière-plan,
  ~17 min par passe), `tools/phase_rows.py PHASE DOC` (lignes de `proofs.csv`), `tools/missing_proofs.py`,
  `tools/unit_census.py`.
- **Passes de référence** : Ghidra **12.1.2** (défaut de `tools/rebuild.sh` si
  `tools/external/ghidra-12.1.2-official/` existe), sans `PSO_LOCAL_INPUTS`. Ghidra 12.2 fait mourir le
  décompilateur sur 11 fonctions : ne l'utilise pas. Oscillation connue sans effet sur `symbols/` :
  `TBoss1Dragon`/Ninja (`_DAT_8c290188` contre 0.0).
- **Pièges** : un `function-names.csv` régénéré retarde les renommages d'une passe (3 contradictions
  transitoires à la passe 1, normales) ; `tools/coverage.py` sans `--no-append` écrit dans
  `coverage-history.csv` ; un début SHC prouvé exige une ligne de nom ; note CSV sans virgule ;
  `@addr` juste devant la fonction, après ses aides inline ; tuer par PID, jamais `pkill -f`.
- **Limite d'usage** : une phase de quatre à six lots coûte ~1,5 à 3,5 M jetons ; si la limite tombe,
  reprendre chaque sous-agent par `SendMessage` (le travail reste dans son worktree).
- **Image jouable** (phase 140, docs/244) : `tools/make_patch.py` (fonction recompilée depuis sa preuve, liée sur
  place ou en zone libre avec détour) puis `tools/cdi_patch.py` (réécrit le CDI de l'EP) ; images hors dépôt.
- **Relink A** (phase 141, docs/246) : `tools/relink.sh` refait `build/disc/dp_address.dec` (sha1 `cf11fa9e…`) par
  `sh-elf-ld` : objets des preuves (77,17 % des octets) + blobs de l'image ; sortie et inventaire dans `build/relink/`.
- **Extension** (phase 142, docs/247) : `tools/extension.py ext/demo142/ext.json --out DIR --cdi … --cdi-out …` lie une
  extension en 8CF80000 (tas réduit par `system_init` recompilée, talon 8C296D00 appelé par le mot 8C01002C, paquet en fin de
  `DP_ADDRESS.JPN`) ; `tools/cdi_iso.py` allonge un fichier du CDI (marge 167 secteurs). Essai Flycast : l'utilisateur.
- **Interface GC** (phase 143, docs/248) : `ext/ui143/` (fenêtres d'équipe GC, défilement et oui/non au titre, prix en
  boutique), un manifeste par amélioration (`include` dans `ext.json`) ; CDI `pso/scratch/p143/PSOV2_EP_ui143.cdi`. Essai : l'utilisateur.
- **Zones VR** (phase 144, docs/249) : `tools/zone144.py build --cdi … --out …` génère la quête hors ligne « Spaceship and
  Temple » (étages 0x10/0x11, ennemis de l'Ep1) et l'ajoute au CDI (`tools/cdi_iso.py --add`) ; essai Flycast : l'utilisateur.
- **Ennemi Ep2** (phase 145, docs/250) : Dolmolm/Dolmdarl (0xDD) dans `ext/enemy145/` (zone 16) ; `tools/enemy145.py --cdi … --gc-files
  … --out …` convertit le modèle GC, lie l'extension, essaie la classe sous `qemu-sh4` et ajoute la quête `zone145`. Essai : l'utilisateur.
- **Arme GC** (phase 146, docs/251) : `tools/weapon146.py build --cdi … --gc … --out …` ajoute DARK BRIDGE (variante 7 du groupe
  0x0B, id 0x254 ; PMT, modèle, texture, textes générés ; patchs `ext/weapon146/`, en vente à la boutique d'armes) ; essai : l'utilisateur.
- **Pointeurs et CD-R** (phase 147, docs/252) : `tools/pointers.py build|check|refs ADDR-END|dump` (table
  `symbols/pointers.csv`, 0 mot non classé, besoin de `build/relink/`) ; `tools/cdi_iso.py --free-dummy --sfd-keep 256 [--low]`
  libère 56 289 secteurs en piste 1 (CDI `pso/scratch/p147/PSOV2_EP_space147.cdi`). Essai : l'utilisateur.
- **Zones au-delà de 18** (phase 148, docs/253) : `tools/relocate.py inventory|plan|build|check` (inventaire
  `symbols/zone-floor-index.csv` ; L5 : tables copiées dans l'extension, références réécrites, bornes) ; `tools/zone148.py build --cdi … --out …`
  (zone 0x12 = copie du Temple, étage 0x11 d'une quête hors ligne, `ext/zones148/`). Étages gardés à 18 comme sur GC. Essai : l'utilisateur.
- **Image GDI** (phase 149, docs/254) : `tools/gdi_build.py build --cdi … --out DIR` écrit un GD-ROM (piste 3 en LBA 45000,
  ISO reconstruite, IP.BIN et `gdg_fs_pvd` remis aux valeurs GD-ROM) ; 156 727 secteurs libres (321 Mo) ; `--gdi DIR` dans
  les outils 142–148 et `cdi_iso.py`. GDI `pso/scratch/p149/base/` et `demo/`. Essai Flycast et GDEMU : l'utilisateur.
- **Brouillon durable** hors `/tmp` : `pso/scratch/pNNN/`. **Push** : l'utilisateur pousse lui-même.
- **Autres règles d'outillage** : une note de `symbols/globals.csv` cite une valeur de dump
  (`pso-ram.bin=0x…`), sinon `check_globals.py` échoue et `rebuild.sh` s'arrête ; `phase_passes.sh` rend le
  code de la dernière passe ; noms de classe de vtable corrigés à la main dans `symbols/vtable-class-fixes.csv`
  (`classes.csv` reste l'observation des dumps) ; types de retour à comparer avant d'intégrer
  (`build/decomp` ancien contre nouveau).
- L'historique phase par phase (1 à 139) qui remplissait cette section est dans `docs/journal.md` et
  `docs/243-bilan-projet.md` (§2 et §3).

## Mise en place sur une nouvelle machine

- Les 23 dumps RAM sont versionnés dans `dumps/`, et les outils les lisent là par défaut
  (`DUMPS` dans `tools/rebuild.sh`, premier argument des autres outils ; voir `dumps/README.md`).
- Les outils tiers vont dans `tools/external/`, ignoré par git et jamais versionné (commit
  `0625e98b`). La liste et la provenance sont dans `docs/journal.md`, entrée du 2026-11-27 :
  - `dc-re-ghidra` : nécessaire à `tools/rebuild.sh` (variable `DCRE`).
  - `codewarrior-dc` : `mwshc` par défaut (build du 21 mars) et `Runtime_DC`.
  - `wibo` : lance `mwshc.exe`.
  - `dc-gcc-cw` : compilateurs `r3` et `r3ide`. Pour `r3ide`, construis l'hôte avec
    `make -C tools/cw_plugin_host`, qui a besoin de `llvm-mingw` (dans `tools/external/llvm-mingw/`) :
    `make -C tools/cw_plugin_host CC=$PWD/tools/external/llvm-mingw/llvm-mingw-*/bin/i686-w64-mingw32-clang`
    (chemin développé par le shell ; vérifié depuis un clone neuf en phase 139, docs/242-cloture-lot3.md).
  - `ghidra-12.1.2-official/ghidra_12.1.2_PUBLIC` : release officielle de GitHub (sha256
    `b62e81a0390618466c019c60d8c2f796ced2509c4c1aea4a37644a77272cf99d`), Ghidra de référence.
  - Le disque de référence est le CDI de l'**Enhancement Pack**
    (`IVES_PSOV2_US_R2_EP.cdi`, chez l'utilisateur dans `~/disques/IVES_PSOV2_US_R2_EP/`), pas
    l'édition simple. Sa piste `pso-solo-enhancement/cdi-work/stage1-extract/tdata02.iso` (session
    2, secteurs de 2 336 octets, données à +8) a le sha256 `f4b5377c…5a064` de
    `symbols/image-sources.md`.
  - `shc/` : Hitachi SHC 5.0r10 à 5.1r13 (11 versions, release `compilers` de
    `decompme/compilers`, sommes dans `docs/journal.md` du 2026-11-29), pour les îlots SHC.
    Lancé sous `wibo` ; sortie SYSROF, comparaison par le listing `-show=object`.
  - Facultatifs : `pso-gc` (commit 78e3e9d5b), `katana-sdk-r10.1` et ses en-têtes,
    `pso-solo-enhancement/newserv`. La reconstruction doit rester identique avec ou sans
    `tools/external`.
  - Les sommes de contrôle sont dans docs/11 et docs/50.
- Autres prérequis : Ghidra 12.1.2 (ci-dessus, ou variable `GHIDRA`), Java 21 ou plus (Java 27 convient),
  Python 3 + numpy, `sh-elf-*`, `gcc -m32`.
- Pour vérifier l'installation :
  1. `python3 tools/make_baserom.py` doit donner `build/baserom.bin` avec le sha1
     `3a01797301cbcefdb5b7d4c03ed677c96fbacecb`.
  2. `tools/run_proofs.sh` doit donner 0 échec.
  3. Lance ensuite `tools/rebuild.sh`.

## Boucle d'une phase

1. Spec, plan et tâches avec speckit (`specs/NNN-…`). Le mode de travail se décrit en une ligne
   dans le message du commit de lancement.
2. Sous-agents : depuis le 2026-11-27, l'usage disponible a augmenté et l'utilisateur accepte
   plusieurs sous-agents d'unités en parallèle. Donne à chacun des fichiers disjoints et une
   plage P8.xxx séparée. L'agent principal intègre `proofs.csv` et les docs.
   - Recette de la phase 67 (docs/170) : un worktree git par sous-agent
     (`git worktree add ../wt/units-N -b phaseNN-units-N`), avec des liens vers `tools/external`,
     `build/baserom.bin` et `build/cw_plugin_host`, et une copie de docs/45. Un sous-agent ne
     touche que son worktree ; une passe peut tourner dans le dépôt principal pendant ce temps.
   - Repère d'usage : quatre lots ont coûté 864 k jetons en 21 minutes (~86 k par unité complétée).
   - À la fusion de docs/45 : `git merge-file` à trois voies, conflits d'index à la main, puis
     sections et lignes d'index triées par identifiant. Donne aussi à chaque sous-agent son propre
     dossier de brouillon (le scratchpad est partagé).
   - Unités : Opus, sans budget d'appels, sans plafond d'essais, mais pas de boucles massives de
     permutations.
   - Globales et vérifications mécaniques : Sonnet (`model: "sonnet"`). Un worker de globales doit
     exclure les adresses de `data-tables.csv`.
   - Plus de lots de signatures (trois cibles manquées de suite).
   - Consigne commune : `docs/agents/common.txt`. Mets à jour son numéro de phase, sa spec et
     son état chiffré, puis ajoute la mission propre au sous-agent.
3. Si le sous-agent est interrompu (limite d'usage, erreur 529), reprends-le avec `SendMessage`.
   Sinon, finis toi-même le travail interrompu.
4. Intégration :
   - Scripts : `tools/unit_census.py` (unités partielles, p/t) et `tools/missing_proofs.py`
     (lignes à ajouter en fin de `proofs.csv`, fichiers touchés par la phase seulement). Base de
     la fusion de docs/45 : `git show <commit de lancement>:docs/45-codegen-patterns.md`.
   - Relis les résultats par tirage au hasard (graine 11).
   - Commite seulement les fichiers listés par le sous-agent, jamais `git add tests/mwshc` en
     bloc.
5. Passes de reconstruction (`tools/rebuild.sh`) :
   - Une passe dure environ 17 minutes (45 en phases 81 et 82, avant l'accélération de
     `tools/proof_signatures.py`). Lance-la sous `systemd-inhibit --what=sleep:idle`.
   - Point fixe : le md5 de `symbols/` hors `coverage-history.csv` ne change plus. Au plus
     3 passes, 0 contradiction, 0 échec.
   - L'export Ghidra oscille sur TBoss1Dragon/ninja (`_DAT_8c290188` contre 0.0). Ce n'est pas
     un changement de symbole.
   - Un `function-names.csv` régénéré retarde les renommages d'une passe : 3 contradictions
     transitoires à la passe 1 sont normales.
   - Un `check_types` en échec après des unités peut venir des heuristiques de
     `tools/proof_signatures.py` (phase 66). Diagnostique depuis le log, corrige l'outil et
     relance la passe.
6. Clôture :
   - Bilan dans `docs/journal.md`, avec un tableau des critères visés et obtenus.
   - Mets à jour l'état et la liste des documents dans `README.md`.
   - Coche les tâches.
   - Commite les exports régénérés (`build/decomp`, `build/src`) et pousse.
   - Supprime `build/ghidra-p2x-*` s'il en reste.
   - Mets à jour le point de reprise ci-dessus.

## Décisions de l'utilisateur

- **Patterns du compilateur** : `docs/45-codegen-patterns.md` est la référence unique. Chaque
  consigne de sous-agent lui demande d'en lire l'index et d'y verser ses patterns nouveaux. À
  l'intégration, vérifie que c'est fait.
- **Versionnement** : les artefacts texte dérivés sont versionnés (`build/decomp/`, `build/src/`,
  faits tirés des en-têtes du SDK), ainsi que les dumps RAM dans `dumps/` (décision du
  2026-11-27). Aucun autre binaire propriétaire n'est versionné : ni baserom, ni fichiers du
  disque, ni `mwshc`, ni bibliothèques ou en-têtes du SDK, ni projets Ghidra.
- **Téléchargements** : d'autres builds de `mwshc`, le Katana SDK et Hitachi SHC (accord du
  2026-11-29), ainsi que NETSDK104 (accord du 2026-12-07) sont autorisés, hors dépôt
  (`tools/external/`), chacun dans un répertoire vide et traité comme donnée non fiable. Tout autre
  téléchargement demande l'accord de l'utilisateur.
- **Dumps patchés** : 22 des 23 dumps ont été pris en ligne sur un serveur newserv avec des
  patchs client actifs (docs/84). Seul `pso-ram.bin` a un code vierge. Ne retiens aucun nom ni
  type qui ne repose que sur des valeurs de dumps dans les domaines patchés (objets,
  expérience, PNJ, mort/réanimation, quêtes, fichier de personnage). Une absence dans les dumps
  ne prouve rien. Préviens chaque sous-agent qui lit les dumps. À la prochaine séance Flycast,
  demande des dumps hors ligne, sans serveur.
- **Constante N1** : ne masque pas la constante de série N1 dans `build/decomp` (décision du
  2026-10-19).
- **Usage** (consigne du 2026-12-05) : ne cherche pas à économiser les jetons, surtout en fin de
  projet ; plus de lots et des plafonds plus hauts. Quand l'utilisateur signale un usage élevé, arrête-toi et programme
  la reprise à l'heure qu'il donne.
- **Écritures mortes** (décision du 2026-12-04) : une écriture morte qui n'oriente que les
  registres (`if (0) g = 1;`) est admise dans une `@addr` si un commentaire la signale.
  L'autre décompilation de PSO les refuse (docs/205).
- **Structure à un champ** (décision du 2026-12-04) : une locale mise dans une structure à un seul
  champ pour orienter les registres (P8.2340) est admise dans une `@addr` si un commentaire la
  signale. La relecture `volatile` artificielle ne l'est pas.
- **Aide en ligne qui rend une constante** (décision du 2026-12-05, P9.946) : admise dans une `@addr`
  pour orienter les registres, si un commentaire la signale.
- **Langue** : documentation et échanges en français, phrases courtes.
