# CLI & Automation Rules (`tools/`)

Read [docs/Cli.md](../docs/Cli.md) and [docs/decisions/0010-cli-in-python.md](../docs/decisions/0010-cli-in-python.md) before modifying `tools/`.

- **Python 3.9+ stdlib only:** No third-party `pip` dependencies, no `match` statements, no runtime `X | Y` type unions (always `from __future__ import annotations` and `typing.Optional` / `List` / `Dict`).
- **Cross-platform:** Use `pathlib.Path`, `host.current_platform()`, and run subprocesses through `proc.run` / `proc.capture` so `--dry-run` and `--verbose` work everywhere.
- **No build logic in CLI:** `./advent` wraps `CMakePresets.json`; everything buildable via `./advent` must remain buildable via `cmake --preset`.
- **User output:** Ukrainian messages via `ui.ok` / `ui.warn` / `ui.error` / `ui.hint`; raise `ui.AdventError` for user-facing errors.
- **Verify:** Check Python 3.9 compilation (`python3 -B -m py_compile tools/setup_github.py tools/advent/*.py tools/advent/commands/*.py tools/tests/*.py`), run CLI tests (`python3 -B -m unittest discover -s tools/tests -v`), and test affected commands (including `--dry-run`).
