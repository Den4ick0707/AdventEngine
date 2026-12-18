# AdventEngine library: Advent::Engine.

# ---------- Generated files ----------
set(_generated_include ${PROJECT_BINARY_DIR}/generated/include)
configure_file(${PROJECT_SOURCE_DIR}/cmake/templates/Version.hpp.in ${_generated_include}/advent/core/Version.hpp @ONLY)

# Refresh the git commit hash at build time without touching Version.hpp (zero unnecessary rebuilds).
set(_git_commit_cpp ${PROJECT_BINARY_DIR}/generated/src/GitCommit.cpp)
set(_git_commit_args
	-DSOURCE_DIR=${PROJECT_SOURCE_DIR}
	-DTEMPLATE_FILE=${PROJECT_SOURCE_DIR}/cmake/templates/GitCommit.cpp.in
	-DOUTPUT_FILE=${_git_commit_cpp}
	-P
	${PROJECT_SOURCE_DIR}/cmake/UpdateGitCommit.cmake
)
execute_process(COMMAND ${CMAKE_COMMAND} ${_git_commit_args} RESULT_VARIABLE _git_commit_res)
if(NOT
   _git_commit_res
   EQUAL
   0
)
	message(FATAL_ERROR "Failed to generate ${_git_commit_cpp}")
endif()
add_custom_target(
	advent_git_commit
	COMMAND ${CMAKE_COMMAND} ${_git_commit_args}
	BYPRODUCTS ${_git_commit_cpp}
	VERBATIM
)
set_source_files_properties(${_git_commit_cpp} PROPERTIES GENERATED TRUE)

# ---------- Library ----------
add_library(advent_engine STATIC src/core/BuildInfo.cpp ${_git_commit_cpp})
add_library(Advent::Engine ALIAS advent_engine)
add_dependencies(advent_engine advent_git_commit)
advent_target_defaults(advent_engine)

target_include_directories(
	advent_engine PUBLIC $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include> $<BUILD_INTERFACE:${_generated_include}>
	PRIVATE src
)

# Keep rendering/windowing backends PRIVATE so games never leak raw Vulkan/GLFW types.
# TODO(team): move spdlog::spdlog to PRIVATE once advent::core::Log wraps it.
target_link_libraries(
	advent_engine
	PUBLIC glm::glm spdlog::spdlog
	PRIVATE Vulkan::Headers
			volk::volk
			GPUOpen::VulkanMemoryAllocator
			glfw
)

target_compile_definitions(
	advent_engine
	PUBLIC GLM_FORCE_DEPTH_ZERO_TO_ONE # Vulkan depth range [0, 1]
		   GLM_FORCE_RADIANS
	PRIVATE VK_NO_PROTOTYPES # Vulkan functions come only from volk
			GLFW_INCLUDE_NONE # Prevent GLFW from pulling OpenGL headers
			ADVENT_BUILD_CONFIG="$<IF:$<BOOL:$<CONFIG>>,$<CONFIG>,Unknown>"
)
if(WIN32)
	target_compile_definitions(advent_engine PRIVATE WIN32_LEAN_AND_MEAN NOMINMAX)
endif()
