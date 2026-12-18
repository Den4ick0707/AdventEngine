"""Host platform detection and per-OS install hints."""

from __future__ import annotations

import platform
import sys
from pathlib import Path
from typing import Dict, Optional


def current_platform() -> str:
	if sys.platform.startswith("linux"):
		return "linux"
	if sys.platform == "darwin":
		return "macos"
	if sys.platform in ("win32", "cygwin", "msys"):
		return "windows"
	return sys.platform


def linux_distro() -> str:
	"""'arch', 'debian' (Ubuntu, Mint...), 'fedora' or 'unknown'."""
	try:
		text = Path("/etc/os-release").read_text(encoding="utf-8")
	except OSError:
		return "unknown"
	fields: Dict[str, str] = {}
	for line in text.splitlines():
		if "=" in line:
			key, value = line.split("=", 1)
			fields[key] = value.strip().strip("\"'")
	ids = (fields.get("ID", "") + " " + fields.get("ID_LIKE", "")).split()
	for family in ("arch", "debian", "fedora"):
		if family in ids or (family == "debian" and "ubuntu" in ids):
			return family
	return "unknown"


def describe() -> str:
	plat = current_platform()
	if plat == "linux":
		return f"Linux ({linux_distro()}), {platform.machine()}"
	if plat == "macos":
		return f"macOS {platform.mac_ver()[0]}, {platform.machine()}"
	if plat == "windows":
		return f"Windows {platform.release()}, {platform.machine()}"
	return plat


_CMAKE_FORMAT_TOOL = 'uv tool install "cmakelang[YAML]==0.6.13"'
_CLANG_FORMAT_TOOL = 'uv tool install "clang-format==23.*"'

# Install commands per package manager. None = see docs/Tooling.md.
_INSTALL: Dict[str, Dict[str, Optional[str]]] = {
	"git": {
		"arch": "sudo pacman -S git",
		"debian": "sudo apt install git",
		"fedora": "sudo dnf install git",
		"macos": "xcode-select --install",
		"windows": "winget install Git.Git",
	},
	"git-lfs": {
		"arch": "sudo pacman -S git-lfs",
		"debian": "sudo apt install git-lfs",
		"fedora": "sudo dnf install git-lfs",
		"macos": "brew install git-lfs",
		"windows": "winget install GitHub.GitLFS",
	},
	"cmake": {
		"arch": "sudo pacman -S cmake",
		"debian": "sudo apt install cmake",
		"fedora": "sudo dnf install cmake",
		"macos": "brew install cmake",
		"windows": "winget install Kitware.CMake",
	},
	"ninja": {
		"arch": "sudo pacman -S ninja",
		"debian": "sudo apt install ninja-build",
		"fedora": "sudo dnf install ninja-build",
		"macos": "brew install ninja",
		"windows": "winget install Ninja-build.Ninja",
	},
	"clang-format": {k: _CLANG_FORMAT_TOOL for k in ("arch", "debian", "fedora", "macos", "windows")},
	"clang-tidy": {
		"arch": "sudo pacman -S clang",
		"debian": "sudo apt install clang-tidy",
		"fedora": "sudo dnf install clang-tools-extra",
		"macos": "brew install llvm",
		"windows": "winget install LLVM.LLVM",
	},
	"clangd": {
		"arch": "sudo pacman -S clang",
		"debian": "sudo apt install clangd",
		"fedora": "sudo dnf install clang-tools-extra",
		"macos": "brew install llvm",
		"windows": "winget install LLVM.LLVM",
	},
	"cmake-format": {k: _CMAKE_FORMAT_TOOL for k in ("arch", "debian", "fedora", "macos", "windows")},
	"ccache": {
		"arch": "sudo pacman -S ccache",
		"debian": "sudo apt install ccache",
		"fedora": "sudo dnf install ccache",
		"macos": "brew install ccache",
		"windows": "winget install ccache.ccache",
	},
	"mold": {
		"arch": "sudo pacman -S mold",
		"debian": "sudo apt install mold",
		"fedora": "sudo dnf install mold",
	},
	"glslc": {
		"arch": "sudo pacman -S shaderc",
		"debian": "sudo apt install glslc",
		"fedora": "sudo dnf install glslc",
		"macos": "brew install shaderc",
		"windows": "Vulkan SDK: https://vulkan.lunarg.com/",
	},
	"doxygen": {
		"arch": "sudo pacman -S doxygen",
		"debian": "sudo apt install doxygen",
		"fedora": "sudo dnf install doxygen",
		"macos": "brew install doxygen",
		"windows": "winget install DimitriVanHeesch.Doxygen",
	},
	"dot": {
		"arch": "sudo pacman -S graphviz",
		"debian": "sudo apt install graphviz",
		"fedora": "sudo dnf install graphviz",
		"macos": "brew install graphviz",
		"windows": "winget install Graphviz.Graphviz",
	},
	"vulkaninfo": {
		"arch": "sudo pacman -S vulkan-tools",
		"debian": "sudo apt install vulkan-tools",
		"fedora": "sudo dnf install vulkan-tools",
		"macos": "brew install vulkan-loader molten-vk vulkan-tools",
		"windows": "Vulkan SDK: https://vulkan.lunarg.com/",
	},
	"gh": {
		"arch": "sudo pacman -S github-cli",
		"debian": "sudo apt install gh",
		"fedora": "sudo dnf install gh",
		"macos": "brew install gh",
		"windows": "winget install GitHub.cli",
	},
	"uv": {
		"arch": "sudo pacman -S uv",
		"debian": "curl -LsSf https://astral.sh/uv/install.sh | sh",
		"fedora": "sudo dnf install uv",
		"macos": "brew install uv",
		"windows": "winget install astral-sh.uv",
	},
}


def install_hint(tool: str) -> Optional[str]:
	plat = current_platform()
	key = linux_distro() if plat == "linux" else plat
	hint = _INSTALL.get(tool, {}).get(key)
	if hint is None and plat == "linux":
		if tool == "clang-format":
			return _CLANG_FORMAT_TOOL
		if tool == "cmake-format":
			return _CMAKE_FORMAT_TOOL
	return hint
