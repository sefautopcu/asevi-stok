import runpy
import sys

sys.modules.pop("src.app_runtime", None)
runpy.run_module("src.app_runtime", run_name="__main__")
