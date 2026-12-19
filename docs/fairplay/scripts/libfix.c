// Extra macOS-only symbols missing on iOS, for flat-namespace lookup.
int AuthorizationCreate(void) { return 0; }
int AuthorizationCopyRights(void) { return 0; }
int AuthorizationFree(void) { return 0; }
void syslog_darwin_extsn(void) __asm__("_syslog$DARWIN_EXTSN");
void syslog_darwin_extsn(void) { }
__attribute__((used)) void *cfurl_writer_bid_key __asm__("__kCFURLWriterBundleIdentifierKey") = 0;