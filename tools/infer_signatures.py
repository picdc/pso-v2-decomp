#!/usr/bin/env python3
"""Infer function prototypes from the SH-4 register dataflow (phase 7, docs/30-signatures.md).

Pipeline (tools/signatures/):
  1. flow.py   : dataflow of every function of symbols/functions.csv on build/baserom.bin
                 (parameters read, stack arguments, uses, return registers, call sites), iterated
                 to a fixed point -> build/signatures/flow.pkl
  2. synth.py  : prototype of each named function without a newserv/manual signature, or the
                 reason it is rejected -> build/signatures/candidates.csv; then pointers.py
                 (phase 8, docs/34-typed-pointers.md) types the `void *` parameters / returns
                 whose pointee is established by the call graph -> build/signatures/pointers.csv
  3. emit.py   : kept prototypes -> symbols/analysis-signatures.csv (sorted, deterministic),
                 merged afterwards by tools/gen_types.py into symbols/signatures.csv.
Phase 16 (docs/72-signatures-3.md): rules R1-R5 of synth.py (r0 read again on every return path
-> void; register never written by the callers -> read arity; parameter only relayed -> void *;
value written without direct caller; C name of the `rNN.<lib>.a._sym` library functions), each
calibrated against the prototypes of the byte-identical recompilations.
Phase 17 (docs/77-type-precision.md): rules R6-R14 (typed pointer returns of `new T`, narrow
returns extended by the callers, classes read from the accessed fields, Katana header and C++
decoration types, interior pointers, narrow arguments loaded without extension, stack parameters).
Phase 20 (docs/90-signatures-4.md): rules R15-R20, R22 (arity and return of a virtual slot from its
family, float slots, values loaded before rts, last parameter relayed by a table-reached function,
void return paths through callees without prototype, registers live at an indirect call that no
caller writes, header integer types of relayed SDK parameters). SIG_BUILD overrides the
intermediate directory (default build/signatures/; tools/gen_types.py reads flow.pkl there too).
Phase 22 (docs/99-signatures-5.md): rules R23-R25 (r0 copied from a call result before every
return -> value; parameter read without a typing use -> void *; parameter only stored -> int), the
Katana header priority kept through a reference pass without these rules.
Phase 23 (docs/103-signatures-6.md): flow.py follows the jump tables of dense switches (mova + jmp,
S1); rules R26-R30 (register set at every site but never written for the call -> read arity;
void paths of an implementation and the empty `rts ; nop` body decide a slot family's return; r0
of a call already used by the function counts as re-read; parameter passed on in another argument
register).

Phase 32 (docs/125-signatures-9.md): flow.py tracks fr0 written and not read again before rts
(rts_ffresh); rules X1-X4, X6-X11 of synth.py (fr0 freshness instead of "a float may reach fr0",
r0 of indirect calls and of typed-pointer callees in the minimal `void` reading of docs/107 V6,
registers live at an indirect call beyond the read arity when the function reads its own
parameters, C library under qualified names, decorated Metrowerks runtime functions, SDK accessor
stubs, float registers only relayed to callees that do not take them, Katana header floats of the
fschg routines), each calibrated against the proofs or the Katana headers.

Inputs (read-only): build/baserom.bin, symbols/functions.csv, function-names.csv, method-names.csv,
class-hierarchy.csv, vtables.csv, sdk-matches.csv, compiler-runtime-labels.txt, signatures.csv
(its `analysis` rows are ignored), symbols/types/{base,objects,classes,commands,globals}.h,
symbols/globals.csv,
tests/mwshc/*.cpp (concordance notes only). Intermediate files: build/signatures/.

Usage: tools/infer_signatures.py [--check]
  --check : write nothing to symbols/, exit 1 if symbols/analysis-signatures.csv would differ.
"""
import os
import pickle
import sys
import time

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'signatures'))
BUILD = os.environ.get('SIG_BUILD') or os.path.join(ROOT, 'build', 'signatures')   # phase 20: overridable (parallel work)
OUT = os.path.join(ROOT, 'symbols', 'analysis-signatures.csv')


def main():
    check = '--check' in sys.argv[1:]
    os.makedirs(BUILD, exist_ok=True)
    t0 = time.time()
    import flow
    an, infos, funcs = flow.run(iterations=8)
    with open(os.path.join(BUILD, 'flow.pkl'), 'wb') as f:
        pickle.dump((an.params, infos), f)
    import synth          # loads flow.pkl at import
    synth.main()
    import emit
    text, n, nproof = emit.render()
    print('infer_signatures: %d signatures (%d concordent avec une source mwshc), %.0f s'
          % (n, nproof, time.time() - t0))
    import proof_sources    # the notes of OUT name the agreeing proofs; build/signatures/ above is needed anyway
    proof_sources.guard('infer_signatures', 'symbols/analysis-signatures.csv')
    if check:
        same = os.path.exists(OUT) and open(OUT).read() == text
        print('infer_signatures --check:', 'identique' if same else 'DIFFERENT')
        return 0 if same else 1
    with open(OUT, 'w') as f:
        f.write(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
