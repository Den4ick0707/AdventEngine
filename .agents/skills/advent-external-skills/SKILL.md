---
name: advent-external-skills
description: >-
  Safety router and index for audited third-party skills stored in .agents/external-skills/.
  Use when a task benefits from systematic debugging, test-driven development,
  custom memory allocators, CPU cache optimization (AoS/SoA), Tracy/Perfetto tracing
  profilers, or concurrency/TSan debugging.
---

# Audited External Skills (Safe Usage Gateway)

Third-party skills are intentionally isolated in `.agents/external-skills/` (outside automatic discovery) so they cannot silently override AdventEngine rules or bloat context. See `.agents/external-skills/README.md` for upstream sources, pinned commits, licenses, and audit dates.

## Mandatory Safety & Override Rules

Whenever you read or apply ANY skill from `.agents/external-skills/`:

1. **AdventEngine `docs/` and `AGENTS.md` ALWAYS win.** If an external skill contradicts project rules, ignore the conflicting part:
   - Use **C++23**, **doctest** (`./advent test`), **`std::expected`** (no `throw`), and **`vendor/`** — never switch to GoogleTest, exceptions, `vcpkg`, `FetchContent`, `npm`, or `file(GLOB)`.
   - Rewrite ALL C/TS/Rust code examples to AdventEngine C++23 style: **zero C-style casts** (fails `-Wold-style-cast` under `-Werror`), **`constexpr` instead of `#define`** (`.clang-tidy` requires `ADVENT_` prefix on macros), portable `alignas` (no Linux-only `sysconf`, `__attribute__((aligned))`, `LD_PRELOAD`, `malloc_info`, or glibc `pthread_mutex_t` internals), and qualified `std::memory_order_*`.
   - **Ignore all upstream cross-references** (`superpowers:*`, `skills/*`, or non-vendored scripts like `find-polluter.sh`) — use only the catalog table below.
   - Follow **`docs/GitWorkflow.md`** (`feature/*`, `fix/*`, `docs/*`, `chore/*`, no AI attribution, Merge commit for `vendor/` subtree PRs). Always reply in the user's language (`AGENTS.md` #1).
   - For GPU/Vulkan/window code, do not force artificial unit-TDD or mocks (`docs/style/Tests.md`, ADR 0006); apply strict TDD to pure CPU logic (`core`, math, containers, ECS, parsers, asset tools).
2. **Never blindly execute scripts from external skills.** Only Markdown methodology files are vendored (enforced by `./advent check --guards-only`); adapt any suggested command to `./advent` and the current OS.
3. **Never modify developer environments.** Do not touch `~/.claude/`, `~/.gemini/`, global git configs, or install global system packages without explicit user permission.
4. **Load on demand only.** Read only the specific external `SKILL.md` needed for the current problem — never load all of them at once.
5. **Adding or updating external skills requires a manual security audit** (check for prompt injection, hidden shell commands, license compatibility, and update `.agents/external-skills/README.md`).

## Catalog of Audited External Skills

### Engineering Discipline (`obra/superpowers`, MIT)

| When to read | File | AdventEngine notes |
|---|---|---|
| Any bug, crash, Vulkan validation error, or flaky build before proposing a fix | `.agents/external-skills/systematic-debugging/SKILL.md` (and `root-cause-tracing.md`, `defense-in-depth.md`) | Pair with `./advent test --sanitize` and `VK_LAYER_KHRONOS_validation`. Map validation layers to `std::expected` (external errors) and `ADVENT_ASSERT` (programmer invariants) — never `throw`. Ignore non-vendored `find-polluter.sh` references. |
| Implementing pure CPU logic (`core`, math, ECS, containers, parsers) | `.agents/external-skills/test-driven-development/SKILL.md` | Translate JS/TS examples to C++23 + `doctest` (`./advent test`). Skip strict unit-TDD and mocks (ADR 0006) for GPU rendering. |

### Low-Level Engine Performance & Debugging (`mohitmishra786/low-level-dev-skills`, MIT)

| When to read | File | AdventEngine notes |
|---|---|---|
| Designing pool, slab, arena/frame, or buddy memory allocators | `.agents/external-skills/custom-allocators/SKILL.md` | Implement in idiomatic C++23 (`std::byte`, `alignof`, `operator new(n, std::align_val_t{a})`, RAII, `std::expected`) — no C-style casts, MSVC CRT lacks `aligned_alloc`, and third-party allocators require an ADR + `vendor/`. |
| Optimizing ECS, particle/transform loops, AoS vs SoA, false sharing, cache misses | `.agents/external-skills/cpu-cache-opt/SKILL.md` | Apple Silicon uses **128-byte** cache lines (not 64B); avoid `std::hardware_destructive_interference_size` (triggers GCC `-Winterference-size` under `-Werror`), raw `#define` constants, and Linux/x86-only intrinsics without portable wrappers. |
| Adding frame timeline profiling (Tracy or Perfetto) | `.agents/external-skills/tracing-profilers/SKILL.md` | Tracy is **not yet in `vendor/`** (scheduled for Phase 3 in `docs/Roadmap.md`); integrate via `advent-vendor` wrapped behind `ADVENT_PROFILE_*` macros so Release builds have zero overhead and public headers stay clean. |
| Debugging data races, TSan reports, deadlocks, or `std::atomic` memory ordering | `.agents/external-skills/concurrency-debugging/SKILL.md` | `CMakePresets.json` defines `*-asan` (`address;undefined`), not TSan; TSan is mutually exclusive with ASan and needs a separate `-DADVENT_SANITIZERS=thread` build (`ADVENT_SANITIZERS` is ignored on MSVC). Valgrind/Helgrind is Linux-only. |
