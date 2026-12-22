"""./advent build — build the engine through CMake presets."""

from __future__ import annotations

from advent import presets
from advent.cli import add_command


def run(args) -> int:
	preset = presets.preset_from_args(args)
	target = presets.build_targets()[args.target]
	presets.build(
		preset,
		[target],
		fresh=args.fresh,
		warnings_as_errors=args.warnings_as_errors,
	)
	return 0


def register(subparsers, common) -> None:
	parser = add_command(
		subparsers, common, "build",
		help="зібрати рушій",
		description="Збирає рушій через CMake-пресет поточної ОС (build/<пресет>/).\n"
		            "Кожна ОС збирається на собі; усі три разом — у CI. Документація: ./advent docs.",
		epilog="приклади:\n"
		       "  ./advent build                         усе, debug\n"
		       "  ./advent build -c release              release\n"
		       "  ./advent build -t sandbox              лише sandbox\n"
		       "  ./advent build --compiler=clang        Clang замість GCC (Linux)\n"
		       "  ./advent build --sanitize              debug з ASan + UBSan\n"
		       "  ./advent build -W                      попередження як помилки (як у CI)",
	)
	parser.add_argument("-W", "--warnings-as-errors", action="store_true",
	                    help="увімкнути -DADVENT_WARNINGS_AS_ERRORS=ON (як у CI)")
	presets.add_build_options(parser)
	parser.set_defaults(func=run)
