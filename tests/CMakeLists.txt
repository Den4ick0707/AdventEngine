# Unit tests (docs/style/Tests.md). Run: ./advent test
add_executable(advent_tests Main.cpp core/BuildInfoTests.cpp)
advent_target_defaults(advent_tests)
target_link_libraries(advent_tests PRIVATE Advent::Engine Advent::doctest)
target_compile_definitions(advent_tests PRIVATE ADVENT_TEST_DATA_DIR="${CMAKE_CURRENT_SOURCE_DIR}/data")

add_test(NAME advent_tests_unit COMMAND advent_tests --no-intro --test-suite-exclude=*gpu*)
set_tests_properties(advent_tests_unit PROPERTIES LABELS "unit")

add_test(NAME advent_tests_gpu COMMAND advent_tests --no-intro --test-suite=*gpu*)
set_tests_properties(advent_tests_gpu PROPERTIES LABELS "gpu")
