import sys, time, os
import objc
from AppKit import NSApplication, NSBundle
from Foundation import NSObject
from PyObjCTools import AppHelper
B = b"@?"; V = b"v"
objc.loadBundle("UserNotifications", globals(), bundle_path="/System/Library/Frameworks/UserNotifications.framework")
objc.registerMetaDataForSelector(b"UNUserNotificationCenter", b"requestAuthorizationWithOptions:completionHandler:",
    {"arguments": {3: {"callable": {"retval": {"type": b"v"}, "arguments": {0: {"type": b"^v"}, 1: {"type": b"Z"}, 2: {"type": b"@"}}}}}})
objc.registerMetaDataForSelector(b"UNUserNotificationCenter", b"addNotificationRequest:withCompletionHandler:",
    {"arguments": {3: {"callable": {"retval": {"type": b"v"}, "arguments": {0: {"type": b"^v"}, 1: {"type": b"@"}}}}}})
out = open("/tmp/note.out", "a", buffering=1)
def say(*w): print(*w, file=out)
say("exe", sys.executable, sys.prefix, "bundle", NSBundle.mainBundle().bundleIdentifier(), NSBundle.mainBundle().bundlePath(), "env", os.environ.get("__PYVENV_LAUNCHER__"))
app = NSApplication.sharedApplication(); app.setActivationPolicy_(1)
def go():
    try:
        c = UNUserNotificationCenter.currentNotificationCenter()
        def added(e): say("added", e)
        def asked(ok, e):
            say("asked", ok, e)
            m = UNMutableNotificationContent.alloc().init(); m.setTitle_("Née own"); m.setBody_("“Made-up run” needs you")
            c.addNotificationRequest_withCompletionHandler_(UNNotificationRequest.requestWithIdentifier_content_trigger_("a", m, None), added)
        c.requestAuthorizationWithOptions_completionHandler_(7, asked)
        say("request sent")
    except Exception as e: say("ERR", repr(e))
AppHelper.callAfter(go); AppHelper.callLater(25, AppHelper.stopEventLoop)
AppHelper.runEventLoop(installInterrupt=False)
say("end")
