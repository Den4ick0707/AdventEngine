"""./advent docs — generate the HTML documentation with Doxygen."""

from __future__ import annotations

import functools
import http.server
import re
import shutil
import webbrowser
from pathlib import Path
from typing import Tuple

from advent import presets, proc, ui
from advent.cli import add_command

INDEX = presets.DOCS_DIR / "index.html"
DOCS_GEN_DIR = presets.BUILD_ROOT / "docs-gen"
_PROJECT_VERSION_RE = re.compile(
	r"project\(\s*AdventEngine\b[^)]*?\bVERSION\s+(\d+)\.(\d+)\.(\d+)",
	re.DOTALL,
)


def _project_version() -> Tuple[str, str, str]:
	cmake_file = proc.ROOT / "CMakeLists.txt"
	match = _PROJECT_VERSION_RE.search(cmake_file.read_text(encoding="utf-8"))
	if not match:
		return ("0", "0", "0")
	return (match.group(1), match.group(2), match.group(3))


def _prepare_doxyfile(strict: bool) -> Path:
	"""Generates Version.hpp and an effective Doxyfile so Version API and PROJECT_NUMBER are always in sync."""
	major, minor, patch = _project_version()
	version_str = f"{major}.{minor}.{patch}"
	gen_include = DOCS_GEN_DIR / "include"
	version_hpp = gen_include / "advent" / "core" / "Version.hpp"
	doxyfile = DOCS_GEN_DIR / "Doxyfile"

	template = (proc.ROOT / "cmake" / "templates" / "Version.hpp.in").read_text(encoding="utf-8")
	rendered_version = (
		template.replace("@PROJECT_VERSION_MAJOR@", major)
		.replace("@PROJECT_VERSION_MINOR@", minor)
		.replace("@PROJECT_VERSION_PATCH@", patch)
		.replace("@PROJECT_VERSION@", version_str)
	)
	base_doxy = (proc.ROOT / "docs" / "Doxyfile").read_text(encoding="utf-8")
	have_dot = "YES" if proc.which("dot") else "NO"
	gen_inc_posix = gen_include.relative_to(proc.ROOT).as_posix()
	root_readme_posix = (proc.ROOT / "README.md").as_posix()
	overrides = [
		"",
		"# Generated overrides from ./advent docs",
		f'PROJECT_NUMBER = "{version_str}"',
		f'USE_MDFILE_AS_MAINPAGE = "{root_readme_posix}"',
		f'INPUT += "{gen_inc_posix}"',
		f'STRIP_FROM_PATH += "{gen_inc_posix}"',
		f'STRIP_FROM_INC_PATH += "{gen_inc_posix}"',
		f"HAVE_DOT = {have_dot}",
	]
	if strict:
		overrides.append("WARN_AS_ERROR = FAIL_ON_WARNINGS")

	if not proc.dry_run:
		version_hpp.parent.mkdir(parents=True, exist_ok=True)
		version_hpp.write_text(rendered_version, encoding="utf-8")
		doxyfile.write_text(base_doxy + "\n".join(overrides) + "\n", encoding="utf-8")
	return doxyfile


def generate(strict: bool = False) -> None:
	proc.require("doxygen", "документація")
	if not proc.which("dot"):
		ui.warn("Graphviz (dot) не знайдено — документація буде без діаграм")
	doxyfile = _prepare_doxyfile(strict)
	if not proc.dry_run and presets.DOCS_DIR.exists():
		shutil.rmtree(presets.DOCS_DIR)
	ui.step("генерую документацію (Doxygen)" + (" [strict]" if strict else ""))
	proc.run(["doxygen", str(doxyfile.relative_to(proc.ROOT))])
	if not proc.dry_run:
		ui.ok(f"готово: {INDEX.relative_to(proc.ROOT)}")


def _serve(port: int) -> int:
	handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(presets.DOCS_DIR))
	try:
		server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
	except (OSError, OverflowError) as e:
		raise ui.AdventError(f"не вдалося запустити сервер на порту {port}: {e}") from None
	url = f"http://127.0.0.1:{port}/"
	ui.ok(f"документація: {url}  (Ctrl+C — зупинити)")
	webbrowser.open(url)
	try:
		server.serve_forever()
	except KeyboardInterrupt:
		print()
		return 130
	finally:
		server.server_close()
	return 0


def run(args) -> int:
	generate(strict=getattr(args, "strict", False))
	if proc.dry_run:
		return 0
	if args.serve:
		return _serve(args.port)
	if args.open:
		webbrowser.open(INDEX.as_uri())
	return 0


def add_arguments(parser) -> None:
	parser.add_argument("--open", action="store_true", help="відкрити в браузері після генерації")
	parser.add_argument("--serve", action="store_true", help="запустити локальний сервер і відкрити браузер")
	parser.add_argument("--port", type=int, default=8000, help="порт для --serve (8000)")
	parser.add_argument("--strict", action="store_true", help="вважати попередження Doxygen помилками (для CI)")


def register(subparsers, common) -> None:
	parser = add_command(
		subparsers, common, "docs",
		help="згенерувати HTML-документацію (те саме, що build docs)",
		description="Генерує документацію Doxygen у build/docs/: класи, файли, модулі та сторінки з docs/.",
		epilog="приклади:\n"
		       "  ./advent docs              згенерувати\n"
		       "  ./advent docs --strict     перевірити без попереджень (як у CI)\n"
		       "  ./advent docs --open       згенерувати і відкрити в браузері\n"
		       "  ./advent docs --serve      згенерувати і показати через локальний сервер",
	)
	add_arguments(parser)
	parser.set_defaults(func=run)
