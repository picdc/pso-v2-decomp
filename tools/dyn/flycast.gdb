# gdb -q -x tools/dyn/flycast.gdb   (Flycast running, Settings > Advanced > GDB Server on)
set architecture sh4
set endian little
set pagination off
set confirm off
target remote localhost:3263
source tools/dyn/pso_gdb.py
