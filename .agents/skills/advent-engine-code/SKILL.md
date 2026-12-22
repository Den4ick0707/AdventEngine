---
name: advent-engine-code
description: >-
  Workflow for creating or modifying AdventEngine C++23 modules, classes, structs,
  enums, CMake targets, and doctest unit tests. Use when adding engine features
  or updating engine/tests CMake files.
---

# AdventEngine C++23 & CMake Workflow

Always treat `docs/` as the single source of truth. Before editing, read:
- `engine/AGENTS.md` and `docs/style/Cpp.md` (naming, formatting, Doxygen, C++23 rules)
- `docs/templates/cpp/README.md` (copy-paste reference templates for manual C++/GLSL/app creation)
- `docs/style/CMake.md` (target-based CMake, no `file(GLOB)` for C++)
- `docs/style/Tests.md` (doctest `unit` vs `gpu` suites)
- `docs/decisions/0009-error-handling.md` (`std::expected`, `ADVENT_ASSERT`, no `throw`)
- `docs/Architecture.md` (target boundaries and module list)

## Procedure

1. **Create files manually from `docs/templates/cpp/`:**
   - New module: create `engine/include/advent/<module>/Module.hpp` from `Module.hpp` and add a row to `docs/Architecture.md`.
   - Public types: use `PublicClass.hpp/.cpp`, `StructAndEnum.hpp`, or `HeaderOnlyTemplate.hpp` under `engine/include/advent/<module>/` + `engine/src/<module>/`.
   - Private backend types (`Vulkan`, `volk`, `VMA`, `GLFW`, `stb_image`): place ONLY in `engine/src/<module>/` following `PrivateClass.hpp/.cpp`.
   - Tests: place under `tests/<module>/<Name>Tests.cpp` following `UnitTest.cpp` (`*gpu*` suite for GPU/Vulkan/window tests).
   - Sample apps: place under `apps/<name>/` following `AppCMakeLists.txt` + `AppMain.cpp` and connect in root `CMakeLists.txt` under `if(ADVENT_BUILD_APPS)`.
2. **Register files explicitly in CMake:**
   - Add `.cpp` files to `engine/CMakeLists.txt` and `*Tests.cpp` to `tests/CMakeLists.txt` (never `file(GLOB)` for C++).
   - Keep `Vulkan`, `volk`, `VMA`, `GLFW`, `stb_image`, `doctest`, and non-`"advent/..."` quoted includes strictly out of `engine/include/advent/`.
3. **Follow engine C++23 invariants:**
   - Never `throw` in engine code; mark fallible functions and getters `[[nodiscard]]`.
   - Document top-level public types/functions with English `///` Doxygen + `@ingroup`, and document every public constructor, method, and `enum class` enumerator (`WARN_IF_UNDOC_ENUM_VAL = YES`).
   - Include standard headers explicitly (`<cstdint>`, `<format>`, `<string>`, `<compare>`, etc.) for GCC, Clang, Apple Clang, and MSVC portability.
4. **Update `CHANGELOG.md`** (`## [Unreleased]`, in Ukrainian) when adding user-visible features or bug fixes.

## Verification

Run the full local gate before finishing (see root `AGENTS.md` for narrowed steps):

```bash
./advent check
```
