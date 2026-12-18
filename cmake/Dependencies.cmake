# Third-party libraries from vendor/ (docs/decisions/0001-vendor-sources.md, vendor/README.md).
# Each library is configured with its own options, added EXCLUDE_FROM_ALL (only what we link is built)
# and SYSTEM (its warnings are hidden).
include_guard(GLOBAL)

set(_vendor ${PROJECT_SOURCE_DIR}/vendor)

# Keep vendor option overrides scoped so embedding AdventEngine never pollutes parent cache
# or accidentally builds glfw/spdlog as shared libraries when BUILD_SHARED_LIBS=ON.
block(SCOPE_FOR VARIABLES)
set(BUILD_SHARED_LIBS OFF)

# ---------- Vulkan-Headers: the only source of Vulkan declarations for all libraries ----------
set(VULKAN_HEADERS_ENABLE_TESTS OFF)
set(VULKAN_HEADERS_ENABLE_INSTALL OFF)
set(VULKAN_HEADERS_ENABLE_MODULE OFF)
add_subdirectory(${_vendor}/Vulkan-Headers EXCLUDE_FROM_ALL SYSTEM)

# ---------- volk: loads Vulkan at runtime, no link-time dependency on the Vulkan SDK ----------
# Point volk at our headers explicitly; otherwise it prefers a system Vulkan SDK of another version.
set(VULKAN_HEADERS_INSTALL_DIR ${_vendor}/Vulkan-Headers)
set(VOLK_INSTALL OFF)
add_subdirectory(${_vendor}/volk EXCLUDE_FROM_ALL SYSTEM)

# ---------- VulkanMemoryAllocator (header-only) ----------
set(VMA_ENABLE_INSTALL OFF)
add_subdirectory(${_vendor}/VulkanMemoryAllocator EXCLUDE_FROM_ALL SYSTEM)

# ---------- GLFW: windows and input ----------
set(GLFW_BUILD_EXAMPLES OFF)
set(GLFW_BUILD_TESTS OFF)
set(GLFW_BUILD_DOCS OFF)
set(GLFW_INSTALL OFF)
add_subdirectory(${_vendor}/glfw EXCLUDE_FROM_ALL SYSTEM)

# ---------- GLM: math (header-only) ----------
set(GLM_BUILD_LIBRARY OFF)
set(GLM_BUILD_TESTS OFF)
set(GLM_BUILD_INSTALL OFF)
add_subdirectory(${_vendor}/glm EXCLUDE_FROM_ALL SYSTEM)

# ---------- spdlog: logging (compiled, bundled fmt) ----------
set(SPDLOG_BUILD_EXAMPLE OFF)
set(SPDLOG_INSTALL OFF)
add_subdirectory(${_vendor}/spdlog EXCLUDE_FROM_ALL SYSTEM)
endblock()

# ---------- doctest (single header) ----------
add_library(advent_doctest INTERFACE)
add_library(doctest::doctest ALIAS advent_doctest)
target_include_directories(advent_doctest SYSTEM INTERFACE $<BUILD_INTERFACE:${_vendor}/doctest>)
# Include <ostream> so CHECK/CAPTURE with std::string_view compiles on MSVC STL.
target_compile_definitions(advent_doctest INTERFACE DOCTEST_CONFIG_USE_STD_HEADERS)

# ---------- stb_image (single header; the implementation is compiled in exactly one engine .cpp) ----------
add_library(advent_stb INTERFACE)
add_library(stb::image ALIAS advent_stb)
target_include_directories(advent_stb SYSTEM INTERFACE $<BUILD_INTERFACE:${_vendor}/stb>)
