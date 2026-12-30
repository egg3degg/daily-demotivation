extends "res://kit/kit.gd"
# benchmark_v2_volt.gd — Cinema-grade stylized 3D animated short benchmark (9.50s, 285 frames @ 30fps)
# ZERO UI bars, ZERO banners, ZERO floating text. Only diegetic 2% -> 1% -> 0% on Volt's chest glass.
# 5 real cinematic camera cuts tuned for 9:16 vertical portrait framing.

const VoltV2 := preload("res://kit/volt_v2.gd")
const SH_TOON := preload("res://shaders/toon_cel.gdshader")
const SH_INK  := preload("res://shaders/ink_outline.gdshader")
const SH_CONE := preload("res://shaders/light_cone.gdshader")
const SH_VIG  := preload("res://shaders/vignette.gdshader")

const TOTAL := 9.5
const FPS := 30.0

var frame := 0
var volt: Node3D
var shadow_volt: MeshInstance3D
var shadow_hand: MeshInstance3D
var charger_plug: Node3D
var charger_led_mat: ShaderMaterial
var charger_omni: OmniLight3D
var dust_motes: Array = []
var dust_base: Array = []

# ---------------------------------------------------------------- procedural textures
func make_wood_floor_tex() -> ImageTexture:
	var W := 512
	var H := 512
	var img := Image.create(W, H, false, Image.FORMAT_RGBA8)
	var planks := 8
	var ph := H / planks
	var plank_cols := [
		Color(0.36, 0.23, 0.16),
		Color(0.41, 0.27, 0.19),
		Color(0.33, 0.21, 0.15),
		Color(0.39, 0.25, 0.18),
		Color(0.35, 0.22, 0.16),
		Color(0.42, 0.28, 0.20),
		Color(0.34, 0.22, 0.15),
		Color(0.38, 0.25, 0.17),
	]
	var joints := [110, 340, 210, 440, 75, 290, 165, 395]
	for y in H:
		var pi: int = y / ph
		var py: int = y % ph
		var base: Color = plank_cols[pi % plank_cols.size()]
		var jx: int = joints[pi % joints.size()]
		for x in W:
			var c := base
			var g1 := sin(float(y) * 0.65 + sin(float(x) * 0.025 + float(pi) * 1.9) * 3.2) * 0.028
			var g2 := sin(float(y) * 1.85 + float(x) * 0.012 + float(pi) * 4.1) * 0.014
			c.r = clampf(c.r + g1 + g2, 0.0, 1.0)
			c.g = clampf(c.g + (g1 + g2) * 0.72, 0.0, 1.0)
			c.b = clampf(c.b + (g1 + g2) * 0.48, 0.0, 1.0)
			if py <= 2 or py >= ph - 1 or abs(x - jx) <= 1:
				c = Color(0.09, 0.06, 0.05)
			elif py == 3:
				c = c.lightened(0.08)
			img.set_pixel(x, y, c)
	return ImageTexture.create_from_image(img)

func make_contact_shadow_tex() -> ImageTexture:
	var S := 128
	var img := Image.create(S, S, false, Image.FORMAT_RGBA8)
	var half := float(S) * 0.5
	for y in S:
		for x in S:
			var dx := (float(x) - half) / half
			var dy := (float(y) - half) / half
			var d := sqrt(dx * dx + dy * dy)
			var a := clampf(1.0 - smoothstep(0.15, 0.98, d), 0.0, 1.0)
			a = a * a * 0.60
			img.set_pixel(x, y, Color(0.04, 0.03, 0.08, a))
	return ImageTexture.create_from_image(img)

func make_toon_mat(
	col: Color,
	outline_w := 0.009,
	spec_str := 0.25,
	rim_col := Color(1.0, 0.86, 0.60),
	rim_str := 0.45,
	amb_rim := 0.06,
	tex: Texture2D = null,
	uv_scale := Vector2.ONE,
	emit_col := Color(0, 0, 0),
	emit_e := 0.0
) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = SH_TOON
	m.set_shader_parameter("albedo_color", col)
	m.set_shader_parameter("shadow_tint", Color(0.18, 0.16, 0.32))
	m.set_shader_parameter("mid_tint", Color(0.64, 0.58, 0.72))
	m.set_shader_parameter("spec_strength", spec_str)
	m.set_shader_parameter("spec_size", 0.96)
	m.set_shader_parameter("rim_color", rim_col)
	m.set_shader_parameter("rim_strength", rim_str)
	m.set_shader_parameter("rim_power", 3.2)
	m.set_shader_parameter("ambient_rim", amb_rim)
	m.set_shader_parameter("emission_color", emit_col)
	m.set_shader_parameter("emission_energy", emit_e)
	if tex:
		m.set_shader_parameter("use_tex", true)
		m.set_shader_parameter("albedo_tex", tex)
		m.set_shader_parameter("uv_scale", uv_scale)
	if outline_w > 0.0001:
		var ink := ShaderMaterial.new()
		ink.shader = SH_INK
		ink.set_shader_parameter("outline_color", Color(0.078, 0.071, 0.114))
		ink.set_shader_parameter("outline_width", outline_w)
		m.next_pass = ink
	return m

func make_contact_disc(sz: Vector2, pos: Vector3, tex: ImageTexture) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = sz
	mi.mesh = pm
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_texture = tex
	m.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	mi.material_override = m
	mi.position = pos
	add_child(mi)
	return mi

func step_hit(t: float, t0: float) -> float:
	if t < t0: return 0.0
	var d := t - t0
	return exp(-d * 9.0) * (1.0 if d < 0.07 else 1.0)

func _ready() -> void:
	load_kit_fonts()
	build_cinema_world()
	build_bedroom_set()
	build_volt()
	build_vignette()
	make_camera()
	update_scene(0.0)

func build_cinema_world() -> void:
	var we := WorldEnvironment.new()
	env = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.06, 0.07, 0.13)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.24, 0.27, 0.44)
	env.ambient_light_energy = 0.48
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 1.02
	env.tonemap_white = 4.5
	we.environment = env
	add_child(we)

	# Cool midnight moonlight fill from back-left
	var moon := DirectionalLight3D.new()
	moon.rotation_degrees = Vector3(-36, 138, 0)
	moon.light_color = Color(0.54, 0.68, 1.0)
	moon.light_energy = 0.62
	moon.shadow_enabled = false
	add_child(moon)

	# Warm bedside key light from front-right (soft, non-clipping)
	var key := DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-44, -36, 0)
	key.light_color = Color(1.0, 0.85, 0.62)
	key.light_energy = 0.72
	key.shadow_enabled = true
	key.shadow_blur = 2.5
	key.directional_shadow_max_distance = 12.0
	add_child(key)

	# Hero Holy-Grail golden SpotLight3D beaming onto the USB-C charger plug!
	var spot := SpotLight3D.new()
	spot.position = Vector3(0.90, 1.95, 0.34)
	spot.light_color = Color(1.0, 0.78, 0.42)
	spot.light_energy = 3.25
	spot.spot_range = 5.5
	spot.spot_angle = 26.0
	spot.spot_angle_attenuation = 1.45
	spot.shadow_enabled = true
	spot.shadow_blur = 2.0
	add_child(spot)
	spot.look_at(Vector3(0.38, 0.04, 0.06), Vector3.UP)

	# Soft warm fill near Volt's face for Shot 1 & Shot 4
	var bounce := OmniLight3D.new()
	bounce.light_color = Color(1.0, 0.78, 0.56)
	bounce.light_energy = 0.45
	bounce.omni_range = 2.5
	bounce.position = Vector3(-0.05, 0.55, 0.90)
	add_child(bounce)

func build_bedroom_set() -> void:
	var wood_tex := make_wood_floor_tex()
	var sh_tex := make_contact_shadow_tex()

	# 1. Procedural Walnut Wooden Floorboards (zero specular glare so amber pool looks rich!)
	var fl := MeshInstance3D.new()
	var fl_m := PlaneMesh.new()
	fl_m.size = Vector2(10.0, 8.0)
	fl.mesh = fl_m
	fl.material_override = make_toon_mat(
		Color(1.0, 1.0, 1.0), 0.0, 0.0,
		Color(1.0, 0.82, 0.55), 0.0, 0.0,
		wood_tex, Vector2(3.2, 2.8)
	)
	fl.position = Vector3(0, 0, 0)
	add_child(fl)

	# 2. Cream-Navy Midnight Bedroom Wall + Wainscot Panels + Wooden Baseboard
	var m_wall := make_toon_mat(Color(0.16, 0.20, 0.34), 0.0, 0.0, Color(0.6, 0.7, 1.0), 0.10, 0.02)
	var m_panel := make_toon_mat(Color(0.20, 0.25, 0.40), 0.004, 0.0, Color(0.7, 0.8, 1.0), 0.12, 0.02)
	var m_base := make_toon_mat(Color(0.82, 0.76, 0.66), 0.005, 0.08, Color(1.0, 0.88, 0.68), 0.20, 0.04)
	var m_trim := make_toon_mat(Color(0.90, 0.85, 0.76), 0.004, 0.10, Color(1.0, 0.90, 0.70), 0.25, 0.04)

	box(Vector3(10.0, 4.5, 0.16), Color.WHITE, Vector3(0, 2.25, -1.48), self, m_wall)
	for i in range(-3, 4):
		box(Vector3(0.95, 1.8, 0.03), Color.WHITE, Vector3(float(i) * 1.15, 1.25, -1.39), self, m_panel)
	box(Vector3(10.0, 0.20, 0.06), Color.WHITE, Vector3(0, 0.10, -1.38), self, m_base)
	var molding := MeshInstance3D.new()
	var mc := CylinderMesh.new()
	mc.top_radius = 0.022; mc.bottom_radius = 0.022; mc.height = 10.0
	molding.mesh = mc
	molding.material_override = m_trim
	molding.position = Vector3(0, 0.205, -1.36)
	molding.rotation_degrees = Vector3(0, 0, 90)
	add_child(molding)

	# 3. Cozy Crumpled Woven Rug Edge on Far Left (framing Volt on wood)
	var m_rug := make_toon_mat(Color(0.60, 0.28, 0.23), 0.008, 0.05, Color(1.0, 0.82, 0.58), 0.25, 0.05)
	var m_rug_st := make_toon_mat(Color(0.88, 0.82, 0.72), 0.005, 0.05, Color(1.0, 0.88, 0.68), 0.20, 0.04)
	var rug := Node3D.new()
	rug.position = Vector3(-1.95, 0.014, 0.08)
	rug.rotation_degrees = Vector3(0, 5, 0)
	add_child(rug)
	box(Vector3(1.80, 0.028, 2.20), Color.WHITE, Vector3(0, 0, 0), rug, m_rug)
	var rug_edge := MeshInstance3D.new()
	var rc := CapsuleMesh.new()
	rc.radius = 0.018; rc.height = 2.22
	rug_edge.mesh = rc
	rug_edge.material_override = m_rug
	rug_edge.position = Vector3(0.90, 0.002, 0)
	rug_edge.rotation_degrees = Vector3(90, 0, 0)
	rug.add_child(rug_edge)
	box(Vector3(0.08, 0.030, 2.16), Color.WHITE, Vector3(0.76, 0.001, 0), rug, m_rug_st)
	box(Vector3(0.04, 0.030, 2.16), Color.WHITE, Vector3(0.64, 0.001, 0), rug, m_rug_st)
	for ti in 16:
		var tz := -1.00 + float(ti) * (2.00 / 15.0)
		var tas := MeshInstance3D.new()
		var tc := CapsuleMesh.new()
		tc.radius = 0.008; tc.height = 0.10
		tas.mesh = tc
		tas.material_override = m_rug_st
		tas.position = Vector3(0.96, -0.003, tz)
		tas.rotation_degrees = Vector3(0, sin(float(ti) * 1.7) * 12.0, 90)
		rug.add_child(tas)

	# 4. Wall Power Outlet + Chunky White Charger Brick
	var m_plate := make_toon_mat(Color(0.92, 0.90, 0.86), 0.005, 0.20, Color(1, 0.9, 0.7), 0.25, 0.05)
	var m_brick := make_toon_mat(Color(0.95, 0.96, 0.98), 0.008, 0.35, Color(1, 0.92, 0.76), 0.40, 0.08)
	var m_slot  := make_toon_mat(Color(0.10, 0.11, 0.16), 0.0, 0.0, Color(1, 1, 1), 0.0, 0.0)
	var outlet := Node3D.new()
	outlet.position = Vector3(0.92, 0.44, -1.36)
	add_child(outlet)
	box(Vector3(0.24, 0.34, 0.035), Color.WHITE, Vector3.ZERO, outlet, m_plate)
	box(Vector3(0.08, 0.07, 0.02), Color.WHITE, Vector3(0, 0.08, 0.015), outlet, m_slot)
	var brick_m := CapsuleMesh.new()
	brick_m.radius = 0.068; brick_m.height = 0.18
	var brick := MeshInstance3D.new()
	brick.mesh = brick_m
	brick.material_override = m_brick
	brick.position = Vector3(0, -0.05, 0.08)
	brick.rotation_degrees = Vector3(90, 0, 0)
	outlet.add_child(brick)
	var brick_led_m := make_toon_mat(Color(0.18, 1.0, 0.62), 0.0, 0.0, Color(1, 1, 1), 0.0, 0.0, null, Vector2.ONE, Color(0.18, 1.0, 0.62), 1.6)
	var bled := MeshInstance3D.new()
	var bs := SphereMesh.new(); bs.radius = 0.014; bs.height = 0.028
	bled.mesh = bs; bled.material_override = brick_led_m
	bled.position = Vector3(0, -0.01, 0.168)
	outlet.add_child(bled)

	# 5. Curved 3D Braided Cable snaking organically from wall outlet to floor USB-C plug at (0.56, 0.042, 0.06)
	var m_cable := make_toon_mat(Color(0.86, 0.88, 0.92), 0.006, 0.20, Color(1.0, 0.88, 0.65), 0.40, 0.08)
	var ctrl := [
		Vector3(0.92, 0.39, -1.24),
		Vector3(0.92, 0.35, -1.16),
		Vector3(0.92, 0.16, -1.02),
		Vector3(0.90, 0.026, -0.78),
		Vector3(0.86, 0.022, -0.40),
		Vector3(0.82, 0.022, -0.08),
		Vector3(0.64, 0.022,  0.06),
		Vector3(0.46, 0.036,  0.06),
		Vector3(0.38, 0.040,  0.06),
	]
	var sampled: Array = []
	var steps_per_seg := 6
	for i in range(1, ctrl.size() - 2):
		var p0: Vector3 = ctrl[i - 1]
		var p1: Vector3 = ctrl[i]
		var p2: Vector3 = ctrl[i + 1]
		var p3: Vector3 = ctrl[i + 2]
		for s in steps_per_seg:
			var u := float(s) / float(steps_per_seg)
			var u2 := u * u
			var u3 := u2 * u
			var pt: Vector3 = 0.5 * (
				(2.0 * p1) +
				(-p0 + p2) * u +
				(2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * u2 +
				(-p0 + 3.0 * p1 - 3.0 * p2 + p3) * u3
			)
			pt.y = maxf(pt.y, 0.018)
			sampled.append(pt)
	sampled.append(ctrl[ctrl.size() - 2])

	for i in sampled.size() - 1:
		var a: Vector3 = sampled[i]
		var b: Vector3 = sampled[i + 1]
		var seg_len := a.distance_to(b)
		if seg_len < 0.001:
			continue
		var mid := (a + b) * 0.5
		var seg_mi := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = 0.016; cm.bottom_radius = 0.016; cm.height = seg_len + 0.012
		cm.radial_segments = 12
		seg_mi.mesh = cm
		seg_mi.material_override = m_cable
		add_child(seg_mi)
		seg_mi.look_at_from_position(mid, b, Vector3.UP)
		seg_mi.rotate_object_local(Vector3.RIGHT, PI * 0.5)

	# 6. Sleek Glowing USB-C Plug Tip resting on the wooden floorboards (x = 0.56, metal tip at x = 0.44!)
	charger_plug = Node3D.new()
	charger_plug.position = Vector3(0.38, 0.044, 0.06)
	charger_plug.rotation_degrees = Vector3(0, -4, 0)
	add_child(charger_plug)

	var m_plug := make_toon_mat(Color(0.95, 0.96, 0.99), 0.008, 0.45, Color(1.0, 0.90, 0.66), 0.55, 0.10)
	var m_metal := make_toon_mat(Color(0.76, 0.80, 0.88), 0.006, 0.65, Color(1.0, 0.95, 0.80), 0.60, 0.12)
	charger_led_mat = make_toon_mat(
		Color(0.18, 1.0, 0.62), 0.0, 0.1,
		Color(0.3, 1.0, 0.7), 0.4, 0.0,
		null, Vector2.ONE,
		Color(0.16, 1.0, 0.58), 2.0
	)

	var col_mi := MeshInstance3D.new()
	var col_c := CylinderMesh.new(); col_c.top_radius = 0.022; col_c.bottom_radius = 0.032; col_c.height = 0.058
	col_mi.mesh = col_c; col_mi.material_override = m_cable
	col_mi.position = Vector3(0.092, 0, 0); col_mi.rotation_degrees = Vector3(0, 0, 90)
	charger_plug.add_child(col_mi)

	var body_mi := MeshInstance3D.new()
	var body_c := CapsuleMesh.new(); body_c.radius = 0.044; body_c.height = 0.165
	body_mi.mesh = body_c; body_mi.material_override = m_plug
	body_mi.position = Vector3(0.0, 0, 0); body_mi.rotation_degrees = Vector3(0, 0, 90)
	body_mi.scale = Vector3(0.80, 1.0, 1.08)
	charger_plug.add_child(body_mi)

	var led_mi := MeshInstance3D.new()
	var led_t := TorusMesh.new(); led_t.inner_radius = 0.034; led_t.outer_radius = 0.048
	led_mi.mesh = led_t; led_mi.material_override = charger_led_mat
	led_mi.position = Vector3(-0.052, 0, 0); led_mi.rotation_degrees = Vector3(0, 0, 90)
	led_mi.scale = Vector3(0.82, 1.0, 1.06)
	charger_plug.add_child(led_mi)

	var tip_mi := MeshInstance3D.new()
	var tip_c := CapsuleMesh.new(); tip_c.radius = 0.024; tip_c.height = 0.090
	tip_mi.mesh = tip_c; tip_mi.material_override = m_metal
	tip_mi.position = Vector3(-0.096, 0, 0); tip_mi.rotation_degrees = Vector3(0, 0, 90)
	tip_mi.scale = Vector3(0.64, 1.0, 1.15)
	charger_plug.add_child(tip_mi)

	charger_omni = OmniLight3D.new()
	charger_omni.light_color = Color(0.18, 1.0, 0.60)
	charger_omni.light_energy = 0.72
	charger_omni.omni_range = 0.65
	charger_omni.position = Vector3(-0.05, 0.08, 0.0)
	charger_plug.add_child(charger_omni)

	make_contact_disc(Vector2(0.36, 0.22), Vector3(0.38, 0.003, 0.06), sh_tex)

	# 7. Translucent Volumetric Golden Light Cone + 28 Drifting Warm Dust Motes
	var cone_mi := MeshInstance3D.new()
	var cone_c := CylinderMesh.new()
	cone_c.top_radius = 0.14; cone_c.bottom_radius = 0.62; cone_c.height = 2.05
	cone_c.cap_top = false; cone_c.cap_bottom = false
	cone_mi.mesh = cone_c
	var cone_mat := ShaderMaterial.new()
	cone_mat.shader = SH_CONE
	cone_mat.set_shader_parameter("cone_color", Color(1.0, 0.80, 0.42))
	cone_mat.set_shader_parameter("intensity", 0.26)
	cone_mi.material_override = cone_mat
	cone_mi.position = Vector3(0.64, 0.95, 0.20)
	cone_mi.rotation_degrees = Vector3(8, 0, -14)
	add_child(cone_mi)

	var m_dust := StandardMaterial3D.new()
	m_dust.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m_dust.albedo_color = Color(1.0, 0.88, 0.58)
	m_dust.emission_enabled = true
	m_dust.emission = Color(1.0, 0.84, 0.48)
	m_dust.emission_energy_multiplier = 1.5
	var d_sph := SphereMesh.new(); d_sph.radius = 0.0075; d_sph.height = 0.015
	dust_motes.clear()
	dust_base.clear()
	for di in 28:
		var ang := float(di) * 2.39996
		var rad := 0.08 + fmod(float(di) * 0.137, 0.42)
		var hy := 0.14 + fmod(float(di) * 0.213, 1.35)
		var bp := Vector3(0.38 + cos(ang) * rad + hy * 0.22, hy, 0.06 + sin(ang) * rad + hy * 0.12)
		var dm := MeshInstance3D.new()
		dm.mesh = d_sph
		dm.material_override = m_dust
		dm.position = bp
		add_child(dm)
		dust_motes.append(dm)
		dust_base.append(bp)

	shadow_volt = make_contact_disc(Vector2(0.95, 0.62), Vector3(-0.72, 0.003, 0.08), sh_tex)
	shadow_hand = make_contact_disc(Vector2(0.24, 0.20), Vector3(-0.10, 0.004, 0.14), sh_tex)

func build_volt() -> void:
	volt = VoltV2.new()
	volt.build(font_black)
	# Facing +X toward the charger, angled 12 deg toward front +Z camera for clean 3/4 view
	volt.rotation_degrees = Vector3(0, 78, 0)
	add_child(volt)

func build_vignette() -> void:
	# Subtle theatrical radial film vignette ONLY (zero UI bars, zero banners, zero text)
	var cl := CanvasLayer.new()
	add_child(cl)
	var cr := ColorRect.new()
	cr.set_anchors_preset(Control.PRESET_FULL_RECT)
	cr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var vm := ShaderMaterial.new()
	vm.shader = SH_VIG
	vm.set_shader_parameter("strength", 0.42)
	vm.set_shader_parameter("softness", 0.56)
	vm.set_shader_parameter("tint", Color(0.03, 0.03, 0.08))
	cr.material = vm
	cl.add_child(cr)

# ---------------------------------------------------------------- animation & 5 camera cuts
func update_scene(t: float) -> void:
	# 1. Ambient drifting dust motes & peaceful pulsing emerald charger LED
	var led_pulse := 0.55 + 0.45 * sin(t * 3.8)
	charger_led_mat.set_shader_parameter("emission_energy", 1.4 + 1.1 * led_pulse)
	charger_omni.light_energy = 0.55 + 0.40 * led_pulse
	for i in dust_motes.size():
		var bp: Vector3 = dust_base[i]
		var fi := float(i)
		dust_motes[i].position = bp + Vector3(
			sin(t * 0.65 + fi * 1.3) * 0.035,
			sin(t * 0.45 + fi * 0.9) * 0.045 + t * 0.012,
			cos(t * 0.55 + fi * 1.1) * 0.030
		)

	# 2. Volt's Physical Acting
	# Shot 3 weighted crawl: reach forward -> plant hands -> strain/tremor -> heavy lurch -> drop back down exhausted.
	# Shot 4: eyes give up -> arms buckle outward -> torso pitches face-down with accelerating fall ->
	#         SLAM at 6.98s (contact squash + damped bounce) -> sprawled, identical to Shot 5's first frame.
	var base_x := -0.82
	var crawl_dx := 0.0
	var body_y := 0.145
	var torso_pitch := 32.0   # propped weakly on his arms, facing +X
	var torso_roll := 0.0
	var sq := Vector3.ONE

	var breath := sin(t * 2.55)
	if t < 6.62:
		sq = Vector3(1.0 - breath * 0.032, 1.0 + breath * 0.038, 1.0 - breath * 0.025)
		torso_pitch += breath * -2.0

	# Resting slumped pose (arms tucked so they never block chest 2% or the visor)
	var sh_near_rot := Vector3(-42, 0, -24)
	var elb_near_rot := Vector3(-52, 0, 0)
	var sh_far_rot := Vector3(-48, 0, 22)
	var elb_far_rot := Vector3(-48, 0, 0)

	var look_x := 0.12
	var look_y := -0.18
	var lid_close := 0.46 + maxf(0.0, -breath) * 0.07
	var brow_mood := -0.55

	# Shot 2 (1.80-3.60s): eyes lift toward the golden charger
	if t >= 1.80 and t < 3.60:
		var u2 := ease_io(seg(t, 1.90, 2.50))
		look_x = lerpf(0.12, 0.55, u2)
		look_y = lerpf(-0.18, 0.08, u2)
		lid_close = lerpf(0.46, 0.28, u2)

	# ---------------- Shot 3 (3.60-5.50s): weighted crawl ----------------
	if t >= 3.60:
		# A. anticipation: curls back, gathers himself
		var u_ant := ease_io(seg(t, 3.62, 3.98))
		# B. near hand reaches forward toward the charger
		var u_reach := ease_out(seg(t, 3.95, 4.30))
		# C. both hands plant firmly on the floorboards (weight drops onto them)
		var u_plant := ease_out(seg(t, 4.30, 4.46))
		# D. strain/tense with a tiny tremor, body held up on the arms
		var u_strain := ease_io(seg(t, 4.44, 4.62))
		var tremor := sin(t * 41.0) * seg(t, 4.46, 4.56) * (1.0 - seg(t, 4.78, 4.86))
		# E. one heavy, gritty lurch: slow to start (ease-in), dragged, abrupt stop
		var u_lurch := ease_in(seg(t, 4.62, 4.98))
		var lurch_stop := spring(t, 4.98, 11.0, 9.0)
		# F. drops back down exhausted
		var u_drop := ease_in(seg(t, 5.04, 5.26))
		var drop_settle := spring(t, 5.26, 9.0, 8.0)

		var held := u_strain * (1.0 - u_drop)          # body up on arms during strain + lurch
		var planted := u_plant * (1.0 - 0.0)

		crawl_dx = -0.035 * u_ant * (1.0 - u_lurch) + 0.165 * u_lurch + 0.012 * lurch_stop

		# squash: anticipation compresses, strain lifts, lurch stretches along travel, drop squashes wide
		var ant_only := u_ant * (1.0 - u_reach)
		sq.x += 0.09 * ant_only - 0.05 * held + 0.06 * sin(PI * u_lurch) + 0.07 * u_drop - 0.03 * drop_settle
		sq.y += -0.10 * ant_only + 0.06 * held - 0.05 * sin(PI * u_lurch) - 0.08 * u_drop + 0.035 * drop_settle
		sq.z += 0.07 * ant_only - 0.03 * held + 0.05 * u_drop - 0.02 * drop_settle
		sq.x += tremor * 0.004
		sq.y -= tremor * 0.004

		torso_pitch = 32.0 - 7.0 * ant_only - 9.0 * held + 5.0 * u_lurch * (1.0 - u_drop) + 6.0 * u_drop + lurch_stop * 2.5
		body_y = 0.145 - 0.012 * ant_only - 0.010 * u_plant * (1.0 - u_strain) + 0.030 * held - 0.030 * u_drop - absf(drop_settle) * 0.010

		# Far arm: braces, plants, pushes during the lurch
		sh_far_rot = Vector3(lerpf(-48, -30, u_ant) - 10.0 * planted - 22.0 * u_lurch + 14.0 * u_drop, 0, 22)
		elb_far_rot = Vector3(lerpf(-48, -76, u_ant) + 18.0 * planted + 16.0 * u_lurch - 26.0 * u_drop, 0, 0)

		# Near arm: reach forward -> plant -> strain -> drags back under the body during the lurch -> slumps
		var near_sh_x := lerpf(-42, -104, u_reach)
		near_sh_x = lerpf(near_sh_x, -96, u_plant)
		near_sh_x = lerpf(near_sh_x, -58, u_lurch)       # hand stays planted while torso drags over it
		near_sh_x = lerpf(near_sh_x, -46, u_drop)
		var near_el_x := lerpf(-52, -14, u_reach)
		near_el_x = lerpf(near_el_x, -22, u_plant)
		near_el_x = lerpf(near_el_x, -58, u_lurch)
		near_el_x = lerpf(near_el_x, -50, u_drop)
		sh_near_rot = Vector3(near_sh_x + tremor * 1.6, 0, lerpf(-24, -12, u_reach))
		elb_near_rot = Vector3(near_el_x - tremor * 0.8, 0, 0)

		# Face: effort during strain/lurch, exhausted after the drop
		look_x = 0.65
		look_y = 0.08
		brow_mood = lerpf(-0.55, 0.9, maxf(u_ant, u_strain)) * (1.0 - u_drop) + (-0.7) * u_drop
		lid_close = lerpf(0.30, 0.40, u_strain) + 0.12 * u_drop
	# Shot 3 end pose (held through Shot 4 until the collapse):
	#   crawl_dx 0.165, torso_pitch ~38, sh_near (-46,-50 tucked), sh_far (-44,-58)

	# ---------------- Shot 4 (5.50-7.35s): give up -> buckle -> SLAM ----------------
	if t >= 5.50:
		if t < 5.92:
			var u := ease_io(seg(t, 5.55, 5.84))
			look_x = lerpf(0.45, 0.92, u)
			look_y = 0.08
			lid_close = lerpf(0.52, 0.48, u)
			brow_mood = -0.45
		elif t < 6.22:
			var u := ease_io(seg(t, 5.92, 6.16))
			look_x = lerpf(0.92, -0.08, u)
			look_y = lerpf(0.08, -0.90, u)
			lid_close = lerpf(0.48, 0.70, u)
			brow_mood = lerpf(-0.45, -0.80, u)
		else:
			var u_shut := ease_io(seg(t, 6.20, 6.48))
			look_x = -0.08
			look_y = -0.90
			lid_close = lerpf(0.70, 1.00, u_shut)
			brow_mood = lerpf(-0.80, -0.15, u_shut)

		if t >= 6.56:
			# Arms buckle outward (ease-in: support fails slowly, then gives)
			var u_buckle := ease_in(seg(t, 6.56, 6.80))
			# Torso pitches face-down with clear downward acceleration (cubic ease-in), impact at 6.98
			var u_fall := pow(seg(t, 6.66, 6.98), 3.0)
			var hit := step_hit(t, 6.98)
			var bounce := spring(t, 6.98, 7.0, 7.0)
			var after := seg(t, 6.98, 7.30)

			# buckle: arms splay out sideways and fold, body dips as support goes
			sh_near_rot = Vector3(lerpf(-46, -34, u_buckle), 0, lerpf(-24, -62, u_buckle))
			elb_near_rot = Vector3(lerpf(-50, -84, u_buckle), 0, 0)
			sh_far_rot = Vector3(lerpf(-44, -32, u_buckle), 0, lerpf(22, 60, u_buckle))
			elb_far_rot = Vector3(lerpf(-58, -86, u_buckle), 0, 0)
			body_y = 0.133 - 0.030 * u_buckle * (1.0 - u_fall)
			torso_pitch = 38.0 + 4.0 * u_buckle * (1.0 - u_fall)

			# fall: pitch accelerates to face-down; arms flop outward/forward and land sprawled
			torso_pitch = lerpf(torso_pitch, 84.0, u_fall)
			# roll toward camera so the chest glass (0%) stays readable after he lands
			torso_roll = lerpf(0.0, -34.0, ease_io(seg(t, 6.70, 7.02)))
			body_y = lerpf(body_y, 0.205, u_fall) + bounce * 0.020
			sh_near_rot = Vector3(lerpf(sh_near_rot.x, -174, u_fall), 0, lerpf(sh_near_rot.z, -4, u_fall))
			elb_near_rot = Vector3(lerpf(elb_near_rot.x, -2, u_fall), 0, 0)
			sh_far_rot = Vector3(lerpf(sh_far_rot.x, -18, ease_out(seg(t, 6.74, 7.06))), 0, lerpf(sh_far_rot.z, 24, u_fall))
			elb_far_rot = Vector3(lerpf(elb_far_rot.x, -14, ease_out(seg(t, 6.74, 7.06))), 0, 0)

			# contact squash at impact + tiny damped bounce settle
			var q := hit + maxf(0.0, bounce) * 0.55
			sq = Vector3(1.0 + 0.17 * q + 0.03 * u_fall, 1.0 - 0.20 * q - 0.03 * u_fall, 1.0 + 0.14 * q + 0.02 * u_fall)
			sq.y -= bounce * 0.03 * (1.0 - after * 0.0)

	var hip_rot := clampf(90.0 - torso_pitch, 7.0, 72.0)

	volt.position = Vector3(base_x + crawl_dx, 0.0, 0.08)
	volt.root_body.position = Vector3(0, body_y, 0)
	volt.torso.rotation_degrees = Vector3(torso_pitch, 0, torso_roll)
	volt.torso.scale = sq
	volt.sh_near.rotation_degrees = sh_near_rot
	volt.elb_near.rotation_degrees = elb_near_rot
	volt.sh_far.rotation_degrees = sh_far_rot
	volt.elb_far.rotation_degrees = elb_far_rot
	volt.hip_l.rotation_degrees = Vector3(hip_rot, 0, -7)
	volt.hip_r.rotation_degrees = Vector3(hip_rot, 0,  7)
	volt.set_face(look_x, look_y, lid_close, brow_mood)

	shadow_volt.position = Vector3(volt.position.x + 0.15, 0.003, 0.08)
	var hand_wp: Vector3 = volt.hand_near_tip.global_position
	shadow_hand.position = Vector3(hand_wp.x, 0.004, hand_wp.z)

	# 3. Diegetic Chest Battery State: 2% -> 1% at 5.05s -> bright 0% (6.60-7.02) -> dims to off
	if t < 5.05:
		var pulse := 0.5 + 0.5 * sin(t * 7.5)
		volt.set_battery(2, pulse)
	elif t < 6.44:
		var pulse := 0.4 + 0.6 * sin(t * 11.0)
		volt.set_battery(1, pulse)
	elif t < 6.88:
		volt.set_battery(0, 1.0)
	else:
		var fade := 1.0 - ease_io(seg(t, 6.88, 7.16))
		volt.set_battery(0, fade)

	# 4. Five Real Cinematic Camera Cuts (tuned for 1080x1920 9:16 portrait!)
	var sh_amt := spring(t, 6.98, 24.0, 11.0) * 0.020
	var shake := Vector3(sh_amt * 0.5, sh_amt, 0.0)

	if t < 1.80:
		# SHOT 1 (0.00-1.80s): Dramatic Low-Angle Close-Up right on wooden floorboards
		# Full visor + drooping eyelids + blinking red 2% chest centered cleanly!
		var u := ease_io(seg(t, 0.0, 1.80))
		var pos := lerp3(Vector3(0.55, 0.34, 1.48), Vector3(0.45, 0.31, 1.32), u)
		var tgt := lerp3(Vector3(-0.62, 0.38, 0.08), Vector3(-0.62, 0.36, 0.08), u)
		look_cam(pos, tgt, 38.0)
	elif t < 3.60:
		# SHOT 2 (1.80-3.60s): Hero Over-the-Shoulder Reveal of the Holy Grail USB-C Charger!
		# Volt's silhouetted shoulder/cap sits cleanly in lower-left foreground; golden charger glows dead-center!
		var u := ease_io(seg(t, 1.80, 3.60))
		var pos := lerp3(Vector3(-1.38, 0.68, 0.96), Vector3(-1.05, 0.54, 0.78), u)
		var tgt := lerp3(Vector3(0.32, 0.12, 0.04), Vector3(0.36, 0.09, 0.06), u)
		look_cam(pos, tgt, lerpf(38.0, 34.0, u))
	elif t < 5.60:
		# SHOT 3 (3.60-5.60s): Medium Side-Angle Acting Shot (anticipation, drag, trembling reach)
		# Shows Volt's whole body (coral sneakers to outstretched gloved hand); charger stays just off-frame right!
		var u := ease_io(seg(t, 3.60, 5.60))
		var pos := lerp3(Vector3(-0.62, 0.55, 2.55), Vector3(-0.42, 0.50, 2.38), u)
		var tgt := lerp3(Vector3(-0.64, 0.32, 0.08), Vector3(-0.44, 0.30, 0.08), u)
		look_cam(pos, tgt, 40.0)
	elif t < 7.35:
		# SHOT 4 (5.50-7.35s): ECU on the eyes while he gives up, then a smooth pull-back so the
		# arms buckling, the accelerating face-down fall and the SLAM on the floorboards are fully visible.
		var u_pull := ease_io(seg(t, 6.42, 6.92))
		var pos := lerp3(Vector3(0.76, 0.40, 0.86), Vector3(0.98, 0.50, 1.62), u_pull)
		var tgt := lerp3(Vector3(-0.40, 0.37, 0.08), Vector3(-0.30, 0.20, 0.10), u_pull)
		look_cam(pos + shake, tgt + shake * 0.4, lerpf(36.0, 38.0, u_pull))
	else:
		# SHOT 5 (7.35-9.50s): crisp cut to wide high-angle reveal (THE PUNCHLINE), 0.25s settle, then hold.
		var u := ease_out(seg(t, 7.35, 7.60))
		var pos := lerp3(Vector3(-0.22, 2.55, 1.64), Vector3(-0.22, 3.15, 2.00), u)
		var tgt := Vector3(-0.22, 0.06, -0.06)
		look_cam(pos, tgt, lerpf(43.0, 46.0, u))

func _process(_delta: float) -> void:
	var t := float(frame) / FPS
	update_scene(t)
	frame += 1
	if frame > int(round(TOTAL * FPS)):
		get_tree().quit(0)
