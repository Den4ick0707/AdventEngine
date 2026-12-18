# Compiler warnings for engine code. vendor/ is compiled with its own settings.
include_guard(GLOBAL)

function(advent_set_warnings target)
	if(MSVC)
		set(_warnings
			/W4
			/w14242 # conversion, possible loss of data
			/w14287 # unsigned/negative constant mismatch
			/w14296 # expression is always true/false
			/w14311 # pointer truncation
			/w14826 # conversion is sign-extended
			/w14905 # wide string literal cast to LPSTR
			$<$<COMPILE_LANGUAGE:CXX>:/permissive->
			$<$<COMPILE_LANGUAGE:CXX>:/w14254> # operator conversion, possible loss of data
			$<$<COMPILE_LANGUAGE:CXX>:/w14263> # member function does not override any base class virtual function
			$<$<COMPILE_LANGUAGE:CXX>:/w14265> # class has virtual functions, but destructor is not virtual
			$<$<COMPILE_LANGUAGE:CXX>:/w14928> # illegal copy-initialization
		)
		if(ADVENT_WARNINGS_AS_ERRORS)
			list(APPEND _warnings /WX)
		endif()
	else()
		set(_warnings
			-Wall
			-Wextra
			-Wpedantic
			-Wshadow
			-Wcast-align
			-Wconversion
			-Wsign-conversion
			-Wnull-dereference
			-Wdouble-promotion
			-Wformat=2
			-Wimplicit-fallthrough
			-Wundef
			$<$<COMPILE_LANGUAGE:CXX>:-Wnon-virtual-dtor>
			$<$<COMPILE_LANGUAGE:CXX>:-Wold-style-cast>
			$<$<COMPILE_LANGUAGE:CXX>:-Woverloaded-virtual>
			$<$<COMPILE_LANGUAGE:CXX>:-Wextra-semi>
		)
		if(CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
			list(
				APPEND
				_warnings
				-Wmisleading-indentation
				-Wduplicated-cond
				-Wduplicated-branches
				-Wlogical-op
			)
		endif()
		if(ADVENT_WARNINGS_AS_ERRORS)
			list(APPEND _warnings -Werror)
		endif()
	endif()
	target_compile_options(${target} PRIVATE ${_warnings})
endfunction()
