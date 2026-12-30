extends Node3D
# kit/volt_v2.gd — Cinema-grade stylized 3D battery creature ("Volt v2")
# Custom 3-band toon_cel.gdshader + inverted-hull ink_outline.gdshader.
# All joints hierarchically socketed. Diegetic 2% -> 1% -> 0% embedded in chest glass.

const SH_TOON := preload("res://shaders/toon_cel.gdshader")
const SH_INK  := preload("res://shaders/ink_outline.gdshader")

var root_body: Node3D
var torso: Node3D
var head_cap: Node3D

var visor_root: Node3D
var pupil_l: Node3D
var pupil_r: Node3D
var lid_l: Node3D
var lid_r: Node3D
var brow_l: Node3D
var brow_r: Node3D

var sh_near: Node3D   # -X local -> +Z world (camera-facing near arm!)
var elb_near: Node3D
var hand_near_tip: Node3D

var sh_far: Node3D    # +X local -> -Z world (far arm)
var elb_far: Node3D

var hip_l: Node3D
var hip_r: Node3D

var chest_bars: Array = []
var chest_bar_mats: Array = []
var pct_lbl: Label3D
var chest_light: OmniLight3D

var _font: Font

static func make_toon(
	col: Color,
	outline_w := 0.010,
	spec_str := 0.24,
	spec_sz := 0.96,
	rim_col := Color(1.0, 0.84, 0.56),
	rim_str := 0.45,
	amb_rim := 0.08,
	emit_col := Color(0, 0, 0),
	emit_e := 0.0
) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = SH_TOON
	m.set_shader_parameter("albedo_color", col)
	m.set_shader_parameter("shadow_tint", Color(0.18, 0.16, 0.32))
	m.set_shader_parameter("mid_tint", Color(0.64, 0.58, 0.72))
	m.set_shader_parameter("spec_strength", spec_str)
	m.set_shader_parameter("spec_size", spec_sz)
	m.set_shader_parameter("rim_color", rim_col)
	m.set_shader_parameter("rim_strength", rim_str)
	m.set_shader_parameter("rim_power", 3.2)
	m.set_shader_parameter("ambient_rim", amb_rim)
	m.set_shader_parameter("emission_color", emit_col)
	m.set_shader_parameter("emission_energy", emit_e)
	if outline_w > 0.0001:
		var ink := ShaderMaterial.new()
		ink.shader = SH_INK
		ink.set_shader_parameter("outline_color", Color(0.078, 0.071, 0.114))
		ink.set_shader_parameter("outline_width", outline_w)
		m.next_pass = ink
	return m

func _add_mesh(mesh: Mesh, mat: Material, pos: Vector3, parent: Node, rot_deg := Vector3.ZERO, scl := Vector3.ONE) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = pos
	mi.rotation_degrees = rot_deg
	mi.scale = scl
	parent.add_child(mi)
	return mi

func _sph(r: float, mat: Material, pos: Vector3, parent: Node, scl := Vector3.ONE) -> MeshInstance3D:
	var m := SphereMesh.new()
	m.radius = r
	m.height = r * 2.0
	m.radial_segments = 28
	m.rings = 16
	return _add_mesh(m, mat, pos, parent, Vector3.ZERO, scl)

func _cap(r: float, h: float, mat: Material, pos: Vector3, parent: Node, rot_deg := Vector3.ZERO) -> MeshInstance3D:
	var m := CapsuleMesh.new()
	m.radius = r
	m.height = h
	m.radial_segments = 24
	m.rings = 8
	return _add_mesh(m, mat, pos, parent, rot_deg)

func _cyl(r_top: float, r_bot: float, h: float, mat: Material, pos: Vector3, parent: Node, rot_deg := Vector3.ZERO) -> MeshInstance3D:
	var m := CylinderMesh.new()
	m.top_radius = r_top
	m.bottom_radius = r_bot
	m.height = h
	m.radial_segments = 32
	return _add_mesh(m, mat, pos, parent, rot_deg)

func _torus(r_in: float, r_out: float, mat: Material, pos: Vector3, parent: Node, rot_deg := Vector3.ZERO) -> MeshInstance3D:
	var m := TorusMesh.new()
	m.inner_radius = r_in
	m.outer_radius = r_out
	m.rings = 32
	m.ring_segments = 16
	return _add_mesh(m, mat, pos, parent, rot_deg)

func build(font: Font) -> void:
	_font = font

	# Curated stylized vinyl-toy palette (controlled specular so cel bands stay rich & crisp!)
	var m_body    := make_toon(Color(0.22, 0.28, 0.42), 0.011, 0.22, 0.965, Color(1.0, 0.84, 0.56), 0.48, 0.08)
	var m_trim    := make_toon(Color(0.58, 0.64, 0.76), 0.008, 0.35, 0.96,  Color(1.0, 0.90, 0.70), 0.45, 0.08)
	var m_chrome  := make_toon(Color(0.78, 0.83, 0.92), 0.009, 0.55, 0.965, Color(1.0, 0.92, 0.76), 0.50, 0.10)
	var m_glass   := make_toon(Color(0.05, 0.07, 0.12), 0.006, 0.65, 0.975, Color(0.55, 0.72, 1.0), 0.28, 0.04)
	var m_limb    := make_toon(Color(0.28, 0.34, 0.48), 0.008, 0.20, 0.96,  Color(1.0, 0.84, 0.56), 0.42, 0.08)
	var m_joint   := make_toon(Color(0.15, 0.18, 0.28), 0.006, 0.18, 0.95,  Color(1.0, 0.84, 0.56), 0.30, 0.06)
	var m_glove   := make_toon(Color(0.88, 0.90, 0.95), 0.008, 0.22, 0.96,  Color(1.0, 0.88, 0.66), 0.40, 0.08)
	var m_coral   := make_toon(Color(0.92, 0.32, 0.28), 0.008, 0.24, 0.96,  Color(1.0, 0.86, 0.62), 0.45, 0.08)
	var m_sole    := make_toon(Color(0.94, 0.91, 0.84), 0.007, 0.16, 0.95,  Color(1.0, 0.90, 0.72), 0.35, 0.06)
	var m_sclera  := make_toon(Color(0.98, 0.99, 1.00), 0.0,   0.0,  0.98,  Color(1, 1, 1), 0.0, 0.0, Color(0.94, 0.96, 1.0), 0.72)
	var m_pupil   := make_toon(Color(0.05, 0.07, 0.13), 0.0,   0.45, 0.97,  Color(0.6, 0.8, 1.0), 0.1, 0.0)
	var m_catch   := make_toon(Color(1.0, 1.0, 1.0),    0.0,   0.0,  0.98,  Color(1, 1, 1), 0.0, 0.0, Color(1, 1, 1), 1.4)
	var m_lid     := make_toon(Color(0.13, 0.15, 0.24), 0.005, 0.08, 0.97,  Color(0.7, 0.75, 0.95), 0.10, 0.02)
	var m_brow    := make_toon(Color(0.88, 0.91, 0.97), 0.005, 0.18, 0.96,  Color(1.0, 0.90, 0.72), 0.35, 0.06)

	root_body = Node3D.new()
	add_child(root_body)

	torso = Node3D.new()
	root_body.add_child(torso)

	# Sculpted rounded capsule battery chassis
	_cap(0.225, 0.68, m_body, Vector3(0, 0.34, 0), torso)
	_torus(0.186, 0.228, m_trim, Vector3(0, 0.56, 0), torso)
	_torus(0.186, 0.228, m_trim, Vector3(0, 0.12, 0), torso)
	_cyl(0.040, 0.046, 0.036, m_trim, Vector3(-0.22, 0.43, 0.0), torso, Vector3(0, 0, 90))
	_cyl(0.040, 0.046, 0.036, m_trim, Vector3( 0.22, 0.43, 0.0), torso, Vector3(0, 0, -90))

	# Chunky metallic positive battery terminal cap on head
	head_cap = Node3D.new()
	head_cap.position = Vector3(0, 0.67, 0)
	torso.add_child(head_cap)
	_cyl(0.102, 0.115, 0.082, m_chrome, Vector3(0, 0.034, 0), head_cap)
	_torus(0.084, 0.110, m_chrome, Vector3(0, 0.070, 0), head_cap)
	_sph(0.100, m_chrome, Vector3(0, 0.068, 0), head_cap, Vector3(1.0, 0.26, 1.0))

	# Recessed glossy dark glass visor face (angled slightly up for prone readability)
	visor_root = Node3D.new()
	visor_root.position = Vector3(0, 0.455, 0.165)
	visor_root.rotation_degrees = Vector3(-12, 0, 0)
	torso.add_child(visor_root)

	_sph(0.195, m_trim, Vector3(0, 0, -0.015), visor_root, Vector3(1.05, 0.66, 0.42))
	_sph(0.180, m_glass, Vector3(0, 0, 0.008), visor_root, Vector3(1.01, 0.60, 0.36))

	# Expressive 3D Eyes inside visor
	for side in [-1.0, 1.0]:
		var eye := Node3D.new()
		eye.position = Vector3(side * 0.068, -0.002, 0.068)
		visor_root.add_child(eye)

		_sph(0.044, m_sclera, Vector3.ZERO, eye, Vector3(0.95, 1.08, 0.34))

		var p := Node3D.new()
		p.position = Vector3(0, 0, 0.014)
		eye.add_child(p)
		_sph(0.023, m_pupil, Vector3.ZERO, p, Vector3(0.95, 1.08, 0.40))
		_sph(0.0085, m_catch, Vector3(0.009, 0.010, 0.008), p)
		if side < 0:
			pupil_l = p
		else:
			pupil_r = p

		var lid := Node3D.new()
		lid.position = Vector3(0, 0.046, 0.020)
		eye.add_child(lid)
		_cap(0.028, 0.098, m_lid, Vector3.ZERO, lid, Vector3(0, 0, 90))
		if side < 0:
			lid_l = lid
		else:
			lid_r = lid

		var br := Node3D.new()
		br.position = Vector3(side * 0.070, 0.070, 0.084)
		visor_root.add_child(br)
		_cap(0.013, 0.082, m_brow, Vector3.ZERO, br, Vector3(0, 0, 90))
		if side < 0:
			brow_l = br
		else:
			brow_r = br

	# Diegetic Chest Energy Window (lower front of torso)
	var chest := Node3D.new()
	chest.position = Vector3(0, 0.215, 0.195)
	torso.add_child(chest)
	_sph(0.118, m_trim, Vector3(0, 0, -0.012), chest, Vector3(1.12, 0.88, 0.34))
	_sph(0.104, m_glass, Vector3(0, 0, 0.004), chest, Vector3(1.06, 0.82, 0.28))

	chest_bars.clear()
	chest_bar_mats.clear()
	for i in 3:
		var bm := make_toon(Color(0.12, 0.15, 0.22), 0.0, 0.0, 0.96, Color(1, 1, 1), 0.0, 0.0, Color(0, 0, 0), 0.0)
		var bar := _cap(0.013, 0.118, bm, Vector3(0, -0.045 + i * 0.030, 0.033), chest, Vector3(0, 0, 90))
		chest_bars.append(bar)
		chest_bar_mats.append(bm)

	pct_lbl = Label3D.new()
	pct_lbl.text = "2%"
	pct_lbl.font = _font
	pct_lbl.font_size = 54
	pct_lbl.pixel_size = 0.00125
	pct_lbl.modulate = Color(1.0, 0.30, 0.34)
	pct_lbl.outline_size = 4
	pct_lbl.outline_modulate = Color(0.12, 0.02, 0.04)
	pct_lbl.shaded = false
	pct_lbl.double_sided = false
	pct_lbl.position = Vector3(0, 0.046, 0.036)
	chest.add_child(pct_lbl)

	chest_light = OmniLight3D.new()
	chest_light.light_color = Color(1.0, 0.22, 0.28)
	chest_light.light_energy = 0.35
	chest_light.omni_range = 0.75
	chest_light.position = Vector3(0, 0.0, 0.16)
	chest.add_child(chest_light)

	# Articulated Arms (socketed shoulder -> upper arm -> elbow -> forearm -> mitten hand)
	# side = -1.0 is -X local -> +Z world (NEAR camera-facing arm!)
	# side = +1.0 is +X local -> -Z world (FAR arm)
	for side in [-1.0, 1.0]:
		var sh := Node3D.new()
		sh.position = Vector3(side * 0.215, 0.40, 0.02)
		torso.add_child(sh)
		_sph(0.050, m_joint, Vector3.ZERO, sh)
		_cap(0.040, 0.230, m_limb, Vector3(0, -0.108, 0), sh)

		var elb := Node3D.new()
		elb.position = Vector3(0, -0.212, 0)
		sh.add_child(elb)
		_sph(0.040, m_joint, Vector3.ZERO, elb)
		_cap(0.036, 0.220, m_limb, Vector3(0, -0.104, 0), elb)
		_torus(0.027, 0.043, m_coral, Vector3(0, -0.190, 0), elb)
		_sph(0.054, m_glove, Vector3(0, -0.242, 0.008), elb, Vector3(0.95, 1.15, 0.78))
		_sph(0.024, m_glove, Vector3(-side * 0.038, -0.224, 0.024), elb, Vector3(0.9, 1.2, 0.9))

		if side < 0:
			sh_near = sh
			elb_near = elb
			hand_near_tip = Node3D.new()
			hand_near_tip.position = Vector3(0, -0.302, 0.008)
			elb.add_child(hand_near_tip)
		else:
			sh_far = sh
			elb_far = elb

	# Articulated Legs & Chunky Stylized Sneakers
	for side in [-1.0, 1.0]:
		var hp := Node3D.new()
		hp.position = Vector3(side * 0.105, 0.06, 0.0)
		torso.add_child(hp)
		_sph(0.048, m_joint, Vector3.ZERO, hp)
		_cap(0.044, 0.18, m_limb, Vector3(0, -0.085, 0), hp)

		var foot := Node3D.new()
		foot.position = Vector3(0, -0.175, 0.035)
		hp.add_child(foot)
		_torus(0.030, 0.048, m_sole, Vector3(0, 0.022, -0.025), foot)
		_cap(0.054, 0.17, m_coral, Vector3(0, -0.005, 0.01), foot, Vector3(90, 0, 0))
		_cap(0.056, 0.18, m_sole, Vector3(0, -0.038, 0.01), foot, Vector3(90, 0, 0))
		_sph(0.050, m_sole, Vector3(0, -0.012, 0.072), foot, Vector3(0.96, 0.78, 0.85))

		if side < 0:
			hip_l = hp
		else:
			hip_r = hp

func set_battery(pct: int, pulse: float) -> void:
	for i in 3:
		var bm: ShaderMaterial = chest_bar_mats[i]
		if i == 0 and pct > 0:
			var col := Color(1.0, 0.22, 0.28) if pct == 2 else Color(0.95, 0.16, 0.20)
			var e := (1.3 + 0.7 * pulse) if pct == 2 else (0.50 + 0.50 * pulse)
			bm.set_shader_parameter("albedo_color", col)
			bm.set_shader_parameter("emission_color", col)
			bm.set_shader_parameter("emission_energy", e)
		else:
			bm.set_shader_parameter("albedo_color", Color(0.10, 0.12, 0.19))
			bm.set_shader_parameter("emission_color", Color(0, 0, 0))
			bm.set_shader_parameter("emission_energy", 0.0)

	if pct == 2:
		pct_lbl.text = "2%"
		pct_lbl.modulate = Color(1.0, 0.34, 0.38, 0.82 + 0.18 * pulse)
		chest_light.light_energy = 0.28 + 0.18 * pulse
	elif pct == 1:
		pct_lbl.text = "1%"
		pct_lbl.modulate = Color(1.0, 0.24, 0.26, 0.55 + 0.45 * pulse)
		chest_light.light_energy = 0.14 + 0.18 * pulse
	else:
		pct_lbl.text = "0%"
		pct_lbl.modulate = Color(1.0, 0.20, 0.24, pulse)
		chest_light.light_energy = 0.08 * pulse

func set_face(look_x: float, look_y: float, lid_close: float, brow_mood: float) -> void:
	var px := clampf(look_x, -1.0, 1.0) * 0.017
	var py := clampf(look_y, -1.0, 1.0) * 0.016
	pupil_l.position = Vector3(px, py, 0.014)
	pupil_r.position = Vector3(px, py, 0.014)

	var ly := lerpf(0.056, -0.002, clampf(lid_close, 0.0, 1.0))
	var tilt := lerpf(6.0, 0.0, clampf(lid_close, 0.0, 1.0))
	if brow_mood < 0.0:
		tilt += -brow_mood * 10.0
	elif brow_mood > 0.0:
		tilt -= brow_mood * 14.0
	lid_l.position = Vector3(0, ly, 0.020)
	lid_r.position = Vector3(0, ly, 0.020)
	lid_l.rotation_degrees = Vector3(0, 0, tilt)
	lid_r.rotation_degrees = Vector3(0, 0, -tilt)

	var by := 0.072 - clampf(lid_close, 0.0, 1.0) * 0.016 - maxf(0.0, brow_mood) * 0.012
	var br_ang := brow_mood * -20.0
	brow_l.position = Vector3(-0.070, by, 0.084)
	brow_r.position = Vector3( 0.070, by, 0.084)
	brow_l.rotation_degrees = Vector3(0, 0, br_ang)
	brow_r.rotation_degrees = Vector3(0, 0, -br_ang)
