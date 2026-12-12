# GLSL -> SPIR-V compilation with glslc (shaderc). docs/style/Shaders.md
include_guard(GLOBAL)

find_program(ADVENT_GLSLC glslc HINTS $ENV{VULKAN_SDK}/bin $ENV{VULKAN_SDK}/Bin DOC "glslc shader compiler")

# advent_add_shaders(<target> OUTPUT_DIR <dir> SOURCES <files...>)
# Creates <target> that compiles every source to <dir>/<name>.spv. Part of the default build.
function(advent_add_shaders target)
	cmake_parse_arguments(
		PARSE_ARGV
		1
		_arg
		""
		"OUTPUT_DIR"
		"SOURCES"
	)
	if(NOT ADVENT_COMPILE_SHADERS OR NOT _arg_SOURCES)
		add_custom_target(${target})
		return()
	endif()
	if(NOT ADVENT_GLSLC)
		message(WARNING "glslc not found: shaders will not be compiled (./advent doctor)")
		add_custom_target(${target})
		return()
	endif()

	set(_outputs)
	foreach(_source IN LISTS _arg_SOURCES)
		get_filename_component(_name ${_source} NAME)
		set(_output ${_arg_OUTPUT_DIR}/${_name}.spv)
		add_custom_command(
			OUTPUT ${_output}
			COMMAND ${CMAKE_COMMAND} -E make_directory ${_arg_OUTPUT_DIR}
			COMMAND
				${ADVENT_GLSLC} --target-env=vulkan1.3 -I ${PROJECT_SOURCE_DIR}/engine_resource/shaders -MD -MF
				${_output}.d -o ${_output} ${_source}
			MAIN_DEPENDENCY ${_source}
			DEPFILE ${_output}.d
			COMMENT "GLSL ${_name}"
			VERBATIM
		)
		list(APPEND _outputs ${_output})
	endforeach()
	add_custom_target(${target} ALL DEPENDS ${_outputs})
endfunction()
