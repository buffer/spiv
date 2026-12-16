"""test_Isolate."""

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
