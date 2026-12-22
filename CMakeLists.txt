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
option(ADVENT_BUILD_APPS "Build sample applications in apps/" ${PROJECT_IS_TOP_LEVEL})
option(ADVENT_BUILD_SANDBOX "Build the sandbox application" ${PROJECT_IS_TOP_LEVEL})
option(ADVENT_BUILD_TESTS "Build unit tests" ${PROJECT_IS_TOP_LEVEL})
option(ADVENT_COMPILE_SHADERS "Compile GLSL shaders to SPIR-V" ON)
option(ADVENT_REQUIRE_SHADERS "Fail configure if glslc is missing while shader compilation is enabled" OFF)
option(ADVENT_WARNINGS_AS_ERRORS "Treat compiler warnings in engine code as errors" OFF)
option(ADVENT_USE_CCACHE "Use ccache/sccache if available" ${PROJECT_IS_TOP_LEVEL})
option(ADVENT_USE_FAST_LINKER "Use mold/lld on Linux if available" ${PROJECT_IS_TOP_LEVEL})
set(ADVENT_SANITIZERS "" CACHE STRING "Sanitizers for engine code, e.g. address;undefined (GCC/Clang)")

# ---------- Build infrastructure ----------
include(${PROJECT_SOURCE_DIR}/cmake/CompilerWarnings.cmake)
include(${PROJECT_SOURCE_DIR}/cmake/Sanitizers.cmake)
include(${PROJECT_SOURCE_DIR}/cmake/ProjectDefaults.cmake)
include(${PROJECT_SOURCE_DIR}/cmake/Shaders.cmake)
include(${PROJECT_SOURCE_DIR}/cmake/Dependencies.cmake)
include(${PROJECT_SOURCE_DIR}/cmake/Docs.cmake)

# ---------- Engine and applications ----------
add_subdirectory(engine)

set(_advent_shader_dir ${PROJECT_SOURCE_DIR}/engine_resource/shaders)
file(
	GLOB_RECURSE
	_advent_shader_sources
	CONFIGURE_DEPENDS
	${_advent_shader_dir}/*.vert
	${_advent_shader_dir}/*.frag
	${_advent_shader_dir}/*.comp
	${_advent_shader_dir}/*.geom
	${_advent_shader_dir}/*.tesc
	${_advent_shader_dir}/*.tese
	${_advent_shader_dir}/*.task
	${_advent_shader_dir}/*.mesh
)
get_property(_advent_shader_multi_config GLOBAL PROPERTY GENERATOR_IS_MULTI_CONFIG)
if(_advent_shader_multi_config)
	set(_advent_shader_output_dir ${PROJECT_BINARY_DIR}/shaders/$<CONFIG>)
else()
	set(_advent_shader_output_dir ${PROJECT_BINARY_DIR}/shaders)
endif()
advent_add_shaders(
	advent_shaders
	BASE_DIR
	${_advent_shader_dir}
	OUTPUT_DIR
	${_advent_shader_output_dir}
	SOURCES
	${_advent_shader_sources}
)
add_dependencies(advent_engine advent_shaders)
set_target_properties(advent_engine PROPERTIES ADVENT_SHADER_OUTPUT_DIR "${_advent_shader_output_dir}")

if(ADVENT_BUILD_APPS AND ADVENT_BUILD_SANDBOX)
	add_subdirectory(apps/sandbox)
	if(PROJECT_IS_TOP_LEVEL)
		set_property(DIRECTORY ${PROJECT_SOURCE_DIR} PROPERTY VS_STARTUP_PROJECT advent_sandbox)
	endif()
endif()

if(ADVENT_BUILD_TESTS)
	enable_testing()
	add_subdirectory(tests)
endif()
