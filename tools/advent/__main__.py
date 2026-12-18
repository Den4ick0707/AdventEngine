"""Entry point of the AdventEngine command-line tool.

Started by the launchers in the repository root: ``./advent`` (sh) and ``advent.cmd`` (Windows).
Must stay syntax-compatible with old Pythons so that the version check below can report an error.
"""

import sys

if sys.version_info < (3, 9):
	sys.stderr.write("advent: Python 3.9+ is required, found %d.%d\n" % sys.version_info[:2])
	sys.exit(1)

import os

# Do not litter the repository with __pycache__ folders.
sys.dont_write_bytecode = True
# Import the tool as the `advent` package from tools/, not as loose modules from tools/advent/.
_tools_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _tools_dir not in sys.path:
	sys.path.insert(0, _tools_dir)

from advent.cli import main  # noqa: E402

if __name__ == "__main__":
	sys.exit(main(sys.argv[1:]))
