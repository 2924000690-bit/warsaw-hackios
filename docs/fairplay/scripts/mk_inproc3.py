#!/usr/bin/env python3
import re
src = open("/mnt/d/2/doubao/warsaw/ref/nx789j-hakios-ios26-main/scripts/fairplay/prepare_arm64e_relay.py", encoding="utf-8").read()
m = re.search(r"INPROC_C = r'''(.*?)'''", src, re.S)
body = m.group(1)

def rep(old, new, cnt=1):
    global body
    assert body.count(old) >= 1, old[:50]
    body = body.replace(old, new)

LOGCODE = r'''
static void ILOG(const char *fmt, ...) {
    int fd = open("/tmp/fp_test/inproc.log", O_WRONLY | O_CREAT | O_APPEND, 0644);
    if (fd < 0) return;
    char b[512];
    va_list ap; va_start(ap, fmt);
    int n = vsnprintf(b, sizeof b, fmt, ap);
    va_end(ap);
    if (n > 0) write(fd, b, (size_t)(n > (int)sizeof b ? (int)sizeof b : n));
    close(fd);
}
'''
# insert LOG helper after inproc_fpsd_ready func
rep('''static int my_ptrace(int req, pid_t pid, caddr_t addr, int data) {''', LOGCODE + '''
static int my_ptrace(int req, pid_t pid, caddr_t addr, int data) {
    ILOG("ptrace req=%d\\n", req);''')
rep('''    pthread_mutex_lock(&g_svc_lock);
    mach_port_t p = MACH_PORT_NULL;''', '''    ILOG("bootstrap_check_in %s\\n", service_name ? service_name : "(null)");
    pthread_mutex_lock(&g_svc_lock);
    mach_port_t p = MACH_PORT_NULL;''')
rep('''static kern_return_t my_bootstrap_look_up(mach_port_t bp, const char *service_name, mach_port_t *sp) {
    if (service_name) {''', '''static kern_return_t my_bootstrap_look_up(mach_port_t bp, const char *service_name, mach_port_t *sp) {
    ILOG("bootstrap_look_up %s\\n", service_name ? service_name : "(null)");
    if (service_name) {''')
rep('''    if (matching) {
        CFTypeRef val = CFDictionaryGetValue(matching, CFSTR("IOProviderClass"));
        if (val && CFGetTypeID(val) == CFStringGetTypeID()) {
            char cls[128] = {0};
            CFStringGetCString((CFStringRef)val, cls, sizeof(cls), kCFStringEncodingUTF8);
            if (strcmp(cls, "IOEthernetInterface") == 0) {''', '''    if (matching) {
        CFTypeRef val = CFDictionaryGetValue(matching, CFSTR("IOProviderClass"));
        if (val && CFGetTypeID(val) == CFStringGetTypeID()) {
            char cls[128] = {0};
            CFStringGetCString((CFStringRef)val, cls, sizeof(cls), kCFStringEncodingUTF8);
            ILOG("IOGetMatchingService cls=%s\\n", cls);
            if (strcmp(cls, "IOEthernetInterface") == 0) {''')
rep('''            if (strcmp(cls, "IOEthernetInterface") == 0) {
                CFRelease(matching); g_iter_state = 0; *existing = FAKE_ITER; return KERN_SUCCESS;
            }''', '''            if (strcmp(cls, "IOEthernetInterface") == 0) {
                CFRelease(matching); g_iter_state = 0; *existing = FAKE_ITER; return KERN_SUCCESS;
            }''')
rep('''static io_service_t my_IOServiceGetMatchingService(mach_port_t mainPort, CFDictionaryRef matching) {
    if (matching) {
        CFTypeRef val = CFDictionaryGetValue(matching, CFSTR("IOProviderClass"));
        if (val && CFGetTypeID(val) == CFStringGetTypeID()) {
            char cls[128] = {0};
            CFStringGetCString((CFStringRef)val, cls, sizeof(cls), kCFStringEncodingUTF8);
            if (strcmp(cls, "IOPlatformExpertDevice") == 0) {''', '''static io_service_t my_IOServiceGetMatchingService(mach_port_t mainPort, CFDictionaryRef matching) {
    if (matching) {
        CFTypeRef val = CFDictionaryGetValue(matching, CFSTR("IOProviderClass"));
        if (val && CFGetTypeID(val) == CFStringGetTypeID()) {
            char cls[128] = {0};
            CFStringGetCString((CFStringRef)val, cls, sizeof(cls), kCFStringEncodingUTF8);
            ILOG("IOGetMatchingService cls=%s\\n", cls);
            if (strcmp(cls, "IOPlatformExpertDevice") == 0) {''')
rep('''static kern_return_t my_IOServiceOpen(io_service_t service, task_port_t owningTask, uint32_t type, io_connect_t *connect) {
    if (service == FAKE_FPIOK) {''', '''static kern_return_t my_IOServiceOpen(io_service_t service, task_port_t owningTask, uint32_t type, io_connect_t *connect) {
    ILOG("IOServiceOpen svc=0x%x type=%u\\n", service, type);
    if (service == FAKE_FPIOK) {''')
rep('''static kern_return_t my_IOConnectCallStructMethod(mach_port_t connection, uint32_t selector, const void *inS, size_t inCnt, void *outS, size_t *outCnt) {
    (void)selector; (void)inS; (void)inCnt;''', '''static kern_return_t my_IOConnectCallStructMethod(mach_port_t connection, uint32_t selector, const void *inS, size_t inCnt, void *outS, size_t *outCnt) {
    ILOG("IOConnectCallStructMethod conn=0x%x sel=%u inCnt=%zu outCnt=%zu\\n", connection, selector, inCnt, outCnt ? *outCnt : 0);
    { void *ra = __builtin_return_address(0); Dl_info di; if (dladdr(ra, &di) && di.dli_fbase) ILOG("  ra=%p base=%p off=0x%lx\\n", ra, di.dli_fbase, (unsigned long)((char *)ra - (char *)di.dli_fbase)); else ILOG("  ra=%p\\n", ra); }
    if (inS && inCnt) { const unsigned char *p = (const unsigned char *)inS; char hx[400]; int hn = 0; size_t lim = inCnt < 96 ? inCnt : 96; for (size_t i = 0; i < lim && hn < 380; i++) hn += snprintf(hx + hn, sizeof(hx) - hn, "%02x", p[i]); ILOG("  inS[%zu]=%s\\n", lim, hx); }
    { const char *fv = getenv("FP_IOFILL"); int fill = fv ? (int)strtol(fv, NULL, 16) : 0;
      if (connection == FAKE_FPCNN && outS && outCnt && *outCnt > 0) { memset(outS, fill, *outCnt); ILOG("  filled outS[%zu] with 0x%02x\\n", *outCnt, fill); return KERN_SUCCESS; } }''')
XPCCODE = r'''
extern void xpc_connection_activate(xpc_object_t connection);
extern void _os_log_impl(void *dso, void *log, uint8_t type, const uint8_t *format, uint8_t *buf, unsigned int size);
static void my_os_log_impl(void *dso, void *log, uint8_t type, const uint8_t *format, uint8_t *buf, unsigned int size) {
    ILOG("oslog[impl]: %s\n", format ? (const char *)format : "(null)");
    _os_log_impl(dso, log, type, format, buf, size);
}
static void *my_xpc_create_mach_service(const char *name, void *q, uint64_t flags) {
    ILOG("xpc_create_mach_service %s flags=0x%llx\\n", name ? name : "(null)", (unsigned long long)flags);
    return xpc_connection_create_mach_service(name, q, flags);
}
static void my_xpc_conn_activate(void *conn) { ILOG("xpc_connection_activate %p\\n", conn); xpc_connection_activate(conn); }
static void my_xpc_conn_resume(void *conn) { ILOG("xpc_connection_resume %p\\n", conn); xpc_connection_resume(conn); }
static void my_xpc_conn_set_evt(void *conn, void *h) { ILOG("xpc_set_event_handler %p\\n", conn); xpc_connection_set_event_handler(conn, h); }
static void my_CFRunLoopRun(void) { ILOG("CFRunLoopRun enter\\n"); CFRunLoopRun(); ILOG("CFRunLoopRun returned\\n"); }
'''
rep("DYLD_INTERPOSE(my_ptrace, ptrace)", XPCCODE + "\nDYLD_INTERPOSE(my_ptrace, ptrace)\nDYLD_INTERPOSE(my_xpc_create_mach_service, xpc_connection_create_mach_service)\nDYLD_INTERPOSE(my_xpc_conn_activate, xpc_connection_activate)\nDYLD_INTERPOSE(my_xpc_conn_resume, xpc_connection_resume)\nDYLD_INTERPOSE(my_xpc_conn_set_evt, xpc_connection_set_event_handler)\nDYLD_INTERPOSE(my_CFRunLoopRun, CFRunLoopRun)\nDYLD_INTERPOSE(my_os_log_impl, _os_log_impl)")
SECCODE = r'''
#include <dlfcn.h>
extern void SecCertificateCopyProperties(void);
extern void SecCertificateCopySubjectPublicKeyInfoSHA256Digest(void);
extern void SecCmsDecoderCreate(void);
extern void SecCmsDecoderUpdate(void);
extern void SecCmsDecoderDestroy(void);
extern void SecCmsMessageGetContent(void);
extern void SecCmsMessageContentLevel(void);
extern void SecCmsMessageContentLevelCount(void);
extern void SecCmsMessageDestroy(void);
extern void SecCmsContentInfoGetContent(void);
extern void SecCmsContentInfoGetContentTypeTag(void);
extern void SecTrustCreateWithCertificates(void);
extern void SecTrustSetAnchorCertificates(void);
extern void SecTrustSetAnchorCertificatesOnly(void);
extern void SecTrustSetPolicies(void);
extern void SecTrustSetVerifyDate(void);
extern void SecPolicyCreateWithProperties(void);
extern void SecTaskCreateWithAuditToken(void);
extern void SecCertificateCreateWithData(void);
extern void SecCmsDecoderFinish(void);
extern void SecCmsSignedDataGetCertificateList(void);
extern void SecTrustEvaluate(void);
extern void MGCopyAnswer(void);
extern void sysctlbyname(void);
extern void csr_get_active_config(void);
#define SECPATH "/System/Library/Frameworks/Security.framework/Security"
static void *sec_handle(void) { static void *h; if (!h) h = dlopen(SECPATH, RTLD_NOW | RTLD_GLOBAL); return h; }
static unsigned long long ra_off(void *ra) {
    Dl_info di;
    if (ra && dladdr(ra, &di) && di.dli_fbase) return (unsigned long long)((uintptr_t)ra - (uintptr_t)di.dli_fbase);
    return 0;
}
#define SECW(name) \
    static void *(*real_##name)(void*,void*,void*,void*,void*,void*); \
    static void *my_##name(void *a, void *b, void *c, void *d, void *e, void *f) { \
        if (!real_##name) real_##name = (void *(*)(void*,void*,void*,void*,void*,void*))dlsym(sec_handle(), #name); \
        void *rv = real_##name ? real_##name(a, b, c, d, e, f) : (void *)0; \
        ILOG(#name " a=%p b=%p c=%p d=%p e=%p f=%p -> %p ra=0x%llx\n", a, b, c, d, e, f, rv, ra_off(__builtin_return_address(0))); \
        return rv; \
    }
SECW(SecCertificateCopyProperties)
SECW(SecCertificateCopySubjectPublicKeyInfoSHA256Digest)
SECW(SecCmsDecoderCreate)
SECW(SecCmsDecoderUpdate)
SECW(SecCmsDecoderDestroy)
SECW(SecCmsMessageGetContent)
SECW(SecCmsMessageContentLevel)
SECW(SecCmsMessageContentLevelCount)
SECW(SecCmsMessageDestroy)
SECW(SecCmsContentInfoGetContent)
SECW(SecCmsContentInfoGetContentTypeTag)
SECW(SecTrustCreateWithCertificates)
SECW(SecTrustSetAnchorCertificates)
SECW(SecTrustSetAnchorCertificatesOnly)
SECW(SecTrustSetPolicies)
SECW(SecTrustSetVerifyDate)
SECW(SecPolicyCreateWithProperties)
SECW(SecTaskCreateWithAuditToken)
static void *my_SecCertificateCreateWithData(void *alloc, void *data) {
    static void *(*real)(void*, void*); if (!real) real = dlsym(sec_handle(), "SecCertificateCreateWithData");
    long len = data ? (long)CFDataGetLength((CFDataRef)data) : -1;
    void *rv = real ? real(alloc, data) : 0;
    ILOG("SecCertificateCreateWithData len=%ld -> %p ra=0x%llx\n", len, rv, ra_off(__builtin_return_address(0)));
    return rv;
}
static void *my_SecCmsDecoderFinish(void *dec, void *resultp) {
    static void *(*real)(void*, void*); if (!real) real = dlsym(sec_handle(), "SecCmsDecoderFinish");
    void *rv = real ? real(dec, resultp) : 0;
    void *msg = resultp ? *(void **)resultp : 0;
    ILOG("SecCmsDecoderFinish dec=%p -> %p msg=%p ra=0x%llx\n", dec, rv, msg, ra_off(__builtin_return_address(0)));
    return rv;
}
static void *my_SecCmsSignedDataGetCertificateList(void *sd) {
    static void *(*real)(void*); if (!real) real = dlsym(sec_handle(), "SecCmsSignedDataGetCertificateList");
    void *rv = real ? real(sd) : 0;
    long cnt = rv ? (long)CFArrayGetCount((CFArrayRef)rv) : -1;
    ILOG("SecCmsSignedDataGetCertificateList sd=%p -> %p cnt=%ld ra=0x%llx\n", sd, rv, cnt, ra_off(__builtin_return_address(0)));
    return rv;
}
static void *my_SecTrustEvaluate(void *trust, void *resultp) {
    static void *(*real)(void*, void*); if (!real) real = dlsym(sec_handle(), "SecTrustEvaluate");
    void *rv = real ? real(trust, resultp) : 0;
    ILOG("SecTrustEvaluate trust=%p result=%d rv=%ld ra=0x%llx\n", trust, resultp ? *(int *)resultp : -1, (long)rv, ra_off(__builtin_return_address(0)));
    return rv;
}
static void *libsys_handle(void) { static void *h; if (!h) h = dlopen("/usr/lib/libSystem.B.dylib", RTLD_NOW | RTLD_GLOBAL); return h; }
static void *mg_handle(void) { static void *h; if (!h) h = dlopen("/usr/lib/libMobileGestalt.dylib", RTLD_NOW | RTLD_GLOBAL); return h; }
static void *my_MGCopyAnswer(void *key, void *out) {
    static void *(*real)(void*, void*); if (!real) real = (void *(*)(void*, void*))dlsym(mg_handle(), "MGCopyAnswer");
    char kb[128] = {0};
    if (key && CFGetTypeID(key) == CFStringGetTypeID()) CFStringGetCString((CFStringRef)key, kb, sizeof kb, kCFStringEncodingUTF8);
    void *rv = real ? real(key, out) : 0;
    ILOG("MGCopyAnswer %s -> %p ra=0x%llx\n", kb, rv, ra_off(__builtin_return_address(0)));
    return rv;
}
static int my_sysctlbyname(const char *name, void *oldp, size_t *oldlenp, void *newp, size_t newlen) {
    static int (*real)(const char*, void*, size_t*, void*, size_t); if (!real) real = (int (*)(const char*, void*, size_t*, void*, size_t))dlsym(libsys_handle(), "sysctlbyname");
    int rv = real ? real(name, oldp, oldlenp, newp, newlen) : -1;
    ILOG("sysctlbyname %s -> %d ra=0x%llx\n", name ? name : "(null)", rv, ra_off(__builtin_return_address(0)));
    return rv;
}
static int my_csr_get_active_config(void *cfg) {
    static int (*real)(void*); if (!real) real = dlsym(libsys_handle(), "csr_get_active_config");
    int rv = real ? real(cfg) : -1;
    ILOG("csr_get_active_config -> %d cfg=0x%x ra=0x%llx\n", rv, cfg ? *(unsigned *)cfg : 0, ra_off(__builtin_return_address(0)));
    return rv;
}
'''
rep("static void *my_xpc_create_mach_service(const char *name, void *q, uint64_t flags) {", SECCODE + "\nstatic void *my_xpc_create_mach_service(const char *name, void *q, uint64_t flags) {")
SEC_IMPL = "\n".join("DYLD_INTERPOSE(my_%s, %s)" % (n, n) for n in [
    "SecCertificateCopyProperties", "SecCertificateCopySubjectPublicKeyInfoSHA256Digest",
    "SecCmsDecoderCreate", "SecCmsDecoderUpdate", "SecCmsDecoderDestroy", "SecCmsMessageGetContent",
    "SecCmsMessageContentLevel", "SecCmsMessageContentLevelCount", "SecCmsMessageDestroy",
    "SecCmsContentInfoGetContent", "SecCmsContentInfoGetContentTypeTag", "SecTrustCreateWithCertificates",
    "SecTrustSetAnchorCertificates", "SecTrustSetAnchorCertificatesOnly", "SecTrustSetPolicies",
    "SecTrustSetVerifyDate", "SecPolicyCreateWithProperties", "SecTaskCreateWithAuditToken",
    "SecCertificateCreateWithData", "SecCmsDecoderFinish", "SecCmsSignedDataGetCertificateList",
    "SecTrustEvaluate", "MGCopyAnswer"])
rep('DYLD_INTERPOSE(my_os_log_impl, _os_log_impl)', 'DYLD_INTERPOSE(my_os_log_impl, _os_log_impl)\n' + SEC_IMPL)
rep("#include <CoreFoundation/CoreFoundation.h>", "#include <CoreFoundation/CoreFoundation.h>\n#include <xpc/xpc.h>\n#include <dispatch/dispatch.h>")
rep('''static int my_open(const char *path, int oflag, ...) {
    mode_t mode = 0;
    if (oflag & O_CREAT) { va_list ap; va_start(ap, oflag); mode = (mode_t)va_arg(ap, int); va_end(ap); }
    char buf[512];
    return open(remap_path(path, buf, sizeof(buf)), oflag, mode);
}''', '''static int my_open(const char *path, int oflag, ...) {
    mode_t mode = 0;
    if (oflag & O_CREAT) { va_list ap; va_start(ap, oflag); mode = (mode_t)va_arg(ap, int); va_end(ap); }
    char buf[512];
    const char *rp = remap_path(path, buf, sizeof(buf));
    ILOG("open %s -> %s flags=0x%x\\n", path ? path : "(null)", rp ? rp : "(null)", oflag);
    return open(rp, oflag, mode);
}''')
rep('''static void *my_dlopen(const char *path, int mode) { char b[512]; return dlopen(remap_path(path, b, sizeof(b)), mode); }''', '''static void *my_dlopen(const char *path, int mode) { char b[512]; const char *rp = remap_path(path, b, sizeof(b)); ILOG("dlopen %s mode=0x%x\\n", path ? path : "(null)", mode); return dlopen(rp, mode); }''')
# need fcntl already included? INPROC includes fcntl.h yes
open("/root/fpwork2/libinproc_log.c", "w").write(body)
print("wrote libinproc_log.c", len(body))