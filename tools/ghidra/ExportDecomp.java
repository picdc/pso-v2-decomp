// Decompile every function and write one C file per 64 KiB block of the
// address space: <outdir>/8C01xxxx.c, 8C02xxxx.c, ...
// Each function is preceded by a header with its address, size and the name
// source. Failures are written as comments, never skipped silently.
//
// Phase 116 (specs/115-decomp-warnings-1 US4, docs/220 §5): the warning
// "Removing unreachable block (ram,X)" is removed from the C when it only says that the
// decompiler dropped the other mode of one SH-4 float instruction. The SLEIGH pcode of fmov
// (FPSCR.SZ), of the float arithmetic and conversions (FPSCR.PR) holds an internal CBRANCH on
// the mode bit; with the mode known (ApplyFpscrConvention.java), the branch of the other mode is
// an unreachable pcode block at the address of the instruction. A line is removed only if,
// checked for its instruction X:
//   - X is an instruction whose pcode has a CBRANCH to a constant (internal) target and reads
//     FPSCR_SZ or FPSCR_PR;
//   - X is inside the body of the function;
//   - the machine block (SimpleBlockModel) of X survives in the decompiled function (it intersects
//     a basic block or the address of a pcode op of the high function), or X is not the start of
//     its machine block and that start has no warning of its own (a block of copies only, folded
//     into its successors, leaves no op at its address).
// Every other warning is kept (another instruction, conditional branches; a float instruction
// outside the body or in a really dead region). The log line gives the counts.
//
// Phase 117 (specs/116-decomp-warnings-2 US2, docs/221 §3): the same rule for the other SH-4
// instructions whose SLEIGH pcode branches internally: shld/shad (CBRANCH on the sign of the shift
// count: left or right shift) and div1 (CBRANCH on Q and M). When the decompiler knows the sign of
// the count (constant, or a negated non-negative value) or the Q/M bits (div0u before a div1 chain),
// the other path is an unreachable pcode block at the address of the live instruction. Same checks
// (instruction with a constant-target CBRANCH, in the body, machine block alive); a branch whose
// delay slot holds such an instruction carries its pcode too. Counted apart in the log line.
//
// Phase 118 (specs/117-decomp-warnings-3 US1, docs/222): the functions of symbols/deadcode-delays.csv
// (recorded by SetDeadcodeDelay.java ... functions <csv>) are decompiled by a second decompiler
// process whose compiler spec carries their delays (DeadcodeDelays.Router); the log line gives the
// counts.
//
// Headless: -postScript ExportDecomp.java <outdir>
//@category PSO

import ghidra.app.decompiler.DecompileOptions;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.block.CodeBlock;
import ghidra.program.model.block.SimpleBlockModel;
import ghidra.program.model.lang.Register;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.pcode.HighFunction;
import ghidra.program.model.pcode.PcodeBlockBasic;
import ghidra.program.model.pcode.PcodeOp;
import ghidra.program.model.pcode.PcodeOpAST;
import ghidra.program.model.pcode.Varnode;

import java.io.PrintWriter;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class ExportDecomp extends GhidraScript {
    private static final Pattern UNREACHABLE = Pattern.compile(
        "^\\s*/\\* WARNING: Removing unreachable block \\(ram,0x([0-9a-f]+)\\) \\*/\\s*$");

    private SimpleBlockModel blocks;
    private int removed = 0;
    private final Map<String, Integer> removedOther = new TreeMap<>();
    private final Map<String, Integer> kept = new TreeMap<>();

    @Override
    protected void run() throws Exception {
        Path out = Path.of(getScriptArgs()[0]);
        Files.createDirectories(out);
        blocks = new SimpleBlockModel(currentProgram);
        DecompileOptions opts = new DecompileOptions();
        // Phase 14 (docs/62): every function carries the __mw_fpscr model (ApplyFpscrConvention.java),
        // which would otherwise be printed in each prototype ("void __mw_fpscr f(...)").
        opts.setConventionPrint(false);
        DeadcodeDelays.Router di = new DeadcodeDelays.Router(currentProgram, opts);
        Map<String, PrintWriter> files = new HashMap<>();
        int ok = 0, failed = 0;
        try {
            for (Function f : currentProgram.getFunctionManager().getFunctions(true)) {
                if (monitor.isCancelled()) break;
                String addr = f.getEntryPoint().toString().toUpperCase();
                String block = addr.substring(0, 4) + "xxxx";
                PrintWriter w = files.computeIfAbsent(block, b -> {
                    try {
                        PrintWriter p = new PrintWriter(out.resolve(b + ".c").toFile());
                        p.println("// PSO Ver.2 DC USA (2OEF) - Ghidra decompilation of " + b);
                        p.println("// Generated by tools/ghidra/ExportDecomp.java - do not edit by hand.\n");
                        return p;
                    } catch (Exception e) { throw new RuntimeException(e); }
                });
                w.printf("// %s  size %d  name-source %s%n", addr, f.getBody().getNumAddresses(),
                        f.getSymbol().getSource());
                DecompileResults r = di.get(f).decompileFunction(f, 60, monitor);
                if (r.decompileCompleted()) {
                    w.println(filterFpscrBlocks(f, r));
                    ok++;
                } else {
                    w.println("// DECOMPILATION FAILED: " + r.getErrorMessage().replace('\n', ' ') + "\n");
                    failed++;
                }
            }
        } finally {
            files.values().forEach(PrintWriter::close);
            di.dispose();
        }
        int keptAll = 0;
        StringBuilder kb = new StringBuilder();
        for (Map.Entry<String, Integer> e : kept.entrySet()) {
            keptAll += e.getValue();
            kb.append(kb.length() == 0 ? "" : ", ").append(e.getKey()).append(' ').append(e.getValue());
        }
        int otherAll = 0;
        StringBuilder ob = new StringBuilder();
        for (Map.Entry<String, Integer> e : removedOther.entrySet()) {
            otherAll += e.getValue();
            ob.append(ob.length() == 0 ? "" : ", ").append(e.getKey()).append(' ').append(e.getValue());
        }
        println(String.format("ExportDecomp: %d decompiled, %d failed, %d files; "
            + "unreachable-block warnings: %d removed (other FPSCR mode of one instruction), "
            + "%d removed (other path of an internal branch: %s), %d kept (%s); %s",
            ok, failed, files.size(), removed, otherAll, ob.length() == 0 ? "none" : ob, keptAll,
            kb.length() == 0 ? "none" : kb, di.summary()));
    }

    /** The C of r without the warnings of US4 (see the header). */
    private String filterFpscrBlocks(Function f, DecompileResults r) {
        String c = r.getDecompiledFunction().getC();
        if (!c.contains("Removing unreachable block")) return c;
        String[] lines = c.split("\n", -1);
        Set<Address> warned = new HashSet<>();
        for (String line : lines) {
            Matcher m = UNREACHABLE.matcher(line);
            if (m.matches()) warned.add(toAddr(Long.parseLong(m.group(1), 16)));
        }
        AddressSet live = new AddressSet();
        HighFunction h = r.getHighFunction();
        if (h != null) {
            for (PcodeBlockBasic b : h.getBasicBlocks()) {
                if (b.getStart() != null && b.getStop() != null && b.getStart().isMemoryAddress()) {
                    live.add(b.getStart(), b.getStop());
                }
            }
            Iterator<PcodeOpAST> it = h.getPcodeOps();
            while (it.hasNext()) {
                Address t = it.next().getSeqnum().getTarget();
                if (t != null && t.isMemoryAddress()) live.add(t, t);
            }
        }
        StringBuilder sb = new StringBuilder();
        for (String line : lines) {
            Matcher m = UNREACHABLE.matcher(line);
            if (m.matches()) {
                Address x = toAddr(Long.parseLong(m.group(1), 16));
                String why = reason(f, x, live, warned);
                if (why == null) {
                    removed++;
                    continue;
                }
                if (why.startsWith("=")) {
                    removedOther.merge(why.substring(1), 1, Integer::sum);
                    continue;
                }
                kept.merge(why, 1, Integer::sum);
            }
            sb.append(line).append('\n');
        }
        sb.setLength(sb.length() - 1);
        return sb.toString();
    }

    /** null if the warning at x is the other FPSCR mode of a live float instruction, else why kept. */
    private String reason(Function f, Address x, AddressSet live, Set<Address> warned) {
        Instruction ins = currentProgram.getListing().getInstructionAt(x);
        if (ins == null) return "no instruction";
        boolean fp = fpscrBranch(ins);
        // phase 117: shld/shad/div1, alone or in the delay slot of a branch
        String other = fp ? null : internalBranch(ins);
        if (!fp && other == null) return "other instruction";
        String kind = fp ? "float" : other;
        if (!f.getBody().contains(x)) return kind + " outside the body";
        try {
            CodeBlock b = blocks.getFirstCodeBlockContaining(x, monitor);
            boolean alive = b != null && (live.intersects(b)
                || !b.getFirstStartAddress().equals(x) && !warned.contains(b.getFirstStartAddress()));
            if (alive) return fp ? null : "=" + other;
        }
        catch (Exception e) {
            return kind + ", no block";
        }
        return kind + " in a dead region";
    }

    /** Phase 117: the shift or division step (shld, shad, div1) whose pcode branches internally, or
     *  null. For a branch, the instruction of its delay slot (its pcode is part of the branch). */
    private String internalBranch(Instruction ins) {
        boolean branch = false;
        for (PcodeOp op : ins.getPcode()) {
            if (op.getOpcode() == PcodeOp.CBRANCH && op.getInput(0).isConstant()) branch = true;
        }
        if (!branch) return null;
        Instruction i = ins;
        if (ins.getDelaySlotDepth() > 0) i = ins.getNext();
        if (i == null) return null;
        String m = i.getMnemonicString().toLowerCase();
        if (m.startsWith("_")) m = m.substring(1);
        return m.equals("shld") || m.equals("shad") || m.equals("div1") ? m : null;
    }

    /** The pcode of ins branches internally on FPSCR_SZ or FPSCR_PR. */
    private boolean fpscrBranch(Instruction ins) {
        boolean branch = false, mode = false;
        for (PcodeOp op : ins.getPcode()) {
            if (op.getOpcode() == PcodeOp.CBRANCH && op.getInput(0).isConstant()) branch = true;
            for (Varnode v : op.getInputs()) {
                if (!v.isRegister()) continue;
                Register rg = currentProgram.getRegister(v.getAddress(), v.getSize());
                if (rg != null && (rg.getName().equals("FPSCR_SZ") || rg.getName().equals("FPSCR_PR"))) mode = true;
            }
        }
        return branch && mode;
    }
}
