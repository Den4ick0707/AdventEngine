"""./advent run — build and start an application (sandbox by default)."""

from __future__ import annotations

from advent import presets, proc, ui
from advent.cli import add_command

APPS = {"sandbox": "advent_sandbox"}


def run(args) -> int:
	preset = presets.preset_from_args(args)
	target = APPS[args.app]
	presets.build(preset, [target], fresh=args.fresh)
	program = presets.executable(preset, target, args.config)
	ui.step(f"запускаю {program.relative_to(proc.ROOT)}")
	return proc.run([program, *args.passthrough], check=False)


def register(subparsers, common) -> None:
	parser = add_command(
		subparsers, common, "run",
		help="зібрати й запустити застосунок (sandbox)",
		description="Збирає застосунок і запускає його. Аргументи після -- передаються застосунку.",
		epilog="приклади:\n"
		       "  ./advent run\n"
		       "  ./advent run -c release\n"
		       "  ./advent run --sanitize\n"
		       "  ./advent run sandbox -- --some-flag",
	)
	parser.add_argument("app", nargs="?", choices=tuple(APPS), default="sandbox", help="застосунок (sandbox)")
	presets.add_build_options(parser, targets=False)
	parser.set_defaults(func=run)
