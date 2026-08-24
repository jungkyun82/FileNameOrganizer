"""Entry point for the FilenameOrganizer desktop app."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.gui.main_window import run  # noqa: E402

if __name__ == "__main__":
    run()
