"""CMake presets: choosing a preset, configuring and building through it.

Preset names are defined in CMakePresets.json: <os>-<config>, <os>-<compiler>-<config> for a non-default
compiler, <os>-asan for sanitizers. Build directory: build/<preset>. ./advent never builds without a preset,
so IDEs, CI and ./advent always build the same way.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from advent import host, proc, ui
from advent.proc import ROOT

CONFIGS = ("debug", "release", "relwithdebinfo")
COMPILERS = ("gcc", "clang", "msvc", "appleclang")

DEFAULT_COMPILER = {"linux": "gcc", "macos": "appleclang", "windows": "msvc"}

BUILD_ROOT = ROOT / "build"
DOCS_DIR = BUILD_ROOT / "docs"
PRESETS_FILE = ROOT / "CMakePresets.json"

# ./advent target name -> CMake target name (base targets; apps/* are added dynamically).
TARGETS: Dict[str, Optional[str]] = {
	"all": None,
	"engine": "advent_engine",
	"sandbox": "advent_sandbox",
	"tests": "advent_tests",
	"shaders": "advent_shaders",
}


def build_targets() -> Dict[str, Optional[str]]:
	"""Returns ./advent build -t choices, merging discovered apps/*/CMakeLists.txt targets."""
	merged: Dict[str, Optional[str]] = dict(TARGETS)
	apps_dir = ROOT / "apps"
	if apps_dir.is_dir():
		for child in sorted(apps_dir.iterdir()):
			if child.is_dir() and (child / "CMakeLists.txt").is_file():
				merged.setdefault(child.name, f"advent_{child.name}")
	return merged


def preset_name(config: str = "debug", compiler: Optional[str] = None, sanitize: bool = False) -> str:
	"""Preset for the current OS: 'linux-debug', 'linux-clang-release', 'linux-clang-asan', 'macos-asan'..."""
	platform = host.current_platform()
	default_compiler = DEFAULT_COMPILER.get(platform)
	compiler = compiler or default_compiler
	if sanitize:
		if config != "debug":
			ui.warn(f"--sanitize використовує Debug-пресет (параметр -c {config} ігнорується)")
		if compiler == default_compiler:
			return f"{platform}-asan"
		return f"{platform}-{compiler}-asan"
	if compiler == default_compiler:
		return f"{platform}-{config}"
	return f"{platform}-{compiler}-{config}"


def preset_from_args(args) -> str:
	return preset_name(
		getattr(args, "config", "debug"), getattr(args, "compiler", None), getattr(args, "sanitize", False)
	)


def available_presets(buildable_only: bool = False) -> List[str]:
	"""Configure presets that are visible on this OS."""
	try:
		data = json.loads(PRESETS_FILE.read_text(encoding="utf-8"))
	except OSError:
		return []
	system = {"linux": "Linux", "macos": "Darwin", "windows": "Windows"}.get(host.current_platform())
	presets = {p["name"]: p for p in data.get("configurePresets", [])}
	buildable = {p.get("configurePreset") for p in data.get("buildPresets", [])}

	def matches(preset: dict) -> bool:
		condition = preset.get("condition")
		if condition:
			if condition.get("type") != "equals" or condition.get("lhs") != "${hostSystemName}":
				return False
			if condition.get("rhs") != system:
				return False
		parents = preset.get("inherits", [])
		parents = [parents] if isinstance(parents, str) else parents
		return all(matches(presets[p]) for p in parents if p in presets)

	return [
		name
		for name, p in presets.items()
		if not p.get("hidden") and matches(p) and (not buildable_only or name in buildable)
	]


def build_dir(preset: str) -> Path:
	return BUILD_ROOT / preset


def check_preset(preset: str, *, buildable_only: bool = False) -> None:
	if not PRESETS_FILE.exists():
		raise ui.AdventError("немає CMakePresets.json")
	available = available_presets(buildable_only=buildable_only)
	if preset not in available:
		raise ui.AdventError(
			f"пресета «{preset}» немає для цієї ОС.\n  Доступні: " + ", ".join(p for p in available if "-" in p)
		)


# ---------- MSVC environment (Windows) ----------


def ensure_msvc_environment() -> None:
	"""Ninja + MSVC need the Visual Studio developer environment; load it if cl.exe is not in PATH."""
	if host.current_platform() != "windows" or proc.which("cl"):
		return
	program_files = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
	vswhere = Path(program_files) / "Microsoft Visual Studio" / "Installer" / "vswhere.exe"
	install = proc.capture_text([
		vswhere, "-latest", "-products", "*",
		"-requires", "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
		"-property", "installationPath",
	])
	if not install or not install.strip():
		raise ui.AdventError(
			"не знайдено Visual Studio з C++ (cl.exe).\n"
			"  Встанови Visual Studio 2022+ з «Desktop development with C++» або запусти з Developer PowerShell."
		)
	vcvars = Path(install.strip()) / "VC" / "Auxiliary" / "Build" / "vcvars64.bat"
	ui.step("завантажую середовище MSVC (vcvars64)")
	# Use /d /s /c + chcp 65001 so quoted paths with spaces and non-ASCII env vars stay UTF-8 clean.
	result = subprocess.run(
		["cmd.exe", "/d", "/s", "/c", f'chcp 65001 >nul && call "{vcvars}" >nul && set'],
		capture_output=True,
		text=True,
		encoding="utf-8",
		errors="replace",
	)
	if result.returncode != 0:
		raise ui.AdventError(f"не вдалося виконати {vcvars}")
	for line in result.stdout.splitlines():
		key, sep, value = line.partition("=")
		if sep and key:
			os.environ[key] = value


# ---------- configure / build ----------


def cache_value(preset: str, key: str) -> Optional[str]:
	"""Returns the cached value for `key` from build/<preset>/CMakeCache.txt, or None if missing."""
	cache = build_dir(preset) / "CMakeCache.txt"
	if not cache.is_file():
		return None
	prefix = f"{key}:"
	try:
		lines = cache.read_text(encoding="utf-8", errors="replace").splitlines()
	except OSError:
		return None
	for line in lines:
		if line.startswith(prefix) and "=" in line:
			return line.split("=", 1)[1]
	return None


def configure(
	preset: str,
	fresh: bool = False,
	force: bool = False,
	extra_args: Sequence[str] = (),
	*,
	buildable_only: bool = False,
) -> None:
	check_preset(preset, buildable_only=buildable_only)
	if not proc.dry_run:
		ensure_msvc_environment()
	if fresh or force or extra_args or not (build_dir(preset) / "CMakeCache.txt").exists():
		ui.step(f"конфігурую {preset}")
		cmd = ["cmake", "--preset", preset]
		if fresh:
			cmd.append("--fresh")
		cmd.extend(extra_args)
		proc.run(cmd)
	refresh_compile_commands_link(preset)


def build(
	preset: str,
	targets: Sequence[Optional[str]] = (None,),
	fresh: bool = False,
	warnings_as_errors: Optional[bool] = None,
) -> None:
	proc.require("cmake", "збірка")
	cached_werror = cache_value(preset, "ADVENT_WARNINGS_AS_ERRORS")
	if warnings_as_errors is True:
		needs_werror = fresh or cached_werror != "ON"
		extra: Sequence[str] = ("-DADVENT_WARNINGS_AS_ERRORS=ON",) if needs_werror else ()
		force = needs_werror
	elif warnings_as_errors is False and cached_werror == "ON":
		extra = ("-DADVENT_WARNINGS_AS_ERRORS=OFF",)
		force = True
	else:
		# warnings_as_errors=None preserves the cached setting (e.g. test/run/shaders after build -W).
		extra = ()
		force = False
	configure(preset, fresh=fresh, force=force, extra_args=extra, buildable_only=True)
	cmd: List[str] = ["cmake", "--build", "--preset", preset]
	names = [t for t in targets if t]
	if names:
		cmd += ["--target", *names]
	ui.step(f"збираю {preset}" + (f" ({', '.join(names)})" if names else ""))
	proc.run(cmd)


def executable(preset: str, target: str, config: str = "debug") -> Path:
	suffix = ".exe" if host.current_platform() == "windows" else ""
	bin_dir = build_dir(preset) / "bin"
	direct = bin_dir / f"{target}{suffix}"
	if direct.exists():
		return direct
	# Multi-config generators (Xcode, Visual Studio) put binaries in bin/<Config>/.
	config_map = {"debug": "Debug", "release": "Release", "relwithdebinfo": "RelWithDebInfo"}
	multi = bin_dir / config_map.get(config, "Debug") / f"{target}{suffix}"
	return multi if multi.exists() else direct


# ---------- compile_commands.json for clangd ----------

COMPILE_COMMANDS_LINK = ROOT / "compile_commands.json"


def link_compile_commands(preset: str) -> Path:
	"""Points <root>/compile_commands.json to the preset's file (a copy where symlinks are not allowed)."""
	source = build_dir(preset) / "compile_commands.json"
	if not source.exists():
		raise ui.AdventError(f"не знайдено {source.relative_to(ROOT)} — спочатку збери або сконфігуруй {preset}")
	if COMPILE_COMMANDS_LINK.is_symlink() or COMPILE_COMMANDS_LINK.exists():
		COMPILE_COMMANDS_LINK.unlink()
	try:
		os.symlink(source.relative_to(ROOT), COMPILE_COMMANDS_LINK)
	except OSError:
		import shutil

		shutil.copyfile(source, COMPILE_COMMANDS_LINK)
	return source


def refresh_compile_commands_link(preset: str) -> None:
	"""If the user opted in (./advent ide nvim), keep compile_commands.json in sync with the last built preset."""
	source = build_dir(preset) / "compile_commands.json"
	if proc.dry_run or not source.exists():
		return
	if COMPILE_COMMANDS_LINK.is_symlink():
		current = os.readlink(COMPILE_COMMANDS_LINK)
		target = str(source.relative_to(ROOT))
		if current == target:
			return
		# Keep an active Clang compile_commands.json when running GCC/ASan builds so clangd stays stable.
		if "-clang-" in current and "-clang-" not in target and COMPILE_COMMANDS_LINK.exists():
			return
		link_compile_commands(preset)
		ui.hint(f"compile_commands.json → {target}")
	elif COMPILE_COMMANDS_LINK.is_file():
		if COMPILE_COMMANDS_LINK.read_bytes() != source.read_bytes():
			import shutil

			shutil.copyfile(source, COMPILE_COMMANDS_LINK)
			ui.hint(f"compile_commands.json оновлено → {source.relative_to(ROOT)}")


def add_build_options(parser, targets: bool = True) -> None:
	"""Options shared by build / run / test / lint / shaders / clean."""
	parser.add_argument("-c", "--config", choices=CONFIGS, default="debug",
	                    help="конфігурація: debug (за замовчуванням), release, relwithdebinfo")
	parser.add_argument("--compiler", choices=COMPILERS,
	                    help="компілятор (за замовчуванням — типовий для ОС: gcc / appleclang / msvc)")
	parser.add_argument("--sanitize", action="store_true",
	                    help="debug із AddressSanitizer і UndefinedBehaviorSanitizer (Linux, macOS)")
	parser.add_argument("--fresh", action="store_true", help="переконфігурувати CMake з нуля")
	if targets:
		parser.add_argument("-t", "--target", choices=tuple(build_targets()), default="all", help="ціль збірки (all)")
