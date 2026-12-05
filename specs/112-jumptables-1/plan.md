# Implementation Plan: Phase 113

Un sous-agent Opus outilleur, worktree `../wt/p113-1` (branche `phase113-1`), autorisé à lancer
`tools/rebuild.sh` dans son worktree (Ghidra 12.1.2). Contrôle : comparer `functions.csv` aux tailles
des preuves (`tools/run_proofs.sh -v`). Document `docs/217-jumptables-1.md` (le sous-agent écrit le
détail ; l'agent principal le bilan). Patterns éventuels : P1.x de docs/45 (bornes).
