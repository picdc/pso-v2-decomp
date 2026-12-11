# Consignes pour l'agent principal

Décompilation non-matching documentée de PSO Ver.2 Dreamcast USA, conduite en phases
successives. Ce fichier reprend la méthode de travail et les décisions de l'utilisateur, pour
qu'un agent sur n'importe quelle machine reprenne la suite. Il remplace la mémoire locale de
l'ancienne machine. Tiens-le à jour à chaque clôture de phase, en particulier la section
« Point de reprise ».

## Point de reprise

- Lis d'abord la fin de `docs/journal.md`, `git log -8`, puis la phase en cours dans `specs/`.
  Ensuite, continue sans demander.
- Les phases 1 à 112 sont closes (journal du 2026-12-05) : 13 864 fonctions recompilées (98,28 %),
  1 160 unités complètes, 0 contradiction, 0 décompilation en échec ; îlots SHC comptés à part
  (`shc_matched` : 1 041/1 175, 73,88 % de leurs octets). Documents : `docs/170-units-64.md` à
  `docs/216-bounds-1.md` (phases 67 à 112) ; veille en `docs/205`, chacun avec ses documents de lot.
- **Rendement en baisse** (phases 88 à 92) : 66, 42, 34, 32, puis 46 fonctions par phase de quatre
  lots (~1,4 à 1,8 M jetons). Le recensement strict (phase 92) rend un peu mieux (~39 k jetons par
  fonction), surtout en SHC. Phase 93 : +32 (~2,9 M jetons ; deux grosses fonctions mwshc,
  5,7 Ko). **Après la phase 93, il ne reste aucune fonction du jeu jamais tentée** hors impasses
  déclarées. Phase 94 (« reprendre les near proches ») : +30, dont 13 `near` du jeu levées sur
  54 ; ~150 k jetons par fonction (estimations des sous-agents). Les `near` restantes sous
  32 octets sont surtout des impasses confirmées deux fois. Phase 95 (« déblocages ciblés », trois
  lots) : +25 ; `-size` par objet SHC (P9.540) et `near` de taille juste replacent des objets
  entiers ; le lot mwshc rend ~40 k jetons par fonction, les lots SHC bien plus. Phase 96 : +17 ;
  balayage des options SHC épuisé (seul `-size` compte) ; balayage des motifs mwshc : 3 sur ~60.
  Phase 97 (« SHC seulement », choix de l'utilisateur) : +43 fonctions SHC, jeu inchangé.
  Phase 98 : +32 SHC (~70 k jetons par fonction ; reprise des `near` proches ~19 k).
  Phase 99 (`near` proches SHC) : +39.
  Phase 100 : +21 (~310 k jetons par fonction) ; PPP et modem ne rendent plus rien.
  Phase 101 (« ASK seul, 1 lot ») : +8. Veille (docs/205) : recettes CodeWarrior de l'autre
  décompilation PSO à essayer sur le jeu ; écritures mortes admises avec commentaire.
  Phase 102 (« Jeu : recettes CodeWarrior ») : +35 du jeu (88,11 %), ~75 k jetons par fonction ;
  formes nouvelles (De Morgan, `p == 0`, `(void)v;`) plus rentables que les recettes. Impasses dominantes : registres conservés en mwshc (P8.1805), variables
  gardées en pile en SHC (P9.346).
- **Limite d'usage** atteinte en phases 86 et 89, après trois phases de quatre lots (~1,7 M jetons
  chacune) dans la même fenêtre de cinq heures ; sous-agents repris par `SendMessage`.
- **Quatre lots par phase** depuis la phase 83 (l'utilisateur : « on repasse à 4 agents après
  cette phase »). Cinq lots ont tourné aux phases 79 à 82, sans atteindre la limite d'usage.
- **Phase 104** (`specs/103-cw-3`) : +56 du jeu ; relire la structure de l'image d'abord est la
  consigne qui rend le mieux. Il reste 36 `near` du jeu (docs/208).
- **Phase 105** (`specs/104-cw-4`) : +237 du jeu. Les anciennes impasses se réessaient : la plupart
  passent avec les formes récentes. Il reste 163 `near` du jeu (docs/209).
- **Phase 106** (`specs/105-cw-5`) : +70 du jeu. Il reste 99 `near`, surtout des registres permutés
  (docs/210).
- **Phase 107** (`specs/106-cw-6`) : +24 du jeu ; rendement en baisse (~15 appels par fonction). Il reste
  75 `near` du jeu et 304 fonctions SHC (docs/211).
- **Phase 108** (`specs/107-shc-5`) : lot d'essai SHC concluant, +72 (~6,6 appels par fonction). Mettre
  une `near` à la bonne taille libère ses voisines (P9.883).
- **Phase 109** (`specs/108-shc-6`) : +87 SHC (~9 appels par fonction).
- **Phase 110** (`specs/109-shc-7`) : +15 SHC (~20 appels par fonction) : piste SHC épuisée, 107 `near`.
- **Phase 111** (`specs/110-cw-7`) : +15 du jeu sur 75 `near`, ~100 appels par fonction malgré des reprises.
  Les 60 `near` du jeu restantes sont des impasses de registres.
- **Phase 112** (`specs/111-bounds-1`) : `proof_starts` lit les `.c` SHC ; 22 fonctions SHC ajoutées
  (noms dans `sdk-analysis-names.csv`). Un début SHC prouvé a besoin d'une ligne de nom, sinon
  contradiction `nom-generique`.
- **Phase 113** (`specs/112-jumptables-1`) : `tools/jump_tables.py` et `ApplyJumpTables.java` (tables de
  saut lues dans l'image) ; corps tronqués 62 → 3. Les 572 de la phase 112 comptaient les pools : comparer
  au code atteint, pas à la taille de la preuve. Override de table seulement s'il manque (Ghidra 12.1.2
  meurt sinon).
- **Phase 114** (`specs/113-jumptables-2`) : règle `tail` (épilogue partagé), 25 tables SDK,
  `tools/check_bodies.py` dans `rebuild.sh` (restes admis : `symbols/body-exceptions.csv`).
- **Phase 115** (`specs/114-mutability-1`) : `ApplyMutability.java` après `DreamcastRE.java` (variables de
  RAM marquées `CONSTANT` à tort) ; preuves d'écriture dans `symbols/data-writes.csv`.
- **Phase 116** (`specs/115-decomp-warnings-1`) : `ExportDecomp` retire le bruit FPSCR des blocs
  « unreachable » ; sauts de queue en `CALL_RETURN` avec prototype de l'appelant fixé (sinon le retour
  est perdu). Toujours comparer les types de retour de `build/decomp` avant d'intégrer.
- **Phase 117** (`specs/116-decomp-warnings-2`) : `symbols/volatile.csv` (attentes actives) et MMIO en
  `VOLATILE` ; délai de code mort `ram` à 3 (`SetDeadcodeDelay.java`) ; délai de pile laissé (effet mêlé).
- **Phase 118** (`specs/117-decomp-warnings-3`) : délai de pile par fonction (`symbols/deadcode-delays.csv`,
  relu une à une) ; piste des avertissements close.
- **Phase 119** (`specs/118-shc-8`) : `permute.py` lit les `.c` SHC (`// @compiler shc-…`) ; +26 îlots SHC. Ses
  résultats changent souvent le sens : relire chacun. Note CSV sans virgule (sinon colonne coupée).
- **Phase 120** (`specs/119-shc-9`) : second passage SHC, +13 (1 080/1 175). Les balayages de script
  dépassent les plafonds : les compter à part des variantes écrites.
- **Phase 121** (`specs/120-cw-8`) : second passage sur les `near` du jeu, +7. Lancer `permute.py` depuis
  la forme saine (sans astuce), puis réduire son résultat au seul changement utile.
- **Phase 122** (`specs/121-near-3`) : `// @library katana:Gnu/LIB.a membre` prouve une fonction identique à un
  membre ELF du kit (compte dans `shc_matched` ; source C gardée `near`). Forme saine : 4 gains sur 7.
- **Phase 123** (`specs/122-near-4`) : `tools/sdk_library_proofs.py` génère `tests/mwshc/sdk/` (indicateur
  `sdk_matched`, à part). Remonter les locales de bloc en tête (P8.2580). Un pragma interdit qui fait passer
  désigne un niveau : essayer `-O3` sur toute l'unité (P8.2600).
- **Phase 124** (`specs/123-near-5`) : mutations de portée dans `permute.py` (`--no-scope` pour les retirer) ;
  sans effet en SHC (P9.1280). Tranche de membre : `// @addr ADDR sym[0xS:0xE]` (`sdk_text` englobant).
- **Phase 125** (`specs/124-near-6`) : garde-fous de sens dans `permute.py` ; mesure unique avec
  `mw_compare.py` (`--raw` pour l'ancienne). Lire l'écart et nommer une hypothèse avant de chercher.
- **Phase 126** (`specs/125-near-7`) : Katana SDK R11b dans `tools/external/katana-sdk-r11b/`
  (`// @library katana:r11b:…`, `KATANA_SDK_DIR_R11B`) ; garde-fous de dépendance dans `permute.py` ;
  `mw_compare.py --diff` aligné par adresse.
- **Phase 127** (`specs/126-near-8`) : plus aucun `#pragma opt_*` dans les preuves ; `volatile`
  artificiel → `&x;` signalé (P8.2762) ; `permute.py --types` (désactivé par défaut) ; fonctions
  `sdk_text` de moins de 8 octets prouvées par ancrage (`sdk_library_proofs.py`).
- **Phase 128** (`specs/127-near-9`) : aucun autre build de mwshc public (P8.2680 sans issue) ;
  `// doublon` pour une `near` déjà prouvée ailleurs ; code statique de tête `@head:sym[0xS:0xE]` ;
  `match_sdk_libs.py` garde les lignes manuelles (`HAND_EXACT_ROWS`). Zone `auto_inline off` : la
  retirer seulement si l'objet reste identique.
- **Phase 129** (`specs/128-near-10`) : NETSDK104 (`tools/external/netsdk104/`, accord de l'utilisateur)
  lu par `tools/sysrof.py` ; `// @library netsdk104:LIB module` (`NETSDK104_DIR`, `tests/mwshc/netsdk/`).
  Lire les octets, pas les numéros de version. Copie convertie (`int n = rem`) plutôt que `&n;` (P9.1460).
  Brouillon durable hors `/tmp` : `pso/scratch/pNNN/`. Push : l'utilisateur pousse lui-même.
- **Phase 130** (`specs/129-near-11`) : noms des fonctions SHC et des globales repris de NETSDK104
  identique à l'octet (`tools/netsdk_names.py`, provenance `sdk-exact`). 26 artifices retirés ; un
  artifice gardé porte son écart sans lui. Copie en local (`k2 = keylen; kl = k2;`) plutôt que `&x;`.
- **Phase 131** (`specs/130-near-12`) : pour une fonction « différée » (rare : premier constructeur,
  objet local à constructeur), mwshc produit son code en lisant la suivante ; un pragma agit alors sur
  elle (P8.2960, borné par P8.3020 en phase 132). Affectation chaînée C++ pour les copies de `pos`
  (P8.3003). Les `(void)` des constructeurs d'ennemis n'ont pas de cause commune (P8.3001).
- **Phase 132** (`specs/131-near-13`) : indicateur séparé `sdk_equiv` (`tools/sdk_equiv.py`, même code à
  appels et littéraux vérifiés par nom près ; jamais compté dans `sdk_matched`). Copie chaînée de
  `max_hp` contre les lectures mortes des constructeurs (P8.3040). Pause demandée après cette phase.
- **Phase 133** (`specs/132-near-14`) : aide en ligne signalée qui range, relit et rend un champ (P8.3080) à la
  place des `(void)` des constructeurs ; lectures mortes 48 → 13 (12 par forme ordinaire, 3 en écritures mortes
  P8.3100). `sdk_equiv` 75 (règles `@base`, `@static`). `permute.py --max-minutes` vérifié à chaque résultat.
- **Phase 134** (`specs/133-artifices-1`) : +1 (8C19804C) ; artifices du jeu 22 → 13 (tests de sortie joints
  par `||`, P8.3121) ; l'aide P8.3080 reste propre aux constructeurs. SHC : prototype prouvé de l'appelée
  (P9.1600) ; `#pragma inline` pire. `sdk_equiv` 79 (pool de fin de membre lu seulement).
- **Phase 135** (`specs/134-sdksrc-1`) : `tests/mwshc/sdksrc/` : fonctions de `sdk_text` d'une autre version
  prouvées par une source C (SHC 5.1r13), indicateur séparé `sdk_src` (72) ; une fonction prouvée en C sort
  de `sdk_equiv` (51). Un objet se prouve en un seul fichier. Bornes : action `trim` ; `@data:` pour
  `_START_SYS`. `phase_rows.py` lit les fichiers non suivis (`-uall`).
- **Phase 136** (`specs/135-sdksrc-2`) : `sdk_src` 72 → 125 (objet `mwsfd` entier, gdfs, TCP), `sdk_equiv` 16.
  Écrire l'objet entier place les `bsr` et les pools. Une note de `globals.csv` doit citer une valeur de dump
  (`pso-ram.bin=0x…`) ; `phase_passes.sh` rend maintenant le code de la dernière passe.
- **Phase 137** (`specs/136-sdksrc-3`) : `sdk_src` 137, `sdk_equiv` 12 ; 31 `near` de `sdk_text` restent, écart
  mesuré et cause nommée (docs/241). Une globale couverte par deux entrées de pool se tranche en mots. Retour
  flottant : signature manuelle dans `tools/gen_types.py` (`MANUAL_SIGNATURES`).
- **Phase 138** (`specs/137-arch-1`) : `docs/arch/` (20 docs : moteur, réseau, jeu, guide de patch SH-4,
  index « modifier X → regarder Y »). `tools/arch_check.py` contrôle adresses, noms et chemins cités
  (`--where ADDR` : zone, fonction, preuve, références). Corrections de `symbols/` relevées en fin de
  `docs/arch/README.md`. Suite prévue : phase de clôture, puis fin de l'enchaînement.
- **Scripts d'intégration** : `tools/phase_passes.sh SORTIE` (passes jusqu'au point fixe, en
  arrière-plan) et `tools/phase_rows.py PHASE DOC` (lignes de `proofs.csv`).
- **Gisement** (fin de phase 80) : ~330 fonctions de moins de 300 octets et ~290 de 300 à 700
  octets jamais tentées, sur ~200 unités ouvertes ; puis les grosses. Les îlots SHC
  (`access_ppp_tcp`, `dricas_auth`, `hitachi_libc`, `shc_misc_*`, ~1 100 fonctions) sont hors de
  portée de mwshc. SHC est outillé depuis la phase 82 (`tools/shc.sh`, `tests/mwshc/shc/`, docs/45 P9) :
  5.1r13, `-cpu=sh4 -endian=little -fpu=single`.
- **`check_types` en échec** après des unités : voir la phase 77 (macro `V(n)` mal expansée par
  `tools/proof_signatures.py`, corrigé) et la phase 66.
- **Limite d'usage** : une phase de six lots coûte ~3 à 3,5 M jetons ; la limite de cinq heures a été
  atteinte pendant les phases 70 et 71. Si elle tombe, reprendre chaque sous-agent par `SendMessage` (leur
  travail reste dans les worktrees).
- **Quasi-correspondances** : `tools/permute.py` (recherche locale de variantes à règles, ~100
  variantes par seconde, sans coût d'usage). Les sous-agents le lancent eux-mêmes (`--jobs 2`,
  3 minutes) : 4 correspondances en phase 69. En reprise par l'agent principal, il n'a rien trouvé
  de plus (US2 de la phase 69). Une correspondance qui exige un pragma `opt_*` ne compte pas, mais
  indique la forme à écrire en source ordinaire (P8.326).
- Passes de référence : toujours sans `PSO_LOCAL_INPUTS` (inutile depuis que les 23 dumps et le
  disque EP sont en place) et avec **Ghidra 12.1.2** (défaut de `tools/rebuild.sh` quand
  `tools/external/ghidra-12.1.2-official/` existe). Ghidra 12.2 fait mourir le décompilateur sur
  11 fonctions et change `build/decomp` : ne l'utilise pas.
- Le rendement des globales est faible : privilégie les unités.
- L'utilisateur enchaîne les phases : après une clôture, prépare et lance la suivante
  (speckit : `specs/NNN-…`, skills dans `.claude/skills/`).

## Mise en place sur une nouvelle machine

- Les 23 dumps RAM sont versionnés dans `dumps/`, et les outils les lisent là par défaut
  (`DUMPS` dans `tools/rebuild.sh`, premier argument des autres outils ; voir `dumps/README.md`).
- Les outils tiers vont dans `tools/external/`, ignoré par git et jamais versionné (commit
  `0625e98b`). La liste et la provenance sont dans `docs/journal.md`, entrée du 2026-11-27 :
  - `dc-re-ghidra` : nécessaire à `tools/rebuild.sh` (variable `DCRE`).
  - `codewarrior-dc` : `mwshc` par défaut (build du 21 mars) et `Runtime_DC`.
  - `wibo` : lance `mwshc.exe`.
  - `dc-gcc-cw` : compilateurs `r3` et `r3ide`. Pour `r3ide`, construis l'hôte avec
    `make -C tools/cw_plugin_host`, qui a besoin de `llvm-mingw`.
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
