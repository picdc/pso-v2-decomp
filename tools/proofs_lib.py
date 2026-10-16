"""Shared access to symbols/proofs.csv (phase 3, docs/14-proofs.md).

A row (address, symbol_file, item, hypothesis, proof_file) says that a
byte-identical recompilation with mwshc (tools/run_proofs.sh) confirms the
entry `item` at `address` of `symbol_file`. Generators call `upgrade()` so that
such entries become confidence `certain`, with the proof cited in the note.
"""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROOFS = ROOT / "symbols" / "proofs.csv"


def load(symbol_file):
    """{address (int): proof_file} for one symbol file, e.g. 'symbols/signatures.csv'."""
    if not PROOFS.exists():
        return {}
    with PROOFS.open() as f:
        return {int(r["address"], 16): r["proof_file"]
                for r in csv.DictReader(f) if r["symbol_file"] == symbol_file}


def upgrade(proofs, address, confidence, note):
    """Return (confidence, note) after applying a proof for `address`, if any."""
    proof = proofs.get(address)
    if proof is None:
        return confidence, note
    tag = f"[mwshc-proof {Path(proof).name}]"
    return "certain", f"{note} {tag}".strip() if tag not in note else note
