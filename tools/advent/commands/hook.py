"""./advent hook <name> — logic of git hooks. Called by the thin scripts in .githooks/, not by people."""

from __future__ import annotations

import re
from pathlib import Path
from typing import List

from advent import checks, formatting, proc, ui
from advent.cli import add_command

COMMIT_TYPES = ("feat", "fix", "refactor", "perf", "test", "docs", "build", "ci", "vendor", "chore")
_SUBJECT_RE = re.compile(r"^(" + "|".join(COMMIT_TYPES) + r")(\([a-z0-9_-]+\))?!?: \S.*[^.]$")
_CO_AUTHOR_RE = re.compile(r"^\s*(co-authored-by:|generated with claude|🤖\s*generated with)", re.IGNORECASE)
_SCISSORS_RE = re.compile(r"^#\s*-+\s*>8\s*-+\s*$")
# Messages that git itself (merge, revert, rebase --autosquash, subtree --squash) generates.
_GIT_GENERATED = ("Merge ", 'Revert "', 'Reapply "', "fixup! ", "squash! ", "amend! ", "Squashed '")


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


def _has_unstaged_changes(path: str) -> bool:
	return proc.capture(["git", "diff", "--quiet", "--", path]).returncode != 0


def pre_commit() -> int:
	failed = False
	missing_tools = set()
	staged = _staged_files()

	guard_errors = (
		checks.check_lfs_and_size(staged, staged=True)
		+ checks.check_forbidden_sources(staged)
		+ checks.check_asset_names(staged)
		+ checks.check_engine_boundaries(proc.ROOT, paths=staged)
	)
	if guard_errors:
		for err in guard_errors:
			ui.error(err)
		ui.error("коміт скасовано")
		return 1

	# Validate and format all staged files in memory before touching the working tree or index.
	pending_writes = []
	for path in staged:
		file_kind = formatting.kind(path)
		if file_kind is None:
			continue
		if (proc.ROOT / path).is_symlink():
			continue
		tool = formatting.TOOL_FOR_KIND[file_kind]
		if not proc.which(tool):
			if tool not in missing_tools:
				ui.error(f"{tool} не знайдено — встановіть його перед комітом (./advent doctor)")
				missing_tools.add(tool)
			failed = True
			continue

		staged_bytes = _staged_blob(path)
		formatted = formatting.format_content(path, staged_bytes)
		if formatted == staged_bytes:
			continue
		if _has_unstaged_changes(path):
			ui.error(f"{path} не відформатовано і має незастейджені зміни. Виправ: ./advent format {path}")
			failed = True
			continue
		pending_writes.append((path, formatted))

	if failed:
		ui.error("коміт скасовано")
		return 1

	for path, formatted in pending_writes:
		# The working file equals the staged one: safe to format it in place and re-stage.
		(proc.ROOT / path).write_bytes(formatted)
		proc.run(["git", "add", "--", path], quiet=True)
		ui.ok(f"відформатовано {path}")
	return 0


def commit_msg(message_file: str) -> int:
	raw_lines = Path(message_file).read_text(encoding="utf-8", errors="replace").splitlines()
	# Stop at Git's verbose diff scissors line so context lines from `git commit -v` are ignored.
	lines = []
	for line in raw_lines:
		if _SCISSORS_RE.match(line):
			break
		lines.append(line)
	content = [line for line in lines if not line.startswith("#") and line.strip()]
	if not content:
		return 0  # git itself aborts empty commits
	subject = content[0].rstrip()

	# Block Co-Authored-By and AI attribution footers on ALL commits, including merge/revert messages.
	for line in content[1:]:
		if _CO_AUTHOR_RE.match(line):
			ui.error("трейлер «Co-Authored-By:» та AI-атрибуція у комітах заборонені — авторство ведеться в AUTHORS.md")
			print(f'  прибери рядок: "{line.strip()}"')
			return 1

	if subject.startswith(_GIT_GENERATED):
		return 0
	if not _SUBJECT_RE.match(subject):
		ui.error("повідомлення коміту не відповідає формату:")
		print()
		print("    <тип>(<модуль>): <що зроблено, з малої літери (крім ADVENT PATCH), без крапки в кінці>")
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
	parser = add_command(
		subparsers, common, "hook",
		help=None,
		description="Логіка git-хуків (викликається з .githooks/).",
	)
	parser.add_argument("name", choices=("pre-commit", "commit-msg"))
	parser.add_argument("args", nargs="*")
	parser.set_defaults(func=run)
