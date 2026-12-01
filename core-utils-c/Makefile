# =====================================================================
# ASTERIX OS - Native C Systems Utilities Makefile
# =====================================================================

CC ?= gcc
CFLAGS ?= -O3 -Wall -Wextra -D_GNU_SOURCE
LDFLAGS ?= 
DESTDIR ?= /usr/local/bin

SRCS = src/asterix-sysinfo.c \
       src/asterix-memview.c \
       src/asterix-netprobe.c \
       src/asterix-hasher.c \
       src/asterix-shredder.c \
       src/asterix-rootkit-detect.c \
       src/asterix-syscall-mon.c \
       src/asterix-env-dump.c \
       src/asterix-code-repair.c \
       src/asterix-crypto-core.c \
       src/asterix-packet-engine.c \
       src/asterix-hardware-bridge.c

BINS = bin/asterix-sysinfo \
       bin/asterix-memview \
       bin/asterix-netprobe \
       bin/asterix-hasher \
       bin/asterix-shredder \
       bin/asterix-rootkit-detect \
       bin/asterix-syscall-mon \
       bin/asterix-env-dump \
       bin/asterix-code-repair \
       bin/asterix-crypto-core \
       bin/asterix-packet-engine \
       bin/asterix-hardware-bridge \
       bin/libasterix-hardware-bridge.so

all: directories $(BINS)

directories:
	@mkdir -p bin

bin/asterix-sysinfo: src/asterix-sysinfo.c
	$(CC) $(CFLAGS) $< -o $@ $(LDFLAGS)

bin/asterix-memview: src/asterix-memview.c
	$(CC) $(CFLAGS) $< -o $@ $(LDFLAGS)

bin/asterix-netprobe: src/asterix-netprobe.c
	$(CC) $(CFLAGS) $< -o $@ $(LDFLAGS)

bin/asterix-hasher: src/asterix-hasher.c
	$(CC) $(CFLAGS) $< -o $@ $(LDFLAGS)

bin/asterix-shredder: src/asterix-shredder.c
	$(CC) $(CFLAGS) $< -o $@ $(LDFLAGS)

bin/asterix-rootkit-detect: src/asterix-rootkit-detect.c
	$(CC) $(CFLAGS) $< -o $@ $(LDFLAGS)

bin/asterix-syscall-mon: src/asterix-syscall-mon.c
	$(CC) $(CFLAGS) $< -o $@ $(LDFLAGS)

bin/asterix-env-dump: src/asterix-env-dump.c
	$(CC) $(CFLAGS) $< -o $@ $(LDFLAGS)

bin/asterix-code-repair: src/asterix-code-repair.c
	$(CC) $(CFLAGS) $< -o $@ $(LDFLAGS)

bin/asterix-crypto-core: src/asterix-crypto-core.c
	$(CC) $(CFLAGS) $< -o $@ $(LDFLAGS)

bin/asterix-packet-engine: src/asterix-packet-engine.c
	$(CC) $(CFLAGS) $< -o $@ $(LDFLAGS)

bin/asterix-hardware-bridge: src/asterix-hardware-bridge.c
	$(CC) $(CFLAGS) $< -o $@ $(LDFLAGS)

bin/libasterix-hardware-bridge.so: src/asterix-hardware-bridge.c
	$(CC) $(CFLAGS) -fPIC -shared -DASTERIX_BRIDGE_SHARED $< -o $@ $(LDFLAGS)

install: all
	@mkdir -p $(DESTDIR)
	@cp -f bin/* $(DESTDIR)/
	@chmod 755 $(DESTDIR)/asterix-*
	@echo "[OK] Installed all ASTERIX native C binaries to $(DESTDIR)/"

clean:
	@rm -rf bin
