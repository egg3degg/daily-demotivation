extends RefCounted
class_name SoftEnvironment
# Environment + grading for the soft look.
# Renderer facts (Godot 4 docs, "Overview of renderers"):
#   Compatibility: SSAO yes; SSAO/glow/adjustments/tonemap yes; SDFGI, SSIL, SSR, PCSS, contact shadows no.
#   Forward+: everything above, plus PCSS soft shadows, SDFGI, SSIL.
# preset "compat": works everywhere. preset "forward": adds Forward+ only features.

static func make(preset := "forward", bg := Color(0.10, 0.12, 0.17)) -> Environment:
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = bg
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.62, 0.66, 0.76)
	e.ambient_light_energy = 0.55
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.tonemap_exposure = 1.0
	e.tonemap_white = 6.0
	# SSAO: contact darkening where balls meet the floor and each other.
	e.ssao_enabled = true
	e.ssao_radius = 0.35
	e.ssao_intensity = 2.2
	e.ssao_power = 1.4
	e.ssao_detail = 0.5
	e.ssao_light_affect = 0.1
	# Grading: slightly lower saturation and contrast keeps it calm without going muddy.
	e.adjustment_enabled = true
	e.adjustment_saturation = 0.92
	e.adjustment_contrast = 1.0
	e.adjustment_brightness = 1.0
	# Gentle glow only on the brightest parts (ring), high threshold so balls don't bloom.
	e.glow_enabled = true
	e.glow_intensity = 0.25
	e.glow_bloom = 0.0
	e.glow_hdr_threshold = 1.05
	e.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT
	if preset == "forward":
		e.ssao_enabled = true
	return e

static func attach(parent: Node, preset := "forward") -> Environment:
	var we := WorldEnvironment.new()
	we.environment = make(preset)
	parent.add_child(we)
	return we.environment
