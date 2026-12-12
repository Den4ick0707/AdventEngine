"""./advent ide — prepare the project for an editor / IDE."""

from __future__ import annotations

import os
import shutil

from advent import host, presets, proc, ui
from advent.cli import add_command


def _nvim(args) -> int:
	"""clangd looks for compile_commands.json in the project root: link it from the build directory."""
	preset = presets.preset_name(host.current_platform(), args.config, args.compiler)
	source = presets.build_dir(preset) / "compile_commands.json"
	target = proc.ROOT / "compile_commands.json"

	if not source.exists():
		raise ui.AdventError(
			f"{source.relative_to(proc.ROOT)} ще немає — спершу збери проєкт: ./advent build"
			+ ("" if args.config == "debug" else f" -c {args.config}")
		)
	if proc.dry_run:
		print(ui.dim("[dry-run] ") + f"{target.name} → {source.relative_to(proc.ROOT)}")
		return 0
	if target.is_symlink() or target.exists():
		target.unlink()
	try:
		os.symlink(source.relative_to(proc.ROOT), target)
		ui.ok(f"compile_commands.json → {source.relative_to(proc.ROOT)}")
	except OSError:
		# Windows without Developer Mode cannot create symlinks: fall back to a copy.
		shutil.copyfile(source, target)
		ui.ok(f"compile_commands.json скопійовано з {source.relative_to(proc.ROOT)}")
		ui.hint("це копія: після зміни списку файлів повтори ./advent ide nvim")
	ui.hint("перезапусти clangd у Neovim: :LspRestart")
	return 0


def run(args) -> int:
	if args.editor == "nvim":
		return _nvim(args)
	raise ui.AdventError(f"генерація проєкту для {args.editor} з'явиться разом із каркасом CMake")


def register(subparsers, common) -> None:
	parser = add_command(
		subparsers, common, "ide",
		help="підготувати проєкт для редактора (nvim, xcode, vs)",
		description="nvim  — посилання на compile_commands.json у корені, щоб працював clangd\n"
		            "xcode — згенерувати проєкт Xcode (з'явиться разом із каркасом CMake)\n"
		            "vs    — згенерувати рішення Visual Studio (з'явиться разом із каркасом CMake)",
		epilog="приклади:\n"
		       "  ./advent ide nvim\n"
		       "  ./advent ide nvim -c release",
	)
	parser.add_argument("editor", choices=("nvim", "xcode", "vs"))
	parser.add_argument("-c", "--config", choices=presets.CONFIGS, default="debug", help="конфігурація (debug)")
	parser.add_argument("--compiler", choices=presets.COMPILERS, help="компілятор (за замовчуванням — типовий для ОС)")
	parser.set_defaults(func=run)
