# Sandbox: a small application to try the engine out.
add_executable(advent_sandbox src/Main.cpp)
advent_target_defaults(advent_sandbox)
target_link_libraries(advent_sandbox PRIVATE Advent::Engine)
add_dependencies(advent_sandbox advent_shaders)
set_target_properties(
	advent_sandbox PROPERTIES VS_DEBUGGER_WORKING_DIRECTORY "${PROJECT_SOURCE_DIR}" XCODE_SCHEME_WORKING_DIRECTORY
																					"${PROJECT_SOURCE_DIR}"
)
