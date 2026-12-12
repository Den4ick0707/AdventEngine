# Runtime sanitizers (GCC/Clang): ADVENT_SANITIZERS="address;undefined". Used by the <os>-asan presets.
include_guard(GLOBAL)

function(advent_enable_sanitizers target)
	if(NOT ADVENT_SANITIZERS)
		return()
	endif()
	if(MSVC)
		message(WARNING "ADVENT_SANITIZERS is ignored with MSVC")
		return()
	endif()
	list(
		JOIN
		ADVENT_SANITIZERS
		","
		_list
	)
	target_compile_options(${target} PRIVATE -fsanitize=${_list} -fno-omit-frame-pointer -fno-sanitize-recover=all)
	target_link_options(${target} PRIVATE -fsanitize=${_list})
endfunction()
