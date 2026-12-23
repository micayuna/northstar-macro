#!/usr/bin/env python3
"""Entrypoint: copy PREDICTED.json to /output/PREDICTED.json (grader, no network)."""
import os, shutil, sys
src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "PREDICTED.json")
dst = "/output/PREDICTED.json"
if not os.path.exists(src):
    print("PREDICTED.json missing (bind step pending)")
    sys.exit(0)
os.makedirs("/output", exist_ok=True)
tmp = dst + ".tmp"
shutil.copyfile(src, tmp)
os.replace(tmp, dst)  # atomic: grader never sees a half-written bind file
print("PREDICTED.json copied")
sys.exit(0)
