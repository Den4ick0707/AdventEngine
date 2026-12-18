#version 460

layout(location = 0) in vec2 inUv;

layout(location = 0) out vec4 outColor;

void main() {
	// Placeholder output derived from UV coordinates.
	outColor = vec4(inUv, 0.0, 1.0);
}
