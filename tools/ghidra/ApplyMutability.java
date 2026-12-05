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
// Phase 116 (docs/220): second call, `writable`, after ApplyGlobals/ApplyDataTables (they recreate
// the named data and clear their settings). Data of an initialized READ-ONLY block (sdk_text: SDK
// variables that keep one value in every dump, so memory_map.py leaves them in the r-x block) that a
// `store` row of data-writes.csv writes get the WRITABLE mutability: the decompiler then reads them
// instead of folding the dump value (njCnkDirectTextureD8 8C3CFEF8 lost ~360 bytes behind
// `_nj_direct_culling_mode_ == 0x8000000`). Guards: the address is not inside an instruction, and one
// of the stores listed in the note is an instruction inside a function (data_writes.py decodes the
// blocks linearly: a store "decoded" in data is not evidence). A written address without defined
// data gets an undefined datum of the store size.
//
// Phase 117 (specs/116-decomp-warnings-2 US1, docs/221 §2): third call, `volatile`, with
// symbols/volatile.csv (tools/volatile_vars.py), after the `writable` call. Project rule on volatile:
// hardware registers and variables shared with an interrupt.
//   - hardware registers: every defined datum of an uninitialized volatile block (MMIO, created by
//     DreamcastRE.java) whose mutability is CONSTANT gets VOLATILE. DreamcastRE marks CONSTANT the
//     registers whose references are all reads; the decompiler then takes the register for read-only
//     memory: two reads of it are one value, and a wait on a status bit becomes `do {} while (true)`
//     (syTmrInt1SetEx 8C37B698 on TCR1 0xFFD8001C), its writes print "Read-only address is written";
//   - RAM variables: every row of volatile.csv (a word read by a busy-wait loop) gets VOLATILE on the
//     datum that holds it (an undefined datum of the row size is created when there is none), if one
//     of the loops listed in the note is an instruction inside a function. kmi_vblank_count 8C5B90DC:
//     kmiWaitVlank 8C3C359C, kmChangeDisplayFilterMode 8C3C3940 and _kmStopDisplayFrameBuffer 8C3C3B20
//     lost their exit and the code after the wait.
//
// Headless (tools/rebuild.sh, step 4), right after DreamcastRE.java:
//   -postScript DreamcastRE.java
//   -postScript ApplyMutability.java <repo>/symbols/data-writes.csv
// and after ApplyDataTables.java:
//   -postScript ApplyMutability.java <repo>/symbols/data-writes.csv writable
//   -postScript ApplyMutability.java <repo>/symbols/volatile.csv volatile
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
        List<String> lines = Files.readAllLines(Path.of(args[0]));
        if (args.length > 1 && args[1].equals("writable")) {
            writable(lines);
            return;
        }
        if (args.length > 1 && args[1].equals("volatile")) {
            volatileData(lines);
            return;
        }
        List<Row> rows = new ArrayList<>();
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

    /** Phase 116: WRITABLE mutability for the data of read-only blocks written by a store row. */
    private void writable(List<String> lines) throws Exception {
        String[] head = lines.get(0).split(",");
        int iStart = -1, iSize = -1, iKind = -1, iNote = -1;
        for (int i = 0; i < head.length; i++) {
            if (head[i].equals("start")) iStart = i;
            if (head[i].equals("size")) iSize = i;
            if (head[i].equals("kind")) iKind = i;
            if (head[i].equals("note")) iNote = i;
        }
        int rowsRo = 0, set = 0, created = 0, noFunction = 0, inCode = 0, already = 0;
        for (String line : lines.subList(1, lines.size())) {
            if (line.isBlank()) continue;
            String[] f = line.split(",", -1);
            if (!f[iKind].equals("store")) continue;
            Address a = toAddr(Long.parseLong(f[iStart], 16));
            MemoryBlock b = currentProgram.getMemory().getBlock(a);
            if (b == null || !b.isInitialized() || b.isWrite()) continue;
            rowsRo++;
            if (getInstructionContaining(a) != null) {
                inCode++;
                continue;
            }
            boolean byCode = false;
            for (String w : f[iNote].split(" ")) {
                if (!w.matches("[0-9A-F]{8}")) continue;
                Address pc = toAddr(Long.parseLong(w, 16));
                if (getInstructionAt(pc) != null && getFunctionContaining(pc) != null) byCode = true;
            }
            if (!byCode) {
                noFunction++;
                continue;
            }
            Data d = getDataContaining(a);
            if (d == null) {
                int size = Integer.parseInt(f[iSize]);
                ghidra.program.model.data.DataType t = size == 1 ? ghidra.program.model.data.Undefined1DataType.dataType
                    : size == 2 ? ghidra.program.model.data.Undefined2DataType.dataType
                    : ghidra.program.model.data.Undefined4DataType.dataType;
                try {
                    d = createData(a, t);
                    created++;
                }
                catch (Exception e) {
                    printerr("ApplyMutability(writable): no datum at " + a + ": " + e.getMessage());
                    continue;
                }
            }
            if (MutabilitySettingsDefinition.DEF.getChoice(d) == MutabilitySettingsDefinition.WRITABLE) {
                already++;
                continue;
            }
            MutabilitySettingsDefinition.DEF.setChoice(d, MutabilitySettingsDefinition.WRITABLE);
            set++;
        }
        println(String.format("ApplyMutability(writable): %d store rows in read-only blocks; WRITABLE %d "
            + "(data created %d, already %d); skipped: inside an instruction %d, no store in a function %d",
            rowsRo, set, created, already, inCode, noFunction));
    }

    /** Phase 117: VOLATILE mutability for the MMIO registers marked CONSTANT and the polled RAM words. */
    private void volatileData(List<String> lines) throws Exception {
        int regs = 0;
        Map<String, Integer> byBlock = new TreeMap<>();
        for (MemoryBlock b : currentProgram.getMemory().getBlocks()) {
            if (b.isInitialized() || !b.isVolatile()) continue;
            DataIterator it = currentProgram.getListing().getDefinedData(
                new ghidra.program.model.address.AddressSet(b.getStart(), b.getEnd()), true);
            while (it.hasNext()) {
                Data d = it.next();
                if (MutabilitySettingsDefinition.DEF.getChoice(d) != MutabilitySettingsDefinition.CONSTANT) continue;
                MutabilitySettingsDefinition.DEF.setChoice(d, MutabilitySettingsDefinition.VOLATILE);
                regs++;
                byBlock.merge(b.getName(), 1, Integer::sum);
            }
        }
        String[] head = lines.get(0).split(",");
        int iStart = -1, iSize = -1, iNote = -1;
        for (int i = 0; i < head.length; i++) {
            if (head[i].equals("start")) iStart = i;
            if (head[i].equals("size")) iSize = i;
            if (head[i].equals("note")) iNote = i;
        }
        int rows = 0, set = 0, created = 0, noFunction = 0, notRam = 0;
        for (String line : lines.subList(1, lines.size())) {
            if (line.isBlank()) continue;
            String[] f = line.split(",", -1);
            rows++;
            Address a = toAddr(Long.parseLong(f[iStart], 16));
            MemoryBlock b = currentProgram.getMemory().getBlock(a);
            if (b == null || !b.isInitialized() || !b.isWrite() || getInstructionContaining(a) != null) {
                notRam++;
                continue;
            }
            boolean byCode = false;
            for (String w : f[iNote].split(" ")) {
                if (!w.matches("[0-9A-F]{8}")) continue;
                Address pc = toAddr(Long.parseLong(w, 16));
                if (getInstructionAt(pc) != null && getFunctionContaining(pc) != null) byCode = true;
            }
            if (!byCode) {
                noFunction++;
                continue;
            }
            Data d = getDataContaining(a);
            if (d == null) {
                int size = Integer.parseInt(f[iSize]);
                ghidra.program.model.data.DataType t = size == 1 ? ghidra.program.model.data.Undefined1DataType.dataType
                    : size == 2 ? ghidra.program.model.data.Undefined2DataType.dataType
                    : ghidra.program.model.data.Undefined4DataType.dataType;
                d = createData(a, t);
                created++;
            }
            MutabilitySettingsDefinition.DEF.setChoice(d, MutabilitySettingsDefinition.VOLATILE);
            set++;
        }
        StringBuilder sb = new StringBuilder();
        for (Map.Entry<String, Integer> e : byBlock.entrySet()) {
            sb.append(sb.length() == 0 ? "" : ", ").append(e.getKey()).append(' ').append(e.getValue());
        }
        println(String.format("ApplyMutability(volatile): MMIO registers CONSTANT -> VOLATILE %d (%s); "
            + "polled RAM rows %d: VOLATILE %d (data created %d); skipped: not writable RAM %d, no loop in a function %d",
            regs, sb.length() == 0 ? "none" : sb, rows, set, created, notRam, noFunction));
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
