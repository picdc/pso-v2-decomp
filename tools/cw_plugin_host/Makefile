# Plug-in host for the CodeWarrior for Dreamcast IDE compiler plug-ins (docs/50-toolchain-search.md).
# Needs an i686 mingw-w64 compiler, e.g. llvm-mingw (outside the repository):
#   make -C tools/cw_plugin_host CC=$PWD/tools/external/llvm-mingw/llvm-mingw-20260922-msvcrt-ubuntu-22.04-x86_64/bin/i686-w64-mingw32-clang
# Output (not versioned): build/cw_plugin_host/{cwhost.exe,PluginLib3.dll}
CC ?= i686-w64-mingw32-clang
OUT ?= ../../build/cw_plugin_host
CFLAGS = -O2 -Wall -Wno-unused-parameter

all: $(OUT)/PluginLib3.dll $(OUT)/cwhost.exe

$(OUT)/PluginLib3.dll: pluginlib3.c
	mkdir -p $(OUT)
	$(CC) $(CFLAGS) -shared -o $@ $< -Wl,--kill-at -Wl,--out-implib,$(OUT)/libPluginLib3.a

$(OUT)/cwhost.exe: cwhost.c $(OUT)/PluginLib3.dll
	$(CC) $(CFLAGS) -o $@ $< -L$(OUT) -lPluginLib3

clean:
	rm -f $(OUT)/PluginLib3.dll $(OUT)/cwhost.exe $(OUT)/libPluginLib3.a
.PHONY: all clean
