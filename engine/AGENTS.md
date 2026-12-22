# Engine Rules (`engine/`)

Read [docs/style/Cpp.md](../docs/style/Cpp.md), [docs/Libraries.md](../docs/Libraries.md), and [docs/decisions/0009-error-handling.md](../docs/decisions/0009-error-handling.md) before editing engine code.

- **Manual creation from reference templates:** Create modules, public/private classes, structs, `enum class`, shaders, and tests manually following `docs/templates/cpp/`, then register `.cpp` files explicitly in `engine/CMakeLists.txt` and `tests/CMakeLists.txt` (never `file(GLOB)` for C++).
- **Public API hygiene (`engine/include/advent/`):**
  - Never include `<GLFW/glfw3.h>`, `<volk.h>`, `<vulkan/vulkan.h>`, `<vk_video/*>`, `<vk_mem_alloc.h>`, `<stb_*.h>`, `<doctest/*>`, or non-`"advent/..."` quoted includes in public headers.
  - Document top-level public types/functions with English `///` Doxygen tags (`@brief`, `@param`, `@return`, `@ingroup`) and document every public constructor, method, and `enum class` enumerator (`WARN_IF_UNDOC_ENUM_VAL = YES`).
  - Mark fallible functions and getters `[[nodiscard]]`; use `std::expected<T, advent::core::Error>` and `ADVENT_ASSERT` instead of `throw` (see [docs/design/0001-core-foundation.md](../docs/design/0001-core-foundation.md)).
- **Cross-platform safety:** Must build cleanly with `-DADVENT_WARNINGS_AS_ERRORS=ON` on Linux (GCC 14+, Clang 18+), macOS (Apple Clang / Xcode 16+ + MoltenVK), and Windows (MSVC 19.40+ / VS 2022 17.10+). Never rely on transitive STL headers (include `<cstdint>`, `<format>`, `<string>`, `<compare>`, etc. explicitly).
- **Verify:** Run `./advent check` (see root [AGENTS.md](../AGENTS.md) for individual steps).
