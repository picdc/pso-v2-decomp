// Split the single loaded block into the blocks of symbols/memory-map.csv,
// apply their permissions, and pin the FPU mode bits on executable ranges.
// Must run as a PRE-script (before auto-analysis) — see research.md R1.
//
//  * read-only code/vtables let the decompiler fold literal-pool constants
//    (no more DAT_xxx / PTR_FUN_xxx);
//  * FPSCR_SZ = FPSCR_PR = 0 (the pspec default FPSCR = 0x40001) removes the
//    "if (in_FPSCR_SZ == '\0')" branches around every float access.
//
// Headless: -preScript SetupMemory.java <repo>/symbols/memory-map.csv
//@category PSO

import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.lang.Register;
import ghidra.program.model.listing.ProgramContext;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.mem.MemoryBlock;

import java.math.BigInteger;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

public class SetupMemory extends GhidraScript {
    @Override
    protected void run() throws Exception {
        List<String> lines = Files.readAllLines(Path.of(getScriptArgs()[0]));
        Memory mem = currentProgram.getMemory();
        ProgramContext ctx = currentProgram.getProgramContext();
        Register sz = ctx.getRegister("FPSCR_SZ");
        Register pr = ctx.getRegister("FPSCR_PR");
        int blocks = 0, pinned = 0;
        for (String line : lines.subList(1, lines.size())) {
            String[] c = line.split(",", -1);
            Address start = toAddr(Long.parseLong(c[0], 16));
            Address end = toAddr(Long.parseLong(c[1], 16));  // exclusive
            String name = c[2], perms = c[3];
            MemoryBlock b = mem.getBlock(start);
            if (b == null) { println("no block at " + start); continue; }
            if (!b.getStart().equals(start)) {
                mem.split(b, start);
                b = mem.getBlock(start);
            }
            if (b.getEnd().compareTo(end) >= 0 && !end.equals(b.getEnd().add(1))) {
                mem.split(b, end);
                b = mem.getBlock(start);
            }
            b.setName(name.length() > 0 ? name : b.getName());
            b.setRead(perms.charAt(0) == 'r');
            b.setWrite(perms.charAt(1) == 'w');
            b.setExecute(perms.charAt(2) == 'x');
            blocks++;
            if (perms.charAt(2) == 'x') {
                Address last = end.subtract(1);
                ctx.setValue(sz, start, last, BigInteger.ZERO);
                ctx.setValue(pr, start, last, BigInteger.ZERO);
                pinned++;
            }
        }
        println(String.format("SetupMemory: %d blocks configured, FPSCR_SZ/PR pinned on %d executable blocks",
                blocks, pinned));
    }
}
