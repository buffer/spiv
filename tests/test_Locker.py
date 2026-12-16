"""test_Locker."""

import unittest

import spiv


class TestLocker(unittest.TestCase):
    def testLocker(self):
        with spiv.JSIsolate():
            self.assertFalse(spiv.JSLocker.locked)

            with spiv.JSLocker() as outter_locker:
                self.assertTrue(spiv.JSLocker.locked)

                self.assertTrue(outter_locker)

                with spiv.JSLocker() as inner_locker:
                    self.assertTrue(spiv.JSLocker.locked)

                    self.assertTrue(outter_locker)
                    self.assertTrue(inner_locker)

                    with spiv.JSUnlocker():
                        self.assertFalse(spiv.JSLocker.locked)

                        self.assertTrue(outter_locker)
                        self.assertTrue(inner_locker)

                    self.assertTrue(spiv.JSLocker.locked)

            self.assertFalse(spiv.JSLocker.locked)

            locker = spiv.JSLocker()

        with spiv.JSContext():
            self.assertRaises(RuntimeError, locker.__enter__)
            self.assertRaises(RuntimeError, locker.__exit__, None, None, None)

        del locker
