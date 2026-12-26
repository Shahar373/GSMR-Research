"""``python -m gsmr_rf`` and the packaged program."""

import multiprocessing
import sys

if __name__ == "__main__":
    multiprocessing.freeze_support()  # the engine is a second process of the same program; this must come first
    from gsmr_rf.ui.app import main

    sys.exit(main())
