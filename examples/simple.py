#!/usr/bin/env python

# simple.py - bind a javascript function to python function

import spiv

with spiv.JSContext() as ctxt:
    upcase = ctxt.eval("""
    ( (lowerString) => {
        return lowerString.toUpperCase();
    })
  """)
    print(upcase("hello world!"))
