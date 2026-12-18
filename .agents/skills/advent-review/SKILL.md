---
name: advent-review
description: >-
  Pre-PR self-check and code review checklist specific to AdventEngine. Use before
  opening a pull request, when reviewing a teammate's PR, or when auditing a branch
  for AdventEngine compliance.
---

# AdventEngine Code Review & Pre-PR Checklist

Read `docs/GitWorkflow.md`, `docs/style/Cpp.md`, and `.github/pull_request_template.md` as the source of truth.

## Audit Checklist

1. **Architecture & API boundaries (`docs/Architecture.md`, `docs/Libraries.md`):**
   - Zero raw `Vulkan`, `volk`, `VMA`, `GLFW`, `stb_image`, or relative `vendor/` includes/types in `engine/include/advent/`.
   - No `throw` statements in `engine/`; expected errors return `[[nodiscard]] std::expected<T, advent::core::Error>` (Phase 1).
   - `editor/` or sandbox-only code does not leak into `advent_engine`.
2. **Cross-platform C++23 safety (`docs/Building.md`, `docs/decisions/0003-target-platforms.md`):**
   - Explicit STL includes (no Linux/libstdc++ transitive assumptions that break MSVC or Apple Clang).
   - No GCC/Linux-only APIs outside `platform/`; paths use `std::filesystem`; MoltenVK limits respected.
   - Clean under `-DADVENT_WARNINGS_AS_ERRORS=ON` and ASan/UBSan.
3. **Code quality & documentation:**
   - Every public symbol in `engine/include/advent/` has English `///` Doxygen comments with `@ingroup`.
   - New `.cpp` and `*Tests.cpp` files are listed explicitly in `CMakeLists.txt` (no `file(GLOB)` for C++).
   - Unit tests in `tests/` are fast, deterministic, and GPU-free (or labeled `gpu`).
   - `CHANGELOG.md` (`[Unreleased]`, Ukrainian) updated for `feat`, `fix`, `perf`, or breaking API changes.
4. **Git & PR hygiene (`docs/GitWorkflow.md`):**
   - Branch name matches `feature/*`, `fix/*`, `docs/*`, or `chore/*`.
   - PR title and commit subjects follow Conventional Commits in English (`<type>(<scope>): <desc>`, no trailing period, <= 72 chars preferred).
   - **Zero `Co-Authored-By:` trailers** in any commit.
   - No un-LFS'd binary assets > 5 MB outside `vendor/`.
   - Confirm merge strategy: **Squash merge** for normal PRs; **Merge commit** ONLY for `vendor/` subtree PRs and `dev -> main` releases.

## Verification Commands

```bash
./advent check
```

Or individually:

```bash
./advent format --check
./advent check --guards-only
./advent build -W
./advent test
./advent test --sanitize
./advent lint --all --warnings-as-errors
./advent docs --strict
```
