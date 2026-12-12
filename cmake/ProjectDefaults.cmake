# Project-wide defaults and advent_target_defaults(): settings every engine target gets.
include_guard(GLOBAL)

if(PROJECT_SOURCE_DIR STREQUAL PROJECT_BINARY_DIR)
	message(
		FATAL_ERROR "In-source builds are not allowed. Use a preset: ./advent build (or cmake --preset linux-debug)"
	)
endif()

# Single-config generators (Ninja, Makefiles): default to Debug.
get_property(_advent_multi_config GLOBAL PROPERTY GENERATOR_IS_MULTI_CONFIG)
if(NOT _advent_multi_config AND NOT CMAKE_BUILD_TYPE)
	set(CMAKE_BUILD_TYPE Debug CACHE STRING "Build type" FORCE)
endif()

set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
set(CMAKE_COLOR_DIAGNOSTICS ON)
set(CMAKE_CXX_EXTENSIONS OFF)
# No C++20 modules (docs/decisions/0002-cpp23.md): skip dependency scanning, it also confuses clang-tidy.
set(CMAKE_CXX_SCAN_FOR_MODULES OFF)

# All executables and libraries in build/<preset>/bin and lib (multi-config generators add a <Config> subfolder).
set(CMAKE_RUNTIME_OUTPUT_DIRECTORY ${PROJECT_BINARY_DIR}/bin)
set(CMAKE_LIBRARY_OUTPUT_DIRECTORY ${PROJECT_BINARY_DIR}/lib)
set(CMAKE_ARCHIVE_OUTPUT_DIRECTORY ${PROJECT_BINARY_DIR}/lib)

# Applies the project's standard, warnings and sanitizers to one of OUR targets (never to vendor/).
function(advent_target_defaults target)
	target_compile_features(${target} PUBLIC cxx_std_23)
	if(MSVC)
		# UTF-8 sources, correct __cplusplus, standard-conforming preprocessor.
		target_compile_options(${target} PRIVATE /utf-8 /Zc:__cplusplus /Zc:preprocessor)
	endif()
	advent_set_warnings(${target})
	advent_enable_sanitizers(${target})
endfunction()
