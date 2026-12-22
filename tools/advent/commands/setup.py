"""./advent setup — one-time configuration of a fresh clone."""

from __future__ import annotations

from advent import proc, ui
from advent.cli import add_command
from advent.commands import doctor


def run(args) -> int:
	ui.header("Налаштування git (лише для цього клону)")
	proc.run(["git", "config", "core.hooksPath", ".githooks"])
	if not proc.dry_run:
		ui.ok("git-хуки: .githooks/")
	proc.run(["git", "config", "commit.template", ".gitmessage"])
	if not proc.dry_run:
		ui.ok("шаблон коміту: .gitmessage")

	print()
	ui.header("Інструменти")
	tools_ok = doctor.check_tools(show_optional=False)
	print()
	if not tools_ok:
		ui.error("бракує обов'язкових інструментів. Повний звіт: ./advent doctor")
		return 1
	ui.ok("готово. Повна перевірка (з необов'язковими інструментами і Vulkan): ./advent doctor")
	return 0


def register(subparsers, common) -> None:
	parser = add_command(
		subparsers, common, "setup",
		help="налаштувати щойно склонований репозиторій",
		description="Вмикає git-хуки (.githooks/) і шаблон коміту (.gitmessage), перевіряє обов'язкові інструменти.\n"
		            "Безпечно запускати повторно.",
	)
	parser.set_defaults(func=run)
