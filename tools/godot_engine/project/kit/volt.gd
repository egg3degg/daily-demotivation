extends Node3D
# Volt — original 3D glowing smartphone-battery creature for DDD (Godot 4.8).
# Sleek rounded dark-slate capsule body, metallic top terminal nub & base cap,
# recessed front glass chamber with animated glowing liquid energy bar (green->amber->red->0%),
# expressive glowing visor eyes with drooping lids + dead-battery X_X / empty icon state,
# and stubby bendy capsule arms & legs.
# Local space: center at origin when lying or standing; body_pivot rotates/poses cleanly.

const Kit := preload("res://kit/kit.gd")

var body_pivot: Node3D
var liquid_bar: MeshInstance3D
var liquid_mat: StandardMaterial3D
var visor_eye_l: MeshInstance3D
var visor_eye_r: MeshInstance3D
var visor_mat: StandardMaterial3D
var lid_l: MeshInstance3D
var lid_r: MeshInstance3D
var dead_icon: Node3D
var mouth_bar: MeshInstance3D
var arm_l: Node3D
var arm_r: Node3D
var leg_l: Node3D
var leg_r: Node3D
var aura: OmniLight3D
var phone_prop: Node3D
var phone_screen_mat: StandardMaterial3D

var _base_bar_h := 0.50

func build(s := 1.0) -> void:
	scale = Vector3.ONE * s
	var kit := Kit.new()

	var m_shell := kit.gloss(Color(0.16, 0.18, 0.23), 0.26)
	var m_metal := kit.gloss(Color(0.76, 0.80, 0.86), 0.20)
	var m_metal_dark := kit.gloss(Color(0.38, 0.42, 0.48), 0.30)
	var m_visor_bg := kit.gloss(Color(0.04, 0.05, 0.08), 0.14)
	var m_chamber_bg := kit.unshaded(Color(0.05, 0.06, 0.09))
	var m_limb := kit.clay(Color(0.22, 0.25, 0.32), 0.55)
	var m_hand := kit.gloss(Color(0.82, 0.85, 0.90), 0.30)

	body_pivot = Node3D.new()
	add_child(body_pivot)

	# Main rounded battery capsule body (y = 0 is bottom of body, height ~1.06)
	var body_cyl := CylinderMesh.new()
	body_cyl.top_radius = 0.30
	body_cyl.bottom_radius = 0.30
	body_cyl.height = 0.86
	body_cyl.radial_segments = 40
	kit.mi(body_cyl, m_shell, Vector3(0, 0.50, 0), body_pivot)

	# Top & bottom rounded metallic caps
	kit.cyl(0.308, 0.08, Color(0.76, 0.80, 0.86), Vector3(0, 0.95, 0), body_pivot, m_metal)
	kit.cyl(0.308, 0.08, Color(0.38, 0.42, 0.48), Vector3(0, 0.06, 0), body_pivot, m_metal_dark)
	# Iconic battery positive terminal nub on top
	kit.cyl(0.125, 0.11, Color(0.84, 0.88, 0.92), Vector3(0, 1.04, 0), body_pivot, m_metal)
	kit.torus(0.10, 0.135, Color(0.70, 0.74, 0.80), Vector3(0, 0.99, 0), body_pivot).material_override = m_metal

	# Recessed front glass chamber for the liquid battery level (lower-middle front)
	kit.box(Vector3(0.36, 0.54, 0.08), Color(0.05, 0.06, 0.09), Vector3(0, 0.39, 0.255), body_pivot, m_chamber_bg)
	# Thin metallic bezel around the liquid window
	kit.box(Vector3(0.40, 0.03, 0.05), Color(0.65, 0.70, 0.78), Vector3(0, 0.67, 0.28), body_pivot, m_metal)
	kit.box(Vector3(0.40, 0.03, 0.05), Color(0.65, 0.70, 0.78), Vector3(0, 0.11, 0.28), body_pivot, m_metal)
	kit.box(Vector3(0.03, 0.58, 0.05), Color(0.65, 0.70, 0.78), Vector3(-0.19, 0.39, 0.28), body_pivot, m_metal)
	kit.box(Vector3(0.03, 0.58, 0.05), Color(0.65, 0.70, 0.78), Vector3(0.19, 0.39, 0.28), body_pivot, m_metal)

	# Animated glowing liquid energy bar inside the window
	liquid_mat = kit.glow_mat(Color(1.0, 0.22, 0.18), 1.35)
	liquid_bar = kit.box(Vector3(0.32, _base_bar_h, 0.06), Color(1.0, 0.22, 0.18), Vector3(0, 0.14 + _base_bar_h * 0.5, 0.275), body_pivot, liquid_mat)

	# Expressive dark visor strip on upper front (y = 0.78)
	kit.box(Vector3(0.44, 0.18, 0.09), Color(0.04, 0.05, 0.08), Vector3(0, 0.79, 0.26), body_pivot, m_visor_bg)

	# Glowing visor eyes
	visor_mat = kit.glow_mat(Color(1.0, 0.36, 0.26), 1.45)
	visor_eye_l = kit.sph(0.056, Color(1.0, 0.36, 0.26), Vector3(-0.105, 0.795, 0.305), body_pivot, Vector3(1.15, 0.92, 0.30), visor_mat)
	visor_eye_r = kit.sph(0.056, Color(1.0, 0.36, 0.26), Vector3(0.105, 0.795, 0.305), body_pivot, Vector3(1.15, 0.92, 0.30), visor_mat)

	# Drooping eyelids over visor eyes (same dark glass color so they cleanly mask eyes)
	lid_l = kit.box(Vector3(0.14, 0.075, 0.03), Color(0.04, 0.05, 0.08), Vector3(-0.105, 0.845, 0.318), body_pivot, m_visor_bg)
	lid_r = kit.box(Vector3(0.14, 0.075, 0.03), Color(0.04, 0.05, 0.08), Vector3(0.105, 0.845, 0.318), body_pivot, m_visor_bg)

	# Tiny glowing mouth bar below eyes on visor
	mouth_bar = kit.box(Vector3(0.09, 0.018, 0.02), Color(1.0, 0.36, 0.26), Vector3(0.0, 0.728, 0.308), body_pivot, visor_mat)

	# Dead-battery X_X / empty icon (hidden until 0%)
	dead_icon = Node3D.new()
	dead_icon.position = Vector3(0, 0.79, 0.315)
	dead_icon.visible = false
	body_pivot.add_child(dead_icon)
	var m_dead := kit.glow_mat(Color(1.0, 0.16, 0.18), 1.35)
	for sx in [-0.105, 0.105]:
		var x1 := kit.box(Vector3(0.095, 0.022, 0.016), Color.RED, Vector3(sx, 0, 0), dead_icon, m_dead)
		x1.rotation_degrees.z = 45.0
		var x2 := kit.box(Vector3(0.095, 0.022, 0.016), Color.RED, Vector3(sx, 0, 0), dead_icon, m_dead)
		x2.rotation_degrees.z = -45.0

	# Stubby bendy arms
	arm_l = Node3D.new()
	arm_l.position = Vector3(-0.31, 0.62, 0.04)
	body_pivot.add_child(arm_l)
	kit.capsule(0.055, 0.34, Color(0.22, 0.25, 0.32), Vector3(0, -0.14, 0), arm_l).material_override = m_limb
	kit.sph(0.072, Color(0.82, 0.85, 0.90), Vector3(0, -0.32, 0), arm_l, Vector3(1, 0.9, 1.05), m_hand)

	arm_r = Node3D.new()
	arm_r.position = Vector3(0.31, 0.62, 0.04)
	body_pivot.add_child(arm_r)
	kit.capsule(0.055, 0.34, Color(0.22, 0.25, 0.32), Vector3(0, -0.14, 0), arm_r).material_override = m_limb
	kit.sph(0.072, Color(0.82, 0.85, 0.90), Vector3(0, -0.32, 0), arm_r, Vector3(1, 0.9, 1.05), m_hand)

	# Tiny glowing phone held by left hand (optional toggle)
	phone_prop = Node3D.new()
	phone_prop.position = Vector3(0.05, -0.34, 0.09)
	arm_l.add_child(phone_prop)
	kit.box(Vector3(0.18, 0.30, 0.024), Color(0.10, 0.11, 0.15), Vector3.ZERO, phone_prop, kit.gloss(Color(0.10, 0.11, 0.15), 0.2))
	phone_screen_mat = kit.glow_mat(Color(0.45, 0.78, 1.0), 1.35)
	kit.box(Vector3(0.155, 0.265, 0.012), Color(0.45, 0.78, 1.0), Vector3(0, 0, 0.012), phone_prop, phone_screen_mat)

	# Stubby legs with cute rounded feet
	leg_l = Node3D.new()
	leg_l.position = Vector3(-0.13, 0.05, 0.0)
	body_pivot.add_child(leg_l)
	kit.capsule(0.062, 0.28, Color(0.22, 0.25, 0.32), Vector3(0, -0.12, 0), leg_l).material_override = m_limb
	kit.sph(0.082, Color(0.82, 0.85, 0.90), Vector3(0, -0.26, 0.05), leg_l, Vector3(0.95, 0.65, 1.35), m_hand)

	leg_r = Node3D.new()
	leg_r.position = Vector3(0.13, 0.05, 0.0)
	body_pivot.add_child(leg_r)
	kit.capsule(0.062, 0.28, Color(0.22, 0.25, 0.32), Vector3(0, -0.12, 0), leg_r).material_override = m_limb
	kit.sph(0.082, Color(0.82, 0.85, 0.90), Vector3(0, -0.26, 0.05), leg_r, Vector3(0.95, 0.65, 1.35), m_hand)

	aura = OmniLight3D.new()
	aura.light_color = Color(1.0, 0.25, 0.20)
	aura.light_energy = 1.0
	aura.omni_range = 2.6
	aura.position = Vector3(0, 0.55, 0.55)
	body_pivot.add_child(aura)

func set_battery(pct: float, flash_energy := 1.35) -> void:
	var p := clampf(pct, 0.0, 1.0)
	var vis_h := maxf(0.03, p) if p > 0.001 else 0.0
	liquid_bar.visible = p > 0.001
	liquid_bar.scale.y = vis_h
	liquid_bar.position.y = 0.14 + (_base_bar_h * vis_h) * 0.5
	var col := Color(0.24, 0.94, 0.52) if p > 0.45 else (Color(1.0, 0.68, 0.18) if p > 0.15 else Color(1.0, 0.18, 0.18))
	liquid_mat.albedo_color = col
	liquid_mat.emission = col
	liquid_mat.emission_energy_multiplier = flash_energy
	visor_mat.albedo_color = col.lerp(Color(1.0, 0.85, 0.80), 0.25)
	visor_mat.emission = col
	visor_mat.emission_energy_multiplier = flash_energy * 0.95
	aura.light_color = col
	aura.light_energy = flash_energy * (0.75 if p > 0.001 else 0.0)

func set_face(mode: String) -> void:
	if mode == "dead":
		visor_eye_l.visible = false
		visor_eye_r.visible = false
		lid_l.visible = false
		lid_r.visible = false
		mouth_bar.visible = false
		dead_icon.visible = true
		return
	visor_eye_l.visible = true
	visor_eye_r.visible = true
	lid_l.visible = true
	lid_r.visible = true
	mouth_bar.visible = true
	dead_icon.visible = false
	if mode == "groan":
		lid_l.position.y = 0.818
		lid_r.position.y = 0.818
		lid_l.rotation_degrees.z = -14.0
		lid_r.rotation_degrees.z = 14.0
		mouth_bar.scale = Vector3(1.1, 1.8, 1.0)
	elif mode == "reach":
		lid_l.position.y = 0.832
		lid_r.position.y = 0.832
		lid_l.rotation_degrees.z = -6.0
		lid_r.rotation_degrees.z = 6.0
		mouth_bar.scale = Vector3(0.85, 2.2, 1.0)
	else: # scroll / deadpan
		lid_l.position.y = 0.822
		lid_r.position.y = 0.822
		lid_l.rotation_degrees.z = 0.0
		lid_r.rotation_degrees.z = 0.0
		mouth_bar.scale = Vector3(1.0, 0.8, 1.0)
