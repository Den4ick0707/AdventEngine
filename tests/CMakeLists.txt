# Unit tests (docs/style/Tests.md). Run: ./advent test
add_executable(advent_tests Main.cpp core/BuildInfoTests.cpp)
advent_target_defaults(advent_tests)
target_link_libraries(advent_tests PRIVATE Advent::Engine doctest::doctest)
target_compile_definitions(advent_tests PRIVATE ADVENT_TEST_DATA_DIR="${CMAKE_CURRENT_SOURCE_DIR}/data")

add_test(NAME advent_tests COMMAND advent_tests --no-intro)
set_tests_properties(advent_tests PROPERTIES LABELS "unit")
