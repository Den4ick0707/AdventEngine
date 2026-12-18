"""./advent doctor — checks tools, versions, git configuration and the Vulkan environment."""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from typing import List, NamedTuple, Optional, Tuple

from advent import host, proc, ui
from advent.cli import add_command


class Tool(NamedTuple):
	name: str
	purpose: str
	required: bool
	min_version: Optional[Tuple[int, ...]] = None
	version_args: Tuple[str, ...] = ("--version",)


CLANG_FORMAT_MAJOR = 23
CMAKE_FORMAT_VERSION = (0, 6, 13)

TOOLS: List[Tool] = [
	Tool("git", "репозиторій", True),
	Tool("git-lfs", "ресурси (Git LFS)", True, version_args=("version",)),
	Tool("cmake", "збірка", True, (3, 25)),
	Tool("ninja", "збірка", True),
	Tool("clang-format", "форматування C++", True, (18,)),
	Tool("cmake-format", "форматування CMake", True),
	Tool("clang-tidy", "аналіз коду", False, (18,)),
	Tool("clangd", "автодоповнення в редакторі", False),
	Tool("glslc", "компіляція шейдерів", False),
	Tool("ccache", "кешування збірки", False),
	Tool("doxygen", "документація", False, (1, 10)),
	Tool("dot", "діаграми в документації", False, version_args=("-V",)),
	Tool("vulkaninfo", "діагностика Vulkan", False, version_args=("--summary",)),
	Tool("uv", "керування фіксованими інструментами Python", False),
	Tool("gh", "CI та GitHub з командного рядка", False),
]
if host.current_platform() == "linux":
	TOOLS.insert(10, Tool("mold", "швидкий лінкер (Linux)", False))

_VERSION_RE = re.compile(r"(\d+)\.(\d+)(?:\.(\d+))?")


def _version(tool: Tool) -> Optional[Tuple[int, ...]]:
	text = proc.capture_text([tool.name, *tool.version_args], include_stderr=(tool.name == "dot"))
	if text is None:
		return None
	match = _VERSION_RE.search(text)
	if not match:
		return ()
	return tuple(int(part) for part in match.groups() if part is not None)


def _compiler_version(compiler: str) -> Optional[Tuple[int, ...]]:
	if compiler == "cl":
		try:
			result = proc.capture([compiler])
		except (FileNotFoundError, PermissionError, OSError):
			return None
		text = (result.stdout + result.stderr).decode("utf-8", errors="replace")
	else:
		text = proc.capture_text([compiler, "--version"])
	if text is None:
		return None
	match = _VERSION_RE.search(text)
	if not match:
		return None
	return tuple(int(part) for part in match.groups() if part is not None)


def _compiler() -> Tuple[bool, str]:
	plat = host.current_platform()
	candidates = {"linux": ["g++", "clang++"], "macos": ["clang++"], "windows": ["cl", "clang-cl", "clang++"]}
	found = [c for c in candidates.get(plat, ["c++"]) if proc.which(c)]
	if found:
		details: List[str] = []
		any_valid = False
		min_versions = {
			"linux": {"g++": (14,), "clang++": (18,)},
			"macos": {"clang++": (16,)},
			"windows": {"cl": (19, 40)},
		}.get(plat, {})
		for comp in found:
			ver = _compiler_version(comp)
			if ver:
				ver_str = ".".join(map(str, ver[:2]))
				need = min_versions.get(comp)
				if need and ver < need:
					need_str = ".".join(map(str, need))
					details.append(f"{comp} {ver_str} (потрібна {need_str}+)")
				else:
					details.append(f"{comp} {ver_str}")
					any_valid = True
			else:
				details.append(comp)
				any_valid = True
		return any_valid, ", ".join(details)
	if plat == "windows":
		# cl.exe is only in PATH inside a "Developer PowerShell"; look for a Visual Studio install instead.
		program_files = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
		vswhere = Path(program_files) / "Microsoft Visual Studio" / "Installer" / "vswhere.exe"
		text = proc.capture_text([
			vswhere, "-latest", "-products", "*",
			"-requires", "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
			"-property", "displayName",
		])
		if text and text.strip():
			return True, text.strip()
	return False, "не знайдено"


def check_tools(show_optional: bool = True) -> bool:
	"""Prints the tools table. Returns False if a required tool is missing or too old."""
	all_ok = True
	for tool in TOOLS:
		if not tool.required and not show_optional:
			continue
		path = proc.which(tool.name)
		if tool.name == "ccache" and path is None:
			alt = proc.which("sccache")
			if alt is not None:
				ver = _version(Tool("sccache", tool.purpose, False))
				ver_text = ".".join(map(str, ver)) if ver else "?"
				print(f"{ui.green('✓')} {'sccache':<14} {ver_text}")
				continue
		label = f"{tool.name:<14}"
		if path is None:
			mark = ui.red("✗") if tool.required else ui.yellow("–")
			print(f"{mark} {label} {ui.dim('немає')}  {ui.dim('(' + tool.purpose + ')')}")
			install = host.install_hint(tool.name)
			if install:
				ui.hint(f"встановити: {install}")
			all_ok = all_ok and not tool.required
			continue
		version = _version(tool)
		if tool.name == "vulkaninfo" and version is None:
			print(f"{ui.yellow('–')} {label} {ui.dim('немає драйвера / Vulkan недоступний')}")
			continue
		version_text = ".".join(map(str, version)) if version else "?"
		if tool.min_version and version and version < tool.min_version:
			need = ".".join(map(str, tool.min_version))
			mark = ui.red("✗") if tool.required else ui.yellow("⚠")
			print(f"{mark} {label} {version_text}  {ui.yellow('потрібна ' + need + '+')}")
			all_ok = all_ok and not tool.required
		elif tool.name == "clang-format" and version and version[0] != CLANG_FORMAT_MAJOR:
			print(f"{ui.yellow('⚠')} {label} {version_text}  {ui.yellow(f'у CI використовується {CLANG_FORMAT_MAJOR}.x')}")
			ui.hint(f'синхронізувати: uv tool install "clang-format=={CLANG_FORMAT_MAJOR}.*"')
		elif tool.name == "cmake-format" and version and version[:3] != CMAKE_FORMAT_VERSION:
			pinned = ".".join(map(str, CMAKE_FORMAT_VERSION))
			print(f"{ui.yellow('⚠')} {label} {version_text}  {ui.yellow(f'у CI використовується {pinned}')}")
			ui.hint(f'синхронізувати: uv tool install "cmakelang[YAML]=={pinned}"')
		else:
			print(f"{ui.green('✓')} {label} {version_text}")

	has_compiler, compiler_text = _compiler()
	mark = ui.green("✓") if has_compiler else ui.red("✗")
	print(f"{mark} {'компілятор':<14} {compiler_text}")
	return all_ok and has_compiler


def _check_git() -> bool:
	good = True
	hooks = proc.capture_text(["git", "config", "--get", "core.hooksPath"])
	hooks_val = hooks.strip() if hooks else ""
	if hooks_val.startswith("./"):
		hooks_val = hooks_val[2:]
	if hooks_val == ".githooks":
		ui.ok("git-хуки увімкнені")
	else:
		ui.warn("git-хуки не увімкнені — виконай ./advent setup")
		good = False
	template = proc.capture_text(["git", "config", "--get", "commit.template"])
	tmpl_val = template.strip() if template else ""
	if tmpl_val.startswith("./"):
		tmpl_val = tmpl_val[2:]
	if tmpl_val == ".gitmessage":
		ui.ok("шаблон коміту увімкнений")
	else:
		ui.warn("шаблон коміту не увімкнений — виконай ./advent setup")
		good = False
	lfs = proc.capture_text(["git", "config", "--get", "filter.lfs.process"])
	if lfs:
		ui.ok("Git LFS налаштований")
	else:
		ui.warn("Git LFS не налаштований — виконай ./advent setup")
		good = False
	if host.current_platform() == "windows":
		claude_skills = proc.ROOT / ".claude" / "skills"
		if not claude_skills.is_dir():
			ui.warn(".claude/skills не є симлінком/папкою (увімкни Developer Mode і git config core.symlinks true)")
	return good


def _check_vulkan() -> None:
	text = proc.capture_text(["vulkaninfo", "--summary"])
	if text is None:
		ui.warn("vulkaninfo недоступний або Vulkan-драйвер не знайдено")
		if host.current_platform() == "macos":
			ui.hint("на macOS потрібні vulkan-loader і MoltenVK: brew install vulkan-loader molten-vk")
		return
	api = re.search(r"Vulkan Instance Version:\s*([\d.]+)", text)
	gpus = re.findall(r"deviceName\s*=\s*(.+)", text)
	ui.ok(f"Vulkan {api.group(1) if api else '?'}")
	if gpus:
		for gpu in gpus:
			ui.hint(f"GPU: {gpu.strip()}")
	else:
		ui.warn("GPU з підтримкою Vulkan не знайдено")
	if "VK_LAYER_KHRONOS_validation" in text:
		ui.ok("VK_LAYER_KHRONOS_validation доступний")
	else:
		ui.warn("VK_LAYER_KHRONOS_validation не знайдено — потрібен для налагодження рендера")
		plat = host.current_platform()
		if plat == "linux":
			distro = host.linux_distro()
			hint = {
				"arch": "sudo pacman -S vulkan-validation-layers",
				"debian": "sudo apt install vulkan-validationlayers",
				"fedora": "sudo dnf install vulkan-validation-layers",
			}.get(distro)
			if hint:
				ui.hint(f"встановити: {hint}")
		elif plat == "macos":
			ui.hint("встановити: Vulkan SDK (https://vulkan.lunarg.com/)")
		elif plat == "windows":
			ui.hint("встановити: Vulkan SDK (https://vulkan.lunarg.com/)")


def run(args) -> int:
	ui.header("Система")
	print(f"  {host.describe()}, Python {sys.version.split()[0]}")
	print()
	ui.header("Інструменти")
	tools_ok = check_tools()
	print()
	ui.header("Репозиторій")
	git_ok = _check_git()
	print()
	ui.header("Vulkan")
	_check_vulkan()
	print()
	if not tools_ok:
		ui.error("бракує обов'язкових інструментів (✗). Встановлення: docs/Tooling.md")
		return 1
	if not git_ok:
		ui.warn("репозиторій налаштований не повністю: ./advent setup")
		return 1
	ui.ok("усе готово до роботи")
	return 0


def register(subparsers, common) -> None:
	parser = add_command(
		subparsers, common, "doctor",
		help="перевірити інструменти, налаштування git і Vulkan",
		description="Показує, які інструменти встановлені і яких версій, чи налаштований репозиторій\n"
		            "і чи бачить система GPU через Vulkan. Для відсутнього — підказує команду встановлення.",
	)
	parser.set_defaults(func=run)
