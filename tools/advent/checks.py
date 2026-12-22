"""Strict repository guards shared by pre-commit hooks, ./advent check, and CI."""

from __future__ import annotations

import json
import re
from pathlib import Path, PurePosixPath
from typing import Dict, List, Optional, Sequence, Set, Tuple
from urllib.parse import unquote

from advent import proc

MAX_FILE_BYTES = 5 * 1024 * 1024

FORBIDDEN_SOURCE_SUFFIXES = {".blend", ".psd", ".kra", ".spp"}
_BLEND_BACKUP_RE = re.compile(r"\.blend\d+$")

ALLOWED_ASSET_SPECIAL_NAMES = {"CREDITS.md", "README.md", ".gitkeep"}
_SNAKE_CASE_DIR_RE = re.compile(r"^[a-z0-9_]+$")
_SNAKE_CASE_FILE_RE = re.compile(r"^[a-z0-9_]+(\.[a-z0-9]+)+$")

# ---------- Commit message & AI attribution rules (SSOT for hook.py and CI) ----------

COMMIT_TYPES = ("feat", "fix", "refactor", "perf", "test", "docs", "build", "ci", "vendor", "chore")
SUBJECT_RE = re.compile(r"^(" + "|".join(COMMIT_TYPES) + r")(\([a-z0-9_-]+\))?!?: \S.*[^.]$")
GIT_GENERATED_PREFIXES = ("Merge ", 'Revert "', 'Reapply "', "fixup! ", "squash! ", "amend! ", "Squashed '")

_AI_ATTRIBUTION_LINE_RE = re.compile(
	r"^\s*(?:"
	r"co-authored-by:"
	r"|assisted-by:"
	r"|generated\s+(?:with|by)\s+\[?(?:claude|gemini|antigravity|copilot|cursor|openai|chatgpt|ai)\b"
	r"|🤖\s*generated\s+(?:with|by)\b"
	r")",
	re.IGNORECASE,
)
_AI_SESSION_URL_RE = re.compile(r"https?://claude\.ai/code/\S*", re.IGNORECASE)

# ---------- Engine API & C++ boundary rules ----------

_FORBIDDEN_PUBLIC_INCLUDE_RE = re.compile(
	r'^\s*#\s*include\s*[<"]'
	r'(GLFW/|volk\.[hc]|vulkan/|vk_video/|vma/vk_mem_alloc\.hp{0,2}|vk_mem_alloc\.hp{0,2}'
	r'|stb_[a-z0-9_]+\.h|doctest/|spdlog/|fmt/|(?:\.\./)*(?:vendor|src)/)',
	re.MULTILINE | re.IGNORECASE,
)
_QUOTED_INCLUDE_RE = re.compile(r'^\s*#\s*include\s*"([^"]+)"', re.MULTILINE)
_THROW_RE = re.compile(r"\bthrow\b")

_CPP_HEADER_SUFFIXES = {".hpp", ".h", ".hh", ".hxx", ".inl"}
_CPP_ALL_SUFFIXES = _CPP_HEADER_SUFFIXES | {".cpp", ".cc", ".cxx", ".mm"}

# ---------- Governance & SSOT rules ----------

VENDOR_AGENT_FILE_NAMES = {
	"AGENTS.md",
	"CLAUDE.md",
	"GEMINI.md",
	".cursorrules",
	"copilot-instructions.md",
}
ALLOWED_VENDOR_AGENT_FILES = {
	"vendor/VulkanMemoryAllocator/AGENTS.md",
}
FORBIDDEN_EXTERNAL_SKILL_SCRIPTS = {".sh", ".py", ".ps1", ".bat", ".cmd", ".bash", ".zsh"}

_MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
_HEADING_RE = re.compile(r"^#{1,6}\s+(.+)$", re.MULTILINE)
_FENCED_BLOCK_RE = re.compile(r"^(`{3,}|~{3,})[^\n]*\n.*?^\1[ \t]*$", re.MULTILINE | re.DOTALL)
_INLINE_CODE_RE = re.compile(r"(`+)([^`\n]+?)\1")

# Matches comments, raw strings, normal strings, numeric literals (including C++14 digit separators
# like 1'000), and char literals. Numeric literals MUST precede char literals so "'" inside 1'000
# never swallows subsequent code on the same line.
_CPP_STRIP_RE = re.compile(
	r"//[^\n]*"
	r"|/\*.*?\*/"
	r'|R"([^(\s\\]*)\(.*?\)\1"'
	r'|"(?:\\.|[^"\\\n])*"'
	r"|\b\d(?:[0-9a-zA-Z._']|[eEpP][+-])*"
	r"|'(?:\\.|[^'\\\n])*'",
	re.DOTALL,
)


def _normalize(path: str) -> str:
	return path.replace("\\", "/")


def _git_text(*args: str, cwd: Optional[Path] = None) -> str:
	text = proc.capture_text(["git", *args], cwd=cwd)
	return text if text is not None else ""


def find_ai_attribution(text: str) -> List[str]:
	"""Returns offending lines containing Co-Authored-By trailers, AI footers, or session URLs."""
	hits: List[str] = []
	for line in text.splitlines():
		if _AI_ATTRIBUTION_LINE_RE.match(line) or _AI_SESSION_URL_RE.search(line):
			hits.append(line.strip())
	return hits


def check_commit_subject(subject: str) -> Optional[str]:
	"""Validates a commit subject against Conventional Commits (returns Ukrainian error or None)."""
	clean = subject.rstrip()
	if not clean or clean.startswith(GIT_GENERATED_PREFIXES):
		return None
	if not SUBJECT_RE.match(clean):
		return (
			"повідомлення коміту не відповідає формату: "
			"<тип>(<модуль>): <опис з малої літери, без крапки в кінці> "
			f'(отримано: "{clean}")'
		)
	desc = clean.split(": ", 1)[1]
	if desc[0].isupper() and not desc.startswith("ADVENT PATCH"):
		return f'опис після «:» починається з малої літери (отримано: "{clean}")'
	if len(clean) > 100:
		return f"заголовок коміту — {len(clean)} символів; ліміт 100 (бажано до 72)"
	return None


def check_vendor_commit_isolation(paths: Sequence[str]) -> List[str]:
	"""Prevents mixing vendor/<lib>/* edits with non-vendor code in the same commit."""
	normalized = [_normalize(p) for p in paths if p]
	vendor_lib_files = [
		p for p in normalized
		if p.startswith("vendor/") and p != "vendor/README.md"
	]
	if not vendor_lib_files:
		return []
	non_vendor = [
		p for p in normalized
		if not p.startswith("vendor/") and p != "THIRD_PARTY_LICENSES.md"
	]
	if not non_vendor:
		return []
	sample = ", ".join(non_vendor[:3]) + (" ..." if len(non_vendor) > 3 else "")
	return [
		"зміни всередині vendor/<lib>/ мають іти окремим комітом vendor(<lib>): ... "
		f"(не змішувати з: {sample}; див. AGENTS.md #5)"
	]


def _batch_check_attrs(paths: Sequence[str], attrs: Sequence[str], cwd: Optional[Path] = None) -> Dict[str, Dict[str, str]]:
	"""Queries git attributes for many paths in a single `git check-attr --stdin -z` subprocess."""
	if not paths:
		return {}
	stdin_data = ("\0".join(paths) + "\0").encode("utf-8")
	res = proc.capture(["git", "check-attr", "--stdin", "-z", *attrs], cwd=cwd, stdin=stdin_data)
	if res.returncode != 0:
		return {}
	parts = res.stdout.decode("utf-8", errors="replace").split("\0")
	result: Dict[str, Dict[str, str]] = {}
	i = 0
	while i + 2 < len(parts):
		path, attr, val = parts[i], parts[i + 1], parts[i + 2]
		i += 3
		if path:
			result.setdefault(path, {})[attr] = val
	return result


def _batch_index_sizes(paths: Sequence[str], cwd: Optional[Path] = None) -> Dict[str, int]:
	"""Queries git index blob sizes for many paths in a single `git cat-file --batch-check` call."""
	if not paths:
		return {}
	# Only pass paths without embedded newlines; filenames in this repo never contain newlines.
	safe_paths = [p for p in paths if "\n" not in p and "\r" not in p]
	if not safe_paths:
		return {}
	stdin_data = "".join(f":{p}\n" for p in safe_paths).encode("utf-8")
	res = proc.capture(["git", "cat-file", "--batch-check=%(objecttype) %(objectsize)"], cwd=cwd, stdin=stdin_data)
	if res.returncode != 0:
		return {}
	sizes: Dict[str, int] = {}
	lines = res.stdout.decode("utf-8", errors="replace").splitlines()
	for path, line in zip(safe_paths, lines):
		tokens = line.split()
		if len(tokens) == 2 and tokens[0] == "blob" and tokens[1].isdigit():
			sizes[path] = int(tokens[1])
	return sizes


def _asset_relative_path(path: str) -> Optional[str]:
	"""Returns the path relative to an asset root, or None if `path` is not an asset."""
	norm = _normalize(path)
	if norm.startswith("engine_resource/"):
		return norm[len("engine_resource/"):]
	if norm.startswith("tests/data/"):
		return norm[len("tests/data/"):]
	parts = norm.split("/")
	if len(parts) >= 4 and parts[0] == "apps" and parts[2] == "assets":
		return "/".join(parts[3:])
	return None


def _blank_keeping_newlines(text: str) -> str:
	return "".join("\n" if ch == "\n" else " " for ch in text)


def _strip_cpp_comments_and_strings(source: str, *, strip_strings: bool = True) -> str:
	"""Replaces comments (and optionally string/char literals) with spaces, keeping line numbers."""
	def repl(match: re.Match) -> str:
		text = match.group(0)
		if text.startswith("//") or text.startswith("/*"):
			return _blank_keeping_newlines(text)
		# Preserve numeric literals (including C++14 digit separators such as 1'000).
		if text[0].isdigit():
			return text
		if not strip_strings:
			return text
		return _blank_keeping_newlines(text)

	return _CPP_STRIP_RE.sub(repl, source)


def _strip_markdown_code(source: str) -> str:
	"""Removes fenced code blocks and inline code spans while preserving line numbers."""
	no_fences = _FENCED_BLOCK_RE.sub(lambda m: _blank_keeping_newlines(m.group(0)), source)
	return _INLINE_CODE_RE.sub(lambda m: _blank_keeping_newlines(m.group(0)), no_fences)


def _github_heading_slug(heading: str) -> str:
	h = heading.strip().lower()
	h = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", h)
	h = h.replace("`", "").replace("*", "")
	h = re.sub(r"[^\w\s-]", "", h, flags=re.UNICODE)
	# GitHub converts every whitespace character individually (e.g. "010 — 2026" -> "010--2026").
	return re.sub(r"\s", "-", h.strip())


def _format_mb(size: int) -> str:
	return f"{size / (1024 * 1024):.1f} МБ"


def check_file_sizes(paths: Sequence[str], *, staged: bool = False, cwd: Optional[Path] = None) -> List[str]:
	"""Blocks committing or staging non-vendor files larger than MAX_FILE_BYTES (5 MB; ADR 0007)."""
	errors: List[str] = []
	base = cwd or proc.ROOT
	filtered = [
		_normalize(raw) for raw in paths
		if raw and not _normalize(raw).startswith("vendor/")
	]
	if not filtered:
		return errors

	sizes_map = _batch_index_sizes(filtered, cwd=cwd)
	for path in filtered:
		index_size = sizes_map.get(path)
		if index_size is not None and index_size > MAX_FILE_BYTES:
			errors.append(
				f"{path}: {_format_mb(index_size)} перевищує ліміт 5 МБ для git "
				"(важкі асети зберігаємо у зовнішньому сховищі — див. docs/style/Assets.md)"
			)
			continue
		if not staged:
			work_file = base / path
			try:
				disk_size = work_file.stat().st_size if work_file.is_file() else 0
			except OSError:
				disk_size = 0
			if disk_size > MAX_FILE_BYTES:
				errors.append(
					f"{path}: {_format_mb(disk_size)} у робочому дереві перевищує ліміт 5 МБ для git "
					"(важкі асети зберігаємо у зовнішньому сховищі — див. docs/style/Assets.md)"
				)
	return errors


def check_forbidden_sources(paths: Sequence[str]) -> List[str]:
	"""Blocks raw authoring files (.blend, .psd, .kra, .spp) outside vendor/."""
	errors: List[str] = []
	for raw in paths:
		path = _normalize(raw)
		if not path or path.startswith("vendor/"):
			continue
		suffix = PurePosixPath(path).suffix.lower()
		if suffix in FORBIDDEN_SOURCE_SUFFIXES or _BLEND_BACKUP_RE.search(suffix):
			errors.append(
				f"{path}: вихідний файл ресурсу ({suffix}) не можна комітити в репозиторій "
				"(див. docs/style/Assets.md)"
			)
	return errors


def check_asset_names(paths: Sequence[str]) -> List[str]:
	"""Enforces lowercase snake_case directory and file names inside asset folders."""
	errors: List[str] = []
	for raw in paths:
		path = _normalize(raw)
		rel = _asset_relative_path(path)
		if rel is None:
			continue
		p = PurePosixPath(rel)
		for part in p.parts[:-1]:
			if not _SNAKE_CASE_DIR_RE.match(part):
				errors.append(
					f"{path}: папка ресурсу «{part}» має бути у форматі snake_case "
					"(лише a-z, 0-9, _; див. docs/style/Assets.md)"
				)
				break
		if p.name in ALLOWED_ASSET_SPECIAL_NAMES:
			continue
		if not _SNAKE_CASE_FILE_RE.match(p.name):
			errors.append(
				f"{path}: назва файлу «{p.name}» має бути у форматі snake_case "
				"(лише a-z, 0-9, _ і розширення у нижньому регістрі; див. docs/style/Assets.md)"
			)
	return errors


def _is_public_header_template(rel: str) -> bool:
	return rel.startswith("cmake/templates/") and (rel.endswith(".hpp.in") or rel.endswith(".h.in"))


def _read_candidate_text(root: Path, rel: str, *, staged: bool) -> Optional[str]:
	if staged:
		res = proc.capture(["git", "show", f":{rel}"], cwd=root)
		if res.returncode != 0:
			return None
		return res.stdout.decode("utf-8", errors="replace")
	full = root / rel
	if not full.is_file():
		return None
	return full.read_text(encoding="utf-8", errors="replace")


def check_engine_boundaries(
	root: Path = proc.ROOT,
	paths: Optional[Sequence[str]] = None,
	*,
	staged: bool = False,
) -> List[str]:
	"""Enforces no throw in engine/ and no private backend/relative headers in public API headers.

	When ``paths`` is provided, only those repository-relative files inside ``engine/`` or
	``cmake/templates/*.hpp.in`` are checked. When ``staged=True``, reads blobs from git index.
	"""
	errors: List[str] = []

	if paths is not None:
		rel_candidates: List[str] = []
		for raw in paths:
			norm = _normalize(raw)
			if norm.startswith("engine/") or _is_public_header_template(norm):
				rel_candidates.append(norm)
		rel_candidates = sorted(set(rel_candidates))
	else:
		rel_candidates = []
		engine_dir = root / "engine"
		if engine_dir.is_dir():
			rel_candidates.extend(p.relative_to(root).as_posix() for p in engine_dir.rglob("*") if p.is_file())
		templates_dir = root / "cmake" / "templates"
		if templates_dir.is_dir():
			rel_candidates.extend(
				p.relative_to(root).as_posix()
				for p in templates_dir.rglob("*")
				if p.is_file() and _is_public_header_template(p.relative_to(root).as_posix())
			)
		rel_candidates = sorted(set(rel_candidates))

	for rel in rel_candidates:
		is_template = _is_public_header_template(rel)
		suffix = PurePosixPath(rel).suffix.lower()
		if not is_template and suffix not in _CPP_ALL_SUFFIXES:
			continue

		content = _read_candidate_text(root, rel, staged=staged)
		if content is None:
			continue

		# Keep string literals when scanning #include so regex sees quoted headers.
		no_comments = _strip_cpp_comments_and_strings(content, strip_strings=False)
		is_public_header = is_template or (rel.startswith("engine/include/") and suffix in _CPP_HEADER_SUFFIXES)
		if is_public_header:
			flagged_lines: Set[int] = set()
			for match in _FORBIDDEN_PUBLIC_INCLUDE_RE.finditer(no_comments):
				line_no = no_comments.count("\n", 0, match.start()) + 1
				flagged_lines.add(line_no)
				errors.append(
					f"{rel}:{line_no}: заборонений приватний заголовок у публічному API "
					f"({match.group(0).strip()})"
				)
			# Public headers must include other engine headers via full "advent/..." paths (docs/style/Cpp.md).
			for match in _QUOTED_INCLUDE_RE.finditer(no_comments):
				line_no = no_comments.count("\n", 0, match.start()) + 1
				if line_no in flagged_lines:
					continue
				inc_target = match.group(1)
				if not inc_target.startswith("advent/"):
					errors.append(
						f"{rel}:{line_no}: публічний заголовок може підключати лапками лише заголовки з "
						f'"advent/..." (отримано: "{inc_target}"; див. docs/style/Cpp.md)'
					)

		code_only = _strip_cpp_comments_and_strings(content, strip_strings=True)
		for match in _THROW_RE.finditer(code_only):
			line_no = code_only.count("\n", 0, match.start()) + 1
			errors.append(
				f"{rel}:{line_no}: використання `throw` заборонене в engine/ "
				"(використовуй std::expected<T, Error>; ADR 0009)"
			)
	return errors


def _is_doxygen_input_md(rel: str) -> bool:
	return rel in ("README.md", "CHANGELOG.md", "vendor/README.md") or rel.startswith("docs/")


def _is_skipped_md(rel: str) -> bool:
	if rel == "vendor/README.md":
		return False
	return rel.startswith(("vendor/", "build/", "docs/templates/", ".git/", "docs/.obsidian/"))


def _markdown_files(root: Path) -> List[Path]:
	if (root / ".git").exists():
		text = _git_text("ls-files", "-z", "--cached", "--others", "--exclude-standard", cwd=root)
		files = []
		for rel in text.split("\0"):
			if not rel or not rel.endswith(".md") or _is_skipped_md(rel):
				continue
			full = root / rel
			if full.is_file():
				files.append(full)
		return sorted(files)

	result: List[Path] = []
	for path in root.rglob("*.md"):
		rel = path.relative_to(root).as_posix()
		if _is_skipped_md(rel):
			continue
		if path.is_file():
			result.append(path)
	return sorted(result)


def check_markdown_links(root: Path = proc.ROOT) -> List[str]:
	"""Checks all relative Markdown file links and #heading anchors (including vendor/README.md)."""
	errors: List[str] = []
	md_files = _markdown_files(root)
	anchors_cache: Dict[Path, Set[str]] = {}

	def headings_for(file_path: Path) -> Set[str]:
		resolved = file_path.resolve()
		if resolved not in anchors_cache:
			txt = resolved.read_text(encoding="utf-8", errors="replace")
			cleaned = _FENCED_BLOCK_RE.sub(lambda m: _blank_keeping_newlines(m.group(0)), txt)
			counts: Dict[str, int] = {}
			slugs: Set[str] = set()
			for m in _HEADING_RE.finditer(cleaned):
				base_slug = _github_heading_slug(m.group(1))
				count = counts.get(base_slug, 0)
				counts[base_slug] = count + 1
				slug = base_slug if count == 0 else f"{base_slug}-{count}"
				slugs.add(slug)
			anchors_cache[resolved] = slugs
		return anchors_cache[resolved]

	for md in md_files:
		rel = md.relative_to(root).as_posix()
		raw = md.read_text(encoding="utf-8", errors="replace")
		cleaned = _strip_markdown_code(raw)
		for match in _MD_LINK_RE.finditer(cleaned):
			line_no = cleaned.count("\n", 0, match.start()) + 1
			target = re.sub(r'\s+(?:"[^"]*"|\'[^\']*\')$', "", match.group(1).strip())
			if target.startswith("<") and target.endswith(">"):
				target = target[1:-1].strip()
			if not target or target.startswith(("http://", "https://", "mailto:")):
				continue
			if "#" in target:
				path_part, anchor = target.split("#", 1)
			else:
				path_part, anchor = target, ""
			decoded_path = unquote(path_part)
			if not decoded_path:
				target_path = md
			elif decoded_path.startswith("/"):
				target_path = root / decoded_path.lstrip("/")
			else:
				target_path = md.parent / decoded_path
			if not target_path.exists():
				errors.append(f"{rel}:{line_no}: бите посилання → {target}")
				continue
			if anchor and target_path.is_file() and target_path.suffix.lower() == ".md":
				if anchor not in headings_for(target_path):
					errors.append(f"{rel}:{line_no}: битий якір → {target}")
				elif path_part and _is_doxygen_input_md(rel):
					errors.append(
						f"{rel}:{line_no}: міжфайловий якір у Doxygen-документі ({target}) "
						"ламається на GitHub Pages — прибери #..."
					)
	return errors


def check_governance(root: Path = proc.ROOT) -> List[str]:
	"""Unified SSOT & Governance guard: vendor hygiene, AI skills/symlinks, and ADR/design indices."""
	errors: List[str] = []

	# 1. Vendor hygiene: detect unreviewed upstream agent files and .gitattributes overrides.
	vendor_dir = root / "vendor"
	if vendor_dir.is_dir():
		sample_vendor_files: List[str] = []
		for lib_dir in sorted(vendor_dir.iterdir()):
			if not lib_dir.is_dir():
				continue
			sampled = 0
			for child in sorted(lib_dir.rglob("*")):
				if not child.is_file():
					continue
				rel = child.relative_to(root).as_posix()
				if child.name in VENDOR_AGENT_FILE_NAMES and rel not in ALLOWED_VENDOR_AGENT_FILES:
					errors.append(
						f"{rel}: неперевірений файл інструкцій для ШІ у vendor/ "
						"(перевір вміст і додай до ALLOWED_VENDOR_AGENT_FILES або задокументуй)"
					)
				if sampled < 5 and child.suffix.lower() in {".h", ".hpp", ".c", ".cpp", ".md", ".sh", ".bat"}:
					sample_vendor_files.append(rel)
					sampled += 1
		if (root / ".git").exists() and sample_vendor_files:
			attrs = _batch_check_attrs(sample_vendor_files, ["text", "eol"], cwd=root)
			for rel, val_map in sorted(attrs.items()):
				if val_map.get("text") not in ("unset", "unspecified", None):
					errors.append(
						f"{rel}: upstream .gitattributes перекриває vendor/** -text "
						f"(text={val_map.get('text')}; потрібна правка ADVENT PATCH)"
					)
				if val_map.get("eol") not in ("unset", "unspecified", None):
					errors.append(
						f"{rel}: upstream .gitattributes перекриває vendor/** -eol "
						f"(eol={val_map.get('eol')}; потрібна правка ADVENT PATCH)"
					)

	# 2. Claude settings JSON & .claude/skills git symlink (120000 -> ../.agents/skills).
	claude_settings = root / ".claude" / "settings.json"
	if claude_settings.is_file():
		try:
			json.loads(claude_settings.read_text(encoding="utf-8"))
		except (OSError, ValueError) as exc:
			errors.append(f".claude/settings.json: невалідний JSON ({exc})")

	if (root / ".claude").is_dir() and (root / ".git").exists():
		stage_line = _git_text("ls-files", "--stage", "--", ".claude/skills", cwd=root).strip()
		if stage_line:
			mode = stage_line.split()[0]
			target = _git_text("show", ":.claude/skills", cwd=root).strip()
			if mode != "120000" or target != "../.agents/skills":
				errors.append(
					f".claude/skills: має бути git-симлінком (120000) на ../.agents/skills "
					f"(зараз mode={mode}, target={target!r})"
				)

	# 3. Project skills frontmatter (.agents/skills/<dir>/SKILL.md).
	skills_dir = root / ".agents" / "skills"
	if skills_dir.is_dir():
		for skill_dir in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
			skill_md = skill_dir / "SKILL.md"
			if not skill_md.is_file():
				errors.append(f".agents/skills/{skill_dir.name}: відсутній SKILL.md")
				continue
			text = skill_md.read_text(encoding="utf-8", errors="replace")
			fm = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
			if not fm:
				errors.append(f".agents/skills/{skill_dir.name}/SKILL.md: відсутній YAML frontmatter")
				continue
			fm_text = fm.group(1)
			name_match = re.search(r"^name:\s*(\S+)\s*$", fm_text, re.MULTILINE)
			desc_match = re.search(r"^description:\s*(.+)$", fm_text, re.MULTILINE)
			if not name_match or name_match.group(1) != skill_dir.name:
				errors.append(
					f".agents/skills/{skill_dir.name}/SKILL.md: поле name має збігатися з папкою "
					f"«{skill_dir.name}»"
				)
			if not desc_match:
				errors.append(f".agents/skills/{skill_dir.name}/SKILL.md: відсутнє поле description")

	# 4. External skills isolation (no executable scripts, registry & router sync).
	ext_dir = root / ".agents" / "external-skills"
	if ext_dir.is_dir():
		ext_readme_path = ext_dir / "README.md"
		router_path = skills_dir / "advent-external-skills" / "SKILL.md"
		ext_readme = ext_readme_path.read_text(encoding="utf-8", errors="replace") if ext_readme_path.is_file() else ""
		router_text = router_path.read_text(encoding="utf-8", errors="replace") if router_path.is_file() else ""
		for child in sorted(ext_dir.rglob("*")):
			if child.is_file() and child.suffix.lower() in FORBIDDEN_EXTERNAL_SKILL_SCRIPTS:
				rel = child.relative_to(root).as_posix()
				errors.append(f"{rel}: виконувані скрипти заборонені в .agents/external-skills/ (ADR 0011)")
		for skill_dir in sorted(p for p in ext_dir.iterdir() if p.is_dir() and p.name != "licenses"):
			if not (skill_dir / "SKILL.md").is_file():
				errors.append(f".agents/external-skills/{skill_dir.name}: відсутній SKILL.md")
			if ext_readme and f"`{skill_dir.name}`" not in ext_readme:
				errors.append(
					f".agents/external-skills/{skill_dir.name}: не зареєстрований у .agents/external-skills/README.md"
				)
			if router_text and f".agents/external-skills/{skill_dir.name}/SKILL.md" not in router_text:
				errors.append(
					f".agents/external-skills/{skill_dir.name}: відсутній у роутері "
					".agents/skills/advent-external-skills/SKILL.md"
				)

	# 5. ADR & Design indices stay synced with actual files.
	decisions_dir = root / "docs" / "decisions"
	decisions_readme = decisions_dir / "README.md"
	if decisions_dir.is_dir() and decisions_readme.is_file():
		index_text = decisions_readme.read_text(encoding="utf-8", errors="replace")
		for adr_file in sorted(decisions_dir.glob("[0-9][0-9][0-9][0-9]-*.md")):
			if adr_file.name == "0000-template.md":
				continue
			if f"({adr_file.name})" not in index_text:
				errors.append(f"docs/decisions/{adr_file.name}: відсутній у таблиці docs/decisions/README.md")

	design_dir = root / "docs" / "design"
	design_readme = design_dir / "README.md"
	if design_dir.is_dir() and design_readme.is_file():
		index_text = design_readme.read_text(encoding="utf-8", errors="replace")
		for spec_file in sorted(design_dir.glob("[0-9][0-9][0-9][0-9]-*.md")):
			if f"({spec_file.name})" not in index_text:
				errors.append(f"docs/design/{spec_file.name}: відсутній у таблиці docs/design/README.md")
		for overview_file in sorted(design_dir.glob("module-*.md")):
			if f"({overview_file.name})" not in index_text:
				errors.append(f"docs/design/{overview_file.name}: відсутній у таблиці docs/design/README.md")

	return errors


def _project_files(root: Path) -> List[str]:
	raw = _git_text("ls-files", "-z", "--cached", "--others", "--exclude-standard", cwd=root)
	return [p for p in raw.split("\0") if p and (root / p).exists()]


def run_all_guards(root: Path = proc.ROOT) -> List[str]:
	"""Runs every repository guard check and returns all error messages."""
	files = _project_files(root)
	suites: List[Tuple[str, List[str]]] = [
		("розмір файлів", check_file_sizes(files, cwd=root)),
		("заборонені вихідники", check_forbidden_sources(files)),
		("назви ресурсів", check_asset_names(files)),
		("межі engine/", check_engine_boundaries(root)),
		("Markdown-посилання", check_markdown_links(root)),
		("управління та SSOT", check_governance(root)),
	]
	errors: List[str] = []
	for _name, suite_errors in suites:
		errors.extend(suite_errors)
	return errors
