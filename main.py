#!/usr/bin/env python3
"""Entry point for the news-image-20261205 make.fun bounty.

Sums up 5 December 2026's world news in one image. The image was
composed once, during the build, from that day's real headlines and
is shipped beside this file as summary.png. Running this program
simply emits that exact image into the output directory, so every
run is byte-identical: no network, no clock, no randomness.

Usage: python3 main.py
Output: $MAKEFUN_OUTPUT_DIR/summary.png
"""

import os
import shutil
import sys

ASSET_NAME = "summary.png"


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, ASSET_NAME)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "output")
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, ASSET_NAME)
    shutil.copyfile(source, target)
    os.chmod(target, 0o644)
    print("wrote " + target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
