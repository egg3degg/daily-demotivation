extends "res://kit/kit.gd"
# godot_04_loading_life: "Expectation vs Reality" split-screen progress-bar gag.
# Top: SUNDAY, 11 PM ME. Bottom: MONDAY, 8 AM ME. Zero dialogue, procedural foley only.

const BlobRig := preload("res://kit/blob.gd")
const TOTAL := 8.6
var frame := 0

var top_blob: Node3D
var bot_blob: Node3D
var top_root: Node3D
var bot_root: Node3D
var bot_blanket: Node3D
var bot_alarm: Node3D
var checklist: Node3D
var ticks: Array = []
var bars := {}
var hud: CanvasLayer
var lbl := {}
var sparkle: Node3D
var divider: ColorRect

const TOP_Y := 2.75

func _ready() -> void:
	load_kit_fonts()
	build_world(Color(0.07, 0.07, 0.10), Color(0.55, 0.58, 0.70), 0.42, 0.95)
	build_light_rig(Color(1.0, 0.88, 0.72), 1.25, Vector3(-40, -30, 0), Color(0.60, 0.74, 1.0), 0.85, Vector3(-15, 150, 0), Color(1.0, 0.84, 0.72), 0.35)
	build_top()
	build_bottom()
	build_hud()
	build_series_tag("DDD // BLOB", Color(0.95, 0.95, 0.98, 0.55))
	make_camera()
	update_scene(0.0)

# ------------------------------------------------------------------ sets
func mk_view(y: float) -> SubViewport:
	var vp := SubViewport.new()
	vp.size = Vector2i(1080, 953)
	vp.own_world_3d = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vp.msaa_3d = Viewport.MSAA_4X
	add_child(vp)
	var tr := TextureRect.new()
	tr.texture = vp.get_texture()
	tr.position = Vector2(0, y)
	tr.size = Vector2(1080, 953)
	views_layer.add_child(tr)
	return vp

var views_layer: CanvasLayer
var cam_top: Camera3D
var cam_bot: Camera3D

func env_for(vp: SubViewport, bg: Color, amb: Color, amb_e: float) -> void:
	var we := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = bg
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = amb
	e.ambient_light_energy = amb_e
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.tonemap_exposure = 0.95
	we.environment = e
	vp.add_child(we)

func rig_for(vp: SubViewport, key_col: Color, key_e: float, rim_col: Color, rim_e: float) -> void:
	var key := DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-40, -30, 0)
	key.light_color = key_col; key.light_energy = key_e
	key.shadow_enabled = true; key.shadow_blur = 2.0
	vp.add_child(key)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-15, 150, 0)
	rim.light_color = rim_col; rim.light_energy = rim_e
	vp.add_child(rim)
	var b := DirectionalLight3D.new()
	b.rotation_degrees = Vector3(38, 20, 0)
	b.light_color = Color(1.0, 0.84, 0.72); b.light_energy = 0.35
	vp.add_child(b)

func build_top() -> void:
	views_layer = CanvasLayer.new(); views_layer.layer = 0; add_child(views_layer)
	var vp := mk_view(0)
	env_for(vp, Color(0.30, 0.22, 0.26), Color(0.70, 0.60, 0.62), 0.5)
	rig_for(vp, Color(1.0, 0.86, 0.68), 1.3, Color(0.65, 0.76, 1.0), 0.7)
	top_root = Node3D.new(); vp.add_child(top_root)
	cam_top = Camera3D.new(); cam_top.near = 0.05; vp.add_child(cam_top); cam_top.current = true
	# warm evening wall + floor
	box(Vector3(9, 4.2, 0.1), Color(0.36, 0.27, 0.30), Vector3(0, 1.6, -1.6), top_root)
	box(Vector3(9, 0.1, 5), Color(0.42, 0.31, 0.24), Vector3(0, -0.05, 0.4), top_root)
	# desk
	box(Vector3(2.9, 0.08, 0.7), Color(0.62, 0.45, 0.32), Vector3(0.1, 0.66, -0.55), top_root)
	box(Vector3(2.9, 0.58, 0.06), Color(0.50, 0.36, 0.25), Vector3(0.1, 0.33, -0.86), top_root)
	# checklist board standing on desk, left
	checklist = Node3D.new(); checklist.position = Vector3(-1.22, 0.62, -0.50)
	checklist.scale = Vector3(1.0, 1.0, 1.0); top_root.add_child(checklist)
	box(Vector3(0.78, 0.98, 0.04), Color(0.96, 0.95, 0.90), Vector3(0, 0.49, 0), checklist)
	box(Vector3(0.30, 0.08, 0.05), Color(0.55, 0.57, 0.62), Vector3(0, 0.98, 0.01), checklist)
	label3d("MONDAY", 70, C_INK, Vector3(0, 0.82, 0.03), checklist, font_black)
	var items := ["GYM 6 AM", "MEAL PREP", "SLEEP 10"]
	for i in 3:
		var y := 0.60 - i * 0.22
		box(Vector3(0.10, 0.10, 0.01), Color(0.75, 0.75, 0.78), Vector3(-0.27, y, 0.025), checklist)
		label3d(items[i], 46, C_INK, Vector3(0.07, y, 0.03), checklist, font_bold)
		var tick := Node3D.new(); tick.position = Vector3(-0.27, y, 0.035); checklist.add_child(tick)
		var a := box(Vector3(0.06, 0.022, 0.01), Color(0.20, 0.62, 0.32), Vector3(-0.015, -0.012, 0), tick, unshaded(Color(0.18, 0.62, 0.32)))
		a.rotation_degrees.z = -45
		var b := box(Vector3(0.11, 0.022, 0.01), Color(0.20, 0.62, 0.32), Vector3(0.03, 0.012, 0), tick, unshaded(Color(0.18, 0.62, 0.32)))
		b.rotation_degrees.z = 55
		tick.visible = false
		ticks.append(tick)
	# lamp right
	cyl(0.12, 0.03, Color(0.25, 0.25, 0.28), Vector3(1.25, 0.72, -0.55), top_root)
	cyl(0.02, 0.42, Color(0.25, 0.25, 0.28), Vector3(1.25, 0.93, -0.55), top_root)
	var shade := cyl(0.16, 0.18, Color(0.95, 0.78, 0.45), Vector3(1.25, 1.19, -0.55), top_root, glow_mat(Color(1.0, 0.82, 0.50), 0.7))
	var lamp := OmniLight3D.new(); lamp.light_color = Color(1.0, 0.80, 0.55); lamp.light_energy = 1.6; lamp.omni_range = 3.0
	lamp.position = Vector3(1.2, 1.3, 0.2); top_root.add_child(lamp)
	# mug
	cyl(0.07, 0.14, Color(0.92, 0.90, 0.86), Vector3(0.85, 0.77, -0.45), top_root)
	# blob behind desk
	top_blob = BlobRig.new(); top_blob.position = Vector3(0.12, 0.0, 0.05); top_root.add_child(top_blob)
	top_blob.build(C_BLOB, 0.56, true, true)
	# sparkle near the confident blob
	sparkle = Node3D.new(); top_root.add_child(sparkle)
	for i in 3:
		var s := box(Vector3(0.05, 0.05, 0.01), Color(1.0, 0.92, 0.55), Vector3(0.85 + i * 0.12, 1.35 + (i % 2) * 0.14, 0.1), sparkle, unshaded(Color(1.0, 0.90, 0.50)))
		s.rotation_degrees.z = 45

func build_bottom() -> void:
	var vp := mk_view(967)
	env_for(vp, Color(0.10, 0.11, 0.18), Color(0.50, 0.56, 0.75), 0.42)
	rig_for(vp, Color(0.80, 0.86, 1.0), 1.05, Color(0.62, 0.74, 1.0), 0.9)
	bot_root = Node3D.new(); vp.add_child(bot_root)
	cam_bot = Camera3D.new(); cam_bot.near = 0.05; vp.add_child(cam_bot); cam_bot.current = true
	box(Vector3(9, 4.2, 0.1), Color(0.15, 0.17, 0.26), Vector3(0, 1.6, -1.6), bot_root)
	box(Vector3(9, 0.1, 5), Color(0.20, 0.17, 0.16), Vector3(0, -0.05, 0.4), bot_root)
	# cold morning window light patch on wall
	box(Vector3(1.1, 1.3, 0.03), Color(0.30, 0.36, 0.52), Vector3(-1.25, 1.95, -1.53), bot_root)
	box(Vector3(0.04, 1.3, 0.04), Color(0.10, 0.10, 0.14), Vector3(-1.25, 1.95, -1.50), bot_root)
	box(Vector3(1.1, 0.04, 0.04), Color(0.10, 0.10, 0.14), Vector3(-1.25, 1.95, -1.50), bot_root)
	# bed
	box(Vector3(2.7, 1.15, 0.12), Color(0.30, 0.21, 0.16), Vector3(0.1, 0.58, -1.05), bot_root)
	box(Vector3(2.7, 0.40, 1.9), Color(0.34, 0.24, 0.19), Vector3(0.1, 0.20, -0.05), bot_root)
	box(Vector3(2.6, 0.20, 1.85), Color(0.80, 0.80, 0.84), Vector3(0.1, 0.50, -0.05), bot_root)
	sph(0.5, Color(0.88, 0.88, 0.92), Vector3(0.1, 0.80, -0.80), bot_root, Vector3(1.5, 0.5, 0.42))
	bot_blob = BlobRig.new(); bot_blob.position = Vector3(0.1, 0.42, -0.45); bot_root.add_child(bot_blob)
	bot_blob.build(C_BLOB.darkened(0.04), 0.56, true, false)
	# blanket in front of blob
	bot_blanket = Node3D.new(); bot_root.add_child(bot_blanket)
	sph(0.9, Color(0.36, 0.42, 0.62), Vector3(0.1, 0.62, 0.25), bot_blanket, Vector3(1.40, 0.40, 0.72), fabric(Color(0.36, 0.42, 0.62)))
	box(Vector3(2.35, 0.06, 0.42), Color(0.45, 0.51, 0.71), Vector3(0.1, 0.95, 0.28), bot_blanket)
	# nightstand + alarm clock right
	box(Vector3(0.62, 0.62, 0.55), Color(0.30, 0.21, 0.16), Vector3(1.55, 0.31, -0.45), bot_root)
	bot_alarm = Node3D.new(); bot_alarm.position = Vector3(1.95, 0.66, -0.50); bot_root.add_child(bot_alarm)
	var body := cyl(0.27, 0.16, Color(0.86, 0.30, 0.26), Vector3(0, 0.30, 0), bot_alarm, gloss(Color(0.86, 0.30, 0.26), 0.35))
	body.rotation_degrees.x = 90
	var face := cyl(0.22, 0.17, Color(0.96, 0.95, 0.90), Vector3(0, 0.30, 0.005), bot_alarm, gloss(Color(0.96, 0.95, 0.90), 0.3))
	face.rotation_degrees.x = 90
	label3d("8:00", 64, C_INK, Vector3(0, 0.30, 0.10), bot_alarm, font_black)
	for sx in [-1, 1]:
		var bell := sph(0.09, Color(0.75, 0.76, 0.80), Vector3(sx * 0.19, 0.58, 0), bot_alarm, Vector3(1.1, 0.7, 0.8), gloss(Color(0.78, 0.79, 0.83), 0.25))
		var leg := box(Vector3(0.05, 0.08, 0.05), Color(0.25, 0.25, 0.28), Vector3(sx * 0.16, 0.02, 0), bot_alarm)
	box(Vector3(0.10, 0.05, 0.08), Color(0.95, 0.80, 0.30), Vector3(0, 0.62, 0), bot_alarm, gloss(Color(0.95, 0.80, 0.30), 0.3))
	
	var win := OmniLight3D.new(); win.light_color = Color(0.55, 0.66, 0.95); win.light_energy = 1.0; win.omni_range = 3.5
	win.position = Vector3(-1.2, 2.0, 0.8); bot_root.add_child(win)

# ------------------------------------------------------------------ HUD
func _bar(name: String, y: float, label_txt: String) -> void:
	var title := mk_label(label_txt, 40, Color(0.96, 0.96, 0.98), Vector2(0, y - 58), font_black)
	title.size = Vector2(1080, 52)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hud.add_child(title)
	var frame_p := rrect(Vector2(724, 64), Color(0.05, 0.05, 0.07, 0.85), Vector2(178, y), 32, hud)
	var track := rrect(Vector2(700, 44), Color(0.25, 0.26, 0.30), Vector2(190, y + 10), 22, hud)
	var fill := rrect(Vector2(700, 44), Color(0.36, 0.80, 0.46), Vector2(190, y + 10), 22, hud)
	var pct := mk_label("0%", 40, Color(1, 1, 1), Vector2(912, y + 6), font_black)
	pct.add_theme_color_override("font_outline_color", Color(0.05, 0.05, 0.07))
	pct.add_theme_constant_override("outline_size", 10)
	hud.add_child(pct)
	bars[name] = {"fill": fill, "pct": pct, "title": title}

func build_hud() -> void:
	hud = CanvasLayer.new(); hud.layer = 2; add_child(hud)
	# panel captions
	var cap_top := mk_label("SUNDAY, 11 PM ME", 58, Color(1.0, 0.93, 0.80), Vector2(0, 110), font_black)
	cap_top.size = Vector2(1080, 70); cap_top.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hud.add_child(cap_top)
	lbl["cap_top"] = cap_top
	_bar("top", 872, "MOTIVATION")
	divider = ColorRect.new(); divider.color = Color(0.03, 0.03, 0.04); divider.size = Vector2(1080, 14); divider.position = Vector2(0, 953)
	hud.add_child(divider)
	var cap_bot := mk_label("MONDAY, 8 AM ME", 58, Color(0.80, 0.88, 1.0), Vector2(0, 1077), font_black)
	cap_bot.size = Vector2(1080, 70); cap_bot.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hud.add_child(cap_bot)
	lbl["cap_bot"] = cap_bot
	_bar("bot", 1836, "MOTIVATION")
	# end card text over the bottom panel, hidden until the end
	var end := mk_label("LOADING TUESDAY...", 62, Color(1, 1, 1), Vector2(0, 1790), font_black)
	end.size = Vector2(1080, 80); end.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	end.add_theme_color_override("font_outline_color", Color(0.03, 0.03, 0.05))
	end.add_theme_constant_override("outline_size", 14)
	end.visible = false
	hud.add_child(end)
	lbl["end"] = end

func set_bar(name: String, pct: float, col: Color) -> void:
	var b: Dictionary = bars[name]
	var f: Panel = b["fill"]
	var w := 700.0 * clampf(pct, 0.0, 100.0) / 100.0
	f.size = Vector2(maxf(w, 0.0), 44)
	f.visible = w > 6.0
	var sb: StyleBoxFlat = f.get_theme_stylebox("panel")
	sb.bg_color = col
	var p: Label = b["pct"]
	p.text = "%d%%" % int(round(pct))

# ------------------------------------------------------------------ animation
func blink_at(t: float, times: Array) -> float:
	var b := 0.0
	for bt in times:
		b = maxf(b, sin(seg(t, bt, bt + 0.16) * PI))
	return b

func update_scene(t: float) -> void:
	update_series_tag(t)
	# ---------- TOP: Sunday night me, fully motivated ----------
	var top_pct := 100.0
	if t > 6.9: top_pct = 100.0
	set_bar("top", top_pct, Color(0.36, 0.80, 0.46))
	var tb = top_blob
	tb.breathe(t, 0.015, 2.0)
	var pump := 0.0
	# ticks appear one by one as the pen hand checks them
	var tick_times := [0.9, 1.9, 2.9]
	for i in 3:
		ticks[i].visible = t >= tick_times[i]
		if t >= tick_times[i] and t < tick_times[i] + 0.25:
			var s := back_out(seg(t, tick_times[i], tick_times[i] + 0.25))
			ticks[i].scale = Vector3(s, s, 1)
		else:
			ticks[i].scale = Vector3.ONE
	# arm reaches to checklist for each tick, then victory pose
	var reach := 0.0
	for tt in tick_times:
		reach = maxf(reach, sin(seg(t, tt - 0.35, tt + 0.25) * PI))
	var victory := ease_out(seg(t, 3.6, 4.1)) * (1.0 - ease_io(seg(t, 6.6, 7.2)))
	tb.pose_arm(-1, lerpf(0.0, -70.0, reach) + victory * 150.0, -40.0 * reach)
	tb.pose_arm(1, victory * 150.0 + sin(t * 3.0) * 6.0, 0.0)
	var tb_blink := blink_at(t, [1.4, 4.8, 6.2])
	tb.set_lids(0.0, 0.0, tb_blink)
	tb.set_brows(0.2, 0.2, 0)
	tb.set_mouth("smile")
	var lx := -0.8 if reach > 0.2 else 0.0
	tb.look(lx, 0.1 if reach > 0.2 else 0.0)
	# confident bounce on victory
	tb.position.y = absf(sin((t - 3.6) * 5.0)) * 0.06 * victory
	sparkle.visible = victory > 0.3
	for i in sparkle.get_child_count():
		sparkle.get_child(i).rotation_degrees.z = 45 + t * 90.0
	sparkle.scale = Vector3.ONE * (0.8 + 0.25 * sin(t * 8.0))

	# ---------- BOTTOM: Monday 8 AM me ----------
	var bb = bot_blob
	# progress: tries to load, stalls, drops
	var pct := 12.0
	if t < 1.2: pct = lerpf(12.0, 14.0, t / 1.2)
	elif t < 2.4: pct = lerpf(14.0, 27.0, ease_out(seg(t, 1.2, 2.4)))
	elif t < 3.6: pct = 27.0 + sin(t * 30.0) * 0.6
	elif t < 4.3: pct = lerpf(27.0, 31.0, ease_out(seg(t, 3.6, 4.3)))
	elif t < 5.4: pct = 31.0
	elif t < 6.0: pct = lerpf(31.0, 3.0, ease_in(seg(t, 5.4, 6.0)))
	else: pct = 3.0
	var col := Color(0.95, 0.70, 0.25) if pct > 10.0 else Color(0.90, 0.28, 0.24)
	set_bar("bot", pct, col)

	# sit-up attempt 1.2 -> 2.6, flop back 2.6 -> 3.2; second attempt 3.6 -> 4.6, flop 4.8 -> 5.4; blanket pull 5.6 -> 6.4
	var up1 := ease_out(seg(t, 1.2, 2.3)) * (1.0 - ease_in(seg(t, 2.6, 3.15)))
	var up2 := ease_out(seg(t, 3.6, 4.4)) * (1.0 - ease_in(seg(t, 4.8, 5.35)))
	var up := maxf(up1, up2 * 0.8)
	var hide := ease_io(seg(t, 5.6, 6.5))
	bb.position.y = 0.42 + up * 0.22 - hide * 0.30
	bb.position.z = -0.45 - hide * 0.05
	var impact := maxf(spring(t, 3.15, 7.0, 7.0), spring(t, 5.35, 7.0, 7.0))
	bb.squash(1.0 + 0.10 * absf(impact) + 0.06 * (1.0 - up), 1.0 - 0.10 * absf(impact) + 0.10 * up)
	# alarm shake
	var shake := sin(t * 60.0) * 0.012 if (t < 1.2 or (t > 3.2 and t < 3.6)) else 0.0
	bot_alarm.rotation_degrees.z = shake * 120.0
	bot_alarm.position.x = 1.74 + shake
	# blanket
	bot_blanket.position.y = hide * 0.62
	bot_blanket.position.z = hide * 0.05
	# face
	var bb_blink := blink_at(t, [0.5, 3.35])
	var droop := lerpf(0.62, 0.30, up)
	if hide > 0.0: droop = lerpf(droop, 0.92, hide)
	bb.set_lids(droop + 0.08, droop - 0.04, bb_blink)
	bb.set_brows(-0.2, -0.3, 14)
	bb.set_mouth("flat" if hide < 0.5 else "tiny")
	# pupils: look at alarm early, then up toward the Sunday panel, then dead ahead
	var look_alarm := 1.0 - seg(t, 1.0, 1.4)
	var look_up := seg(t, 6.6, 7.1) * (1.0 - seg(t, 7.8, 8.2))
	bb.look(lerpf(0.0, 0.9, look_alarm), lerpf(-0.1, 0.9, look_up), 1.0)
	# arms: push up during attempts
	bb.pose_arm(-1, -20.0 - up * 40.0, -30.0 * up)
	bb.pose_arm(1, 20.0 + up * 40.0, -30.0 * up)
	if hide > 0.2:
		bb.pose_arm(-1, -120.0 * hide, -20.0)
		bb.pose_arm(1, 120.0 * hide, -20.0)

	lbl["end"].visible = false

	# ---------- camera: slow push on the whole split, slight settle ----------
	var u := ease_io(t / TOTAL)
	var cz := lerpf(4.6, 4.35, u)
	cam_top.fov = 42.0
	cam_top.look_at_from_position(Vector3(0.0, 1.05, cz), Vector3(0.0, 0.62, -0.3), Vector3.UP)
	cam_bot.fov = 42.0
	cam_bot.look_at_from_position(Vector3(0.05, 1.25, cz - 0.1), Vector3(0.05, 0.78, -0.3), Vector3.UP)

func _process(_d: float) -> void:
	var t := frame / 30.0
	update_scene(t)
	frame += 1
	if frame > int(round(TOTAL * 30.0)):
		get_tree().quit()
