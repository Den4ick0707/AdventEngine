# Engine Rules (`engine/`)

Read [docs/style/Cpp.md](../docs/style/Cpp.md), [docs/Libraries.md](../docs/Libraries.md), and [docs/decisions/0009-error-handling.md](../docs/decisions/0009-error-handling.md) before editing engine code.

- **Scaffold first:** Create modules and classes with `./advent new module <name>` and `./advent new class <module>/<Class>`, then register `.cpp` files explicitly in `engine/CMakeLists.txt` and `tests/CMakeLists.txt` (never `file(GLOB)` for C++).
- **Public API hygiene (`engine/include/advent/`):**
  - Never include `<GLFW/glfw3.h>`, `<volk.h>`, `<vulkan/vulkan.h>`, `<vk_mem_alloc.h>`, `<stb_*.h>`, or relative `vendor/` paths in public headers.
  - Document every public class, struct, enum, method, and free function with English `///` Doxygen tags (`@brief`, `@param`, `@return`, `@ingroup`).
  - Mark fallible functions and getters `[[nodiscard]]`; return `std::expected<T, advent::core::Error>` instead of `throw` (`Error` and `ADVENT_ASSERT` are Phase 1 deliverables).
- **Cross-platform safety:** Must build cleanly with `-DADVENT_WARNINGS_AS_ERRORS=ON` on Linux (GCC 14+, Clang 18+), macOS (Apple Clang / Xcode 16+ + MoltenVK), and Windows (MSVC 17.10+). Never rely on transitive STL headers (e.g., include `<cstdint>`, `<string>`, `<ostream>` explicitly).
- **Verify:** `./advent check` (or `./advent format --check && ./advent check --guards-only && ./advent build -W && ./advent test && ./advent lint --all --warnings-as-errors && ./advent docs --strict`).
