extends Node3D
# Kip — original 3D nocturnal tea/coffee spirit creature for DDD (Godot 4.8).
# Stylized ceramic mug body with chipped rim detail, C-shaped handle, animated sloshing liquid top,
# expressive eyes peeking over the front rim (with optional heavy eyebags & cracks for Tomorrow-Kip),
# stubby floating spirit hands, and 2 floating steam-puff ears (fluffy when fresh, sharp/jagged when exhausted).

const Kit := preload("res://kit/kit.gd")

var mug_pivot: Node3D
var liquid_disc: MeshInstance3D
var eye_l: Node3D
var eye_r: Node3D
var pupil_l: MeshInstance3D
var pupil_r: MeshInstance3D
var lid_l: MeshInstance3D
var lid_r: MeshInstance3D
var brow_l: MeshInstance3D
var brow_r: MeshInstance3D
var mouth_smile: Node3D
var mouth_dread: MeshInstance3D
var ear_l: Node3D
var ear_r: Node3D
var hand_l: Node3D
var hand_r: Node3D
var crack_nodes: Array = []

var _exhausted := false

func build(exhausted := false, liquid_level := 0.85, s := 1.0) -> void:
	_exhausted = exhausted
	scale = Vector3.ONE * s
	var kit := Kit.new()

	mug_pivot = Node3D.new()
	add_child(mug_pivot)

	var c_mug := Color(0.76, 0.82, 0.88) if exhausted else Color(0.97, 0.94, 0.87)
	var c_rim := Color(0.64, 0.70, 0.78) if exhausted else Color(0.92, 0.84, 0.72)
	var c_liq := Color(0.18, 0.13, 0.10) if exhausted else Color(0.36, 0.20, 0.10)
	var c_steam := Color(0.72, 0.80, 0.92) if exhausted else Color(0.98, 0.97, 0.95)

	var m_mug := kit.gloss(c_mug, 0.24 if not exhausted else 0.42)
	var m_inner := kit.clay(Color(0.24, 0.22, 0.22), 0.75)
	var m_liq := kit.gloss(c_liq, 0.14)
	var m_steam := kit.glow_mat(c_steam, 0.45 if not exhausted else 0.65)
	var m_white := kit.unshaded(Color(1.0, 0.99, 0.98))
	var m_ink := kit.unshaded(Color(0.06, 0.06, 0.08))
	var m_bag := kit.clay(Color(0.38, 0.34, 0.48), 0.75)
	var m_crack := kit.unshaded(Color(0.14, 0.16, 0.22))

	# Stylized tapered ceramic mug body (base at y = 0, top at y = 0.78)
	var mug_m := CylinderMesh.new()
	mug_m.top_radius = 0.34
	mug_m.bottom_radius = 0.29
	mug_m.height = 0.76
	mug_m.radial_segments = 44
	kit.mi(mug_m, m_mug, Vector3(0, 0.38, 0), mug_pivot)

	# Thick ceramic rim ring + recessed dark interior
	var rim := kit.torus(0.30, 0.355, c_rim, Vector3(0, 0.755, 0), mug_pivot)
	rim.material_override = m_mug
	kit.cyl(0.305, 0.05, Color(0.24, 0.22, 0.22), Vector3(0, 0.73, 0), mug_pivot, m_inner)

	# Signature tiny rim chip notch on upper-right rim
	kit.box(Vector3(0.075, 0.055, 0.08), Color(0.24, 0.22, 0.22), Vector3(0.22, 0.765, 0.23), mug_pivot, m_inner)

	# Ceramic C-handle on the side
	var h_side := -1.0 if exhausted else 1.0
	var handle := kit.torus(0.10, 0.165, c_mug, Vector3(h_side * 0.36, 0.40, 0), mug_pivot)
	handle.material_override = m_mug
	handle.rotation_degrees.x = 90.0

	# Animated sloshing liquid disc inside top
	var liq_y := lerpf(0.56, 0.745, clampf(liquid_level, 0.05, 1.0))
	liquid_disc = kit.cyl(0.295, 0.03, c_liq, Vector3(0, liq_y, 0), mug_pivot, m_liq)

	# Expressive eyes peeking right at the upper front rim
	eye_l = Node3D.new()
	eye_l.position = Vector3(-0.115, 0.54, 0.335)
	mug_pivot.add_child(eye_l)
	kit.sph(0.082, Color.WHITE, Vector3.ZERO, eye_l, Vector3(1.0, 1.05, 0.40), m_white)
	pupil_l = kit.sph(0.038, Color.BLACK, Vector3(0, 0, 0.030), eye_l, Vector3(1, 1, 0.35), m_ink)
	kit.sph(0.014, Color.WHITE, Vector3(0.016, 0.020, 0.040), eye_l, Vector3(1, 1, 0.3), m_white)
	lid_l = kit.box(Vector3(0.18, 0.085, 0.05), c_mug, Vector3(0, 0.082 if not exhausted else 0.048, 0.032), eye_l, m_mug)

	eye_r = Node3D.new()
	eye_r.position = Vector3(0.115, 0.54, 0.335)
	mug_pivot.add_child(eye_r)
	kit.sph(0.082, Color.WHITE, Vector3.ZERO, eye_r, Vector3(1.0, 1.05, 0.40), m_white)
	pupil_r = kit.sph(0.038, Color.BLACK, Vector3(0, 0, 0.030), eye_r, Vector3(1, 1, 0.35), m_ink)
	kit.sph(0.014, Color.WHITE, Vector3(0.016, 0.020, 0.040), eye_r, Vector3(1, 1, 0.3), m_white)
	lid_r = kit.box(Vector3(0.18, 0.085, 0.05), c_mug, Vector3(0, 0.082 if not exhausted else 0.048, 0.032), eye_r, m_mug)

	# Heavy dark eyebags & cracks for Tomorrow-Kip
	if exhausted:
		kit.sph(0.072, Color(0.38, 0.34, 0.48), Vector3(-0.115, 0.445, 0.335), mug_pivot, Vector3(1.25, 0.42, 0.45), m_bag)
		kit.sph(0.072, Color(0.38, 0.34, 0.48), Vector3(0.115, 0.445, 0.335), mug_pivot, Vector3(1.25, 0.42, 0.45), m_bag)
		var cr1 := kit.box(Vector3(0.016, 0.24, 0.02), Color.BLACK, Vector3(-0.21, 0.62, 0.27), mug_pivot, m_crack)
		cr1.rotation_degrees = Vector3(0, -34, 20)
		var cr2 := kit.box(Vector3(0.014, 0.16, 0.02), Color.BLACK, Vector3(-0.16, 0.48, 0.295), mug_pivot, m_crack)
		cr2.rotation_degrees = Vector3(0, -24, -26)
		var cr3 := kit.box(Vector3(0.016, 0.22, 0.02), Color.BLACK, Vector3(0.20, 0.32, 0.27), mug_pivot, m_crack)
		cr3.rotation_degrees = Vector3(0, 32, -18)
		cr3.visible = false # appears on betrayal!
		crack_nodes = [cr1, cr2, cr3]

	# Brows
	brow_l = kit.box(Vector3(0.13, 0.022, 0.025), Color.BLACK, Vector3(-0.115, 0.655, 0.355), mug_pivot, m_ink)
	brow_r = kit.box(Vector3(0.13, 0.022, 0.025), Color.BLACK, Vector3(0.115, 0.655, 0.355), mug_pivot, m_ink)
	if exhausted:
		brow_l.rotation_degrees.z = 16.0
		brow_r.rotation_degrees.z = -16.0

	# Mouths
	mouth_smile = Node3D.new()
	mouth_smile.position = Vector3(0, 0.39, 0.335)
	mug_pivot.add_child(mouth_smile)
	kit.box(Vector3(0.09, 0.020, 0.02), Color.BLACK, Vector3(0, -0.012, 0), mouth_smile, m_ink)
	var sl := kit.box(Vector3(0.045, 0.018, 0.02), Color.BLACK, Vector3(-0.052, 0.004, 0), mouth_smile, m_ink)
	sl.rotation_degrees.z = -28.0
	var sr := kit.box(Vector3(0.045, 0.018, 0.02), Color.BLACK, Vector3(0.052, 0.004, 0), mouth_smile, m_ink)
	sr.rotation_degrees.z = 28.0
	mouth_smile.visible = not exhausted

	mouth_dread = kit.box(Vector3(0.11, 0.024, 0.02), Color.BLACK, Vector3(0, 0.365, 0.335), mug_pivot, m_ink)
	mouth_dread.visible = exhausted

	# Two floating steam-puff ears above the rim
	ear_l = Node3D.new()
	ear_l.position = Vector3(-0.20, 0.96, 0.0)
	mug_pivot.add_child(ear_l)
	ear_r = Node3D.new()
	ear_r.position = Vector3(0.20, 0.96, 0.0)
	mug_pivot.add_child(ear_r)

	if not exhausted:
		# Fluffy cozy rounded steam cloud ears
		for ep in [ear_l, ear_r]:
			kit.sph(0.095, c_steam, Vector3(0, 0, 0), ep, Vector3(1.0, 1.15, 0.85), m_steam)
			kit.sph(0.072, c_steam, Vector3(0.03, 0.11, 0), ep, Vector3(0.95, 1.1, 0.85), m_steam)
			kit.sph(0.052, c_steam, Vector3(-0.02, 0.19, 0), ep, Vector3(0.9, 1.0, 0.85), m_steam)
	else:
		# Sharp, jagged, crooked exhausted lightning-steam ears!
		for idx in 2:
			var ep: Node3D = ear_l if idx == 0 else ear_r
			var sgn := -1.0 if idx == 0 else 1.0
			var j1 := kit.box(Vector3(0.045, 0.15, 0.04), c_steam, Vector3(0, 0.02, 0), ep, m_steam)
			j1.rotation_degrees.z = sgn * 28.0
			var j2 := kit.box(Vector3(0.038, 0.14, 0.035), c_steam, Vector3(-sgn * 0.04, 0.13, 0), ep, m_steam)
			j2.rotation_degrees.z = -sgn * 34.0
			var j3 := kit.box(Vector3(0.026, 0.11, 0.03), c_steam, Vector3(sgn * 0.02, 0.23, 0), ep, m_steam)
			j3.rotation_degrees.z = sgn * 42.0

	# Stubby floating ceramic/spirit hands
	hand_l = Node3D.new()
	hand_l.position = Vector3(-0.42, 0.26, 0.22)
	mug_pivot.add_child(hand_l)
	kit.sph(0.075, c_mug, Vector3.ZERO, hand_l, Vector3(1.1, 0.9, 1.05), m_mug)

	hand_r = Node3D.new()
	hand_r.position = Vector3(0.42, 0.26, 0.22)
	mug_pivot.add_child(hand_r)
	kit.sph(0.075, c_mug, Vector3.ZERO, hand_r, Vector3(1.1, 0.9, 1.05), m_mug)

func animate_steam(t: float, jitter := 0.0) -> void:
	var w := sin(t * 3.2) * 0.04
	ear_l.position.y = 0.96 + w + sin(t * 28.0) * jitter
	ear_r.position.y = 0.96 - w + cos(t * 31.0) * jitter
	ear_l.rotation_degrees.z = (10.0 + sin(t * 2.8) * 6.0) if not _exhausted else (24.0 + sin(t * 22.0) * 10.0 * maxf(0.3, jitter * 20.0))
	ear_r.rotation_degrees.z = (-10.0 - sin(t * 2.8) * 6.0) if not _exhausted else (-32.0 + cos(t * 25.0) * 10.0 * maxf(0.3, jitter * 20.0))
	liquid_disc.rotation_degrees.x = sin(t * 4.5) * (2.5 if not _exhausted else 5.5)
	liquid_disc.rotation_degrees.z = cos(t * 3.8) * (2.5 if not _exhausted else 5.5)
