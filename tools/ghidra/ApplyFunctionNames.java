// Apply symbols/function-names.csv (tools/name_functions.py, phase 3 chantier US1) to the program.
//
// CSV: address,name,source,provenance,confidence,note   (contract: specs/002-*/contracts/files.md)
// Rules (contract of phase 2, "Règles d'application"):
//   1. never rename a function whose symbol is USER_DEFINED or IMPORTED;
//   2. a DEFAULT name (FUN_...) is replaced when confidence is probable or certain; an ANALYSIS
//      name (from an earlier script) is replaced only when confidence is probable or certain,
//      and the old name is then recorded in the plate comment; `speculative` is never applied
//      as a name (comment only);
//   3. append "[provenance/confidence] note" to the plate comment (idempotent: an identical
//      line is not added twice), also for skipped entries, so the evidence stays visible;
//   4. print "ApplyFunctionNames: N appliqués, M ignorés (raisons)" at the end.
// A function missing from the program (factory reached only through a creation table, SDK
// function named by its own error message) is created (disassembly + createFunction), unless
// the address lies inside another function's body (then it is skipped and reported).
// New names are written with SourceType.ANALYSIS, so a later RE session (USER_DEFINED)
// always wins and a re-run of the pipeline can refine them.
//
// Headless: -postScript ApplyFunctionNames.java <repo>/symbols/function-names.csv
//@category PSO

import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Data;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.SourceType;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

public class ApplyFunctionNames extends GhidraScript {

    @Override
    protected void run() throws Exception {
        List<String> lines = Files.readAllLines(Path.of(getScriptArgs()[0]));
        int applied = 0, same = 0, created = 0, comments = 0, replacedAnalysis = 0, cleared = 0;
        Map<String, Integer> skipped = new TreeMap<>();
        for (String line : lines.subList(1, lines.size())) {
            if (line.isBlank()) continue;
            String[] c = line.split(",", 6);
            Address a = toAddr(Long.parseLong(c[0], 16));
            String name = c[1], src = c[2], prov = c[3], conf = c[4], note = c.length > 5 ? c[5] : "";
            boolean apply = conf.equals("probable") || conf.equals("certain");
            String plate = "[" + prov + "/" + conf + "] " + note + " (" + src + ")";
            Function f = getFunctionAt(a);
            if (f == null) {
                if (!apply) {
                    skipped.merge("confiance speculative (fonction absente, rien cree)", 1, Integer::sum);
                    continue;
                }
                Function outer = getFunctionContaining(a);
                if (outer != null) {
                    skipped.merge("adresse dans le corps d'une autre fonction", 1, Integer::sum);
                    addPlate(a, plate + " (nom propose : " + name + " ; non applique : dans "
                            + outer.getName() + ")");
                    continue;
                }
                if (getInstructionAt(a) == null) {
                    Data d = getDataContaining(a);
                    if (d != null && d.isDefined()) {
                        // only a placeholder left by the auto-analysis (undefinedN, e.g. the
                        // 8-byte alignment of a neighbouring literal) may be cleared
                        if (!d.getDataType().getName().startsWith("undefined")) {
                            skipped.merge("donnee typee a l'adresse", 1, Integer::sum);
                            continue;
                        }
                        clearListing(d.getMinAddress(), d.getMaxAddress());
                        cleared++;
                    }
                    new DisassembleCommand(a, null, true).applyTo(currentProgram, monitor);
                }
                f = createFunction(a, null);
                if (f == null) {
                    skipped.merge("creation de fonction impossible", 1, Integer::sum);
                    continue;
                }
                created++;
            }
            SourceType st = f.getSymbol().getSource();
            String old = f.getName();
            if (st == SourceType.USER_DEFINED || st == SourceType.IMPORTED) {
                skipped.merge("nom " + st + " conserve", 1, Integer::sum);
                if (addPlate(f.getEntryPoint(), plate + " (nom propose : " + name + ")")) comments++;
                continue;
            }
            if (!apply) {
                skipped.merge("confiance speculative (commentaire seul)", 1, Integer::sum);
                if (addPlate(f.getEntryPoint(), plate + " (nom propose : " + name + ")")) comments++;
                continue;
            }
            if (old.equals(name)) {
                same++;
                if (addPlate(f.getEntryPoint(), plate)) comments++;
                continue;
            }
            if (st == SourceType.ANALYSIS) replacedAnalysis++;
            try {
                f.setName(name, SourceType.ANALYSIS);
            } catch (Exception ex) {
                f.setName(name + "_" + a.toString().toUpperCase(), SourceType.ANALYSIS);
            }
            applied++;
            String why = st == SourceType.DEFAULT ? plate : plate + " (ancien nom : " + old + ")";
            if (addPlate(f.getEntryPoint(), why)) comments++;
        }
        int nskip = skipped.values().stream().mapToInt(Integer::intValue).sum();
        StringBuilder why = new StringBuilder();
        for (var e : skipped.entrySet()) {
            if (why.length() > 0) why.append(", ");
            why.append(e.getValue()).append(" ").append(e.getKey());
        }
        println(String.format("ApplyFunctionNames: %d appliqués, %d ignorés (%s); %d déjà nommés, "
                + "%d fonctions créées (%d donnees undefined effacees), %d noms ANALYSIS remplacés, "
                + "%d commentaires ajoutés",
                applied, nskip, why, same, created, cleared, replacedAnalysis, comments));
    }

    /** Append a line to the plate comment unless it is already there. */
    private boolean addPlate(Address a, String text) {
        String cur = getPlateComment(a);
        if (cur != null && cur.contains(text)) return false;
        setPlateComment(a, cur == null || cur.isEmpty() ? text : cur + "\n" + text);
        return true;
    }
}
