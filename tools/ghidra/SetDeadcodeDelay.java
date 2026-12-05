// Dead-code delay of the decompiler for an address space (phase 117, specs/116-decomp-warnings-2 US4,
// docs/221 §5). In memory only: nothing is written to the program or the project.
//
// The decompiler removes dead code before every space has been heritaged (data flow of the memory
// locations). A RAM store whose address is constant only after propagation (`mov #8,r0 ;
// fmov fr9,@(r0,r4)` with r4 a literal: njSetCamera 8C38B400 writes _nj_camera_matrix_[2]) is
// found late: "Heritage AFTER dead removal". The decompiler restarts once with the delay of the
// space raised by one (ActionRestartGroup, maxrestarts 1) and, when it still happens, prints the C
// of the last round: njSetCamera read _nj_camera_matrix_[2] before the store that sets it, mpdrv_init
// 8C37CE14 tested _mp_Context[0x3f1] before writing it. With the dead-code delay of `ram` at 3 (the
// default is the heritage delay of the space; one restart adds 1), those stores are kept and ordered.
// Measured on every function: docs/221 §5.
//
// The delay is the list `deadCodeDelay` of the compiler spec (BasicCompilerSpec, read from the
// <deadcodedelay> tags of the .cspec, none for SuperH4), sent to the decompiler process when a
// DecompInterface opens the program. Set by reflection on the compiler spec object of the open
// program: every DecompInterface opened later in the same headless process sees it. Call it first.
//
// Headless (tools/rebuild.sh): -postScript SetDeadcodeDelay.java ram 3   (args: space name, delay)
//@category PSO

import generic.stl.Pair;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.AddressSpace;
import ghidra.program.model.lang.BasicCompilerSpec;
import ghidra.program.model.lang.CompilerSpec;

import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.List;

public class SetDeadcodeDelay extends GhidraScript {
    @Override
    protected void run() throws Exception {
        String[] a = getScriptArgs();
        if (a.length < 2 || a.length % 2 != 0) {
            printerr("SetDeadcodeDelay: usage: SetDeadcodeDelay.java <space> <delay> [<space> <delay>...]");
            return;
        }
        CompilerSpec cs = currentProgram.getCompilerSpec();
        if (!(cs instanceof BasicCompilerSpec)) {
            printerr("SetDeadcodeDelay: compiler spec " + cs.getClass().getName() + " is not a BasicCompilerSpec");
            return;
        }
        Field f = BasicCompilerSpec.class.getDeclaredField("deadCodeDelay");
        f.setAccessible(true);
        @SuppressWarnings("unchecked")
        List<Pair<AddressSpace, Integer>> old = (List<Pair<AddressSpace, Integer>>) f.get(cs);
        List<Pair<AddressSpace, Integer>> list = new ArrayList<>();
        if (old != null) list.addAll(old);
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < a.length; i += 2) {
            AddressSpace sp = currentProgram.getAddressFactory().getAddressSpace(a[i]);
            if (sp == null) {
                printerr("SetDeadcodeDelay: no address space " + a[i]);
                return;
            }
            int d = Integer.parseInt(a[i + 1]);
            list.removeIf(p -> p.first.equals(sp));
            list.add(new Pair<>(sp, d));
            sb.append(sb.length() == 0 ? "" : ", ").append(sp.getName()).append(' ').append(d);
        }
        f.set(cs, list);
        println("SetDeadcodeDelay: " + sb + " (compiler spec in memory, this process only)");
    }
}
