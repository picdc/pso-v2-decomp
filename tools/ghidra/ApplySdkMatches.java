// Apply symbols/sdk-matches.csv (tools/match_sdk_libs.py, phase 4 US1) to the program.
//
// CSV: address,name,library,member,sdk_version,variant,size,masked,provenance,confidence,note
//      (contract: specs/003-sdk-classes-sources/contracts/files.md). Every entry is an exact,
//      unique byte match with a Katana SDK R10.1 library function (relocations masked).
// Rules (contract of phase 2, "Règles d'application", adapted to certain names):
//   1. never rename a function whose symbol is USER_DEFINED or IMPORTED (names of phase 1
//      CRC signatures, newserv, manual RE). If such a name is a CRC signature name
//      (rNN.libXXX.a._sym) whose symbol differs from the exact match and from its aliases
//      (note "aliases ..."), it is a contradiction:
//      nothing is renamed, it is counted and listed ("CONTRADICTION ..." lines), the main
//      agent decides. Decided contradictions are listed in the optional second argument
//      (symbols/sdk-crc-overrides.txt, one address per line): there the exact name replaces
//      the CRC name, which is kept in the plate comment. A confirmed name only receives the
//      plate comment;
//   2. a DEFAULT or ANALYSIS name is replaced (all entries are `certain`); an ANALYSIS name is
//      recorded in the plate comment ("ancien nom");
//   3. append "[sdk-exact/certain] R10.1 <variant> <library> <member>; <note>" to the plate
//      comment (idempotent);
//   4. print "ApplySdkMatches: N appliqués, M ignorés (raisons)" at the end.
// Names are written with SourceType.IMPORTED: they are the symbols of the SDK libraries, and
// rule 1 then protects them from every later heuristic.
// Missing functions are created. When the address lies inside the body of another function
// (Ghidra merged a function reached only by fall-through, a pointer or a tail), the outer
// function is cut first: the exact match proves a function entry there. An outer function
// that starts before the address loses everything from the address on; one that starts after
// it (shared tail) loses the proven extent [address, address + size).
// A thunk (DEFAULT source, name inherited from the thunked function) is renamed like any
// DEFAULT function: its inherited name is not a CRC name of its own.
// An assembly label (NOTYPE symbol, note "asm label") inside another function is not turned
// into a function: it only receives a label (internal entry point of hand-written assembly).
//
// Headless: -postScript ApplySdkMatches.java <repo>/symbols/sdk-matches.csv [<repo>/symbols/sdk-crc-overrides.txt]
//@category PSO

import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.listing.Data;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.SourceType;
import ghidra.program.model.symbol.Symbol;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class ApplySdkMatches extends GhidraScript {

    private static final Pattern CRC = Pattern.compile("^r[\\d.]+\\.lib[^.]+\\.a\\.(.+)$");

    @Override
    protected void run() throws Exception {
        List<String> lines = Files.readAllLines(Path.of(getScriptArgs()[0]));
        java.util.Set<String> overrides = new java.util.HashSet<>();
        if (getScriptArgs().length > 1) {
            for (String o : Files.readAllLines(Path.of(getScriptArgs()[1]))) {
                o = o.trim();
                if (!o.isEmpty() && !o.startsWith("#")) overrides.add(o.split("\\s+")[0].toUpperCase());
            }
        }
        int overridden = 0;
        int applied = 0, same = 0, created = 0, cut = 0, labels = 0, comments = 0, replacedAnalysis = 0,
                confirmed = 0, contradictions = 0, cleared = 0;
        Map<String, Integer> skipped = new TreeMap<>();
        for (String line : lines.subList(1, lines.size())) {
            if (line.isBlank()) continue;
            String[] c = line.split(",", 11);
            Address a = toAddr(Long.parseLong(c[0], 16));
            String name = c[1], lib = c[2], member = c[3], ver = c[4], variant = c[5];
            String prov = c[8], conf = c[9], note = c[10];
            boolean label = note.contains("asm label");
            String plate = "[" + prov + "/" + conf + "] " + ver + " " + variant + " " + lib + " " + member
                    + "; " + note;
            Function f = getFunctionAt(a);
            if (f == null) {
                Function outer = getFunctionContaining(a);
                if (outer != null && label) {
                    Symbol s = getSymbolAt(a);
                    if (s == null || !s.getName().equals(name)) {
                        createLabel(a, name, true, SourceType.IMPORTED);
                    }
                    labels++;
                    if (addPlate(a, plate + " (etiquette dans " + outer.getName() + ")")) comments++;
                    continue;
                }
                if (outer != null) {
                    // cut the outer function at the proven entry point
                    // entry before the address: keep [entry, a) only (fall-through merge);
                    // entry after it (shared tail reached by a branch): remove the proven
                    // extent [a, a + size) of the library function
                    AddressSet keep = new AddressSet(outer.getBody());
                    if (outer.getEntryPoint().compareTo(a) < 0) {
                        keep.deleteRange(a, outer.getBody().getMaxAddress());
                    } else {
                        keep.deleteRange(a, a.add(Long.parseLong(c[6]) - 1));
                    }
                    if (keep.isEmpty() || !keep.contains(outer.getEntryPoint())) {
                        skipped.merge("coupe impossible de la fonction englobante", 1, Integer::sum);
                        continue;
                    }
                    outer.setBody(keep);
                    cut++;
                }
                if (getInstructionAt(a) == null) {
                    Data d = getDataContaining(a);
                    if (d != null && d.isDefined()) {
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
            if (old.equals(name)) {
                same++;
                if (addPlate(a, plate)) comments++;
                continue;
            }
            if (st == SourceType.USER_DEFINED || st == SourceType.IMPORTED) {
                Matcher m = CRC.matcher(old);
                if (m.matches()) {
                    String sym = m.group(1).startsWith("_") ? m.group(1).substring(1) : m.group(1);
                    if (sym.equals(name) || aliases(note).contains(sym)) {
                        confirmed++;
                        if (addPlate(a, plate + " (confirme le nom CRC)")) comments++;
                        continue;
                    }
                    if (overrides.contains(c[0].toUpperCase())) {
                        f.setName(name, SourceType.IMPORTED);
                        overridden++;
                        if (addPlate(a, plate + " (nom CRC " + old + " remplace : collision de CRC, "
                                + "decision symbols/sdk-crc-overrides.txt)")) comments++;
                        continue;
                    }
                    contradictions++;
                    println("CONTRADICTION " + c[0] + " CRC " + old + " exact " + name);
                    if (addPlate(a, plate + " (CONTRADICTION : correspondance exacte " + name
                            + " ; nom CRC conserve)")) comments++;
                    continue;
                }
                skipped.merge("nom " + st + " conserve", 1, Integer::sum);
                if (addPlate(a, plate + " (nom exact : " + name + ")")) comments++;
                continue;
            }
            if (st == SourceType.ANALYSIS) replacedAnalysis++;
            try {
                f.setName(name, SourceType.IMPORTED);
            } catch (Exception ex) {
                f.setName(name + "_" + a.toString().toUpperCase(), SourceType.IMPORTED);
            }
            applied++;
            String why = st == SourceType.DEFAULT ? plate : plate + " (ancien nom : " + old + ")";
            if (addPlate(a, why)) comments++;
        }
        int nskip = skipped.values().stream().mapToInt(Integer::intValue).sum();
        StringBuilder why = new StringBuilder();
        for (var e : skipped.entrySet()) {
            if (why.length() > 0) why.append(", ");
            why.append(e.getValue()).append(" ").append(e.getKey());
        }
        println(String.format("ApplySdkMatches: %d appliqués, %d ignorés (%s); %d déjà nommés, "
                + "%d noms CRC confirmés, %d contradictions CRC (non appliquées), %d fonctions créées "
                + "(%d fonctions englobantes coupées, %d donnees undefined effacees), %d etiquettes asm, "
                + "%d noms ANALYSIS remplacés, %d commentaires ajoutés",
                applied, nskip, why, same, confirmed, contradictions, created, cut, cleared, labels,
                replacedAnalysis, comments));
        println(String.format("ApplySdkMatches: %d noms CRC remplaces par decision (sdk-crc-overrides)", overridden));
    }

    /** Other symbols of the library at the same offset: note segment "aliases A B". */
    private static List<String> aliases(String note) {
        for (String part : note.split(";")) {
            part = part.trim();
            if (part.startsWith("aliases ")) return List.of(part.substring(8).trim().split(" "));
        }
        return List.of();
    }

    /** Append a line to the plate comment unless it is already there. */
    private boolean addPlate(Address a, String text) {
        String cur = getPlateComment(a);
        if (cur != null && cur.contains(text)) return false;
        setPlateComment(a, cur == null || cur.isEmpty() ? text : cur + "\n" + text);
        return true;
    }
}
