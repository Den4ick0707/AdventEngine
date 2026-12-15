"""./advent test — build and run the unit tests."""

from __future__ import annotations

from advent import presets, proc, ui
from advent.cli import add_command


def run(args) -> int:
	preset = presets.preset_from_args(args)
	presets.build(preset, ["advent_tests"], fresh=args.fresh)

	if args.filter:
		# Direct doctest run: filter by test case name, show every check.
		program = presets.executable(preset, "advent_tests", args.config)
		ui.step(f"тести, що відповідають «{args.filter}»")
		return proc.run([program, f"--test-case={args.filter}", "--no-intro"], check=False)

	ui.step("тести (CTest)")
	cmd = ["ctest", "--preset", preset]
	if not args.gpu:
		cmd += ["--label-exclude", "gpu"]
	return proc.run(cmd, check=False)


def register(subparsers, common) -> None:
	parser = add_command(
		subparsers, common, "test",
		help="зібрати й запустити тести",
		description="Збирає і запускає юніт-тести (docs/style/Tests.md). Тести з міткою gpu за замовчуванням\n"
		            "пропускаються.",
		epilog="приклади:\n"
		       "  ./advent test\n"
		       '  ./advent test --filter "*version*"     лише тести з такою назвою\n'
		       "  ./advent test --sanitize               під ASan + UBSan\n"
		       "  ./advent test --gpu                    разом із тестами, яким потрібен GPU",
	)
	presets.add_build_options(parser, targets=False)
	parser.add_argument("--filter", help="запустити лише тести, назва яких відповідає шаблону (* — будь-що)")
	parser.add_argument("--gpu", action="store_true", help="включити тести з міткою gpu")
	parser.set_defaults(func=run)
