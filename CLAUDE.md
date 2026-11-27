# Consignes pour l'agent principal

Décompilation non-matching documentée de PSO Ver.2 Dreamcast USA, conduite en phases
successives. Ce fichier reprend la méthode de travail et les décisions de l'utilisateur, pour
qu'un agent sur n'importe quelle machine reprenne la suite. Il remplace la mémoire locale de
l'ancienne machine. Tiens-le à jour à chaque clôture de phase, en particulier la section
« Point de reprise ».

## Point de reprise

- Lis d'abord la fin de `docs/journal.md`, `git log -8`, puis la phase en cours dans `specs/`.
  Ensuite, continue sans demander.
- Les phases 1 à 68 sont closes (journal du 2026-11-27) : 9 163 fonctions recompilées (48,89 %),
  982 unités complètes, 0 contradiction, 0 décompilation en échec. Documents : `docs/170-units-64.md`
  (phase 67) et `docs/171-units-65.md` (phase 68), chacun avec ses documents de lot.
- **Gisement principal** : les partielles **sans fichier d'unité** (105 restantes, ~837 Ko de
  manques ; recensement : unités de `translation-units.csv` dont aucune fonction prouvée n'est dans
  `tests/mwshc/units/`). En phase 68, six lots de six unités ont donné 498 fonctions et 18 unités,
  à ~6 k jetons par fonction. Les dernières fonctions des unités presque complètes coûtent dix fois
  plus (impasses anciennes).
- **Phase 69** : à préparer avec speckit (`specs/068-…`). Suite du recensement en lots parallèles,
  fichiers neufs en `r3ide` ; reprise des noms et découpages signalés en docs/171 « Restes ».
- **Quasi-correspondances** : `tools/permute.py` (recherche locale de variantes à règles, ~100
  variantes par seconde, sans coût d'usage ; le LLM local a été écarté, trop lent). À l'essai, il a
  trouvé 3 correspondances sur 22 impasses (journal du 2026-11-27). Décisions de l'utilisateur pour
  la phase 69 :
  - **intégrer `TObjCMLoadAfsTextureReq::find_afs_index` 8C140128** : une déclaration déplacée
    (`char **names = …` deux lignes plus bas), sans pragma. Régénérer avec `python3
    tools/permute.py tests/mwshc/units/TObjCMLoadAfsTextureReq.cpp 8C140128 --sym
    find_afs_index__23TObjCMLoadAfsTextureReq --def "long TObjCMLoadAfsTextureReq::find_afs_index("
    --iters 8000 --jobs 12` (MATCH à l'essai 4139, graine 2026), relire, intégrer ;
  - **ne pas intégrer** `TItemProUnit::update_equipped` 8C17BAE0 (`#pragma opt_common_subs off`) ni
    `TObjEneMe1CanadinLeader::can_attack_target` 8C095BD4 (`#pragma opt_propagation off`) : le
    pragma ne vaut que pour la fonction (mis en tête du fichier, il casse 2/12 et 4/7 fonctions).
    Les consigner dans docs/45 en « observé, non prouvé », à côté de P8.172 ;
  - lancer `permute.py` sur les impasses de moins de ~30 octets avant de les confier à un
    sous-agent.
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
   - Relis les résultats par tirage au hasard (graine 11).
   - Commite seulement les fichiers listés par le sous-agent, jamais `git add tests/mwshc` en
     bloc.
5. Passes de reconstruction (`tools/rebuild.sh`) :
   - Une passe dure environ 17 minutes. Lance-la sous `systemd-inhibit --what=sleep:idle`.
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
- **Téléchargements** : d'autres builds de `mwshc` et le Katana SDK sont autorisés, hors dépôt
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
- **Usage** : sois économe. Quand l'utilisateur signale un usage élevé, arrête-toi et programme
  la reprise à l'heure qu'il donne.
- **Langue** : documentation et échanges en français, phrases courtes.
