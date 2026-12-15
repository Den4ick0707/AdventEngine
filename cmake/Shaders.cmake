# GLSL -> SPIR-V compilation with glslc (shaderc). docs/style/Shaders.md
include_guard(GLOBAL)

find_program(ADVENT_GLSLC glslc HINTS $ENV{VULKAN_SDK}/bin $ENV{VULKAN_SDK}/Bin DOC "glslc shader compiler")

# advent_add_shaders(<target> BASE_DIR <dir> OUTPUT_DIR <dir> SOURCES <files...>)
# Creates <target> that compiles every source to <OUTPUT_DIR>/<relative-path>.spv. Part of the default build.
function(advent_add_shaders target)
	cmake_parse_arguments(
		PARSE_ARGV
		1
		_arg
		""
		"BASE_DIR;OUTPUT_DIR"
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

	if(NOT _arg_BASE_DIR)
		set(_arg_BASE_DIR ${PROJECT_SOURCE_DIR}/engine_resource/shaders)
	endif()

	set(_outputs)
	foreach(_source IN LISTS _arg_SOURCES)
		file(
			RELATIVE_PATH
			_rel
			${_arg_BASE_DIR}
			${_source}
		)
		set(_output ${_arg_OUTPUT_DIR}/${_rel}.spv)
		get_filename_component(_out_dir ${_output} DIRECTORY)
		add_custom_command(
			OUTPUT ${_output}
			COMMAND ${CMAKE_COMMAND} -E make_directory ${_out_dir}
			COMMAND
				${ADVENT_GLSLC} --target-env=vulkan1.3 $<$<CONFIG:Release>:-O> $<$<NOT:$<CONFIG:Release>>:-g> -I
				${_arg_BASE_DIR} -MD -MF ${_output}.d -o ${_output} ${_source}
			MAIN_DEPENDENCY ${_source}
			DEPFILE ${_output}.d
			COMMENT "GLSL ${_rel}"
			VERBATIM
		)
		list(APPEND _outputs ${_output})
	endforeach()
	add_custom_target(${target} ALL DEPENDS ${_outputs})
endfunction()
