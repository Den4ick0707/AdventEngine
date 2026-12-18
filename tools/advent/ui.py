"""Console output: colors, message helpers. Works on Linux, macOS and Windows terminals."""

from __future__ import annotations

import os
import sys
from typing import Optional


def _setup_streams() -> None:
	# Ukrainian text must not crash on Windows consoles with legacy code pages.
	for stream in (sys.stdout, sys.stderr):
		try:
			# line_buffering: keep stdout and stderr messages in order when piped.
			stream.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)  # type: ignore[attr-defined]
		except (AttributeError, ValueError):
			pass


def _enable_windows_ansi() -> bool:
	if os.name != "nt":
		return True
	try:
		import ctypes

		kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
		enabled = False
		for std_id in (-11, -12):  # STD_OUTPUT_HANDLE, STD_ERROR_HANDLE
			handle = kernel32.GetStdHandle(std_id)
			mode = ctypes.c_uint32()
			if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
				if kernel32.SetConsoleMode(handle, mode.value | 0x0004):  # ENABLE_VIRTUAL_TERMINAL_PROCESSING
					enabled = True
		return enabled
	except Exception:
		return False


_setup_streams()

_windows_ansi = _enable_windows_ansi()
_color_override: Optional[bool] = None


def color_allowed() -> bool:
	"""True when ANSI colors are permitted by environment and --no-color override."""
	if _color_override is not None:
		return _color_override
	# no-color.org: ignore empty NO_COLOR="".
	if os.environ.get("NO_COLOR"):
		return False
	if os.environ.get("TERM") == "dumb":
		return False
	return _windows_ansi


def _use_color_for(stream) -> bool:
	return color_allowed() and stream.isatty()


def set_color(enabled: Optional[bool]) -> None:
	global _color_override
	_color_override = enabled


def _paint(code: str, text: str, stream=None) -> str:
	target = sys.stdout if stream is None else stream
	return f"\033[{code}m{text}\033[0m" if _use_color_for(target) else text


def bold(text: str) -> str:
	return _paint("1", text)


def dim(text: str) -> str:
	return _paint("2", text)


def green(text: str) -> str:
	return _paint("32", text)


def yellow(text: str) -> str:
	return _paint("33", text)


def red(text: str) -> str:
	return _paint("31", text)


def cyan(text: str) -> str:
	return _paint("36", text)


def header(text: str) -> None:
	print(bold(f"== {text} =="))


def step(text: str) -> None:
	print(cyan("→ ") + text)


def ok(text: str) -> None:
	print(green("✓ ") + text)


def warn(text: str) -> None:
	print(_paint("33", "⚠ " + text, sys.stderr), file=sys.stderr)


def error(text: str) -> None:
	print(_paint("31", "✗ " + text, sys.stderr), file=sys.stderr)


def hint(text: str) -> None:
	print(dim("  " + text))


class AdventError(Exception):
	"""A user-facing error: printed without a traceback, exits with the given code."""

	def __init__(self, message: str, code: int = 1) -> None:
		super().__init__(message)
		self.code = code
