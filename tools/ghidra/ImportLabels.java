// Import "ADDRESS NAME [function|label]" lines (see gen-dcv2-labels.py) into the
// current program: disassembles + creates a function for "function" entries,
// and applies the name as a primary user symbol.
//
// Headless usage:
//   analyzeHeadless <projdir> <proj> -process pso-ram.bin -noanalysis \
//     -scriptPath scripts/ghidra -postScript ImportLabels.java data/ghidra/dcv2-labels.txt
//@category PSO

import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.SourceType;
import ghidra.program.model.symbol.Symbol;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

public class ImportLabels extends GhidraScript {
    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        List<String> lines = Files.readAllLines(Path.of(args[0]));
        int funcs = 0, labels = 0, failed = 0;
        for (String line : lines) {
            line = line.trim();
            if (line.isEmpty() || line.startsWith("#")) continue;
            String[] p = line.split("\\s+");
            Address a = toAddr(Long.parseLong(p[0], 16));
            String name = p[1];
            boolean isFunc = p.length > 2 && p[2].equals("function");
            try {
                if (isFunc) {
                    if (getInstructionAt(a) == null) {
                        new DisassembleCommand(a, null, true).applyTo(currentProgram, monitor);
                    }
                    Function f = getFunctionAt(a);
                    if (f == null) f = createFunction(a, name);
                    if (f != null) {
                        f.setName(name, SourceType.USER_DEFINED);
                        funcs++;
                        continue;
                    }
                }
                Symbol s = createLabel(a, name, true, SourceType.USER_DEFINED);
                if (s != null) labels++;
            } catch (Exception e) {
                failed++;
                println("FAIL " + p[0] + " " + name + ": " + e.getMessage());
            }
        }
        println(String.format("ImportLabels: %d functions, %d labels, %d failed", funcs, labels, failed));
    }
}
