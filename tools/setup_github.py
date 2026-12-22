#!/usr/bin/env python3
"""One-time (idempotent) GitHub repository configuration via `gh api`.

Configures merge strategies, issue labels, branch rulesets for `dev` and `main`,
and GitHub Pages (GitHub Actions source). Requires `gh auth login` with repo admin access.

Usage:
	python3 tools/setup_github.py --dry-run
	python3 tools/setup_github.py
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from typing import Any, Dict, List, Optional

DEFAULT_REPO = "Den4ick0707/AdventEngine"

REQUIRED_CHECKS = [
	"PR Title",
	"Checks (Format, Docs, CLI)",
	"Linux (GCC)",
	"Linux (Clang + Tidy)",
	"macOS (Apple Silicon)",
	"Windows (MSVC)",
]

REPO_SETTINGS: Dict[str, Any] = {
	"description": "Cross-platform C++23 / Vulkan game engine",
	"homepage": "https://den4ick0707.github.io/AdventEngine/",
	"has_issues": True,
	"has_wiki": False,
	"allow_squash_merge": True,
	"allow_merge_commit": True,  # Required for vendor/ git subtree PRs and dev -> main releases
	"allow_rebase_merge": False,
	"delete_branch_on_merge": True,
	"squash_merge_commit_title": "PR_TITLE",
	"squash_merge_commit_message": "BLANK",
}

LABELS: List[Dict[str, str]] = [
	{"name": "bug", "color": "d73a4a", "description": "Щось падає, працює не так або не збирається"},
	{"name": "enhancement", "color": "a2eeef", "description": "Нова можливість або покращення рушія"},
	{"name": "task", "color": "1d76db", "description": "Технічна задача: рефакторинг, збірка, CI, документація"},
	{"name": "vendor", "color": "5319e7", "description": "Додавання, оновлення або правка бібліотеки у vendor/"},
]


def _ruleset_payload(name: str, ref: str, *, allowed_merge_methods: List[str]) -> Dict[str, Any]:
	return {
		"name": name,
		"target": "branch",
		"enforcement": "active",
		"bypass_actors": [
			{
				"actor_id": 5,  # Repository Admin
				"actor_type": "RepositoryRole",
				"bypass_mode": "always",
			}
		],
		"conditions": {
			"ref_name": {
				"include": [ref],
				"exclude": [],
			}
		},
		"rules": [
			{"type": "deletion"},
			{"type": "non_fast_forward"},
			{
				"type": "pull_request",
				"parameters": {
					"required_approving_review_count": 1,
					"dismiss_stale_reviews_on_push": True,
					"require_code_owner_review": False,
					"require_last_push_approval": False,
					"required_review_thread_resolution": True,
					"allowed_merge_methods": allowed_merge_methods,
				},
			},
			{
				"type": "required_status_checks",
				"parameters": {
					"strict_required_status_checks_policy": False,
					"required_status_checks": [{"context": c} for c in REQUIRED_CHECKS],
				},
			},
		],
	}


def _tag_protection_payload() -> Dict[str, Any]:
	"""Protects SemVer release tags (v*.*.*) against deletion and force-updates (docs/Versioning.md)."""
	return {
		"name": "Protect release tags",
		"target": "tag",
		"enforcement": "active",
		"bypass_actors": [
			{
				"actor_id": 5,  # Repository Admin
				"actor_type": "RepositoryRole",
				"bypass_mode": "always",
			}
		],
		"conditions": {
			"ref_name": {
				"include": ["refs/tags/v*.*.*"],
				"exclude": [],
			}
		},
		"rules": [
			{"type": "deletion"},
			{"type": "non_fast_forward"},
		],
	}


def _gh_api(
	endpoint: str,
	method: str = "GET",
	payload: Optional[Dict[str, Any]] = None,
	dry_run: bool = False,
	check: bool = True,
) -> subprocess.CompletedProcess:
	if dry_run and method != "GET":
		print(f"[dry-run] gh api -X {method} {endpoint}")
		if payload is not None:
			print(json.dumps(payload, ensure_ascii=False, indent=2))
		return subprocess.CompletedProcess(args=[], returncode=0, stdout="", stderr="")

	cmd = [
		"gh",
		"api",
		"-X",
		method,
		"-H",
		"Accept: application/vnd.github+json",
		"-H",
		"X-GitHub-Api-Version: 2022-11-28",
		endpoint,
	]
	stdin_data: Optional[str] = None
	if payload is not None:
		cmd += ["--input", "-"]
		stdin_data = json.dumps(payload)

	result = subprocess.run(
		cmd,
		input=stdin_data,
		text=True,
		encoding="utf-8",
		errors="replace",
		capture_output=True,
	)
	if check and result.returncode != 0:
		sys.stderr.write(f"ERROR: gh api {method} {endpoint} failed:\n{result.stderr}\n")
		sys.exit(result.returncode)
	return result


def configure_repo(repo: str, dry_run: bool) -> None:
	print(f"→ Налаштовую параметри репозиторію {repo}...")
	_gh_api(f"repos/{repo}", method="PATCH", payload=REPO_SETTINGS, dry_run=dry_run)
	print("✓ Параметри злиття та репозиторію оновлено")


def configure_labels(repo: str, dry_run: bool) -> None:
	print("→ Синхронізую мітки issues...")
	existing_resp = _gh_api(f"repos/{repo}/labels?per_page=100", method="GET")
	existing = {item["name"].lower() for item in json.loads(existing_resp.stdout or "[]")}
	for label in LABELS:
		name = label["name"]
		if name.lower() in existing:
			_gh_api(f"repos/{repo}/labels/{name}", method="PATCH", payload=label, dry_run=dry_run)
		else:
			_gh_api(f"repos/{repo}/labels", method="POST", payload=label, dry_run=dry_run)
	print("✓ Мітки синхронізовано: " + ", ".join(item["name"] for item in LABELS))


def _branch_naming_payload() -> Dict[str, Any]:
	"""Allows only branches defined in docs/GitWorkflow.md (+ dependabot)."""
	return {
		"name": "branch-naming-ruleset",
		"target": "branch",
		"enforcement": "active",
		"bypass_actors": [
			{
				"actor_id": 5,  # Repository Admin
				"actor_type": "RepositoryRole",
				"bypass_mode": "always",
			}
		],
		"conditions": {
			"ref_name": {
				"include": ["~ALL"],
				"exclude": [
					"refs/heads/dev",
					"refs/heads/main",
					"refs/heads/feature/*",
					"refs/heads/fix/*",
					"refs/heads/docs/*",
					"refs/heads/chore/*",
					"refs/heads/dependabot/**",
				],
			}
		},
		"rules": [
			{"type": "creation"},
		],
	}


def configure_rulesets(repo: str, dry_run: bool) -> None:
	print("→ Налаштовую Rulesets для dev, main і назв гілок...")
	existing_resp = _gh_api(f"repos/{repo}/rulesets", method="GET")
	existing_by_name = {item["name"]: item["id"] for item in json.loads(existing_resp.stdout or "[]")}

	desired = [
		_ruleset_payload("Protect dev", "refs/heads/dev", allowed_merge_methods=["squash", "merge"]),
		_ruleset_payload("Protect main", "refs/heads/main", allowed_merge_methods=["merge"]),
		_branch_naming_payload(),
		_tag_protection_payload(),
	]
	for payload in desired:
		name = payload["name"]
		if name in existing_by_name:
			rid = existing_by_name[name]
			_gh_api(f"repos/{repo}/rulesets/{rid}", method="PUT", payload=payload, dry_run=dry_run)
		else:
			_gh_api(f"repos/{repo}/rulesets", method="POST", payload=payload, dry_run=dry_run)
	print("✓ Rulesets активні для dev, main, тегів v*.*.* і branch-naming-ruleset")


def configure_pages(repo: str, dry_run: bool) -> None:
	print("→ Вмикаю GitHub Pages (GitHub Actions)...")
	check_resp = _gh_api(f"repos/{repo}/pages", method="GET", check=False)
	method = "PUT" if check_resp.returncode == 0 else "POST"
	_gh_api(f"repos/{repo}/pages", method=method, payload={"build_type": "workflow"}, dry_run=dry_run)
	print("✓ GitHub Pages налаштовано на джерело GitHub Actions")


def main() -> int:
	for stream in (sys.stdout, sys.stderr):
		try:
			stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
		except (AttributeError, ValueError):
			pass

	parser = argparse.ArgumentParser(description="Configure GitHub settings, labels, rulesets and Pages for AdventEngine.")
	parser.add_argument("--repo", default=DEFAULT_REPO, help=f"owner/repo (default: {DEFAULT_REPO})")
	parser.add_argument("--dry-run", action="store_true", help="Лише показати запити без змін")
	args = parser.parse_args()

	try:
		auth = subprocess.run(
			["gh", "auth", "status"],
			capture_output=True,
			text=True,
			encoding="utf-8",
			errors="replace",
		)
	except FileNotFoundError:
		sys.stderr.write("GitHub CLI (`gh`) не знайдено. Встанови його (див. docs/Tooling.md) і повтори.\n")
		return 1
	if auth.returncode != 0:
		sys.stderr.write("Потрібна авторизація в GitHub CLI: виконай `gh auth login`, а потім повтори скрипт.\n")
		return 1

	configure_repo(args.repo, args.dry_run)
	configure_labels(args.repo, args.dry_run)
	configure_rulesets(args.repo, args.dry_run)
	configure_pages(args.repo, args.dry_run)
	print("\n✓ Усе налаштовано на GitHub!")
	return 0


if __name__ == "__main__":
	sys.exit(main())
