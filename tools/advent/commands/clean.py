"""./advent clean — remove build output."""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Optional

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
	try:
		shutil.rmtree(path)
	except OSError as e:
		raise ui.AdventError(f"не вдалося видалити {relative}: {e}") from None
	ui.ok(f"видалено {relative}")


def _prune_compile_commands_link(removing: Optional[Path] = None) -> None:
	link = presets.COMPILE_COMMANDS_LINK
	if not link.is_symlink():
		return
	would_break = False
	if not link.exists():
		would_break = True
	elif proc.dry_run and removing is not None:
		try:
			target = (link.parent / os.readlink(link)).resolve()
			target.relative_to(removing.resolve())
			would_break = True
		except (OSError, ValueError):
			would_break = False
	if would_break:
		if proc.dry_run:
			print(ui.dim("[dry-run] ") + "буде видалено бите посилання: compile_commands.json")
			return
		link.unlink()
		ui.ok("видалено бите посилання compile_commands.json")


def run(args) -> int:
	if args.all:
		_remove(presets.BUILD_ROOT)
		_prune_compile_commands_link(presets.BUILD_ROOT)
		return 0
	if args.docs:
		_remove(presets.DOCS_DIR)
		_remove(presets.BUILD_ROOT / "docs-gen")
		return 0
	target = presets.build_dir(presets.preset_from_args(args))
	_remove(target)
	_prune_compile_commands_link(target)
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
