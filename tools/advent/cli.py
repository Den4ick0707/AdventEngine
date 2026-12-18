"""Argument parsing and command dispatch for ./advent."""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from advent import proc, ui

# Translate argparse's built-in messages: the whole tool speaks Ukrainian.
_ARGPARSE_UK = {
	"usage: ": "використання: ",
	"positional arguments": "аргументи",
	"options": "параметри",
	"optional arguments": "параметри",
	"show this help message and exit": "показати довідку і вийти",
	"the following arguments are required: %s": "не вказано обов'язкові аргументи: %s",
	"unrecognized arguments: %s": "невідомі аргументи: %s",
	"invalid choice: %(value)r (choose from %(choices)s)": "недопустиме значення: %(value)r (можна: %(choices)s)",
	"expected one argument": "очікується одне значення",
	"argument %(argument_name)s: %(message)s": "параметр %(argument_name)s: %(message)s",
	"invalid %(type)s value: %(value)r": "недопустиме значення %(value)r",
	"%(prog)s: error: %(message)s\n": "%(prog)s: помилка: %(message)s\n",
}
_original_gettext = argparse._  # type: ignore[attr-defined]
argparse._ = lambda text: _ARGPARSE_UK.get(text, _original_gettext(text))  # type: ignore[attr-defined]

DESCRIPTION = """\
AdventEngine — інструмент розробника: збірка, перевірки, генерація коду, документація.
Однаково працює на Linux, macOS і Windows. Документація: docs/Cli.md"""

EPILOG = """\
приклади:
  ./advent setup                    налаштувати щойно склонований репозиторій
  ./advent doctor                   перевірити інструменти
  ./advent build                    зібрати рушій (debug)
  ./advent run                      зібрати й запустити sandbox
  ./advent test                     тести
  ./advent check                    повна перед-PR перевірка (як у CI)
  ./advent build docs --open        документація
  ./advent new class renderer/VulkanDevice
  ./advent <команда> --help         довідка по команді"""


def _parser_kwargs() -> dict:
	if sys.version_info >= (3, 14) and not ui.color_allowed():
		return {"color": False}
	return {}


def _find_subcommand(argv: List[str]) -> Optional[str]:
	for token in argv:
		if token == "--":
			return None
		if token.startswith("-"):
			continue
		return token
	return None


def _common_options() -> argparse.ArgumentParser:
	"""Options accepted both before and after the command name."""
	common = argparse.ArgumentParser(add_help=False, **_parser_kwargs())
	group = common.add_argument_group("загальні параметри")
	group.add_argument("--dry-run", action="store_true", default=argparse.SUPPRESS,
	                   help="лише показати, що буде зроблено, нічого не змінюючи")
	group.add_argument("-v", "--verbose", action="store_true", default=argparse.SUPPRESS,
	                   help="показувати всі команди, що запускаються")
	group.add_argument("--no-color", action="store_true", default=argparse.SUPPRESS, help="вивід без кольорів")
	return common


def build_parser() -> argparse.ArgumentParser:
	from advent.commands import (
		build,
		changelog,
		check,
		clean,
		docs,
		doctor,
		format,
		hook,
		ide,
		lint,
		new,
		run,
		setup,
		shaders,
		test,
	)

	common = _common_options()
	parser = argparse.ArgumentParser(
		prog="advent",
		description=DESCRIPTION,
		epilog=EPILOG,
		formatter_class=argparse.RawDescriptionHelpFormatter,
		parents=[common],
		**_parser_kwargs(),
	)
	subparsers = parser.add_subparsers(title="команди", metavar="<команда>")

	commands = (
		setup, doctor, build, run, test, lint, shaders, format, docs, check, changelog, new, ide, clean, hook
	)
	for module in commands:
		module.register(subparsers, common)
	return parser


def main(argv: List[str]) -> int:
	prev_color = ui._color_override
	try:
		if "--no-color" in argv:
			ui.set_color(False)
		parser = build_parser()
		# Only ./advent run forwards arguments after "--" verbatim; other commands keep "--" for argparse.
		passthrough: List[str] = []
		if "--" in argv and _find_subcommand(argv) == "run":
			split = argv.index("--")
			argv, passthrough = argv[:split], argv[split + 1 :]
		args = parser.parse_args(argv)
		args.passthrough = passthrough

		proc.dry_run = getattr(args, "dry_run", False)
		proc.verbose = getattr(args, "verbose", False)
		if getattr(args, "no_color", False):
			ui.set_color(False)

		if not hasattr(args, "func"):
			parser.print_help()
			return 0
		try:
			return args.func(args) or 0
		except ui.AdventError as e:
			ui.error(str(e))
			return e.code
		except KeyboardInterrupt:
			print()
			ui.error("перервано")
			return 130
	finally:
		ui.set_color(prev_color)


def add_command(subparsers, common, name: str, help: Optional[str], description: str = "", epilog: str = "", **kwargs):
	"""Helper used by command modules to register themselves with consistent formatting.

	help=None registers a hidden command (not listed in --help).
	"""
	if help is not None:
		kwargs["help"] = help
	extra = _parser_kwargs()
	extra.update(kwargs)
	return subparsers.add_parser(
		name,
		description=description or help,
		epilog=epilog,
		formatter_class=argparse.RawDescriptionHelpFormatter,
		parents=[common],
		**extra,
	)


if __name__ == "__main__":
	sys.exit(main(sys.argv[1:]))
