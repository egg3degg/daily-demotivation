extends Node3D
# 3 AM Brain — recurring chaotic neon-pink/violet floating gremlin antagonist for DDD (Godot 4.8).
# Clustered glowing brain lobes, manic uneven eyes with catchlights, cheeky grin,
# two springy sparking antennae, little clicker-holding stub arms, and neon aura light.

const Kit := preload("res://kit/kit.gd")

var core: Node3D
var ant_l: Node3D
var ant_r: Node3D
var spark_l: MeshInstance3D
var spark_r: MeshInstance3D
var arm_l: Node3D
var arm_r: Node3D
var clicker_led: MeshInstance3D
var pupil_l: MeshInstance3D
var pupil_r: MeshInstance3D
var aura: OmniLight3D

func build(s := 1.0) -> void:
	scale = Vector3.ONE * s
	var kit := Kit.new()
	var c_pink := Color(0.96, 0.36, 0.72)
	var c_vio := Color(0.76, 0.26, 0.88)
	var c_cyan := Color(0.32, 0.96, 1.0)
	var c_yel := Color(1.0, 0.92, 0.32)
	var m_brain := kit.gloss(c_pink, 0.32)
	m_brain.emission_enabled = true
	m_brain.emission = c_pink
	m_brain.emission_energy_multiplier = 0.35
	var m_lobe := kit.gloss(c_vio, 0.34)
	m_lobe.emission_enabled = true
	m_lobe.emission = c_vio
	m_lobe.emission_energy_multiplier = 0.30
	var m_white := kit.unshaded(Color(1.0, 0.99, 0.98))
	var m_ink := kit.unshaded(Color(0.06, 0.04, 0.10))

	core = Node3D.new()
	add_child(core)

	# Clustered brain lobes (left & right hemispheres with center groove)
	var lobes := [
		[Vector3(-0.14, 0.08, 0.02), 0.185, m_brain],
		[Vector3(0.14, 0.08, 0.02), 0.185, m_brain],
		[Vector3(-0.18, -0.04, -0.04), 0.155, m_lobe],
		[Vector3(0.18, -0.04, -0.04), 0.155, m_lobe],
		[Vector3(-0.10, 0.20, -0.05), 0.145, m_lobe],
		[Vector3(0.10, 0.20, -0.05), 0.145, m_lobe],
		[Vector3(0.0, 0.02, -0.06), 0.19, m_brain],
	]
	for lb in lobes:
		kit.sph(lb[1], c_pink, lb[0], core, Vector3(1.05, 0.94, 0.92), lb[2])

	# Manic uneven eyes (left huge, right smaller & slightly higher)
	kit.sph(0.088, Color.WHITE, Vector3(-0.105, 0.06, 0.185), core, Vector3(1.0, 1.05, 0.42), m_white)
	kit.sph(0.066, Color.WHITE, Vector3(0.105, 0.085, 0.190), core, Vector3(1.0, 1.05, 0.42), m_white)
	pupil_l = kit.sph(0.036, Color.BLACK, Vector3(-0.102, 0.06, 0.222), core, Vector3(1, 1, 0.35), m_ink)
	pupil_r = kit.sph(0.028, Color.BLACK, Vector3(0.102, 0.085, 0.222), core, Vector3(1, 1, 0.35), m_ink)
	kit.sph(0.012, Color.WHITE, Vector3(-0.088, 0.078, 0.232), core, Vector3(1, 1, 0.3), m_white)
	kit.sph(0.010, Color.WHITE, Vector3(0.114, 0.098, 0.232), core, Vector3(1, 1, 0.3), m_white)

	# Mischievous V-brows
	var bl := kit.box(Vector3(0.13, 0.024, 0.02), Color.BLACK, Vector3(-0.11, 0.165, 0.21), core, m_ink)
	bl.rotation_degrees.z = -24.0
	var br := kit.box(Vector3(0.11, 0.022, 0.02), Color.BLACK, Vector3(0.11, 0.175, 0.21), core, m_ink)
	br.rotation_degrees.z = 22.0

	# Cheeky wide grin with little white tooth strip
	kit.box(Vector3(0.20, 0.052, 0.025), Color.BLACK, Vector3(0.0, -0.075, 0.205), core, m_ink)
	kit.box(Vector3(0.17, 0.022, 0.028), Color.WHITE, Vector3(0.0, -0.062, 0.210), core, m_white)

	# Two springy antennae with glowing sparks
	ant_l = Node3D.new(); ant_l.position = Vector3(-0.14, 0.28, 0.0); core.add_child(ant_l)
	kit.cyl(0.014, 0.22, c_vio, Vector3(0, 0.10, 0), ant_l, kit.glow_mat(c_vio, 0.9))
	spark_l = kit.sph(0.045, c_cyan, Vector3(0, 0.23, 0), ant_l, Vector3.ONE, kit.glow_mat(c_cyan, 1.8))

	ant_r = Node3D.new(); ant_r.position = Vector3(0.14, 0.28, 0.0); core.add_child(ant_r)
	kit.cyl(0.014, 0.20, c_vio, Vector3(0, 0.09, 0), ant_r, kit.glow_mat(c_vio, 0.9))
	spark_r = kit.sph(0.042, c_yel, Vector3(0, 0.21, 0), ant_r, Vector3.ONE, kit.glow_mat(c_yel, 1.8))

	# Tiny mischievous arms (right arm holds a glowing slide clicker!)
	arm_l = Node3D.new(); arm_l.position = Vector3(-0.29, -0.03, 0.06); core.add_child(arm_l)
	kit.capsule(0.035, 0.18, c_pink, Vector3(-0.04, -0.06, 0.04), arm_l).material_override = m_brain

	arm_r = Node3D.new(); arm_r.position = Vector3(0.29, -0.03, 0.06); core.add_child(arm_r)
	kit.capsule(0.035, 0.18, c_pink, Vector3(0.04, -0.02, 0.08), arm_r).material_override = m_brain
	# Slide clicker remote
	kit.box(Vector3(0.055, 0.04, 0.14), Color(0.12, 0.12, 0.16), Vector3(0.06, -0.01, 0.18), arm_r, kit.gloss(Color(0.14, 0.14, 0.18), 0.25))
	clicker_led = kit.sph(0.022, c_cyan, Vector3(0.06, 0.018, 0.22), arm_r, Vector3.ONE, kit.glow_mat(c_cyan, 2.2))

	# Neon pink aura light
	aura = OmniLight3D.new()
	aura.light_color = Color(1.0, 0.36, 0.78)
	aura.light_energy = 1.6
	aura.omni_range = 4.2
	aura.position = Vector3(0, 0.1, 0.25)
	core.add_child(aura)
	kit.free()

func animate(t: float, click_pulse := 0.0) -> void:
	core.position.y = sin(t * 4.2) * 0.045
	core.rotation_degrees.z = sin(t * 2.8) * 5.5
	ant_l.rotation_degrees.z = 18.0 + sin(t * 8.5) * 12.0
	ant_r.rotation_degrees.z = -18.0 + cos(t * 9.2) * 12.0
	var sp := 1.0 + 0.28 * sin(t * 14.0)
	spark_l.scale = Vector3.ONE * sp
	spark_r.scale = Vector3.ONE * (1.0 + 0.28 * cos(t * 15.0))
	# Clicker jab animation
	arm_r.rotation_degrees.x = -25.0 * click_pulse
	arm_l.rotation_degrees.z = -15.0 + sin(t * 5.0) * 10.0
	clicker_led.scale = Vector3.ONE * (1.0 + 0.9 * click_pulse)
	# Subtle manic eye twitch
	pupil_l.position.x = -0.102 + sin(t * 11.0) * 0.008
	pupil_r.position.y = 0.085 + cos(t * 13.0) * 0.008
