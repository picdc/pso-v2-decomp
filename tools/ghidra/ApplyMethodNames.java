// Apply symbols/method-names.csv (tools/pso_gc_match.py, chantier US2) to the program.
//
// CSV: address,name,class,slot,provenance,confidence,note   (contract: specs/001-*/contracts)
// Rules (contract, "Règles d'application"):
//   1. never rename a function whose symbol is USER_DEFINED or IMPORTED;
//   2. replace a DEFAULT/ANALYSIS name only when confidence is probable or certain; the old
//      name is then recorded in the plate comment; `speculative` is never applied as a name;
//   3. append "[provenance/confidence] note" to the plate comment (idempotent: an identical
//      line is not added twice), also for skipped entries, so the evidence stays visible;
//   4. print "ApplyMethodNames: N appliqués, M ignorés (raisons)" at the end.
// A missing function is created (disassembly + createFunction) unless the address lies
// inside another function's body (then it is skipped and reported).
// New names are written with SourceType.ANALYSIS, so a later RE session (USER_DEFINED)
// always wins and a re-run of the pipeline can refine them.
//
// Headless: -postScript ApplyMethodNames.java <repo>/symbols/method-names.csv
//@category PSO

import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.SourceType;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

public class ApplyMethodNames extends GhidraScript {

    @Override
    protected void run() throws Exception {
        List<String> lines = Files.readAllLines(Path.of(getScriptArgs()[0]));
        int applied = 0, same = 0, created = 0, comments = 0;
        Map<String, Integer> skipped = new TreeMap<>();
        for (String line : lines.subList(1, lines.size())) {
            if (line.isBlank()) continue;
            String[] c = line.split(",", 7);
            Address a = toAddr(Long.parseLong(c[0], 16));
            String name = c[1], prov = c[4], conf = c[5], note = c.length > 6 ? c[6] : "";
            Function f = getFunctionAt(a);
            if (f == null) {
                Function outer = getFunctionContaining(a);
                if (outer != null) {
                    skipped.merge("adresse dans le corps d'une autre fonction", 1, Integer::sum);
                    setPlate(a, "[" + prov + "/" + conf + "] " + name + " : " + note
                            + " (non applique : dans " + outer.getName() + ")");
                    continue;
                }
                if (getInstructionAt(a) == null) {
                    new DisassembleCommand(a, null, true).applyTo(currentProgram, monitor);
                }
                f = createFunction(a, null);
                if (f == null) {
                    skipped.merge("creation de fonction impossible", 1, Integer::sum);
                    continue;
                }
                created++;
            }
            SourceType src = f.getSymbol().getSource();
            String old = f.getName();
            String plate = "[" + prov + "/" + conf + "] " + note;
            if (src == SourceType.USER_DEFINED || src == SourceType.IMPORTED) {
                skipped.merge("nom " + src + " conserve", 1, Integer::sum);
                if (addPlate(f.getEntryPoint(), plate + " (nom propose : " + name + ")")) comments++;
                continue;
            }
            if (conf.equals("speculative")) {
                skipped.merge("confiance speculative (commentaire seul)", 1, Integer::sum);
                if (addPlate(f.getEntryPoint(), plate + " (nom propose : " + name + ")")) comments++;
                continue;
            }
            if (old.equals(name)) {
                same++;
                if (addPlate(f.getEntryPoint(), plate)) comments++;
                continue;
            }
            try {
                f.setName(name, SourceType.ANALYSIS);
            } catch (Exception ex) {
                f.setName(name + "_" + a.toString().toUpperCase(), SourceType.ANALYSIS);
            }
            applied++;
            if (addPlate(f.getEntryPoint(), plate + " (ancien nom : " + old + ")")) comments++;
        }
        int nskip = skipped.values().stream().mapToInt(Integer::intValue).sum();
        StringBuilder why = new StringBuilder();
        for (var e : skipped.entrySet()) {
            if (why.length() > 0) why.append(", ");
            why.append(e.getValue()).append(" ").append(e.getKey());
        }
        println(String.format("ApplyMethodNames: %d appliqués, %d ignorés (%s); %d déjà nommés, "
                + "%d fonctions créées, %d commentaires ajoutés", applied, nskip, why, same, created, comments));
    }

    /** Append a line to the plate comment unless it is already there. */
    private boolean addPlate(Address a, String text) {
        String cur = getPlateComment(a);
        if (cur != null && cur.contains(text)) return false;
        setPlateComment(a, cur == null || cur.isEmpty() ? text : cur + "\n" + text);
        return true;
    }

    private void setPlate(Address a, String text) {
        addPlate(a, text);
    }
}
