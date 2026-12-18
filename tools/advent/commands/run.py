"""./advent run — build and start an application (sandbox by default)."""

from __future__ import annotations

from typing import Dict

from advent import presets, proc, ui
from advent.cli import add_command


def discover_apps() -> Dict[str, str]:
	"""Finds runnable apps under apps/*/CMakeLists.txt (name -> CMake target)."""
	apps: Dict[str, str] = {"sandbox": "advent_sandbox"}
	apps_dir = proc.ROOT / "apps"
	if apps_dir.is_dir():
		for child in sorted(apps_dir.iterdir()):
			if child.is_dir() and (child / "CMakeLists.txt").is_file():
				apps[child.name] = f"advent_{child.name}"
	return apps


def run(args) -> int:
	apps = discover_apps()
	if args.app not in apps:
		raise ui.AdventError(
			f"застосунок «{args.app}» не знайдено. Доступні: " + ", ".join(sorted(apps))
		)
	preset = presets.preset_from_args(args)
	target = apps[args.app]
	presets.build(preset, [target], fresh=args.fresh)
	program = presets.executable(preset, target, args.config)
	ui.step(f"запускаю {program.relative_to(proc.ROOT)}")
	return proc.run([program, *args.passthrough], check=False)


def register(subparsers, common) -> None:
	apps = discover_apps()
	parser = add_command(
		subparsers, common, "run",
		help="зібрати й запустити застосунок (sandbox)",
		description="Збирає застосунок і запускає його. Аргументи після -- передаються застосунку.",
		epilog="приклади:\n"
		       "  ./advent run\n"
		       "  ./advent run -c release\n"
		       "  ./advent run --sanitize\n"
		       "  ./advent run sandbox -- --info",
	)
	parser.add_argument(
		"app",
		nargs="?",
		choices=tuple(sorted(apps)),
		default="sandbox",
		help="застосунок (sandbox)",
	)
	presets.add_build_options(parser, targets=False)
	parser.set_defaults(func=run)
