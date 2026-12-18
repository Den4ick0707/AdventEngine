# Runtime sanitizers (GCC/Clang): ADVENT_SANITIZERS="address;undefined". Used by the <os>-asan presets.
include_guard(GLOBAL)

function(advent_enable_sanitizers target)
	if(NOT ADVENT_SANITIZERS)
		return()
	endif()
	if(MSVC OR MINGW)
		get_property(_warned GLOBAL PROPERTY ADVENT_SANITIZER_WARNED)
		if(NOT _warned)
			set_property(GLOBAL PROPERTY ADVENT_SANITIZER_WARNED TRUE)
			message(WARNING "ADVENT_SANITIZERS is ignored with MSVC/MinGW")
		endif()
		return()
	endif()
	list(
		JOIN
		ADVENT_SANITIZERS
		","
		_list
	)
	target_compile_options(${target} PRIVATE -fsanitize=${_list} -fno-omit-frame-pointer -fno-sanitize-recover=all)
	target_link_options(${target} PUBLIC -fsanitize=${_list})
endfunction()
