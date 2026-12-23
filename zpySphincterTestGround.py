"""Sphincter World - mechanics test ground (v0.1).

Run: START.cmd (double-click), or  .venv\Scripts\python.exe zpySphincterTestGround.py [seed]
"""
import os
import sys

os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')

from sphincter.game import run  # noqa: E402

if __name__ == '__main__':
    if len(sys.argv) > 1:
        run(int(sys.argv[1]))
    else:
        run(resume=True)         # saved colonies first, if there are any
