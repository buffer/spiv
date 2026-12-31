import os

import spiv


class Target(spiv.JSClass):
    def __init__(self):
        self._secret = "secret"
        self.module = os
        self.data = {"_id": 1}
        self.name = "public"


class Exports(spiv.JSClass):
    __js_exports__ = frozenset({"name"})

    def __init__(self):
        self.name = "public"
        self.other = "other"


class TestExposure:
    def testPrivateAttributes(self):
        target = Target()

        with spiv.JSContext(target) as ctxt:
            assert ctxt.eval("typeof this._secret") == "undefined"
            assert ctxt.eval("typeof this.__dict__") == "undefined"
            assert ctxt.eval("typeof this.__class__") == "undefined"
            assert not ctxt.eval("'_secret' in this")
            assert not ctxt.eval("this.hasOwnProperty('_secret')")

            # JavaScript keeps its own value and Python's is untouched
            assert ctxt.eval("this._secret = 'js'; this._secret") == "js"
            assert ctxt.eval("delete this._secret; typeof this._secret") == "undefined"
            assert target._secret == "secret"

    def testPrivateSetterNotRegistered(self):
        target = Target()

        with spiv.JSContext(target) as ctxt:
            ctxt.eval("this.__defineSetter__('_secret', function (v) {})")
            target._secret = "new"
            assert target._secret == "new"

    def testEnumeration(self):
        with spiv.JSContext() as ctxt:
            ctxt.locals.target = Target()
            keys = ctxt.eval("Object.keys(target).join()").split(",")
            assert "name" in keys
            assert not [k for k in keys if k.startswith("_")]

    def testModules(self):
        with spiv.JSContext(Target()) as ctxt:
            assert ctxt.eval("typeof this.module") == "undefined"

    def testDictKeys(self):
        with spiv.JSContext(Target()) as ctxt:
            assert ctxt.eval("this.data._id") == 1
            assert ctxt.eval("typeof this.data.__class__") == "undefined"

    def testExports(self):
        target = Exports()

        with spiv.JSContext() as ctxt:
            ctxt.locals.target = target
            assert ctxt.eval("target.name") == "public"
            assert ctxt.eval("typeof target.other") == "undefined"
            assert ctxt.eval("Object.keys(target).join()") == "name"
            ctxt.eval("target.other = 'js'")
            assert target.other == "other"

    def testUnhide(self):
        target = Target()
        target._shown = "shown"
        target.__js_unhide__ = {"_shown", "__dict__"}

        with spiv.JSContext() as ctxt:
            ctxt.locals.target = target
            assert ctxt.eval("target._shown") == "shown"
            assert ctxt.eval("Object.keys(target).indexOf('_shown') >= 0")
            ctxt.eval("target._shown = 'changed'")
            assert target._shown == "changed"
            assert ctxt.eval("typeof target._secret") == "undefined"
            assert ctxt.eval("typeof target.__dict__") == "undefined"
            assert ctxt.eval("typeof target.__js_unhide__") == "undefined"

    def testSymbolDelete(self):
        with spiv.JSContext() as ctxt:
            ctxt.locals.target = Target()
            ctxt.eval("delete target[Symbol()]")
