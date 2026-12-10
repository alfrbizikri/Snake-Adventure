"""Titik masuk Snake Adventure."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.app import App
from scenes.opening import OpeningScene


def main():
    app = App()
    app.start(OpeningScene())
    app.run()
    sys.exit()


if __name__ == "__main__":
    main()
