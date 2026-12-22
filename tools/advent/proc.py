"""Running external tools: lookup in PATH, dry-run, consistent error reporting."""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional, Sequence, Union

from advent import ui

ROOT = Path(__file__).resolve().parents[2]
"""Repository root."""

# User-installed pinned tools (`uv tool install`, `mise`) take priority over system packages
# so every developer and CI run the exact same formatter versions.
try:
	_home = Path.home()
	_PREPEND_PATHS = [
		str(_home / ".local" / "bin"),
		str(_home / ".local" / "share" / "mise" / "shims"),
	]
except RuntimeError:
	_PREPEND_PATHS = []

# Tools installed by Homebrew, LLVM or Vulkan SDK are often missing from the minimal PATH
# that GUI apps (Xcode, Fork) give to git hooks.
_EXTRA_PATHS = [
	"/opt/homebrew/bin",
	"/opt/homebrew/opt/llvm/bin",
	"/usr/local/bin",
	"/usr/local/opt/llvm/bin",
]
_vulkan_sdk = os.environ.get("VULKAN_SDK", "")
if _vulkan_sdk:
	_EXTRA_PATHS += [os.path.join(_vulkan_sdk, "bin"), os.path.join(_vulkan_sdk, "Bin")]
if os.name == "nt":
	_EXTRA_PATHS += [
		r"C:\Program Files\LLVM\bin",
		r"C:\Program Files\Git\cmd",
		r"C:\Program Files\CMake\bin",
		r"C:\Program Files\doxygen\bin",
		r"C:\Program Files\Graphviz\bin",
	]

_prepend = [p for p in _PREPEND_PATHS if os.path.isdir(p)]
_append = [p for p in _EXTRA_PATHS if os.path.isdir(p)]
os.environ["PATH"] = os.pathsep.join(_prepend + [os.environ.get("PATH", "")] + _append)

dry_run = False
verbose = False

Command = Sequence[Union[str, Path]]


def write_utf8_lf(path: Path, text: str) -> None:
	"""Writes UTF-8 text with strict LF line endings on every OS (Python 3.9+ safe)."""
	path.write_bytes(text.replace("\r\n", "\n").encode("utf-8"))


def which(tool: str) -> Optional[str]:
	return shutil.which(tool)


def require(tool: str, why: str) -> str:
	path = which(tool)
	if path is None:
		raise ui.AdventError(f"{tool} не знайдено — потрібен для: {why}. Перевір: ./advent doctor")
	return path


def format_command(cmd: Command) -> str:
	return " ".join(shlex.quote(str(part)) for part in cmd)


def run(
	cmd: Command,
	cwd: Optional[Path] = None,
	check: bool = True,
	quiet: bool = False,
	mutating: bool = True,
) -> int:
	"""Runs a command with inherited output. In dry-run mode only prints commands that change something."""
	if dry_run and mutating:
		print(ui.dim("[dry-run] ") + format_command(cmd))
		return 0
	if verbose and not quiet:
		print(ui.dim("$ " + format_command(cmd)))
	try:
		result = subprocess.run([str(c) for c in cmd], cwd=str(cwd or ROOT))
	except (FileNotFoundError, PermissionError, OSError):
		raise ui.AdventError(f"не вдалося запустити {cmd[0]}") from None
	if check and result.returncode != 0:
		raise ui.AdventError(f"команда завершилась з кодом {result.returncode}: {format_command(cmd)}", result.returncode)
	return result.returncode


def capture(cmd: Command, cwd: Optional[Path] = None, stdin: Optional[bytes] = None) -> subprocess.CompletedProcess:
	"""Runs a read-only command and returns its output (never affected by dry-run)."""
	if verbose:
		print(ui.dim("$ " + format_command(cmd)), file=sys.stderr)
	return subprocess.run(
		[str(c) for c in cmd],
		cwd=str(cwd or ROOT),
		input=stdin,
		capture_output=True,
	)


def capture_text(cmd: Command, cwd: Optional[Path] = None, *, include_stderr: bool = False) -> Optional[str]:
	"""Output of a command as text, or None if the tool is missing or failed.

	Only falls back to stderr when ``include_stderr=True`` (for tools like ``dot -V``), so
	warnings on stderr never corrupt structured stdout parsers (e.g. git commands).
	"""
	try:
		result = capture(cmd, cwd)
	except (FileNotFoundError, PermissionError, OSError):
		return None
	if result.returncode != 0:
		return None
	raw = (result.stdout or result.stderr) if include_stderr else result.stdout
	return raw.decode("utf-8", errors="replace")
