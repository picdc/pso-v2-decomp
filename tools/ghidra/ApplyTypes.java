// Apply the types and signatures of chantier 4 (US4).
//
//  1. Parse symbols/types/base.h, objects.h, commands.h (in that order) with Ghidra's C parser
//     (CParserUtils.parseHeaderFiles) straight into the program's data type manager. Types land
//     in the categories /base.h, /objects.h, /commands.h. Existing types of the same name are
//     replaced (the headers are the source of truth).
//  2. Apply symbols/signatures.csv (address,name,signature,provenance,confidence,note; the
//     parameters of the signature are separated by " | "):
//       * the prototype (return type, parameter names and types) is applied with
//         ApplyFunctionSignatureCmd, source IMPORTED, with the compiler's default calling convention;
//       * the function name is never changed when its symbol is USER_DEFINED or IMPORTED;
//         an ANALYSIS/DEFAULT name is replaced only for confidence certain|probable, the old
//         name going to the plate comment;
//       * plate comment line "[provenance/confidence] note" (added once).
//  3. Type `this` of the known methods that have no signature line: a function named
//     <Class>_vNN / _dtor / _run_task / _render / _render_shadows (names given by ApplyVtables
//     to the methods owned by <Class>) whose class has a struct in objects.h gets its first
//     parameter retyped <Struct> * and renamed "this". Item classes map to TItem / TItemObj
//     (item classes = vtables of >= 42 slots sharing slots with TItemWpnSaber, docs/08-types.md).
//
// Headless (project opened read-write, NOT -readOnly):
//   -postScript ApplyTypes.java <repo>/symbols/types <repo>/symbols/signatures.csv
//@category PSO

import ghidra.app.cmd.function.ApplyFunctionSignatureCmd;
import ghidra.app.cmd.function.FunctionRenameOption;
import ghidra.app.script.GhidraScript;
import ghidra.app.util.cparser.C.CParserUtils;
import ghidra.program.model.address.Address;
import ghidra.program.model.data.*;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Parameter;
import ghidra.program.model.listing.ParameterImpl;
import ghidra.program.model.symbol.SourceType;
import ghidra.program.model.symbol.Symbol;

import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class ApplyTypes extends GhidraScript {
    static final String[] HEADERS = {"base.h", "objects.h", "commands.h"};

    // Class name -> struct used for `this` (see header comment).
    static String thisStructFor(String cls) {
        switch (cls) {
            case "TObject": case "TObjPlayer": case "TPlyItem": case "TItemList":
            case "TLockOnCursor": case "TProtocol":
                return cls;
            default:
        }
        if (cls.matches("TItemObj[A-Za-z]*")) return "TItemObj";
        if (cls.matches("TItem(Wpn[A-Za-z]+|Pro[A-Za-z]+|Money|Mag)")) return "TItem";
        return null;
    }

    static final Pattern METHOD_NAME =
        Pattern.compile("^(T[A-Za-z0-9]+)_(v[0-9]+|dtor|run_task|render|render_shadows)$");

    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 2) {
            printerr("usage: ApplyTypes.java <types dir> <signatures.csv>");
            return;
        }
        File typesDir = new File(args[0]);
        Path sigPath = Path.of(args[1]);
        DataTypeManager dtm = currentProgram.getDataTypeManager();

        // ---------------------------------------------------------------- 1. headers
        String[] files = new String[HEADERS.length];
        for (int i = 0; i < HEADERS.length; i++) {
            files[i] = new File(typesDir, HEADERS[i]).getAbsolutePath();
        }
        int before = dtm.getDataTypeCount(true);
        // Parse into a scratch manager with the program's data organization (SH-4: 4-byte pointers),
        // then copy into the program with REPLACE: re-running the script updates the types in place
        // instead of creating *.conflict duplicates.
        StandAloneDataTypeManager tmp = new StandAloneDataTypeManager("us4", dtm.getDataOrganization());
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
            printerr("ApplyTypes: echec du parseur C");
            printerr(res.getFormattedParseMessage(null));
            return;
        }
        // remove duplicates left by an older version of this script
        int purged = 0;
        for (String h : HEADERS) {
            Category cat = dtm.getCategory(new CategoryPath("/" + h));
            if (cat == null) continue;
            for (DataType dt : cat.getDataTypes()) {
                if (dt.getName().contains(".conflict")) {
                    dtm.remove(dt);
                    purged++;
                }
            }
        }
        List<DataType> parsed = new ArrayList<>();
        for (String h : HEADERS) {
            Category cat = tmp.getCategory(new CategoryPath("/" + h));
            if (cat != null) parsed.addAll(Arrays.asList(cat.getDataTypes()));
        }
        // a type that moved from one of our headers to another: drop the old copy first
        for (DataType dt : parsed) {
            for (String h : HEADERS) {
                CategoryPath cp = new CategoryPath("/" + h);
                if (cp.equals(dt.getCategoryPath())) continue;
                DataType old = dtm.getDataType(cp, dt.getName());
                if (old != null && !(old instanceof Pointer) && !(old instanceof Array)) {
                    dtm.remove(old);
                    purged++;
                }
            }
        }
        for (DataType dt : parsed) {
            dtm.addDataType(dt, DataTypeConflictHandler.REPLACE_HANDLER);
        }
        tmp.close();
        if (purged > 0) println("ApplyTypes: " + purged + " anciens types supprimes (doublons ou deplaces)");
        int structs = 0, unions = 0, typedefs = 0;
        Map<String, DataType> byName = new HashMap<>();
        for (String h : HEADERS) {
            Category cat = dtm.getCategory(new CategoryPath("/" + h));
            if (cat == null) {
                printerr("ApplyTypes: categorie /" + h + " absente apres l'analyse");
                continue;
            }
            for (DataType dt : cat.getDataTypes()) {
                byName.put(dt.getName(), dt);
                if (dt instanceof Structure) structs++;
                else if (dt instanceof Union) unions++;
                else if (dt instanceof TypeDef) typedefs++;
            }
        }
        println(String.format("ApplyTypes: en-tetes analyses: %d structures, %d unions, %d typedefs "
            + "(gestionnaire du programme: %d -> %d types)", structs, unions, typedefs, before,
            dtm.getDataTypeCount(true)));
        // every "// size 0xNN" annotation must match the length Ghidra computed (check_types.py does the
        // same with gcc -m32): catches a parser that would ignore #pragma pack or a type mapping error
        Pattern sizeRe = Pattern.compile("^\\s*(?:typedef\\s+)?(?:struct|union)\\s+(\\w+)\\s*\\{\\s*//\\s*size\\s+0x([0-9A-Fa-f]+)");
        int sizeOk = 0, sizeBad = 0;
        for (String h : HEADERS) {
            for (String l : Files.readAllLines(new File(typesDir, h).toPath())) {
                Matcher m = sizeRe.matcher(l);
                if (!m.find()) continue;
                DataType dt = byName.get(m.group(1));
                int want = Integer.parseInt(m.group(2), 16);
                if (dt != null && dt.getLength() == want) {
                    sizeOk++;
                }
                else {
                    sizeBad++;
                    printerr("ApplyTypes: taille " + m.group(1) + " = " + (dt == null ? "absent" : dt.getLength())
                        + ", annotee " + want);
                }
            }
        }
        println(String.format("ApplyTypes: tailles annotees conformes dans Ghidra: %d, divergentes: %d",
            sizeOk, sizeBad));

        // ------------------------------------------------------------- 2. signatures
        List<String> lines = Files.readAllLines(sigPath);
        String defaultCC = currentProgram.getCompilerSpec().getDefaultCallingConvention().getName();
        int applied = 0, renamed = 0, keptName = 0, noFunc = 0, parseFail = 0, applyFail = 0;
        Map<String, Integer> appliedByConf = new TreeMap<>();
        Set<Long> signed = new HashSet<>();
        for (String line : lines.subList(1, lines.size())) {
            if (line.isBlank()) continue;
            String[] c = line.split(",", -1);
            long a = Long.parseLong(c[0], 16);
            String name = c[1], sig = c[2].replace(" | ", ", "), prov = c[3], conf = c[4], note = c[5];
            Address addr = toAddr(a);
            Function f = getFunctionAt(addr);
            if (f == null) {
                noFunc++;
                println("ApplyTypes: pas de fonction en " + c[0] + " (" + name + ")");
                continue;
            }
            FunctionDefinitionDataType fdt;
            try {
                fdt = CParserUtils.parseSignature((ghidra.app.services.DataTypeManagerService) null,
                                                  currentProgram, sig, false);
            }
            catch (Exception e) {
                fdt = null;
            }
            if (fdt == null) {
                parseFail++;
                printerr("ApplyTypes: signature illisible " + c[0] + ": " + sig);
                continue;
            }
            // rename rule (contract rule 1/2)
            Symbol sym = f.getSymbol();
            SourceType src = sym.getSource();
            String oldName = f.getName();
            boolean protectedName = src == SourceType.USER_DEFINED || src == SourceType.IMPORTED;
            if (!oldName.equals(name)) {
                if (protectedName || !(conf.equals("certain") || conf.equals("probable"))) {
                    keptName++;
                    println("ApplyTypes: nom conserve " + oldName + " (" + src + "), csv: " + name);
                }
                else {
                    f.setName(name, SourceType.IMPORTED);
                    addPlate(f, "ancien nom: " + oldName);
                    renamed++;
                }
            }
            // the parsed definition has no calling convention: use the compiler's default (SH-4 ABI,
            // r4..r7 then stack), otherwise the decompiler warns "unknown calling convention"
            fdt.setCallingConvention(defaultCC);
            ApplyFunctionSignatureCmd cmd = new ApplyFunctionSignatureCmd(addr, fdt, SourceType.IMPORTED,
                false, FunctionRenameOption.NO_CHANGE);
            if (!cmd.applyTo(currentProgram, monitor)) {
                applyFail++;
                printerr("ApplyTypes: echec " + c[0] + " " + name + ": " + cmd.getStatusMsg());
                continue;
            }
            addPlate(f, "[" + prov + "/" + conf + "] " + note);
            signed.add(a);
            applied++;
            appliedByConf.merge(category(name) + "/" + conf, 1, Integer::sum);
        }
        println(String.format("ApplyTypes: signatures: %d appliquees, %d noms renommes, %d noms conserves "
            + "(USER_DEFINED/IMPORTED ou confiance insuffisante), %d sans fonction, %d illisibles, %d echecs",
            applied, renamed, keptName, noFunc, parseFail, applyFail));
        for (var e : appliedByConf.entrySet()) {
            println("ApplyTypes:   " + e.getKey() + " " + e.getValue());
        }

        // ------------------------------------------------------------------ 3. this
        int thisTyped = 0, thisNoParam = 0, thisSkipped = 0;
        Map<String, Integer> thisByStruct = new TreeMap<>();
        for (Function f : currentProgram.getFunctionManager().getFunctions(true)) {
            Matcher m = METHOD_NAME.matcher(f.getName());
            if (!m.matches() || signed.contains(f.getEntryPoint().getOffset())) continue;
            String st = thisStructFor(m.group(1));
            if (st == null) continue;
            DataType sdt = byName.get(st);
            if (sdt == null) { thisSkipped++; continue; }
            DataType ptr = dtm.getPointer(sdt);
            if (f.getParameterCount() == 0) {
                // No committed parameter (no analysis-time prototype): declare `this` only and mark
                // the function varargs, so that further register parameters stay visible (in_r5...)
                // instead of being hidden by a locked prototype. The return type is left undefined.
                try {
                    f.replaceParameters(Function.FunctionUpdateType.DYNAMIC_STORAGE_ALL_PARAMS, true,
                        SourceType.IMPORTED, new ParameterImpl("this", ptr, currentProgram));
                    f.setVarArgs(true);
                    f.setCallingConvention(currentProgram.getCompilerSpec().getDefaultCallingConvention().getName());
                    thisNoParam++;
                    thisTyped++;
                    thisByStruct.merge(st, 1, Integer::sum);
                }
                catch (Exception e) {
                    thisSkipped++;
                    printerr("ApplyTypes: this non type pour " + f.getName() + ": " + e.getMessage());
                }
                continue;
            }
            Parameter p0 = f.getParameter(0);
            if (p0.getDataType().isEquivalent(ptr) && "this".equals(p0.getName())) {
                thisTyped++;
                thisByStruct.merge(st, 1, Integer::sum);
                continue;
            }
            try {
                p0.setDataType(ptr, SourceType.IMPORTED);
                p0.setName("this", SourceType.IMPORTED);
                thisTyped++;
                thisByStruct.merge(st, 1, Integer::sum);
            }
            catch (Exception e) {
                thisSkipped++;
                printerr("ApplyTypes: this non type pour " + f.getName() + ": " + e.getMessage());
            }
        }
        println(String.format("ApplyTypes: this type sur %d methodes (%s), dont %d declarees (this, ...) "
            + "faute de prototype existant; %d echecs", thisTyped, thisByStruct, thisNoParam, thisSkipped));
        println(String.format("ApplyTypes: %d appliques, %d ignores (%d sans fonction, %d illisibles, "
            + "%d echecs)", applied + thisTyped, noFunc + parseFail + applyFail + thisSkipped, noFunc,
            parseFail, applyFail + thisSkipped));
    }

    static String category(String name) {
        if (name.startsWith("sub6x")) return "sub6x";
        if (name.startsWith("cmd_")) return "cmd";
        if (name.startsWith("qop_")) return "qop";
        return "method";
    }

    void addPlate(Function f, String line) {
        Address a = f.getEntryPoint();
        String cur = getPlateComment(a);
        if (cur == null) cur = "";
        if (cur.contains(line)) return;
        setPlateComment(a, cur.isEmpty() ? line : cur + "\n" + line);
    }
}
