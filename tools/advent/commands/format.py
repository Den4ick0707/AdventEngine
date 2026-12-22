"""./advent format — format C++ and CMake files (vendor/ is skipped)."""

from __future__ import annotations

from pathlib import Path
from typing import List

from advent import formatting, proc, ui
from advent.cli import add_command


def _project_files() -> List[str]:
	text = proc.capture_text(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"])
	if text is None:
		raise ui.AdventError("не вдалося отримати список файлів з git")
	return [entry for entry in text.split("\0") if entry]


def _changed_files() -> List[str]:
	# -z: NUL-separated, no quoting of unusual file names. Renames are "R  new\0old\0".
	text = proc.capture_text(["git", "status", "--porcelain", "-z", "--untracked-files=all"])
	if text is None:
		raise ui.AdventError("не вдалося отримати статус файлів з git")
	entries = text.split("\0")
	files = []
	i = 0
	while i < len(entries):
		entry = entries[i]
		i += 1
		if len(entry) < 4:
			continue
		files.append(entry[3:])
		if entry[0] in "RC" or entry[1] in "RC":
			i += 1  # skip the original path
	return files


def _resolve_input_files(raw_paths: List[str]) -> List[str]:
	seen = set()
	resolved: List[str] = []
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
				if not child.is_file():
					continue
				rel = child.relative_to(proc.ROOT).as_posix()
				if formatting.is_excluded(rel) or rel in seen:
					continue
				seen.add(rel)
				resolved.append(rel)
		else:
			rel = candidate.relative_to(proc.ROOT).as_posix()
			if rel not in seen:
				seen.add(rel)
				resolved.append(rel)
	return resolved


def run(args) -> int:
	if args.files:
		files = _resolve_input_files(args.files)
	elif args.changed:
		files = _changed_files()
	else:
		files = _project_files()

	targets = [f for f in files if formatting.kind(f) and (proc.ROOT / f).is_file()]
	kinds = {formatting.kind(f) for f in targets}
	for k in sorted(kinds):
		proc.require(formatting.TOOL_FOR_KIND[k], "форматування")

	unformatted = 0
	for path in targets:
		file = proc.ROOT / path
		original = file.read_bytes()
		formatted = formatting.format_content(path, original)
		if formatted == original:
			continue
		unformatted += 1
		if args.check:
			ui.error(f"не відформатовано: {path}")
		elif proc.dry_run:
			print(ui.dim("[dry-run] ") + f"буде відформатовано: {path}")
		else:
			file.write_bytes(formatted)
			ui.ok(f"відформатовано {path}")

	if args.check:
		if unformatted:
			ui.hint("виправити: ./advent format")
			return 1
		ui.ok(f"усе відформатовано ({len(targets)} файлів)")
	elif unformatted == 0:
		ui.ok(f"змін немає ({len(targets)} файлів)")
	return 0


def register(subparsers, common) -> None:
	parser = add_command(
		subparsers, common, "format",
		help="відформатувати C++ і CMake файли",
		description="Форматує C++ (clang-format) і CMake (cmake-format) файли проєкту. vendor/ не чіпає.",
		epilog="приклади:\n"
		       "  ./advent format                      усі файли проєкту\n"
		       "  ./advent format --changed            лише змінені (за git status)\n"
		       "  ./advent format engine/src/Log.cpp   конкретні файли\n"
		       "  ./advent format --check              лише перевірити (як у CI)",
	)
	parser.add_argument("files", nargs="*", help="файли для форматування (за замовчуванням — усі)")
	parser.add_argument("--check", action="store_true", help="нічого не змінювати; код 1, якщо щось не відформатовано")
	parser.add_argument("--changed", action="store_true", help="лише файли, змінені відносно останнього коміту")
	parser.set_defaults(func=run)
