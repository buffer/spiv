"""test_Thread."""

import sys
import threading
import time
import unittest
from typing import ClassVar

import pytest

import spiv


class TestThread(unittest.TestCase):
    @pytest.mark.order(1)
    def testMultiPythonThread(self):
        class Global:
            count = 0
            started = threading.Event()
            finished = threading.Semaphore(0)

            def sleep(self, ms):
                time.sleep(ms / 1000.0)

                self.count += 1

        g = Global()

        def run():
            with spiv.JSIsolate(), spiv.JSContext(g) as ctxt:
                ctxt.eval(
                    """
                        started.wait();

                        for (i=0; i<10; i++)
                        {
                            sleep(100);
                        }

                        finished.release();
                    """
                )

        t = threading.Thread(target=run)
        t.start()

        now = time.time()

        self.assertEqual(0, g.count)

        g.started.set()
        g.finished.acquire()

        self.assertEqual(10, g.count)

        self.assertTrue((time.time() - now) >= 1)
        t.join()

    @pytest.mark.order(2)
    def testMultiJavascriptThread(self):
        class Global(spiv.JSContext):
            result: ClassVar[list] = []

            def add(self, value):
                with spiv.JSUnlocker():
                    self.result.append(value)

        g = Global()

        def run():
            with spiv.JSIsolate(), spiv.JSContext(g) as ctxt:
                ctxt.eval(
                    """
                        for (i=0; i<10; i++)
                            add(i);
                    """
                )

        threads = [threading.Thread(target=run), threading.Thread(target=run)]

        with spiv.JSLocker():
            for t in threads:
                t.start()

        for t in threads:
            t.join()

        self.assertEqual(20, len(g.result))

    @pytest.mark.order(3)
    @pytest.mark.skipif(
        sys.platform == "win32",
        reason="access violation with implicit per-thread isolate",
    )
    def testContextInThreadWithoutExplicitIsolate(self):
        results = []

        def run():
            with spiv.JSContext() as ctxt:
                results.append(ctxt.eval("1+1"))

            # a second context in the same thread must work as well
            with spiv.JSContext() as ctxt:
                results.append(ctxt.eval("2+2"))

        t = threading.Thread(target=run)
        t.start()
        t.join()

        self.assertEqual([2, 4], results)
