---
name: advent-vendor
description: >-
  Procedure for adding, updating, or patching third-party C++ libraries in vendor/.
  Use when running git subtree add/pull, wiring libraries in cmake/Dependencies.cmake,
  applying ADVENT PATCH edits, or updating third-party licenses.
---

# AdventEngine Third-Party Library (`vendor/`) Workflow

Read before acting:
- `vendor/README.md` (library registry, versions, `ADVENT PATCH` log, subtree commands)
- `docs/decisions/0001-vendor-sources.md` and `docs/decisions/0011-vendor-full-libraries.md`
- `docs/Libraries.md` and `THIRD_PARTY_LICENSES.md`
- `docs/GitWorkflow.md`

## Procedure

1. **Add or update upstream byte-for-byte:**
   - Full libraries: `git subtree add --squash --prefix=vendor/<lib> <url> <tag>` (or `git subtree pull --squash ...`).
   - Single-header libraries (e.g., `doctest`, `stb`): copy header + upstream `LICENSE` into `vendor/<lib>/`.
   - Never delete upstream docs/tests/examples from subtree repos (ADR 0011) and never change line endings (`vendor/** -text -eol` in `.gitattributes`).
   - Check new/updated subtrees for upstream `.gitattributes` rules that override `vendor/** -text -eol` or nested `AGENTS.md`/`CLAUDE.md`/`.cursorrules` files that conflict with AdventEngine rules.
   - Keep `Vulkan-Headers` and `volk` strictly on the same Vulkan SDK tag.
2. **Wire in `cmake/Dependencies.cmake`:**
   - Use `add_subdirectory(${_vendor}/<lib> EXCLUDE_FROM_ALL SYSTEM)` with library tests/examples/install disabled.
   - Link as `PRIVATE` on `advent_engine` by default; only use `PUBLIC` if its types genuinely belong in `engine/include/advent/`.
3. **If patching a vendored file is unavoidable:**
   - Mark every edit with `// ADVENT PATCH: <reason>`.
   - Record the library, file, and reason in `vendor/README.md`.
   - Commit the patch separately: `vendor(<lib>): ADVENT PATCH <summary>`.
4. **Sync all registries (do not miss any):**
   - `vendor/README.md` (version, source, license, patches)
   - `THIRD_PARTY_LICENSES.md` (license table)
   - `docs/Libraries.md` (usage rules)
   - `.github/workflows/release.yml` (`third_party` list if the library ships in binaries)
   - `CHANGELOG.md` (`## [Unreleased]`)
5. **Commit & PR merge discipline (CRITICAL):**
   - Keep `vendor/` changes in dedicated `vendor(<lib>): ...` commits, separate from engine code.
   - **PRs containing `git subtree` commits MUST be merged with `Create a merge commit` — NEVER Squash**, or `git-subtree-dir`/`git-subtree-split` trailers are lost and future updates break.

## Verification

```bash
./advent check --fresh
```
