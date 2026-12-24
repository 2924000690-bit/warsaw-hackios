#import <Foundation/Foundation.h>
#import <objc/runtime.h>

// SpringBoard wake-button crash workaround:
// -[SBWakeLogger _lock_wakeDidBegin:] calls CFNumberGetValue on a nil CFNumber and
// segfaults when waking the screen. Disable the wake logger entry points.
__attribute__((constructor))
static void annibale_wakefix_init(void) {
    Class cls = NSClassFromString(@"SBWakeLogger");
    if (!cls) {
        NSLog(@"[wakefix] SBWakeLogger class not found");
        return;
    }
    for (NSString *name in @[@"wakeDidBegin:", @"_lock_wakeDidBegin:"]) {
        Method m = class_getInstanceMethod(cls, NSSelectorFromString(name));
        if (m) {
            IMP noop = imp_implementationWithBlock(^(id self, id arg) {});
            method_setImplementation(m, noop);
            NSLog(@"[wakefix] replaced -[SBWakeLogger %@]", name);
        }
    }
}
