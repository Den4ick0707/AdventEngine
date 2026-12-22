# HTML API and project documentation target (`docs`) via Doxygen (docs/Documentation.md).
include_guard(GLOBAL)

if(NOT PROJECT_IS_TOP_LEVEL)
	return()
endif()

find_package(Doxygen QUIET OPTIONAL_COMPONENTS dot)

if(Doxygen_FOUND OR DOXYGEN_FOUND)
	set(_doxyfile ${PROJECT_BINARY_DIR}/Doxyfile)
	set(_have_dot "NO")
	if(Doxygen_dot_FOUND OR TARGET Doxygen::dot)
		set(_have_dot "YES")
	endif()
	set(_warn_as_error "NO")
	if(ADVENT_WARNINGS_AS_ERRORS)
		set(_warn_as_error "FAIL_ON_WARNINGS")
	endif()

	# Keep preset builds writing to build/docs (matching ./advent docs),
	# while external out-of-source builds stay strictly inside PROJECT_BINARY_DIR.
	set(_repo_build_root "${PROJECT_SOURCE_DIR}/build")
	cmake_path(
		IS_PREFIX
		_repo_build_root
		"${PROJECT_BINARY_DIR}"
		NORMALIZE
		_in_repo_build
	)
	if(_in_repo_build)
		set(_docs_output_root "${_repo_build_root}")
		set(_doxy_output_dir "build")
	else()
		set(_docs_output_root "${PROJECT_BINARY_DIR}")
		set(_doxy_output_dir "${PROJECT_BINARY_DIR}")
	endif()

	set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${PROJECT_SOURCE_DIR}/docs/Doxyfile")
	file(READ ${PROJECT_SOURCE_DIR}/docs/Doxyfile _doxy_base)
	file(
		WRITE ${_doxyfile}
		"${_doxy_base}\n"
		"# Generated overrides from CMake\n"
		"PROJECT_NUMBER = \"${PROJECT_VERSION}\"\n"
		"OUTPUT_DIRECTORY = \"${_doxy_output_dir}\"\n"
		"USE_MDFILE_AS_MAINPAGE = \"${PROJECT_SOURCE_DIR}/README.md\"\n"
		"INPUT += \"${PROJECT_BINARY_DIR}/generated/include\"\n"
		"STRIP_FROM_PATH += \"${PROJECT_BINARY_DIR}/generated/include\"\n"
		"STRIP_FROM_INC_PATH += \"${PROJECT_BINARY_DIR}/generated/include\"\n"
		"HAVE_DOT = ${_have_dot}\n"
		"WARN_AS_ERROR = ${_warn_as_error}\n"
	)
	add_custom_target(
		docs
		COMMAND ${CMAKE_COMMAND} -E rm -rf "${_docs_output_root}/docs"
		COMMAND ${DOXYGEN_EXECUTABLE} ${_doxyfile}
		WORKING_DIRECTORY ${PROJECT_SOURCE_DIR}
		COMMENT "Generating HTML documentation (Doxygen)"
		VERBATIM
	)
endif()
