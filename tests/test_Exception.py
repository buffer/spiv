import pytest

import spiv

THROWING = [
    "throw {get name(){throw 1}}",
    "throw {get message(){throw 1}}",
    "throw {get stack(){throw 1}}",
    "throw {name: {toString(){throw 1}}}",
    "throw {toString(){throw 1}}",
    "throw new Proxy({}, {has(){throw 1}, get(){throw 1}})",
    "throw null",
    "throw undefined",
]


class TestException:
    @pytest.mark.parametrize(
        "source", THROWING, ids=[str(i) for i in range(len(THROWING))]
    )
    def testThrow(self, source):
        with spiv.JSContext() as ctxt:
            with pytest.raises(spiv.JSError) as excinfo:
                ctxt.eval(source)

            error = excinfo.value
            str(error)
            assert isinstance(error.name, str)
            assert isinstance(error.message, str)
            assert isinstance(error.stackTrace, str)

            # The isolate is still usable
            assert ctxt.eval("1 + 1") == 2

    def testErrorTypeStillMapped(self):
        with spiv.JSContext() as ctxt, pytest.raises(TypeError):
            ctxt.eval("throw new TypeError('x')")
