// Normal mutability back for the RAM variables that DreamcastRE.java marked CONSTANT (phase 115,
// specs/114-mutability-1, docs/219).
//
// DreamcastRE.java (dc-re-ghidra, markReadOnlyAsConstant) gives the CONSTANT mutability to every
// datum whose references are all reads. The decompiler then reads the value of the RAM image (a dump,
// not an initial value) in place of the variable. A variable written only by base + offset, by a copy
// loop or by a callee has no write reference: TLobbyBall_render 8C24154C lost its switch (index read
// as 0, docs/218 §3, docs/45 P1.25).
//
// Rule, for every defined datum of CONSTANT mutability in an initialized writable block:
//   - block game_data (rodata and data mixed): normal mutability if the datum overlaps a row of
//     symbols/data-writes.csv (tools/data_writes.py: stores seen in the code, stores with an unknown
//     index, words that differ between the dumps or from the disc image); otherwise the datum stays
//     CONSTANT (a table, a float, a string read only: the decompiler keeps folding its value);
//   - any other writable block (data_bss, sdk_text_var*, system): normal mutability, without a list
//     (.bss, carved SDK words that differ between dumps, IP.BIN area and vectors);
//   - in every block, a literal of a pool stays CONSTANT: a datum whose references all come from
//     PC-relative loads of code (mov.l @(disp,PC) / mov.w @(disp,PC) whose computed address is the
//     datum). It is a constant of the code that reads it (IP.BIN bootstrap 8C008490 in `system`:
//     masks, MMIO addresses, the callee 8C008C40), not a variable.
// Read-only blocks (code, vtables) and uninitialized blocks (MMIO, volatile) are not touched.
// The setting is cleared (default = normal), not set to another value.
//
// Prints "ApplyMutability: ..." with the counts per block and per kind of evidence.
// Idempotent. Never creates, deletes or retypes data.
//
// Headless (tools/rebuild.sh, step 4), right after DreamcastRE.java:
//   -postScript DreamcastRE.java
//   -postScript ApplyMutability.java <repo>/symbols/data-writes.csv
//@category PSO

import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.data.MutabilitySettingsDefinition;
import ghidra.program.model.listing.Data;
import ghidra.program.model.listing.DataIterator;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.symbol.Reference;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

public class ApplyMutability extends GhidraScript {
    private static final String SORTED_BLOCK = "game_data";

    private static final class Row {
        final long start, end;
        final String kind;

        Row(long start, long end, String kind) {
            this.start = start;
            this.end = end;
            this.kind = kind;
        }
    }

    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 1) {
            printerr("ApplyMutability: usage: ApplyMutability.java <data-writes.csv>");
            return;
        }
        List<Row> rows = new ArrayList<>();
        List<String> lines = Files.readAllLines(Path.of(args[0]));
        String[] head = lines.get(0).split(",");
        int iStart = -1, iSize = -1, iKind = -1;
        for (int i = 0; i < head.length; i++) {
            if (head[i].equals("start")) iStart = i;
            if (head[i].equals("size")) iSize = i;
            if (head[i].equals("kind")) iKind = i;
        }
        for (String line : lines.subList(1, lines.size())) {
            if (line.isBlank()) continue;
            String[] f = line.split(",", -1);
            long s = Long.parseLong(f[iStart], 16);
            rows.add(new Row(s, s + Long.parseLong(f[iSize]), f[iKind]));
        }
        rows.sort((a, b) -> Long.compare(a.start, b.start));
        long maxLen = 0;
        for (Row r : rows) maxLen = Math.max(maxLen, r.end - r.start);

        Map<String, Integer> reset = new TreeMap<>();   // per block (sdk_text_var* grouped)
        Map<String, Integer> byKind = new TreeMap<>();  // game_data: per evidence (first row)
        Map<String, Integer> pool = new TreeMap<>();    // pool literals kept, per block
        int kept = 0, seen = 0;
        DataIterator it = currentProgram.getListing().getDefinedData(true);
        while (it.hasNext()) {
            monitor.checkCancelled();
            Data d = it.next();
            if (MutabilitySettingsDefinition.DEF.getChoice(d) != MutabilitySettingsDefinition.CONSTANT) continue;
            Address a = d.getAddress();
            MemoryBlock b = currentProgram.getMemory().getBlock(a);
            if (b == null || !b.isInitialized() || !b.isWrite()) continue;
            seen++;
            String name = b.getName().replaceAll("_var[0-9]+$", "_var*");
            if (poolLiteral(d)) {
                pool.merge(name, 1, Integer::sum);
                continue;
            }
            if (name.equals(SORTED_BLOCK)) {
                long s = a.getOffset(), e = s + d.getLength();
                String kinds = null;
                for (Row r : rows) {
                    if (r.start >= e) break;
                    if (r.end <= s || r.start + maxLen < s) continue;
                    kinds = kinds == null ? r.kind : (kinds.contains(r.kind) ? kinds : kinds + "+" + r.kind);
                }
                if (kinds == null) {
                    kept++;
                    continue;
                }
                byKind.merge(kinds, 1, Integer::sum);
            }
            MutabilitySettingsDefinition.DEF.clear(d);
            reset.merge(name, 1, Integer::sum);
        }
        StringBuilder sb = new StringBuilder();
        for (Map.Entry<String, Integer> e : reset.entrySet()) {
            sb.append(sb.length() == 0 ? "" : ", ").append(e.getKey()).append(' ').append(e.getValue());
        }
        StringBuilder kb = new StringBuilder();
        for (Map.Entry<String, Integer> e : byKind.entrySet()) {
            kb.append(kb.length() == 0 ? "" : ", ").append(e.getKey()).append(' ').append(e.getValue());
        }
        StringBuilder pb = new StringBuilder();
        for (Map.Entry<String, Integer> e : pool.entrySet()) {
            pb.append(pb.length() == 0 ? "" : ", ").append(e.getKey()).append(' ').append(e.getValue());
        }
        println(String.format("ApplyMutability: %d CONSTANT data in writable blocks; normal again: %s; "
            + "pool literals kept CONSTANT: %s; %s kept CONSTANT %d (read only); %s evidence: %s; rows %d",
            seen, sb.length() == 0 ? "none" : sb, pb.length() == 0 ? "none" : pb, SORTED_BLOCK, kept,
            SORTED_BLOCK, kb.length() == 0 ? "none" : kb, rows.size()));
    }

    /** Every reference to the datum is a PC-relative load (mov.l/mov.w @(disp,PC)) of it. */
    private boolean poolLiteral(Data d) throws Exception {
        long a = d.getAddress().getOffset();
        int n = 0;
        for (Reference r : getReferencesTo(d.getAddress())) {
            Address from = r.getFromAddress();
            if (getInstructionAt(from) == null) return false;
            int op = (getByte(from) & 0xFF) | ((getByte(from.add(1)) & 0xFF) << 8);
            long pc = from.getOffset();
            boolean lit = ((op >> 12) == 0xD && ((pc & ~3L) + 4 + (op & 0xFF) * 4L) == a)
                || ((op >> 12) == 0x9 && (pc + 4 + (op & 0xFF) * 2L) == a);
            if (!lit) return false;
            n++;
        }
        return n > 0;
    }
}
