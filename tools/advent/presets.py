"""Build configurations and the naming of CMake presets / build directories.

Single place that defines how a (platform, compiler, config) triple maps to a preset name,
so that ./advent, CMakePresets.json and CI agree. Build directory: build/<preset>.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from advent import host
from advent.proc import ROOT

CONFIGS = ("debug", "release", "relwithdebinfo")
COMPILERS = ("gcc", "clang", "msvc", "appleclang")

DEFAULT_COMPILER = {"linux": "gcc", "macos": "appleclang", "windows": "msvc"}

BUILD_ROOT = ROOT / "build"
DOCS_DIR = BUILD_ROOT / "docs"


def preset_name(platform: Optional[str] = None, config: str = "debug", compiler: Optional[str] = None) -> str:
	"""'linux-debug' for the default compiler, 'linux-clang-debug' otherwise."""
	platform = platform or host.current_platform()
	compiler = compiler or DEFAULT_COMPILER.get(platform)
	if compiler == DEFAULT_COMPILER.get(platform):
		return f"{platform}-{config}"
	return f"{platform}-{compiler}-{config}"


def build_dir(preset: str) -> Path:
	return BUILD_ROOT / preset


def existing_build_dirs() -> list:
	if not BUILD_ROOT.is_dir():
		return []
	return sorted(p for p in BUILD_ROOT.iterdir() if p.is_dir() and (p / "CMakeCache.txt").exists())
