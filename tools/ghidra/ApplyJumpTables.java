// Apply symbols/jump-tables.csv (tools/jump_tables.py, phase 113, docs/217).
//
// CSV: jump,table,format,entries,low,bound,targets,provenance,confidence,note
//   targets: case addresses in table order (space-separated, duplicates kept).
//
// The auto-analysis leaves some switch jumps without references ("Could not recover jumptable ...
// Too many branches"): the function body stops at the jmp/braf. For each row:
//   1. the table stays data: undefined bytes of the table become pointers (word) or 16/8-bit words
//      (half/byte); a table that holds instructions is reported and the row skipped;
//   2. every target is disassembled (only undefined bytes are cleared, never defined data);
//   3. a COMPUTED_JUMP reference goes from the jump to each target; a flow override on the jump
//      (CALL_RETURN...) is reset;
//   4. the bodies of the functions that contain the jumps are recomputed
//      (CreateFunctionCmd.fixupFunctionBody), until no new jump enters a body (a switch inside a
//      case of another switch);
//   5. (not in the first call) decompiler: each function that holds a row is decompiled without
//      jump-table override; a jump the decompiler does not recover by itself gets an override
//      (JumpTable.writeOverride, as SwitchOverride.java of Ghidra: the distinct case addresses).
//      Overrides are added one at a time; if the decompiler then fails (12.1.2 dies on some of them),
//      that override is removed again. Measured: with an override on every table the decompiler dies
//      on 6 functions; without any it does not recover word_select_build_text_de 8C20E8B4.
// Functions are never created, deleted or renamed here. Idempotent: references already there are
// kept; the overrides of the rows are removed and decided again at each call of step 5.
// Calls in the same pass (second argument: label):
//   bornes  right after ApplyBounds post: steps 1-4 for the functions of the auto-analysis; a jump
//           not yet in a function (method created later from a vtable or a name) keeps its
//           references and its disassembled targets;
//   noms    after the scripts that create functions (ApplyVtables, ApplySdkMatches, ApplyHierarchy,
//           ApplyMethodNames, ApplyFunctionNames), before ApplyTypes and the FPSCR scripts: steps 1-5;
//   verif   last, before ExportFunctions (types and conventions are final): steps 1-5 again, so
//           that the overrides match what ExportDecomp will decompile.
// Prints "ApplyJumpTables(<label>): ..." with the counts.
//
// Headless (tools/rebuild.sh, step 4):
//   -postScript ApplyBounds.java <repo>/symbols/function-bounds.csv post
//   -postScript ApplyJumpTables.java <repo>/symbols/jump-tables.csv bornes
//   ...
//   -postScript ApplyFunctionNames.java <repo>/symbols/function-names.csv
//   -postScript ApplyJumpTables.java <repo>/symbols/jump-tables.csv noms
//   ...
//   -postScript ApplyJumpTables.java <repo>/symbols/jump-tables.csv verif
//   -postScript ExportFunctions.java <repo>/symbols/functions.csv
//@category PSO

import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.cmd.function.CreateFunctionCmd;
import ghidra.app.decompiler.DecompileOptions;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.data.ByteDataType;
import ghidra.program.model.data.DataType;
import ghidra.program.model.data.PointerDataType;
import ghidra.program.model.data.WordDataType;
import ghidra.program.model.listing.Data;
import ghidra.program.model.listing.FlowOverride;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.pcode.HighFunction;
import ghidra.program.model.pcode.JumpTable;
import ghidra.program.model.symbol.Namespace;
import ghidra.program.model.symbol.RefType;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.SourceType;
import ghidra.program.model.symbol.Symbol;
import ghidra.program.model.symbol.SymbolIterator;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.TreeSet;

public class ApplyJumpTables extends GhidraScript {
    private final Map<String, Integer> stats = new TreeMap<>();
    private boolean first;   // first call (bornes): no decompiler step, no report of each left-out jump

    private void count(String k) {
        count(k, 1);
    }

    private void count(String k, int n) {
        stats.merge(k, n, Integer::sum);
    }

    private static final class Row {
        Address jump, table;
        String format;
        int entries, low, width;
        List<Address> targets = new ArrayList<>();
        boolean ok = true;
    }

    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        String label = args.length > 1 ? args[1] : "bornes";
        first = label.equals("bornes");
        List<String> lines = Files.readAllLines(Path.of(args[0]));
        List<Row> rows = new ArrayList<>();
        for (String line : lines.subList(1, lines.size())) {
            if (line.isBlank()) continue;
            String[] c = line.split(",", 10);
            Row r = new Row();
            r.jump = toAddr(Long.parseLong(c[0], 16));
            r.table = toAddr(Long.parseLong(c[1], 16));
            r.format = c[2];
            r.entries = Integer.parseInt(c[3]);
            r.low = Integer.parseInt(c[4]);
            r.width = r.format.equals("word") ? 4 : r.format.equals("half") ? 2 : 1;
            for (String t : c[6].trim().split(" ")) r.targets.add(toAddr(Long.parseLong(t, 16)));
            rows.add(r);
        }
        // 1-3: table data, targets, references (repeated: a jump may only appear once the
        // targets of another table are disassembled)
        boolean progress = true;
        TreeSet<Address> done = new TreeSet<>();
        while (progress) {
            progress = false;
            for (Row r : rows) {
                if (!r.ok || done.contains(r.jump)) continue;
                Instruction ins = getInstructionAt(r.jump);
                if (ins == null) continue;
                done.add(r.jump);
                progress = true;
                if (!prepare(r, ins)) r.ok = false;
            }
        }
        for (Row r : rows) {
            if (!done.contains(r.jump)) {
                count("sauts non desassembles");
                if (!first) println("ApplyJumpTables: " + r.jump + " n'est pas une instruction");
                r.ok = false;
            }
        }
        // 4: bodies, until every jump of a row sits in a function whose body holds its targets
        TreeSet<Address> fixed = new TreeSet<>();
        for (int round = 0; round < 8; round++) {
            boolean changed = false;
            for (Row r : rows) {
                if (!r.ok) continue;
                Function f = getFunctionContaining(r.jump);
                if (f == null || inside(f, r)) continue;
                if (CreateFunctionCmd.fixupFunctionBody(currentProgram, f, monitor)) {
                    if (fixed.add(f.getEntryPoint())) count("corps recalcules");
                    changed = true;
                } else {
                    count("corps non recalculables");
                    println("ApplyJumpTables: corps de " + f.getName() + " non recalcule");
                    r.ok = false;
                }
            }
            if (!changed) break;
        }
        // rows by function (entry order)
        TreeMap<Address, List<Row>> byFunction = new TreeMap<>();
        for (Row r : rows) {
            if (!r.ok) continue;
            Function f = getFunctionContaining(r.jump);
            if (f == null) {
                count("sauts hors fonction");
                if (!first) println("ApplyJumpTables: " + r.jump + " hors de toute fonction");
                continue;
            }
            if (!inside(f, r)) {
                count("cibles hors du corps");
                println("ApplyJumpTables: cibles de " + r.jump + " hors du corps de " + f.getName());
                continue;
            }
            byFunction.computeIfAbsent(f.getEntryPoint(), k -> new ArrayList<>()).add(r);
        }
        count("sauts dans un corps complet", byFunction.values().stream().mapToInt(List::size).sum());
        // 5: decompiler
        if (!first) {
            DecompileOptions opts = new DecompileOptions();
            opts.setConventionPrint(false);       // as ExportDecomp.java
            // phase 118 (docs/222): per-function delays of symbols/deadcode-delays.csv, as ExportDecomp.java
            DeadcodeDelays.Router di = new DeadcodeDelays.Router(currentProgram, opts);
            try {
                for (var e : byFunction.entrySet()) settle(di, getFunctionAt(e.getKey()), e.getValue());
            } finally {
                di.dispose();
            }
        }
        StringBuilder sb = new StringBuilder();
        for (var e : stats.entrySet()) {
            if (sb.length() > 0) sb.append(", ");
            sb.append(e.getKey()).append(" ").append(e.getValue());
        }
        println("ApplyJumpTables(" + label + "): " + rows.size() + " lignes ; " + sb);
    }

    private boolean inside(Function f, Row r) {
        for (Address t : r.targets) {
            if (!f.getBody().contains(t)) return false;
        }
        return true;
    }

    /** Overrides of f for the rows the decompiler does not recover by itself (step 5). */
    private void settle(DeadcodeDelays.Router router, Function f, List<Row> rows) throws Exception {
        for (Row r : rows) clearOverride(f, r.jump);
        ghidra.app.decompiler.DecompInterface di = router.get(f);
        DecompileResults res = di.decompileFunction(f, 60, monitor);
        HighFunction hf = res.getHighFunction();
        if (hf == null) {
            count("fonctions non decompilees sans override");
            println("ApplyJumpTables: " + f.getName() + " non decompilee sans override ("
                + res.getErrorMessage().replace('\n', ' ') + ")");
            return;
        }
        // phase 117 (docs/221 §4): a table counts as recovered only when its cases hold every distinct
        // target of the row. _quick_mvn 8C12C250 (table loaded by a literal, index in bytes): the
        // decompiler reads a byte-scaled table, truncates it by its sanity check and keeps 1 case.
        Map<Address, Set<Address>> recovered = new HashMap<>();
        for (JumpTable jt : hf.getJumpTables()) {
            recovered.put(jt.getSwitchAddress(), new HashSet<>(Arrays.asList(jt.getCases())));
        }
        List<Row> need = new ArrayList<>();
        for (Row r : rows) {
            Set<Address> got = recovered.get(r.jump);
            if (got != null && got.containsAll(r.targets)) count("tables retrouvees par le decompilateur");
            else {
                if (got != null) count("tables retrouvees incompletes");
                need.add(r);
            }
        }
        // one override at a time, in address order: one the decompiler dies on is removed again
        for (Row r : need) {
            ArrayList<Address> dest = new ArrayList<>(new LinkedHashSet<>(r.targets));
            new JumpTable(r.jump, dest, true, 0).writeOverride(f);
            DecompileResults res2 = di.decompileFunction(f, 60, monitor);
            if (res2.getHighFunction() == null) {
                clearOverride(f, r.jump);
                count("overrides retires (echec du decompilateur)");
                println("ApplyJumpTables: override de " + r.jump + " (" + f.getName() + ") retire ("
                    + res2.getErrorMessage().replace('\n', ' ').trim() + ")");
                continue;
            }
            count("overrides poses");
        }
    }

    /** Remove the jump-table override of `jump` in f (namespace override/jmp_<addr>). */
    private void clearOverride(Function f, Address jump) throws Exception {
        Namespace ov = null;
        for (Symbol s : currentProgram.getSymbolTable().getChildren(f.getSymbol())) {
            if (s.getName().equals("override") && s.getObject() instanceof Namespace) {
                ov = (Namespace) s.getObject();
            }
        }
        if (ov == null) return;
        List<Symbol> del = new ArrayList<>();
        SymbolIterator it = currentProgram.getSymbolTable().getSymbols(ov);
        while (it.hasNext()) {
            Symbol s = it.next();
            if (s.getName().equalsIgnoreCase("jmp_" + jump.toString())) del.add(s);
        }
        for (Symbol s : del) {
            Namespace ns = (Namespace) s.getObject();
            List<Symbol> inner = new ArrayList<>();
            SymbolIterator i2 = currentProgram.getSymbolTable().getSymbols(ns);
            while (i2.hasNext()) inner.add(i2.next());
            for (Symbol t : inner) t.delete();
            s.delete();
        }
    }

    private boolean prepare(Row r, Instruction ins) throws Exception {
        // 1. the table stays data
        DataType dt = r.format.equals("word") ? new PointerDataType()
                : r.format.equals("half") ? new WordDataType() : new ByteDataType();
        Address t0 = r.table.add((long) r.low * r.width);
        for (int i = 0; i < r.entries; i++) {
            Address a = t0.add((long) i * r.width);
            if (getInstructionContaining(a) != null
                    || getInstructionContaining(a.add(r.width - 1)) != null) {
                count("tables recouvertes par du code");
                println("ApplyJumpTables: table de " + r.jump + " recouverte par du code en " + a);
                return false;
            }
        }
        for (int i = 0; i < r.entries; i++) {
            Address a = t0.add((long) i * r.width);
            Data d = getDataContaining(a);
            boolean free = d == null || !d.isDefined();
            Data d2 = getDataContaining(a.add(r.width - 1));
            free = free && (d2 == null || !d2.isDefined());
            if (free) {
                createData(a, dt);
                count("mots de table definis");
            }
        }
        // 2. targets
        for (Address t : new LinkedHashSet<>(r.targets)) {
            if (getInstructionAt(t) != null) continue;
            if (getInstructionContaining(t) != null) {
                count("cibles au milieu d'une instruction");
                println("ApplyJumpTables: cible " + t + " de " + r.jump + " au milieu d'une instruction");
                return false;
            }
            Data d = getDataContaining(t);
            if (d != null && d.isDefined()) {
                count("cibles dans des donnees definies");
                println("ApplyJumpTables: cible " + t + " de " + r.jump + " dans " + d.getDataType().getName());
                return false;
            }
            new DisassembleCommand(t, null, true).applyTo(currentProgram, monitor);
            if (getInstructionAt(t) == null) {
                count("cibles non desassemblables");
                println("ApplyJumpTables: cible " + t + " de " + r.jump + " non desassemblable");
                return false;
            }
            count("cibles desassemblees");
        }
        // 3. references from the jump
        if (ins.getFlowOverride() != FlowOverride.NONE) {
            ins.setFlowOverride(FlowOverride.NONE);
            count("renvois de flot annules");
        }
        TreeSet<Address> have = new TreeSet<>();
        for (Reference ref : ins.getReferencesFrom()) {
            if (ref.getReferenceType().isJump()) have.add(ref.getToAddress());
        }
        for (Address t : new LinkedHashSet<>(r.targets)) {
            if (have.contains(t)) continue;
            ins.addOperandReference(0, t, RefType.COMPUTED_JUMP, SourceType.USER_DEFINED);
            count("references ajoutees");
        }
        return true;
    }
}
