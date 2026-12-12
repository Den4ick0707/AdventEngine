# AdventEngine library: Advent::Engine.

# ---------- Generated headers ----------
execute_process(
	COMMAND git rev-parse --short HEAD
	WORKING_DIRECTORY ${PROJECT_SOURCE_DIR}
	OUTPUT_VARIABLE ADVENT_GIT_COMMIT
	OUTPUT_STRIP_TRAILING_WHITESPACE ERROR_QUIET
)
if(NOT ADVENT_GIT_COMMIT)
	set(ADVENT_GIT_COMMIT unknown)
endif()
set(_generated_include ${PROJECT_BINARY_DIR}/generated/include)
configure_file(${PROJECT_SOURCE_DIR}/cmake/templates/Version.hpp.in ${_generated_include}/advent/core/Version.hpp @ONLY)

# ---------- Library ----------
add_library(advent_engine STATIC src/core/BuildInfo.cpp)
add_library(Advent::Engine ALIAS advent_engine)
advent_target_defaults(advent_engine)

target_include_directories(advent_engine PUBLIC include ${_generated_include} PRIVATE src)

target_link_libraries(
	advent_engine
	PUBLIC Vulkan::Headers
		   volk::volk
		   GPUOpen::VulkanMemoryAllocator
		   glm::glm
		   spdlog::spdlog
	PRIVATE glfw
)

target_compile_definitions(
	advent_engine
	PUBLIC VK_NO_PROTOTYPES # Vulkan functions come only from volk
		   GLM_FORCE_DEPTH_ZERO_TO_ONE # Vulkan depth range [0, 1]
		   GLM_FORCE_RADIANS
	PRIVATE ADVENT_BUILD_CONFIG="$<CONFIG>"
)
