"""Strict repository guards shared by pre-commit hooks, ./advent check, and CI."""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath
from typing import Dict, List, Optional, Sequence, Set, Tuple
from urllib.parse import unquote

from advent import proc

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_LFS_POINTER_BYTES = 1024
LFS_POINTER_PREFIX = b"version https://git-lfs.github.com/spec/v1\n"

FORBIDDEN_SOURCE_SUFFIXES = {".blend", ".psd", ".kra", ".spp"}
_BLEND_BACKUP_RE = re.compile(r"\.blend\d+$")

ALLOWED_ASSET_SPECIAL_NAMES = {"CREDITS.md", "README.md", ".gitkeep", "placeholder"}
_SNAKE_CASE_DIR_RE = re.compile(r"^[a-z0-9_]+$")
_SNAKE_CASE_FILE_RE = re.compile(r"^[a-z0-9_]+(\.[a-z0-9]+)+$")

_FORBIDDEN_PUBLIC_INCLUDE_RE = re.compile(
	r'^\s*#\s*include\s*[<"]'
	r'(GLFW/|volk\.[hc]|vulkan/|vma/vk_mem_alloc\.hp{0,2}|vk_mem_alloc\.hp{0,2}'
	r'|stb_[a-z0-9_]+\.h|(?:\.\./)*(?:vendor|src)/)',
	re.MULTILINE,
)
_THROW_RE = re.compile(r"\bthrow\b")

_CPP_HEADER_SUFFIXES = {".hpp", ".h", ".hh", ".hxx", ".inl"}
_CPP_ALL_SUFFIXES = _CPP_HEADER_SUFFIXES | {".cpp", ".cc", ".cxx", ".mm"}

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


def is_lfs_tracked(path: str, cwd: Optional[Path] = None) -> bool:
	"""Returns True if .gitattributes configures Git LFS for `path`."""
	out = _git_text("check-attr", "filter", "--", path, cwd=cwd).strip()
	return out.endswith(": lfs")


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


def _is_lfs_pointer(data: bytes) -> bool:
	return len(data) <= MAX_LFS_POINTER_BYTES and data.startswith(LFS_POINTER_PREFIX)


def _format_mb(size: int) -> str:
	return f"{size / (1024 * 1024):.1f} МБ"


def check_lfs_and_size(paths: Sequence[str], *, staged: bool = False, cwd: Optional[Path] = None) -> List[str]:
	"""Verifies LFS-tracked files store valid pointers in git and non-LFS files stay <= 5 MB."""
	errors: List[str] = []
	base = cwd or proc.ROOT
	for raw in paths:
		path = _normalize(raw)
		if not path or path.startswith("vendor/"):
			continue
		size_text = _git_text("cat-file", "-s", f":{path}", cwd=cwd).strip()
		if not size_text.isdigit():
			# Untracked file (e.g. from run_all_guards): still enforce >5 MB limit on disk.
			if not staged and not is_lfs_tracked(path, cwd=cwd):
				work_file = base / path
				try:
					disk_size = work_file.stat().st_size if work_file.is_file() else 0
				except OSError:
					disk_size = 0
				if disk_size > MAX_FILE_BYTES:
					errors.append(
						f"{path}: {_format_mb(disk_size)} у робочому дереві і не в Git LFS "
						"(див. docs/style/Assets.md)"
					)
			continue
		size = int(size_text)
		if is_lfs_tracked(path, cwd=cwd):
			# Git LFS spec stores 0-byte files directly as empty blobs (no pointer).
			if size == 0:
				continue
			if size > MAX_LFS_POINTER_BYTES:
				errors.append(
					f"{path}: LFS-файл ({_format_mb(size)}) збережено напряму в git, а не як LFS-вказівник "
					"(виконай ./advent setup / git lfs install)"
				)
				continue
			blob = proc.capture(["git", "show", f":{path}"], cwd=cwd)
			if blob.returncode != 0 or not _is_lfs_pointer(blob.stdout):
				errors.append(
					f"{path}: має правило filter=lfs у .gitattributes, але в індексі немає LFS-вказівника "
					"(перевір git lfs status)"
				)
		else:
			if size > MAX_FILE_BYTES:
				errors.append(
					f"{path}: {_format_mb(size)} і не в Git LFS (див. docs/style/Assets.md)"
				)
			elif not staged:
				work_file = base / path
				try:
					disk_size = work_file.stat().st_size if work_file.is_file() else 0
				except OSError:
					disk_size = 0
				if disk_size > MAX_FILE_BYTES:
					errors.append(
						f"{path}: {_format_mb(disk_size)} у робочому дереві і не в Git LFS "
						"(див. docs/style/Assets.md)"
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


def check_engine_boundaries(root: Path = proc.ROOT, paths: Optional[Sequence[str]] = None) -> List[str]:
	"""Enforces no throw in engine/ and no private backend headers in engine/include/.

	When ``paths`` is provided, only those repository-relative files inside ``engine/`` are checked.
	"""
	errors: List[str] = []
	engine_dir = root / "engine"
	if not engine_dir.is_dir():
		return errors

	if paths is not None:
		candidates: List[Path] = []
		for raw in paths:
			norm = _normalize(raw)
			if not norm.startswith("engine/"):
				continue
			full = root / norm
			if full.is_file():
				candidates.append(full)
		candidates = sorted(set(candidates))
	else:
		candidates = sorted(p for p in engine_dir.rglob("*") if p.is_file())

	for path in candidates:
		suffix = path.suffix.lower()
		if suffix not in _CPP_ALL_SUFFIXES:
			continue
		rel = path.relative_to(root).as_posix()
		content = path.read_text(encoding="utf-8", errors="replace")

		# Keep string literals when scanning #include so regex sees quoted headers.
		no_comments = _strip_cpp_comments_and_strings(content, strip_strings=False)
		if rel.startswith("engine/include/") and suffix in _CPP_HEADER_SUFFIXES:
			for match in _FORBIDDEN_PUBLIC_INCLUDE_RE.finditer(no_comments):
				line_no = no_comments.count("\n", 0, match.start()) + 1
				errors.append(
					f"{rel}:{line_no}: заборонений приватний заголовок у публічному API "
					f"({match.group(0).strip()})"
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


def _markdown_files(root: Path) -> List[Path]:
	if (root / ".git").exists():
		text = _git_text("ls-files", "-z", "--cached", "--others", "--exclude-standard", cwd=root)
		files = []
		for rel in text.split("\0"):
			if not rel or not rel.endswith(".md"):
				continue
			if rel.startswith(("vendor/", "build/", "docs/templates/")):
				continue
			full = root / rel
			if full.is_file():
				files.append(full)
		return sorted(files)

	result: List[Path] = []
	for path in root.rglob("*.md"):
		rel = path.relative_to(root).as_posix()
		if rel.startswith(("vendor/", "build/", "docs/templates/", ".git/")):
			continue
		if path.is_file():
			result.append(path)
	return sorted(result)


def check_markdown_links(root: Path = proc.ROOT) -> List[str]:
	"""Checks all relative Markdown file links and #heading anchors outside vendor/ and build/."""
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


def _project_files(root: Path) -> List[str]:
	raw = _git_text("ls-files", "-z", "--cached", "--others", "--exclude-standard", cwd=root)
	return [p for p in raw.split("\0") if p]


def run_all_guards(root: Path = proc.ROOT) -> List[str]:
	"""Runs every repository guard check and returns all error messages."""
	files = _project_files(root)
	suites: List[Tuple[str, List[str]]] = [
		("LFS і розмір", check_lfs_and_size(files, cwd=root)),
		("заборонені вихідники", check_forbidden_sources(files)),
		("назви ресурсів", check_asset_names(files)),
		("межі engine/", check_engine_boundaries(root)),
		("Markdown-посилання", check_markdown_links(root)),
	]
	errors: List[str] = []
	for _name, suite_errors in suites:
		errors.extend(suite_errors)
	return errors
