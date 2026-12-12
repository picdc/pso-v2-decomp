# Phase 147 — Table des pointeurs (L4) et place sur le CD-R

Demande de l'utilisateur (2026-12-12) : avancer sur le plan de `../pso-v2-ep2/docs/00-plan.md`.
Étape L4, et la place sur le disque (risque du plan : 65 secteurs libres après la phase 145).

## Critères

- L4 : chaque mot de 32 bits de l'image dont la valeur tombe dans 8C010000..fin du bss est classé
  (pointeur sûr, non-pointeur sûr) ; 0 mot non classé ; table versionnée (texte) et outil ; contre-épreuve
  sur `dumps/pso-ram.bin` ; usage : réécrire toutes les références d'un objet déplacé (prépare L5, Z2).
- Place sur le CD-R : outil qui libère des secteurs dans la piste du jeu (film d'introduction partagé par
  cinq noms, ~72 Mo, ou autre choix justifié) sans casser le démarrage ; les outils de construction
  (`zone144.py`, `weapon146.py`, `enemy145.py`, `extension.py`) peuvent s'en servir.
- Doc `docs/252-pointeurs-1.md` ; README, journal, CLAUDE.md.
