---
name: advent-vulkan
description: >-
  AdventEngine Vulkan 1.3+ renderer and GLSL 460 shader guidelines. Use when implementing
  or modifying Vulkan initialization, devices, swapchains, VMA memory allocation,
  pipelines, synchronization, or GLSL shaders in engine_resource/shaders/.
---

# AdventEngine Vulkan 1.3+ & Shaders Workflow

Read the authoritative project docs first:
- `docs/Libraries.md` (Vulkan-Headers, volk, VMA, GLM, GLFW integration rules)
- `docs/decisions/0003-target-platforms.md` (Linux, Windows, macOS + MoltenVK constraints)
- `docs/style/Shaders.md` & `docs/templates/cpp/Shader.{vert,frag,comp}` (GLSL 460 naming, explicit layouts, `std140`/`std430`)
- `docs/Roadmap.md` (Phase 3 renderer milestones — **complete required Phase 3 ADRs before coding**: RHI vs Vulkan-first API, coordinate system/depth range vs reverse-Z, descriptor/bindless strategy)

## Core Engine Rules

1. **Strict API isolation:**
   - All Vulkan/volk/VMA/GLFW/`stb_image`/relative `vendor/` headers live strictly inside `engine/src/` (`PRIVATE`). Never expose `Vk*` or `Vma*` types in `engine/include/advent/`.
2. **Dynamic loading via `volk` only:**
   - Include `<volk.h>`, never `<vulkan/vulkan.h>`. `VK_NO_PROTOTYPES` and `GLFW_INCLUDE_NONE` are defined privately on `advent_engine`.
   - Keep `<volk.h>` above `<GLFW/glfw3.h>` and `<vk_mem_alloc.h>` (enforced by `.clang-format` so `glfwCreateWindowSurface` stays visible).
   - Call sequence: `volkInitialize()` → `vkCreateInstance` → `volkLoadInstance(instance)` → create device → `volkLoadDevice(device)`.
3. **Memory via VMA only:**
   - Allocate buffers and images through `VulkanMemoryAllocator`, never raw `vkAllocateMemory`.
   - Compile `VMA_IMPLEMENTATION` in exactly one `.cpp` with `VMA_STATIC_VULKAN_FUNCTIONS=0` and `VMA_DYNAMIC_VULKAN_FUNCTIONS=1` (prefer CMake `set_source_files_properties(... PROPERTIES COMPILE_DEFINITIONS ...)` or `// NOLINT(readability-identifier-naming)` because `.clang-tidy` enforces `ADVENT_` macro prefixes in `engine/`), passing `vkGetInstanceProcAddr` / `vkGetDeviceProcAddr`.
4. **Modern Vulkan 1.3+ defaults:**
   - Prefer **Dynamic Rendering** (`vkCmdBeginRendering`) over legacy `VkRenderPass`/`VkFramebuffer`.
   - Prefer **Synchronization2** (`VkImageMemoryBarrier2`, `vkCmdPipelineBarrier2`).
   - Enable `VK_LAYER_KHRONOS_validation` (including synchronization validation) in Debug builds.
   - Wrap all GPU handles in non-copyable RAII types; return `std::expected` on creation/resize failures (never `throw`).
5. **macOS / MoltenVK portability (mandatory):**
   - Enable `VK_KHR_portability_enumeration` and `VK_INSTANCE_CREATE_ENUMERATE_PORTABILITY_BIT_KHR` on macOS (and `VK_KHR_portability_subset` on the logical device when advertised).
   - Never require features unsupported by MoltenVK (e.g., mandatory geometry shaders).
6. **Shaders (`engine_resource/shaders/`):**
   - Start with `#version 460`; specify every `layout(set = N, binding = M)` and `location` explicitly.
   - Share binding constants and `std140`/`std430` struct layouts deliberately between C++ and GLSL (`static_assert(sizeof(...))` and `alignas(...)`).
   - Note GLM already defines `GLM_FORCE_DEPTH_ZERO_TO_ONE` and `GLM_FORCE_RADIANS` on `Advent::Engine`.

## Verification

```bash
./advent shaders
./advent check
```

When debugging GPU issues, verify `VK_LAYER_KHRONOS_validation` via `./advent doctor`, run `./advent test --gpu`, and check for zero validation warnings in console output.
