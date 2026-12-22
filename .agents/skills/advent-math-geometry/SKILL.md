---
name: advent-math-geometry
description: >-
  3D math, GLM conventions, coordinate spaces, quaternions, bounding volumes,
  intersection tests, and GPU buffer alignment for AdventEngine. Use when writing
  transforms, cameras, culling, raycasting, physics primitives, or UBO/SSBO layouts.
---

# AdventEngine 3D Math, Geometry & GPU Alignment

Refer to `docs/Libraries.md` (GLM setup), `docs/style/Shaders.md`, and `docs/Roadmap.md` (note: final engine coordinate-system & reverse-Z policy will be formally locked by a Phase 3 ADR before renderer MVP).

## GLM & Engine Conventions

- `Advent::Engine` already defines `GLM_FORCE_DEPTH_ZERO_TO_ONE` (Vulkan NDC depth `[0, 1]`, not OpenGL `[-1, 1]`) and `GLM_FORCE_RADIANS` (`PUBLIC` in `cmake/Dependencies.cmake`). Never pass degrees to GLM trig/rotation functions without `glm::radians(...)`.
- Include granular GLM headers (`<glm/vec3.hpp>`, `<glm/mat4x4.hpp>`, `<glm/gtc/matrix_transform.hpp>`, `<glm/gtc/quaternion.hpp>`) in engine headers instead of `<glm/glm.hpp>` to keep compile times fast.
- GLM matrices are **column-major** (`m[col][row]`), matching GLSL `mat4`. Apply transforms as `clip = proj * view * model * vec4(pos, 1.0f)`.

## Coordinate Spaces, Cameras & Vulkan Depth

- **Standard transform pipeline:** Model (local) → World (`M`) → View (`V`) → Clip (`P`) → NDC (perspective divide) → Screen.
- **Vulkan viewport Y-axis:** Vulkan NDC `+Y` points downward. Handle consistently via either negative-height Vulkan 1.1+ viewport (`height = -h, y = h`) or flipping `proj[1][1] *= -1.0f` (never apply both, and keep front-face winding order synchronized with pipeline rasterizer state).
- **Depth range `[0, 1]` & Reverse-Z:** standard Vulkan maps near → `0`, far → `1`; **reverse-Z** (near → `1`, far → `0`, `VK_COMPARE_OP_GREATER_OR_EQUAL`, float depth buffer) dramatically improves distant depth precision and avoids Z-fighting at large draw distances.
- **Normal matrix:** when a mesh may have non-uniform scale, transform normals with `glm::mat3(glm::transpose(glm::inverse(model)))` (not the raw upper-left 3x3 of `model`) and re-normalize in the fragment shader.

## Rotations & Quaternions

- Store entity orientations as unit quaternions (`glm::quat`), never Euler angles (avoids gimbal lock and inconsistent axis-order bugs). Convert to/from Euler degrees only at UI/editor/serialization boundaries.
- Compose rotations by quaternion multiplication (`qTotal = qParent * qLocal`); periodically call `glm::normalize(q)` after incremental updates to prevent floating-point drift.
- Interpolate orientations with `glm::slerp(a, b, t)` (constant angular velocity) or shortest-path `nlerp` (ensure `glm::dot(a, b) < 0.0f` flips `-b` so interpolation never takes the long way around).

## Spatial Primitives & Intersections

- **AABB (`min`, `max`):** validate invariant `min <= max` (or use `center` + `extents` for transform-friendly bounds). Transform an AABB by an affine matrix using the 3-axis absolute-basis method (Arvo's method) — faster and exact without transforming all 8 corners.
- **Frustum culling:** extract the 6 clip planes directly from `proj * view` (Gribb–Hartmann method), normalize plane equations `(n, d)` with `|n| = 1`, and test AABB/sphere against all 6 planes.
- **Ray-AABB:** slab intersection method using precomputed `invDir = 1.0f / ray.dir` (handle zero/inf cleanly via IEEE-754 min/max semantics or branchless clamping).
- **Ray-Triangle:** Möller–Trumbore algorithm returning `(t, u, v)` barycentrics; reject parallel rays via `std::abs(det) < kEpsilon`.
- **Scaling spatial queries:** use a flat-array **BVH** (SAH or midpoint split, iterative stack traversal) over naive O(N) checks once scene object counts grow.

## Numerical Stability & GPU Layout (`std140` / `std430`)

- **Floating-point safety:** never compare floats with `==` after arithmetic; use tolerance checks (`std::abs(a - b) <= eps * std::max(1.0f, std::max(std::abs(a), std::abs(b)))`). Guard `glm::normalize` against near-zero vectors (`glm::dot(v, v) > kEpsilonSq`) to prevent `NaN` propagation, and `ADVENT_ASSERT` finiteness (`std::isfinite`) at boundaries in Debug.
- **GPU struct alignment traps:**
  - In GLSL `std140` and `std430`, `vec3` has **16-byte alignment** (same as `vec4`), while C++ `glm::vec3` has 4-byte alignment and 12-byte size — **never put raw `glm::vec3` directly in shared UBO/SSBO structs** without explicit padding or packing into `glm::vec4` (`xyz` + scalar in `w`).
  - Always verify shared C++/GLSL structs with `alignas(16)` and compile-time `static_assert(sizeof(GpuFrameData) % 16 == 0)` + `static_assert(offsetof(...) == ...)`.
