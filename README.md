# spiv

spiv allows interoperability between Python 3 and JavaScript running Google V8 engine.
Use spiv to embed JavaScript code directly into your Python project or to call Python
code from JavaScript.

spiv is a fork of [STPyV8](https://github.com/cloudflare/stpyv8) - which is a fork of
the original [PyV8](https://code.google.com/archive/p/pyv8/) project.

Back in the Area 1 Security days — later acquired by Cloudflare — Phil Syme and I worked
together to update the PyV8 codebase to work with the latest versions of the Google V8
engine and Python 3. A few months after I left Cloudflare, the code was no longer being
maintained, and the GitHub repository was finally archived in June 2026. I kept working
on it in my spare time and decided to rebrand it as spiv, a fitting partner in crime for
[thug](https://github.com/buffer/thug), a Python low-interaction honeyclient I created in
2011 and still maintain.

spiv links against Google V8 built as a static library and currently supports Linux
(x64, ARM64), macOS (ARM64, x64), and Windows (x64).

# Usage Examples

Wrapping a JavaScript function in a Python function:

```Python
# simple.py
import spiv

with spiv.JSContext() as ctxt:
    upcase = ctxt.eval("""
    ( (lowerString) => {
        return lowerString.toUpperCase();
    })
  """)
    print(upcase("hello world!"))
```

```Shell
$ python simple.py
HELLO WORLD!
```

## Using Python in V8

spiv allows you to use Python functions, classes, and objects from within V8.

Exporting a Python class into V8 and using it from JavaScript:

```Python
# meaning.py
import spiv


class MyClass(spiv.JSClass):
    def reallyComplexFunction(self, addme):
        return 10 * 3 + addme


my_class = MyClass()

with spiv.JSContext(my_class) as ctxt:
    meaning = ctxt.eval("this.reallyComplexFunction(2) + 10;")
    print("The meaning of life: " + str(meaning))
```

```Shell
$ python meaning.py
The meaning of life: 42
```

## Using JavaScript in Python

spiv allows you to use JavaScript functions, classes, object from Python.

Calling methods on a JavaScript class from Python code:

```Python
# circle.py
import spiv

with spiv.JSContext() as ctxt:
    ctxt.eval("""
    class Circle {
      constructor(radius) {
        this.radius = radius;
      }
      get area() {
        return this.calcArea()
      }
      calcArea() {
        return 3.14 * this.radius * this.radius;
      }
  }
  """)
    circle = ctxt.eval("new Circle(10)")
    print("Area of the circle: " + str(circle.area))
```

```Shell
$ python cicle.py
Area of the circle: 314
```

Find more in the [tests](tests) directory.

### What JavaScript can reach

Attributes whose names start with `_` are hidden from JavaScript, and Python
modules, frames, tracebacks and code objects are passed to it as `undefined`.
The keys of a `dict` are not affected.

To expose only selected names of a class, list them in `__js_exports__`:

```Python
class Window(spiv.JSClass):
    __js_exports__ = frozenset({"alert", "location"})
```

To expose particular names that start with `_`, list them in `__js_unhide__`,
on the class or on a single object. Names starting with `__` can't be unhidden.

```Python
self.__js_unhide__ = {"_attribute"}
```

This is not a complete sandbox: an exposed method, or an object reachable
through an exposed attribute, can still give JavaScript more than you intend.

# Installing

spiv is avaliable on PyPI and officially supports Python 3.11+

```Shell
$ pip install spiv
```

If no wheels are provided for your platform and Python version you are required to build
spiv. In such case, GCC/clang or equivalent and Python3 headers are needed to build the
main spiv source code, as well as boost-python and some other boost dependencies.

# What can I use this for?
I use spiv to simulate a [browser](https://github.com/buffer/thug), and then execute sketchy
JavaScript in an instrumented container. Other kinds of JavaScript sandboxing (simulating and
monitoring the external world to JavaScript code) are a natural fit.
