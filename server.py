"""Start the stdio server from source with python server.py --workspace PATH."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from porous.main import main

if __name__ == "__main__":
    main()
