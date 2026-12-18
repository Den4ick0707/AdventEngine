"""./advent new — generate code, shaders, apps, ADRs, and documentation from project templates."""

from __future__ import annotations

import datetime
import re
from pathlib import Path
from string import Template
from typing import Dict, List

from advent import formatting, proc, ui
from advent.cli import add_command

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"
DOCS_ROOT = proc.ROOT / "docs"
DOCS_TEMPLATES = DOCS_ROOT / "templates"
INCLUDE_ROOT = proc.ROOT / "engine" / "include" / "advent"
SOURCE_ROOT = proc.ROOT / "engine" / "src"
TESTS_ROOT = proc.ROOT / "tests"
APPS_ROOT = proc.ROOT / "apps"
SHADERS_ROOT = proc.ROOT / "engine_resource" / "shaders"
DECISIONS = DOCS_ROOT / "decisions"
DESIGN_DIR = DOCS_ROOT / "design"

_MODULE_RE = re.compile(r"^[a-z][a-z0-9]*$")
_CLASS_RE = re.compile(r"^[A-Z][A-Za-z0-9]*$")
_SNAKE_SEGMENT_RE = re.compile(r"^[a-z][a-z0-9_]*$")


def _render(template: str, values: Dict[str, str], *, directory: Path = TEMPLATES) -> str:
	return Template((directory / template).read_text(encoding="utf-8")).substitute(values)


def _write_files(files: Dict[Path, str]) -> None:
	existing = [p for p in files if p.exists() or p.is_symlink()]
	if existing:
		raise ui.AdventError("файл уже існує: " + ", ".join(str(p.relative_to(proc.ROOT)) for p in existing))
	if proc.dry_run:
		for path in files:
			relative = str(path.relative_to(proc.ROOT)).replace("\\", "/")
			print(ui.dim("[dry-run] ") + f"буде створено: {relative}")
		return
	# Format every file in memory first so a formatter error never leaves half-scaffolded files behind.
	prepared: List = []
	for path, content in files.items():
		relative = str(path.relative_to(proc.ROOT)).replace("\\", "/")
		data = content.encode("utf-8")
		file_kind = formatting.kind(relative)
		if file_kind and proc.which(formatting.TOOL_FOR_KIND[file_kind]):
			data = formatting.format_content(relative, data)
		prepared.append((path, relative, data))
	for path, relative, data in prepared:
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
	ui.hint("додай рядок у таблицю: docs/Architecture.md")
	ui.hint(f"перший клас: ./advent new class {module}/<Назва>")
	return 0


# ---------- new class ----------


def new_class(args) -> int:
	raw_name = args.name.replace("\\", "/")
	if raw_name.count("/") != 1:
		raise ui.AdventError(f"формат: <модуль>/<Клас>, наприклад renderer/VulkanDevice (отримано: {args.name})")
	module, name = raw_name.split("/")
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
	ui.hint("заміни TODO(author) в @brief на опис класу")
	if not args.header_only:
		ui.hint(f"додай src/{module}/{name}.cpp до списку файлів у engine/CMakeLists.txt")
	if not args.no_test:
		ui.hint(f"додай {module}/{name}Tests.cpp до tests/CMakeLists.txt")
	return 0


# ---------- new shader ----------


def new_shader(args) -> int:
	raw_name = args.name.replace("\\", "/").strip("/")
	segments = raw_name.split("/") if raw_name else []
	if not segments or not all(_SNAKE_SEGMENT_RE.match(seg) for seg in segments):
		raise ui.AdventError(
			f"назва шейдера — snake_case (можна з підпапкою): mesh, post/bloom_blur (отримано: {args.name})"
		)
	stem = segments[-1]
	base_path = SHADERS_ROOT.joinpath(*segments)
	values = {"name": stem}
	if args.compute:
		files = {base_path.with_suffix(".comp"): _render("Shader.comp", values)}
	else:
		files = {
			base_path.with_suffix(".vert"): _render("Shader.vert", values),
			base_path.with_suffix(".frag"): _render("Shader.frag", values),
		}
	_write_files(files)
	print()
	ui.hint("скомпілювати: ./advent shaders")
	return 0


# ---------- new app ----------


def new_app(args) -> int:
	name = args.name
	if not _SNAKE_SEGMENT_RE.match(name):
		raise ui.AdventError(f"назва застосунку — snake_case: demo_lights, ecs_bench (отримано: {name})")
	app_dir = APPS_ROOT / name
	values = {"name": name}
	files = {
		app_dir / "CMakeLists.txt": _render("AppCMakeLists.txt", values),
		app_dir / "src" / "Main.cpp": _render("AppMain.cpp", values),
		app_dir / "assets" / ".gitkeep": "",
	}
	_write_files(files)
	print()
	ui.hint(f"підключи в кореневому CMakeLists.txt: add_subdirectory(apps/{name})")
	ui.hint(f"запуск після підключення: ./advent run {name}")
	return 0


# ---------- transliteration & numbering helpers ----------

_TRANSLIT = {
	"а": "a", "б": "b", "в": "v", "г": "h", "ґ": "g", "д": "d", "е": "e", "є": "ie", "ж": "zh", "з": "z",
	"и": "y", "і": "i", "ї": "i", "й": "i", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p",
	"р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh",
	"щ": "shch", "ь": "", "ю": "iu", "я": "ia", "'": "", "’": "", "ʼ": "",
}


def slugify(title: str, default: str = "decision") -> str:
	latin = "".join(_TRANSLIT.get(ch, ch) for ch in title.lower())
	slug = re.sub(r"[^a-z0-9]+", "-", latin).strip("-")
	if len(slug) > 50:
		slug = slug[:50].rsplit("-", 1)[0]
	return slug or default


def _pascal_slug(title: str) -> str:
	# Preserve internal uppercase boundaries (e.g. "ShaderGuide", "VulkanAPI") while transliterating Cyrillic.
	translit_chars: List[str] = []
	for ch in title:
		lower = ch.lower()
		if lower in _TRANSLIT:
			translit_chars.append(_TRANSLIT[lower])
		else:
			translit_chars.append(ch)
	parts = [p for p in re.split(r"[^A-Za-z0-9]+", "".join(translit_chars)) if p]
	result = "".join(p[0].upper() + p[1:] for p in parts)
	return result or "Document"


def _next_number(directory: Path) -> int:
	numbers: List[int] = [int(p.name[:4]) for p in directory.glob("[0-9][0-9][0-9][0-9]-*.md")]
	return max(numbers, default=0) + 1


def _append_table_row(readme: Path, row: str) -> None:
	lines = readme.read_text(encoding="utf-8").splitlines()
	last_row = max((i for i, line in enumerate(lines) if line.startswith("| [")), default=None)
	placeholder_idx = next(
		(i for i, line in enumerate(lines) if line.startswith("| *(поки порожньо")),
		None,
	)
	if proc.dry_run:
		print(ui.dim("[dry-run] ") + f"буде додано в {readme.relative_to(proc.ROOT)}: {row}")
		return
	if placeholder_idx is not None:
		lines[placeholder_idx] = row
	elif last_row is not None:
		lines.insert(last_row + 1, row)
	else:
		ui.warn(f"не знайшов таблицю в {readme.relative_to(proc.ROOT)} — додай рядок вручну: {row}")
		return
	readme.write_text("\n".join(lines) + "\n", encoding="utf-8")
	ui.ok(f"додано в {readme.relative_to(proc.ROOT)}")


# ---------- new adr ----------


def new_adr(args) -> int:
	title = " ".join(args.title).strip()
	if not title:
		raise ui.AdventError('вкажи назву рішення: ./advent new adr "Назва рішення"')
	number = f"{_next_number(DECISIONS):04d}"
	slug = slugify(args.slug) if args.slug else slugify(title)
	path = DECISIONS / f"{number}-{slug}.md"

	template = (DECISIONS / "0000-template.md").read_text(encoding="utf-8")
	content = (
		template.replace("# NNNN. Назва рішення", f"# {number}. {title}")
		.replace("Запропоновано | Прийнято | Замінено ADR NNNN", "Запропоновано")
		.replace("РРРР-ММ-ДД", datetime.date.today().isoformat())
	)
	_write_files({path: content})
	safe_title = title.replace("|", r"\|")
	_append_table_row(DECISIONS / "README.md", f"| [{number}]({path.name}) | {safe_title} | Запропоновано |")
	print()
	ui.hint("коли рішення приймуть — зміни статус на «Прийнято» у файлі і в таблиці")
	return 0


# ---------- new doc ----------


def new_doc(args) -> int:
	title = " ".join(args.title).strip()
	if not title:
		raise ui.AdventError('вкажи назву документа: ./advent new doc "Назва документа"')
	file_stem = _pascal_slug(args.slug or title)
	path = DOCS_ROOT / f"{file_stem}.md"
	template = (DOCS_TEMPLATES / "doc.md").read_text(encoding="utf-8")
	content = template.replace("# Назва документа", f"# {title}", 1)
	_write_files({path: content})
	print()
	ui.hint(f"додай посилання [{title}]({path.name}) у docs/README.md")
	return 0


# ---------- new spec ----------


def new_spec(args) -> int:
	title = " ".join(args.title).strip()
	if not title:
		raise ui.AdventError('вкажи назву специфікації: ./advent new spec "Назва підсистеми"')
	number = f"{_next_number(DESIGN_DIR):04d}"
	slug = slugify(args.slug, default="spec") if args.slug else slugify(title, default="spec")
	path = DESIGN_DIR / f"{number}-{slug}.md"
	template = (DOCS_TEMPLATES / "spec.md").read_text(encoding="utf-8")
	content = (
		template.replace("# NNNN. Назва специфікації", f"# {number}. {title}")
		.replace("Чернетка | На рев'ю | Прийнято | Реалізовано | Застаріло", "Чернетка")
		.replace("РРРР-ММ-ДД", datetime.date.today().isoformat())
	)
	_write_files({path: content})
	safe_title = title.replace("|", r"\|")
	_append_table_row(DESIGN_DIR / "README.md", f"| [{number}]({path.name}) | {safe_title} | Чернетка |")
	print()
	ui.hint("після обговорення і прийняття зміни статус у файлі та в docs/design/README.md")
	return 0


# ---------- new credits ----------


def new_credits(args) -> int:
	raw_path = Path(args.directory)
	if raw_path.is_absolute():
		target_dir = raw_path.resolve()
	elif (Path.cwd() / raw_path).exists():
		target_dir = (Path.cwd() / raw_path).resolve()
	else:
		target_dir = (proc.ROOT / raw_path).resolve()
	try:
		target_dir.relative_to(proc.ROOT)
	except ValueError:
		raise ui.AdventError(f"папка має бути всередині репозиторію: {args.directory}") from None
	if not target_dir.is_dir():
		raise ui.AdventError(f"папку не знайдено: {args.directory}")
	content = (DOCS_TEMPLATES / "credits.md").read_text(encoding="utf-8")
	_write_files({target_dir / "CREDITS.md": content})
	print()
	ui.hint("заповни автора, джерело та ліцензію для кожного стороннього ресурсу в цій папці")
	return 0


def register(subparsers, common) -> None:
	parser = add_command(
		subparsers, common, "new",
		help="створити клас, модуль, шейдер, застосунок чи документ за шаблоном",
		description="Створює файли за шаблонами з tools/advent/templates/ та docs/templates/:\n"
		            "правильні шляхи, простори імен, теги Doxygen, тести, GLSL і документація.",
		epilog="приклади:\n"
		       "  ./advent new module renderer\n"
		       "  ./advent new class renderer/VulkanDevice          .hpp + .cpp + тест\n"
		       "  ./advent new class core/Handle --header-only      лише .hpp + тест\n"
		       "  ./advent new shader mesh                          mesh.vert + mesh.frag\n"
		       "  ./advent new shader post/bloom_blur --compute     bloom_blur.comp\n"
		       "  ./advent new app demo_lights                      новий застосунок у apps/\n"
		       '  ./advent new adr "Система сутностей на ECS"       docs/decisions/NNNN-*.md\n'
		       '  ./advent new spec "Модуль ядра core"              docs/design/NNNN-*.md\n'
		       '  ./advent new doc "Робота з шейдерами"             docs/*.md\n'
		       "  ./advent new credits engine_resource/textures     CREDITS.md у папці ресурсів",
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

	shader = add_command(kinds, common, "shader", help="нова пара шейдерів GLSL 460 (.vert/.frag або .comp)")
	shader.add_argument("name", help="назва у snake_case (можна з підпапкою): mesh, post/bloom")
	shader.add_argument("--compute", action="store_true", help="створити compute-шейдер (.comp)")
	shader.set_defaults(func=new_shader)

	app = add_command(kinds, common, "app", help="новий міні-застосунок у apps/<назва>/")
	app.add_argument("name", help="назва у snake_case: demo_lights, ecs_bench")
	app.set_defaults(func=new_app)

	adr = add_command(kinds, common, "adr", help="новий запис у журналі рішень (docs/decisions/)")
	adr.add_argument("title", nargs="+", help="назва рішення")
	adr.add_argument("--slug", help="назва файлу латиницею (за замовчуванням — транслітерація назви)")
	adr.set_defaults(func=new_adr)

	doc = add_command(kinds, common, "doc", help="нова сторінка документації (docs/*.md)")
	doc.add_argument("title", nargs="+", help="назва документа")
	doc.add_argument("--slug", help="назва файлу (PascalCase; за замовчуванням — транслітерація)")
	doc.set_defaults(func=new_doc)

	spec = add_command(kinds, common, "spec", help="нова дизайн-специфікація підсистеми (docs/design/)")
	spec.add_argument("title", nargs="+", help="назва специфікації")
	spec.add_argument("--slug", help="назва файлу латиницею (kebab-case)")
	spec.set_defaults(func=new_spec)

	credits = add_command(kinds, common, "credits", help="файл ліцензій ресурсів (CREDITS.md) у папці")
	credits.add_argument("directory", help="шлях до папки ресурсів, наприклад engine_resource/textures")
	credits.set_defaults(func=new_credits)
