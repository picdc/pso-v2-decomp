// Decompile the functions containing (or starting at) the given addresses and
// print C + callers. Creates a function when none exists at an address.
// Args: one or more hex addresses, optionally "xrefs" to also list references.
//
// Headless usage:
//   analyzeHeadless <projdir> <proj> -process pso-ram.bin -noanalysis -readOnly \
//     -scriptPath scripts/ghidra -postScript DecompileAt.java 8C0241D0 8C110984
//@category PSO

import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.decompiler.DecompileOptions;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.Reference;

public class DecompileAt extends GhidraScript {
    @Override
    protected void run() throws Exception {
        // Same options as ExportDecomp.java: without them read-only constants are not folded.
        DecompileOptions opts = new DecompileOptions();
        // Phase 14 (docs/62): every function carries the __mw_fpscr model (ApplyFpscrConvention.java),
        // which would otherwise be printed in each prototype ("void __mw_fpscr f(...)").
        opts.setConventionPrint(false);
        // Phase 118 (docs/222): as ExportDecomp.java, after SetDeadcodeDelay.java ... functions <csv>
        DeadcodeDelays.Router di = new DeadcodeDelays.Router(currentProgram, opts);
        boolean xrefs = false;
        for (String arg : getScriptArgs()) {
            if (arg.equals("xrefs")) { xrefs = true; continue; }
            Address a = toAddr(Long.parseLong(arg.replace("0x", ""), 16));
            Function f = getFunctionContaining(a);
            if (f == null) {
                if (getInstructionAt(a) == null) {
                    new DisassembleCommand(a, null, true).applyTo(currentProgram, monitor);
                }
                f = createFunction(a, null);
            }
            println("\n==================== " + arg + " ====================");
            if (f == null) { println("no function"); continue; }
            println("// " + f.getName() + " @ " + f.getEntryPoint() + " size " + f.getBody().getNumAddresses());
            if (xrefs) {
                for (Reference r : getReferencesTo(f.getEntryPoint())) {
                    Function c = getFunctionContaining(r.getFromAddress());
                    println("// xref from " + r.getFromAddress() + " (" + r.getReferenceType() + ") in "
                            + (c == null ? "?" : c.getName()));
                }
            }
            DecompileResults res = di.get(f).decompileFunction(f, 120, monitor);
            println(res.decompileCompleted() ? res.getDecompiledFunction().getC() : "decompile failed: " + res.getErrorMessage());
        }
        di.dispose();
    }
}
