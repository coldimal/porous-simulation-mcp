"""Run the Google ADK integration check through its original script path.

Pass an output JSON path to forward the check to examples/google-adk/checkresult.py.
"""

from pathlib import Path
import runpy

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).resolve().parents[1] / "examples/google-adk/checkresult.py"), run_name="__main__")
