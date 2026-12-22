# Compiler warnings for engine code. vendor/ is compiled with its own settings.
include_guard(GLOBAL)

function(advent_set_warnings target)
	if(CMAKE_CXX_COMPILER_ID STREQUAL "MSVC")
		set(_warnings
			$<$<COMPILE_LANGUAGE:C,CXX>:/W4>
			$<$<COMPILE_LANGUAGE:C,CXX>:/w14242> # conversion, possible loss of data
			$<$<COMPILE_LANGUAGE:C,CXX>:/w14287> # unsigned/negative constant mismatch
			$<$<COMPILE_LANGUAGE:C,CXX>:/w14296> # expression is always true/false
			$<$<COMPILE_LANGUAGE:C,CXX>:/w14311> # pointer truncation
			$<$<COMPILE_LANGUAGE:C,CXX>:/w14826> # conversion is sign-extended
			$<$<COMPILE_LANGUAGE:C,CXX>:/w14905> # wide string literal cast to LPSTR
			$<$<COMPILE_LANGUAGE:CXX>:/permissive->
			$<$<COMPILE_LANGUAGE:CXX>:/w14254> # operator conversion, possible loss of data
			$<$<COMPILE_LANGUAGE:CXX>:/w14263> # member function does not override any base class virtual function
			$<$<COMPILE_LANGUAGE:CXX>:/w14265> # class has virtual functions, but destructor is not virtual
			$<$<COMPILE_LANGUAGE:CXX>:/w14928> # illegal copy-initialization
		)
		if(ADVENT_WARNINGS_AS_ERRORS)
			list(APPEND _warnings $<$<COMPILE_LANGUAGE:C,CXX>:/WX>)
		endif()
	elseif(MSVC)
		# clang-cl: MSVC driver frontend without cl.exe-specific /w1XXXX numbers.
		set(_warnings
			$<$<COMPILE_LANGUAGE:C,CXX>:/W4>
			$<$<COMPILE_LANGUAGE:C,CXX>:/clang:-Wshadow>
			$<$<COMPILE_LANGUAGE:C,CXX>:/clang:-Wconversion>
			$<$<COMPILE_LANGUAGE:C,CXX>:/clang:-Wsign-conversion>
			$<$<COMPILE_LANGUAGE:C,CXX>:/clang:-Wdouble-promotion>
			$<$<COMPILE_LANGUAGE:C,CXX>:/clang:-Wimplicit-fallthrough>
			$<$<COMPILE_LANGUAGE:CXX>:/clang:-Wnon-virtual-dtor>
			$<$<COMPILE_LANGUAGE:CXX>:/clang:-Wold-style-cast>
			$<$<COMPILE_LANGUAGE:CXX>:/clang:-Woverloaded-virtual>
			$<$<COMPILE_LANGUAGE:CXX>:/clang:-Wextra-semi>
		)
		if(ADVENT_WARNINGS_AS_ERRORS)
			list(APPEND _warnings $<$<COMPILE_LANGUAGE:C,CXX>:/WX>)
		endif()
	else()
		set(_warnings
			$<$<COMPILE_LANGUAGE:C,CXX>:-Wall>
			$<$<COMPILE_LANGUAGE:C,CXX>:-Wextra>
			$<$<COMPILE_LANGUAGE:C,CXX>:-Wpedantic>
			$<$<COMPILE_LANGUAGE:C,CXX>:-Wshadow>
			$<$<COMPILE_LANGUAGE:C,CXX>:-Wcast-align>
			$<$<COMPILE_LANGUAGE:C,CXX>:-Wconversion>
			$<$<COMPILE_LANGUAGE:C,CXX>:-Wsign-conversion>
			$<$<COMPILE_LANGUAGE:C,CXX>:-Wnull-dereference>
			$<$<COMPILE_LANGUAGE:C,CXX>:-Wdouble-promotion>
			$<$<COMPILE_LANGUAGE:C,CXX>:-Wformat=2>
			$<$<COMPILE_LANGUAGE:C,CXX>:-Wimplicit-fallthrough>
			$<$<COMPILE_LANGUAGE:C,CXX>:-Wundef>
			$<$<COMPILE_LANGUAGE:CXX>:-Wnon-virtual-dtor>
			$<$<COMPILE_LANGUAGE:CXX>:-Wold-style-cast>
			$<$<COMPILE_LANGUAGE:CXX>:-Woverloaded-virtual>
			$<$<COMPILE_LANGUAGE:CXX>:-Wextra-semi>
		)
		if(CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
			list(
				APPEND
				_warnings
				$<$<COMPILE_LANGUAGE:C,CXX>:-Wmisleading-indentation>
				$<$<COMPILE_LANGUAGE:C,CXX>:-Wduplicated-cond>
				$<$<COMPILE_LANGUAGE:C,CXX>:-Wduplicated-branches>
				$<$<COMPILE_LANGUAGE:C,CXX>:-Wlogical-op>
			)
		endif()
		if(ADVENT_WARNINGS_AS_ERRORS)
			list(APPEND _warnings $<$<COMPILE_LANGUAGE:C,CXX>:-Werror>)
		endif()
	endif()
	target_compile_options(${target} PRIVATE ${_warnings})
endfunction()
