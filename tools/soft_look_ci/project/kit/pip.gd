extends Node3D
# Pip — original 3D geometric/alien thinker creature for DDD (Godot 4.8).
# Faceted matte-crystal octahedron/cube hybrid core, 2 floating tilted halo rings,
# big deadpan oval eyes with expressive eyelids & catchlights, and 2 floating nub hands.
# Reactive state: swells 2.2x + vibrates crimson when overthinking, snaps to sleek calm cyan when moving.

const Kit := preload("res://kit/kit.gd")

var core: Node3D
var body_mesh_a: MeshInstance3D
var body_mesh_b: MeshInstance3D
var body_mat: StandardMaterial3D
var edge_mat: StandardMaterial3D
var halo_1: MeshInstance3D
var halo_2: MeshInstance3D
var halo_mat: StandardMaterial3D
var eye_l: Node3D
var eye_r: Node3D
var pupil_l: MeshInstance3D
var pupil_r: MeshInstance3D
var lid_l: MeshInstance3D
var lid_r: MeshInstance3D
var brow_l: MeshInstance3D
var brow_r: MeshInstance3D
var hand_l: Node3D
var hand_r: Node3D
var aura: OmniLight3D

const C_CYAN := Color(0.20, 0.84, 0.96)
const C_RED := Color(0.98, 0.22, 0.28)

func build(s := 1.0) -> void:
	scale = Vector3.ONE * s
	var kit := Kit.new()

	core = Node3D.new()
	add_child(core)

	body_mat = kit.gloss(C_CYAN, 0.28)
	body_mat.emission_enabled = true
	body_mat.emission = C_CYAN
	body_mat.emission_energy_multiplier = 0.30

	edge_mat = kit.glow_mat(Color(0.65, 0.96, 1.0), 0.95)
	halo_mat = kit.glow_mat(Color(0.45, 0.92, 1.0), 1.05)

	# Faceted octahedron/cube hybrid body: two interlocking rotated chamfered boxes
	body_mesh_a = kit.box(Vector3(0.56, 0.56, 0.56), C_CYAN, Vector3.ZERO, core, body_mat)
	body_mesh_a.rotation_degrees = Vector3(0, 45, 0)
	body_mesh_b = kit.box(Vector3(0.48, 0.48, 0.48), C_CYAN, Vector3.ZERO, core, body_mat)
	body_mesh_b.rotation_degrees = Vector3(45, 0, 45)

	# Glowing geometric accent crown/belt bars
	var belt := kit.torus(0.36, 0.385, C_CYAN, Vector3.ZERO, core)
	belt.material_override = edge_mat
	belt.rotation_degrees.x = 90.0

	# Two floating orbital halo rings
	halo_1 = kit.torus(0.48, 0.515, C_CYAN, Vector3(0, 0.06, 0), core)
	halo_1.material_override = halo_mat
	halo_1.rotation_degrees = Vector3(72, 0, 18)

	halo_2 = kit.torus(0.57, 0.595, C_CYAN, Vector3(0, -0.04, 0), core)
	halo_2.material_override = halo_mat
	halo_2.rotation_degrees = Vector3(68, 0, -24)

	# Big deadpan oval eyes on the +Z face
	var m_white := kit.unshaded(Color(0.99, 0.99, 1.0))
	var m_ink := kit.unshaded(Color(0.05, 0.06, 0.10))
	var m_lid := body_mat

	eye_l = Node3D.new()
	eye_l.position = Vector3(-0.14, 0.05, 0.365)
	core.add_child(eye_l)
	kit.sph(0.095, Color.WHITE, Vector3.ZERO, eye_l, Vector3(0.88, 1.18, 0.36), m_white)
	pupil_l = kit.sph(0.046, Color.BLACK, Vector3(0, 0, 0.032), eye_l, Vector3(0.92, 1.10, 0.35), m_ink)
	kit.sph(0.016, Color.WHITE, Vector3(0.018, 0.024, 0.045), eye_l, Vector3(1, 1, 0.3), m_white)
	lid_l = kit.box(Vector3(0.20, 0.09, 0.05), Color(0.14, 0.52, 0.64), Vector3(0, 0.095, 0.032), eye_l, m_lid)

	eye_r = Node3D.new()
	eye_r.position = Vector3(0.14, 0.05, 0.365)
	core.add_child(eye_r)
	kit.sph(0.095, Color.WHITE, Vector3.ZERO, eye_r, Vector3(0.88, 1.18, 0.36), m_white)
	pupil_r = kit.sph(0.046, Color.BLACK, Vector3(0, 0, 0.032), eye_r, Vector3(0.92, 1.10, 0.35), m_ink)
	kit.sph(0.016, Color.WHITE, Vector3(0.018, 0.024, 0.045), eye_r, Vector3(1, 1, 0.3), m_white)
	lid_r = kit.box(Vector3(0.20, 0.09, 0.05), Color(0.14, 0.52, 0.64), Vector3(0, 0.095, 0.032), eye_r, m_lid)

	# Expressive floating brows
	brow_l = kit.box(Vector3(0.16, 0.026, 0.025), Color.BLACK, Vector3(-0.14, 0.19, 0.39), core, m_ink)
	brow_r = kit.box(Vector3(0.16, 0.026, 0.025), Color.BLACK, Vector3(0.14, 0.19, 0.39), core, m_ink)

	# Two floating nub hands
	hand_l = Node3D.new()
	hand_l.position = Vector3(-0.48, -0.16, 0.24)
	add_child(hand_l)
	kit.sph(0.088, C_CYAN, Vector3.ZERO, hand_l, Vector3(1.1, 0.85, 1.15), body_mat)

	hand_r = Node3D.new()
	hand_r.position = Vector3(0.48, -0.16, 0.24)
	add_child(hand_r)
	kit.sph(0.088, C_CYAN, Vector3.ZERO, hand_r, Vector3(1.1, 0.85, 1.15), body_mat)

	aura = OmniLight3D.new()
	aura.light_color = C_CYAN
	aura.light_energy = 1.2
	aura.omni_range = 3.2
	aura.position = Vector3(0, 0.1, 0.6)
	add_child(aura)

func set_overthink(amt: float, t: float) -> void:
	var a := clampf(amt, 0.0, 1.0)
	var col := C_CYAN.lerp(C_RED, a)
	body_mat.albedo_color = col
	body_mat.emission = col
	body_mat.emission_energy_multiplier = lerpf(0.28, 0.88, a)
	var hcol := Color(0.45, 0.92, 1.0).lerp(Color(1.0, 0.35, 0.30), a)
	halo_mat.albedo_color = hcol
	halo_mat.emission = hcol
	halo_mat.emission_energy_multiplier = lerpf(0.95, 1.65, a)
	edge_mat.albedo_color = hcol
	edge_mat.emission = hcol
	aura.light_color = col
	aura.light_energy = lerpf(1.0, 2.2, a)

	# Swell up to 2.15x and vibrate violently when overthinking
	var sc := lerpf(1.0, 2.10, a)
	var vib := a * 0.045
	core.scale = Vector3.ONE * sc
	core.position = Vector3(sin(t * 58.0) * vib, cos(t * 67.0) * vib + sin(t * 2.6) * 0.04 * (1.0 - a), 0)

	# Halos spin calmly in cyan, frantically in red
	var spd := lerpf(1.1, 8.5, a)
	halo_1.rotation_degrees = Vector3(72.0 + sin(t * spd) * 14.0 * a, t * 42.0 * spd, 18.0 + cos(t * spd) * 16.0 * a)
	halo_2.rotation_degrees = Vector3(68.0 - cos(t * spd) * 14.0 * a, -t * 36.0 * spd, -24.0 + sin(t * spd) * 16.0 * a)

	# Eyes & brows: calm deadpan half-lids when chill, wide stressed V-brows when overthinking
	lid_l.position.y = lerpf(0.088, 0.145, a)
	lid_r.position.y = lerpf(0.088, 0.145, a)
	brow_l.rotation_degrees.z = lerpf(4.0, -24.0, a)
	brow_r.rotation_degrees.z = lerpf(-4.0, 24.0, a)
	brow_l.position.y = lerpf(0.185, 0.215, a)
	brow_r.position.y = lerpf(0.185, 0.215, a)
	var p_sc := lerpf(1.0, 0.65, a)
	pupil_l.scale = Vector3(0.92 * p_sc, 1.10 * p_sc, 0.35)
	pupil_r.scale = Vector3(0.92 * p_sc, 1.10 * p_sc, 0.35)
