// DAW falso para las pruebas reales en Mac: una app de verdad, con su ventana titulada como la
// del DAW, que se pone al frente y se cierra sola después de N segundos.
//   fake_daw "Título" segundos [ventana de plugin | -] [seg=Otro título] [seg=Otro más] ...
// La ventana de plugin es un panel flotante (como los plugins en Live). Los "seg=Título"
// cambian el título de la ventana principal a esos segundos: como abrir otro proyecto.
#import <Cocoa/Cocoa.h>
#include <stdlib.h>

int main(int argc, const char **argv) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular];
        NSString *title = argc > 1 ? [NSString stringWithUTF8String:argv[1]] : @"Untitled";
        double secs = argc > 2 ? atof(argv[2]) : 120.0;
        NSWindow *w = [[NSWindow alloc]
            initWithContentRect:NSMakeRect(160, 140, 1000, 640)
                      styleMask:(NSWindowStyleMaskTitled | NSWindowStyleMaskClosable |
                                 NSWindowStyleMaskResizable)
                        backing:NSBackingStoreBuffered
                          defer:NO];
        [w setTitle:title];
        [w makeKeyAndOrderFront:nil];
        [w makeMainWindow];
        if (argc > 3 && strcmp(argv[3], "-") != 0) {
            NSPanel *p = [[NSPanel alloc]
                initWithContentRect:NSMakeRect(300, 300, 420, 260)
                          styleMask:(NSWindowStyleMaskTitled | NSWindowStyleMaskClosable |
                                     NSWindowStyleMaskUtilityWindow)
                            backing:NSBackingStoreBuffered
                              defer:NO];
            [p setTitle:[NSString stringWithUTF8String:argv[3]]];
            [p setFloatingPanel:YES];
            [p setBecomesKeyOnlyIfNeeded:YES];
            [p orderFront:nil];
        }
        for (int i = 4; i < argc; i++) {
            NSString *s = [NSString stringWithUTF8String:argv[i]];
            NSRange r = [s rangeOfString:@"="];
            if (r.location == NSNotFound) continue;
            double at = [[s substringToIndex:r.location] doubleValue];
            NSString *t = [s substringFromIndex:r.location + 1];
            dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t)(at * NSEC_PER_SEC)),
                           dispatch_get_main_queue(), ^{ [w setTitle:t]; });
        }
        [NSApp activateIgnoringOtherApps:YES];
        [NSApp performSelector:@selector(terminate:) withObject:nil afterDelay:secs];
        [NSApp run];
    }
    return 0;
}
