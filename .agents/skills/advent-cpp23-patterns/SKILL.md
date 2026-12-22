---
name: advent-cpp23-patterns
description: >-
  Idiomatic C++23 engineering patterns and cross-compiler safety rules for AdventEngine.
  Use when designing public APIs, implementing core/platform/ECS logic, writing templates
  or concepts, handling errors with std::expected, or auditing lifetime and UB safety.
---

# AdventEngine C++23 Patterns & Portability

Always defer to `docs/style/Cpp.md`, `docs/decisions/0002-cpp23.md`, `docs/decisions/0009-error-handling.md`, and `docs/design/0001-core-foundation.md`.

## Error Handling & Control Flow

- **Never `throw` in `engine/`.** Return `[[nodiscard]] std::expected<T, advent::core::Error>` (or `advent::core::Result<T>` once Phase 1 lands) for expected failures, and use `ADVENT_ASSERT` for programmer invariant bugs.
- **Chain fallible steps cleanly** with C++23 monadic operations (`.and_then(...)`, `.transform(...)`, `.or_else(...)`) or early-return checks (`if (!res) { return std::unexpected(std::move(res.error())); }`).
- **Convert external/STL exceptions at boundaries:** wrap calls that may throw (e.g., `std::format`, `std::filesystem`, third-party parsers) inside `.cpp` boundaries and map failures to `advent::core::Error` (or catch in `main()`).
- **Use `ADVENT_UNREACHABLE()`** (wrapping `std::unreachable()` in Release and assert in Debug) for provably exhaustive switches.

## Ownership, Lifetimes & Value Semantics

- **Prefer Rule of Zero:** compose RAII members (`std::unique_ptr`, `std::vector`, handles) so special members stay defaulted.
- **Move-only resource wrappers (Rule of Five):** delete copy operations; implement move ctor/assignment with `noexcept` and `std::exchange(other.m_handle, kInvalid)` so moved-from objects stay safely destructible; handle self-move safely.
- **Non-owning parameters:**
  - `std::span<const T>` / `std::span<T>` for contiguous arrays (never raw pointer + length).
  - `std::string_view` for read-only strings (never store a `std::string_view` pointing to a temporary `std::string`; note `std::string_view` is NOT guaranteed null-terminated — pass `const std::string&` or `const char*` when calling C APIs like GLFW/Vulkan).
  - `const T&` for non-null read-only objects; `T*` only when nullability is meaningful.
- **Mark getters, factories, and `std::expected` returns `[[nodiscard]]`.**
- **Prefer `constexpr` / `consteval`** for compile-time constants, lookup tables, bitmasks, and type traits; never `#define` constants.

## Modern C++23 & Warning-Clean Idioms

- **Use `concepts` / `requires`** instead of SFINAE (`std::enable_if`) to constrain templates with clear diagnostics.
- **Use designated initializers** for config/descriptor structs (`.width = 1280`, `.height = 720`) — `.clang-tidy` enforces `modernize-use-designated-initializers` where applicable.
- **Use `std::to_underlying(enumVal)`** instead of raw `static_cast` to underlying enum types; **never use C-style casts** (fails `-Wold-style-cast` under `-Werror`).
- **Use `std::bit_cast<To>(from)`** for type punning (never `reinterpret_cast` or union punning that violates strict aliasing).
- **Explicit narrow/sign conversions:** avoid implicit narrowing and signed/unsigned mismatches (`-Wconversion` / `-Wsign-conversion` / MSVC `/W4`). Use fixed-width integers (`std::uint32_t`, `std::size_t`) for binary layouts, indices, and handles.

## Cross-Compiler C++23 Portability Checklist

Target compilers: **GCC 14+**, **Clang 18+**, **Apple Clang 16+**, **MSVC 19.40+**.

- **Headers:** include every standard header you use directly (`<cstdint>`, `<expected>`, `<format>`, `<source_location>`, `<span >`, `<string>`, `<string_view>`, `<utility>`, `<compare>`) — never rely on transitive includes from libstdc++/libc++/MSVC STL.
- **`<format>` vs `<print>`:** `<format>` is supported across all 4 target compilers; avoid `<print>` until Apple Clang CI confirms full availability.
- **No compiler extensions:** `CMAKE_CXX_EXTENSIONS OFF` is enforced (avoid GNU statement expressions `({...})`, zero-length arrays, or `#pragma pack` without portable `alignas`).
- **Avoid `std::hardware_destructive_interference_size`:** GCC emits `-Winterference-size` under `-Werror`; use an explicit `constexpr std::size_t` constant instead.
- **Verify UB & lifetimes** with `./advent test --sanitize` (ASan + UBSan) and `./advent lint --all --warnings-as-errors`.
