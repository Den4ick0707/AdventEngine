"""Unit tests for the ./advent CLI and repository guard checks (Python 3.9+ stdlib)."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TOOLS_DIR = Path(__file__).resolve().parents[1]
if str(TOOLS_DIR) not in sys.path:
	sys.path.insert(0, str(TOOLS_DIR))

from advent import checks, presets, proc  # noqa: E402
from advent.commands import changelog, docs, hook, new  # noqa: E402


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
			"apps/demo/assets/ui.psd",
			"art/concept.kra",
			"textures/metal.spp",
		]
		errors = checks.check_forbidden_sources(bad)
		self.assertEqual(len(errors), 5)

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
		]
		self.assertEqual(checks.check_asset_names(good), [])

		bad = [
			"engine_resource/textures/Stone.png",
			"engine_resource/textures/my file.png",
			"engine_resource/BadFolder/rock.glb",
			"engine_resource/BadFolder/README.md",
			"apps/sandbox/assets/текстура.png",
		]
		errors = checks.check_asset_names(bad)
		self.assertEqual(len(errors), 5)

	def test_engine_boundaries_blocks_private_headers_and_throw(self) -> None:
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			inc = root / "engine" / "include" / "advent" / "core"
			src = root / "engine" / "src" / "core"
			inc.mkdir(parents=True)
			src.mkdir(parents=True)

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
				"#include <stb_image_write.h>\n"
				'#include "../vendor/foo/bar.h"\n',
				encoding="utf-8",
			)
			(src / "Bad.cpp").write_text(
				"#include <volk.h>\n"
				"void fail() { throw 42; }\n",
				encoding="utf-8",
			)

			errors = checks.check_engine_boundaries(root)
			self.assertEqual(len(errors), 7)
			self.assertTrue(any("Bad.hpp:2" in e for e in errors))
			self.assertTrue(any("Bad.hpp:3" in e for e in errors))
			self.assertTrue(any("Bad.hpp:4" in e for e in errors))
			self.assertTrue(any("Bad.hpp:5" in e for e in errors))
			self.assertTrue(any("Bad.hpp:6" in e for e in errors))
			self.assertTrue(any("Bad.hpp:7" in e for e in errors))
			self.assertTrue(any("Bad.cpp:2" in e for e in errors))

	def test_markdown_links_and_anchors(self) -> None:
		with tempfile.TemporaryDirectory() as tmp:
			root = Path(tmp)
			docs_dir = root / "docs"
			docs_dir.mkdir()
			(docs_dir / "Guide.md").write_text(
				"# Заголовок сторінки\n\n"
				"## Перший розділ\n\n"
				"## my_section\n\n"
				"## Item\n\n"
				"## Item\n\n"
				"Good [anchor](#перший-розділ), [underscore](#my_section), [dup](#item-1), "
				'[self](Guide.md "title").\n'
				"Ignored inside `code [broken](missing.md)`.\n"
				"```md\n[also ignored](missing2.md)\n```\n",
				encoding="utf-8",
			)
			(docs_dir / "Bad.md").write_text(
				"# Bad\n"
				"[missing](Nope.md)\n"
				"[bad anchor](Guide.md#does-not-exist)\n",
				encoding="utf-8",
			)
			errors = checks.check_markdown_links(root)
			self.assertEqual(len(errors), 2)
			self.assertTrue(any("Nope.md" in e for e in errors))
			self.assertTrue(any("does-not-exist" in e for e in errors))

	def test_lfs_pointer_detection_catches_raw_binary_bypass(self) -> None:
		with tempfile.TemporaryDirectory() as tmp:
			repo = Path(tmp)
			_git(repo, "init")
			_git(repo, "config", "user.email", "test@example.com")
			_git(repo, "config", "user.name", "Test")
			(repo / ".gitattributes").write_text("engine_resource/**/*.png filter=lfs diff=lfs merge=lfs -text\n")
			tex_dir = repo / "engine_resource" / "textures"
			tex_dir.mkdir(parents=True)

			# Valid LFS pointer stored directly in git index.
			pointer = (
				"version https://git-lfs.github.com/spec/v1\n"
				"oid sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef\n"
				"size 12345\n"
			)
			(tex_dir / "valid_albedo.png").write_text(pointer, encoding="utf-8")
			# Raw binary committed without LFS filter active.
			(tex_dir / "bypass_albedo.png").write_bytes(b"\x89PNG" + b"A" * 2048)

			# Simulate a machine without git-lfs filters active when staging the raw binary.
			_git(repo, "add", ".gitattributes", "engine_resource/textures/valid_albedo.png")
			_git(
				repo,
				"-c", "filter.lfs.clean=cat",
				"-c", "filter.lfs.smudge=cat",
				"-c", "filter.lfs.process=",
				"-c", "filter.lfs.required=false",
				"add", "engine_resource/textures/bypass_albedo.png",
			)

			ok_errors = checks.check_lfs_and_size(["engine_resource/textures/valid_albedo.png"], cwd=repo)
			bad_errors = checks.check_lfs_and_size(["engine_resource/textures/bypass_albedo.png"], cwd=repo)
			self.assertEqual(ok_errors, [])
			self.assertEqual(len(bad_errors), 1)
			self.assertIn("LFS-pointer", bad_errors[0])


class HookTests(unittest.TestCase):
	def _check_msg(self, message: str) -> int:
		with tempfile.TemporaryDirectory() as tmp:
			msg_file = Path(tmp) / "COMMIT_EDITMSG"
			msg_file.write_text(message, encoding="utf-8")
			return hook.commit_msg(str(msg_file))

	def test_commit_msg_rules(self) -> None:
		self.assertEqual(self._check_msg("feat(renderer): add swapchain recreation\n"), 0)
		self.assertEqual(self._check_msg("vendor(spdlog): ADVENT PATCH fix gitattributes\n"), 0)
		self.assertNotEqual(self._check_msg("fixed stuff\n"), 0)
		self.assertNotEqual(self._check_msg("feat(core): trailing period.\n"), 0)

	def test_co_authored_by_blocked_even_on_merge_commits(self) -> None:
		msg = "Merge branch 'feature/x' into dev\n\nCo-Authored-By: Bot <bot@example.com>\n"
		self.assertNotEqual(self._check_msg(msg), 0)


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

	def test_changelog_grouping(self) -> None:
		commits = [
			("feat(core): add error type", ""),
			("fix(platform): handle minimized window", ""),
			("feat(renderer)!: redesign pipeline builder", ""),
			("chore(ci): update actions", ""),
		]
		default_groups = changelog.group_commits(commits, include_all=False)
		self.assertIn("Додано", default_groups)
		self.assertIn("Виправлено", default_groups)
		self.assertIn("Змінено", default_groups)
		self.assertNotIn("Інфраструктура", default_groups)
		self.assertTrue(any("⚠️" in line for line in default_groups["Змінено"]))

		all_groups = changelog.group_commits(commits, include_all=True)
		self.assertIn("Інфраструктура", all_groups)

	def test_latest_tag_falls_back_to_tag_list(self) -> None:
		def fake_capture(cmd, cwd=None):
			if cmd[:2] == ["git", "describe"]:
				return None
			if cmd[:3] == ["git", "tag", "--list"]:
				return "v0.2.0\nv0.1.0\n"
			return None

		with mock.patch.object(proc, "capture_text", side_effect=fake_capture):
			self.assertEqual(changelog._latest_tag(), "v0.2.0")


class NewAndPresetTests(unittest.TestCase):
	def test_slugify_ukrainian_and_custom_slug(self) -> None:
		self.assertEqual(new.slugify("Система сутностей на ECS"), "systema-sutnostei-na-ecs")
		self.assertEqual(new.slugify("My Bad Slug!"), "my-bad-slug")
		self.assertEqual(new._pascal_slug("робота з шейдерами"), "RobotaZSheideramy")

	def test_preset_name_selection(self) -> None:
		with mock.patch("advent.host.current_platform", return_value="linux"):
			self.assertEqual(presets.preset_name("debug"), "linux-debug")
			self.assertEqual(presets.preset_name("release", "clang"), "linux-clang-release")
			self.assertEqual(presets.preset_name("debug", "clang", sanitize=True), "linux-clang-asan")

	def test_build_resets_cached_warnings_as_errors(self) -> None:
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
				presets.build("linux-debug", [None], warnings_as_errors=False)
				mock_configure.assert_called_once_with(
					"linux-debug",
					fresh=False,
					force=True,
					extra_args=("-DADVENT_WARNINGS_AS_ERRORS=OFF",),
				)


if __name__ == "__main__":
	unittest.main()
