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
// model, ApplyFpscrConvention.java), and call sites in the SDK range (8C34D000..8C420000: the only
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
            undecompiled = 0;
        DecompInterface di = new DecompInterface();
        di.setOptions(new DecompileOptions());
        di.openProgram(currentProgram);
        for (Function f : currentProgram.getFunctionManager().getFunctions(true)) {
            monitor.checkCancelled();
            if (f.isThunk() || f.isExternal()) continue;
            removed += removeOverrides(f);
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
            if (cand.isEmpty()) continue;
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
                if (ia >= SDK_LO && ia < SDK_HI) { skippedSdk++; continue; }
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
            if (any) funcs++;
        }
        di.dispose();
        println(String.format("ApplyIndirectFpscr: %d appels indirects recoivent %s (prototype non verrouille, "
            + "...) dans %d fonctions; %d jsr resolus par le decompilateur (appels directs, sans surcharge); "
            + "%d fonctions exclues (modele par defaut), %d sites du SDK exclus, %d fonctions non "
            + "decompilees, %d anciennes surcharges retirees, %d echecs", sites, MODEL, funcs, direct,
            skippedFn, skippedSdk, undecompiled, removed, failed));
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
        while (it.hasNext()) del.add(it.next());
        for (Symbol s : del) {
            if (s.delete()) n++;
        }
        return n;
    }
}
