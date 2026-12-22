# Project-wide defaults and advent_target_defaults(): settings every engine target gets.
include_guard(GLOBAL)

if(PROJECT_SOURCE_DIR STREQUAL PROJECT_BINARY_DIR)
	message(
		FATAL_ERROR "In-source builds are not allowed. Use a preset: ./advent build (or cmake --preset linux-debug)"
	)
endif()

# Enforce documented minimum C++23 compiler versions even when embedded via add_subdirectory() (docs/Building.md).
if(CMAKE_CXX_COMPILER_ID STREQUAL "GNU" AND CMAKE_CXX_COMPILER_VERSION VERSION_LESS "14.0")
	message(
		FATAL_ERROR "GCC ${CMAKE_CXX_COMPILER_VERSION} is too old; AdventEngine requires GCC 14+ (docs/Building.md)."
	)
elseif(CMAKE_CXX_COMPILER_ID STREQUAL "Clang" AND CMAKE_CXX_COMPILER_VERSION VERSION_LESS "18.0")
	message(
		FATAL_ERROR
			"Clang ${CMAKE_CXX_COMPILER_VERSION} is too old; AdventEngine requires Clang 18+ (docs/Building.md)."
	)
elseif(CMAKE_CXX_COMPILER_ID STREQUAL "AppleClang" AND CMAKE_CXX_COMPILER_VERSION VERSION_LESS "16.0")
	message(
		FATAL_ERROR
			"Apple Clang ${CMAKE_CXX_COMPILER_VERSION} is too old; AdventEngine requires Xcode 16+ (docs/Building.md)."
	)
elseif(CMAKE_CXX_COMPILER_ID STREQUAL "MSVC" AND CMAKE_CXX_COMPILER_VERSION VERSION_LESS "19.40")
	message(
		FATAL_ERROR
			"MSVC ${CMAKE_CXX_COMPILER_VERSION} is too old; AdventEngine requires VS 2022 17.10+ / MSVC 19.40+ (docs/Building.md)."
	)
endif()

if(PROJECT_IS_TOP_LEVEL)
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

	# Optional compiler cache (ccache / sccache) to speed up local rebuilds and CI.
	if(ADVENT_USE_CCACHE
	   AND CMAKE_GENERATOR MATCHES "Ninja|Makefiles"
	   AND NOT CMAKE_C_COMPILER_LAUNCHER
	   AND NOT CMAKE_CXX_COMPILER_LAUNCHER
	)
		find_program(_advent_ccache NAMES ccache sccache)
		mark_as_advanced(_advent_ccache)
		if(_advent_ccache)
			set(CMAKE_C_COMPILER_LAUNCHER ${_advent_ccache})
			set(CMAKE_CXX_COMPILER_LAUNCHER ${_advent_ccache})
			message(STATUS "AdventEngine: compiler cache enabled (${_advent_ccache})")
		endif()
	endif()
endif()

# Optional fast linker on Linux (mold > lld), checked once and applied per executable/shared target.
set(_advent_fast_linker_flag "")
if(ADVENT_USE_FAST_LINKER AND CMAKE_SYSTEM_NAME STREQUAL "Linux" AND NOT MSVC)
	include(CheckLinkerFlag)
	foreach(_candidate mold lld)
		find_program(_advent_linker_${_candidate} NAMES ${_candidate} ld.${_candidate})
		mark_as_advanced(_advent_linker_${_candidate})
		if(_advent_linker_${_candidate})
			check_linker_flag(CXX "-fuse-ld=${_candidate}" _advent_supports_${_candidate})
			if(_advent_supports_${_candidate})
				set(_advent_fast_linker_flag "-fuse-ld=${_candidate}")
				message(STATUS "AdventEngine: fast linker enabled (${_candidate})")
				break()
			endif()
		endif()
	endforeach()
endif()

# Applies the project's standard, warnings and sanitizers to one of OUR targets (never to vendor/).
function(advent_target_defaults target)
	target_compile_features(${target} PUBLIC cxx_std_23)
	set_target_properties(${target} PROPERTIES CXX_EXTENSIONS OFF CXX_SCAN_FOR_MODULES OFF)

	# MSVC-only flags guarded by language and compiler ID so Windows .rc and clang-cl builds stay clean.
	# PUBLIC propagates UTF-8, standard __cplusplus, and conforming preprocessor (__VA_OPT__) to C++ consumers.
	target_compile_options(
		${target}
		PUBLIC $<$<AND:$<COMPILE_LANGUAGE:CXX>,$<CXX_COMPILER_ID:MSVC>>:/utf-8;/Zc:preprocessor;/Zc:__cplusplus>
		PRIVATE $<$<AND:$<COMPILE_LANGUAGE:C>,$<C_COMPILER_ID:MSVC>>:/utf-8>
	)

	advent_set_warnings(${target})
	advent_enable_sanitizers(${target})

	get_target_property(_target_type ${target} TYPE)
	if(_advent_fast_linker_flag)
		if(_target_type STREQUAL "EXECUTABLE" OR _target_type STREQUAL "SHARED_LIBRARY")
			target_link_options(${target} PRIVATE ${_advent_fast_linker_flag})
		endif()
	endif()

	# Allow volkInitialize() to locate Homebrew's vulkan-loader on Apple Silicon without DYLD_* env vars.
	if(APPLE
	   AND PROJECT_IS_TOP_LEVEL
	   AND _target_type STREQUAL "EXECUTABLE"
	   AND EXISTS "/opt/homebrew/lib"
	)
		set_property(TARGET ${target} APPEND PROPERTY BUILD_RPATH "/opt/homebrew/lib")
	endif()
endfunction()
