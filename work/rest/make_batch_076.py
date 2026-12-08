#!/usr/bin/env python3
import runpy
import sys
from pathlib import Path

sys.argv = [sys.argv[0], "076"]
runpy.run_path(str(Path(__file__).with_name("make_batch_held.py")), run_name="__main__")
