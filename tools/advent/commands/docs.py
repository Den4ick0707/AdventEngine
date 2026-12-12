"""./advent docs — generate the HTML documentation with Doxygen."""

from __future__ import annotations

import functools
import http.server
import webbrowser

from advent import presets, proc, ui
from advent.cli import add_command

INDEX = presets.DOCS_DIR / "index.html"


def generate() -> None:
	proc.require("doxygen", "документація")
	if not proc.which("dot"):
		ui.warn("Graphviz (dot) не знайдено — документація буде без діаграм")
	ui.step("генерую документацію (Doxygen)")
	proc.run(["doxygen", "docs/Doxyfile"])
	if not proc.dry_run:
		ui.ok(f"готово: {INDEX.relative_to(proc.ROOT)}")


def _serve(port: int) -> None:
	handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(presets.DOCS_DIR))
	server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
	url = f"http://127.0.0.1:{port}/"
	ui.ok(f"документація: {url}  (Ctrl+C — зупинити)")
	webbrowser.open(url)
	try:
		server.serve_forever()
	except KeyboardInterrupt:
		print()
	finally:
		server.server_close()


def run(args) -> int:
	generate()
	if proc.dry_run:
		return 0
	if args.serve:
		_serve(args.port)
	elif args.open:
		webbrowser.open(INDEX.as_uri())
	return 0


def add_arguments(parser) -> None:
	parser.add_argument("--open", action="store_true", help="відкрити в браузері після генерації")
	parser.add_argument("--serve", action="store_true", help="запустити локальний сервер і відкрити браузер")
	parser.add_argument("--port", type=int, default=8000, help="порт для --serve (8000)")


def register(subparsers, common) -> None:
	parser = add_command(
		subparsers, common, "docs",
		help="згенерувати HTML-документацію (те саме, що build docs)",
		description="Генерує документацію Doxygen у build/docs/: класи, файли, модулі та сторінки з docs/.",
		epilog="приклади:\n"
		       "  ./advent docs              згенерувати\n"
		       "  ./advent docs --open       згенерувати і відкрити в браузері\n"
		       "  ./advent docs --serve      згенерувати і показати через локальний сервер",
	)
	add_arguments(parser)
	parser.set_defaults(func=run)
