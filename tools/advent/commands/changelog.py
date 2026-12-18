"""./advent changelog — generate a Keep a Changelog draft from Conventional Commits."""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Sequence, Tuple

from advent import proc, ui
from advent.cli import add_command

_COMMIT_RE = re.compile(
	r"^(?P<type>feat|fix|refactor|perf|test|docs|build|ci|vendor|chore)"
	r"(?:\((?P<scope>[a-z0-9_-]+)\))?(?P<bang>!)?: (?P<desc>.+)$"
)

_RECORD_SEP = "\x1e"
_FIELD_SEP = "\x1f"

_SECTION_ORDER = ("Додано", "Змінено", "Виправлено", "Інфраструктура")


def _latest_tag() -> Optional[str]:
	text = proc.capture_text(["git", "describe", "--tags", "--abbrev=0", "--match", "v*.*.*"])
	if text and text.strip():
		return text.strip()
	# Release tags live on main; on dev they may be unreachable from HEAD.
	tags = proc.capture_text(["git", "-c", "versionsort.suffix=-", "tag", "--list", "v*.*.*", "--sort=-v:refname"])
	if not tags:
		return None
	for line in tags.splitlines():
		tag = line.strip()
		if tag:
			return tag
	return None


def parse_commits(raw_log: str) -> List[Tuple[str, str]]:
	"""Parses `git log --format=%s<US>%b<RS>` into (subject, body) pairs."""
	commits: List[Tuple[str, str]] = []
	for entry in raw_log.split(_RECORD_SEP):
		entry = entry.strip("\n\r ")
		if not entry:
			continue
		parts = entry.split(_FIELD_SEP, 1)
		subject = parts[0].strip()
		body = parts[1].strip() if len(parts) > 1 else ""
		commits.append((subject, body))
	return commits


def group_commits(commits: Sequence[Tuple[str, str]], *, include_all: bool = False) -> Dict[str, List[str]]:
	"""Groups Conventional Commits into Ukrainian Keep a Changelog sections."""
	groups: Dict[str, List[str]] = {name: [] for name in _SECTION_ORDER}
	for subject, body in commits:
		match = _COMMIT_RE.match(subject)
		if not match:
			continue
		ctype = match.group("type")
		scope = match.group("scope")
		desc = match.group("desc").strip()
		is_breaking = bool(match.group("bang")) or bool(re.search(r"^BREAKING[ -]CHANGE:", body, re.MULTILINE))
		prefix = f"`{scope}`: " if scope else ""
		line = f"- {'⚠️ ' if is_breaking else ''}{prefix}{desc}"

		if is_breaking:
			groups["Змінено"].append(line)
		elif ctype == "feat":
			groups["Додано"].append(line)
		elif ctype == "fix":
			groups["Виправлено"].append(line)
		elif ctype in ("perf", "refactor"):
			groups["Змінено"].append(line)
		elif include_all:
			groups["Інфраструктура"].append(line)
	return {k: v for k, v in groups.items() if v}


def render_markdown(groups: Dict[str, List[str]]) -> str:
	lines: List[str] = []
	for section in _SECTION_ORDER:
		items = groups.get(section)
		if not items:
			continue
		lines.append(f"### {section}")
		lines.append("")
		lines.extend(items)
		lines.append("")
	return "\n".join(lines).rstrip()


def _insert_into_changelog(rendered: str) -> None:
	changelog_path = proc.ROOT / "CHANGELOG.md"
	if not changelog_path.is_file():
		raise ui.AdventError("не знайдено CHANGELOG.md")
	text = changelog_path.read_text(encoding="utf-8")
	marker = "## [Unreleased]"
	if marker not in text:
		raise ui.AdventError("у CHANGELOG.md не знайдено розділ ## [Unreleased]")
	pattern = re.compile(r"(^## \[Unreleased\][^\n]*\n)(.*?)(?=^## \[|\Z)", re.MULTILINE | re.DOTALL)
	match = pattern.search(text)
	if not match:
		raise ui.AdventError("не вдалося розібрати розділ ## [Unreleased] у CHANGELOG.md")
	tail = text[match.end():]
	replacement = f"{match.group(1)}\n{rendered}\n" + ("\n" if tail else "")
	updated = text[:match.start()] + replacement + tail
	if proc.dry_run:
		print(ui.dim("[dry-run] ") + "буде оновлено розділ ## [Unreleased] у CHANGELOG.md:")
		print(rendered)
		return
	changelog_path.write_text(updated, encoding="utf-8")
	ui.ok("чернетку записано в CHANGELOG.md → ## [Unreleased]")


def run(args) -> int:
	since = args.since or _latest_tag()
	rev_range = f"{since}..HEAD" if since else "HEAD"
	raw = proc.capture_text([
		"git", "log", "--no-merges", rev_range, f"--format=%s{_FIELD_SEP}%b{_RECORD_SEP}"
	])
	if raw is None:
		raise ui.AdventError(f"не вдалося прочитати історію комітів для {rev_range}")

	commits = parse_commits(raw)
	groups = group_commits(commits, include_all=args.all)
	if not groups:
		ui.hint(f"нових змін для CHANGELOG у діапазоні {rev_range} не знайдено (спробуй --all)")
		return 0

	rendered = render_markdown(groups)
	if args.write:
		_insert_into_changelog(rendered)
	else:
		ui.header(f"Чернетка CHANGELOG ({rev_range})")
		print(rendered)
	return 0


def register(subparsers, common) -> None:
	parser = add_command(
		subparsers, common, "changelog",
		help="згенерувати чернетку CHANGELOG.md із Conventional Commits",
		description="Читає коміти від останнього тегу v*.*.* (або від --since) та групує їх за секціями\n"
		            "Keep a Changelog (Додано / Змінено / Виправлено). З --write оновлює ## [Unreleased].",
		epilog="приклади:\n"
		       "  ./advent changelog                 показати чернетку від останнього тегу\n"
		       "  ./advent changelog --all           включити build/ci/docs/vendor/chore/test\n"
		       "  ./advent changelog --since v0.1.0  від конкретного коміту чи тегу\n"
		       "  ./advent changelog --write         записати у CHANGELOG.md → ## [Unreleased]",
	)
	parser.add_argument("--since", help="початковий тег або коміт (за замовчуванням — останній v*.*.*)")
	parser.add_argument("--all", action="store_true", help="додати секцію «Інфраструктура» (build/ci/docs/vendor/chore)")
	parser.add_argument("--write", action="store_true", help="замінити вміст ## [Unreleased] у CHANGELOG.md")
	parser.set_defaults(func=run)
