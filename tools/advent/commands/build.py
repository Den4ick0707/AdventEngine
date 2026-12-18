"""./advent build — build the engine (through CMake presets) or the documentation."""

from __future__ import annotations

from advent import presets, ui
from advent.cli import add_command
from advent.commands import docs


def run(args) -> int:
	if args.what == "docs":
		if (
			args.config != "debug"
			or args.compiler is not None
			or args.sanitize
			or args.fresh
			or args.target != "all"
			or args.warnings_as_errors
		):
			ui.warn("параметри збірки коду (-c/-t/--compiler/--sanitize/--fresh/-W) ігноруються для ./advent build docs")
		return docs.run(args)
	if args.open or args.serve or args.strict or args.port != 8000:
		ui.warn("параметри --open/--serve/--port/--strict працюють лише з ./advent build docs")
	preset = presets.preset_from_args(args)
	presets.build(
		preset,
		[presets.TARGETS[args.target]],
		fresh=args.fresh,
		warnings_as_errors=args.warnings_as_errors,
	)
	return 0


def register(subparsers, common) -> None:
	parser = add_command(
		subparsers, common, "build",
		help="зібрати рушій або документацію",
		description="Збирає рушій через CMake-пресет поточної ОС (build/<пресет>/) або документацію,\n"
		            "якщо вказати docs явно. Кожна ОС збирається на собі; усі три разом — у CI.",
		epilog="приклади:\n"
		       "  ./advent build                         усе, debug\n"
		       "  ./advent build -c release              release\n"
		       "  ./advent build -t sandbox              лише sandbox\n"
		       "  ./advent build --compiler=clang        Clang замість GCC (Linux)\n"
		       "  ./advent build --sanitize              debug з ASan + UBSan\n"
		       "  ./advent build docs --open             документацію",
	)
	parser.add_argument("what", nargs="?", choices=("code", "docs"), default="code",
	                    help="що збирати: code (за замовчуванням) або docs")
	parser.add_argument("-W", "--warnings-as-errors", action="store_true",
	                    help="увімкнути -DADVENT_WARNINGS_AS_ERRORS=ON (як у CI)")
	presets.add_build_options(parser)
	docs.add_arguments(parser)
	parser.set_defaults(func=run)
