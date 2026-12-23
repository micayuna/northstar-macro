#!/usr/bin/env python3
"""Entrypoint: copy PREDICTED.json to /output/PREDICTED.json (grader, no network)."""
import os, shutil, sys
src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "PREDICTED.json")
os.makedirs("/output", exist_ok=True)
if os.path.exists(src):
    shutil.copyfile(src, "/output/PREDICTED.json")
    print("PREDICTED.json copied")
else:
    print("PREDICTED.json missing (bind step pending)")
sys.exit(0)
