// Apply the typed data tables of phase 5 / US2 (symbols/data-tables.csv, docs/21-data-tables.md).
//
//  1. Parse symbols/types/base.h, commands.h and data.h with Ghidra's C parser into a scratch data type
//     manager and copy the types of /data.h into the program (REPLACE: re-running updates them in place).
//     Their dependencies (u16, f32, CharacterStats, PlayerStats) resolve to the types that ApplyTypes.java
//     already put in /base.h and /commands.h, so this script runs AFTER ApplyTypes.java. Every
//     "// size 0xNN" of data.h is compared with the length computed by Ghidra.
//  2. For each line "address,name,entry_type,count,provenance,confidence,note" of data-tables.csv:
//       * type = entry_type + "[count]" ("LevelStatsDelta[200]" x 9 -> LevelStatsDelta[9][200]), resolved
//         against /data.h, /commands.h, /base.h and the built-ins char/void;
//       * the array is created at the address (conflicting data is cleared; never over instructions);
//       * label: a symbol of the same name is made primary; an existing USER_DEFINED primary symbol, or an
//         IMPORTED one that this script did not create (no "[data-table " plate), is kept (it comes from the
//         labels files, newserv or a previous phase: confidence at least equal) and the CSV name goes to the
//         plate comment; DEFAULT/ANALYSIS labels (DAT_..., PTR_..., s_...) are replaced (source IMPORTED);
//       * plate comment "[data-table provenance/confidence] name : type[count] ; note" (added once).
//     Only 'certain' and 'probable' lines are applied. The script is idempotent.
//  3. Summary "ApplyDataTables: N appliques {...}, M ignores {...}".
//
// Headless (project opened read-write, NOT -readOnly):
//   -postScript ApplyDataTables.java <repo>/symbols/data-tables.csv <repo>/symbols/types
//@category PSO

import ghidra.app.script.GhidraScript;
import ghidra.app.util.cparser.C.CParserUtils;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSet;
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

public class ApplyDataTables extends GhidraScript {
    static final String[] PARSE = {"base.h", "commands.h", "data.h"};
    static final String[] LOOKUP = {"data.h", "commands.h", "base.h"};
    static final String TAG = "[data-table ";
    static final Pattern TYPE_RE =
        Pattern.compile("^\\s*(\\w+)\\s*((?:\\*\\s*)*)((?:\\[\\s*(?:0x[0-9A-Fa-f]+|\\d+)\\s*\\]\\s*)*)$");

    DataTypeManager dtm;

    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 2) {
            printerr("usage: ApplyDataTables.java <data-tables.csv> <types dir>");
            return;
        }
        Path csvPath = Path.of(args[0]);
        File typesDir = new File(args[1]);
        dtm = currentProgram.getDataTypeManager();

        // ------------------------------------------------------------------- 1. data.h
        if (dtm.getCategory(new CategoryPath("/commands.h")) == null) {
            printerr("ApplyDataTables: /commands.h absent: lancer ApplyTypes.java avant ce script");
            return;
        }
        String[] files = new String[PARSE.length];
        for (int i = 0; i < PARSE.length; i++) files[i] = new File(typesDir, PARSE[i]).getAbsolutePath();
        StandAloneDataTypeManager tmp = new StandAloneDataTypeManager("us2-data", dtm.getDataOrganization());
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
            printerr("ApplyDataTables: echec du parseur C");
            printerr(res.getFormattedParseMessage(null));
            return;
        }
        Category dcat = tmp.getCategory(new CategoryPath("/data.h"));
        int nTypes = 0;
        if (dcat != null) {
            for (DataType dt : dcat.getDataTypes()) {
                dtm.addDataType(dt, DataTypeConflictHandler.REPLACE_HANDLER);
                nTypes++;
            }
        }
        tmp.close();
        Pattern sizeRe = Pattern.compile("^\\s*typedef\\s+struct\\s+(\\w+)\\s*\\{\\s*//\\s*size\\s+0x([0-9A-Fa-f]+)");
        int sizeOk = 0, sizeBad = 0;
        for (String l : Files.readAllLines(new File(typesDir, "data.h").toPath())) {
            Matcher m = sizeRe.matcher(l);
            if (!m.find()) continue;
            DataType dt = lookup(m.group(1));
            int want = Integer.parseInt(m.group(2), 16);
            if (dt != null && dt.getLength() == want) sizeOk++;
            else {
                sizeBad++;
                printerr("ApplyDataTables: taille " + m.group(1) + " = " + (dt == null ? "absent" : dt.getLength())
                    + ", annotee " + want);
            }
        }
        println(String.format("ApplyDataTables: data.h: %d types copies dans /data.h; tailles annotees "
            + "conformes: %d, divergentes: %d", nTypes, sizeOk, sizeBad));

        // ------------------------------------------------------------------- 2. data-tables.csv
        List<String> lines = Files.readAllLines(csvPath);
        SymbolTable st = currentProgram.getSymbolTable();
        Listing listing = currentProgram.getListing();
        int applied = 0, typeNew = 0, typeSame = 0, lblNew = 0, lblSame = 0, lblKept = 0, lblReplaced = 0;
        Map<String, Integer> skipped = new TreeMap<>();
        Map<String, Integer> byConf = new TreeMap<>();
        for (String line : lines.subList(1, lines.size())) {
            if (line.isBlank()) continue;
            String[] c = line.split(",", 7);
            if (c.length < 7) {
                skipped.merge("ligne illisible", 1, Integer::sum);
                printerr("ApplyDataTables: ligne illisible: " + line);
                continue;
            }
            Address a = toAddr(Long.parseLong(c[0], 16));
            String name = c[1], etype = c[2], prov = c[4], conf = c[5], note = c[6];
            int count = Integer.parseInt(c[3]);
            if (!(conf.equals("certain") || conf.equals("probable"))) {
                skipped.merge("confiance " + conf, 1, Integer::sum);
                continue;
            }
            DataType dt;
            try {
                dt = resolve(etype, count);
            }
            catch (Exception e) {
                skipped.merge("type non resolu", 1, Integer::sum);
                printerr("ApplyDataTables: " + c[0] + " " + name + ": type non resolu: " + etype + " ("
                    + e.getMessage() + ")");
                continue;
            }
            if (!currentProgram.getMemory().contains(a, a.add(dt.getLength() - 1))) {
                skipped.merge("hors memoire", 1, Integer::sum);
                printerr("ApplyDataTables: " + c[0] + " " + name + " hors memoire");
                continue;
            }
            if (listing.getInstructions(new AddressSet(a, a.add(dt.getLength() - 1)), true).hasNext()) {
                skipped.merge("instructions dans la plage", 1, Integer::sum);
                printerr("ApplyDataTables: " + c[0] + " " + name + ": instructions dans la plage, type non applique");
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
                    printerr("ApplyDataTables: " + c[0] + " " + name + ": " + e.getMessage());
                    continue;
                }
            }
            // --- label
            String pc = getPlateComment(a);
            boolean ours = pc != null && pc.contains(TAG);
            Symbol prim = st.getPrimarySymbol(a);
            Symbol same = null;
            for (Symbol s : st.getSymbols(a)) {
                if (s.getName().equals(name)) same = s;
            }
            String typeText = etype + "[" + count + "]";
            String plate = TAG + prov + "/" + conf + "] " + name + " : " + typeText + " ; " + note;
            if (same != null) {
                if (!same.isPrimary()) same.setPrimary();
                lblSame++;
            }
            else if (prim != null && !prim.isDynamic()
                     && (prim.getSource() == SourceType.USER_DEFINED
                         || (prim.getSource() == SourceType.IMPORTED && !ours))) {
                lblKept++;
                plate = plate + " ; nom conserve: " + prim.getName() + " (" + prim.getSource() + "), csv: " + name;
                println("ApplyDataTables: nom conserve " + prim.getName() + " (" + prim.getSource() + ") en "
                    + c[0] + ", csv: " + name);
            }
            else {
                String old = (prim != null && !prim.isDynamic()) ? prim.getName() : null;
                for (Symbol s : st.getGlobalSymbols(name)) {
                    if (!s.getAddress().equals(a)) {
                        println("ApplyDataTables: attention, le nom " + name + " existe aussi en " + s.getAddress());
                    }
                }
                Symbol s = createLabel(a, name, true, SourceType.IMPORTED);
                if (s != null && !s.isPrimary()) s.setPrimary();
                if (old != null) {
                    plate = plate + " ; ancien nom: " + old;
                    lblReplaced++;
                }
                lblNew++;
            }
            if (pc == null || !pc.contains(TAG + prov + "/" + conf + "] " + name + " ")) {
                setPlateComment(a, pc == null || pc.isEmpty() ? plate : pc + "\n" + plate);
            }
            applied++;
            byConf.merge(conf, 1, Integer::sum);
        }
        int nSkipped = skipped.values().stream().mapToInt(Integer::intValue).sum();
        println(String.format("ApplyDataTables: types: %d crees, %d deja en place; labels: %d crees (dont %d "
            + "remplacant un label ANALYSIS/DEFAULT), %d deja en place, %d conserves (USER_DEFINED/IMPORTED d'un "
            + "autre nom)", typeNew, typeSame, lblNew, lblReplaced, lblSame, lblKept));
        println(String.format("ApplyDataTables: %d appliques %s, %d ignores %s", applied, byConf, nSkipped, skipped));
    }

    DataType lookup(String name) {
        for (String h : LOOKUP) {
            DataType dt = dtm.getDataType(new CategoryPath("/" + h), name);
            if (dt != null) return dt;
        }
        return null;
    }

    DataType resolve(String etype, int count) throws Exception {
        Matcher m = TYPE_RE.matcher(etype);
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
        dims.add(count);
        Matcher dm = Pattern.compile("\\[\\s*(\\w+)\\s*\\]").matcher(m.group(3));
        while (dm.find()) dims.add(Integer.decode(dm.group(1)));
        // "X[200]" x 9 -> X[9][200]: build from the innermost dimension
        for (int i = dims.size() - 1; i >= 0; i--) {
            dt = new ArrayDataType(dt, dims.get(i), dt.getLength(), dtm);
        }
        if (dt.getLength() <= 0) throw new Exception("longueur nulle");
        return dtm.resolve(dt, DataTypeConflictHandler.DEFAULT_HANDLER);
    }
}
