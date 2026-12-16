"""``python -m gr_nominal grc-path`` or ``install-blocks``."""

import shutil
import sys
from pathlib import Path

from . import grc_path

USER_BLOCKS = Path.home() / ".local" / "share" / "gnuradio" / "grc" / "blocks"


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "grc-path":
        print(grc_path())
    elif command == "install-blocks":
        USER_BLOCKS.mkdir(parents=True, exist_ok=True)
        for yml in Path(grc_path()).glob("*.block.yml"):
            shutil.copy(yml, USER_BLOCKS)
            print(f"copied {yml.name} to {USER_BLOCKS}")
        print(f"Add this directory to GNU Radio Companion if it is not listed: {USER_BLOCKS}")
    else:
        sys.exit("usage: python -m gr_nominal [grc-path | install-blocks]")


main()
