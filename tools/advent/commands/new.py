"""./advent new — generate files that follow the project conventions."""

from __future__ import annotations

import datetime
import re
from pathlib import Path
from string import Template
from typing import Dict, List

from advent import formatting, proc, ui
from advent.cli import add_command

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"
INCLUDE_ROOT = proc.ROOT / "engine" / "include" / "advent"
SOURCE_ROOT = proc.ROOT / "engine" / "src"
TESTS_ROOT = proc.ROOT / "tests"
DECISIONS = proc.ROOT / "docs" / "decisions"

_MODULE_RE = re.compile(r"^[a-z][a-z0-9]*$")
_CLASS_RE = re.compile(r"^[A-Z][A-Za-z0-9]*$")


def _render(template: str, values: Dict[str, str]) -> str:
	return Template((TEMPLATES / template).read_text(encoding="utf-8")).substitute(values)


def _write_files(files: Dict[Path, str]) -> None:
	existing = [p for p in files if p.exists()]
	if existing:
		raise ui.AdventError("файл уже існує: " + ", ".join(str(p.relative_to(proc.ROOT)) for p in existing))
	for path, content in files.items():
		relative = str(path.relative_to(proc.ROOT)).replace("\\", "/")
		if proc.dry_run:
			print(ui.dim("[dry-run] ") + f"буде створено: {relative}")
			continue
		data = content.encode("utf-8")
		if formatting.kind(relative) and proc.which(formatting.TOOL_FOR_KIND[formatting.kind(relative)]):
			data = formatting.format_content(relative, data)
		path.parent.mkdir(parents=True, exist_ok=True)
		path.write_bytes(data)
		ui.ok(f"створено {relative}")


def _module_values(module: str) -> Dict[str, str]:
	return {"module": module, "group": module.capitalize()}


# ---------- new module ----------


def new_module(args) -> int:
	module = args.name
	if not _MODULE_RE.match(module):
		raise ui.AdventError(f"назва модуля — малими латинськими літерами: core, renderer, audio (отримано: {module})")
	_write_files({INCLUDE_ROOT / module / "Module.hpp": _render("Module.hpp", _module_values(module))})
	if not proc.dry_run:
		(SOURCE_ROOT / module).mkdir(parents=True, exist_ok=True)
	print()
	ui.hint(f"опиши модуль у @brief: engine/include/advent/{module}/Module.hpp")
	ui.hint("додай рядок у таблицю груп: docs/Documentation.md")
	ui.hint(f"перший клас: ./advent new class {module}/<Назва>")
	return 0


# ---------- new class ----------


def new_class(args) -> int:
	if args.name.count("/") != 1:
		raise ui.AdventError(f"формат: <модуль>/<Клас>, наприклад renderer/VulkanDevice (отримано: {args.name})")
	module, name = args.name.split("/")
	if not _MODULE_RE.match(module):
		raise ui.AdventError(f"модуль — малими латинськими літерами (отримано: {module})")
	if not _CLASS_RE.match(name):
		raise ui.AdventError(f"клас — PascalCase: VulkanDevice, Log, GpuBuffer (отримано: {name})")
	if not (INCLUDE_ROOT / module / "Module.hpp").exists():
		raise ui.AdventError(f"модуля «{module}» ще немає. Створи його: ./advent new module {module}")

	values = dict(_module_values(module), name=name)
	files = {INCLUDE_ROOT / module / f"{name}.hpp": _render("Class.hpp", values)}
	if not args.header_only:
		files[SOURCE_ROOT / module / f"{name}.cpp"] = _render("Class.cpp", values)
	if not args.no_test:
		files[TESTS_ROOT / module / f"{name}Tests.cpp"] = _render("ClassTests.cpp", values)
	_write_files(files)

	print()
	ui.hint("заміни TODO в @brief на опис класу")
	if not args.header_only:
		ui.hint(f"додай src/{module}/{name}.cpp до списку файлів у engine/CMakeLists.txt")
	if not args.no_test:
		ui.hint(f"додай {module}/{name}Tests.cpp до tests/CMakeLists.txt")
	return 0


# ---------- new adr ----------

_TRANSLIT = {
	"а": "a", "б": "b", "в": "v", "г": "h", "ґ": "g", "д": "d", "е": "e", "є": "ie", "ж": "zh", "з": "z",
	"и": "y", "і": "i", "ї": "i", "й": "i", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p",
	"р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh",
	"щ": "shch", "ь": "", "ю": "iu", "я": "ia", "'": "", "’": "", "ʼ": "",
}


def slugify(title: str) -> str:
	latin = "".join(_TRANSLIT.get(ch, ch) for ch in title.lower())
	slug = re.sub(r"[^a-z0-9]+", "-", latin).strip("-")
	if len(slug) > 50:
		slug = slug[:50].rsplit("-", 1)[0]
	return slug or "decision"


def _next_adr_number() -> int:
	numbers: List[int] = [int(p.name[:4]) for p in DECISIONS.glob("[0-9][0-9][0-9][0-9]-*.md")]
	return max(numbers, default=0) + 1


def new_adr(args) -> int:
	title = " ".join(args.title).strip()
	if not title:
		raise ui.AdventError('вкажи назву рішення: ./advent new adr "Назва рішення"')
	number = f"{_next_adr_number():04d}"
	slug = args.slug or slugify(title)
	path = DECISIONS / f"{number}-{slug}.md"

	template = (DECISIONS / "0000-template.md").read_text(encoding="utf-8")
	content = (
		template.replace("# NNNN. Назва рішення", f"# {number}. {title}")
		.replace("Запропоновано | Прийнято | Замінено ADR NNNN", "Запропоновано")
		.replace("РРРР-ММ-ДД", datetime.date.today().isoformat())
	)
	_write_files({path: content})

	readme = DECISIONS / "README.md"
	lines = readme.read_text(encoding="utf-8").splitlines()
	last_row = max((i for i, line in enumerate(lines) if line.startswith("| [")), default=None)
	row = f"| [{number}]({path.name}) | {title} | Запропоновано |"
	if last_row is None:
		ui.warn(f"не знайшов таблицю в {readme.relative_to(proc.ROOT)} — додай рядок вручну: {row}")
	elif proc.dry_run:
		print(ui.dim("[dry-run] ") + f"буде додано в docs/decisions/README.md: {row}")
	else:
		lines.insert(last_row + 1, row)
		readme.write_text("\n".join(lines) + "\n", encoding="utf-8")
		ui.ok("додано в docs/decisions/README.md")
	print()
	ui.hint("коли рішення приймуть — зміни статус на «Прийнято» у файлі і в таблиці")
	return 0


def register(subparsers, common) -> None:
	parser = add_command(
		subparsers, common, "new",
		help="створити клас, модуль чи ADR за правилами проєкту",
		description="Створює файли за шаблонами з tools/advent/templates/: правильні шляхи, простори імен,\n"
		            "теги Doxygen, тести. Створені C++ файли одразу форматуються.",
		epilog="приклади:\n"
		       "  ./advent new module renderer\n"
		       "  ./advent new class renderer/VulkanDevice          .hpp + .cpp + тест\n"
		       "  ./advent new class core/Handle --header-only      лише .hpp + тест\n"
		       '  ./advent new adr "Система сутностей на ECS"',
	)
	kinds = parser.add_subparsers(title="що створити", metavar="<що>", dest="kind")
	kinds.required = True

	module = add_command(kinds, common, "module", help="новий модуль рушія (engine/include/advent/<модуль>/Module.hpp)")
	module.add_argument("name", help="назва модуля малими літерами, наприклад audio")
	module.set_defaults(func=new_module)

	cls = add_command(kinds, common, "class", help="новий клас: .hpp, .cpp і файл тестів")
	cls.add_argument("name", help="<модуль>/<Клас>, наприклад renderer/VulkanDevice")
	cls.add_argument("--header-only", action="store_true", help="без .cpp (шаблони, inline-класи)")
	cls.add_argument("--no-test", action="store_true", help="без файлу тестів")
	cls.set_defaults(func=new_class)

	adr = add_command(kinds, common, "adr", help="новий запис у журналі рішень (docs/decisions/)")
	adr.add_argument("title", nargs="+", help="назва рішення")
	adr.add_argument("--slug", help="назва файлу латиницею (за замовчуванням — транслітерація назви)")
	adr.set_defaults(func=new_adr)
