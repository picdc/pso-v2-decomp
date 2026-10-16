// Export the function list of the program to a CSV and print coverage stats.
//
// Output columns: address,size,name,source
//   source = Ghidra SourceType of the name (DEFAULT = FUN_xxx, ANALYSIS =
//   named by our scripts/heuristics, IMPORTED = SDK signatures, USER_DEFINED =
//   newserv notes or manual RE).
//
// Headless: -postScript ExportFunctions.java <out.csv>
//@category PSO

import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;

import java.io.PrintWriter;
import java.nio.file.Path;
import java.util.Map;
import java.util.TreeMap;

public class ExportFunctions extends GhidraScript {
    @Override
    protected void run() throws Exception {
        Map<String, int[]> stats = new TreeMap<>();
        long totalBytes = 0;
        try (PrintWriter w = new PrintWriter(Path.of(getScriptArgs()[0]).toFile())) {
            w.println("address,size,name,source");
            for (Function f : currentProgram.getFunctionManager().getFunctions(true)) {
                long size = f.getBody().getNumAddresses();
                String src = f.getSymbol().getSource().toString();
                w.printf("%s,%d,%s,%s%n", f.getEntryPoint().toString().toUpperCase(), size, f.getName(), src);
                int[] s = stats.computeIfAbsent(src, k -> new int[2]);
                s[0]++;
                s[1] += size;
                totalBytes += size;
            }
        }
        int total = stats.values().stream().mapToInt(s -> s[0]).sum();
        println(String.format("ExportFunctions: %d functions, %d bytes of code", total, totalBytes));
        for (var e : stats.entrySet()) {
            println(String.format("  %-13s %6d functions (%5.1f%%), %8d bytes (%5.1f%%)", e.getKey(),
                    e.getValue()[0], 100.0 * e.getValue()[0] / total, e.getValue()[1], 100.0 * e.getValue()[1] / totalBytes));
        }
    }
}
