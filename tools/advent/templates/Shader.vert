#version 460

layout(location = 0) in vec3 inPosition;
layout(location = 1) in vec2 inUv;

layout(location = 0) out vec2 outUv;

layout(push_constant) uniform PushConstants {
	mat4 modelViewProjection;
} pc;

void main() {
	outUv = inUv;
	gl_Position = pc.modelViewProjection * vec4(inPosition, 1.0);
}
