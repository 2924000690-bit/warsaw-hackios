#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <dlfcn.h>

typedef struct { uint32_t magic, cputype, cpusubtype, filetype, ncmds, sizeofcmds, flags, reserved; } mh64;
typedef struct { uint32_t cmd, cmdsize; } lc_t;
typedef struct { uint32_t cmd, cmdsize, name_off, timestamp, curver, compatver; } dylib_cmd_t;
typedef struct { uint32_t cmd, cmdsize, dataoff, datasize; } linkedit_t;
typedef struct { uint32_t fixups_version, starts_offset, imports_offset, symbols_offset, imports_count, imports_format, symbols_format; } cfhdr_t;

#define LC_LOAD_DYLIB 0x0c
#define LC_LOAD_WEAK_DYLIB 0x80000018
#define LC_REEXPORT_DYLIB 0x8000001f
#define LC_LAZY_LOAD_DYLIB 0x20
#define LC_LOAD_UPWARD_DYLIB 0x80000023
#define LC_DYLD_CHAINED_FIXUPS 0x80000034

int main(int argc, char **argv) {
    if (argc < 2) return 2;
    FILE *f = fopen(argv[1], "rb");
    if (!f) { return 3; }
    fseek(f, 0, SEEK_END); long sz = ftell(f); fseek(f, 0, SEEK_SET);
    unsigned char *buf = malloc(sz);
    if (fread(buf, 1, sz, f) != (size_t)sz) return 4;
    fclose(f);
    mh64 *h = (mh64 *)buf;
    if (h->magic != 0xfeedfacf) return 5;
    char *dylibs[256]; int nd = 0;
    uint32_t cfo = 0, cfsz = 0;
    uint32_t off = 32;
    for (uint32_t i = 0; i < h->ncmds; i++) {
        lc_t *c = (lc_t *)(buf + off);
        if (c->cmd == LC_LOAD_DYLIB || c->cmd == LC_LOAD_WEAK_DYLIB || c->cmd == LC_REEXPORT_DYLIB || c->cmd == LC_LAZY_LOAD_DYLIB || c->cmd == LC_LOAD_UPWARD_DYLIB) {
            dylib_cmd_t *d = (dylib_cmd_t *)c;
            if (nd < 256) dylibs[nd++] = (char *)(buf + off + d->name_off);
        } else if (c->cmd == LC_DYLD_CHAINED_FIXUPS) {
            linkedit_t *l = (linkedit_t *)c; cfo = l->dataoff; cfsz = l->datasize;
        }
        off += c->cmdsize;
    }
    FILE *out = fopen("/tmp/fp_test/chk.log", "w");
    if (!out) return 6;
    fprintf(out, "== %s dylibs=%d cfo=%u sz=%u\n", argv[1], nd, cfo, cfsz);
    if (!cfo) { fprintf(out, "no chained fixups\n"); fclose(out); return 0; }
    cfhdr_t *cf = (cfhdr_t *)(buf + cfo);
    fprintf(out, "imports=%u fmt=%u\n", cf->imports_count, cf->imports_format);
    int nmiss = 0, ntested = 0;
    for (uint32_t i = 0; i < cf->imports_count; i++) {
        uint32_t w0;
        if (cf->imports_format == 1) w0 = *(uint32_t *)(buf + cfo + cf->imports_offset + i * 4);
        else w0 = *(uint32_t *)(buf + cfo + cf->imports_offset + i * 8);
        uint32_t lo = w0 & 0xff, no = (w0 >> 9) & 0x7fffff;
        const char *sym = (const char *)(buf + cfo + cf->symbols_offset + no);
        if (lo == 0 || lo > (uint32_t)nd) continue;
        const char *path = dylibs[lo - 1];
        if (strncmp(path, "/tmp/fp_test/", 13) == 0 || path[0] == '@') continue;
        ntested++;
        void *hh = dlopen(path, RTLD_LAZY | RTLD_GLOBAL);
        if (!hh) { fprintf(out, "DLFAIL %s : %s (sym %s)\n", path, dlerror(), sym); continue; }
        const char *q = sym[0] == '_' ? sym + 1 : sym;
        void *p = dlsym(hh, q);
        if (!p) { fprintf(out, "MISS %s %s\n", path, sym); nmiss++; }
    }
    fprintf(out, "tested=%d missing=%d\n", ntested, nmiss);
    fclose(out);
    return 0;
}