"""./advent doctor — checks tools, versions, git configuration and the Vulkan environment."""

from __future__ import annotations

import re
import sys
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
	text = proc.capture_text([tool.name, *tool.version_args])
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
		min_versions = {"g++": (14,), "clang++": (18,)}
		for comp in found:
			ver = _compiler_version(comp)
			if ver:
				ver_str = ".".join(map(str, ver[:2]))
				need = min_versions.get(comp) if plat == "linux" else None
				if need and ver < need:
					details.append(f"{comp} {ver_str} (потрібна {need[0]}+)")
				else:
					details.append(f"{comp} {ver_str}")
					any_valid = True
			else:
				details.append(comp)
				any_valid = True
		return any_valid, ", ".join(details)
	if plat == "windows":
		# cl.exe is only in PATH inside a "Developer PowerShell"; look for a Visual Studio install instead.
		vswhere = r"C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe"
		text = proc.capture_text([vswhere, "-latest", "-property", "displayName"])
		if text:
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
		version_text = ".".join(map(str, version)) if version else "?"
		if tool.min_version and version and version < tool.min_version:
			need = ".".join(map(str, tool.min_version))
			mark = ui.red("✗") if tool.required else ui.yellow("⚠")
			print(f"{mark} {label} {version_text}  {ui.yellow('потрібна ' + need + '+')}")
			all_ok = all_ok and not tool.required
		elif tool.name == "clang-format" and version and version[0] != CLANG_FORMAT_MAJOR:
			print(f"{ui.yellow('⚠')} {label} {version_text}  {ui.yellow(f'у CI використовується {CLANG_FORMAT_MAJOR}.x')}")
			ui.hint(f'синхронізувати: uv tool install "clang-format=={CLANG_FORMAT_MAJOR}.*"')
		else:
			print(f"{ui.green('✓')} {label} {version_text}")

	has_compiler, compiler_text = _compiler()
	mark = ui.green("✓") if has_compiler else ui.red("✗")
	print(f"{mark} {'компілятор':<14} {compiler_text}")
	return all_ok and has_compiler


def _check_git() -> bool:
	good = True
	hooks = proc.capture_text(["git", "config", "--get", "core.hooksPath"])
	if hooks and hooks.strip() == ".githooks":
		ui.ok("git-хуки увімкнені")
	else:
		ui.warn("git-хуки не увімкнені — виконай ./advent setup")
		good = False
	template = proc.capture_text(["git", "config", "--get", "commit.template"])
	if template and template.strip() == ".gitmessage":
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
	return good


def _check_vulkan() -> None:
	text = proc.capture_text(["vulkaninfo", "--summary"])
	if text is None:
		ui.warn("vulkaninfo недоступний або Vulkan-драйвер не знайдено")
		if host.current_platform() == "macos":
			ui.hint("на macOS потрібен MoltenVK: brew install molten-vk")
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
