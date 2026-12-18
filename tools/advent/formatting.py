"""Formatting of C++ (clang-format) and CMake (cmake-format) files — shared by `format` and git hooks."""

from __future__ import annotations

from pathlib import PurePosixPath
from typing import Optional

from advent import proc, ui

CPP_SUFFIXES = {".c", ".cpp", ".hpp", ".h", ".inl", ".cc", ".cxx", ".mm"}
# Templates contain ${placeholders} that formatters would mangle.
EXCLUDED_DIRS = ("vendor/", "build/", "tools/advent/templates/")


def is_excluded(path: str) -> bool:
	return path.replace("\\", "/").startswith(EXCLUDED_DIRS)


def kind(path: str) -> Optional[str]:
	"""'cpp', 'cmake' or None for files we do not format."""
	if is_excluded(path):
		return None
	p = PurePosixPath(path.replace("\\", "/"))
	if p.suffix.lower() in CPP_SUFFIXES:
		return "cpp"
	if p.name == "CMakeLists.txt" or p.suffix == ".cmake":
		return "cmake"
	return None


TOOL_FOR_KIND = {"cpp": "clang-format", "cmake": "cmake-format"}


def format_content(path: str, content: bytes) -> bytes:
	"""Formatted version of `content` as if it were the file `path`. Raises AdventError on failure."""
	file_kind = kind(path)
	if file_kind == "cpp":
		cmd = ["clang-format", f"--assume-filename={path}"]
	elif file_kind == "cmake":
		cmd = ["cmake-format", "-c", str(proc.ROOT / ".cmake-format.yaml"), "-o", "-", "-"]
	else:
		return content

	result = proc.capture(cmd, stdin=content)
	if result.returncode != 0:
		message = result.stderr.decode("utf-8", errors="replace").strip()
		raise ui.AdventError(f"{TOOL_FOR_KIND[file_kind]} не зміг обробити {path}: {message}")
	output = result.stdout
	# cmake-format may emit CRLF on Windows while the repo stores LF.
	if file_kind == "cmake":
		output = output.replace(b"\r\n", b"\n")
	# Safety net: never replace a non-empty file with nothing.
	if content.strip() and not output.strip():
		raise ui.AdventError(f"{TOOL_FOR_KIND[file_kind]} повернув порожній результат для {path}, файл не змінено")
	return output
