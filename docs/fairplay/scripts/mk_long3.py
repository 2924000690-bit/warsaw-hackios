#!/usr/bin/env python3
"""mk_long3: 26.7.3 offset port + file-based logging (stdout of bg process is not captured)."""
import re, os
src = open("/mnt/d/2/doubao/warsaw/ref/nx789j-hakios-ios26-main/scripts/fairplay/prepare_arm64e_relay.py", encoding="utf-8").read()
m = re.search(r"WAIT_M = r'''(.*?)'''", src, re.S)
body = m.group(1)

def rep(old, new, cnt=1):
    global body
    assert body.count(old) == cnt, (old[:60], body.count(old))
    body = body.replace(old, new)

rep("alarm(300);", "alarm(7200);")
rep("i < 2400;", "i < 72000;")

# 26.7.3 addresses
rep("0x4f0f8", "0x4f3e4")     # sd_load
rep("0x2ef24", "0x44bf8")     # amp_load
rep("0x4f270", "0x4f564")     # sd_ctx
rep("0x805b0", "0xac0a0")     # sd_kbsync
rep("0xde18dc", "0xbe7068")   # fairplayd LC_MAIN entry

rep("typedef int (*loader_t)(const char *);", "typedef int (*loader_t)(const char *, int);")

rep("        fpfree_t sd_free   = (fpfree_t)ptrauth_sign_unauthenticated((void *)(sd_base + 0x4f444), ptrauth_key_asia, 0);\n", "")
rep("            sd_free(kb2);\n", "")
rep("(amp_base + 0xbcfc0)", "(0)")
rep("(amp_base + 0xd11d0)", "(0)")
rep("            int rc_dv = amp_impdv(gctx, dv.bytes, (uint32_t)dv.length);",
    "            int rc_dv = amp_impdv ? amp_impdv(gctx, dv.bytes, (uint32_t)dv.length) : -999;")
rep("            int rc_ik = amp_impkb(gctx, kb.bytes, (uint32_t)kb.length);",
    "            int rc_ik = amp_impkb ? amp_impkb(gctx, kb.bytes, (uint32_t)kb.length) : -999;")

rep('        sd_load("/tmp/fp_test/CoreFP.framework/Versions/A/CoreFP");\n        amp_load("/tmp/fp_test/CoreFP.framework/Versions/A/CoreFP");\n',
    '        int sdrc = sd_load("/tmp/fp_test/CoreFP.framework/Versions/A/CoreFP", 0xA);\n'
    '        LOG("sd_load rc=%d\\n", sdrc);\n'
    '        int amprc = amp_load("/tmp/fp_test/CoreFP.framework/Versions/A/CoreFP", 0xA);\n'
    '        LOG("amp_load rc=%d\\n", amprc);\n')

# ---- logging infra ----
rep("#include <mach-o/dyld.h>\n", """#include <mach-o/dyld.h>
#include <stdarg.h>
static void LOG(const char *fmt, ...) {
    int fd = open("/tmp/fp_test/run.log", O_WRONLY | O_CREAT | O_APPEND, 0644);
    if (fd < 0) return;
    char b[512];
    va_list ap; va_start(ap, fmt);
    int n = vsnprintf(b, sizeof b, fmt, ap);
    va_end(ap);
    if (n > 0) write(fd, b, (size_t)(n > (int)sizeof b ? (int)sizeof b : n));
    close(fd);
}
""")
body = re.sub(r"(?<![A-Za-z_])printf\(", "LOG(", body)

rep("    alarm(7200);\n", '    alarm(7200);\n    LOG("== main enter pid=%d\\n", getpid());\n')
rep("    sleep(5);\n    return 0;\n}", "    sleep(5);\n    pthread_join(wtid, NULL);\n    return 0;\n}")
rep('''    dlopen("/tmp/fp_test/libfpdstub.dylib", RTLD_NOW | RTLD_GLOBAL);
    void *h_fpd = dlopen("/tmp/fp_test/fairplayd_ios_bypass.bundle", RTLD_NOW | RTLD_LOCAL);
    if (!h_fpd) { LOG("dlopen fpd err: %s\\n", dlerror()); return 1; }
    uintptr_t fpd_base = find_base("fairplayd_ios_bypass.bundle");
''', '''    dlopen("/tmp/fp_test/libfpdstub.dylib", RTLD_NOW | RTLD_GLOBAL);
    void *h_fpd = dlopen("/tmp/fp_test/fairplayd_ios_bypass.bundle", RTLD_NOW | RTLD_LOCAL);
    LOG("h_fpd=%p\\n", h_fpd);
    if (!h_fpd) { LOG("dlopen fpd err: %s\\n", dlerror()); return 1; }
    uintptr_t fpd_base = find_base("fairplayd_ios_bypass.bundle");
    LOG("fpd_base=%p\\n", (void *)fpd_base);
''')
rep("    pthread_create(&wtid, &attr, worker_thread, NULL);\n",
    '    int prc = pthread_create(&wtid, &attr, worker_thread, NULL);\n    LOG("worker created rc=%d\\n", prc);\n')
rep("    fpd_main(1, argv, envp, envp);\n",
    '    LOG("calling fpd_main=%p\\n", (void *)fpd_main);\n    int frc = fpd_main(1, argv, envp, envp);\n    LOG("fpd_main returned rc=%d\\n", frc);\n')
rep('        uint64_t dsid = strtoull(dsid_s, NULL, 10);\n',
    '        uint64_t dsid = strtoull(dsid_s, NULL, 10);\n        LOG("worker start dsid=%llu mac=%s\\n", (unsigned long long)dsid, mh);\n')
rep('        for (int i = 0; i < 40 && !(is_ready && is_ready()); i++) usleep(100000);\n        usleep(400000);\n',
    '        for (int i = 0; i < 40 && !(is_ready && is_ready()); i++) usleep(100000);\n        usleep(400000);\n        LOG("is_ready=%d\\n", is_ready ? is_ready() : -1);\n')
# extra macOS-only symbols via flat namespace: preload libfix globally
rep('''        dlopen("/tmp/fp_test/libmacstub_sd.dylib", RTLD_NOW | RTLD_GLOBAL);
        void *h_sd = dlopen("/tmp/fp_test/storedownloadd_ios.bundle", RTLD_NOW | RTLD_LOCAL);
        dlopen("/tmp/fp_test/libmacstub_amp.dylib", RTLD_NOW | RTLD_GLOBAL);
        void *h_amp = dlopen("/tmp/fp_test/AMPLibraryAgent_ios.bundle", RTLD_NOW | RTLD_LOCAL);
        if (!h_sd || !h_amp) _exit(11);
''', '''        dlopen("/tmp/fp_test/libfix.dylib", RTLD_NOW | RTLD_GLOBAL);
        dlopen("/tmp/fp_test/libmacstub_sd.dylib", RTLD_NOW | RTLD_GLOBAL);
        void *h_sd = dlopen("/tmp/fp_test/storedownloadd_ios.bundle", RTLD_NOW | RTLD_LOCAL);
        LOG("h_sd=%p err=%s\\n", h_sd, h_sd ? "-" : dlerror());
        dlopen("/tmp/fp_test/libmacstub_amp.dylib", RTLD_NOW | RTLD_GLOBAL);
        void *h_amp = dlopen("/tmp/fp_test/AMPLibraryAgent_ios.bundle", RTLD_NOW | RTLD_LOCAL);
        LOG("h_amp=%p err=%s\\n", h_amp, h_amp ? "-" : dlerror());
        if (!h_sd || !h_amp) _exit(11);
''')
rep('        LOG("amp_load rc=%d\\n", amprc);\n',
    '        LOG("amp_load rc=%d\\n", amprc);\n' + '''        {
            void *hc = dlopen("/tmp/fp_test/CoreFP.framework/Versions/A/CoreFP", RTLD_NOW | RTLD_GLOBAL);
            LOG("probe dlopen CoreFP h=%p err=%s\\n", hc, hc ? "-" : dlerror());
            if (hc) {
                const char *nm5[5] = {"WIn9UJ86JKdV4dM", "X46O5IeS", "YlCJ3lg", "lxpgvVMLd0S7uRl", "dku592fbFAj"};
                for (int k = 0; k < 5; k++) LOG("probe dlsym %s = %p\\n", nm5[k], dlsym(hc, nm5[k]));
            }
        }
''')
rep('        uintptr_t amp_base = find_base("AMPLibraryAgent_ios.bundle");\n',
    '        uintptr_t amp_base = find_base("AMPLibraryAgent_ios.bundle");\n        LOG("sd_base=%p amp_base=%p\\n", (void *)sd_base, (void *)amp_base);\n')

# ---- PC sampler for main thread during fpd_main ----
SAMPLER = r'''
#include <mach/thread_act.h>
static volatile int g_sampler_stop = 0;
static mach_port_t g_main_tid = 0;
static uintptr_t g_samples[1 << 20];
static volatile int g_nsamples = 0;
static void *sampler_thread(void *arg) {
    (void)arg;
    while (!g_sampler_stop) {
        arm_thread_state64_t st; mach_msg_type_number_t cnt = ARM_THREAD_STATE64_COUNT;
        if (thread_get_state(g_main_tid, ARM_THREAD_STATE64, (thread_state_t)&st, &cnt) == KERN_SUCCESS) {
            int i = g_nsamples;
            if (i < (1 << 20)) { g_samples[i] = (uintptr_t)arm_thread_state64_get_pc(st); g_nsamples = i + 1; }
        }
    }
    return NULL;
}
static int cmp_pc(const void *a, const void *b) { uintptr_t x = *(const uintptr_t *)a, y = *(const uintptr_t *)b; return (x > y) - (x < y); }
'''
rep("int main(void) {", SAMPLER + "\nint main(void) {")
old_call = '    LOG("calling fpd_main=%p\\n", (void *)fpd_main);\n    int frc = fpd_main(1, argv, envp, envp);\n    LOG("fpd_main returned rc=%d\\n", frc);\n'
new_call = r'''    g_main_tid = pthread_mach_thread_np(pthread_self());
    pthread_t stid; pthread_create(&stid, NULL, sampler_thread, NULL);
    LOG("calling fpd_main=%p\n", (void *)fpd_main);
    int frc = fpd_main(1, argv, envp, envp);
    g_sampler_stop = 1;
    LOG("fpd_main returned rc=%d nsamples=%d\n", frc, g_nsamples);
    { int fd = open("/tmp/fp_test/trace.bin", O_WRONLY | O_CREAT | O_TRUNC, 0644); if (fd >= 0) { write(fd, g_samples, (size_t)g_nsamples * sizeof(uintptr_t)); close(fd); } }
    qsort(g_samples, g_nsamples, sizeof(uintptr_t), cmp_pc);
    for (int i = 0; i < g_nsamples && i < 400; ) { int j = i; while (j < g_nsamples && g_samples[j] == g_samples[i]) j++; LOG("S off=0x%lx cnt=%d\n", (unsigned long)(g_samples[i] - fpd_base), j - i); i = j; }
'''
assert body.count(old_call) == 1
body = body.replace(old_call, new_call)

os.makedirs("/root/fpwork2", exist_ok=True)
open("/root/fpwork2/e2e_long.m", "w").write(body)
print("wrote /root/fpwork2/e2e_long.m", len(body))
for kw in ("0x4f3e4", "0x44bf8", "0x4f564", "0xac0a0", "0xbe7068", "LOG(", "h_sd="):
    print("ok", kw, kw in body)