shader_type spatial;
render_mode unshaded, cull_disabled, blend_add, depth_draw_never;

uniform vec4 cone_color : source_color = vec4(1.0, 0.80, 0.42, 1.0);
uniform float intensity : hint_range(0.0, 1.5) = 0.18;

void fragment() {
	// UV.y goes 0 at top to 1 at bottom on CylinderMesh
	float v_fade = smoothstep(0.0, 0.22, UV.y) * (1.0 - smoothstep(0.72, 1.0, UV.y));
	float edge = pow(abs(dot(normalize(NORMAL), normalize(VIEW))), 1.7);
	float a = v_fade * edge * intensity;
	ALBEDO = cone_color.rgb * a;
	ALPHA = a;
}
