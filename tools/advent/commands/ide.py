"""./advent ide — prepare the project for an editor / IDE."""

from __future__ import annotations

import os

from advent import host, presets, proc, ui
from advent.cli import add_command


def _nvim(args) -> int:
	"""clangd looks for compile_commands.json in the project root: link it from the build directory."""
	preset = presets.preset_from_args(args)
	presets.configure(preset, fresh=args.fresh)
	if proc.dry_run:
		print(ui.dim("[dry-run] ") + f"compile_commands.json → build/{preset}/compile_commands.json")
		return 0
	source = presets.link_compile_commands(preset)
	kind = "посилання" if presets.COMPILE_COMMANDS_LINK.is_symlink() else "копія"
	ui.ok(f"compile_commands.json ({kind}) → {source.relative_to(proc.ROOT)}")
	if kind == "посилання":
		ui.hint("./advent build з іншим пресетом сам переведе посилання на нього")
	else:
		ui.hint("це копія (немає прав на symlink): ./advent build оновлює її автоматично")
	ui.hint("перезапусти clangd у Neovim: :LspRestart")
	return 0


def _open(path) -> None:
	if proc.dry_run:
		return
	if host.current_platform() == "macos":
		proc.run(["open", str(path)], check=False)
	elif host.current_platform() == "windows":
		if hasattr(os, "startfile"):
			os.startfile(str(path))  # type: ignore[attr-defined]
		else:
			proc.run(["cmd.exe", "/c", "start", "", str(path)], check=False)


def _xcode(args) -> int:
	if host.current_platform() != "macos":
		raise ui.AdventError("проєкт Xcode генерується лише на macOS")
	presets.configure("macos-xcode", fresh=args.fresh, force=True)
	project = presets.build_dir("macos-xcode") / "AdventEngine.xcodeproj"
	if not proc.dry_run:
		ui.ok(f"проєкт Xcode: {project.relative_to(proc.ROOT)}")
		ui.hint("файли .xcodeproj не комітимо; після зміни CMakeLists.txt повтори ./advent ide xcode")
	if not args.no_open:
		_open(project)
	return 0


def _vs(args) -> int:
	if host.current_platform() != "windows":
		raise ui.AdventError("рішення Visual Studio генерується лише на Windows")
	presets.check_preset("windows-vs")
	proc.run(["cmake", "--preset", "windows-vs", *(["--fresh"] if args.fresh else [])])
	solution = presets.build_dir("windows-vs") / "AdventEngine.sln"
	if not solution.exists():
		candidates = sorted(presets.build_dir("windows-vs").glob("AdventEngine.sln*"))
		solution = candidates[0] if candidates else solution
	if not proc.dry_run:
		ui.ok(f"рішення Visual Studio: {solution.relative_to(proc.ROOT)}")
	if not args.no_open:
		_open(solution)
	return 0


def run(args) -> int:
	return {"nvim": _nvim, "xcode": _xcode, "vs": _vs}[args.editor](args)


def register(subparsers, common) -> None:
	parser = add_command(
		subparsers, common, "ide",
		help="підготувати проєкт для редактора (nvim, xcode, vs)",
		description="nvim  — compile_commands.json у корені, щоб працював clangd\n"
		            "xcode — згенерувати і відкрити проєкт Xcode (macOS)\n"
		            "vs    — згенерувати і відкрити рішення Visual Studio (Windows)",
		epilog="приклади:\n"
		       "  ./advent ide nvim\n"
		       "  ./advent ide nvim --compiler=clang\n"
		       "  ./advent ide xcode",
	)
	parser.add_argument("editor", choices=("nvim", "xcode", "vs"))
	parser.add_argument("--no-open", action="store_true", help="лише згенерувати, не відкривати IDE")
	presets.add_build_options(parser, targets=False)
	parser.set_defaults(func=run)
