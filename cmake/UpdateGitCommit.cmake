# Runs at configure time and build time (`cmake -P`) to refresh GitCommit.cpp only when HEAD changes.
# Intentionally records the clean short SHA (without -dirty) to avoid relinking on every uncommitted edit.
execute_process(
	COMMAND git rev-parse --short HEAD
	WORKING_DIRECTORY "${SOURCE_DIR}"
	RESULT_VARIABLE _git_res
	OUTPUT_VARIABLE ADVENT_GIT_COMMIT
	OUTPUT_STRIP_TRAILING_WHITESPACE ERROR_QUIET
)
if(NOT
   _git_res
   EQUAL
   0
   OR NOT ADVENT_GIT_COMMIT
)
	set(ADVENT_GIT_COMMIT unknown)
endif()

configure_file("${TEMPLATE_FILE}" "${OUTPUT_FILE}" @ONLY)
