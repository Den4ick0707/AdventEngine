# GLSL -> SPIR-V compilation with glslc (shaderc). docs/style/Shaders.md
include_guard(GLOBAL)

set(_advent_glslc_hints "")
if(DEFINED ENV{VULKAN_SDK}
   AND NOT
	   "$ENV{VULKAN_SDK}"
	   STREQUAL
	   ""
)
	set(_advent_glslc_hints "$ENV{VULKAN_SDK}/bin" "$ENV{VULKAN_SDK}/Bin")
endif()
find_program(ADVENT_GLSLC glslc HINTS ${_advent_glslc_hints} DOC "glslc shader compiler")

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
	if(NOT ADVENT_COMPILE_SHADERS)
		add_custom_target(${target})
		if(_arg_OUTPUT_DIR)
			set_target_properties(${target} PROPERTIES ADVENT_SHADER_OUTPUT_DIR "${_arg_OUTPUT_DIR}")
		endif()
		return()
	endif()
	if(NOT ADVENT_GLSLC)
		if(ADVENT_REQUIRE_SHADERS)
			message(FATAL_ERROR "glslc not found (ADVENT_REQUIRE_SHADERS=ON). Check: ./advent doctor")
		elseif(_arg_SOURCES)
			message(WARNING "glslc not found: shaders will not be compiled (./advent doctor)")
		endif()
		add_custom_target(${target})
		if(_arg_OUTPUT_DIR)
			set_target_properties(${target} PROPERTIES ADVENT_SHADER_OUTPUT_DIR "${_arg_OUTPUT_DIR}")
		endif()
		return()
	endif()
	if(NOT _arg_SOURCES)
		add_custom_target(${target})
		if(_arg_OUTPUT_DIR)
			set_target_properties(${target} PROPERTIES ADVENT_SHADER_OUTPUT_DIR "${_arg_OUTPUT_DIR}")
		endif()
		return()
	endif()

	if(NOT _arg_BASE_DIR)
		set(_arg_BASE_DIR ${PROJECT_SOURCE_DIR}/engine_resource/shaders)
	endif()
	if(NOT _arg_OUTPUT_DIR)
		message(FATAL_ERROR "advent_add_shaders(${target}): OUTPUT_DIR is required")
	endif()

	set(_use_depfile OFF)
	if(CMAKE_GENERATOR MATCHES "Ninja|Makefiles")
		set(_use_depfile ON)
	elseif(CMAKE_GENERATOR STREQUAL "Xcode" AND CMAKE_VERSION VERSION_GREATER_EQUAL "3.27")
		set(_use_depfile ON)
	elseif(CMAKE_GENERATOR MATCHES "^Visual Studio" AND CMAKE_VERSION VERSION_GREATER_EQUAL "3.29")
		set(_use_depfile ON)
	endif()

	set(_shader_headers "")
	if(NOT _use_depfile)
		file(
			GLOB_RECURSE
			_shader_headers
			CONFIGURE_DEPENDS
			"${_arg_BASE_DIR}/*.glsl"
		)
	endif()

	# Debug gets -g, RelWithDebInfo gets -g -O, Release gets -O.
	set(_glslc_debug_flag "$<$<CONFIG:Debug,RelWithDebInfo>:-g>")
	set(_glslc_opt_flag "$<$<NOT:$<CONFIG:Debug>>:-O>")

	set(_outputs)
	foreach(_source IN LISTS _arg_SOURCES)
		file(
			RELATIVE_PATH
			_rel
			${_arg_BASE_DIR}
			${_source}
		)
		if(_rel MATCHES "^\\.\\.(/|$)")
			message(FATAL_ERROR "advent_add_shaders(${target}): shader ${_source} is outside BASE_DIR ${_arg_BASE_DIR}")
		endif()
		set(_output ${_arg_OUTPUT_DIR}/${_rel}.spv)
		get_filename_component(_out_dir ${_output} DIRECTORY)
		if(_use_depfile)
			add_custom_command(
				OUTPUT ${_output}
				COMMAND ${CMAKE_COMMAND} -E make_directory ${_out_dir}
				COMMAND
					${ADVENT_GLSLC} --target-env=vulkan1.3 "${_glslc_debug_flag}" "${_glslc_opt_flag}" -I
					${_arg_BASE_DIR} -MD -MF ${_output}.d -o ${_output} ${_source}
				MAIN_DEPENDENCY ${_source}
				DEPFILE ${_output}.d
				COMMENT "GLSL ${_rel}"
				VERBATIM COMMAND_EXPAND_LISTS
			)
		else()
			add_custom_command(
				OUTPUT ${_output}
				COMMAND ${CMAKE_COMMAND} -E make_directory ${_out_dir}
				COMMAND
					${ADVENT_GLSLC} --target-env=vulkan1.3 "${_glslc_debug_flag}" "${_glslc_opt_flag}" -I
					${_arg_BASE_DIR} -o ${_output} ${_source}
				MAIN_DEPENDENCY ${_source}
				DEPENDS ${_shader_headers}
				COMMENT "GLSL ${_rel}"
				VERBATIM COMMAND_EXPAND_LISTS
			)
		endif()
		list(APPEND _outputs ${_output})
	endforeach()
	add_custom_target(${target} ALL DEPENDS ${_outputs})
	set_target_properties(${target} PROPERTIES ADVENT_SHADER_OUTPUT_DIR "${_arg_OUTPUT_DIR}")
endfunction()
