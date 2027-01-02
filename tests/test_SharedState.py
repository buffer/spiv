import spiv


class Target(spiv.JSClass):
    pass


class TestSharedState:
    def testGettersArePerInstance(self):
        a, b = Target(), Target()

        with spiv.JSContext() as ctxt:
            ctxt.locals.a = a
            ctxt.locals.b = b
            ctxt.eval("a.__defineGetter__('x', function () { return 'from a' })")

            assert ctxt.eval("a.x") == "from a"
            assert ctxt.eval("typeof b.x") == "undefined"
            assert ctxt.eval("typeof b.__lookupGetter__('x')") != "function"

    def testSettersArePerInstance(self):
        a, b = Target(), Target()

        with spiv.JSContext() as ctxt:
            ctxt.locals.a = a
            ctxt.locals.b = b
            ctxt.eval("var seen; a.__defineSetter__('x', function (v) { seen = v })")
            ctxt.eval("b.x = 1")

            assert ctxt.eval("typeof seen") == "undefined"
            assert b.x == 1

    def testWatchpointsArePerInstance(self):
        a, b = Target(), Target()
        a.x = b.x = 0

        with spiv.JSContext() as ctxt:
            ctxt.locals.a = a
            ctxt.locals.b = b
            ctxt.eval("a.watch('x', function (p, o, n) { return 42 })")
            ctxt.eval("a.x = 1; b.x = 1")

            assert (a.x, b.x) == (42, 1)

            ctxt.eval("b.unwatch('x'); a.unwatch('x'); a.x = 2")
            assert a.x == 2
