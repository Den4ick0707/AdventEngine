---
name: advent-engine-code
description: >-
  Workflow for creating or modifying AdventEngine C++23 modules, classes, CMake targets,
  and doctest unit tests. Use when adding engine features, scaffolding new modules/classes,
  or updating engine/tests CMake files.
---

# AdventEngine C++23 & CMake Workflow

Always treat `docs/` as the single source of truth. Before editing, read:
- `docs/style/Cpp.md` (naming, formatting, Doxygen, C++23 rules)
- `docs/style/CMake.md` (target-based CMake, no `file(GLOB)` for C++)
- `docs/style/Tests.md` (doctest structure and rules)
- `docs/decisions/0009-error-handling.md` (`std::expected`, `ADVENT_ASSERT`, no `throw`)
- `docs/Architecture.md` (target boundaries and module list)

## Procedure

1. **Scaffold via CLI (never hand-write boilerplate):**
   - New module: `./advent new module <module>` → then update the module table in `docs/Architecture.md`.
   - New class: `./advent new class <module>/<Class>` (add `--header-only` or `--no-test` only when appropriate).
   - New shader / app / spec / doc / credits: `./advent new shader|app|spec|doc|credits ...` (for `new app`, also add `add_subdirectory(apps/<name>)` to root `CMakeLists.txt`).
2. **Register files explicitly in CMake:**
   - Add `.cpp` files to `engine/CMakeLists.txt` and `*Tests.cpp` to `tests/CMakeLists.txt`.
   - Never use `file(GLOB ...)` for C++ source files.
   - Keep `Vulkan`, `volk`, `VMA`, `GLFW`, `stb_image`, and relative `vendor/` includes strictly `PRIVATE` inside `engine/src/`.
3. **Follow engine C++23 invariants:**
   - Never `throw` in engine code; return `[[nodiscard]] std::expected<T, advent::core::Error>` for expected failures and use `ADVENT_ASSERT` for programmer bugs (`Error` and `ADVENT_ASSERT` are Phase 1 deliverables).
   - Document every public symbol in `engine/include/advent/` using English `///` Doxygen comments (`@brief`, `@param`, `@return`, `@ingroup`).
   - Include standard headers explicitly (`<cstdint>`, `<string>`, `<string_view>`, `<expected>`, etc.) — never rely on libstdc++ transitive includes that break on MSVC or Apple Clang.
4. **Update `CHANGELOG.md`** (`## [Unreleased]`, in Ukrainian) when adding user-visible features or bug fixes.

## Verification

Run the full local gate before finishing:

```bash
./advent check
```

Individual steps:

```bash
./advent format --check
./advent check --guards-only
./advent build -W
./advent test
./advent test --sanitize
./advent lint --all --warnings-as-errors
./advent docs --strict
```
