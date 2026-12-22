"""./advent lint — clang-tidy on engine code."""

from __future__ import annotations

import concurrent.futures
import os
from pathlib import Path
from typing import List, Optional

from advent import host, presets, proc, ui
from advent.cli import add_command

SOURCE_DIRS = ("engine/", "apps/", "tests/")
_HEADER_SUFFIXES = (".hpp", ".h", ".inl")


def _source_suffixes() -> tuple:
	if host.current_platform() == "macos":
		return (".cpp", ".mm", ".c")
	return (".cpp", ".c")


def _is_source(path: str) -> bool:
	return path.lower().endswith(_source_suffixes()) and path.startswith(SOURCE_DIRS)


def _all_sources() -> List[str]:
	text = proc.capture_text(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"]) or ""
	return [f for f in text.split("\0") if f and _is_source(f) and (proc.ROOT / f).is_file()]


def _collect_dir_sources(base: Path) -> List[str]:
	if not base.is_dir():
		return []
	out: List[str] = []
	for child in base.rglob("*"):
		if child.is_file():
			rel = child.relative_to(proc.ROOT).as_posix()
			if _is_source(rel):
				out.append(rel)
	return out


def _expand_header_modules(paths: List[str]) -> List[str]:
	sources = set()
	for raw in paths:
		norm = raw.replace("\\", "/")
		if _is_source(norm) and (proc.ROOT / norm).exists():
			sources.add(norm)
		elif norm.startswith("engine/include/advent/") and norm.lower().endswith(_HEADER_SUFFIXES):
			parts = norm.split("/")
			if len(parts) >= 4:
				for base in (proc.ROOT / "engine" / "src" / parts[3], proc.ROOT / "tests" / parts[3]):
					sources.update(_collect_dir_sources(base))
		elif norm.startswith("engine/src/") and norm.lower().endswith(_HEADER_SUFFIXES):
			parts = norm.split("/")
			if len(parts) >= 3:
				sources.update(_collect_dir_sources(proc.ROOT / "engine" / "src" / parts[2]))
		elif norm.startswith(("apps/", "tests/")) and norm.lower().endswith(_HEADER_SUFFIXES):
			parts = norm.split("/")
			if norm.startswith("apps/") and len(parts) >= 2:
				sources.update(_collect_dir_sources(proc.ROOT / "apps" / parts[1]))
			elif norm.startswith("tests/"):
				sources.update(_collect_dir_sources(proc.ROOT / "tests"))
	return sorted(sources)


def _resolve_explicit_files(raw_paths: List[str]) -> List[str]:
	candidates: List[str] = []
	for raw in raw_paths:
		raw_p = Path(raw)
		if raw_p.is_absolute():
			candidate = raw_p.resolve()
		elif (Path.cwd() / raw_p).exists():
			candidate = (Path.cwd() / raw_p).resolve()
		else:
			candidate = (proc.ROOT / raw_p).resolve()
		if not candidate.exists():
			raise ui.AdventError(f"файл або папка не знайдено: {raw}")
		try:
			candidate.relative_to(proc.ROOT)
		except ValueError:
			raise ui.AdventError(f"шлях поза межами репозиторію: {raw}") from None
		if candidate.is_dir():
			for child in sorted(candidate.rglob("*")):
				if child.is_file():
					candidates.append(child.relative_to(proc.ROOT).as_posix())
		else:
			candidates.append(candidate.relative_to(proc.ROOT).as_posix())
	return _expand_header_modules(candidates)


def _changed_sources(base: Optional[str] = None) -> List[str]:
	changed = set()
	if base:
		verified = proc.capture_text(["git", "rev-parse", "--verify", base])
		if not verified or not verified.strip():
			raise ui.AdventError(f"гілку або коміт «{base}» не знайдено")
		merge_base = (proc.capture_text(["git", "merge-base", base, "HEAD"]) or "").strip()
		ref = merge_base or base
		changed.update(f for f in (proc.capture_text(["git", "diff", "--name-only", "-z", ref]) or "").split("\0") if f)
	else:
		changed.update(
			f for f in (proc.capture_text(["git", "diff", "--name-only", "-z", "HEAD"]) or "").split("\0") if f
		)
	changed.update(
		f
		for f in (proc.capture_text(["git", "ls-files", "-z", "--others", "--exclude-standard"]) or "").split("\0")
		if f
	)
	return _expand_header_modules(sorted(changed))


def run(args) -> int:
	proc.require("clang-tidy", "статичний аналіз")
	if host.current_platform() == "windows" and args.compiler in (None, "msvc"):
		ui.warn("clang-tidy найкраще працює з compile_commands.json від Clang/GCC; з MSVC можливі хибні помилки")
	# On Linux, prefer Clang's compile_commands.json when available: GCC-only warning flags and libstdc++
	# internals can confuse clang-tidy on C++23 code.
	compiler = args.compiler
	if compiler is None and host.current_platform() == "linux" and proc.which("clang++"):
		compiler = "clang"
	preset = presets.preset_name(args.config, compiler, args.sanitize)
	presets.configure(preset, fresh=args.fresh)

	if args.files:
		files = _resolve_explicit_files(args.files)
	elif args.all:
		files = _all_sources()
	else:
		files = _changed_sources(base=args.branch)
	if not files:
		ui.ok("змінених вихідних файлів немає (усі файли: ./advent lint --all, гілка: ./advent lint --branch)")
		return 0

	ui.step(f"clang-tidy ({preset}): {len(files)} файл(ів)")
	build = presets.build_dir(preset)
	cmd = ["clang-tidy", "-p", str(build), "--quiet"]
	# GCC compile_commands.json contains GCC-only warning flags (-Wduplicated-branches, -Wlogical-op, etc.)
	# that clang-tidy rejects unless unknown warning options are ignored.
	if host.current_platform() == "linux" and "-clang-" not in preset:
		cmd.append("--extra-arg=-Wno-unknown-warning-option")
	if args.fix:
		cmd.append("--fix")
	if args.warnings_as_errors:
		cmd.append("--warnings-as-errors=*")
	if proc.dry_run:
		print(ui.dim("[dry-run] ") + proc.format_command(cmd + files))
		return 0

	def check(file: str):
		return file, proc.capture(cmd + [file])

	problems = 0
	workers = 1 if args.fix else (os.cpu_count() or 4)
	with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
		for _file, result in pool.map(check, files):
			output = result.stdout.decode("utf-8", errors="replace").strip()
			findings = [
				line
				for line in output.splitlines()
				if ": warning: " in line or ": error: " in line or ": fatal error: " in line
			]
			stderr = result.stderr.decode("utf-8", errors="replace").strip()
			if findings:
				problems += len(findings)
				print(output)
				if result.returncode != 0 and stderr:
					print(stderr)
			elif result.returncode != 0:
				problems += 1
				print(stderr or output)
	if problems:
		ui.error(f"clang-tidy: зауважень — {problems}")
		return 1
	ui.ok("clang-tidy: зауважень немає")
	return 0


def register(subparsers, common) -> None:
	parser = add_command(
		subparsers, common, "lint",
		help="статичний аналіз коду (clang-tidy)",
		description="Запускає clang-tidy з правилами .clang-tidy. За замовчуванням — лише змінені файли.",
		epilog="приклади:\n"
		       "  ./advent lint                          змінені файли\n"
		       "  ./advent lint --all                    увесь код рушія\n"
		       "  ./advent lint engine/src/core/Log.cpp  конкретні файли\n"
		       "  ./advent lint --fix                    автоматично виправити, що можливо",
	)
	parser.add_argument("files", nargs="*", help="вихідні файли (за замовчуванням — змінені)")
	parser.add_argument("--all", action="store_true", help="перевірити весь код рушія")
	parser.add_argument("--branch", nargs="?", const="dev", default=None,
	                    help="перевірити файли, змінені відносно гілки (за замовчуванням dev)")
	parser.add_argument("--fix", action="store_true", help="застосувати автоматичні виправлення clang-tidy")
	parser.add_argument("-W", "--warnings-as-errors", action="store_true", help="вважати попередження помилками (для CI)")
	presets.add_build_options(parser, targets=False)
	parser.set_defaults(func=run)
