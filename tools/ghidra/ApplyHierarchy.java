// Apply the class hierarchy of symbols/class-hierarchy.csv (tools/class_hierarchy.py,
// docs/05-class-hierarchy.md) to the program. Runs after ApplyVtables.java.
//
//   * every vtable gets the primary label vtable_<Class> (vtable_vt<ADDR> when the
//     class is unknown); stale vtable_* labels left by ApplyVtables (phase-1 names
//     proved wrong) are removed. A plate comment gives the inheritance chain.
//   * every virtual method is attributed to the HIGHEST class of the hierarchy
//     that defines it (walk up the parents while the parent has the same pointer
//     in the same slot); a structural name (FUN_..., vtXXXXXXXX_vNN, <Class>_vNN,
//     <Class>_dtor...) is replaced by <Owner>_vNN, or _dtor/_run_task/_render/
//     _render_shadows for slots 0-3 of TObject-derived classes;
//   * constructors and destructors listed in the CSV become <Class>_ctor[N] /
//     <Class>_dtor (vt<ADDR>_ctor for unnamed classes);
//   * rules of specs/001-naming-typing-coverage/contracts/symbol-files.md: never
//     rename a USER_DEFINED or IMPORTED symbol; replace an ANALYSIS name only
//     with confidence probable or better and keep the old name in the plate
//     comment; speculative entries only produce comments.
//
// Headless: -postScript ApplyHierarchy.java <repo>/symbols/class-hierarchy.csv [vtables.csv]
// (vtables.csv defaults to the same directory; it gives the slot counts.)
//@category PSO

import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.SourceType;
import ghidra.program.model.symbol.Symbol;
import ghidra.program.model.symbol.SymbolTable;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;
import java.util.regex.Pattern;

public class ApplyHierarchy extends GhidraScript {
    static final String[] TOBJECT_SLOTS = {"dtor", "run_task", "render", "render_shadows"};
    static final long TOBJECT_VT = 0x8C26CAA4L;
    static final Map<String, Integer> RANK = Map.of("speculative", 0, "probable", 1, "certain", 2);
    // names this script (or ApplyVtables) may replace: structural, never semantic
    static final Pattern STRUCTURAL = Pattern.compile(
        "^(FUN_[0-9a-fA-F]+|(vt[0-9A-F]{8}|T\\w+?)_(v\\d{2,3}|dtor|run_task|render|render_shadows|ctor\\d*)(_[0-9a-fA-F]{8})?)$");
    static final String MARK = "Hierarchie:";

    static class Row {
        long vt; String cls; Long parent; String status, prov, conf;
        List<Long> ctors = new ArrayList<>(), dtors = new ArrayList<>();
        int n; long[] slots;
    }

    Map<Long, Row> rows = new TreeMap<>();
    Map<String, Integer> nameUse = new HashMap<>();
    Map<String, Integer> skipped = new TreeMap<>();
    int applied = 0;

    void skip(String why) { skipped.merge(why, 1, Integer::sum); }

    String ident(Row r) {
        if (r.cls.isEmpty()) return String.format("vt%08X", r.vt);
        return nameUse.get(r.cls) > 1 ? String.format("%s_%08X", r.cls, r.vt) : r.cls;
    }

    boolean isTObject(Row r) {
        Set<Long> seen = new HashSet<>();
        for (Row c = r; c != null && seen.add(c.vt); c = c.parent == null ? null : rows.get(c.parent)) {
            if (c.vt == TOBJECT_VT) return true;
        }
        return false;
    }

    String chain(Row r) {
        StringBuilder sb = new StringBuilder();
        Set<Long> seen = new HashSet<>();
        for (Row c = r; c != null && seen.add(c.vt); c = c.parent == null ? null : rows.get(c.parent)) {
            if (sb.length() > 0) sb.append(" < ");
            sb.append(c.cls.isEmpty() ? String.format("vt%08X", c.vt) : c.cls);
        }
        return sb.toString();
    }

    /** Highest ancestor of r holding the same pointer at slot i. */
    Row definer(Row r, int i) {
        Row best = r;
        Set<Long> seen = new HashSet<>();
        for (Row c = r; c != null && seen.add(c.vt); c = c.parent == null ? null : rows.get(c.parent)) {
            if (c.slots == null || i >= c.n || c.slots[i] != r.slots[i]) break;
            best = c;
        }
        return best;
    }

    String plateWith(Address a, String line) {
        String old = getPlateComment(a);
        StringBuilder sb = new StringBuilder(line);
        if (old != null) {
            for (String l : old.split("\n")) {
                if (!l.startsWith(MARK) && !l.startsWith("  " + MARK)) sb.append("\n").append(l);
            }
        }
        return sb.toString();
    }

    /** Rename f following the contract rules; returns true when applied. */
    boolean rename(Function f, String name, String conf, String plate) throws Exception {
        Address a = f.getEntryPoint();
        Symbol s = f.getSymbol();
        SourceType src = s.getSource();
        String old = f.getName();
        if (src == SourceType.USER_DEFINED || src == SourceType.IMPORTED) {
            setPlateComment(a, plateWith(a, plate));
            skip("nom USER_DEFINED/IMPORTED conserve");
            return false;
        }
        if (RANK.get(conf) < 1) {
            setPlateComment(a, plateWith(a, plate + " (speculatif: commentaire seul)"));
            skip("confiance speculative");
            return false;
        }
        if (src != SourceType.DEFAULT && !STRUCTURAL.matcher(old).matches()) {
            setPlateComment(a, plateWith(a, plate));
            skip("nom ANALYSIS non structurel conserve");
            return false;
        }
        if (old.equals(name)) {
            setPlateComment(a, plateWith(a, plate));
            skip("deja nomme");
            return false;
        }
        String line = plate + (src == SourceType.DEFAULT ? "" : "\n" + MARK + " ancien nom " + old);
        try {
            f.setName(name, SourceType.ANALYSIS);
        } catch (Exception ex) {
            f.setName(name + "_" + a.toString(), SourceType.ANALYSIS);
        }
        setPlateComment(a, plateWith(a, line));
        applied++;
        return true;
    }

    Function functionAt(long addr) throws Exception {
        Address fa = toAddr(addr);
        Function f = getFunctionAt(fa);
        if (f == null) {
            if (getInstructionAt(fa) == null) {
                new DisassembleCommand(fa, null, true).applyTo(currentProgram, monitor);
            }
            f = createFunction(fa, null);
        }
        return f;
    }

    @Override
    protected void run() throws Exception {
        Path csv = Path.of(getScriptArgs()[0]);
        Path vcsv = getScriptArgs().length > 1 ? Path.of(getScriptArgs()[1])
                : csv.resolveSibling("vtables.csv");
        Map<Long, Integer> nslots = new HashMap<>();
        List<String> vl = Files.readAllLines(vcsv);
        for (String line : vl.subList(1, vl.size())) {
            String[] c = line.split(",", -1);
            nslots.put(Long.parseLong(c[0], 16), Integer.parseInt(c[1]));
        }
        List<String> lines = Files.readAllLines(csv);
        for (String line : lines.subList(1, lines.size())) {
            String[] c = line.split(",", -1);
            Row r = new Row();
            r.vt = Long.parseLong(c[0], 16);
            r.cls = c[1];
            r.parent = c[2].isEmpty() ? null : Long.parseLong(c[2], 16);
            r.status = c[3];
            for (String x : c[4].split(";")) if (!x.isEmpty()) r.ctors.add(Long.parseLong(x, 16));
            for (String x : c[5].split(";")) if (!x.isEmpty()) r.dtors.add(Long.parseLong(x, 16));
            r.prov = c[6];
            r.conf = c[7];
            r.n = nslots.getOrDefault(r.vt, 0);
            r.slots = new long[r.n];
            for (int i = 0; i < r.n; i++) r.slots[i] = getInt(toAddr(r.vt + 8 + 4L * i)) & 0xFFFFFFFFL;
            rows.put(r.vt, r);
            if (!r.cls.isEmpty()) nameUse.merge(r.cls, 1, Integer::sum);
        }

        // 1. vtable labels and comments
        SymbolTable st = currentProgram.getSymbolTable();
        int labels = 0;
        for (Row r : rows.values()) {
            Address va = toAddr(r.vt);
            String want = "vtable_" + ident(r);
            for (Symbol s : st.getSymbols(va)) {
                if (s.getName().startsWith("vtable_") && !s.getName().equals(want)
                        && s.getSource() != SourceType.USER_DEFINED && s.getSource() != SourceType.IMPORTED) {
                    s.delete();
                }
            }
            createLabel(va, want, true, SourceType.ANALYSIS);
            labels++;
            setPlateComment(va, plateWith(va, String.format("%s [%s/%s] %s (%s, %d slots)",
                    MARK, r.prov, r.conf, chain(r), r.status, r.n)));
        }

        // 2. constructors / destructors
        Set<Long> done = new HashSet<>();
        for (Row r : rows.values()) {
            String base = ident(r);
            String plate = String.format("%s [%s/%s] %s de %s", MARK, r.prov, r.conf, "%s", chain(r));
            int k = 0;
            for (long a : r.ctors) {
                Function f = functionAt(a);
                if (f == null) { skip("pas de fonction"); continue; }
                k++;
                rename(f, base + "_ctor" + (k > 1 ? Integer.toString(k) : ""), r.conf,
                        String.format(plate, "constructeur"));
                done.add(a);
            }
            for (long a : r.dtors) {
                Function f = functionAt(a);
                if (f == null) { skip("pas de fonction"); continue; }
                rename(f, base + "_dtor", r.conf, String.format(plate, "destructeur"));
                done.add(a);
            }
        }

        // 3. virtual methods: owner = highest class defining the pointer
        Map<Long, List<Object[]>> occ = new TreeMap<>();   // func -> [definer, slot]
        for (Row r : rows.values()) {
            for (int i = 0; i < r.n; i++) {
                occ.computeIfAbsent(r.slots[i], k -> new ArrayList<>()).add(new Object[]{definer(r, i), i});
            }
        }
        for (var e : occ.entrySet()) {
            if (done.contains(e.getKey())) continue;
            List<Object[]> l = e.getValue();
            l.sort(Comparator.comparingInt((Object[] o) -> ((Row) o[0]).n)
                    .thenComparingLong(o -> ((Row) o[0]).vt).thenComparingInt(o -> (Integer) o[1]));
            Row d = (Row) l.get(0)[0];
            int slot = (Integer) l.get(0)[1];
            Set<String> owners = new TreeSet<>();
            for (Object[] o : l) owners.add(ident((Row) o[0]) + "/" + o[1]);
            Function f = functionAt(e.getKey());
            if (f == null) { skip("pas de fonction"); continue; }
            String suffix = (isTObject(d) && slot < TOBJECT_SLOTS.length)
                    ? TOBJECT_SLOTS[slot] : String.format("v%02d", slot);
            String plate = String.format("%s [%s/%s] slot %d de %s ; definie par %s", MARK, d.prov, d.conf,
                    slot, chain(d), String.join(" ", owners.size() > 6
                            ? new ArrayList<>(owners).subList(0, 6) : owners) + (owners.size() > 6 ? " ..." : ""));
            rename(f, ident(d) + "_" + suffix, d.conf, plate);
        }
        StringBuilder why = new StringBuilder();
        int ign = 0;
        for (var e : skipped.entrySet()) {
            if (why.length() > 0) why.append(", ");
            why.append(e.getValue()).append(" ").append(e.getKey());
            ign += e.getValue();
        }
        println(String.format("ApplyHierarchy: %d appliques, %d ignores (%s) ; %d vtables labellisees",
                applied, ign, why, labels));
    }
}
