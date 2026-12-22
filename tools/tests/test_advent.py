"""Unit tests for the ./advent CLI and repository guard checks (Python 3.9+ stdlib)."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TOOLS_DIR = Path(__file__).resolve().parents[1]
if str(TOOLS_DIR) not in sys.path:
	sys.path.insert(0, str(TOOLS_DIR))

import setup_github  # noqa: E402
from advent import checks, cli, formatting, presets, proc, ui  # noqa: E402
from advent.commands import changelog, check, docs, doctor, hook, lint, new  # noqa: E402


def _git(cwd: Path, *args: str) -> None:
	subprocess.run(
		["git", *args],
		cwd=str(cwd),
		check=True,
		stdout=subprocess.DEVNULL,
		stderr=subprocess.DEVNULL,
	)


class ChecksTests(unittest.TestCase):
	def test_forbidden_sources_detected(self) -> None:
		bad = [
			"engine_resource/models/hero.blend",
			"engine_resource/models/hero.blend1",
			"engine_resource/models/hero.blend12",
			"apps/demo/assets/ui.psd",
			"art/concept.kra",
			"textures/metal.spp",
		]
		errors = checks.check_forbidden_sources(bad)
		self.assertEqual(len(errors), 6)

		good = [
			"vendor/foo/sample.blend",
			"engine_resource/models/hero.glb",
			"engine_resource/textures/wall_albedo.png",
		]
		self.assertEqual(checks.check_forbidden_sources(good), [])

	def test_asset_names_enforces_snake_case(self) -> None:
		good = [
			"engine_resource/textures/wall_stone_01_albedo.png",
			"engine_resource/textures/CREDITS.md",
			"engine_resource/shaders/post/bloom_blur.comp",
			"engine_resource/textures/.gitkeep",
			"apps/sandbox/assets/.gitkeep",
			"apps/demo_lights/assets/models/cube_01.glb",
			"tests/data/sample_mesh.glb",
		]
		self.assertEqual(checks.check_asset_names(good), [])

		bad = [
			"engine_resource/textures/Stone.png",
			"engine_resource/textures/my file.png",
			"engine_resource/BadFolder/rock.glb",
			"engine_resource/BadFolder/README.md",
			"engine_resource/textures/placeholder",
			"apps/sandbox/assets/текстура.png",
			"tests/data/UPPER.PNG",
		]
		errors = checks.check_asset_names(bad)
		self.assertEqual(len(errors), 7)

	def test_engine_boundaries_blocks_private_headers_non_advent_includes_and_throw(self) -> None:
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			inc = root / "engine" / "include" / "advent" / "core"
			src = root / "engine" / "src" / "core"
			plat = root / "engine" / "src" / "platform"
			tmpl = root / "cmake" / "templates"
			inc.mkdir(parents=True)
			src.mkdir(parents=True)
			plat.mkdir(parents=True)
			tmpl.mkdir(parents=True)

			proc.write_utf8_lf(
				inc / "Good.hpp",
				'#pragma once\n'
				'#include "advent/core/Version.hpp"\n'
				'// #include <volk.h>\n'
				'/* throw "ignored"; */\n'
				'const char* msg = "do not throw";\n',
			)
			proc.write_utf8_lf(
				inc / "Bad.hpp",
				"#pragma once\n"
				"#include <glfw/glfw3.h>\n"
				"#include <Vulkan/vulkan.h>\n"
				"#include <vk_video/vulkan_video_codec_h264std.h>\n"
				"#include <volk.h>\n"
				"#include <vk_mem_alloc.hpp>\n"
				"#include <stb_image_write.h>\n"
				"#include <doctest/doctest.h>\n"
				"#include <spdlog/spdlog.h>\n"
				"#include <fmt/core.h>\n"
				'#include "../vendor/foo/bar.h"\n'
				'#include "core/GitCommit.hpp"\n',
			)
			proc.write_utf8_lf(
				tmpl / "Leaky.hpp.in",
				'#pragma once\n#include "core/Private.hpp"\n',
			)
			proc.write_utf8_lf(
				src / "Bad.cpp",
				"#include <volk.h>\n"
				"void fail(int x) { if (x > 1'000) { throw 42; } } // don't swallow\n",
			)
			proc.write_utf8_lf(
				plat / "MacWindow.mm",
				"void macFail() { throw 1; }\n",
			)

			errors = checks.check_engine_boundaries(root)
			self.assertEqual(len(errors), 14, errors)
			self.assertTrue(any("Bad.hpp:2" in e for e in errors))
			self.assertTrue(any("Bad.hpp:3" in e for e in errors))
			self.assertTrue(any("Bad.hpp:4" in e for e in errors))
			self.assertTrue(any("Bad.hpp:8" in e for e in errors))
			self.assertTrue(any("Bad.hpp:9" in e for e in errors))
			self.assertTrue(any("Bad.hpp:10" in e for e in errors))
			self.assertTrue(any("Bad.hpp:12" in e and '"advent/..."' in e for e in errors))
			self.assertTrue(any("Leaky.hpp.in:2" in e for e in errors))
			self.assertTrue(any("Bad.cpp:2" in e for e in errors))
			self.assertTrue(any("MacWindow.mm:1" in e for e in errors))

			# Scoped paths filter: only check the specified file.
			scoped = checks.check_engine_boundaries(root, paths=["engine/src/platform/MacWindow.mm"])
			self.assertEqual(len(scoped), 1)
			self.assertIn("MacWindow.mm:1", scoped[0])

	def test_engine_boundaries_staged_reads_git_index_not_working_tree(self) -> None:
		with tempfile.TemporaryDirectory() as tmp:
			repo = Path(tmp)
			_git(repo, "init")
			_git(repo, "config", "user.email", "test@example.com")
			_git(repo, "config", "user.name", "Test")
			src = repo / "engine" / "src" / "core"
			src.mkdir(parents=True)
			cpp = src / "Partial.cpp"

			# Stage a violation, then remove it from working tree (partial staging bypass test).
			proc.write_utf8_lf(cpp, "void f() { throw 1; }\n")
			_git(repo, "add", "engine/src/core/Partial.cpp")
			proc.write_utf8_lf(cpp, "void f() {}\n")

			self.assertEqual(checks.check_engine_boundaries(repo, paths=["engine/src/core/Partial.cpp"], staged=False), [])
			staged_errors = checks.check_engine_boundaries(repo, paths=["engine/src/core/Partial.cpp"], staged=True)
			self.assertEqual(len(staged_errors), 1)
			self.assertIn("Partial.cpp:1", staged_errors[0])

	def test_vendor_commit_isolation(self) -> None:
		self.assertEqual(checks.check_vendor_commit_isolation(["engine/src/core/BuildInfo.cpp", "docs/Cli.md"]), [])
		self.assertEqual(
			checks.check_vendor_commit_isolation(["vendor/README.md", "docs/Libraries.md"]),
			[],
		)
		self.assertEqual(
			checks.check_vendor_commit_isolation([
				"vendor/Vulkan-Headers/.gitattributes",
				"vendor/README.md",
				"THIRD_PARTY_LICENSES.md",
			]),
			[],
		)
		bad = checks.check_vendor_commit_isolation([
			"vendor/Vulkan-Headers/.gitattributes",
			"engine/src/core/BuildInfo.cpp",
		])
		self.assertEqual(len(bad), 1)
		self.assertIn("vendor/<lib>/", bad[0])

	def test_markdown_links_and_anchors_including_vendor_readme(self) -> None:
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			docs_dir = root / "docs"
			vendor_dir = root / "vendor"
			docs_dir.mkdir()
			vendor_dir.mkdir()
			proc.write_utf8_lf(
				docs_dir / "Guide.md",
				"# Заголовок сторінки\n\n"
				"## Перший розділ\n\n"
				"## [0.1.0] — 2026-12-15\n\n"
				"## my_section\n\n"
				"## Item\n\n"
				"## Item\n\n"
				"Good [anchor](#перший-розділ), [emdash](#010--2026-12-15), "
				"[underscore](#my_section), [dup](#item-1), "
				'[self](Guide.md "title").\n'
				"Ignored inside ``code [broken](missing.md)``.\n"
				"````md\n```\n[also ignored](missing2.md)\n```\n````\n",
			)
			proc.write_utf8_lf(
				docs_dir / "Bad.md",
				"# Bad\n"
				"[missing](Nope.md)\n"
				"[bad anchor](Guide.md#does-not-exist)\n"
				"[cross anchor](Guide.md#my_section)\n",
			)
			proc.write_utf8_lf(
				vendor_dir / "README.md",
				"# Vendor\n[broken](../docs/DoesNotExist.md)\n",
			)
			proc.write_utf8_lf(
				root / "NOTES.md",
				"# Notes\n[ok outside doxygen](docs/Guide.md#my_section)\n",
			)
			errors = checks.check_markdown_links(root)
			self.assertEqual(len(errors), 4, errors)
			self.assertTrue(any("Bad.md:2" in e and "Nope.md" in e for e in errors))
			self.assertTrue(any("Bad.md:3" in e and "does-not-exist" in e for e in errors))
			self.assertTrue(any("Bad.md:4" in e and "Doxygen" in e for e in errors))
			self.assertTrue(any("vendor/README.md:2" in e for e in errors))

	def test_file_sizes_blocks_large_files_in_index_and_working_tree(self) -> None:
		with tempfile.TemporaryDirectory() as tmp:
			repo = Path(tmp)
			_git(repo, "init")
			_git(repo, "config", "user.email", "test@example.com")
			_git(repo, "config", "user.name", "Test")
			tex_dir = repo / "engine_resource" / "textures"
			vendor_dir = repo / "vendor" / "demo"
			tex_dir.mkdir(parents=True)
			vendor_dir.mkdir(parents=True)

			(tex_dir / "small.png").write_bytes(b"A" * 1024)
			(tex_dir / "huge_staged.png").write_bytes(b"B" * (checks.MAX_FILE_BYTES + 1))
			(tex_dir / "huge_untracked.png").write_bytes(b"C" * (checks.MAX_FILE_BYTES + 1))
			(vendor_dir / "huge_vendor.bin").write_bytes(b"D" * (checks.MAX_FILE_BYTES + 1))
			_git(repo, "add", "engine_resource/textures/small.png", "engine_resource/textures/huge_staged.png")

			self.assertEqual(
				checks.check_file_sizes(
					["engine_resource/textures/small.png", "vendor/demo/huge_vendor.bin"],
					cwd=repo,
				),
				[],
			)
			staged_errs = checks.check_file_sizes(
				["engine_resource/textures/huge_staged.png"],
				staged=True,
				cwd=repo,
			)
			self.assertEqual(len(staged_errs), 1)
			self.assertIn("5 МБ", staged_errs[0])

			untracked_errs = checks.check_file_sizes(
				["engine_resource/textures/huge_untracked.png"],
				staged=False,
				cwd=repo,
			)
			self.assertEqual(len(untracked_errs), 1)
			self.assertIn("5 МБ", untracked_errs[0])

	def test_run_all_guards_catches_untracked_files(self) -> None:
		with tempfile.TemporaryDirectory() as tmp:
			repo = Path(tmp)
			_git(repo, "init")
			_git(repo, "config", "user.email", "test@example.com")
			_git(repo, "config", "user.name", "Test")
			bad_dir = repo / "engine_resource" / "textures"
			bad_dir.mkdir(parents=True)
			(bad_dir / "BadName.png").write_bytes(b"")
			(bad_dir / "scene.blend10").write_bytes(b"")

			errors = checks.run_all_guards(repo)
			self.assertTrue(any("BadName.png" in e for e in errors))
			self.assertTrue(any("scene.blend10" in e for e in errors))

	def test_governance_catches_vendor_agent_files_external_scripts_and_unindexed_docs(self) -> None:
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			(root / "vendor" / "rogue").mkdir(parents=True)
			proc.write_utf8_lf(root / "vendor" / "rogue" / "CLAUDE.md", "# Rogue\n")

			(root / ".agents" / "external-skills" / "demo").mkdir(parents=True)
			proc.write_utf8_lf(root / ".agents" / "external-skills" / "README.md", "# Empty\n")
			proc.write_utf8_lf(root / ".agents" / "external-skills" / "demo" / "SKILL.md", "# Demo\n")
			proc.write_utf8_lf(root / ".agents" / "external-skills" / "demo" / "run.sh", "echo hi\n")

			(root / "docs" / "decisions").mkdir(parents=True)
			proc.write_utf8_lf(root / "docs" / "decisions" / "README.md", "# ADRs\n")
			proc.write_utf8_lf(root / "docs" / "decisions" / "0001-test.md", "# 0001\n")

			(root / "docs" / "design").mkdir(parents=True)
			proc.write_utf8_lf(root / "docs" / "design" / "README.md", "# Specs\n")
			proc.write_utf8_lf(root / "docs" / "design" / "0001-core.md", "# 0001\n")

			errors = checks.check_governance(root)
			self.assertTrue(any("vendor/rogue/CLAUDE.md" in e for e in errors), errors)
			self.assertTrue(any("run.sh" in e for e in errors), errors)
			self.assertTrue(any("external-skills/demo" in e for e in errors), errors)
			self.assertTrue(any("0001-test.md" in e for e in errors), errors)
			self.assertTrue(any("0001-core.md" in e for e in errors), errors)


class HookTests(unittest.TestCase):
	def _check_msg(self, message: str) -> int:
		with tempfile.TemporaryDirectory() as tmp:
			msg_file = Path(tmp) / "COMMIT_EDITMSG"
			proc.write_utf8_lf(msg_file, message)
			return hook.commit_msg(str(msg_file))

	def test_commit_msg_rules(self) -> None:
		self.assertEqual(self._check_msg("feat(renderer): add swapchain recreation\n"), 0)
		self.assertEqual(self._check_msg("vendor(vulkan-headers): ADVENT PATCH restore license\n"), 0)
		self.assertEqual(self._check_msg('Reapply "feat(core): something"\n'), 0)
		self.assertNotEqual(self._check_msg("fixed stuff\n"), 0)
		self.assertNotEqual(self._check_msg("feat(core): trailing period.\n"), 0)
		self.assertNotEqual(self._check_msg("feat(core): " + "a" * 95 + "\n"), 0)

	def test_co_authored_by_and_all_ai_attribution_forms_blocked(self) -> None:
		cases = [
			"Merge branch 'feature/x' into dev\n\nCo-Authored-By: Bot <bot@example.com>\n",
			"feat(core): add log\n\nGenerated with Claude Code\n",
			"feat(core): add log\n\nGenerated with [Claude Code](https://claude.com/claude-code)\n",
			"feat(core): add log\n\nGenerated by Gemini\n",
			"feat(core): add log\n\nAssisted-by: Antigravity\n",
			"feat(core): add log\n\nSession: https://claude.ai/code/session_123\n",
		]
		for msg in cases:
			self.assertNotEqual(self._check_msg(msg), 0, f"Should block: {msg!r}")

	def test_check_pr_text_validates_title_and_body(self) -> None:
		self.assertEqual(hook.check_pr_text("feat(core): add error type", "## Summary\nClean PR body\n"), 0)
		self.assertNotEqual(hook.check_pr_text("Bad PR title.", "Clean body"), 0)
		self.assertNotEqual(
			hook.check_pr_text("feat(core): add error type", "Generated with [Claude Code](https://claude.com)"),
			0,
		)
		self.assertNotEqual(
			hook.check_pr_text("feat(core): add error type", "See https://claude.ai/code/abc123"),
			0,
		)

	def test_commit_msg_ignores_verbose_diff_after_scissors(self) -> None:
		verbose = (
			"docs(git): document commit rule\n\n"
			"# Please enter the commit message\n"
			"# ------------------------ >8 ------------------------\n"
			"diff --git a/AGENTS.md b/AGENTS.md\n"
			" Co-Authored-By: Bot <bot@example.com>\n"
		)
		self.assertEqual(self._check_msg(verbose), 0)

		empty_verbose = (
			"# Please enter the commit message\n"
			"# ------------------------ >8 ------------------------\n"
			"diff --git a/a.txt b/a.txt\n"
		)
		self.assertEqual(self._check_msg(empty_verbose), 0)

	def test_pre_commit_aborts_on_staged_boundary_violation_without_formatting(self) -> None:
		with tempfile.TemporaryDirectory() as tmp:
			repo = Path(tmp)
			_git(repo, "init")
			_git(repo, "config", "user.email", "test@example.com")
			_git(repo, "config", "user.name", "Test")
			src = repo / "engine" / "src" / "core"
			src.mkdir(parents=True)
			bad_cpp = src / "Bad.cpp"
			proc.write_utf8_lf(bad_cpp, "void f() { throw 1; }\n")
			_git(repo, "add", "engine/src/core/Bad.cpp")
			# Clean working tree while index still has throw -> must still abort!
			proc.write_utf8_lf(bad_cpp, "void f() {}\n")

			with mock.patch.object(proc, "ROOT", repo), \
				mock.patch.object(hook, "_staged_files", return_value=["engine/src/core/Bad.cpp"]), \
				mock.patch.object(hook, "_staged_all_files", return_value=["engine/src/core/Bad.cpp"]), \
				mock.patch.object(checks, "check_file_sizes", return_value=[]), \
				mock.patch.object(formatting, "format_content") as mock_fmt:
				rc = hook.pre_commit()
				self.assertEqual(rc, 1)
				mock_fmt.assert_not_called()


class CliAndFormattingTests(unittest.TestCase):
	def test_build_parser_registers_all_commands(self) -> None:
		parser = cli.build_parser()
		subparsers = next(a for a in parser._actions if isinstance(a, argparse._SubParsersAction))
		expected = {
			"setup", "doctor", "build", "run", "test", "lint", "shaders",
			"format", "docs", "check", "changelog", "new", "ide", "clean", "hook",
		}
		self.assertEqual(set(subparsers.choices.keys()), expected)

		# Verify ./advent new only registers document scaffolding (C++ creation is manual via docs/templates/cpp/).
		new_parser = subparsers.choices["new"]
		new_sub = next(a for a in new_parser._actions if isinstance(a, argparse._SubParsersAction))
		self.assertEqual(set(new_sub.choices.keys()), {"adr", "doc", "spec", "credits"})

		# Verify ./advent build no longer accepts the redundant `docs` positional alias.
		build_args = parser.parse_args(["build", "-c", "release"])
		self.assertFalse(hasattr(build_args, "what"))

		# Verify CI invocation `./advent hook check-commits <range> --strict-subjects` parses cleanly.
		hook_args = parser.parse_args(["hook", "check-commits", "origin/dev..HEAD", "--strict-subjects"])
		self.assertEqual(hook_args.name, "check-commits")
		self.assertEqual(hook_args.args, ["origin/dev..HEAD"])
		self.assertTrue(hook_args.strict_subjects)

	def test_passthrough_only_extracted_for_run(self) -> None:
		captured = {}

		def fake_run(args):
			captured["passthrough"] = args.passthrough
			return 0

		with mock.patch("advent.commands.run.run", side_effect=fake_run):
			self.assertEqual(cli.main(["run", "sandbox", "--", "--info", "--no-color"]), 0)
		self.assertEqual(captured["passthrough"], ["--info", "--no-color"])

		self.assertEqual(cli._find_subcommand(["format", "--", "-weird.cpp"]), "format")
		self.assertEqual(cli._find_subcommand(["--no-color", "run", "--", "--info"]), "run")
		self.assertIsNone(cli._find_subcommand(["--", "run"]))

	def test_formatting_kind_handles_case_and_c_files(self) -> None:
		self.assertEqual(formatting.kind("engine/src/core/Foo.CPP"), "cpp")
		self.assertEqual(formatting.kind("engine/src/platform/Win.mm"), "cpp")
		self.assertEqual(formatting.kind("engine/src/core/helper.c"), "cpp")
		self.assertEqual(formatting.kind("engine/CMakeLists.txt"), "cmake")
		self.assertIsNone(formatting.kind("vendor/volk/volk.c"))
		self.assertEqual(formatting.kind("docs/templates/cpp/PublicClass.hpp"), "cpp")


class DocsAndChangelogTests(unittest.TestCase):
	def test_project_version_ignores_cmake_minimum_required(self) -> None:
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			proc.write_utf8_lf(
				root / "CMakeLists.txt",
				"cmake_minimum_required(VERSION 3.25.0...4.4.0)\n"
				"project(\n\tAdventEngine\n\tVERSION 1.2.3\n\tLANGUAGES CXX\n)\n",
			)
			with mock.patch.object(proc, "ROOT", root):
				self.assertEqual(docs._project_version(), ("1", "2", "3"))

	def test_changelog_parse_group_and_render(self) -> None:
		raw = (
			"feat(core): add error type\x1fDetails\x1e"
			"fix(platform): handle minimized window\x1f\x1e"
			"feat(renderer)!: redesign pipeline builder\x1f\x1e"
			"refactor(core): tidy internals\x1fBREAKING-CHANGE: dropped old API\x1e"
			"refactor(core): internal rename\x1f\x1e"
			"chore(ci): update actions\x1f\x1e"
		)
		commits = changelog.parse_commits(raw)
		self.assertEqual(len(commits), 6)

		default_groups = changelog.group_commits(commits, include_all=False)
		self.assertIn("Додано", default_groups)
		self.assertIn("Виправлено", default_groups)
		self.assertIn("Змінено", default_groups)
		self.assertNotIn("Інфраструктура", default_groups)
		# Non-breaking refactor stays out of default changelog per docs/Versioning.md.
		self.assertEqual(len(default_groups["Змінено"]), 2)
		self.assertEqual(sum(1 for line in default_groups["Змінено"] if "⚠️" in line), 2)

		rendered = changelog.render_markdown(default_groups)
		self.assertIn("### Додано", rendered)
		self.assertIn("### Змінено", rendered)

		all_groups = changelog.group_commits(commits, include_all=True)
		self.assertIn("Інфраструктура", all_groups)
		self.assertEqual(len(all_groups["Інфраструктура"]), 2)

	def test_changelog_insert_protects_curated_unreleased_and_footer_links(self) -> None:
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			cl = root / "CHANGELOG.md"
			proc.write_utf8_lf(
				cl,
				"# Історія змін\n\n"
				"## [Unreleased]\n\n"
				"### Додано\n\n- Курований український запис.\n\n"
				"[Unreleased]: https://example.com/compare/v0.1.0...HEAD\n",
			)
			with mock.patch.object(proc, "ROOT", root):
				with self.assertRaises(ui.AdventError):
					changelog._insert_into_changelog("### Додано\n\n- Draft", force=False)
				changelog._insert_into_changelog("### Додано\n\n- Draft", force=True)
			raw_bytes = cl.read_bytes()
			self.assertNotIn(b"\r\n", raw_bytes)
			text = raw_bytes.decode("utf-8")
			self.assertIn("[Unreleased]: https://example.com/compare/v0.1.0...HEAD", text)
			self.assertIn("- Draft", text)

	def test_latest_tag_prefers_highest_semver_tag_list(self) -> None:
		seen_cmds = []

		def fake_capture(cmd, cwd=None):
			seen_cmds.append(cmd)
			if "tag" in cmd:
				return "v0.2.0\nv0.2.0-rc.1\nv0.1.0\n"
			return "v0.1.0\n"

		with mock.patch.object(proc, "capture_text", side_effect=fake_capture):
			self.assertEqual(changelog._latest_tag(), "v0.2.0")
		self.assertTrue(any("versionsort.suffix=-" in c for c in seen_cmds))


class NewPresetCheckAndLintTests(unittest.TestCase):
	def test_slugify_and_pascal_slug(self) -> None:
		self.assertEqual(new.slugify("Система сутностей на ECS"), "systema-sutnostei-na-ecs")
		self.assertEqual(new.slugify("My Bad Slug!"), "my-bad-slug")
		self.assertEqual(new.slugify("!!!", default="spec"), "spec")
		self.assertEqual(new._pascal_slug("робота з шейдерами"), "RobotaZSheideramy")
		self.assertEqual(new._pascal_slug("ShaderGuide"), "ShaderGuide")
		self.assertEqual(new._pascal_slug("VulkanAPI"), "VulkanAPI")
		self.assertEqual(new._pascal_slug("my-shader-guide"), "MyShaderGuide")

	def test_new_spec_and_adr_write_lf_and_update_correct_table(self) -> None:
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			(root / "docs" / "templates").mkdir(parents=True)
			(root / "docs" / "design").mkdir(parents=True)
			(root / "docs" / "decisions").mkdir(parents=True)
			proc.write_utf8_lf(
				root / "docs" / "templates" / "spec.md",
				"# NNNN. Назва специфікації\n- **Статус:** Чернетка | На рев'ю | Прийнято | Реалізовано | Застаріло\n- **Дата:** РРРР-ММ-ДД\n",
			)
			proc.write_utf8_lf(
				root / "docs" / "design" / "README.md",
				"# Дизайн\n\n"
				"## Специфікації\n\n"
				"| № | Специфікація | Статус |\n|---|---|---|\n"
				"| *(поки порожньо)* | — | — |\n\n"
				"## Огляди модулів\n\n"
				"| Модуль | Огляд | Стан |\n|---|---|---|\n"
				"| *(поки порожньо)* | — | — |\n",
			)
			with mock.patch.object(proc, "ROOT", root), \
				mock.patch.object(new, "DOCS_ROOT", root / "docs"), \
				mock.patch.object(new, "DOCS_TEMPLATES", root / "docs" / "templates"), \
				mock.patch.object(new, "DESIGN_DIR", root / "docs" / "design"):
				rc = new.new_spec(argparse.Namespace(title=["Фундамент", "core"], slug="core-foundation"))
			self.assertEqual(rc, 0)
			spec_file = root / "docs" / "design" / "0001-core-foundation.md"
			self.assertTrue(spec_file.is_file())
			self.assertNotIn(b"\r\n", spec_file.read_bytes())
			readme_bytes = (root / "docs" / "design" / "README.md").read_bytes()
			self.assertNotIn(b"\r\n", readme_bytes)
			readme_text = readme_bytes.decode("utf-8")
			# Row inserted in Специфікації while Огляди модулів placeholder stays untouched.
			spec_pos = readme_text.index("| [0001](0001-core-foundation.md)")
			overview_pos = readme_text.index("## Огляди модулів")
			self.assertLess(spec_pos, overview_pos)
			self.assertIn("*(поки порожньо)*", readme_text[overview_pos:])

	def test_preset_name_selection(self) -> None:
		with mock.patch("advent.host.current_platform", return_value="linux"):
			self.assertEqual(presets.preset_name("debug"), "linux-debug")
			self.assertEqual(presets.preset_name("release", "clang"), "linux-clang-release")
			self.assertEqual(presets.preset_name("debug", "clang", sanitize=True), "linux-clang-asan")

	def test_build_warnings_as_errors_semantics(self) -> None:
		with tempfile.TemporaryDirectory() as tmp:
			build_root = Path(tmp)
			preset_dir = build_root / "linux-debug"
			preset_dir.mkdir()
			proc.write_utf8_lf(preset_dir / "CMakeCache.txt", "ADVENT_WARNINGS_AS_ERRORS:BOOL=ON\n")
			with mock.patch.object(presets, "BUILD_ROOT", build_root), \
				mock.patch.object(proc, "require", return_value="cmake"), \
				mock.patch.object(presets, "configure") as mock_configure, \
				mock.patch.object(proc, "run"):
				# Explicit False resets cached ON -> OFF.
				presets.build("linux-debug", [None], warnings_as_errors=False)
				mock_configure.assert_called_with(
					"linux-debug",
					fresh=False,
					force=True,
					extra_args=("-DADVENT_WARNINGS_AS_ERRORS=OFF",),
					buildable_only=True,
				)
				mock_configure.reset_mock()
				# None preserves cached ON without reconfiguring.
				presets.build("linux-debug", ["advent_tests"])
				mock_configure.assert_called_with(
					"linux-debug",
					fresh=False,
					force=False,
					extra_args=(),
					buildable_only=True,
				)

	def test_check_runs_ctest_without_second_build(self) -> None:
		args = argparse.Namespace(
			guards_only=False,
			quick=True,
			no_build=False,
			no_sanitize=True,
			no_lint=True,
			no_docs=True,
			config="debug",
			compiler=None,
			sanitize=False,
			fresh=False,
		)
		with mock.patch("advent.commands.format.run", return_value=0), \
			mock.patch.object(check, "_run_guards", return_value=0), \
			mock.patch.object(check, "_run_cli_tests", return_value=0), \
			mock.patch.object(presets, "build") as mock_build, \
			mock.patch.object(proc, "run", return_value=0) as mock_run:
			self.assertEqual(check.run(args), 0)
		mock_build.assert_called_once()
		mock_run.assert_called_once_with(
			["ctest", "--preset", presets.preset_name("debug"), "--label-exclude", "gpu"],
			check=False,
		)

	def test_lint_invalid_branch_raises(self) -> None:
		with mock.patch.object(proc, "capture_text", return_value=None):
			with self.assertRaises(ui.AdventError):
				lint._changed_sources(base="nonexistent-branch")


class RepoMetadataDriftTests(unittest.TestCase):
	def test_required_checks_match_workflow_job_names(self) -> None:
		workflows_dir = proc.ROOT / ".github" / "workflows"
		job_names = set()
		for wf in workflows_dir.glob("*.yml"):
			text = wf.read_text(encoding="utf-8")
			for match in re.finditer(r"^\s{4}name:\s*(.+?)\s*$", text, re.MULTILINE):
				job_names.add(match.group(1).strip().strip('"').strip("'"))
		missing = [name for name in setup_github.REQUIRED_CHECKS if name not in job_names]
		self.assertEqual(missing, [], f"REQUIRED_CHECKS not found in workflows: {missing}")

	def test_issue_template_labels_exist_in_setup_github(self) -> None:
		templates_dir = proc.ROOT / ".github" / "ISSUE_TEMPLATE"
		known = {item["name"] for item in setup_github.LABELS}
		for tmpl in templates_dir.glob("*.yml"):
			text = tmpl.read_text(encoding="utf-8")
			match = re.search(r"^labels:\s*\[([^\]]*)\]", text, re.MULTILINE)
			if not match:
				continue
			for raw in match.group(1).split(","):
				label = raw.strip().strip('"').strip("'")
				if label:
					self.assertIn(label, known, f"{tmpl.name} uses unknown label {label!r}")

	def test_release_third_party_licenses_exist_and_match_table(self) -> None:
		release_text = (proc.ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
		paths = re.findall(r'\("[^"]+",\s*"(vendor/[^"]+)"\)', release_text)
		self.assertTrue(paths, "Failed to parse third_party license list from release.yml")
		for rel in paths:
			self.assertTrue((proc.ROOT / rel).is_file(), f"release.yml references missing license file: {rel}")

		# Every shipped (✅) row in THIRD_PARTY_LICENSES.md must be backed by files bundled in release.yml.
		licenses_md = (proc.ROOT / "THIRD_PARTY_LICENSES.md").read_text(encoding="utf-8")
		for line in licenses_md.splitlines():
			if line.startswith("|") and "| ✅ |" in line:
				for rel in re.findall(r"\((vendor/[^)]+)\)", line):
					self.assertIn(rel, paths, f"Shipped license {rel} in THIRD_PARTY_LICENSES.md missing from release.yml")
		self.assertIn("deps\" / \"wayland\"", release_text)

	def test_ci_formatter_pins_match_doctor(self) -> None:
		ci_text = (proc.ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
		cf_match = re.search(r'clang-format==(\d+)\.\*', ci_text)
		cm_match = re.search(r'cmakelang\[YAML\]==(\d+)\.(\d+)\.(\d+)', ci_text)
		self.assertIsNotNone(cf_match)
		self.assertIsNotNone(cm_match)
		self.assertEqual(int(cf_match.group(1)), doctor.CLANG_FORMAT_MAJOR)
		self.assertEqual(tuple(int(g) for g in cm_match.groups()), doctor.CMAKE_FORMAT_VERSION)

	def test_setup_github_enforces_main_merge_only_and_tag_protection(self) -> None:
		main_rs = setup_github._ruleset_payload("Protect main", "refs/heads/main", allowed_merge_methods=["merge"])
		pr_rule = next(r for r in main_rs["rules"] if r["type"] == "pull_request")
		self.assertEqual(pr_rule["parameters"]["allowed_merge_methods"], ["merge"])

		tag_rs = setup_github._tag_protection_payload()
		self.assertEqual(tag_rs["target"], "tag")
		self.assertIn("refs/tags/v*.*.*", tag_rs["conditions"]["ref_name"]["include"])

	def test_repo_governance_passes_on_live_workspace(self) -> None:
		self.assertEqual(checks.check_governance(proc.ROOT), [])


if __name__ == "__main__":
	unittest.main()
