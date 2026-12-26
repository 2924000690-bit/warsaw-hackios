/* SpringBoard wake-button crash workaround.
   Injected into SpringBoard: disable SBWakeLogger's wakeDidBegin endpoints, which
   call CFNumberGetValue on a nil CFNumber and segfault when waking the screen.
   Uses only the ObjC runtime (no Foundation bind-time dependency); the no-op block
   takes void * arguments so ARC never tries to retain scalar method arguments. */

extern void *dlopen(const char *path, int mode);
extern id objc_getClass(const char *name);
extern void *sel_registerName(const char *name);
extern void *class_getInstanceMethod(id cls, void *sel);
extern void *imp_implementationWithBlock(id block);
extern void *method_setImplementation(void *m, void *imp);

__attribute__((constructor))
static void annibale_wakefix_init(void) {
    dlopen("/System/Library/PrivateFrameworks/SpringBoardFoundation.framework/SpringBoardFoundation", 0x2);
    id cls = objc_getClass("SBWakeLogger");
    if (!cls) {
        return;
    }
    const char *names[] = {"wakeDidBegin:", "_lock_wakeDidBegin:"};
    for (int i = 0; i < 2; i++) {
        void *m = class_getInstanceMethod(cls, sel_registerName(names[i]));
        if (m) {
            void (^block)(void *, void *) = ^(void *self, void *arg) { (void)self; (void)arg; };
            method_setImplementation(m, imp_implementationWithBlock(block));
        }
    }
}
