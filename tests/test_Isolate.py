"""test_Isolate."""

import subprocess
import sys
import unittest

import spiv


class TestIsolate(unittest.TestCase):
    def testBase(self):
        with spiv.JSIsolate() as isolate:
            self.assertIsNotNone(isolate.current)
            self.assertFalse(isolate.locked)

    def testEnterLeave(self):
        with spiv.JSIsolate() as isolate:
            self.assertIsNotNone(isolate.current)

    def testCurrentIdentity(self):
        default = spiv.JSIsolate.current

        isolate1 = spiv.JSIsolate()
        isolate2 = spiv.JSIsolate()

        # Creating isolates does not change the entered one
        self.assertEqual(default, spiv.JSIsolate.current)

        isolate1.enter()
        current1 = spiv.JSIsolate.current
        self.assertNotEqual(default, current1)
        self.assertEqual(current1, spiv.JSIsolate.current)

        isolate2.enter()
        current2 = spiv.JSIsolate.current
        self.assertNotEqual(current1, current2)
        self.assertNotEqual(default, current2)
        self.assertEqual(len({default, current1, current2}), 3)

        isolate2.leave()
        self.assertEqual(current1, spiv.JSIsolate.current)

        isolate1.leave()
        self.assertEqual(default, spiv.JSIsolate.current)

    def testCurrentRepr(self):
        isolate1 = spiv.JSIsolate()
        isolate2 = spiv.JSIsolate()

        isolate1.enter()
        repr1 = repr(spiv.JSIsolate.current)
        isolate2.enter()
        repr2 = repr(spiv.JSIsolate.current)
        isolate2.leave()
        self.assertNotEqual(repr1, repr2)
        self.assertEqual(repr1, repr(spiv.JSIsolate.current))
        isolate1.leave()

    def testWrapObjectInSecondIsolate(self):
        # Run in a new process: the order in which isolates wrap objects matters
        code = """
import spiv

class Global:
    def __init__(self):
        self.child = object()

with spiv.JSContext(Global()) as ctxt:
    ctxt.eval("child")

with spiv.JSIsolate(), spiv.JSContext() as ctxt:
    for i in range(5):
        ctxt.locals.func = lambda: 1
        ctxt.eval("func()")

    ctxt.locals.obj = Global()
    ctxt.eval("obj.child")
"""
        subprocess.run([sys.executable, "-c", code], check=True, timeout=60)
