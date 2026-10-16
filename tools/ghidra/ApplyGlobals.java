// Apply the typed global variables of phase 3 / US2 (symbols/globals.csv, docs/13-globals.md).
//
//  1. Parse symbols/types/base.h, objects.h and globals.h with Ghidra's C parser into a scratch data
//     type manager, then copy the types of /globals.h into the program (REPLACE: re-running updates
//     them in place). Their dependencies (TObject, TObjPlayer, u32...) resolve to the types that
//     ApplyTypes.java already put in /base.h and /objects.h, so this script runs AFTER ApplyTypes.java.
//     Every "// size 0xNN" of globals.h is compared with the length computed by Ghidra.
//  2. For each line "address,name,type,provenance,confidence,note" of globals.csv:
//       * the type string (BASE, then '*'s, then [N]...: "TObjPlayer *[12]", "u8[64][40]") is resolved
//         against /globals.h, /objects.h, /base.h, /commands.h and the built-ins char/void;
//       * the data type is created at the address (conflicting data is cleared; never over instructions);
//       * label (contract rules 1-4): a symbol of the same name is made primary; an existing
//         USER_DEFINED or IMPORTED primary symbol with another name is kept (the labels files and the
//         newserv notes are at least as reliable) and the CSV name goes to the plate comment; otherwise
//         the CSV name becomes the primary label (source IMPORTED, confidence probable or certain only);
//       * plate comment "[provenance/confidence] note" (added once).
//  3. Summary "ApplyGlobals: N appliques, M ignores (raisons)".
//
// Headless (project opened read-write, NOT -readOnly):
//   -postScript ApplyGlobals.java <repo>/symbols/globals.csv <repo>/symbols/types
//@category PSO

import ghidra.app.script.GhidraScript;
import ghidra.app.util.cparser.C.CParserUtils;
import ghidra.program.model.address.Address;
import ghidra.program.model.data.*;
import ghidra.program.model.listing.Data;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.symbol.SourceType;
import ghidra.program.model.symbol.Symbol;
import ghidra.program.model.symbol.SymbolTable;
import ghidra.program.model.util.CodeUnitInsertionException;

import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class ApplyGlobals extends GhidraScript {
    static final String[] PARSE = {"base.h", "objects.h", "classes.h", "globals.h"};
    static final String[] LOOKUP = {"globals.h", "classes.h", "objects.h", "base.h", "commands.h"};
    static final Pattern TYPE_RE =
        Pattern.compile("^\\s*(\\w+)\\s*((?:\\*\\s*)*)((?:\\[\\s*(?:0x[0-9A-Fa-f]+|\\d+)\\s*\\]\\s*)*)$");

    DataTypeManager dtm;

    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 2) {
            printerr("usage: ApplyGlobals.java <globals.csv> <types dir>");
            return;
        }
        Path csvPath = Path.of(args[0]);
        File typesDir = new File(args[1]);
        dtm = currentProgram.getDataTypeManager();

        // ------------------------------------------------------------------- 1. globals.h
        if (dtm.getCategory(new CategoryPath("/objects.h")) == null) {
            printerr("ApplyGlobals: /objects.h absent: lancer ApplyTypes.java avant ce script");
            return;
        }
        String[] files = new String[PARSE.length];
        for (int i = 0; i < PARSE.length; i++) files[i] = new File(typesDir, PARSE[i]).getAbsolutePath();
        StandAloneDataTypeManager tmp = new StandAloneDataTypeManager("us2", dtm.getDataOrganization());
        int ttx = tmp.startTransaction("parse");
        CParserUtils.CParseResults res;
        try {
            res = CParserUtils.parseHeaderFiles(null, files, new String[] {typesDir.getAbsolutePath()},
                new String[0], tmp, monitor);
        }
        finally {
            tmp.endTransaction(ttx, true);
        }
        if (!res.successful()) {
            printerr("ApplyGlobals: echec du parseur C");
            printerr(res.getFormattedParseMessage(null));
            return;
        }
        Category gcat = tmp.getCategory(new CategoryPath("/globals.h"));
        int nTypes = 0;
        if (gcat != null) {
            for (DataType dt : gcat.getDataTypes()) {
                dtm.addDataType(dt, DataTypeConflictHandler.REPLACE_HANDLER);
                nTypes++;
            }
        }
        tmp.close();
        // The explicit "_pad_XXXX" byte arrays of globals.h mean "unknown bytes": turn them into
        // undefined bytes, so that the decompiler shows *(undefined2 *)&p->field_0x1e instead of
        // splitting every store into p->_pad_001C[2] = ..., p->_pad_001C[3] = ...
        int padCleared = 0;
        Category pcat = dtm.getCategory(new CategoryPath("/globals.h"));
        if (pcat != null) {
            for (DataType dt : pcat.getDataTypes()) {
                if (!(dt instanceof Structure)) continue;
                Structure s = (Structure) dt;
                int len = s.getLength();
                boolean hasPad = false;
                for (DataTypeComponent comp : s.getDefinedComponents()) {
                    if (comp.getFieldName() != null && comp.getFieldName().startsWith("_pad_")) hasPad = true;
                }
                if (!hasPad) continue;
                // a packed structure drops undefined components: freeze the parsed layout first
                if (s.isPackingEnabled()) s.setPackingEnabled(false);
                for (int i = s.getNumComponents() - 1; i >= 0; i--) {
                    DataTypeComponent comp = s.getComponent(i);
                    if (comp.getFieldName() != null && comp.getFieldName().startsWith("_pad_")) {
                        s.clearComponent(i);
                        padCleared++;
                    }
                }
                // clearing trailing components shrinks the structure: restore its length
                if (s.getLength() < len) s.growStructure(len - s.getLength());
            }
        }
        println("ApplyGlobals: " + padCleared + " champs _pad_ de globals.h rendus indefinis");
        Pattern sizeRe = Pattern.compile("^\\s*(?:typedef\\s+)?(?:struct|union)\\s+(\\w+)\\s*\\{\\s*//\\s*size\\s+0x([0-9A-Fa-f]+)");
        int sizeOk = 0, sizeBad = 0;
        for (String l : Files.readAllLines(new File(typesDir, "globals.h").toPath())) {
            Matcher m = sizeRe.matcher(l);
            if (!m.find()) continue;
            DataType dt = lookup(m.group(1));
            int want = Integer.parseInt(m.group(2), 16);
            if (dt != null && dt.getLength() == want) sizeOk++;
            else {
                sizeBad++;
                printerr("ApplyGlobals: taille " + m.group(1) + " = " + (dt == null ? "absent" : dt.getLength())
                    + ", annotee " + want);
            }
        }
        println(String.format("ApplyGlobals: globals.h: %d types copies dans /globals.h; tailles annotees "
            + "conformes: %d, divergentes: %d", nTypes, sizeOk, sizeBad));

        // ------------------------------------------------------------------- 2. globals.csv
        List<String> lines = Files.readAllLines(csvPath);
        SymbolTable st = currentProgram.getSymbolTable();
        Listing listing = currentProgram.getListing();
        int applied = 0, typeNew = 0, typeSame = 0, lblNew = 0, lblSame = 0, lblKept = 0;
        Map<String, Integer> skipped = new TreeMap<>();
        Map<String, Integer> byConf = new TreeMap<>();
        for (String line : lines.subList(1, lines.size())) {
            if (line.isBlank()) continue;
            String[] c = line.split(",", 6);
            if (c.length < 6) {
                skipped.merge("ligne illisible", 1, Integer::sum);
                printerr("ApplyGlobals: ligne illisible: " + line);
                continue;
            }
            Address a = toAddr(Long.parseLong(c[0], 16));
            String name = c[1], type = c[2], prov = c[3], conf = c[4], note = c[5];
            if (!(conf.equals("certain") || conf.equals("probable"))) {
                skipped.merge("confiance " + conf, 1, Integer::sum);
                continue;
            }
            DataType dt;
            try {
                dt = resolve(type);
            }
            catch (Exception e) {
                skipped.merge("type non resolu", 1, Integer::sum);
                printerr("ApplyGlobals: " + c[0] + " " + name + ": type non resolu: " + type + " (" + e.getMessage() + ")");
                continue;
            }
            if (!currentProgram.getMemory().contains(a, a.add(dt.getLength() - 1))) {
                skipped.merge("hors memoire", 1, Integer::sum);
                printerr("ApplyGlobals: " + c[0] + " " + name + " hors memoire");
                continue;
            }
            if (listing.getInstructions(new ghidra.program.model.address.AddressSet(a, a.add(dt.getLength() - 1)), true).hasNext()) {
                skipped.merge("instructions dans la plage", 1, Integer::sum);
                printerr("ApplyGlobals: " + c[0] + " " + name + ": instructions dans la plage, type non applique");
                continue;
            }
            // --- data type
            Data cur = listing.getDataAt(a);
            if (cur != null && cur.getDataType().isEquivalent(dt) && cur.getLength() == dt.getLength()) {
                typeSame++;
            }
            else {
                try {
                    DataUtilities.createData(currentProgram, a, dt, dt.getLength(), false,
                        DataUtilities.ClearDataMode.CLEAR_ALL_CONFLICT_DATA);
                    typeNew++;
                }
                catch (CodeUnitInsertionException e) {
                    skipped.merge("echec creation donnee", 1, Integer::sum);
                    printerr("ApplyGlobals: " + c[0] + " " + name + ": " + e.getMessage());
                    continue;
                }
            }
            // --- label
            Symbol prim = st.getPrimarySymbol(a);
            Symbol same = null;
            for (Symbol s : st.getSymbols(a)) {
                if (s.getName().equals(name)) same = s;
            }
            String plate = "[" + prov + "/" + conf + "] " + name + " : " + type + " ; " + note;
            if (same != null) {
                if (!same.isPrimary()) same.setPrimary();
                lblSame++;
            }
            else if (prim != null && !prim.isDynamic()
                     && (prim.getSource() == SourceType.USER_DEFINED || prim.getSource() == SourceType.IMPORTED)) {
                lblKept++;
                plate = plate + " ; nom conserve: " + prim.getName() + " (" + prim.getSource() + "), csv: " + name;
                println("ApplyGlobals: nom conserve " + prim.getName() + " (" + prim.getSource() + ") en "
                    + c[0] + ", csv: " + name);
            }
            else {
                String old = (prim != null && !prim.isDynamic()) ? prim.getName() : null;
                for (Symbol s : st.getGlobalSymbols(name)) {
                    if (!s.getAddress().equals(a)) {
                        println("ApplyGlobals: attention, le nom " + name + " existe aussi en " + s.getAddress());
                    }
                }
                Symbol s = createLabel(a, name, true, SourceType.IMPORTED);
                if (s != null && !s.isPrimary()) s.setPrimary();
                if (old != null) plate = plate + " ; ancien nom: " + old;
                lblNew++;
            }
            String pc = getPlateComment(a);
            if (pc == null || !pc.contains("[" + prov + "/" + conf + "] " + name + " ")) {
                setPlateComment(a, pc == null || pc.isEmpty() ? plate : pc + "\n" + plate);
            }
            applied++;
            byConf.merge(conf, 1, Integer::sum);
        }
        int nSkipped = skipped.values().stream().mapToInt(Integer::intValue).sum();
        println(String.format("ApplyGlobals: types: %d crees, %d deja en place; labels: %d crees, %d deja en "
            + "place, %d conserves (USER_DEFINED/IMPORTED d'un autre nom)", typeNew, typeSame, lblNew, lblSame, lblKept));
        println(String.format("ApplyGlobals: %d appliques %s, %d ignores %s", applied, byConf, nSkipped, skipped));
    }

    DataType lookup(String name) {
        for (String h : LOOKUP) {
            DataType dt = dtm.getDataType(new CategoryPath("/" + h), name);
            if (dt != null) return dt;
        }
        return null;
    }

    DataType resolve(String type) throws Exception {
        Matcher m = TYPE_RE.matcher(type);
        if (!m.matches()) throw new Exception("syntaxe");
        String base = m.group(1);
        DataType dt = lookup(base);
        if (dt == null) {
            if (base.equals("char")) dt = CharDataType.dataType;
            else if (base.equals("void")) dt = VoidDataType.dataType;
            else throw new Exception("type inconnu " + base);
        }
        int stars = m.group(2).replaceAll("[^*]", "").length();
        for (int i = 0; i < stars; i++) dt = dtm.getPointer(dt);
        List<Integer> dims = new ArrayList<>();
        Matcher dm = Pattern.compile("\\[\\s*(\\w+)\\s*\\]").matcher(m.group(3));
        while (dm.find()) dims.add(Integer.decode(dm.group(1)));
        // "X a[64][40]": array of 64 arrays of 40 X -> build from the innermost dimension
        for (int i = dims.size() - 1; i >= 0; i--) {
            dt = new ArrayDataType(dt, dims.get(i), dt.getLength(), dtm);
        }
        if (dt.getLength() <= 0) throw new Exception("longueur nulle");
        return dtm.resolve(dt, DataTypeConflictHandler.DEFAULT_HANDLER);
    }
}
