#!/bin/sh
# Passes de reconstruction jusqu'au point fixe (au plus 3), pour la clôture d'une phase.
# Usage : tools/phase_passes.sh FICHIER_DE_SORTIE   (lancer en arrière-plan ; ~17 min par passe)
# Chaque passe : tools/rebuild.sh sans PSO_LOCAL_INPUTS ni GHIDRA, md5 de symbols/ hors
# coverage-history.csv. Les journaux de passe vont dans FICHIER_DE_SORTIE.passN.log.
# Code de sortie : celui de la derniere passe (phase 136 : rc=1 d une passe ne passe plus inapercu).
cd "$(dirname "$0")/.."
OUT=${1:?usage: tools/phase_passes.sh OUTPUT_FILE}; : > "$OUT"; prev=
for i in 1 2 3; do
  env -u PSO_LOCAL_INPUTS -u GHIDRA systemd-inhibit --what=sleep:idle --why="pso rebuild" tools/rebuild.sh > "$OUT.pass$i.log" 2>&1; rc=$?
  git checkout -- symbols/coverage-history.csv
  m=$(find symbols -type f ! -name coverage-history.csv | sort | xargs cat | md5sum)
  echo "pass $i rc=$rc: $m" >> "$OUT"
  grep -E "check_types|^matched|units_complete|shc_matched|contradictions" "$OUT.pass$i.log" | tail -7 >> "$OUT"
  [ "$m" = "$prev" ] && break; prev=$m
done
echo DONE >> "$OUT"
exit $rc
