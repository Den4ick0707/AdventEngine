# Runs at configure time and build time (`cmake -P`) to refresh GitCommit.cpp only when HEAD changes.
execute_process(
	COMMAND git rev-parse --short HEAD
	WORKING_DIRECTORY ${SOURCE_DIR}
	OUTPUT_VARIABLE ADVENT_GIT_COMMIT
	OUTPUT_STRIP_TRAILING_WHITESPACE ERROR_QUIET
)
if(NOT ADVENT_GIT_COMMIT)
	set(ADVENT_GIT_COMMIT unknown)
endif()

configure_file(${TEMPLATE_FILE} ${OUTPUT_FILE} @ONLY)
