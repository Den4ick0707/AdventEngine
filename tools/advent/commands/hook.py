"""./advent hook <name> — logic of git hooks and CI commit/PR checks."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import List

from advent import checks, formatting, proc, ui
from advent.cli import add_command

_SCISSORS_RE = re.compile(r"^#\s*-+\s*>8\s*-+\s*$")


def _git(*args: str) -> str:
	text = proc.capture_text(["git", *args])
	return text if text is not None else ""


def _staged_files() -> List[str]:
	return [f for f in _git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z").split("\0") if f]


def _staged_all_files() -> List[str]:
	return [f for f in _git("diff", "--cached", "--name-only", "-z").split("\0") if f]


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
	staged_all = _staged_all_files()

	guard_errors = (
		checks.check_file_sizes(staged, staged=True)
		+ checks.check_forbidden_sources(staged)
		+ checks.check_asset_names(staged)
		+ checks.check_engine_boundaries(proc.ROOT, paths=staged, staged=True)
		+ checks.check_vendor_commit_isolation(staged_all)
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

	# Block Co-Authored-By, AI attribution footers, and session URLs on ALL commits.
	hits = checks.find_ai_attribution("\n".join(content[1:]))
	if hits:
		ui.error("трейлер «Co-Authored-By:» та AI-атрибуція у комітах заборонені — авторство ведеться в AUTHORS.md")
		for hit in hits:
			print(f'  прибери рядок: "{hit}"')
		return 1

	subject_err = checks.check_commit_subject(subject)
	if subject_err:
		ui.error(subject_err)
		if "не відповідає формату" in subject_err:
			print()
			print("  типи:    " + " | ".join(checks.COMMIT_TYPES))
			print("  приклад: feat(renderer): add swapchain recreation on window resize")
			print("  правила: docs/GitWorkflow.md")
		return 1
	return 0


def check_commits(rev_range: str, *, strict_subjects: bool = False) -> int:
	"""CI helper: checks a git rev-range for AI attribution and optionally commit subject rules."""
	raw = proc.capture_text(["git", "log", rev_range, "--format=%H%x1f%s%x1f%b%x1e"])
	if raw is None:
		ui.error(f"не вдалося прочитати коміти в діапазоні {rev_range}")
		return 1
	failed = False
	for entry in raw.split("\x1e"):
		entry = entry.strip("\n\r ")
		if not entry:
			continue
		parts = entry.split("\x1f", 2)
		sha = parts[0][:8]
		subject = parts[1] if len(parts) > 1 else ""
		body = parts[2] if len(parts) > 2 else ""
		hits = checks.find_ai_attribution(body)
		if hits:
			failed = True
			ui.error(f"коміт {sha} ({subject}) містить заборонену AI-атрибуцію:")
			for hit in hits:
				print(f"  {hit}")
		if strict_subjects:
			err = checks.check_commit_subject(subject)
			if err:
				failed = True
				ui.error(f"коміт {sha}: {err}")
	if failed:
		return 1
	ui.ok(f"коміти у {rev_range} пройшли перевірку")
	return 0


def check_pr_text(title: str, body: str) -> int:
	"""CI helper: validates PR title (Conventional Commits) and PR body (no AI attribution)."""
	failed = False
	if title:
		err = checks.check_commit_subject(title)
		if err:
			failed = True
			ui.error(f"заголовок PR: {err}")
	hits = checks.find_ai_attribution(body)
	if hits:
		failed = True
		ui.error("опис PR містить заборонену AI-атрибуцію (AGENTS.md #2):")
		for hit in hits:
			print(f"  {hit}")
	if failed:
		return 1
	ui.ok("заголовок та опис PR відповідають правилам")
	return 0


def run(args) -> int:
	if args.name == "pre-commit":
		return pre_commit()
	if args.name == "commit-msg":
		if not args.args:
			raise ui.AdventError("commit-msg очікує шлях до файлу повідомлення")
		return commit_msg(args.args[0])
	if args.name == "check-commits":
		if not args.args:
			raise ui.AdventError("check-commits очікує діапазон комітів (напр. origin/dev..HEAD)")
		return check_commits(args.args[0], strict_subjects=bool(args.strict_subjects))
	if args.name == "check-pr":
		title = os.environ.get("ADVENT_PR_TITLE", "")
		body = os.environ.get("ADVENT_PR_BODY", "")
		return check_pr_text(title, body)
	raise ui.AdventError(f"невідомий хук: {args.name}")


def register(subparsers, common) -> None:
	# Hidden from --help (help=None): invoked by scripts in .githooks/ and CI, not directly by developers.
	parser = add_command(subparsers, common, "hook", help=None)
	parser.add_argument("name", choices=("pre-commit", "commit-msg", "check-commits", "check-pr"))
	parser.add_argument("--strict-subjects", action="store_true")
	parser.add_argument("args", nargs="*")
	parser.set_defaults(func=run)
