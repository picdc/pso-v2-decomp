# Feature Specification: Phase 138 — architecture du jeu pour les patchs SH-4

**Feature Branch**: `137-arch-1`

**Created**: 2026-12-11

**Status**: Lancée (phase 137 close, commit 46eaa0ca)

**Input**: demande de l'utilisateur : rendre le code décompilé lisible par un agent futur qui proposera des
patchs SH-4, en comprenant comment les choses interagissent. Les preuves (`tests/mwshc/`) sont commentées
pour la correspondance, pas pour la réutilisation. 13 886 fonctions du jeu recompilées à l'identique ;
`build/src/` range les 20 087 fonctions par unité.

## User Stories

1. **US1 (P1)** : moteur (lot 1) : démarrage, boucle principale, tâches `TObject` (arbre, `run_task`,
   `render`, destruction), tas et allocateurs, chargement de fichiers (GD-ROM, AFS/GSL/PRS), rendu (Ninja,
   FPSCR), entrées, son, mémoire VMU.
2. **US2 (P1)** : réseau (lot 2) : pile (PPP, modem, LAN, TCP), `TProtocol` et sockets, commandes du
   serveur, sous-commandes 6x (envoi, réception, table des traitants), synchronisation des joueurs et des
   ennemis, lobby, salles, chiffrement.
3. **US3 (P1)** : jeu (lot 3) : joueurs, ennemis (états, IA), objets et inventaire, combat (dégâts,
   techniques), cartes et zones, quêtes (machine virtuelle, 392 `qop_`), menus et fenêtres.
4. **US4 (P1)** : guide de patch SH-4 (lot 4) : ABI mwshc et SHC (registres, pile, retours flottants,
   `this`, vtables), FPSCR, sauts de queue, pools de littéraux, où accrocher un patch (vtables, tables de
   traitants, pointeurs de fonction), mémoire libre, globales et structures clés, pièges ; outil de contrôle
   des adresses citées (`tools/arch_check.py`).

## Success Criteria

- **SC-001** : `docs/arch/` : un document par lot, un index « modifier X → regarder Y » et une entrée
  `docs/arch/README.md`.
- **SC-002** : chaque affirmation cite une adresse (8 chiffres hexadécimaux) et un fichier : preuve
  (`tests/mwshc/...`, identique à l'octet) ou analyse (`build/src/...`, `symbols/...`). Le niveau de
  certitude est dit.
- **SC-003** : `tools/arch_check.py` vérifie que chaque adresse citée existe dans `symbols/` avec le nom
  cité ; 0 erreur.
- **SC-004** : rien dans `symbols/` ni `tests/` ne change ; reconstruction inchangée.
