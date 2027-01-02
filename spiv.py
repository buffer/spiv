"""spiv."""

import collections.abc
import contextlib
import errno
import os
import re
import sys
import tempfile
import threading

# nosemgrep: python.lang.compatibility.python37.python37-compatibility-importlib2
from importlib.resources import files
from types import MappingProxyType
from typing import ClassVar

import _spiv

__version__ = _spiv.JSEngine.version

__all__ = [
    "DontDelete",
    "DontEnum",
    "Internal",
    "JSArray",
    "JSClass",
    "JSContext",
    "JSEngine",
    "JSError",
    "JSFunction",
    "JSIsolate",
    "JSLocker",
    "JSNull",
    "JSObject",
    "JSPlatform",
    "JSScript",
    "JSStackFrame",
    "JSStackTrace",
    "JSUndefined",
    "JSUnlocker",
    "ReadOnly",
]


# ICU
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


class JSAttribute:
    def __init__(self, name):
        self.name = name

    def __call__(self, func):
        setattr(func, f"__{self.name}__", True)

        return func


ReadOnly = JSAttribute(name="readonly")
DontEnum = JSAttribute(name="dontenum")
DontDelete = JSAttribute(name="dontdel")
Internal = JSAttribute(name="internal")


class JSError(Exception):
    def __init__(self, impl):
        Exception.__init__(self)
        self._impl = impl

    def __str__(self):
        return str(self._impl)

    def __getattribute__(self, attr):
        impl = super().__getattribute__("_impl")

        try:
            return getattr(impl, attr)
        except AttributeError:
            return super().__getattribute__(attr)

    RE_FRAME = re.compile(
        r"\s+at\s(?:new\s)?(?P<func>.+)\s\((?P<file>[^:]+):?(?P<row>\d+)?:?(?P<col>\d+)?\)"
    )
    RE_FUNC = re.compile(r"\s+at\s(?:new\s)?(?P<func>.+)\s\((?P<file>[^\)]+)\)")
    RE_FILE = re.compile(r"\s+at\s(?P<file>[^:]+):?(?P<row>\d+)?:?(?P<col>\d+)?")

    @staticmethod
    def parse_stack(value):
        stack = []

        def int_or_nul(value):
            return int(value) if value else None

        for line in value.split("\n")[1:]:
            m = JSError.RE_FRAME.match(line)

            if m:
                stack.append(
                    (
                        m.group("func"),
                        m.group("file"),
                        int_or_nul(m.group("row")),
                        int_or_nul(m.group("col")),
                    )
                )
                continue

            m = JSError.RE_FUNC.match(line)

            if m:
                stack.append((m.group("func"), m.group("file"), None, None))
                continue

            m = JSError.RE_FILE.match(line)

            if m:
                stack.append(
                    (
                        None,
                        m.group("file"),
                        int_or_nul(m.group("row")),
                        int_or_nul(m.group("col")),
                    )
                )
                continue

            # assert line

        return stack

    @property
    def frames(self):
        return self.parse_stack(self.stackTrace)


_spiv._JSError._jsclass = JSError  # pylint:disable=protected-access

JSObject = _spiv.JSObject
JSNull = _spiv.JSNull
JSUndefined = _spiv.JSUndefined
JSArray = _spiv.JSArray
JSFunction = _spiv.JSFunction
JSPlatform = _spiv.JSPlatform


_thread_local = threading.local()


def _ensure_thread_isolate():
    """Make sure the calling thread has an entered V8 isolate.

    V8 keeps the "current isolate" in thread-local storage and the default
    isolate is only entered by the thread that imported this module. Any other
    thread has no current isolate, so creating a JSLocker or JSContext there
    dereferences a NULL isolate and segfaults. Lazily create (and enter) one
    isolate per thread, reused for every later context created by that thread.
    """
    if _spiv.JSIsolate.current is not None:
        return

    isolate = getattr(_thread_local, "isolate", None)
    if isolate is None:
        isolate = _thread_local.isolate = _spiv.JSIsolate()

    isolate.enter()


class JSLocker(_spiv.JSLocker):
    def __enter__(self):
        _ensure_thread_isolate()
        self.enter()

        if JSContext.entered:
            self.leave()
            raise RuntimeError("Lock should be acquired before entering the context")

        return self

    def __exit__(self, exc_type, exc_value, traceback):
        if JSContext.entered:
            self.leave()
            raise RuntimeError("Lock should be released after leaving the context")

        self.leave()

    def __bool__(self):
        return self.entered()


class JSUnlocker(_spiv.JSUnlocker):
    def __enter__(self):
        self.enter()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.leave()

    def __bool__(self):
        return self.entered()


def _js_exposed(obj, name):
    """Python side of the attribute policy applied to JavaScript in Wrapper.cpp."""
    name = str(name)

    try:
        unhide = object.__getattribute__(obj, "__js_unhide__")
    except AttributeError:
        unhide = ()

    if name in unhide and not name.startswith("__"):
        return True

    exports = getattr(type(obj), "__js_exports__", None)

    return not name.startswith("_") and (exports is None or name in exports)


class JSClass:
    __properties__: ClassVar[collections.abc.Mapping] = MappingProxyType({})
    __watchpoints__: ClassVar[collections.abc.Mapping] = MappingProxyType({})

    def __getattr__(self, name):
        if name == "constructor":
            return JSClassConstructor(self.__class__)

        if name == "prototype":
            return JSClassPrototype(self.__class__)

        prop = self.__dict__.setdefault("__properties__", {}).get(name, None)

        if prop and isinstance(prop[0], collections.abc.Callable):
            return prop[0]()

        raise AttributeError(name)

    def __setattr__(self, name, value):
        prop = self.__dict__.setdefault("__properties__", {}).get(name, None)

        if prop and isinstance(prop[1], collections.abc.Callable):
            return prop[1](value)

        return object.__setattr__(self, name, value)

    def toString(self):
        """
        Return the string representation of the object
        """
        return f"[object {self.__class__.__name__}]"

    def toLocaleString(self):
        """
        Return the string representation of the object as a string value
        appropriate to the environment current locale
        """
        return self.toString()

    def valueOf(self):
        """
        Return the primitive value of the object
        """
        return self

    def hasOwnProperty(self, name):
        """
        Return a boolean value indicating whether the object has a property
        with the specified name
        """
        return _js_exposed(self, name) and hasattr(self, name)

    def isPrototypeOf(self, obj):
        """
        Return a boolean value indicating whether the object exists in the
        prototype chain of another object
        """
        raise NotImplementedError()

    def __defineGetter__(self, name, getter):
        """
        Bind the object property to a function to be called when that property
        is looked up
        """
        if _js_exposed(self, name):
            self.__dict__.setdefault("__properties__", {})[name] = (
                getter,
                self.__lookupSetter__(name),
            )

    def __lookupGetter__(self, name):
        """
        Return the function bound as a getter to the specified property
        """
        return self.__properties__.get(name, (None, None))[0]

    def __defineSetter__(self, name, setter):
        """
        Bind the object property to a function to be called when an attempt
        is made to set that property
        """
        # A setter on a hidden name would receive values written by Python code
        if _js_exposed(self, name):
            self.__dict__.setdefault("__properties__", {})[name] = (
                self.__lookupGetter__(name),
                setter,
            )

    def __lookupSetter__(self, name):
        """
        Return the function bound as setter to the specified property
        """
        return self.__properties__.get(name, (None, None))[1]

    def watch(self, prop, handler):
        """
        Watch for a property to be assigned a value and runs a function when
        such assignment occurs
        """
        self.__dict__.setdefault("__watchpoints__", {})[prop] = handler

    def unwatch(self, prop):
        """
        Remove a watchpoint set with the watch method
        """
        self.__dict__.get("__watchpoints__", {}).pop(prop, None)


class JSClassConstructor(JSClass):  # pylint:disable=abstract-method
    def __init__(self, cls):
        self.cls = cls

    @property
    def name(self):
        return self.cls.__name__

    def toString(self):
        return f"function {self.name}() {{\n  [native code]\n}}"

    def __call__(self, *args, **kwds):
        return self.cls(*args, **kwds)


class JSClassPrototype(JSClass):  # pylint:disable=abstract-method
    def __init__(self, cls):
        self.cls = cls

    @property
    def constructor(self):
        return JSClassConstructor(self.cls)

    @property
    def name(self):
        return self.cls.__name__


class JSEngine(_spiv.JSEngine):
    def __init__(self):
        _spiv.JSEngine.__init__(self)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        del self


JSScript = _spiv.JSScript
JSStackTrace = _spiv.JSStackTrace
JSStackTrace.Options = _spiv.JSStackTraceOptions
JSStackTrace.GetCurrentStackTrace = staticmethod(
    lambda frame_limit,  # pylint:disable=unnecessary-lambda
    options: _spiv.JSIsolate.current.GetCurrentStackTrace(frame_limit, options)
)
JSStackFrame = _spiv.JSStackFrame


class JSIsolate(_spiv.JSIsolate):
    def __enter__(self):
        self.enter()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.leave()
        del self

    @contextlib.contextmanager
    def timeout(self, seconds):
        """Terminate the JavaScript running in this isolate after `seconds`.

        A watchdog thread calls terminateExecution() on timeout, so the
        script being run raises RuntimeError("JavaScript execution terminated").
        """
        timer = threading.Timer(seconds, self.terminateExecution)
        timer.daemon = True
        timer.start()

        try:
            yield self
        finally:
            timer.cancel()
            # The timer may have fired just after the script finished: don't
            # leave a stale termination request pending on the isolate.
            if self.terminating:
                self.cancelTerminateExecution()


class JSContext(_spiv.JSContext):
    def __init__(self, obj=None, ctxt=None):
        _ensure_thread_isolate()

        self._entry_locks = []
        self.lock = JSLocker()
        self.lock.enter()

        try:
            if ctxt:
                _spiv.JSContext.__init__(self, ctxt)
            else:
                _spiv.JSContext.__init__(self, obj)
        except BaseException:
            self.lock.leave()
            self.lock = None
            raise

    def __enter__(self):
        _ensure_thread_isolate()

        # One lock per entry: v8::Locker is recursive, so nesting is safe
        lock = JSLocker()
        lock.enter()
        self._entry_locks.append(lock)

        self.enter()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.leave()
        self._entry_locks.pop().leave()

        # Drop the lock taken by __init__ only after the outermost exit
        if not self._entry_locks and self.lock is not None:
            self.lock.leave()
            self.lock = None


def _write_atomic(path, data, mode):
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")

    try:
        with os.fdopen(fd, mode=mode) as fp:
            fp.write(data)

        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def icu_sync():
    for folder in icu_data_folders:
        if not folder or not os.path.exists(folder):
            continue

        version_file = os.path.join(folder, "spiv-version.txt")
        if not os.path.exists(version_file):
            continue

        # A stale version file without the data file must not skip the sync
        if not os.path.exists(os.path.join(folder, "icudtl.dat")):
            continue

        with open(version_file, encoding="utf-8", mode="r") as fd:
            version = fd.read()

        if version.strip() in (__version__,):
            return

    try:
        spiv_icu_files = files("spiv-icu")
    except ModuleNotFoundError:
        return

    for f in spiv_icu_files.iterdir():
        if f.name not in ("icudtl.dat",):
            continue

        data = f.read_bytes()

        for folder in icu_data_folders:
            if not folder:
                continue

            try:
                os.makedirs(folder, exist_ok=True)
                _write_atomic(
                    path=os.path.join(folder, "icudtl.dat"),
                    data=data,
                    mode="wb",
                )
                _write_atomic(
                    path=os.path.join(folder, "spiv-version.txt"),
                    data=__version__,
                    mode="w",
                )
            except PermissionError:
                pass
            except OSError as e:
                # Do not raise the exception in case of a read-only filesystem
                if getattr(e, "errno", None) != errno.EROFS:
                    raise


icu_sync()

v8_default_platform = JSPlatform()
v8_default_platform.init()

v8_default_isolate = JSIsolate()
v8_default_isolate.enter()
