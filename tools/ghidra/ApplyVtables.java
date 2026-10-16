// Label vtables and name virtual methods from symbols/vtables.csv
// (produced by tools/find_vtables.py + tools/find_classes.py).
//
// For each vtable V (two zero header words, then method pointers):
//   * label V as vtable_<Class> (or vtable_<ADDR> when the class is unknown);
//   * every method gets a plate comment listing all (class, slot) pairs that
//     point to it;
//   * a function still carrying a default/analysis name is renamed
//     <Owner>_vNN, where Owner is the vtable with the FEWEST slots among those
//     containing it (a base class has a shorter vtable than its children, so
//     a method inherited unchanged is attributed to the most basic class).
//     Slots 0..3 of TObject-derived classes use the names from pso-gc
//     (TObject.h): dtor, run_task, render, render_shadows.
//   * names that came from newserv notes or our own RE (USER_DEFINED) are
//     never overwritten.
//
// Headless: -postScript ApplyVtables.java <repo>/symbols/vtables.csv
//@category PSO

import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.SourceType;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;

public class ApplyVtables extends GhidraScript {
    static final String[] TOBJECT_SLOTS = {"dtor", "run_task", "render", "render_shadows"};

    record Slot(String owner, long vtable, int n, int index, boolean tobject) {}

    @Override
    protected void run() throws Exception {
        List<String> lines = Files.readAllLines(Path.of(getScriptArgs()[0]));
        Map<Long, List<Slot>> byFunc = new HashMap<>();
        int vtables = 0;
        for (String line : lines.subList(1, lines.size())) {
            String[] c = line.split(",", -1);
            long vt = Long.parseLong(c[0], 16);
            int n = Integer.parseInt(c[1]);
            String cls = c[2].isEmpty() ? null : c[2].split(" ")[0];
            String owner = cls != null ? cls : String.format("vt%08X", vt);
            Address va = toAddr(vt);
            createLabel(va, "vtable_" + owner, true, SourceType.ANALYSIS);
            vtables++;
            for (int i = 0; i < n; i++) {
                long target = getInt(va.add(8 + 4L * i)) & 0xFFFFFFFFL;
                byFunc.computeIfAbsent(target, k -> new ArrayList<>())
                      .add(new Slot(owner, vt, n, i, cls != null));
            }
        }
        int created = 0, renamed = 0;
        for (var e : byFunc.entrySet()) {
            Address fa = toAddr(e.getKey());
            Function f = getFunctionAt(fa);
            if (f == null) {
                if (getInstructionAt(fa) == null) {
                    new DisassembleCommand(fa, null, true).applyTo(currentProgram, monitor);
                }
                f = createFunction(fa, null);
                if (f == null) continue;
                created++;
            }
            List<Slot> slots = e.getValue();
            slots.sort(Comparator.comparingInt((Slot s) -> s.n).thenComparingLong(s -> s.vtable));
            StringBuilder plate = new StringBuilder("Virtual method of:\n");
            for (Slot s : slots) {
                plate.append(String.format("  %s slot %d (vtable %08X, %d slots)\n", s.owner, s.index, s.vtable, s.n));
            }
            setPlateComment(fa, plate.toString());
            SourceType src = f.getSymbol().getSource();
            if (src == SourceType.USER_DEFINED || src == SourceType.IMPORTED) continue;
            Slot o = slots.get(0);
            String suffix = (o.tobject && o.index < TOBJECT_SLOTS.length)
                    ? TOBJECT_SLOTS[o.index] : String.format("v%02d", o.index);
            try {
                f.setName(o.owner + "_" + suffix, SourceType.ANALYSIS);
                renamed++;
            } catch (Exception ex) {
                f.setName(o.owner + "_" + suffix + "_" + fa.toString(), SourceType.ANALYSIS);
                renamed++;
            }
        }
        println(String.format("ApplyVtables: %d vtables, %d methods, %d functions created, %d renamed",
                vtables, byFunc.size(), created, renamed));
    }
}
