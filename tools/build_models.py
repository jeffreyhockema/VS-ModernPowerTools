"""Builds the tool shapes and textures from tools/models/<name>.py.

    python tools/build_models.py              # all
    python tools/build_models.py chainsaw     # some
Each module has build() -> a list of (Vehicle, dict of vkit.bake.bake options). See tools/vkit/README.md.
"""
import importlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vkit.bake import bake  # noqa: E402

ALL = ["chainsaw", "polesaw", "trimmer", "brushcutter", "mower", "jackhammer", "cutoffsaw", "grinder", "circularsaw", "recipsaw",
       "fuelcan", "jerrycan", "batterysmall", "batterylarge", "flashlight", "generatorsmall", "generatorlarge", "charger", "worklight", "bulb"]

if __name__ == "__main__":
    for n in sys.argv[1:] or ALL:
        for v, opts in importlib.import_module("models." + n).build():
            bake(v, **opts)
