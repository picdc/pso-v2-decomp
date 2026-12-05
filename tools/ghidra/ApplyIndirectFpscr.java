// Phase 15 US3 (docs/69-proof-feedback-3.md §2, docs/62 §5, docs/45 P6.1): give the indirect
// calls (virtual methods, function pointers) the FPU-mode-preserving model __mw_fpscr.
//
// ApplyFpscrConvention.java puts __mw_fpscr on the functions, so that a direct call keeps
// FPSCR.SZ/PR/FR known. An indirect call has no callee: the decompiler takes its "evaluation model
// for called functions", the default __stdcall, and the fmov after the call are decompiled twice
// (cVarN = '\0'). Phase 14 tried to change that evaluation model globally (reflection on
// BasicCompilerSpec.evalCalledModel) and lost float arguments (fr5 instead of fr4), see docs/69 §2.
//
// Here each indirect call site gets an override prototype (HighFunctionDBUtil.writeOverride, the
// "Override Signature" action of the listing): `undefined f(...)` with the model __mw_fpscr.
// The prototype locks nothing: no named parameter, varargs (the decompiler keeps recovering the
// arguments by trials, as without override), an undefined return (r0/fr0 recovered from the use).
// Only the model changes, and with it the FPSCR bits, which become unaffected.
//
// An indirect call site is a CALLIND p-code op that the decompiler keeps (target not constant):
// mwshc calls every function by `mov.l lit,r0 ; jsr @r0`, so each function with a jsr is
// decompiled once here, without override; the jsr resolved to a constant are direct (a jsr without
// reference may be one: an unlocked override there replaces the callee's locked prototype and
// loses its parameters and return type, first try of phase 15). Excluded: call sites in the functions of <fpscr-safety.csv> whose verdict is not
// "restores" and in the functions that write the mode without a verdict (they keep the default
// model, ApplyFpscrConvention.java), and call sites in the SDK range (8C34D000..8C420000, except the
// Ninja library since phase 16: the only
// function of the mode-changing exceptions reachable through a data pointer is the VMU fiber
// server 8C37F598, called from the SDK; docs/62 §2).
// Re-running replaces the overrides with identical ones; a call site that is no longer indirect
// keeps no override (they are removed first).
//
// Headless (read-write, after ApplyFpscrConvention.java):
//   -postScript ApplyIndirectFpscr.java <repo>/symbols/fpscr-safety.csv
//@category PSO

import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileOptions;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.data.DataType;
import ghidra.program.model.data.Undefined4DataType;
import ghidra.program.model.data.FunctionDefinitionDataType;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.listing.FlowOverride;
import ghidra.program.model.symbol.RefType;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.pcode.HighFunctionDBUtil;
import ghidra.program.model.pcode.PcodeOp;
import ghidra.program.model.pcode.PcodeOpAST;
import ghidra.program.model.symbol.Namespace;
import ghidra.program.model.symbol.Symbol;
import ghidra.program.model.symbol.SymbolIterator;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;

public class ApplyIndirectFpscr extends GhidraScript {
    static final String MODEL = "__mw_fpscr";
    static final long SDK_LO = 0x8C34D000L, SDK_HI = 0x8C420000L;
    // phase 16 (docs/75 section 6): the Ninja library (ninja.elf.lib of symbols/sdk-matches.csv,
    // 8C38732C..8C3D13AC) calls only Ninja / Kamui callbacks and game functions, never the VMU
    // fiber server 8C37F598 (its only pointer is loaded by _buInit 8C37F494): its call sites
    // are not excluded (njCnkEasyPlist, njDrawLine3D, njMotionIntScale... lose their doubled branches)
    static final long NINJA_LO = 0x8C387000L, NINJA_HI = 0x8C3D1400L;

    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 1) {
            printerr("usage: ApplyIndirectFpscr.java <fpscr-safety.csv>");
            return;
        }
        Map<Long, String> verdict = new HashMap<>();
        List<String> lines = Files.readAllLines(Path.of(args[0]));
        for (String l : lines.subList(1, lines.size())) {
            if (l.isBlank()) continue;
            String[] c = l.split(",", -1);
            verdict.put(Long.parseLong(c[0], 16), c[1]);
        }
        if (currentProgram.getCompilerSpec().getCallingConvention(MODEL) == null) {
            printerr("ApplyIndirectFpscr: modele " + MODEL + " absent (lancer ApplyFpscrConvention.java avant)");
            return;
        }
        FunctionDefinitionDataType proto = new FunctionDefinitionDataType("mw_fpscr_indirect",
            currentProgram.getDataTypeManager());
        proto.setReturnType(Undefined4DataType.dataType);
        proto.setVarArgs(true);
        proto.setCallingConvention(MODEL);

        int sites = 0, funcs = 0, skippedFn = 0, skippedSdk = 0, removed = 0, failed = 0, direct = 0,
            undecompiled = 0, outside = 0;
        DecompInterface di = new DecompInterface();
        di.setOptions(new DecompileOptions());
        di.openProgram(currentProgram);
        // phase 16 (docs/75 section 6, docs/45 P2.7): a tail call `mov.l lit(f),rN ; jmp @rN` that the
        // analysis left as a COMPUTED_JUMP (one flow reference, to the entry of another function)
        // is decompiled as a jump into f: the code of f is shown inline in the caller, and its
        // indirect calls get no override there (their override belongs to f: a second one at the
        // same address replaces it). The jump becomes CALL_RETURN, as the analysis does for the
        // other tail calls (TObjEvtCollision_render_shadows 8C1885FE -> 8C188734).
        int tails = 0;
        InstructionIterator jit = currentProgram.getListing().getInstructions(true);
        while (jit.hasNext()) {
            Instruction ins = jit.next();
            if (ins.getFlowType() != RefType.COMPUTED_JUMP || ins.getFlowOverride() != FlowOverride.NONE) continue;
            if (!ins.getMnemonicString().endsWith("jmp")) continue;
            Reference[] refs = ins.getReferencesFrom();
            Address tgt = null;
            int flows = 0;
            for (Reference r : refs) {
                if (r.getReferenceType().isFlow()) { flows++; tgt = r.getToAddress(); }
            }
            if (flows != 1) continue;
            Function tf = getFunctionAt(tgt);
            Function own = getFunctionContaining(ins.getAddress());
            if (tf == null || (own != null && own.getEntryPoint().equals(tgt))) continue;
            // the target comes from the literal pool, just before (P2.7), not from a table
            boolean lit = false;
            Instruction q = ins.getPrevious();
            for (int k = 0; k < 4 && q != null && !lit; k++, q = q.getPrevious()) {
                for (Reference r : q.getReferencesFrom()) {
                    if (r.getReferenceType().isData() && q.getMnemonicString().startsWith("mov.l")) {
                        try {
                            long v = currentProgram.getMemory().getInt(r.getToAddress()) & 0xFFFFFFFFL;
                            if (v == tgt.getOffset()) lit = true;
                        }
                        catch (Exception e) { /* not readable */ }
                    }
                }
            }
            if (!lit) continue;
            ins.setFlowOverride(FlowOverride.CALL_RETURN);
            tails++;
        }
        println("ApplyIndirectFpscr: " + tails + " appels terminaux jmp @rN lus comme sauts -> CALL_RETURN (phase 16)");
        // phase 16: all old overrides are removed first. A override written for a thunk (or for a
        // CALLIND outside the body) may land in the namespace of another function; removing per
        // function inside the main loop deleted it again when that function came later.
        for (Function f : currentProgram.getFunctionManager().getFunctions(true)) {
            if (!f.isExternal()) removed += removeOverrides(f);
        }
        for (Function f : currentProgram.getFunctionManager().getFunctions(true)) {
            monitor.checkCancelled();
            // phase 16: thunks too (a `mov.l lit,r0 ; jmp @r0` stub that Ghidra calls a thunk is
            // decompiled with the code of its target, CALLIND included: 8C1885FC)
            if (f.isExternal()) continue;
            long a = f.getEntryPoint().getOffset();
            String v = verdict.get(a);
            if (v != null && !v.equals("restores")) { skippedFn++; continue; }
            if (!MODEL.equals(f.getCallingConventionName())) { skippedFn++; continue; }
            boolean any = false;
            Set<Address> cand = new TreeSet<>();
            for (Instruction ins : currentProgram.getListing().getInstructions(f.getBody(), true)) {
                if (!ins.getFlowType().isCall() || !ins.getFlowType().isComputed()) continue;
                // a reference does not settle it: the analysis also follows a vtable just stored
                // (constructors: `(this->obj).vtable[8]`) that the decompiler keeps indirect
                cand.add(ins.getAddress());
            }
            // phase 16: a function without jsr may still reach a CALLIND through an inlined jump
            boolean jumps = false;
            for (Instruction ins : currentProgram.getListing().getInstructions(f.getBody(), true)) {
                if (ins.getFlowType().isJump() && ins.getFlowType().isComputed()) jumps = true;
            }
            if (cand.isEmpty() && !jumps) continue;
            // a jsr @Rn without reference may still be a direct call (target loaded from the literal
            // pool in a way the analysis did not follow): only the CALLIND that the decompiler keeps
            // (target not constant) are indirect
            Set<Address> callind = new HashSet<>();
            DecompileResults res = di.decompileFunction(f, 60, monitor);
            if (res.getHighFunction() == null) { undecompiled++; continue; }
            Iterator<PcodeOpAST> ops = res.getHighFunction().getPcodeOps();
            while (ops.hasNext()) {
                PcodeOpAST op = ops.next();
                if (op.getOpcode() == PcodeOp.CALLIND) callind.add(op.getSeqnum().getTarget());
            }
            for (Address ca : cand) {
                Instruction ins = currentProgram.getListing().getInstructionAt(ca);
                if (!callind.contains(ca)) { direct++; continue; }
                long ia = ins.getAddress().getOffset();
                if (ia >= SDK_LO && ia < SDK_HI && !(ia >= NINJA_LO && ia < NINJA_HI)) { skippedSdk++; continue; }
                try {
                    HighFunctionDBUtil.writeOverride(f, ins.getAddress(), proto);
                    sites++;
                    any = true;
                }
                catch (Exception e) {
                    failed++;
                    printerr("ApplyIndirectFpscr: " + ins.getAddress() + ": " + e.getMessage());
                }
            }
            // phase 16 (docs/75 section 6): CALLIND that are not a `jsr` of the body: an indirect
            // tail call `jmp @rN` (8C06CAC8), or code decompiled inline because the decompiler
            // follows a `jmp @r0` to a known address as a jump (P2.7 tail call read as a jump): its
            // CALLIND lie outside the body of f (TObjEvtCollision_render_shadows 8C1885FC ->
            // 8C188734, TObjAction_receive_player_attack 8C04A728). Same override, keyed by f.
            for (Address ca : new TreeSet<>(callind)) {
                if (cand.contains(ca)) continue;
                long ia = ca.getOffset();
                if (ia >= SDK_LO && ia < SDK_HI && !(ia >= NINJA_LO && ia < NINJA_HI)) { skippedSdk++; continue; }
                try {
                    HighFunctionDBUtil.writeOverride(f, ca, proto);
                    sites++;
                    outside++;
                    any = true;
                }
                catch (Exception e) {
                    failed++;
                    printerr("ApplyIndirectFpscr: " + ca + " (hors corps): " + e.getMessage());
                }
            }
            if (any) funcs++;
        }
        di.dispose();
        println(String.format("ApplyIndirectFpscr: %d appels indirects recoivent %s (prototype non verrouille, "
            + "...) dans %d fonctions; %d jsr resolus par le decompilateur (appels directs, sans surcharge); "
            + "%d fonctions exclues (modele par defaut), %d sites du SDK exclus, %d fonctions non "
            + "decompilees, %d anciennes surcharges retirees, %d echecs; dont %d sites hors des jsr du "
            + "corps (jmp indirect, code atteint par un saut; phase 16)", sites, MODEL, funcs, direct,
            skippedFn, skippedSdk, undecompiled, removed, failed, outside));
    }

    // Overrides written by an earlier run: labels of the function's namespace named prt<addr>
    // under the namespace "override" (HighFunctionDBUtil.OVERRIDE_NAMESPACE_NAME... via its helper).
    int removeOverrides(Function f) throws Exception {
        int n = 0;
        Namespace ov = null;
        for (Symbol s : currentProgram.getSymbolTable().getChildren(f.getSymbol())) {
            if (s.getName().equals("override") && s.getObject() instanceof Namespace) {
                ov = (Namespace) s.getObject();
            }
        }
        if (ov == null) return 0;
        List<Symbol> del = new ArrayList<>();
        SymbolIterator it = currentProgram.getSymbolTable().getSymbols(ov);
        // phase 113 (docs/217): only the call overrides (prt<addr>); the jump-table overrides of
        // ApplyJumpTables.java (namespaces jmp_<addr>) stay
        while (it.hasNext()) {
            Symbol s = it.next();
            if (s.getName().startsWith("prt")) del.add(s);
        }
        for (Symbol s : del) {
            if (s.delete()) n++;
        }
        return n;
    }
}
