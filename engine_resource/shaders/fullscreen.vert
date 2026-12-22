#version 460

#include "common/fullscreen.glsl"

layout(location = 0) out vec2 outUv;

void main() {
	vec2 pos = kFullscreenPositions[gl_VertexIndex];
	outUv = pos * 0.5 + 0.5;
	gl_Position = vec4(pos, 0.0, 1.0);
}
