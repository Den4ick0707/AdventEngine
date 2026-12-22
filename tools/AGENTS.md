# CLI & Automation Rules (`tools/`)

Read [docs/Cli.md](../docs/Cli.md) and [docs/decisions/0010-cli-in-python.md](../docs/decisions/0010-cli-in-python.md) before modifying `tools/`.

- **Python 3.9+ stdlib only:** No third-party `pip` dependencies, no `match` statements, no runtime `X | Y` type unions (always `from __future__ import annotations` and `typing.Optional` / `List` / `Dict`).
- **Cross-platform:** Use `pathlib.Path`, `host.current_platform()`, `proc.write_utf8_lf()` (strict LF even on Windows), and (inside `tools/advent/`) run subprocesses through `proc.run` / `proc.capture` so `--dry-run` and `--verbose` work everywhere (`tools/setup_github.py` is standalone).
- **No build logic in CLI:** `./advent` wraps `CMakePresets.json`; everything buildable via `./advent` must remain buildable via `cmake --preset`.
- **User output:** In `tools/advent/`, print Ukrainian messages via `ui.ok` / `ui.warn` / `ui.error` / `ui.hint` and raise `ui.AdventError` for user-facing errors.
- **Verify:** Check Python 3.9 compatibility (`uv run --python 3.9 --no-project python -B -m unittest discover -s tools/tests -v`; fallback `python3 -B -m unittest discover -s tools/tests -v`), and run `./advent check --guards-only` + affected commands (including `--dry-run`).
