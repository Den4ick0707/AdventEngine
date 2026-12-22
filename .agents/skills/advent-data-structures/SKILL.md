---
name: advent-data-structures
description: >-
  Game-engine data structures, memory layouts, allocators, and complexity/cache
  tradeoffs for AdventEngine. Use when designing handles, ECS storage, sparse sets,
  queues, allocators, or optimizing hot loops and memory access patterns.
---

# AdventEngine Data Structures & Memory Layout

Use this guide alongside `docs/design/0001-core-foundation.md` and, for deep profiling or allocator diagnostics, the audited external skills via `advent-external-skills` (`custom-allocators`, `cpu-cache-opt`, `concurrency-debugging`).

## Core Engine Data Structures

1. **Generation-Based `Handle<Tag>` + `HandlePool<Tag, T>`:**
   - Represent engine resources (meshes, textures, pipelines, entities) as typed value handles (`index` + `generation`, e.g., 32 + 32 bits) rather than raw pointers or `std::shared_ptr`.
   - Eliminates dangling pointers across vector reallocations and catches stale-handle reuse in O(1) via generation mismatch.
   - Store dense slots in contiguous memory with an intrusive/index freelist for O(1) allocation and destruction.
2. **Sparse Sets (ECS & Dense Iteration):**
   - Pair a `sparse` array (indexed by entity/id) with tightly packed `dense` arrays (`entities[]` + `components[]`).
   - Gives O(1) lookup, O(1) insertion, O(1) swap-and-pop deletion, and sequential cache-friendly iteration over active elements.
3. **Contiguous Arrays Over Node-Based Containers:**
   - Avoid `std::list`, `std::map`, `std::set`, and `std::unordered_map` in per-frame hot loops (pointer chasing + per-node heap allocations destroy cache locality).
   - Prefer `std::vector` with `reserve()`, sorted flat arrays for small/read-mostly maps, or open-addressed flat hash tables when O(1) lookup at scale is measured as a bottleneck.
4. **Ring Buffers & SPSC Queues:**
   - Use power-of-two capacity ring buffers (`index & (capacity - 1)`) for fixed-window history, deferred event queues, and single-producer/single-consumer audio or command streams.
   - For lock-free SPSC queues, separate producer and consumer indices onto distinct cache lines (`alignas(128)` covers both 64B x86 and 128B Apple Silicon without triggering GCC `-Winterference-size`) and use `std::memory_order_acquire` / `std::memory_order_release`.

## Memory Layout & Cache Locality

- **AoS vs SoA:**
  - Use **AoS** (`struct Vertex { vec3 pos; vec2 uv; }`) when all fields are accessed together per item (e.g., GPU vertex fetch).
  - Use **SoA** (`positions[]`, `velocities[]`, `transforms[]`) when systems iterate over a subset of fields across thousands of entities (transforms, physics, culling, particles).
- **Hot/Cold Splitting:** separate data touched every frame (bounds, transform index, flags) from rarely accessed metadata (debug names, asset paths, serialization info).
- **Struct Padding:** order struct members from largest alignment to smallest to avoid silent padding waste; verify tight layouts with `static_assert(sizeof(T) == ...)`.

## Engine Allocator Patterns

- **Linear / Frame Arena (`LinearAllocator`):** O(1) bump-pointer allocation with power-of-two alignment (`(offset + align - 1) & ~(align - 1)`), reset in O(1) at frame end — ideal for per-frame transient command lists, culling results, and scratch buffers.
- **Fixed-Block Pool (`PoolAllocator`):** O(1) allocate/deallocate via intrusive freelist, zero external fragmentation — ideal for uniform nodes, jobs, or small resource headers.
- **Portable Aligned Allocation in C++23:** use `std::byte` buffers and `::operator new(bytes, std::align_val_t{alignment})` / `::operator delete(ptr, std::align_val_t{alignment})` (avoid `std::aligned_alloc`, which MSVC CRT does not provide). Never mix raw `new`/`delete` without RAII ownership.

## Complexity & Pragmatism Rules

- **Measure before optimizing:** start with the simplest contiguous representation (`std::vector`, `HandlePool`), add `doctest` unit tests covering edge cases (empty, full, wrap-around, stale handle, alignment), and validate under `./advent test --sanitize` (ASan + UBSan).
- **Prefer predictable worst-case latency:** avoid hidden per-frame heap allocations or rehashes inside the render/simulation loop; pre-allocate during init or level load.
