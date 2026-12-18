"""./advent lint — clang-tidy on engine code."""

from __future__ import annotations

import concurrent.futures
import os
from typing import List, Optional

from advent import host, presets, proc, ui
from advent.cli import add_command

SOURCE_DIRS = ("engine/", "apps/", "tests/")


def _is_source(path: str) -> bool:
	return path.endswith(".cpp") and path.startswith(SOURCE_DIRS)


def _all_sources() -> List[str]:
	text = proc.capture_text(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"]) or ""
	return [f for f in text.split("\0") if f and _is_source(f)]


def _expand_header_modules(paths: List[str]) -> List[str]:
	sources = set()
	for raw in paths:
		norm = raw.replace("\\", "/")
		if _is_source(norm) and (proc.ROOT / norm).exists():
			sources.add(norm)
		elif norm.startswith("engine/include/advent/") and norm.endswith((".hpp", ".h", ".inl")):
			parts = norm.split("/")
			if len(parts) >= 4:
				for base in (proc.ROOT / "engine" / "src" / parts[3], proc.ROOT / "tests" / parts[3]):
					if base.is_dir():
						for cpp in base.rglob("*.cpp"):
							sources.add(cpp.relative_to(proc.ROOT).as_posix())
		elif norm.startswith("engine/src/") and norm.endswith((".hpp", ".h", ".inl")):
			parts = norm.split("/")
			if len(parts) >= 3:
				mod_dir = proc.ROOT / "engine" / "src" / parts[2]
				if mod_dir.is_dir():
					for cpp in mod_dir.rglob("*.cpp"):
						sources.add(cpp.relative_to(proc.ROOT).as_posix())
	return sorted(sources)


def _changed_sources(base: Optional[str] = None) -> List[str]:
	changed = set()
	if base:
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
		files = args.files
	elif args.all:
		files = _all_sources()
	else:
		files = _changed_sources(base=args.branch)
	if not files:
		ui.ok("змінених .cpp файлів немає (усі файли: ./advent lint --all, гілка: ./advent lint --branch)")
		return 0

	ui.step(f"clang-tidy ({preset}): {len(files)} файл(ів)")
	build = presets.build_dir(preset)
	cmd = ["clang-tidy", "-p", str(build), "--quiet"]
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
			findings = [line for line in output.splitlines() if ": warning: " in line or ": error: " in line]
			stderr = result.stderr.decode("utf-8", errors="replace").strip()
			if findings:
				problems += len(findings)
				print(output)
				if result.returncode != 0 and stderr:
					print(stderr)
			elif result.returncode != 0:
				problems += 1
				print(stderr)
	if problems:
		ui.error(f"clang-tidy: зауважень — {problems}")
		return 1
	ui.ok("clang-tidy: зауважень немає")
	return 0


def register(subparsers, common) -> None:
	parser = add_command(
		subparsers, common, "lint",
		help="статичний аналіз коду (clang-tidy)",
		description="Запускає clang-tidy з правилами .clang-tidy. За замовчуванням — лише змінені .cpp файли.",
		epilog="приклади:\n"
		       "  ./advent lint                          змінені файли\n"
		       "  ./advent lint --all                    увесь код рушія\n"
		       "  ./advent lint engine/src/core/Log.cpp  конкретні файли\n"
		       "  ./advent lint --fix                    автоматично виправити, що можливо",
	)
	parser.add_argument("files", nargs="*", help="файли .cpp (за замовчуванням — змінені)")
	parser.add_argument("--all", action="store_true", help="перевірити весь код рушія")
	parser.add_argument("--branch", nargs="?", const="dev", default=None,
	                    help="перевірити файли, змінені відносно гілки (за замовчуванням dev)")
	parser.add_argument("--fix", action="store_true", help="застосувати автоматичні виправлення clang-tidy")
	parser.add_argument("--warnings-as-errors", action="store_true", help="вважати попередження помилками (для CI)")
	presets.add_build_options(parser, targets=False)
	parser.set_defaults(func=run)
