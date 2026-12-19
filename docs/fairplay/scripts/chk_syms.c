#include <stdio.h>
#include <dlfcn.h>
int main(void) {
    FILE *f = fopen("/tmp/fp_test/symchk.log", "w");
    if (!f) return 1;
    void *sec = dlopen("/System/Library/Frameworks/Security.framework/Security", RTLD_NOW | RTLD_GLOBAL);
    void *mg = dlopen("/usr/lib/libMobileGestalt.dylib", RTLD_NOW | RTLD_GLOBAL);
    void *ls = dlopen("/usr/lib/libSystem.B.dylib", RTLD_NOW | RTLD_GLOBAL);
    fprintf(f, "sec=%p mg=%p ls=%p\n", sec, mg, ls);
    const char *secn[] = {"SecCertificateCopyProperties", "SecCertificateCopySubjectPublicKeyInfoSHA256Digest",
        "SecCmsDecoderCreate", "SecCmsDecoderUpdate", "SecCmsDecoderDestroy", "SecCmsMessageGetContent",
        "SecCmsMessageContentLevel", "SecCmsMessageContentLevelCount", "SecCmsMessageDestroy",
        "SecCmsContentInfoGetContent", "SecCmsContentInfoGetContentTypeTag", "SecTrustCreateWithCertificates",
        "SecTrustSetAnchorCertificates", "SecTrustSetAnchorCertificatesOnly", "SecTrustSetPolicies",
        "SecTrustSetVerifyDate", "SecPolicyCreateWithProperties", "SecTaskCreateWithAuditToken",
        "SecCertificateCreateWithData", "SecCmsDecoderFinish", "SecCmsSignedDataGetCertificateList", "SecTrustEvaluate", 0};
    for (int i = 0; secn[i]; i++) fprintf(f, "%s %s\n", secn[i], sec ? (dlsym(sec, secn[i]) ? "OK" : "MISSING") : "NOSEC");
    const char *mgn[] = {"MGCopyAnswer", 0};
    for (int i = 0; mgn[i]; i++) fprintf(f, "%s %s\n", mgn[i], mg ? (dlsym(mg, mgn[i]) ? "OK" : "MISSING") : "NOMG");
    const char *lsn[] = {"sysctlbyname", "csr_get_active_config", "gethostuuid", 0};
    for (int i = 0; lsn[i]; i++) fprintf(f, "%s %s\n", lsn[i], ls ? (dlsym(ls, lsn[i]) ? "OK" : "MISSING") : "NOLS");
    fclose(f);
    return 0;
}