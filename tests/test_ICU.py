"""test_ICU."""

import os
import sys
import unittest

import spiv

ICU_DATA_FOLDERS_UNIX = (
    "/usr/share/spiv",
    os.path.expanduser("~/.local/share/spiv"),
)
ICU_DATA_FOLDERS_OSX = (
    "/Library/Application Support/spiv",
    os.path.expanduser("~/Library/Application Support/spiv"),
)
ICU_DATA_FOLDERS_WINDOWS = (
    os.path.join(os.environ["PROGRAMDATA"], "spiv")
    if "PROGRAMDATA" in os.environ
    else None,
    os.path.join(os.environ["APPDATA"], "spiv") if "APPDATA" in os.environ else None,
)

icu_data_folders = None
if os.name in ("posix",):
    icu_data_folders = (
        ICU_DATA_FOLDERS_OSX if sys.platform in ("darwin",) else ICU_DATA_FOLDERS_UNIX
    )
else:
    icu_data_folders = ICU_DATA_FOLDERS_WINDOWS


class TestICU(unittest.TestCase):
    def testIcu(self):
        icu_paths = (os.path.join(folder, "icudtl.dat") for folder in icu_data_folders)
        self.assertTrue(any(os.path.exists(icu) for icu in icu_paths))

    def testIntlDateTimeFormat(self):
        # Regression test for cloudflare/stpyv8#125: this used to crash the
        # whole process with "Fatal process out of memory:
        # DateTimePatternGeneratorCache::CreateGenerator" when ICU data
        # failed to load.
        with spiv.JSContext() as ctxt:
            self.assertTrue(ctxt.eval("new Intl.DateTimeFormat().format(new Date(0))"))
            self.assertEqual(
                ctxt.eval("new Date(0).toLocaleDateString('en-US', {timeZone: 'UTC'})"),
                "1/1/1970",
            )
