cmake_minimum_required(VERSION 3.25...4.4)

# The engine version lives only here (docs/Versioning.md).
project(
	AdventEngine
	VERSION 0.1.0
	DESCRIPTION "Vulkan game engine"
	HOMEPAGE_URL "https://github.com/Den4ick0707/AdventEngine"
	LANGUAGES C CXX
)

# ---------- Options ----------
option(ADVENT_BUILD_SANDBOX "Build the sandbox application" ${PROJECT_IS_TOP_LEVEL})
option(ADVENT_BUILD_TESTS "Build unit tests" ${PROJECT_IS_TOP_LEVEL})
option(ADVENT_COMPILE_SHADERS "Compile GLSL shaders to SPIR-V" ON)
option(ADVENT_WARNINGS_AS_ERRORS "Treat compiler warnings in engine code as errors" OFF)
set(ADVENT_SANITIZERS "" CACHE STRING "Sanitizers for engine code, e.g. address;undefined (GCC/Clang)")

# ---------- Build infrastructure ----------
list(APPEND CMAKE_MODULE_PATH ${PROJECT_SOURCE_DIR}/cmake)
include(CompilerWarnings)
include(Sanitizers)
include(ProjectDefaults)
include(Shaders)
include(Dependencies)

# ---------- Engine and applications ----------
add_subdirectory(engine)

file(
	GLOB_RECURSE
	_advent_shader_sources
	CONFIGURE_DEPENDS
	${PROJECT_SOURCE_DIR}/engine_resource/shaders/*.vert
	${PROJECT_SOURCE_DIR}/engine_resource/shaders/*.frag
	${PROJECT_SOURCE_DIR}/engine_resource/shaders/*.comp
)
advent_add_shaders(
	advent_shaders
	OUTPUT_DIR
	${PROJECT_BINARY_DIR}/shaders
	SOURCES
	${_advent_shader_sources}
)

if(ADVENT_BUILD_SANDBOX)
	add_subdirectory(apps/sandbox)
endif()

if(ADVENT_BUILD_TESTS)
	enable_testing()
	add_subdirectory(tests)
endif()
