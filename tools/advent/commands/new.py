"""./advent new — create numbered ADRs, design specs, docs, and CREDITS.md from docs/templates/."""

from __future__ import annotations

import datetime
import re
from pathlib import Path
from typing import Dict, List, Optional

from advent import proc, ui
from advent.cli import add_command

DOCS_ROOT = proc.ROOT / "docs"
DOCS_TEMPLATES = DOCS_ROOT / "templates"
DECISIONS = DOCS_ROOT / "decisions"
DESIGN_DIR = DOCS_ROOT / "design"


def _write_files(files: Dict[Path, str]) -> None:
	existing = [p for p in files if p.exists() or p.is_symlink()]
	if existing:
		raise ui.AdventError("файл уже існує: " + ", ".join(str(p.relative_to(proc.ROOT)) for p in existing))
	if proc.dry_run:
		for path in files:
			relative = str(path.relative_to(proc.ROOT)).replace("\\", "/")
			print(ui.dim("[dry-run] ") + f"буде створено: {relative}")
		return
	for path, content in files.items():
		relative = str(path.relative_to(proc.ROOT)).replace("\\", "/")
		path.parent.mkdir(parents=True, exist_ok=True)
		proc.write_utf8_lf(path, content)
		ui.ok(f"створено {relative}")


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


def _append_table_row(readme: Path, row: str, *, section_heading: Optional[str] = None) -> None:
	lines = readme.read_text(encoding="utf-8").splitlines()
	start = 0
	end = len(lines)
	if section_heading is not None:
		for i, line in enumerate(lines):
			if line.strip() == section_heading:
				start = i + 1
				for j in range(start, len(lines)):
					if lines[j].startswith("## "):
						end = j
						break
				break

	section_range = range(start, end)
	last_row = max((i for i in section_range if lines[i].startswith("| [")), default=None)
	placeholder_idx = next(
		(i for i in section_range if lines[i].startswith("| *(поки порожньо")),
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
	proc.write_utf8_lf(readme, "\n".join(lines) + "\n")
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
	_append_table_row(
		DESIGN_DIR / "README.md",
		f"| [{number}]({path.name}) | {safe_title} | Чернетка |",
		section_heading="## Специфікації",
	)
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
		help="створити ADR, специфікацію, сторінку документації або CREDITS.md",
		description="Створює документи за шаблонами з docs/templates/ (та docs/decisions/0000-template.md)\n"
		            "з автоматичною нумерацією і записом у README.md. C++ класи/структури/enum створюються\n"
		            "вручну за еталонними шаблонами у docs/templates/cpp/.",
		epilog="приклади:\n"
		       '  ./advent new adr "Система сутностей на ECS"       docs/decisions/NNNN-*.md\n'
		       '  ./advent new spec "Модуль ядра core"              docs/design/NNNN-*.md\n'
		       '  ./advent new doc "Робота з шейдерами"             docs/*.md\n'
		       "  ./advent new credits engine_resource/textures     CREDITS.md у папці ресурсів",
	)
	kinds = parser.add_subparsers(title="що створити", metavar="<що>", dest="kind")
	kinds.required = True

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
