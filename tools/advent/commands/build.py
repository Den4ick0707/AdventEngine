"""./advent build — build the engine or the documentation.

Building code goes through CMake presets (CMakePresets.json). Until they exist, only `build docs` works.
"""

from __future__ import annotations

from advent import host, presets, proc, ui
from advent.cli import add_command
from advent.commands import docs

TARGETS = ("all", "engine", "sandbox", "tests")


def _check_platform(requested: str) -> None:
	current = host.current_platform()
	if requested == current:
		return
	if requested == "linux":
		raise ui.AdventError("збірка Linux-версії в Docker з'явиться разом із каркасом CMake")
	raise ui.AdventError(
		f"{requested} збирається лише на {requested} — крос-компіляцію з {current} не підтримуємо.\n"
		"  Перевірити збірку на всіх ОС можна в CI (з'явиться на кроці CI)."
	)


def run(args) -> int:
	if args.what == "docs":
		docs.generate()
		return 0

	_check_platform(args.platform)
	preset = presets.preset_name(args.platform, args.config, args.compiler)
	if not (proc.ROOT / "CMakePresets.json").exists():
		raise ui.AdventError(
			"збірка коду з'явиться разом із каркасом CMake (CMakePresets.json ще немає).\n"
			f"  Буде використано пресет: {preset}, ціль: {args.target}.\n"
			"  Зараз доступно: ./advent build docs"
		)
	raise ui.AdventError("збірку коду ще не реалізовано")


def register(subparsers, common) -> None:
	parser = add_command(
		subparsers, common, "build",
		help="зібрати рушій або документацію",
		description="Збирає рушій через CMake-пресети або документацію (лише якщо вказати docs явно).",
		epilog="приклади:\n"
		       "  ./advent build                         усе, debug, поточна ОС\n"
		       "  ./advent build -c release              release\n"
		       "  ./advent build -t sandbox              лише sandbox\n"
		       "  ./advent build --compiler=clang        іншим компілятором\n"
		       "  ./advent build docs [--open]           документацію",
	)
	parser.add_argument("what", nargs="?", choices=("code", "docs"), default="code",
	                    help="що збирати: code (за замовчуванням) або docs")
	parser.add_argument("-c", "--config", choices=presets.CONFIGS, default="debug",
	                    help="конфігурація: debug (за замовчуванням), release, relwithdebinfo")
	parser.add_argument("-t", "--target", choices=TARGETS, default="all", help="ціль збірки (all)")
	parser.add_argument("-p", "--platform", choices=host.PLATFORMS, default=host.current_platform(),
	                    help="платформа (за замовчуванням — поточна ОС)")
	parser.add_argument("--compiler", choices=presets.COMPILERS, help="компілятор (за замовчуванням — типовий для ОС)")
	docs.add_arguments(parser)
	parser.set_defaults(func=_run_with_docs_options)


def _run_with_docs_options(args) -> int:
	if args.what == "docs":
		return docs.run(args)
	return run(args)
