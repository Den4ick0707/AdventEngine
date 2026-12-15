"""Console output: colors, message helpers. Works on Linux, macOS and Windows terminals."""

from __future__ import annotations

import os
import sys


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
		handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
		mode = ctypes.c_uint32()
		if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
			return False
		return bool(kernel32.SetConsoleMode(handle, mode.value | 0x0004))  # ENABLE_VIRTUAL_TERMINAL_PROCESSING
	except Exception:
		return False


_setup_streams()

_use_color = sys.stdout.isatty() and "NO_COLOR" not in os.environ and _enable_windows_ansi()


def set_color(enabled: bool) -> None:
	global _use_color
	_use_color = enabled


def _paint(code: str, text: str) -> str:
	return f"\033[{code}m{text}\033[0m" if _use_color else text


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
	print(yellow("⚠ ") + text, file=sys.stderr)


def error(text: str) -> None:
	print(red("✗ ") + text, file=sys.stderr)


def hint(text: str) -> None:
	print(dim("  " + text))


class AdventError(Exception):
	"""A user-facing error: printed without a traceback, exits with the given code."""

	def __init__(self, message: str, code: int = 1) -> None:
		super().__init__(message)
		self.code = code
