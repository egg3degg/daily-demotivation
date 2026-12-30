extends "res://kit/kit.gd"
# godot_11_world_snooze_tax: "In This World..." 3D Rule-Story — "Every snooze costs 20% of your height."
# 12.5s (375 frames @ 30fps). Uses upgraded Milo 3D rig (with_legs = true).
# Beat 1 (0-2.5s): Normal-sized Milo at 7:00 AM slaps Snooze #1 (7:09 AM) -> comic shrink pop!
# Beat 2 (2.5-6.9s): Fast rhythmic montage of snoozes #2..#5 (7:18..7:45) shrinking Milo while camera drops
#                    to his eye level so bed, nightstand & desk tower over him.
# Beat 3 (6.95-12.5s): Hard cut to 8:15 AM desk top — tiny 4-inch Milo beside giant coffee mug staring
#                      straight up at towering laptop ("JOIN CALL NOW") -> defeated sigh -> "Worth the extra 9 minutes."

const MiloRig := preload("res://kit/milo.gd")
const TOTAL := 12.5
const FPS := 30.0
const CUT_T := 6.95

const SNOOZE_TIMES := [1.65, 2.85, 3.85, 4.80, 5.75]
const SNOOZE_CLOCKS := ["7:09", "7:18", "7:27", "7:36", "7:45"]
const SNOOZE_SCALES := [0.80, 0.64, 0.51, 0.41, 0.28]
const SNOOZE_PCTS := [80, 64, 51, 41, 28]

var frame := 0
var scene1_root: Node3D
var scene2_root: Node3D
var milo1: Node3D
var milo2: Node3D
var clock_node: Node3D
var clock_lbl: Label3D
var clock_glow: OmniLight3D
var pop_ring: MeshInstance3D
var pop_mat: StandardMaterial3D
var steam_puffs: Array = []
var call_btn_mat: StandardMaterial3D

# 2D HUD
var hook_card: Panel
var status_pill: Panel
var status_lbl: Label
var end_card: Panel

func _ready() -> void:
	load_kit_fonts()
	build_world(Color(0.95, 0.89, 0.80), Color(0.90, 0.82, 0.72), 0.52, 0.98)
	build_light_rig(
		Color(1.0, 0.91, 0.74), 1.35, Vector3(-36, -34, 0),
		Color(0.74, 0.84, 1.0), 0.58, Vector3(-22, 146, 0),
		Color(0.96, 0.80, 0.68), 0.32
	)
	build_bedroom_scene()
	build_desk_scene()
	build_hud()
	make_camera()
	update_scene(0.0)

func build_bedroom_scene() -> void:
	scene1_root = Node3D.new()
	add_child(scene1_root)

	# Warm cozy bedroom walls & wooden floor
	box(Vector3(10.0, 6.0, 0.14), Color(0.92, 0.86, 0.78), Vector3(0, 2.9, -1.8), scene1_root, clay(Color(0.92, 0.86, 0.78), 0.85))
	box(Vector3(10.0, 0.14, 8.0), Color(0.62, 0.45, 0.30), Vector3(0, -0.07, 0.5), scene1_root, clay(Color(0.62, 0.45, 0.30), 0.72))
	box(Vector3(10.0, 0.12, 0.05), Color(0.96, 0.94, 0.90), Vector3(0, 0.06, -1.72), scene1_root)

	# Morning window on back-left with golden sunrise glow
	box(Vector3(1.45, 1.75, 0.08), Color(0.96, 0.94, 0.90), Vector3(-1.35, 2.45, -1.72), scene1_root)
	box(Vector3(1.26, 1.56, 0.02), Color(1.0, 0.88, 0.62), Vector3(-1.35, 2.45, -1.68), scene1_root, glow_mat(Color(1.0, 0.88, 0.60), 1.05))
	box(Vector3(1.28, 0.05, 0.04), Color(0.96, 0.94, 0.90), Vector3(-1.35, 2.45, -1.66), scene1_root)
	box(Vector3(0.05, 1.58, 0.04), Color(0.96, 0.94, 0.90), Vector3(-1.35, 2.45, -1.66), scene1_root)

	# Cozy Bed on the left (towers over Milo as he shrinks!)
	var m_wood := clay(Color(0.42, 0.28, 0.18), 0.68)
	box(Vector3(1.95, 1.32, 0.12), Color(0.42, 0.28, 0.18), Vector3(-1.45, 0.66, -1.35), scene1_root, m_wood)
	box(Vector3(1.95, 0.42, 2.10), Color(0.42, 0.28, 0.18), Vector3(-1.45, 0.21, -0.30), scene1_root, m_wood)
	box(Vector3(1.86, 0.26, 2.02), Color(0.94, 0.93, 0.90), Vector3(-1.45, 0.55, -0.30), scene1_root, fabric(Color(0.94, 0.93, 0.90)))
	box(Vector3(1.88, 0.24, 1.40), Color(0.32, 0.50, 0.62), Vector3(-1.45, 0.60, 0.02), scene1_root, fabric(Color(0.32, 0.50, 0.62)))
	sph(0.42, Color(0.98, 0.96, 0.92), Vector3(-1.45, 0.80, -0.96), scene1_root, Vector3(1.35, 0.46, 0.55), fabric(Color(0.98, 0.96, 0.92)))

	# Nightstand on the right of Milo with chunky red alarm clock
	box(Vector3(0.92, 0.86, 0.66), Color(0.44, 0.30, 0.20), Vector3(0.84, 0.43, -0.45), scene1_root, m_wood)
	box(Vector3(0.80, 0.24, 0.04), Color(0.38, 0.25, 0.16), Vector3(0.84, 0.62, -0.11), scene1_root, m_wood)
	sph(0.035, Color(0.88, 0.78, 0.52), Vector3(0.84, 0.62, -0.07), scene1_root)
	# Coffee mug on nightstand edge for scale reference
	cyl(0.11, 0.22, Color(0.96, 0.94, 0.88), Vector3(1.06, 0.97, -0.60), scene1_root, gloss(Color(0.96, 0.94, 0.88), 0.24))

	# Chunky digital alarm clock with huge SNOOZE bar on top
	clock_node = Node3D.new()
	clock_node.position = Vector3(0.68, 0.86, -0.32)
	clock_node.rotation_degrees.y = -16.0
	scene1_root.add_child(clock_node)
	box(Vector3(0.60, 0.34, 0.24), Color(0.14, 0.14, 0.18), Vector3(0, 0.17, 0), clock_node, gloss(Color(0.14, 0.14, 0.18), 0.26))
	box(Vector3(0.50, 0.24, 0.02), Color(0.03, 0.03, 0.05), Vector3(0, 0.17, 0.122), clock_node, unshaded(Color(0.03, 0.03, 0.05)))
	# Big red SNOOZE button bar on top
	box(Vector3(0.42, 0.07, 0.12), Color(0.96, 0.24, 0.24), Vector3(0, 0.365, 0), clock_node, gloss(Color(0.96, 0.24, 0.24), 0.25))
	clock_lbl = label3d("7:00", 104, Color(1.0, 0.28, 0.26), Vector3(0, 0.17, 0.136), clock_node, font_black)
	clock_glow = omni(Color(1.0, 0.25, 0.20), 0.0, 3.0, Vector3(0.82, 1.15, 0.15), false)

	# Standing Milo (with legs!) right between bed and nightstand
	milo1 = MiloRig.new()
	milo1.position = Vector3(0.05, 0.0, -0.25)
	scene1_root.add_child(milo1)
	milo1.build(Color(0.26, 0.42, 0.48), Color(0.84, 0.42, 0.24), true, true, 1.0)

	# Comic white shrink pop ring around Milo
	pop_mat = glow_mat(Color(1.0, 0.96, 0.80), 1.8)
	var tm := TorusMesh.new()
	tm.inner_radius = 0.42; tm.outer_radius = 0.50; tm.rings = 36; tm.ring_segments = 14
	pop_ring = mi(tm, pop_mat, Vector3(0.05, 0.55, -0.25), scene1_root)
	pop_ring.visible = false

func build_desk_scene() -> void:
	scene2_root = Node3D.new()
	scene2_root.visible = false
	add_child(scene2_root)

	# Warm sunlit wall behind desk
	box(Vector3(10.0, 7.0, 0.14), Color(0.92, 0.87, 0.80), Vector3(0, 2.6, -2.1), scene2_root, clay(Color(0.92, 0.87, 0.80), 0.86))
	# Massive warm wooden desk surface (y = 0.0 in scene2 local coordinates!)
	box(Vector3(8.0, 0.24, 5.0), Color(0.56, 0.39, 0.24), Vector3(0, -0.12, 0.0), scene2_root, clay(Color(0.56, 0.39, 0.24), 0.58))

	# GIANT towering ceramic coffee mug on the left (height 0.72 — towers over tiny 4-inch Milo!)
	var m_mug := gloss(Color(0.98, 0.95, 0.88), 0.22)
	cyl(0.24, 0.56, Color(0.98, 0.95, 0.88), Vector3(-0.84, 0.28, 0.08), scene2_root, m_mug)
	cyl(0.21, 0.04, Color(0.24, 0.14, 0.08), Vector3(-0.84, 0.545, 0.08), scene2_root, gloss(Color(0.24, 0.14, 0.08), 0.18))
	var handle := torus(0.11, 0.16, Color(0.98, 0.95, 0.88), Vector3(-1.08, 0.28, 0.08), scene2_root)
	handle.rotation_degrees.x = 90.0
	contact_shadow(0.28, Vector3(-0.84, 0.008, 0.08), scene2_root, 0.34)
	# Subtle coffee steam puffs
	for i in 3:
		var st := sph(0.08 + float(i) * 0.02, Color(1.0, 1.0, 1.0, 0.35), Vector3(-0.84, 0.68 + float(i) * 0.20, 0.08), scene2_root, Vector3(1.1, 0.8, 1.1), unshaded(Color(1.0, 0.99, 0.97, 0.28)))
		steam_puffs.append(st)

	# TOWERING LAPTOP right behind/above tiny Milo (faces camera squarely!)
	var m_alu := gloss(Color(0.76, 0.78, 0.82), 0.26)
	var m_bezel := gloss(Color(0.08, 0.09, 0.12), 0.24)
	# Laptop keyboard base
	box(Vector3(2.20, 0.07, 1.35), Color(0.76, 0.78, 0.82), Vector3(0.14, 0.035, -0.82), scene2_root, m_alu)
	box(Vector3(1.92, 0.02, 0.82), Color(0.16, 0.17, 0.20), Vector3(0.14, 0.075, -0.86), scene2_root)
	# Laptop towering upright screen
	var scr := Node3D.new()
	scr.position = Vector3(0.14, 0.07, -1.46)
	scr.rotation_degrees.x = -8.0
	scene2_root.add_child(scr)
	box(Vector3(1.92, 1.38, 0.07), Color(0.08, 0.09, 0.12), Vector3(0, 0.69, 0), scr, m_bezel)
	box(Vector3(1.78, 1.24, 0.02), Color(0.07, 0.10, 0.18), Vector3(0, 0.69, 0.042), scr, glow_mat(Color(0.08, 0.12, 0.22), 0.85))
	# Crisp header bar & glowing green JOIN CALL NOW button on laptop screen (facing +Z squarely toward camera!)
	var l_time := label3d("8:15 AM  •  STANDUP", 44, Color(0.70, 0.84, 1.0), Vector3(0, 1.15, 0.062), scr, font_bold)
	l_time.outline_size = 6
	var l_sub := label3d("4 PEOPLE ARE WAITING", 42, Color(0.95, 0.97, 1.0), Vector3(0, 0.96, 0.062), scr, font_bold)
	l_sub.outline_size = 6
	call_btn_mat = glow_mat(Color(0.16, 0.82, 0.44), 1.25)
	box(Vector3(1.38, 0.32, 0.03), Color(0.16, 0.82, 0.44), Vector3(0, 0.64, 0.056), scr, call_btn_mat)
	var l_join := label3d("JOIN CALL NOW", 68, Color(1.0, 1.0, 1.0), Vector3(0, 0.64, 0.080), scr, font_black)
	l_join.outline_size = 10
	omni(Color(0.32, 0.66, 1.0), 1.3, 4.5, Vector3(0.28, 0.85, -0.70), false)

	# TINY 4-INCH MILO standing on the desk right next to the giant coffee mug!
	milo2 = MiloRig.new()
	milo2.position = Vector3(0.05, 0.0, 0.22)
	milo2.rotation_degrees.y = -155.0 # turned 3/4 toward laptop while still showing his face to camera? Wait: let's angle him 3/4 toward camera & laptop!
	milo2.rotation_degrees.y = 24.0
	scene2_root.add_child(milo2)
	milo2.build(Color(0.26, 0.42, 0.48), Color(0.84, 0.42, 0.24), true, true, 0.24)

func build_hud() -> void:
	build_series_tag("DDD // MILO", Color(0.24, 0.18, 0.14, 0.55))

	# Frame-1 Rule Hook Card (big, high-contrast, instant readability!)
	hook_card = Panel.new()
	var hsb := StyleBoxFlat.new()
	hsb.bg_color = Color(0.10, 0.10, 0.14, 0.94)
	hsb.border_color = Color(1.0, 0.72, 0.24, 0.95)
	hsb.set_border_width_all(5)
	hsb.set_corner_radius_all(26)
	hook_card.add_theme_stylebox_override("panel", hsb)
	hook_card.size = Vector2(888, 152)
	hook_card.position = Vector2(56, 122)
	ui.add_child(hook_card)
	var h1 := mk_label("Every snooze costs", 46, Color(1.0, 0.96, 0.90), Vector2(0, 14), font_black)
	h1.size = Vector2(888, 56)
	h1.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hook_card.add_child(h1)
	var h2 := mk_label("20% OF YOUR HEIGHT.", 52, Color(1.0, 0.74, 0.24), Vector2(0, 72), font_black)
	h2.size = Vector2(888, 64)
	h2.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hook_card.add_child(h2)

	# Snooze & Height live counter pill (visible during montage & Beat 3)
	status_pill = Panel.new()
	var ssb := StyleBoxFlat.new()
	ssb.bg_color = Color(0.11, 0.09, 0.13, 0.92)
	ssb.border_color = Color(1.0, 0.34, 0.34, 0.95)
	ssb.set_border_width_all(4)
	ssb.set_corner_radius_all(20)
	status_pill.add_theme_stylebox_override("panel", ssb)
	status_pill.size = Vector2(780, 74)
	status_pill.position = Vector2(110, 294)
	status_pill.pivot_offset = Vector2(390, 37)
	ui.add_child(status_pill)
	status_lbl = mk_label("7:00 AM  •  HEIGHT: 100%", 32, Color(1.0, 0.94, 0.92), Vector2(0, 15), font_black)
	status_lbl.size = Vector2(780, 48)
	status_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	status_pill.add_child(status_lbl)

	# Deadpan finale card ("Worth the extra 9 minutes.") — safe zone y = 1270..1425
	end_card = Panel.new()
	var dsb := StyleBoxFlat.new()
	dsb.bg_color = Color(0.09, 0.10, 0.15, 0.96)
	dsb.border_color = Color(1.0, 0.26, 0.30, 0.95)
	dsb.set_border_width_all(5)
	dsb.set_corner_radius_all(26)
	end_card.add_theme_stylebox_override("panel", dsb)
	end_card.size = Vector2(856, 152)
	end_card.position = Vector2(72, 1255)
	end_card.pivot_offset = Vector2(428, 76)
	end_card.visible = false
	ui.add_child(end_card)
	var el := mk_label("BOSS JOINED  •  TURN CAMERA ON", 42, Color(1.0, 0.34, 0.38), Vector2(0, 46), font_black)
	el.size = Vector2(856, 72)
	el.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	end_card.add_child(el)

func update_scene(t: float) -> void:
	update_series_tag(t)

	if t < CUT_T:
		scene1_root.visible = true
		scene2_root.visible = false
		_update_bedroom(t)
	else:
		scene1_root.visible = false
		scene2_root.visible = true
		_update_desk(t)

func _update_bedroom(t: float) -> void:
	var m: Node3D = milo1
	m.breathe(t, 0.014, 2.2)

	# Determine current snooze count & shrink scale
	var snoozes := 0
	var cur_scale := 1.0
	var prev_scale := 1.0
	var last_snooze_t := -10.0
	var cur_clock := "7:00"
	var cur_pct := 100

	for i in SNOOZE_TIMES.size():
		var st: float = SNOOZE_TIMES[i]
		if t >= st:
			snoozes = i + 1
			prev_scale = 1.0 if i == 0 else SNOOZE_SCALES[i - 1]
			cur_scale = SNOOZE_SCALES[i]
			last_snooze_t = st
			cur_clock = SNOOZE_CLOCKS[i]
			cur_pct = SNOOZE_PCTS[i]

	var shrink_u := clamp01((t - last_snooze_t) / 0.22) if snoozes > 0 else 1.0
	var s_now := lerpf(prev_scale, cur_scale, ease_out(shrink_u))
	var squash := sin(shrink_u * PI) * 0.24 if (snoozes > 0 and shrink_u < 1.0) else 0.0
	m.scale = Vector3(s_now * (1.0 + squash), s_now * (1.0 - squash * 0.65), s_now * (1.0 + squash))

	# Alarm ringing right before each snooze hit!
	var ringing := false
	var slapping := false
	for i in SNOOZE_TIMES.size():
		var st: float = SNOOZE_TIMES[i]
		if t >= st - 0.55 and t < st - 0.05:
			ringing = true
		if t >= st - 0.22 and t < st + 0.05:
			slapping = true
	if t >= 0.25 and t < 1.45:
		ringing = true

	clock_lbl.text = cur_clock
	if ringing:
		clock_node.position = Vector3(0.68 + sin(t * 95.0) * 0.025, 0.86 + absf(sin(t * 60.0)) * 0.035, -0.32)
		clock_glow.light_energy = 1.2 + sin(t * 36.0) * 0.6
	else:
		clock_node.position = Vector3(0.68, 0.86, -0.32)
		clock_glow.light_energy = 0.2

	# Milo animation: determined -> reach/slap snooze -> shocked at shrinking -> frantic tiny slaps!
	if slapping:
		m.set_expression("deadpan")
		m.set_head_rot(Vector3(6, 26, 0))
		m.set_arms(Vector3(-15, 0, 12), Vector3(-110, -20, -28), Vector3(0, 0, 0), Vector3(-20, 0, 0))
	elif snoozes == 0:
		m.set_expression("deadpan")
		m.look(0.0, 0.05, 1.0)
		m.set_head_rot(Vector3(-4, 0, 0))
		m.set_arms(Vector3(-18, 8, 12), Vector3(-18, -8, -12))
	elif t - last_snooze_t < 0.45:
		m.set_expression("shock")
		m.look(0.0, -0.35, 0.55)
		m.set_head_rot(Vector3(20, 0, 0))
		m.set_arms(Vector3(-45, 14, 24), Vector3(-45, -14, -24))
	else:
		m.set_expression("panic" if snoozes >= 3 else "deadpan")
		m.look(0.25, 0.15, 0.72)
		m.set_head_rot(Vector3(-12, 16, 0))
		m.set_arms(Vector3(-24, 10, 16), Vector3(-24, -10, -16))

	# Comic pop ring on shrink!
	if snoozes > 0 and t - last_snooze_t < 0.28:
		var pu := (t - last_snooze_t) / 0.28
		pop_ring.visible = true
		pop_ring.position = Vector3(0.05, s_now * 0.65, -0.25)
		pop_ring.scale = Vector3.ONE * lerpf(0.35, 1.45, ease_out(pu)) * maxf(0.45, s_now)
		pop_mat.emission_energy_multiplier = (1.0 - pu) * 2.2
	else:
		pop_ring.visible = false

	# Camera gradually drops lower to Milo's eye level so bed & nightstand tower over him!
	var shots := [
		{"t": 0.0,  "pos": Vector3(0.05, 1.45, 5.20), "target": Vector3(0.0, 0.95, -0.35), "fov": 44.0},
		{"t": 1.65, "pos": Vector3(0.05, 1.38, 4.95), "target": Vector3(0.0, 0.90, -0.35), "fov": 43.5},
		{"t": 2.85, "pos": Vector3(0.08, 1.08, 4.45), "target": Vector3(0.05, 0.72, -0.35), "fov": 43.0},
		{"t": 4.80, "pos": Vector3(0.08, 0.80, 4.15), "target": Vector3(0.05, 0.58, -0.35), "fov": 43.0},
		{"t": 6.90, "pos": Vector3(0.08, 0.58, 3.75), "target": Vector3(0.05, 0.46, -0.35), "fov": 42.5},
	]
	var shake := Vector3.ZERO
	if snoozes > 0 and t - last_snooze_t < 0.16:
		var bs := 1.0 - (t - last_snooze_t) / 0.16
		shake = Vector3(sin(t * 140.0), cos(t * 120.0), 0) * 0.045 * bs
	shot_cam(t, shots, shake)

	# HUD updates
	hook_card.visible = (t < 2.75)
	hook_card.modulate.a = 1.0 - ease_io(seg(t, 2.35, 2.75)) if t >= 2.35 else 1.0
	status_pill.visible = true
	status_pill.position.y = lerpf(294.0, 146.0, ease_io(seg(t, 2.35, 2.75)))
	if snoozes == 0:
		status_lbl.text = "7:00 AM  •  HEIGHT: 100%"
	else:
		status_lbl.text = "SNOOZE #%d (%s AM)  •  HEIGHT: %d%%" % [snoozes, cur_clock, cur_pct]
	var punch := 1.0 + (0.12 * (1.0 - shrink_u) if snoozes > 0 else 0.0)
	status_pill.scale = Vector2(punch, punch)
	end_card.visible = false

func _update_desk(t: float) -> void:
	clock_glow.light_energy = 0.0
	var dt := t - CUT_T
	var m: Node3D = milo2
	m.breathe(t, 0.012, 1.8)

	# Coffee steam gently rises
	for i in steam_puffs.size():
		var st: MeshInstance3D = steam_puffs[i]
		var cyc := fmod(dt * 0.55 + float(i) * 0.33, 1.0)
		st.position = Vector3(-0.84 + sin(t * 2.2 + float(i)) * 0.05, 0.64 + cyc * 0.55, 0.08)
		st.scale = Vector3.ONE * (0.65 + cyc * 0.75)

	# Laptop green button pulses
	call_btn_mat.emission_energy_multiplier = 1.05 + sin(t * 8.0) * 0.35

	# Tiny Milo stares straight up at towering laptop -> sighs & slumps shoulders at 9.1s!
	if t < 9.1:
		m.set_expression("shock" if t < 7.9 else "deadpan")
		m.look(0.10, 0.52, 0.72)
		m.set_head_rot(Vector3(-34, -14, 0))
		m.set_arms(Vector3(-12, 8, 12), Vector3(-12, -8, -12))
	elif t < 9.85:
		var sigh_u := ease_io(seg(t, 9.1, 9.75))
		m.set_lids(lerpf(0.32, 0.72, sigh_u), lerpf(0.32, 0.72, sigh_u))
		m.set_brows(-0.35, -0.35, 10.0, -10.0)
		m.set_mouth("frown")
		m.look(0.0, lerpf(0.45, -0.25, sigh_u), 0.95)
		m.set_head_rot(Vector3(lerpf(-34, 16, sigh_u), lerpf(-14, 4, sigh_u), 0))
		m.set_arms(Vector3(lerpf(-12, 16, sigh_u), 6, 8), Vector3(lerpf(-12, 16, sigh_u), -6, -8))
	else:
		# Silent visual escalation: BOSS JOINED -> tiny Milo snaps wide-eyed straight at camera in dead silence!
		var jolt := ease_out(seg(t, 9.85, 10.05))
		m.set_expression("shock")
		m.look(0.0, 0.05, 0.44)
		m.set_head_rot(Vector3(lerpf(16, -6, jolt), 0, 0))
		m.set_arms(Vector3(lerpf(16, -55, jolt), 12, 16), Vector3(lerpf(16, -55, jolt), -12, -16))

	# Low-angle hero desk camera making coffee mug & laptop look monumental next to tiny Milo!
	var shots := [
		{"t": CUT_T, "pos": Vector3(-0.06, 0.54, 3.25), "target": Vector3(-0.06, 0.58, -0.75), "fov": 46.0, "cut": true},
		{"t": 9.1,   "pos": Vector3(-0.06, 0.50, 3.00), "target": Vector3(-0.05, 0.54, -0.75), "fov": 45.0},
		{"t": 12.5,  "pos": Vector3(-0.04, 0.46, 2.82), "target": Vector3(-0.04, 0.50, -0.75), "fov": 44.0},
	]
	shot_cam(t, shots)

	# HUD in Beat 3
	hook_card.visible = false
	status_pill.visible = true
	status_pill.position.y = 142.0
	status_pill.scale = Vector2.ONE
	status_lbl.text = "8:15 AM  •  HEIGHT: 4 INCHES"

	if t >= 9.85:
		end_card.visible = true
		var u := back_out(seg(t, 9.85, 10.22))
		end_card.scale = Vector2(u, u)
		end_card.modulate.a = clamp01(seg(t, 9.85, 10.02))
	else:
		end_card.visible = false

func _process(_d: float) -> void:
	var t := frame / FPS
	update_scene(t)
	frame += 1
	if frame > int(round(TOTAL * FPS)):
		get_tree().quit()
