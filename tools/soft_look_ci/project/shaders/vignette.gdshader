shader_type canvas_item;

uniform float strength : hint_range(0.0, 1.0) = 0.48;
uniform float softness : hint_range(0.1, 1.0) = 0.55;
uniform vec4 tint : source_color = vec4(0.03, 0.03, 0.08, 1.0);

void fragment() {
	vec2 uv = UV - vec2(0.5);
	// Slight aspect adjustment for 9:16 portrait so top/bottom frame nicely
	uv.x *= 0.85;
	float d = length(uv);
	float v = smoothstep(0.32, 0.32 + softness, d) * strength;
	COLOR = vec4(tint.rgb, v);
}
