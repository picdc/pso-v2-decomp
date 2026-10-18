// Phase 14 US1 (docs/62-fpscr-render.md, docs/45 P6.1): tell the decompiler that a call keeps
// the FPU mode bits FPSCR.SZ, FPSCR.PR and FPSCR.FR.
//
// Without it, every fmov after a call is decompiled twice (if (cVarN == '\0') <32 bits> else
// <64 bits>): the default model of SuperH4_le.cspec (__stdcall) does not list the FPSCR bits as
// unaffected, so after a jsr the decompiler no longer knows that SZ = 0.
//
//  1. Program spec extension (SpecExtension, stored in the program, FR-008: never by hand): the
//     prototype model "__mw_fpscr" = the <default_proto> of the language's .cspec file (same
//     inputs, outputs, killed registers; read from Ghidra's file, not copied by hand) renamed, plus
//     FPSCR_SZ, FPSCR_PR, FPSCR_FR in <unaffected>. Re-running with the same document is a no-op;
//     a different document replaces it.
//  2. Every function gets this model, except:
//       - the functions of <fpscr-safety.csv> (tools/ghidra/fpscr_safety.py) whose verdict is not
//         "restores" (they return in another mode, or call such a function: docs/62 §2);
//       - any function whose body writes the mode (fschg, frchg, lds Rm,FPSCR, lds.l @Rm+,FPSCR)
//         and is not proved "restores" by the CSV (e.g. a function added after the CSV was made);
//       - thunks and external functions.
//     Those keep (or get back) the default model.
//  3. Signatures are checked: the parameter list (names, types, storage), the return type, the
//     varargs flag and the custom-storage flag must be identical before and after the change
//     (docs/60: the variadic storage of ApplyTypes must survive). A difference is reported and the
//     function is put back on its previous model.
//
// Not covered: an indirect call (virtual method, function pointer) has no callee model; the
// decompiler uses the default one there, so the double branches stay after such a call
// (docs/62 §5: setting the decompiler's "evaluation model for called functions" to __mw_fpscr
// removes them but misplaces float arguments in ~450 functions; not kept).
//
// Headless (read-write, after ApplyTypes/ApplyGlobals/ApplyDataTables):
//   -postScript ApplyFpscrConvention.java <repo>/symbols/fpscr-safety.csv
//@category PSO

import ghidra.app.script.GhidraScript;
import ghidra.program.database.SpecExtension;
import ghidra.program.model.address.AddressSetView;
import ghidra.program.model.lang.CompilerSpec;
import ghidra.program.model.lang.PrototypeModel;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Parameter;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;

public class ApplyFpscrConvention extends GhidraScript {
    static final String MODEL = "__mw_fpscr";
    static final String[] KEPT = {"FPSCR_SZ", "FPSCR_PR", "FPSCR_FR"};

    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 1) {
            printerr("usage: ApplyFpscrConvention.java <fpscr-safety.csv>");
            return;
        }
        // ------------------------------------------------------------ verdicts of fpscr_safety.py
        Map<Long, String> verdict = new HashMap<>();
        List<String> lines = Files.readAllLines(Path.of(args[0]));
        for (String l : lines.subList(1, lines.size())) {
            if (l.isBlank()) continue;
            String[] c = l.split(",", -1);
            verdict.put(Long.parseLong(c[0], 16), c[1]);
        }

        // ------------------------------------------------------------ 1. the prototype model
        CompilerSpec cspec = currentProgram.getCompilerSpec();
        PrototypeModel def = cspec.getDefaultCallingConvention();
        // The <default_proto> of the language's .cspec file, as written there (register names,
        // no <returnaddress/>: PrototypeModel.encode() writes an empty one that the grammar rejects).
        String xml;
        try {
            ghidra.app.plugin.processors.sleigh.SleighCompilerSpecDescription d = null;
            for (ghidra.program.model.lang.CompilerSpecDescription c
                    : currentProgram.getLanguage().getCompatibleCompilerSpecDescriptions()) {
                if (c.getCompilerSpecID().equals(cspec.getCompilerSpecID())) {
                    d = (ghidra.app.plugin.processors.sleigh.SleighCompilerSpecDescription) c;
                }
            }
            if (d == null) throw new IllegalStateException("description de " + cspec.getCompilerSpecID());
            String text = new String(d.getFile().getInputStream().readAllBytes(),
                java.nio.charset.StandardCharsets.UTF_8);
            java.util.regex.Matcher m = java.util.regex.Pattern
                .compile("<default_proto>\\s*(<prototype\\b.*?</prototype>)\\s*</default_proto>",
                    java.util.regex.Pattern.DOTALL)
                .matcher(text);
            if (!m.find()) throw new IllegalStateException("pas de <default_proto> dans " + d.getFile());
            xml = m.group(1);
        }
        catch (Exception e) {
            printerr("ApplyFpscrConvention: specification du compilateur illisible: " + e);
            return;
        }
        String nameAttr = "name=\"" + def.getName() + "\"";
        if (!xml.contains(nameAttr) || !xml.contains("</unaffected>")) {
            printerr("ApplyFpscrConvention: modele par defaut inattendu: " + xml);
            return;
        }
        StringBuilder regs = new StringBuilder();
        for (String r : KEPT) {
            if (currentProgram.getRegister(r) == null) {
                printerr("ApplyFpscrConvention: registre " + r + " absent");
                return;
            }
            regs.append("  <register name=\"").append(r).append("\"/>\n      ");
        }
        xml = xml.replaceFirst(java.util.regex.Pattern.quote(nameAttr), "name=\"" + MODEL + "\"")
            .replace("</unaffected>", regs + "</unaffected>");
        String old = SpecExtension.getCompilerSpecExtension(currentProgram,
            SpecExtension.Type.PROTOTYPE_MODEL, MODEL);
        if (!xml.equals(old)) {
            new SpecExtension(currentProgram).addReplaceCompilerSpecExtension(xml, monitor);
            println("ApplyFpscrConvention: modele " + MODEL + " " + (old == null ? "ajoute" : "remplace")
                + " (" + def.getName() + " + FPSCR_SZ/PR/FR conserves)");
        }
        else {
            println("ApplyFpscrConvention: modele " + MODEL + " deja present, identique");
        }
        PrototypeModel mw = currentProgram.getCompilerSpec().getCallingConvention(MODEL);
        if (mw == null) {
            printerr("ApplyFpscrConvention: modele " + MODEL + " introuvable apres installation");
            return;
        }

        // ------------------------------------------------------------ 2. functions
        int set = 0, already = 0, excluded = 0, unverified = 0, restoresOk = 0, signatureDiff = 0;
        Map<String, Integer> byVerdict = new TreeMap<>();
        for (Function f : currentProgram.getFunctionManager().getFunctions(true)) {
            monitor.checkCancelled();
            if (f.isThunk() || f.isExternal()) continue;
            long a = f.getEntryPoint().getOffset();
            String v = verdict.get(a);
            boolean writes = writesMode(f.getBody());
            boolean keepDefault;
            if (v != null && !v.equals("restores")) {
                keepDefault = true;
                excluded++;
                byVerdict.merge(v, 1, Integer::sum);
            }
            else if (writes && v == null) {
                keepDefault = true;
                unverified++;
                println("ApplyFpscrConvention: " + f.getName() + " (" + f.getEntryPoint()
                    + ") ecrit le mode sans verdict 'restores': modele par defaut");
            }
            else {
                keepDefault = false;
                if (writes) restoresOk++;
            }
            String want = keepDefault ? def.getName() : MODEL;
            String cur = f.getCallingConventionName();
            if (want.equals(cur)) {
                if (!keepDefault) already++;
                continue;
            }
            if (keepDefault && !MODEL.equals(cur)) continue;   // unknown/default: nothing to undo
            String before = signature(f);
            f.setCallingConvention(want);
            String after = signature(f);
            if (!before.equals(after)) {
                signatureDiff++;
                printerr("ApplyFpscrConvention: signature modifiee " + f.getEntryPoint() + " " + f.getName()
                    + "\n  avant: " + before + "\n  apres: " + after);
                f.setCallingConvention(cur);
                continue;
            }
            if (!keepDefault) set++;
        }
        println(String.format("ApplyFpscrConvention: %s pose sur %d fonctions (%d deja), %d ecrivent le mode "
            + "et le rendent (fpscr_safety: restores); modele par defaut garde pour %d exclues %s et %d "
            + "non verifiees; %d signatures modifiees (annule)", MODEL, set + already, already, restoresOk,
            excluded, byVerdict, unverified, signatureDiff));
    }

    // fschg, frchg, lds Rm,FPSCR, lds.l @Rm+,FPSCR
    boolean writesMode(AddressSetView body) {
        for (Instruction i : currentProgram.getListing().getInstructions(body, true)) {
            String m = i.getMnemonicString().toLowerCase();
            if (m.equals("fschg") || m.equals("frchg")) return true;
            if ((m.equals("lds") || m.equals("lds.l")) && i.getNumOperands() == 2
                && i.getDefaultOperandRepresentation(1).equalsIgnoreCase("FPSCR")) {
                return true;
            }
        }
        return false;
    }

    static String signature(Function f) {
        StringBuilder sb = new StringBuilder();
        sb.append(f.getReturnType().getPathName()).append(" ").append(f.getReturn().getVariableStorage());
        sb.append(" (");
        for (Parameter p : f.getParameters()) {
            sb.append(p.getDataType().getPathName()).append(" ").append(p.getName()).append("@")
                .append(p.getVariableStorage()).append(", ");
        }
        sb.append(f.hasVarArgs() ? "..." : "").append(")");
        sb.append(f.hasCustomVariableStorage() ? " custom" : "");
        sb.append(" src=").append(f.getSignatureSource());
        return sb.toString();
    }
}
