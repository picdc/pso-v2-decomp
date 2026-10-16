# Quickstart — valider la phase 4

```bash
tools/rebuild.sh                     # pipeline complet, SDK/classes/bornes inclus
python3 tools/coverage.py --no-append
python3 tools/gen_sources.py --check # 100 % des fonctions placées une fois, index complet
ls build/src/ && less build/src/INDEX.md
```

| Scénario | Attendu |
|---|---|
| SC-001 | fonctions de la zone SDK nommées ≥ 70 % |
| SC-002 | `named_pct` > 55 |
| SC-003 | ≥ 10 classes avec layout, question `TObject` tranchée, +2 000 accès `this->` dans l'export |
| SC-004 | `gen_sources.py --check` : 0 fonction manquante ou dupliquée, index complet |
| SC-005 | `docs/19-open-points.md` : chaque point a un statut final |
| SC-006 | deux reconstructions : `git diff --stat symbols/` vide, arborescence identique (sha) |
