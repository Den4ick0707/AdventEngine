"""./advent clean — remove build output."""

from __future__ import annotations

import shutil
from pathlib import Path

from advent import presets, proc, ui
from advent.cli import add_command


def _remove(path: Path) -> None:
	relative = path.relative_to(proc.ROOT)
	if not path.exists():
		ui.hint(f"{relative} — вже немає")
		return
	if proc.dry_run:
		print(ui.dim("[dry-run] ") + f"буде видалено: {relative}")
		return
	shutil.rmtree(path)
	ui.ok(f"видалено {relative}")


def _prune_compile_commands_link() -> None:
	link = presets.COMPILE_COMMANDS_LINK
	if link.is_symlink() and not link.exists():
		if proc.dry_run:
			print(ui.dim("[dry-run] ") + "буде видалено бите посилання: compile_commands.json")
			return
		link.unlink()
		ui.ok("видалено бите посилання compile_commands.json")


def run(args) -> int:
	if args.all:
		_remove(presets.BUILD_ROOT)
		_prune_compile_commands_link()
		return 0
	if args.docs:
		_remove(presets.DOCS_DIR)
		_remove(presets.BUILD_ROOT / "docs-gen")
		return 0
	_remove(presets.build_dir(presets.preset_from_args(args)))
	_prune_compile_commands_link()
	return 0


def register(subparsers, common) -> None:
	parser = add_command(
		subparsers, common, "clean",
		help="видалити результати збірки",
		description="Видаляє папку збірки (build/<пресет>). Вихідний код не чіпає.",
		epilog="приклади:\n"
		       "  ./advent clean                    збірку debug для поточної ОС\n"
		       "  ./advent clean -c release         збірку release\n"
		       "  ./advent clean --docs             згенеровану документацію\n"
		       "  ./advent clean --all              усю папку build/",
	)
	parser.add_argument("-c", "--config", choices=presets.CONFIGS, default="debug", help="конфігурація (debug)")
	parser.add_argument("--compiler", choices=presets.COMPILERS, help="компілятор (за замовчуванням — типовий для ОС)")
	parser.add_argument("--sanitize", action="store_true", help="збірку з санітайзерами (<ОС>-asan)")
	parser.add_argument("--docs", action="store_true", help="видалити лише документацію (build/docs)")
	parser.add_argument("--all", action="store_true", help="видалити всю папку build/")
	parser.set_defaults(func=run)
