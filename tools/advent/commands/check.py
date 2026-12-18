"""./advent check — full local quality gate (and --guards-only mode for CI)."""

from __future__ import annotations

import sys

from advent import checks, host, presets, proc, ui
from advent.cli import add_command
from advent.commands import docs as docs_cmd
from advent.commands import format as format_cmd
from advent.commands import lint as lint_cmd


def _run_guards() -> int:
	ui.step("перевірка правил репозиторію (LFS, ресурси, межі API, посилання)")
	errors = checks.run_all_guards(proc.ROOT)
	if errors:
		for err in errors:
			ui.error(err)
		ui.error(f"знайдено порушень: {len(errors)}")
		return 1
	ui.ok("правила репозиторію дотримані")
	return 0


def _run_cli_tests() -> int:
	ui.step("перевірка синтаксису tools/ (compileall)")
	if proc.run(
		[sys.executable, "-B", "-m", "compileall", "-q", "tools"],
		check=False,
		mutating=False,
	) != 0:
		return 1
	ui.step("тести інструмента ./advent (unittest)")
	return proc.run(
		[sys.executable, "-B", "-m", "unittest", "discover", "-s", "tools/tests", "-v"],
		check=False,
		mutating=False,
	)


def _make_ns(**kwargs):
	import argparse

	return argparse.Namespace(**kwargs)


def run(args) -> int:
	if args.guards_only:
		return _run_guards()

	ui.header("Форматування")
	if format_cmd.run(_make_ns(files=[], changed=False, check=True)) != 0:
		return 1

	print()
	ui.header("Правила репозиторію")
	if _run_guards() != 0:
		return 1

	print()
	ui.header("Тести CLI")
	if _run_cli_tests() != 0:
		return 1

	preset = presets.preset_from_args(args)
	if not args.no_build:
		print()
		ui.header(f"Збірка ({preset}, warnings as errors)")
		presets.build(preset, [None], fresh=args.fresh, warnings_as_errors=True)

		print()
		ui.header("Юніт-тести")
		# Run CTest directly instead of test_cmd.run() so we don't reconfigure or rebuild twice.
		if proc.run(["ctest", "--preset", preset, "--label-exclude", "gpu"], check=False) != 0:
			return 1

	skip_sanitize = args.quick or args.no_sanitize or args.sanitize or host.current_platform() == "windows"
	if not args.no_build and not skip_sanitize:
		print()
		ui.header("Тести із санітайзерами (ASan + UBSan)")
		san_preset = presets.preset_name("debug", args.compiler, sanitize=True)
		presets.build(san_preset, ["advent_tests"], fresh=False, warnings_as_errors=True)
		if proc.run(["ctest", "--preset", san_preset, "--label-exclude", "gpu"], check=False) != 0:
			return 1

	if not args.quick and not args.no_lint:
		print()
		ui.header("Статичний аналіз (clang-tidy)")
		if lint_cmd.run(_make_ns(
			files=[],
			all=True,
			branch=None,
			fix=False,
			warnings_as_errors=True,
			config=args.config,
			compiler=args.compiler,
			sanitize=False,
			fresh=False,
		)) != 0:
			return 1

	if not args.no_docs:
		print()
		ui.header("Документація (Doxygen strict)")
		if docs_cmd.run(_make_ns(strict=True, serve=False, open=False, port=8000)) != 0:
			return 1

	print()
	ui.ok("усі перевірки пройдено")
	return 0


def register(subparsers, common) -> None:
	parser = add_command(
		subparsers, common, "check",
		help="повна перевірка проєкту перед PR (формат, guards, тести, lint, docs)",
		description="Запускає локальний перед-PR набір перевірок:\n"
		            "  1. ./advent format --check\n"
		            "  2. guards (LFS-вказівники, заборонені вихідники, snake_case, межі engine/, Markdown)\n"
		            "  3. тести tools/tests/\n"
		            "  4. збірка з -DADVENT_WARNINGS_AS_ERRORS=ON і тести (+ ASan/UBSan)\n"
		            "  5. ./advent lint --all --warnings-as-errors\n"
		            "  6. ./advent docs --strict",
		epilog="приклади:\n"
		       "  ./advent check                 усі перевірки (як у CI)\n"
		       "  ./advent check --quick         без санітайзерів і clang-tidy\n"
		       "  ./advent check --guards-only   лише guards-перевірки (для CI)",
	)
	parser.add_argument("--guards-only", action="store_true", help="лише перевірки правил репозиторію (LFS, API, лінки)")
	parser.add_argument("--quick", action="store_true", help="пропустити санітайзери і clang-tidy")
	parser.add_argument("--no-build", action="store_true", help="не збирати C++ і не запускати тести")
	parser.add_argument("--no-sanitize", action="store_true", help="пропустити ASan + UBSan")
	parser.add_argument("--no-lint", action="store_true", help="пропустити clang-tidy")
	parser.add_argument("--no-docs", action="store_true", help="пропустити Doxygen")
	presets.add_build_options(parser, targets=False)
	parser.set_defaults(func=run)
