#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

int main(void) {
    setenv("DYLD_INSERT_LIBRARIES", "/tmp/fp_test/libinproc_fpd.dylib", 1);
    setenv("FP_IOFILL", "00", 1);
    setenv("FP_FPSD_ROOT", "/tmp/fp_test/arm64e_enroll", 1);
    setenv("FP_MAC_HEX", "10ffe08c2d8a", 1);
    setenv("FP_DSID", "22291784221", 1);
    execl("/tmp/fp_test/e2e_arm64e_wait_long", "e2e_arm64e_wait_long", (char *)0);
    return 127;
}