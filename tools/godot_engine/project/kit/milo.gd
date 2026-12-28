extends Node3D
# Milo — signature stylized 3D character rig for Daily Dose of Demotivation (Godot 4.8).
# Vinyl-toy / Pixar-miniature proportions: sculpted head, ribbed beanie + hair fringe,
# expressive eyes with catchlights, non-clipping sculpted eyelids, tired under-eye bags,
# articulated eyebrows, mouth states, oversized hoodie with collar/drawstrings/pocket,
# articulated upper/lower arms + hands, and optional legs/sneakers.
# Local space: base/hips at y = 0 (or feet at y = 0 when with_legs = true), face looks toward +Z.

const Kit := preload("res://kit/kit.gd")

var torso_pivot: Node3D
var head_pivot: Node3D
var face: Node3D
var eyes: Array = []
var pupils: Array = []
var catchlights: Array = []
var lids: Array = []
var brows: Array = []
var bags: Array = []
var mouth_flat: MeshInstance3D
var mouth_frown: Node3D
var mouth_smile: Node3D
var mouth_o: MeshInstance3D
var mouth_sigh: MeshInstance3D

var arm_l: Node3D
var arm_r: Node3D
var forearm_l: Node3D
var forearm_r: Node3D
var hand_l: Node3D
var hand_r: Node3D
var legs_root: Node3D
var shadow: Node3D

var skin_col := Color(0.95, 0.78, 0.66)
var hoodie_col := Color(0.26, 0.42, 0.48)
var beanie_col := Color(0.84, 0.42, 0.24)
var hair_col := Color(0.18, 0.13, 0.11)
var ink_col := Color(0.08, 0.08, 0.10)

var base_torso_y := 0.0
var head_r := 0.34
var eye_x := 0.115
var eye_y := 0.035
var eye_z := 0.295

func build(p_hoodie := Color(0.26, 0.42, 0.48), p_beanie := Color(0.84, 0.42, 0.24),
		with_legs := false, with_shadow := true, s := 1.0) -> void:
	hoodie_col = p_hoodie
	beanie_col = p_beanie
	scale = Vector3.ONE * s
	var kit := Kit.new()
	var m_skin := kit.clay(skin_col, 0.58)
	var m_hoodie := kit.fabric(hoodie_col)
	var m_hoodie_dark := kit.fabric(hoodie_col.darkened(0.18))
	var m_beanie := kit.fabric(beanie_col)
	var m_beanie_cuff := kit.fabric(beanie_col.darkened(0.12))
	var m_hair := kit.clay(hair_col, 0.75)
	var m_ink := kit.unshaded(ink_col)
	var m_white := kit.gloss(Color(0.99, 0.99, 0.98), 0.22)
	var m_catch := kit.unshaded(Color(1.0, 1.0, 1.0))
	var m_bag := kit.clay(Color(0.62, 0.46, 0.48), 0.78)
	var m_cord := kit.clay(Color(0.92, 0.90, 0.85), 0.7)

	base_torso_y = 0.48 if with_legs else 0.0

	if with_legs:
		legs_root = Node3D.new()
		add_child(legs_root)
		var m_pants := kit.fabric(Color(0.18, 0.20, 0.27))
		var m_shoe := kit.clay(Color(0.88, 0.86, 0.82), 0.55)
		var m_sole := kit.clay(Color(0.14, 0.14, 0.16), 0.65)
		for i in 2:
			var sx := -1.0 if i == 0 else 1.0
			var lx := sx * 0.13
			kit.capsule(0.095, 0.46, Color(0.18, 0.20, 0.27), Vector3(lx, 0.26, 0.0), legs_root).material_override = m_pants
			kit.sph(0.10, Color(0.88, 0.86, 0.82), Vector3(lx, 0.075, 0.05), legs_root, Vector3(0.92, 0.62, 1.35), m_shoe)
			kit.box(Vector3(0.18, 0.035, 0.27), Color(0.14, 0.14, 0.16), Vector3(lx, 0.02, 0.05), legs_root, m_sole)

	# ---- Torso (oversized slouchy hoodie) ----
	torso_pivot = Node3D.new()
	torso_pivot.position = Vector3(0, base_torso_y, 0)
	add_child(torso_pivot)

	var body_mesh := CylinderMesh.new()
	body_mesh.top_radius = 0.22
	body_mesh.bottom_radius = 0.31
	body_mesh.height = 0.54
	body_mesh.radial_segments = 40
	kit.mi(body_mesh, m_hoodie, Vector3(0, 0.29, 0), torso_pivot)
	# Rounded shoulders & hem so torso feels plush
	kit.sph(0.28, hoodie_col, Vector3(0, 0.48, 0), torso_pivot, Vector3(1.12, 0.56, 0.88), m_hoodie)
	kit.sph(0.31, hoodie_col, Vector3(0, 0.06, 0), torso_pivot, Vector3(1.02, 0.32, 0.92), m_hoodie_dark)
	# Hood collar bunched around neck
	var collar := kit.torus(0.14, 0.24, hoodie_col.darkened(0.14), Vector3(0, 0.58, -0.02), torso_pivot)
	collar.material_override = m_hoodie_dark
	collar.scale = Vector3(1.05, 0.85, 1.05)
	# Hood pouch resting on upper back
	kit.sph(0.22, hoodie_col.darkened(0.10), Vector3(0, 0.56, -0.18), torso_pivot, Vector3(1.1, 0.72, 0.75), m_hoodie_dark)
	# Front kangaroo pocket
	kit.box(Vector3(0.34, 0.16, 0.06), hoodie_col.darkened(0.12), Vector3(0, 0.16, 0.27), torso_pivot, m_hoodie_dark)
	# Drawstrings
	for i in 2:
		var sx := -1.0 if i == 0 else 1.0
		kit.capsule(0.014, 0.22, Color(0.92, 0.90, 0.85), Vector3(sx * 0.075, 0.42, 0.255), torso_pivot).material_override = m_cord
		kit.sph(0.019, Color(0.92, 0.90, 0.85), Vector3(sx * 0.075, 0.31, 0.265), torso_pivot, Vector3.ONE, m_cord)
	# Neck
	kit.cyl(0.095, 0.14, skin_col.darkened(0.06), Vector3(0, 0.62, 0.0), torso_pivot, m_skin)

	# ---- Articulated Arms ----
	arm_l = _build_arm(-1.0, kit, m_hoodie, m_hoodie_dark, m_skin)
	arm_r = _build_arm(1.0, kit, m_hoodie, m_hoodie_dark, m_skin)
	forearm_l = arm_l.get_meta("forearm")
	forearm_r = arm_r.get_meta("forearm")
	hand_l = arm_l.get_meta("hand")
	hand_r = arm_r.get_meta("hand")

	# ---- Sculpted Head ----
	head_pivot = Node3D.new()
	head_pivot.position = Vector3(0, 0.67, 0.01)
	torso_pivot.add_child(head_pivot)

	# Main head sphere (vinyl-toy oversized head)
	kit.sph(head_r, skin_col, Vector3(0, 0.28, 0), head_pivot, Vector3(1.04, 0.98, 0.96), m_skin)
	# Cute ears
	for i in 2:
		var sx := -1.0 if i == 0 else 1.0
		kit.sph(0.072, skin_col.darkened(0.04), Vector3(sx * 0.345, 0.26, -0.01), head_pivot, Vector3(0.55, 1.0, 0.8), m_skin)
	# Subtle button nose
	kit.sph(0.048, skin_col.darkened(0.05), Vector3(0, 0.25, 0.325), head_pivot, Vector3(1.15, 0.85, 0.9), m_skin)

	# Messy hair fringe peeking under beanie
	for k in [Vector3(-0.18, 0.45, 0.24), Vector3(-0.07, 0.48, 0.27), Vector3(0.06, 0.47, 0.27), Vector3(0.18, 0.44, 0.23)]:
		kit.sph(0.075, hair_col, k, head_pivot, Vector3(1.15, 0.68, 0.72), m_hair)
	# Back hair tuft
	kit.sph(0.32, hair_col, Vector3(0, 0.31, -0.06), head_pivot, Vector3(1.02, 0.92, 0.92), m_hair)

	# Signature Ribbed Beanie (slightly tilted back for charm)
	var beanie := Node3D.new()
	beanie.position = Vector3(0, 0.44, -0.03)
	beanie.rotation_degrees = Vector3(-16, 0, -4)
	head_pivot.add_child(beanie)
	kit.sph(0.355, beanie_col, Vector3(0, 0.08, 0), beanie, Vector3(1.03, 0.92, 1.00), m_beanie)
	var cuff := kit.torus(0.275, 0.365, beanie_col.darkened(0.12), Vector3(0, -0.04, 0.01), beanie)
	cuff.material_override = m_beanie_cuff
	cuff.scale = Vector3(1.03, 1.15, 1.00)
	# Little beanie top crown nub
	kit.sph(0.095, beanie_col.lightened(0.06), Vector3(0, 0.38, -0.03), beanie, Vector3(1.05, 0.78, 1.05), m_beanie)

	# ---- Expressive Face ----
	face = Node3D.new()
	face.position = Vector3(0, 0.28, 0)
	head_pivot.add_child(face)

	var lid_mat := kit.clay(skin_col.darkened(0.06), 0.60)
	for i in 2:
		var sx := -1.0 if i == 0 else 1.0
		var ex := sx * eye_x
		var ey := eye_y
		var ez := eye_z

		# White sclera
		var e := kit.sph(0.088, Color(0.99, 0.99, 0.98), Vector3(ex, ey, ez), face, Vector3(1.0, 1.06, 0.44), m_white)
		eyes.append(e)

		# Pupil (sits cleanly in front of sclera)
		var p := kit.sph(0.044, ink_col, Vector3(ex, ey - 0.008, ez + 0.036), face, Vector3(1.0, 1.05, 0.32), m_ink)
		pupils.append(p)

		# Crisp specular catchlight dot on pupil
		var cl := kit.sph(0.014, Color.WHITE, Vector3(ex + 0.016, ey + 0.014, ez + 0.048), face, Vector3(1, 1, 0.3), m_catch)
		catchlights.append(cl)

		# Tired dark under-eye bag
		var bag := kit.sph(0.056, Color(0.62, 0.46, 0.48), Vector3(ex, ey - 0.095, ez + 0.010), face, Vector3(1.38, 0.30, 0.28), m_bag)
		bags.append(bag)

		# Sculpted eyelid — strictly in front of sclera & pupil (z = ez + 0.052) so it NEVER clips behind!
		var lid := Node3D.new()
		lid.position = Vector3(ex, ey + 0.095, ez + 0.052)
		face.add_child(lid)
		var cap := kit.sph(0.096, skin_col.darkened(0.06), Vector3.ZERO, lid, Vector3(1.08, 0.56, 0.22), lid_mat)
		var lash := kit.box(Vector3(0.185, 0.016, 0.016), ink_col, Vector3(0, -0.048, 0.014), lid, m_ink)
		lid.set_meta("cap", cap)
		lid.set_meta("lash", lash)
		lids.append(lid)

		# Expressive curved eyebrow
		var brow := Node3D.new()
		brow.position = Vector3(ex, ey + 0.132, ez + 0.040)
		face.add_child(brow)
		kit.capsule(0.019, 0.135, hair_col, Vector3.ZERO, brow).rotation_degrees.z = 90.0
		brow.get_child(0).material_override = m_hair
		brows.append(brow)

	# Mouth variants (all cleanly at z = 0.338)
	var mz := 0.338
	var my := -0.115
	mouth_flat = kit.box(Vector3(0.115, 0.018, 0.014), ink_col, Vector3(0, my, mz), face, m_ink)
	mouth_o = kit.sph(0.038, ink_col, Vector3(0, my - 0.005, mz), face, Vector3(0.85, 1.15, 0.28), m_ink)
	mouth_sigh = kit.sph(0.032, ink_col, Vector3(0, my - 0.008, mz), face, Vector3(1.25, 0.65, 0.25), m_ink)

	mouth_frown = Node3D.new()
	mouth_frown.position = Vector3(0, my - 0.01, mz)
	face.add_child(mouth_frown)
	var f1 := kit.box(Vector3(0.072, 0.017, 0.014), ink_col, Vector3(-0.028, 0.0, 0), mouth_frown, m_ink)
	f1.rotation_degrees.z = 16.0
	var f2 := kit.box(Vector3(0.072, 0.017, 0.014), ink_col, Vector3(0.028, 0.0, 0), mouth_frown, m_ink)
	f2.rotation_degrees.z = -16.0

	mouth_smile = Node3D.new()
	mouth_smile.position = Vector3(0, my + 0.005, mz)
	face.add_child(mouth_smile)
	var s1 := kit.box(Vector3(0.075, 0.018, 0.014), ink_col, Vector3(-0.032, 0.0, 0), mouth_smile, m_ink)
	s1.rotation_degrees.z = -18.0
	var s2 := kit.box(Vector3(0.075, 0.018, 0.014), ink_col, Vector3(0.032, 0.0, 0), mouth_smile, m_ink)
	s2.rotation_degrees.z = 18.0

	if with_shadow:
		shadow = kit.contact_shadow(0.46, Vector3(0, 0.0, 0.02), self, 0.36, Vector3(1.05, 1, 0.85))
	kit.free()
	set_expression("deadpan")

func _build_arm(sx: float, kit, m_hoodie: Material, m_cuff: Material, m_skin: Material) -> Node3D:
	var shoulder := Node3D.new()
	shoulder.position = Vector3(sx * 0.285, 0.49, 0.02)
	torso_pivot.add_child(shoulder)
	var upper: MeshInstance3D = kit.capsule(0.078, 0.30, hoodie_col, Vector3(sx * 0.04, -0.12, 0), shoulder)
	upper.material_override = m_hoodie
	upper.rotation_degrees.z = sx * 12.0

	var forearm := Node3D.new()
	forearm.position = Vector3(sx * 0.07, -0.25, 0.0)
	shoulder.add_child(forearm)
	var lower: MeshInstance3D = kit.capsule(0.072, 0.26, hoodie_col, Vector3(0, -0.11, 0.02), forearm)
	lower.material_override = m_hoodie
	var cuff: MeshInstance3D = kit.cyl(0.076, 0.045, hoodie_col.darkened(0.18), Vector3(0, -0.22, 0.025), forearm, m_cuff)

	var hand := Node3D.new()
	hand.position = Vector3(0, -0.26, 0.03)
	forearm.add_child(hand)
	kit.sph(0.072, skin_col, Vector3.ZERO, hand, Vector3(0.95, 0.90, 1.05), m_skin)
	kit.sph(0.032, skin_col, Vector3(-sx * 0.055, 0.01, 0.035), hand, Vector3(0.85, 0.9, 1.1), m_skin)

	shoulder.set_meta("forearm", forearm)
	shoulder.set_meta("hand", hand)
	return shoulder

# ---- Rig controls ----
func set_lids(l: float, r: float) -> void:
	var vals := [clampf(l, 0.0, 1.0), clampf(r, 0.0, 1.0)]
	for i in 2:
		var lid: Node3D = lids[i]
		var a: float = vals[i]
		if a <= 0.02:
			lid.visible = false
		else:
			lid.visible = true
			var sx := -1.0 if i == 0 else 1.0
			lid.position = Vector3(sx * eye_x, eye_y + lerpf(0.105, -0.005, a), eye_z + 0.052)
			var cap: MeshInstance3D = lid.get_meta("cap")
			cap.scale = Vector3(1.08, lerpf(0.28, 1.05, a), 0.22)
		# Hide catchlight if eyes are almost shut
		(catchlights[i] as MeshInstance3D).visible = a < 0.72

func look(x: float, y: float, pupil_scale := 1.0) -> void:
	for i in 2:
		var sx := -1.0 if i == 0 else 1.0
		var px := sx * eye_x + x * 0.030
		var py := eye_y - 0.006 + y * 0.026
		var p: MeshInstance3D = pupils[i]
		p.position = Vector3(px, py, eye_z + 0.036)
		p.scale = Vector3(pupil_scale, pupil_scale * 1.05, 0.32)
		var cl: MeshInstance3D = catchlights[i]
		cl.position = Vector3(px + 0.015 * pupil_scale, py + 0.015 * pupil_scale, eye_z + 0.048)
		cl.scale = Vector3.ONE * clampf(pupil_scale, 0.55, 1.15)

func set_brows(l_y: float, r_y: float, l_deg: float, r_deg: float) -> void:
	var ys := [l_y, r_y]
	var ds := [l_deg, r_deg]
	for i in 2:
		var sx := -1.0 if i == 0 else 1.0
		var b: Node3D = brows[i]
		b.position = Vector3(sx * eye_x, eye_y + 0.132 + ys[i] * 0.038, eye_z + 0.040)
		b.rotation_degrees.z = ds[i]

func set_mouth(state: String) -> void:
	mouth_flat.visible = (state == "flat")
	mouth_frown.visible = (state == "frown")
	mouth_smile.visible = (state == "smile")
	mouth_o.visible = (state == "o_shock")
	mouth_sigh.visible = (state == "sigh" or state == "sleep")

func set_expression(preset: String) -> void:
	match preset:
		"sleep":
			set_lids(0.98, 0.98)
			set_brows(-0.35, -0.35, 6.0, -6.0)
			set_mouth("sleep")
			look(0.0, -0.2, 0.9)
		"deadpan":
			set_lids(0.42, 0.30)
			set_brows(-0.20, -0.15, 2.0, -2.0)
			set_mouth("flat")
			look(0.0, 0.0, 1.0)
		"shock":
			set_lids(0.0, 0.0)
			set_brows(1.0, 1.0, 16.0, -16.0)
			set_mouth("o_shock")
			look(0.0, 0.0, 0.52)
		"panic":
			set_lids(0.0, 0.0)
			set_brows(0.85, 0.85, 22.0, -22.0)
			set_mouth("frown")
			look(0.0, 0.0, 0.56)
		"smug":
			set_lids(0.18, 0.18)
			set_brows(0.55, 0.35, -14.0, 14.0)
			set_mouth("smile")
			look(0.0, 0.05, 1.08)
		"defeated":
			set_lids(0.72, 0.65)
			set_brows(-0.55, -0.55, 18.0, -18.0)
			set_mouth("sigh")
			look(0.0, -0.45, 0.85)

func set_head_rot(deg: Vector3) -> void:
	head_pivot.rotation_degrees = deg

func set_arms(l_rot: Vector3, r_rot: Vector3, l_elbow := Vector3.ZERO, r_elbow := Vector3.ZERO) -> void:
	arm_l.rotation_degrees = l_rot
	arm_r.rotation_degrees = r_rot
	forearm_l.rotation_degrees = l_elbow
	forearm_r.rotation_degrees = r_elbow

func breathe(t: float, amp := 0.015, rate := 1.8) -> void:
	var s := sin(t * rate)
	torso_pivot.scale = Vector3(1.0 - amp * 0.4 * s, 1.0 + amp * s, 1.0 - amp * 0.4 * s)
	head_pivot.position.y = 0.67 + amp * 0.25 * s
