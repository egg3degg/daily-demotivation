extends RefCounted
class_name SoftLighting
# Lighting rig for the soft look: a large, soft key (area-light-like), a broad sky fill,
# and a ring of coloured bounce lights that imitate light spilling from the glowing ring onto the floor.
# Returns a dictionary of lights so episodes can animate colours.

static func build(parent: Node, forward := true) -> Dictionary:
	var out := {}
	var key := DirectionalLight3D.new()
	key.name = "SoftKey"
	key.rotation_degrees = Vector3(-58, -35, 0)
	key.light_color = Color(1.0, 0.96, 0.90)
	key.light_energy = 1.15
	key.shadow_enabled = true
	key.shadow_blur = 3.0
	key.directional_shadow_max_distance = 25.0
	key.shadow_opacity = 0.75
	if forward:
		# PCSS: penumbra grows with distance from the caster (Forward+ only).
		key.light_angular_distance = 6.0
		RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_HIGH)
	parent.add_child(key)
	out["key"] = key

	var fill := DirectionalLight3D.new()
	fill.name = "SkyFill"
	fill.rotation_degrees = Vector3(-50, 150, 0)
	fill.light_color = Color(0.70, 0.78, 0.95)
	fill.light_energy = 0.35
	fill.shadow_enabled = false
	parent.add_child(fill)
	out["fill"] = fill

	# Bounce from the ring: several shadowless omnis sitting on the ring, tinted with the ring colour.
	var bounce: Array = []
	var n := 8
	for i in n:
		var a := TAU * float(i) / float(n)
		var o := OmniLight3D.new()
		o.position = Vector3(cos(a) * 1.75, 0.28, sin(a) * 1.75)
		o.light_color = Color(0.6, 0.9, 1.0)
		o.light_energy = 0.35
		o.omni_range = 2.6
		o.omni_attenuation = 1.2
		o.shadow_enabled = false
		parent.add_child(o)
		bounce.append(o)
	out["bounce"] = bounce
	return out

static func tint_bounce(rig: Dictionary, c: Color, energy: float) -> void:
	for o in rig["bounce"]:
		o.light_color = c
		o.light_energy = energy
