shader_type spatial;
render_mode cull_back, depth_draw_opaque;

uniform vec4 albedo_color : source_color = vec4(1.0, 1.0, 1.0, 1.0);
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform bool use_tex = false;
uniform vec2 uv_scale = vec2(1.0, 1.0);

// 3-band stylized toon shading colors
uniform vec4 shadow_tint : source_color = vec4(0.16, 0.15, 0.30, 1.0);
uniform vec4 mid_tint : source_color = vec4(0.62, 0.56, 0.68, 1.0);
uniform float shadow_cut : hint_range(-0.5, 0.5) = -0.04;
uniform float hi_cut : hint_range(0.0, 0.9) = 0.32;

// Crisp specular highlight pill
uniform float spec_strength : hint_range(0.0, 2.5) = 0.40;
uniform float spec_size : hint_range(0.5, 0.998) = 0.94;

// Strong Fresnel rim light so every silhouette pops cleanly
uniform vec4 rim_color : source_color = vec4(1.0, 0.86, 0.62, 1.0);
uniform float rim_strength : hint_range(0.0, 2.5) = 0.75;
uniform float rim_power : hint_range(1.0, 8.0) = 3.0;
uniform float ambient_rim : hint_range(0.0, 1.0) = 0.14;

// Optional self-illumination (for glowing bars, LEDs, visor accents)
uniform vec4 emission_color : source_color = vec4(0.0, 0.0, 0.0, 1.0);
uniform float emission_energy = 0.0;

void fragment() {
	vec3 base = albedo_color.rgb;
	if (use_tex) {
		base *= texture(albedo_tex, UV * uv_scale).rgb;
	}
	ALBEDO = base;
	ROUGHNESS = 0.85;
	METALLIC = 0.0;

	// Subtle cool/warm silhouette Fresnel rim in emission so dark silhouettes never vanish
	float fres = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), rim_power);
	float rim_edge = smoothstep(0.32, 0.62, fres);
	EMISSION = emission_color.rgb * emission_energy + rim_color.rgb * rim_edge * ambient_rim;
}

void light() {
	float ndotl = dot(NORMAL, LIGHT);
	float atten = ATTENUATION;
	float lit = ndotl * atten;

	// 3-band stepped diffuse shading (deep cool-indigo shadow -> mid -> crisp lit)
	float b_mid = smoothstep(shadow_cut - 0.04, shadow_cut + 0.04, lit);
	float b_hi  = smoothstep(hi_cut - 0.04, hi_cut + 0.04, lit);
	vec3 band = mix(shadow_tint.rgb, mid_tint.rgb, b_mid);
	band = mix(band, vec3(1.0), b_hi);

	// Presence mask so out-of-range local lights do not lift shadow regions
	float presence = clamp(atten * 3.5, 0.0, 1.0);
	DIFFUSE_LIGHT += ALBEDO * LIGHT_COLOR * band * (0.38 * presence);

	// Crisp stylized specular highlight pill
	vec3 H = normalize(LIGHT + VIEW);
	float ndoth = max(dot(NORMAL, H), 0.0);
	float spec = smoothstep(spec_size, spec_size + 0.015, ndoth) * b_hi * presence;
	SPECULAR_LIGHT += LIGHT_COLOR * spec * spec_strength;

	// Strong directional rim light along silhouette edge
	float fresnel = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), rim_power);
	float rim_mask = smoothstep(0.24, 0.42, fresnel) * smoothstep(-0.30, 0.35, ndotl);
	SPECULAR_LIGHT += rim_color.rgb * LIGHT_COLOR * rim_mask * rim_strength * presence;
}
