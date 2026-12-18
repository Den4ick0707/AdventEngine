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
from advent.commands import changelog, check, docs, hook, lint, new  # noqa: E402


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
			"engine_resource/shaders/placeholder",
			"engine_resource/shaders/post/bloom_blur.comp",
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
			"apps/sandbox/assets/текстура.png",
			"tests/data/UPPER.PNG",
		]
		errors = checks.check_asset_names(bad)
		self.assertEqual(len(errors), 6)

	def test_engine_boundaries_blocks_private_headers_and_throw(self) -> None:
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			inc = root / "engine" / "include" / "advent" / "core"
			src = root / "engine" / "src" / "core"
			plat = root / "engine" / "src" / "platform"
			inc.mkdir(parents=True)
			src.mkdir(parents=True)
			plat.mkdir(parents=True)

			(inc / "Good.hpp").write_text(
				"#pragma once\n"
				"// #include <volk.h>\n"
				'/* throw "ignored"; */\n'
				'const char* msg = "do not throw";\n',
				encoding="utf-8",
			)
			(inc / "Bad.hpp").write_text(
				"#pragma once\n"
				"#include <GLFW/glfw3.h>\n"
				"#include <volk.h>\n"
				"#include <vk_mem_alloc.h>\n"
				"#include <vk_mem_alloc.hpp>\n"
				"#include <vma/vk_mem_alloc.h>\n"
				"#include <stb_image_write.h>\n"
				'#include "../vendor/foo/bar.h"\n',
				encoding="utf-8",
			)
			(src / "Bad.cpp").write_text(
				"#include <volk.h>\n"
				"void fail(int x) { if (x > 1'000) { throw 42; } } // don't swallow\n",
				encoding="utf-8",
			)
			(plat / "MacWindow.mm").write_text(
				"void macFail() { throw 1; }\n",
				encoding="utf-8",
			)

			errors = checks.check_engine_boundaries(root)
			self.assertEqual(len(errors), 9)
			self.assertTrue(any("Bad.hpp:2" in e for e in errors))
			self.assertTrue(any("Bad.hpp:3" in e for e in errors))
			self.assertTrue(any("Bad.hpp:4" in e for e in errors))
			self.assertTrue(any("Bad.hpp:5" in e for e in errors))
			self.assertTrue(any("Bad.hpp:6" in e for e in errors))
			self.assertTrue(any("Bad.hpp:7" in e for e in errors))
			self.assertTrue(any("Bad.hpp:8" in e for e in errors))
			self.assertTrue(any("Bad.cpp:2" in e for e in errors))
			self.assertTrue(any("MacWindow.mm:1" in e for e in errors))

			# Scoped paths filter: only check the specified file.
			scoped = checks.check_engine_boundaries(root, paths=["engine/src/platform/MacWindow.mm"])
			self.assertEqual(len(scoped), 1)
			self.assertIn("MacWindow.mm:1", scoped[0])

	def test_markdown_links_and_anchors(self) -> None:
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			docs_dir = root / "docs"
			docs_dir.mkdir()
			(docs_dir / "Guide.md").write_text(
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
				encoding="utf-8",
			)
			(docs_dir / "Bad.md").write_text(
				"# Bad\n"
				"[missing](Nope.md)\n"
				"[bad anchor](Guide.md#does-not-exist)\n"
				"[cross anchor](Guide.md#my_section)\n",
				encoding="utf-8",
			)
			(root / "NOTES.md").write_text(
				"# Notes\n[ok outside doxygen](docs/Guide.md#my_section)\n",
				encoding="utf-8",
			)
			errors = checks.check_markdown_links(root)
			self.assertEqual(len(errors), 3)
			self.assertTrue(any("Bad.md:2" in e and "Nope.md" in e for e in errors))
			self.assertTrue(any("Bad.md:3" in e and "does-not-exist" in e for e in errors))
			self.assertTrue(any("Bad.md:4" in e and "Doxygen" in e for e in errors))

	def test_lfs_pointer_detection_and_zero_byte_allowed(self) -> None:
		with tempfile.TemporaryDirectory() as tmp:
			repo = Path(tmp)
			_git(repo, "init")
			_git(repo, "config", "user.email", "test@example.com")
			_git(repo, "config", "user.name", "Test")
			(repo / ".gitattributes").write_text("engine_resource/**/*.png filter=lfs diff=lfs merge=lfs -text\n")
			tex_dir = repo / "engine_resource" / "textures"
			tex_dir.mkdir(parents=True)

			pointer = (
				"version https://git-lfs.github.com/spec/v1\n"
				"oid sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef\n"
				"size 12345\n"
			)
			(tex_dir / "valid_albedo.png").write_text(pointer, encoding="utf-8")
			(tex_dir / "empty_albedo.png").write_bytes(b"")
			(tex_dir / "bypass_albedo.png").write_bytes(b"\x89PNG" + b"A" * 2048)

			_git(repo, "add", ".gitattributes", "engine_resource/textures/valid_albedo.png")
			_git(
				repo,
				"-c", "filter.lfs.clean=cat",
				"-c", "filter.lfs.smudge=cat",
				"-c", "filter.lfs.process=",
				"-c", "filter.lfs.required=false",
				"add", "engine_resource/textures/empty_albedo.png", "engine_resource/textures/bypass_albedo.png",
			)

			ok_errors = checks.check_lfs_and_size(
				["engine_resource/textures/valid_albedo.png", "engine_resource/textures/empty_albedo.png"],
				cwd=repo,
			)
			bad_errors = checks.check_lfs_and_size(["engine_resource/textures/bypass_albedo.png"], cwd=repo)
			self.assertEqual(ok_errors, [])
			self.assertEqual(len(bad_errors), 1)
			self.assertIn("LFS-вказівник", bad_errors[0])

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


class HookTests(unittest.TestCase):
	def _check_msg(self, message: str) -> int:
		with tempfile.TemporaryDirectory() as tmp:
			msg_file = Path(tmp) / "COMMIT_EDITMSG"
			msg_file.write_text(message, encoding="utf-8")
			return hook.commit_msg(str(msg_file))

	def test_commit_msg_rules(self) -> None:
		self.assertEqual(self._check_msg("feat(renderer): add swapchain recreation\n"), 0)
		self.assertEqual(self._check_msg("vendor(spdlog): ADVENT PATCH fix gitattributes\n"), 0)
		self.assertEqual(self._check_msg('Reapply "feat(core): something"\n'), 0)
		self.assertNotEqual(self._check_msg("fixed stuff\n"), 0)
		self.assertNotEqual(self._check_msg("feat(core): trailing period.\n"), 0)
		self.assertNotEqual(self._check_msg("feat(core): " + "a" * 95 + "\n"), 0)

	def test_co_authored_by_and_ai_footer_blocked_even_on_merge_commits(self) -> None:
		msg = "Merge branch 'feature/x' into dev\n\nCo-Authored-By: Bot <bot@example.com>\n"
		self.assertNotEqual(self._check_msg(msg), 0)
		ai_msg = "feat(core): add log\n\nGenerated with Claude Code\n"
		self.assertNotEqual(self._check_msg(ai_msg), 0)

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

	def test_pre_commit_aborts_on_engine_boundary_violation_without_formatting(self) -> None:
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			src = root / "engine" / "src" / "core"
			src.mkdir(parents=True)
			bad_cpp = src / "Bad.cpp"
			bad_cpp.write_text("void f() { throw 1; }\n", encoding="utf-8")
			with mock.patch.object(proc, "ROOT", root), \
				mock.patch.object(hook, "_staged_files", return_value=["engine/src/core/Bad.cpp"]), \
				mock.patch.object(checks, "check_lfs_and_size", return_value=[]), \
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

	def test_passthrough_only_extracted_for_run(self) -> None:
		captured = {}

		def fake_run(args):
			captured["passthrough"] = args.passthrough
			return 0

		with mock.patch("advent.commands.run.run", side_effect=fake_run):
			self.assertEqual(cli.main(["run", "sandbox", "--", "--info"]), 0)
		self.assertEqual(captured["passthrough"], ["--info"])

		self.assertEqual(cli._find_subcommand(["format", "--", "-weird.cpp"]), "format")
		self.assertEqual(cli._find_subcommand(["--no-color", "run", "--", "--info"]), "run")
		self.assertIsNone(cli._find_subcommand(["--", "run"]))

	def test_formatting_kind_handles_case_and_c_files(self) -> None:
		self.assertEqual(formatting.kind("engine/src/core/Foo.CPP"), "cpp")
		self.assertEqual(formatting.kind("engine/src/platform/Win.mm"), "cpp")
		self.assertEqual(formatting.kind("engine/src/core/helper.c"), "cpp")
		self.assertEqual(formatting.kind("engine/CMakeLists.txt"), "cmake")
		self.assertIsNone(formatting.kind("vendor/volk/volk.c"))
		self.assertIsNone(formatting.kind("tools/advent/templates/Class.cpp"))


class DocsAndChangelogTests(unittest.TestCase):
	def test_project_version_ignores_cmake_minimum_required(self) -> None:
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			(root / "CMakeLists.txt").write_text(
				"cmake_minimum_required(VERSION 3.25.0...4.4.0)\n"
				"project(\n\tAdventEngine\n\tVERSION 1.2.3\n\tLANGUAGES CXX\n)\n",
				encoding="utf-8",
			)
			with mock.patch.object(proc, "ROOT", root):
				self.assertEqual(docs._project_version(), ("1", "2", "3"))

	def test_changelog_parse_group_and_render(self) -> None:
		raw = (
			"feat(core): add error type\x1fDetails\x1e"
			"fix(platform): handle minimized window\x1f\x1e"
			"feat(renderer)!: redesign pipeline builder\x1f\x1e"
			"refactor(core): tidy internals\x1fBREAKING-CHANGE: dropped old API\x1e"
			"chore(ci): update actions\x1f\x1e"
		)
		commits = changelog.parse_commits(raw)
		self.assertEqual(len(commits), 5)

		default_groups = changelog.group_commits(commits, include_all=False)
		self.assertIn("Додано", default_groups)
		self.assertIn("Виправлено", default_groups)
		self.assertIn("Змінено", default_groups)
		self.assertNotIn("Інфраструктура", default_groups)
		self.assertEqual(sum(1 for line in default_groups["Змінено"] if "⚠️" in line), 2)

		rendered = changelog.render_markdown(default_groups)
		self.assertIn("### Додано", rendered)
		self.assertIn("### Змінено", rendered)

		all_groups = changelog.group_commits(commits, include_all=True)
		self.assertIn("Інфраструктура", all_groups)

	def test_latest_tag_uses_prerelease_sort_order(self) -> None:
		seen_cmds = []

		def fake_capture(cmd, cwd=None):
			seen_cmds.append(cmd)
			if cmd[:2] == ["git", "describe"]:
				return None
			if "tag" in cmd:
				return "v0.2.0\nv0.2.0-rc.1\nv0.1.0\n"
			return None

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
			(preset_dir / "CMakeCache.txt").write_text(
				"ADVENT_WARNINGS_AS_ERRORS:BOOL=ON\n",
				encoding="utf-8",
			)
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
		mock_run.assert_called_once_with(["ctest", "--preset", presets.preset_name("debug"), "--label-exclude", "gpu"], check=False)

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


if __name__ == "__main__":
	unittest.main()
