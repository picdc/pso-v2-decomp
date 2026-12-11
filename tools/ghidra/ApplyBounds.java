// Apply symbols/function-bounds.csv (tools/function_bounds.py, phase 4 chantier 4).
//
// CSV: address,action,provenance,confidence,note   (contract: specs/003-*/contracts/files.md)
//   create  force a function start the auto-analysis misses (static initialisers, callbacks
//           only referenced from literal pools, prologues after rts, vtable targets);
//   split   same, for an address that the auto-analysis would otherwise swallow in the body
//           of the previous function;
//   delete  remove a false start (loop condition reached by the `bra` that opens the previous
//           function, read by Ghidra as a tail call) and give its code back to that function.
//   trim    (phase 135, docs/239-sdksrc-1-lot4.md, post pass only, after every create/split) cut the
//           body of the function at the address at the next function start; each address range cut
//           off goes to the function whose entry is the last one before it (hand-written assembly
//           whose branch chain reaches the tails of the next labels: njTexMemCopy 8C38F3A0,
//           _slow_strcmp1 8C12C400).
//
// Two passes, same CSV:
//   pre  (default) PRE-script, right after SetupMemory.java and before ImportLabels: every
//        create/split address is disassembled and becomes a function before the
//        auto-analysis, so the analysis stops the neighbouring bodies there. Nothing exists
//        yet, so nothing can collide.
//   post first POST-script of the -noanalysis pass (step 4 of tools/rebuild.sh): deletes the
//        false starts (the CALL_RETURN flow override that the analysis put on the `bra` is
//        reset, the thunk that jumped to them becomes a normal function again and its body is
//        recomputed), and re-checks create/split (a split swallowed anyway is redone by
//        removing the container, creating the start and re-creating the container).
//        Not as a post-script of the import: the headless analyzer re-runs the auto-analysis
//        after each script of an -import, and the tail-call detection re-creates the false
//        starts (measured: 8 deleted, 8 back in the export).
// Only DEFAULT (FUN_...) functions are ever deleted; names are never changed.
// Prints "ApplyBounds(<pass>): ..." with the counts.
//
// Headless (tools/rebuild.sh, step 3):
//   -preScript SetupMemory.java <repo>/symbols/memory-map.csv
//   -preScript ApplyBounds.java <repo>/symbols/function-bounds.csv
//   -preScript ImportLabels.java ...
// then, in the -process ... -noanalysis pass, before ApplyVtables:
//   -postScript ApplyBounds.java <repo>/symbols/function-bounds.csv post
//@category PSO

import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.symbol.FlowType;
import ghidra.program.model.listing.Data;
import ghidra.program.model.listing.FlowOverride;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.SourceType;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayDeque;
import java.util.Deque;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

public class ApplyBounds extends GhidraScript {
    private final Map<String, Integer> stats = new TreeMap<>();

    private void count(String k) {
        stats.merge(k, 1, Integer::sum);
    }

    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        List<String> lines = Files.readAllLines(Path.of(args[0]));
        boolean post = args.length > 1 && args[1].equals("post");
        List<Address> trims = new java.util.ArrayList<>();
        for (String line : lines.subList(1, lines.size())) {
            if (line.isBlank()) continue;
            String[] c = line.split(",", 5);
            Address a = toAddr(Long.parseLong(c[0], 16));
            String action = c[1];
            if (action.equals("delete")) {
                if (post) delete(a);
                continue;
            }
            if (action.equals("trim")) {
                if (post) trims.add(a);
                continue;
            }
            if (!action.equals("create") && !action.equals("split")) {
                count("action inconnue");
                continue;
            }
            ensure(a, post);
        }
        for (Address a : trims) trim(a);
        StringBuilder sb = new StringBuilder();
        for (var e : stats.entrySet()) {
            if (sb.length() > 0) sb.append(", ");
            sb.append(e.getKey()).append(" ").append(e.getValue());
        }
        println(String.format("ApplyBounds(%s): %s", post ? "post" : "pre", sb));
    }

    private boolean disassembleAt(Address a) throws Exception {
        if (getInstructionAt(a) != null) return true;
        Data d = getDataContaining(a);
        if (d != null && d.isDefined()) {
            if (!d.getDataType().getName().startsWith("undefined")
                    && !d.getDataType().getName().equals("pointer")
                    && !d.getDataType().getName().startsWith("addr")) {
                return false;
            }
            clearListing(d.getMinAddress(), d.getMaxAddress());
        }
        new DisassembleCommand(a, null, true).applyTo(currentProgram, monitor);
        return getInstructionAt(a) != null;
    }

    private void ensure(Address a, boolean post) throws Exception {
        if (getFunctionAt(a) != null) {
            count(post ? "deja presentes" : "deja presentes avant l'analyse");
            return;
        }
        Function outer = getFunctionContaining(a);
        if (!disassembleAt(a)) {
            count("desassemblage impossible");
            println("ApplyBounds: desassemblage impossible en " + a);
            return;
        }
        if (outer == null) {
            Function f = createFunction(a, null);
            if (f != null) {
                count(post ? "creees apres l'analyse" : "creees");
                return;
            }
            count("creation impossible");
            println("ApplyBounds: creation impossible en " + a);
            return;
        }
        // post pass: the analysis swallowed the start in `outer` -> split
        Address entry = outer.getEntryPoint();
        String name = outer.getName();
        SourceType src = outer.getSymbol().getSource();
        removeFunction(outer);
        Function f = createFunction(a, null);
        Function g = createFunction(entry, null);
        if (g != null && src != SourceType.DEFAULT) g.setName(name, src);
        if (f != null && g != null) {
            count(post ? "coupees apres l'analyse" : "coupees (corps d'une creation precedente)");
        } else {
            count("coupe impossible");
            println("ApplyBounds: coupe impossible en " + a + " (dans " + name + ")");
        }
    }

    /** Instructions reachable from entry through fall-through and jumps (calls not followed,
     *  delay slots included), stopping at other function entries. */
    private AddressSet flowBody(Address entry) {
        AddressSet body = new AddressSet();
        Deque<Address> work = new ArrayDeque<>();
        work.push(entry);
        while (!work.isEmpty()) {
            Address x = work.pop();
            if (body.contains(x)) continue;
            if (!x.equals(entry) && getFunctionAt(x) != null) continue;
            Instruction ins = getInstructionAt(x);
            if (ins == null) continue;
            body.add(ins.getMinAddress(), ins.getMaxAddress());
            Instruction n = ins;
            for (int i = 0; i < ins.getDelaySlotDepth(); i++) {
                n = n.getNext();
                if (n != null) body.add(n.getMinAddress(), n.getMaxAddress());
            }
            FlowType ft = ins.getFlowType();
            if (!ft.isCall()) {
                for (Address t : ins.getFlows()) work.push(t);
            }
            Address fall = ins.getFallThrough();
            if (fall != null) work.push(fall);
        }
        return body;
    }

    /** Body of the function at a cut at the next function start; every range cut off goes to the
     *  function whose entry is the last one before it (symbol range; refused if that is f). */
    private void trim(Address a) throws Exception {
        Function f = getFunctionAt(a);
        Function next = f == null ? null : getFunctionAfter(f);
        if (f == null || next == null) {
            count("corps a borner absents");
            println("ApplyBounds: corps a borner absent en " + a);
            return;
        }
        AddressSet body = new AddressSet(f.getBody());
        AddressSet keep = body.intersectRange(a, next.getEntryPoint().previous());
        AddressSet cut = body.subtract(keep);
        if (cut.isEmpty()) {
            count("corps deja bornes");
            return;
        }
        java.util.List<Function> owners = new java.util.ArrayList<>();
        java.util.List<ghidra.program.model.address.AddressRange> ranges = new java.util.ArrayList<>();
        for (ghidra.program.model.address.AddressRange r : cut) {
            // the function whose entry is the last one before the range, after a (symbol range)
            Function g = null;
            for (Function h : currentProgram.getFunctionManager().getFunctions(r.getMinAddress(), false)) {
                if (!h.equals(f)) g = h;
                break;
            }
            if (g == null || g.getEntryPoint().compareTo(a) <= 0) {
                count("bornage impossible");
                println("ApplyBounds: " + r + " de " + f.getName() + " sans fonction avant elle");
                return;
            }
            owners.add(g);
            ranges.add(r);
        }
        f.setBody(keep);
        for (int i = 0; i < ranges.size(); i++) {
            AddressSet b = new AddressSet(owners.get(i).getBody());
            b.add(ranges.get(i));
            owners.get(i).setBody(b);
        }
        count("corps bornes");
        println("ApplyBounds: corps de " + f.getName() + " borne a " + keep.getNumAddresses() + " octets ("
                + ranges.size() + " plages rendues)");
    }

    private void delete(Address a) throws Exception {
        Function f = getFunctionAt(a);
        if (f == null) {
            count("faux debuts deja absents");
            return;
        }
        if (f.getSymbol().getSource() != SourceType.DEFAULT) {
            count("faux debuts nommes conserves");
            println("ApplyBounds: " + a + " porte un nom (" + f.getName() + "), conserve");
            return;
        }
        // the function whose entry `bra` jumps here: the one just before. The auto-analysis
        // (shared-return / tail-call detection) turned that `bra` into a CALL_RETURN flow
        // override: reset it, or the decompiler keeps calling the loop as a function.
        Function prev = getFunctionBefore(a);
        for (Reference ref : getReferencesTo(a)) {
            Instruction ins = getInstructionAt(ref.getFromAddress());
            if (ins != null && ins.getFlowOverride() != FlowOverride.NONE) {
                ins.setFlowOverride(FlowOverride.NONE);
                count("renvois de flot annules");
            }
        }
        if (prev != null && prev.isThunk()) prev.setThunkedFunction(null);
        removeFunction(f);
        // CreateFunctionCmd.fixupFunctionBody would read the entry `bra` as a thunk again and
        // re-create the false start: the body is rebuilt here by plain flow following.
        if (prev != null) prev.setBody(flowBody(prev.getEntryPoint()));
        if (getFunctionAt(a) != null) {
            count("faux debuts recrees par Ghidra");
            println("ApplyBounds: " + a + " recree apres suppression");
            return;
        }
        count("faux debuts supprimes");
    }
}
