"""test_Terminate."""

import threading
import time
import unittest

import spiv


class TestTerminate(unittest.TestCase):
    LOOP = "var start = Date.now(); while (Date.now() - start < 5000);"

    def testTerminateFromWatchdogThread(self):
        with spiv.JSIsolate() as isolate, spiv.JSContext() as ctxt:
            watchdog = threading.Timer(0.5, isolate.terminateExecution)
            watchdog.start()

            start = time.time()

            with self.assertRaises(RuntimeError):
                ctxt.eval(self.LOOP)

            watchdog.join()

            self.assertLess(time.time() - start, 4)
            self.assertFalse(isolate.terminating)

            # the isolate is still usable afterwards
            self.assertEqual(ctxt.eval("1 + 2"), 3)

    def testTimeout(self):
        with spiv.JSIsolate() as isolate, spiv.JSContext() as ctxt:
            with self.assertRaises(RuntimeError), isolate.timeout(0.5):
                ctxt.eval(self.LOOP)

            # the isolate is still usable afterwards
            with isolate.timeout(5):
                self.assertEqual(ctxt.eval("1 + 2"), 3)
