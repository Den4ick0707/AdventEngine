"""./advent shaders — compile GLSL shaders to SPIR-V, optionally on every change."""

from __future__ import annotations

import time
from typing import Dict

from advent import presets, proc, ui
from advent.cli import add_command

SHADER_DIRS = (proc.ROOT / "engine_resource" / "shaders",)
EXTENSIONS = {".vert", ".frag", ".comp", ".geom", ".tesc", ".tese", ".task", ".mesh", ".glsl"}


def _snapshot() -> Dict[str, float]:
	files = {}
	for directory in SHADER_DIRS:
		for path in directory.rglob("*"):
			if path.suffix in EXTENSIONS:
				try:
					files[str(path)] = path.stat().st_mtime
				except OSError:
					continue
	return files


def run(args) -> int:
	glslc_path = proc.require("glslc", "компіляція шейдерів")
	preset = presets.preset_from_args(args)
	if not args.fresh and (presets.build_dir(preset) / "CMakeCache.txt").is_file():
		cached_glslc = presets.cache_value(preset, "ADVENT_GLSLC")
		cached_compile = presets.cache_value(preset, "ADVENT_COMPILE_SHADERS")
		if not cached_glslc or cached_glslc == "ADVENT_GLSLC-NOTFOUND" or cached_compile == "OFF":
			presets.configure(
				preset,
				force=True,
				extra_args=("-DADVENT_COMPILE_SHADERS=ON", f"-DADVENT_GLSLC={glslc_path}"),
			)
	# A new or deleted shader changes the file list: re-run CMake's glob before building.
	presets.build(preset, ["advent_shaders"], fresh=args.fresh)
	output = presets.build_dir(preset) / "shaders"
	ui.ok(f"шейдери: {output.relative_to(proc.ROOT)}")
	if not args.watch or proc.dry_run:
		return 0

	ui.step("стежу за змінами в engine_resource/shaders (Ctrl+C — зупинити)")
	before = _snapshot()
	try:
		while True:
			time.sleep(0.5)
			now = _snapshot()
			if now == before:
				continue
			added_or_removed = now.keys() != before.keys()
			before = now
			try:
				presets.build(preset, ["advent_shaders"], fresh=False)
				if added_or_removed:
					ui.hint("додано або видалено файл — CMake перечитав список шейдерів")
				ui.ok(time.strftime("%H:%M:%S") + " шейдери оновлено")
			except ui.AdventError as e:
				ui.error(str(e))
	except KeyboardInterrupt:
		print()
	return 0


def register(subparsers, common) -> None:
	parser = add_command(
		subparsers, common, "shaders",
		help="скомпілювати шейдери (з --watch — при кожній зміні)",
		description="Компілює GLSL з engine_resource/shaders у SPIR-V (build/<пресет>/shaders/).",
		epilog="приклади:\n"
		       "  ./advent shaders\n"
		       "  ./advent shaders --watch",
	)
	parser.add_argument("--watch", action="store_true", help="перекомпільовувати при кожній зміні файлів")
	presets.add_build_options(parser, targets=False)
	parser.set_defaults(func=run)
