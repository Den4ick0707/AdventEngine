---
name: advent-review
description: >-
  Pre-PR self-check and code review checklist specific to AdventEngine. Use before
  opening a pull request, when reviewing a teammate's PR, or when auditing a branch
  for AdventEngine compliance.
---

# AdventEngine Code Review & Pre-PR Checklist

Sources of truth: `AGENTS.md`, `docs/GitWorkflow.md`, `docs/style/Cpp.md`, and `.github/pull_request_template.md`.

## Audit Checklist

1. **Architecture & API boundaries (`docs/Architecture.md`, `docs/Libraries.md`):**
   - Zero raw `Vulkan`, `volk`, `vk_video`, `VMA`, `GLFW`, `stb_image`, `doctest`, or non-`"advent/..."` quoted includes in `engine/include/advent/`.
   - No `throw` statements in `engine/`; expected errors return `[[nodiscard]] std::expected` (Phase 1).
   - `editor/` or sandbox-only code does not leak into `advent_engine`.
2. **Cross-platform C++23 & Python 3.9 safety (`docs/Building.md`, `tools/AGENTS.md`):**
   - Explicit STL includes; no Linux-only APIs outside `platform/`; MoltenVK limits respected; clean under `-DADVENT_WARNINGS_AS_ERRORS=ON` and ASan/UBSan.
   - Any changes in `tools/` stay strictly Python 3.9+ stdlib-only and write LF via `proc.write_utf8_lf()`.
3. **Documentation, language & ADR invariants (`AGENTS.md` #1, #6):**
   - Public types/functions/constructors/methods/`enum class` values in `engine/include/advent/` have English `///` Doxygen comments (with top-level `@ingroup`).
   - Human-facing docs (`docs/**/*.md`, `CHANGELOG.md`, `README.md`, `vendor/README.md`) are in **Ukrainian**; code/comments/commits are in **English**.
   - Accepted ADRs in `docs/decisions/` were **not** rewritten (superseded only via new ADR).
   - New `.cpp` and `*Tests.cpp` files are listed explicitly in `CMakeLists.txt`; unit tests are deterministic and GPU-free (GPU tests in `*gpu*` suites).
   - `CHANGELOG.md` (`[Unreleased]`, Ukrainian) updated for `feat`, `fix`, `perf`, or breaking API changes.
4. **Assets, `vendor/` & Git/PR hygiene (`docs/GitWorkflow.md`, `docs/style/Assets.md`, `vendor/README.md`):**
   - Branch name matches `feature/*`, `fix/*`, `docs/*`, or `chore/*`.
   - PR title and commits follow Conventional Commits in English (`!:` in PR title for breaking changes under Squash merge).
   - **Zero `Co-Authored-By:`, `Assisted-by:`, AI footers, or `claude.ai/code` URLs** in any commit **or PR description**.
   - All non-vendor files stay <= 5 MB (heavy assets live outside Git per ADR 0007), zero raw authoring files (`.blend`/`.psd`/`.kra`/`.spp`), `snake_case` asset names, `CREDITS.md` present for third-party assets.
   - `vendor/<lib>/*` edits are in dedicated `vendor(<lib>):` commits with `ADVENT PATCH`, registry sync (`vendor/README.md`, `THIRD_PARTY_LICENSES.md`, `docs/Libraries.md`, `release.yml`), and clean `.gitattributes`/agent-file hygiene.
   - Merge strategy: **Squash merge** for normal PRs into `dev`; **Merge commit** for `vendor/` subtree/patch PRs and `dev -> main` releases.

## Verification

Run the full local gate (see root `AGENTS.md` for narrowed steps):

```bash
./advent check
```
