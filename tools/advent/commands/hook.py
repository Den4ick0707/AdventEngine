"""./advent hook <name> — logic of git hooks. Called by the thin scripts in .githooks/, not by people."""

from __future__ import annotations

import re
from pathlib import Path
from typing import List

from advent import formatting, proc, ui
from advent.cli import add_command

MAX_FILE_BYTES = 5 * 1024 * 1024
COMMIT_TYPES = ("feat", "fix", "refactor", "perf", "test", "docs", "build", "ci", "vendor", "chore")
_SUBJECT_RE = re.compile(r"^(" + "|".join(COMMIT_TYPES) + r")(\([a-z0-9_-]+\))?!?: \S.*[^.]$")
_CO_AUTHOR_RE = re.compile(r"^\s*co-authored-by:", re.IGNORECASE)
# Messages that git itself (merge, revert, rebase --autosquash, subtree --squash) generates.
_GIT_GENERATED = ("Merge ", 'Revert "', "fixup! ", "squash! ", "amend! ", "Squashed '")


def _git(*args: str) -> str:
	text = proc.capture_text(["git", *args])
	return text if text is not None else ""


def _staged_files() -> List[str]:
	return [f for f in _git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z").split("\0") if f]


def _staged_blob(path: str) -> bytes:
	result = proc.capture(["git", "show", f":{path}"])
	if result.returncode != 0:
		raise ui.AdventError(f"не вдалося прочитати застейджений {path}")
	return result.stdout


def _is_lfs(path: str) -> bool:
	return _git("check-attr", "filter", "--", path).strip().endswith(": lfs")


def _has_unstaged_changes(path: str) -> bool:
	return proc.capture(["git", "diff", "--quiet", "--", path]).returncode != 0


def pre_commit() -> int:
	failed = False
	missing_tools = set()

	for path in _staged_files():
		size = int(_git("cat-file", "-s", f":{path}").strip() or 0)
		if size > MAX_FILE_BYTES and not path.startswith("vendor/") and not _is_lfs(path):
			ui.error(f"{path}: {size // (1024 * 1024)} МБ і не в Git LFS (див. docs/style/Assets.md)")
			failed = True

		file_kind = formatting.kind(path)
		if file_kind is None:
			continue
		tool = formatting.TOOL_FOR_KIND[file_kind]
		if not proc.which(tool):
			if tool not in missing_tools:
				ui.warn(f"{tool} не знайдено — такі файли не перевіряються (./advent doctor)")
				missing_tools.add(tool)
			continue

		staged = _staged_blob(path)
		formatted = formatting.format_content(path, staged)
		if formatted == staged:
			continue
		if _has_unstaged_changes(path):
			ui.error(f"{path} не відформатовано і має незастейджені зміни. Виправ: ./advent format {path}")
			failed = True
			continue
		# The working file equals the staged one: safe to format it in place and re-stage.
		(proc.ROOT / path).write_bytes(formatted)
		proc.run(["git", "add", "--", path], quiet=True)
		ui.ok(f"відформатовано {path}")

	if failed:
		ui.error("коміт скасовано")
		return 1
	return 0


def commit_msg(message_file: str) -> int:
	lines = Path(message_file).read_text(encoding="utf-8", errors="replace").splitlines()
	content = [line for line in lines if not line.startswith("#") and line.strip()]
	if not content:
		return 0  # git itself aborts empty commits
	subject = content[0].rstrip()

	if subject.startswith(_GIT_GENERATED):
		return 0
	for line in content[1:]:
		if _CO_AUTHOR_RE.match(line):
			ui.error("трейлер «Co-Authored-By:» у комітах заборонений — авторство ведеться в AUTHORS.md")
			print(f'  прибери рядок: "{line.strip()}"')
			return 1
	if not _SUBJECT_RE.match(subject):
		ui.error("повідомлення коміту не відповідає формату:")
		print()
		print("    <тип>(<модуль>): <що зроблено, з малої літери, без крапки в кінці>")
		print()
		print(f"  типи:    {' | '.join(COMMIT_TYPES)}")
		print("  приклад: feat(renderer): add swapchain recreation on window resize")
		print()
		print(f'  твоє повідомлення: "{subject}"')
		print("  правила: docs/GitWorkflow.md")
		return 1
	if len(subject) > 100:
		ui.error(f"заголовок коміту — {len(subject)} символів; ліміт 100 (бажано до 72)")
		return 1
	if len(subject) > 72:
		ui.warn(f"заголовок коміту — {len(subject)} символів; бажано до 72")
	return 0


def run(args) -> int:
	if args.name == "pre-commit":
		return pre_commit()
	if args.name == "commit-msg":
		if not args.args:
			raise ui.AdventError("commit-msg: не передано файл повідомлення")
		return commit_msg(args.args[0])
	raise ui.AdventError(f"невідомий хук: {args.name}")


def register(subparsers, common) -> None:
	parser = add_command(subparsers, common, "hook", help=None, description="Логіка git-хуків (викликається з .githooks/).")
	parser.add_argument("name", choices=("pre-commit", "commit-msg"))
	parser.add_argument("args", nargs="*")
	parser.set_defaults(func=run)
