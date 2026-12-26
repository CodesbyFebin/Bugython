#!/usr/bin/env python3
"""Deprecated alias — the Hunter CLI is now `bugython` (hunter/bugython.py)."""
import os, runpy, sys
sys.argv[0] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bugython.py")
runpy.run_path(sys.argv[0], run_name="__main__")
