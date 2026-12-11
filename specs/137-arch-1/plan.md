# Plan : Phase 138

- Quatre sous-agents Opus, worktrees `../wt/p138-1..4`, branches `phase138-1..4`, base au commit du plan.
- Lot 1 : `docs/arch/10-moteur.md` (et `docs/arch/1x-*.md` au besoin).
- Lot 2 : `docs/arch/20-reseau.md` (et `docs/arch/2x-*.md`).
- Lot 3 : `docs/arch/30-jeu.md` (et `docs/arch/3x-*.md`).
- Lot 4 : `docs/arch/40-patch-sh4.md` ; `tools/arch_check.py` (écrit au lancement par l'agent principal ;
  le lot 4 peut l'étendre).
- Chaque lot lance `python3 tools/arch_check.py docs/arch/<ses fichiers>` avant de rendre : 0 erreur.
- Intégration : `docs/arch/README.md` et `docs/arch/00-index-modifier.md` (fusion des tables « modifier X →
  regarder Y » de chaque lot), `arch_check.py` sur tout `docs/arch/`.
- Aucun lot ne touche `symbols/`, `tests/`, `build/`.
- Brouillon durable : `../scratch/p138/lotN/`.
