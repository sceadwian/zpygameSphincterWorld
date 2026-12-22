"""Sphincter World - mechanics test ground (v0.1).

Run: START.cmd (double-click), or  .venv\Scripts\python.exe zpySphincterTestGround.py [seed]
"""
import os
import sys

os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')

from sphincter.game import run  # noqa: E402

if __name__ == '__main__':
    run(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
