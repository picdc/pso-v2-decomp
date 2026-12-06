// Per-function dead-code delays of the decompiler (phase 118, specs/117-decomp-warnings-3 US1,
// docs/222). Not a script: a helper of the scripts that decompile.
//
// SetDeadcodeDelay.java sets the global delays of the compiler spec (ram 3 since phase 117). With
// `functions <csv>` it also records symbols/deadcode-delays.csv (address,space,delay,...: one row per
// function, checked by tools/deadcode_delays.py) in the system property pso.deadcode.functions, for
// the whole Ghidra process. A decompiler process receives the delays once, when DecompInterface opens
// the program: a Router opens the usual interface, then one more interface per distinct set of
// per-function delays, each opened with those delays added to the compiler spec (restored right
// after). get(f) gives the interface of f. Without the property, a Router is the usual interface.
//
// Users: ExportDecomp.java, ApplyIndirectFpscr.java, ApplyJumpTables.java, DecompileAt.java.

import generic.stl.Pair;
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileOptions;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSpace;
import ghidra.program.model.lang.BasicCompilerSpec;
import ghidra.program.model.lang.CompilerSpec;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Program;

import java.lang.reflect.Field;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

public final class DeadcodeDelays {
    public static final String PROPERTY = "pso.deadcode.functions";

    private DeadcodeDelays() {}

    /** The list `deadCodeDelay` of the compiler spec (reflection: no public setter). */
    static Field field() throws Exception {
        Field f = BasicCompilerSpec.class.getDeclaredField("deadCodeDelay");
        f.setAccessible(true);
        return f;
    }

    /** Copy of the current delays of cs with the delays of `add` (space name -> delay) put over them. */
    @SuppressWarnings("unchecked")
    static List<Pair<AddressSpace, Integer>> with(Program p, CompilerSpec cs, Map<String, Integer> add)
            throws Exception {
        List<Pair<AddressSpace, Integer>> old = (List<Pair<AddressSpace, Integer>>) field().get(cs);
        List<Pair<AddressSpace, Integer>> list = new ArrayList<>();
        if (old != null) list.addAll(old);
        for (Map.Entry<String, Integer> e : add.entrySet()) {
            AddressSpace sp = p.getAddressFactory().getAddressSpace(e.getKey());
            if (sp == null) throw new IllegalArgumentException("no address space " + e.getKey());
            list.removeIf(x -> x.first.equals(sp));
            list.add(new Pair<>(sp, e.getValue()));
        }
        return list;
    }

    /** The usual decompiler interface plus one per set of per-function delays. */
    public static final class Router {
        private final DecompInterface base;
        private final Map<Address, DecompInterface> byEntry = new HashMap<>();
        private final Map<String, DecompInterface> byKey = new LinkedHashMap<>();
        private final Map<String, Integer> counts = new TreeMap<>();
        private int absent = 0;

        public Router(Program p, DecompileOptions opts) throws Exception {
            base = new DecompInterface();
            base.setOptions(opts);
            base.openProgram(p);
            String csv = System.getProperty(PROPERTY);
            if (csv == null || csv.isEmpty()) return;
            // address -> (space -> delay), in file order
            Map<Address, Map<String, Integer>> rows = new LinkedHashMap<>();
            List<String> lines = Files.readAllLines(Path.of(csv));
            for (String l : lines.subList(1, lines.size())) {
                if (l.isBlank()) continue;
                String[] c = l.split(",", -1);
                Address a = p.getAddressFactory().getDefaultAddressSpace().getAddress(Long.parseLong(c[0], 16));
                if (p.getFunctionManager().getFunctionAt(a) == null) {
                    absent++;
                    continue;
                }
                rows.computeIfAbsent(a, k -> new TreeMap<>()).put(c[1], Integer.parseInt(c[2]));
            }
            CompilerSpec cs = p.getCompilerSpec();
            Field f = field();
            Object old = f.get(cs);
            try {
                for (Map.Entry<Address, Map<String, Integer>> e : rows.entrySet()) {
                    String key = e.getValue().toString();
                    DecompInterface di = byKey.get(key);
                    if (di == null) {
                        f.set(cs, with(p, cs, e.getValue()));
                        di = new DecompInterface();
                        di.setOptions(opts);
                        di.openProgram(p);
                        f.set(cs, old);
                        byKey.put(key, di);
                    }
                    byEntry.put(e.getKey(), di);
                    counts.merge(key, 1, Integer::sum);
                }
            } finally {
                f.set(cs, old);
            }
        }

        /** The interface that decompiles f. */
        public DecompInterface get(Function f) {
            DecompInterface di = byEntry.get(f.getEntryPoint());
            return di != null ? di : base;
        }

        public void dispose() {
            base.dispose();
            byKey.values().forEach(DecompInterface::dispose);
        }

        /** For the log: functions per set of delays, rows without a function. */
        public String summary() {
            if (counts.isEmpty() && absent == 0) return "per-function delays: none";
            StringBuilder sb = new StringBuilder("per-function delays: ");
            int n = 0;
            for (Map.Entry<String, Integer> e : counts.entrySet()) {
                sb.append(n++ == 0 ? "" : ", ").append(e.getValue()).append(' ').append(e.getKey());
            }
            if (absent > 0) sb.append(n == 0 ? "" : ", ").append(absent).append(" without a function");
            return sb.toString();
        }
    }
}
