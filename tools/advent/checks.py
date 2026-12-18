"""Strict repository guards shared by pre-commit hooks, ./advent check, and CI."""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath
from typing import Dict, List, Optional, Sequence, Set, Tuple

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
	r'^\s*#\s*include\s*[<"](GLFW/|volk\.h|vulkan/|vk_mem_alloc\.hp{0,2}|stb_[a-z0-9_]+\.h|(?:\.\./)*vendor/)',
	re.MULTILINE,
)
_THROW_RE = re.compile(r"\bthrow\b")

_CPP_HEADER_SUFFIXES = {".hpp", ".h", ".inl"}
_CPP_ALL_SUFFIXES = {".hpp", ".h", ".inl", ".cpp"}

_MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
_HEADING_RE = re.compile(r"^#{1,6}\s+(.+)$", re.MULTILINE)
_FENCED_BLOCK_RE = re.compile(r"```.*?```", re.DOTALL)
_INLINE_CODE_RE = re.compile(r"`[^`\n]+`")

# Matches C++ raw strings, normal strings, char literals, block comments, and line comments.
_CPP_STRIP_RE = re.compile(
	r'//[^\n]*'
	r'|/\*.*?\*/'
	r'|R"([^(\s\\]*)\(.*?\)\1"'
	r'|"(?:\\.|[^"\\\n])*"'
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
	parts = norm.split("/")
	if len(parts) >= 4 and parts[0] == "apps" and parts[2] == "assets":
		return "/".join(parts[3:])
	return None


def _strip_cpp_comments_and_strings(source: str, *, strip_strings: bool = True) -> str:
	"""Replaces comments (and optionally string/char literals) with spaces, keeping line numbers."""
	def repl(match: re.Match) -> str:
		text = match.group(0)
		if text.startswith("//") or text.startswith("/*"):
			return "".join("\n" if ch == "\n" else " " for ch in text)
		if not strip_strings:
			return text
		return "".join("\n" if ch == "\n" else " " for ch in text)

	return _CPP_STRIP_RE.sub(repl, source)


def _github_heading_slug(heading: str) -> str:
	h = heading.strip().lower()
	h = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", h)
	h = h.replace("`", "").replace("*", "")
	h = re.sub(r"[^\w\s-]", "", h, flags=re.UNICODE)
	return re.sub(r"\s+", "-", h.strip())


def _is_lfs_pointer(data: bytes) -> bool:
	return len(data) <= MAX_LFS_POINTER_BYTES and data.startswith(LFS_POINTER_PREFIX)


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
			continue
		size = int(size_text)
		if is_lfs_tracked(path, cwd=cwd):
			if size > MAX_LFS_POINTER_BYTES:
				mb = size // (1024 * 1024)
				size_desc = f"{mb} МБ" if mb > 0 else f"{size} Б"
				errors.append(
					f"{path}: LFS-файл ({size_desc}) збережено напряму в git, а не як LFS-pointer "
					"(виконай ./advent setup / git lfs install)"
				)
				continue
			blob = proc.capture(["git", "show", f":{path}"], cwd=cwd)
			if blob.returncode != 0 or not _is_lfs_pointer(blob.stdout):
				errors.append(
					f"{path}: має правило filter=lfs у .gitattributes, але в індексі немає LFS-pointer "
					"(перевір git lfs status)"
				)
		else:
			if size > MAX_FILE_BYTES:
				errors.append(
					f"{path}: {size // (1024 * 1024)} МБ і не в Git LFS (див. docs/style/Assets.md)"
				)
			elif not staged:
				work_file = base / path
				try:
					disk_size = work_file.stat().st_size if work_file.is_file() else 0
				except OSError:
					disk_size = 0
				if disk_size > MAX_FILE_BYTES:
					errors.append(
						f"{path}: {disk_size // (1024 * 1024)} МБ у робочому дереві і не в Git LFS "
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


def check_engine_boundaries(root: Path = proc.ROOT) -> List[str]:
	"""Enforces no throw in engine/ and no private backend headers in engine/include/."""
	errors: List[str] = []
	engine_dir = root / "engine"
	if not engine_dir.is_dir():
		return errors

	for path in sorted(engine_dir.rglob("*")):
		if not path.is_file():
			continue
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
			cleaned = _FENCED_BLOCK_RE.sub("", txt)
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
		cleaned = _INLINE_CODE_RE.sub("", _FENCED_BLOCK_RE.sub("", raw))
		for match in _MD_LINK_RE.finditer(cleaned):
			target = re.sub(r'\s+(?:"[^"]*"|\'[^\']*\')$', "", match.group(1).strip())
			if not target or target.startswith(("http://", "https://", "mailto:")):
				continue
			if "#" in target:
				path_part, anchor = target.split("#", 1)
			else:
				path_part, anchor = target, ""
			target_path = md if not path_part else (md.parent / path_part)
			if not target_path.exists():
				errors.append(f"{rel}: бите посилання → {target}")
				continue
			if anchor and target_path.is_file() and target_path.suffix.lower() == ".md":
				if anchor not in headings_for(target_path):
					errors.append(f"{rel}: битий якір → {target}")
	return errors


def _tracked_files(root: Path) -> List[str]:
	raw = _git_text("ls-files", "-z", cwd=root)
	return [p for p in raw.split("\0") if p]


def run_all_guards(root: Path = proc.ROOT) -> List[str]:
	"""Runs every repository guard check and returns all error messages."""
	tracked = _tracked_files(root)
	suites: List[Tuple[str, List[str]]] = [
		("LFS і розмір", check_lfs_and_size(tracked, cwd=root)),
		("заборонені вихідники", check_forbidden_sources(tracked)),
		("назви ресурсів", check_asset_names(tracked)),
		("межі engine/", check_engine_boundaries(root)),
		("Markdown-посилання", check_markdown_links(root)),
	]
	errors: List[str] = []
	for _name, suite_errors in suites:
		errors.extend(suite_errors)
	return errors
