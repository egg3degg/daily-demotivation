extends "res://kit/kit.gd"
# godot_14_kip_tomorrow_you: Stealth Motivation #3 (Paradoxical Intention + Future-Self Empathy)
# Character: Kip (kit/kip.gd) — original 3D nocturnal tea/coffee spirit creature.
# 10.5s (315 frames @ 30fps).
# Beat 1 (0.0-3.8s): Hook "Stay up. TOMORROW-YOU CAN HANDLE IT." Split glass room:
#                    Left (11:58 PM): Present-Kip happily tapping "NEXT EPISODE" on glowing remote.
#                    Right (7:00 AM): Cracked exhausted Tomorrow-Kip banging on glass shaking head "NO!".
# Beat 2 (3.8-7.45s): Present-Kip smiles serenely, gives a cheerful thumbs-up, taps PLAY again ->
#                     left clock jumps 11:58 PM -> 1:14 AM -> 2:41 AM; Tomorrow-Kip gets new crack & slumps.
# Beat 3 (7.5-10.5s): Hard cut to 7:00 AM harsh cold close-up! Tomorrow-Kip stares dead-eyed straight into
#                     camera in dead silence (7.8-10.5s) as giant red "ALARM IN 19 MIN" bar flashes silently.

const KipRig := preload("res://kit/kip.gd")
const TOTAL := 10.5
const FPS := 30.0
const CUT_T := 7.50

var frame := 0
var split_stage: Node3D
var morning_stage: Node3D
var present_kip: Node3D
var tomorrow_kip: Node3D
var closeup_kip: Node3D

var left_clock_lbl: Label3D
var remote_btn_mat: StandardMaterial3D
var no_bubble: Node3D
var thumbs_up_node: Node3D
var alarm_bar_mat: StandardMaterial3D
var alarm_fill: MeshInstance3D
var alarm_lbl: Label3D
var final_crack: MeshInstance3D

# 2D HUD
var hook_card: Panel
var status_pill: Panel
var status_lbl: Label
var status_sb: StyleBoxFlat
var end_card: Panel

func _ready() -> void:
	load_kit_fonts()
	build_world(Color(0.08, 0.09, 0.15), Color(0.24, 0.26, 0.36), 0.54, 1.02)
	build_light_rig(
		Color(1.0, 0.92, 0.84), 1.15, Vector3(-36, -24, 0),
		Color(0.55, 0.78, 1.0), 0.75, Vector3(-20, 148, 0),
		Color(0.75, 0.62, 0.70), 0.28
	)
	build_split_room()
	build_morning_closeup()
	build_hud()
	make_camera()
	update_scene(0.0)

func build_split_room() -> void:
	split_stage = Node3D.new()
	add_child(split_stage)

	# Floor: cozy warm plum on left, stark cold blue-grey on right
	box(Vector3(5.0, 0.14, 6.0), Color(0.24, 0.17, 0.28), Vector3(-2.5, -0.07, 0), split_stage, clay(Color(0.24, 0.17, 0.28), 0.78))
	box(Vector3(5.0, 0.14, 6.0), Color(0.32, 0.38, 0.46), Vector3(2.5, -0.07, 0), split_stage, clay(Color(0.32, 0.38, 0.46), 0.76))

	# Back walls: cozy midnight indigo left, cold clinical pale-blue right
	box(Vector3(5.0, 5.0, 0.14), Color(0.16, 0.14, 0.28), Vector3(-2.5, 2.5, -1.6), split_stage, clay(Color(0.16, 0.14, 0.28), 0.86))
	box(Vector3(5.0, 5.0, 0.14), Color(0.54, 0.64, 0.74), Vector3(2.5, 2.5, -1.6), split_stage, clay(Color(0.54, 0.64, 0.74), 0.84))

	# Transparent glass divider wall right down the center (x = 0) with crisp metallic frame
	var m_glass := unshaded(Color(0.72, 0.92, 1.0, 0.22))
	var gp := box(Vector3(0.04, 3.6, 3.2), Color(0.72, 0.92, 1.0, 0.22), Vector3(0, 1.8, -0.1), split_stage, m_glass)
	gp.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m_frame := gloss(Color(0.82, 0.86, 0.92), 0.25)
	var gf1 := box(Vector3(0.07, 3.6, 0.07), Color(0.82, 0.86, 0.92), Vector3(0, 1.8, 1.48), split_stage, m_frame)
	gf1.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var gf2 := box(Vector3(0.07, 3.6, 0.07), Color(0.82, 0.86, 0.92), Vector3(0, 1.8, -1.55), split_stage, m_frame)
	gf2.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	# Left digital wall clock (11:58 PM -> 1:14 AM -> 2:41 AM)
	box(Vector3(1.06, 0.38, 0.08), Color(0.07, 0.07, 0.12), Vector3(-0.78, 2.10, -1.48), split_stage, gloss(Color(0.07, 0.07, 0.12), 0.25))
	left_clock_lbl = label3d("11:58 PM", 70, Color(0.45, 0.92, 1.0), Vector3(-0.78, 2.10, -1.42), split_stage, font_black)
	label3d("TONIGHT", 46, Color(0.84, 0.78, 0.96), Vector3(-0.78, 2.40, -1.46), split_stage, font_bold)

	# Right digital wall clock (7:00 AM)
	box(Vector3(1.06, 0.38, 0.08), Color(0.09, 0.10, 0.14), Vector3(0.78, 2.10, -1.48), split_stage, gloss(Color(0.09, 0.10, 0.14), 0.25))
	label3d("7:00 AM", 70, Color(1.0, 0.30, 0.32), Vector3(0.78, 2.10, -1.42), split_stage, font_black)
	label3d("TOMORROW", 46, Color(0.14, 0.18, 0.26), Vector3(0.78, 2.40, -1.46), split_stage, font_bold)

	# Cozy cushion & glowing NEXT EPISODE remote on the left
	box(Vector3(1.05, 0.24, 0.95), Color(0.42, 0.26, 0.56), Vector3(-0.78, 0.12, 0.05), split_stage, fabric(Color(0.42, 0.26, 0.56)))
	var remote := Node3D.new()
	remote.position = Vector3(-0.76, 0.32, 0.68)
	remote.rotation_degrees = Vector3(-28, 12, 0)
	split_stage.add_child(remote)
	box(Vector3(0.76, 0.10, 0.36), Color(0.12, 0.13, 0.18), Vector3.ZERO, remote, gloss(Color(0.12, 0.13, 0.18), 0.25))
	remote_btn_mat = glow_mat(Color(0.24, 0.96, 0.64), 1.45)
	box(Vector3(0.62, 0.06, 0.22), Color(0.24, 0.96, 0.64), Vector3(0, 0.06, 0), remote, remote_btn_mat)
	var rlbl := label3d("NEXT EP", 54, Color(0.04, 0.14, 0.09), Vector3(0, 0.098, 0), remote, font_black)
	rlbl.rotation_degrees.x = -90.0

	# Left warm practical glow + Right cold harsh light
	omni(Color(0.55, 0.42, 1.0), 1.5, 4.0, Vector3(-1.2, 1.5, 0.8), false)
	omni(Color(0.75, 0.90, 1.0), 1.7, 4.0, Vector3(1.2, 1.8, 0.8), false)

	# Present-Kip (left, bright-eyed, 85% full, fluffy steam ears)
	present_kip = KipRig.new()
	present_kip.build(false, 0.85, 0.92)
	present_kip.position = Vector3(-0.78, 0.24, 0.05)
	present_kip.rotation_degrees.y = 14.0
	split_stage.add_child(present_kip)

	# Cheerful tiny glowing thumbs-up badge for Present-Kip's betrayal beat (4.1-5.1s)
	thumbs_up_node = Node3D.new()
	thumbs_up_node.position = Vector3(-0.56, 1.48, 0.35)
	thumbs_up_node.visible = false
	split_stage.add_child(thumbs_up_node)
	box(Vector3(0.80, 0.30, 0.05), Color(0.20, 0.96, 0.62), Vector3(0, 0, -0.01), thumbs_up_node, glow_mat(Color(0.20, 0.96, 0.62), 1.25))
	box(Vector3(0.74, 0.24, 0.06), Color(0.06, 0.14, 0.12), Vector3.ZERO, thumbs_up_node, unshaded(Color(0.06, 0.14, 0.12)))
	label3d("YOU GOT THIS!", 44, Color(0.36, 1.0, 0.72), Vector3(0, 0, 0.04), thumbs_up_node, font_black)

	# Tomorrow-Kip (right, cracked, eyebags, 10% liquid, jagged steam ears) pressed near glass!
	tomorrow_kip = KipRig.new()
	tomorrow_kip.build(true, 0.12, 0.92)
	tomorrow_kip.position = Vector3(0.62, 0.14, 0.10)
	tomorrow_kip.rotation_degrees.y = -48.0
	split_stage.add_child(tomorrow_kip)
	contact_shadow(0.46, Vector3(0.62, 0.01, 0.10), split_stage, 0.35)

	# Desperate "NO! STOP!" bubble on Tomorrow-Kip's side of the glass
	no_bubble = Node3D.new()
	no_bubble.position = Vector3(0.68, 1.48, 0.30)
	no_bubble.visible = false
	split_stage.add_child(no_bubble)
	box(Vector3(0.78, 0.30, 0.05), Color(1.0, 0.24, 0.28), Vector3(0, 0, -0.01), no_bubble, glow_mat(Color(1.0, 0.24, 0.28), 1.35))
	box(Vector3(0.72, 0.24, 0.06), Color(0.16, 0.04, 0.06), Vector3.ZERO, no_bubble, unshaded(Color(0.16, 0.04, 0.06)))
	label3d("NO!! STOP!!", 52, Color(1.0, 0.90, 0.90), Vector3(0, 0, 0.04), no_bubble, font_black)

func build_morning_closeup() -> void:
	# Beat 3 (7.5-10.5s): Harsh cold 7:00 AM close-up of cracked Tomorrow-Kip + giant silent ALARM IN 19 MIN bar
	morning_stage = Node3D.new()
	morning_stage.visible = false
	add_child(morning_stage)

	box(Vector3(10.0, 6.0, 0.14), Color(0.56, 0.66, 0.76), Vector3(0, 2.5, -1.6), morning_stage, clay(Color(0.56, 0.66, 0.76), 0.85))
	box(Vector3(10.0, 0.14, 6.0), Color(0.36, 0.42, 0.50), Vector3(0, -0.07, 0), morning_stage, clay(Color(0.36, 0.42, 0.50), 0.75))

	# Giant red flashing "ALARM IN 19 MIN" overhead bar in 3D space
	var bar_root := Node3D.new()
	bar_root.position = Vector3(0, 1.78, -0.65)
	morning_stage.add_child(bar_root)
	alarm_bar_mat = glow_mat(Color(1.0, 0.18, 0.22), 1.45)
	box(Vector3(1.66, 0.38, 0.08), Color(1.0, 0.18, 0.22), Vector3(0, 0, -0.01), bar_root, alarm_bar_mat)
	box(Vector3(1.58, 0.30, 0.09), Color(0.14, 0.03, 0.05), Vector3.ZERO, bar_root, unshaded(Color(0.14, 0.03, 0.05)))
	alarm_fill = box(Vector3(1.50, 0.24, 0.02), Color(1.0, 0.20, 0.24), Vector3(0, 0, 0.05), bar_root, alarm_bar_mat)
	alarm_lbl = label3d("ALARM IN 19 MIN", 64, Color(1.0, 0.96, 0.96), Vector3(0, 0, 0.08), bar_root, font_black)

	# Cracked Tomorrow-Kip staring dead-eyed straight into the camera
	closeup_kip = KipRig.new()
	closeup_kip.build(true, 0.10, 1.18)
	closeup_kip.position = Vector3(0.0, 0.0, 0.15)
	for cn in closeup_kip.crack_nodes:
		cn.visible = true
	final_crack = box(Vector3(0.020, 0.30, 0.025), Color.BLACK, Vector3(0.04, 0.62, 0.34), closeup_kip.mug_pivot, unshaded(Color(0.10, 0.12, 0.18)))
	final_crack.rotation_degrees = Vector3(0, 6, 18)
	final_crack.visible = false
	morning_stage.add_child(closeup_kip)
	contact_shadow(0.55, Vector3(0.0, 0.01, 0.15), morning_stage, 0.40)

func build_hud() -> void:
	build_series_tag("DDD // KIP", Color(0.92, 0.90, 0.98, 0.55))

	hook_card = Panel.new()
	var hsb := StyleBoxFlat.new()
	hsb.bg_color = Color(0.08, 0.08, 0.14, 0.95)
	hsb.border_color = Color(0.42, 0.88, 1.0, 0.95)
	hsb.set_border_width_all(5)
	hsb.set_corner_radius_all(26)
	hook_card.add_theme_stylebox_override("panel", hsb)
	hook_card.size = Vector2(888, 152)
	hook_card.position = Vector2(56, 118)
	ui.add_child(hook_card)
	var h1 := mk_label("Stay up.", 46, Color(0.98, 0.98, 1.0), Vector2(0, 14), font_black)
	h1.size = Vector2(888, 56)
	h1.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hook_card.add_child(h1)
	var h2 := mk_label("TOMORROW-YOU CAN HANDLE IT.", 42, Color(0.45, 0.92, 1.0), Vector2(0, 78), font_black)
	h2.size = Vector2(888, 60)
	h2.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hook_card.add_child(h2)

	status_pill = Panel.new()
	status_sb = StyleBoxFlat.new()
	status_sb.bg_color = Color(0.09, 0.09, 0.15, 0.93)
	status_sb.border_color = Color(0.45, 0.90, 1.0, 0.95)
	status_sb.set_border_width_all(4)
	status_sb.set_corner_radius_all(20)
	status_pill.add_theme_stylebox_override("panel", status_sb)
	status_pill.size = Vector2(820, 72)
	status_pill.position = Vector2(90, 292)
	status_pill.pivot_offset = Vector2(410, 36)
	ui.add_child(status_pill)
	status_lbl = mk_label("11:58 PM  •  JUST ONE MORE EPISODE", 30, Color(0.92, 0.96, 1.0), Vector2(0, 15), font_black)
	status_lbl.size = Vector2(820, 46)
	status_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	status_pill.add_child(status_lbl)

	end_card = Panel.new()
	var dsb := StyleBoxFlat.new()
	dsb.bg_color = Color(0.09, 0.06, 0.09, 0.96)
	dsb.border_color = Color(1.0, 0.24, 0.28, 0.95)
	dsb.set_border_width_all(5)
	dsb.set_corner_radius_all(26)
	end_card.add_theme_stylebox_override("panel", dsb)
	end_card.size = Vector2(872, 144)
	end_card.position = Vector2(64, 1315)
	end_card.pivot_offset = Vector2(436, 72)
	end_card.visible = false
	ui.add_child(end_card)
	var el := mk_label("PRESENT-YOU HAS LEFT THE CHAT.", 40, Color(1.0, 0.36, 0.38), Vector2(0, 46), font_black)
	el.size = Vector2(872, 64)
	el.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	end_card.add_child(el)

func update_scene(t: float) -> void:
	update_series_tag(t)

	if t < CUT_T:
		split_stage.visible = true
		morning_stage.visible = false
		end_card.visible = false

		present_kip.animate_steam(t, 0.0)
		tomorrow_kip.animate_steam(t, 0.035)

		# Present-Kip taps NEXT EPISODE at 0.85s, turns & gives cheerful thumbs-up at 4.1s, taps PLAY again at 5.4s!
		var tap1 := sin(seg(t, 0.72, 1.05) * PI)
		var tap2 := sin(seg(t, 5.25, 5.60) * PI)
		var tap := maxf(tap1, tap2)
		present_kip.hand_r.position = Vector3(0.32, 0.22 - tap * 0.14, 0.42 + tap * 0.16)
		remote_btn_mat.emission_energy_multiplier = 1.35 + tap * 1.4

		var look_over := ease_io(seg(t, 3.85, 4.25)) * (1.0 - ease_io(seg(t, 4.95, 5.30)))
		present_kip.rotation_degrees.y = lerpf(14.0, 56.0, look_over)
		present_kip.mug_pivot.position.y = absf(sin(t * 4.5)) * 0.035
		thumbs_up_node.visible = t >= 4.10 and t < 5.15
		if thumbs_up_node.visible:
			var tu := back_out(seg(t, 4.10, 4.35))
			thumbs_up_node.scale = Vector3.ONE * tu

		# Opens MID-PAIN at 1:14 AM -> jumps to 2:41 AM -> 3:39 AM!
		if t < 1.05:
			left_clock_lbl.text = "1:14 AM"
			status_lbl.text = "1:14 AM  •  ONE MORE EPISODE"
		elif t < 5.50:
			left_clock_lbl.text = "2:41 AM"
			status_lbl.text = "2:41 AM  •  JUST ONE MORE"
		else:
			left_clock_lbl.text = "3:39 AM"
			left_clock_lbl.modulate = Color(1.0, 0.42, 0.36)
			status_lbl.text = "3:39 AM  •  TOMORROW-YOU PROBLEM"
			status_sb.border_color = Color(1.0, 0.34, 0.34, 0.95)

		# Tomorrow-Kip frantically bangs on glass (1.1..3.8s) shaking head NO, then cracks & slumps at 5.55s!
		if t < 5.55:
			var bang := absf(sin(t * 11.5))
			tomorrow_kip.hand_l.position = Vector3(-0.46 - bang * 0.14, 0.36 + bang * 0.08, 0.28)
			tomorrow_kip.hand_r.position = Vector3(-0.34 - (1.0 - bang) * 0.14, 0.24 + (1.0 - bang) * 0.08, 0.36)
			tomorrow_kip.rotation_degrees.y = -48.0 + sin(t * 19.0) * 14.0
			tomorrow_kip.position.y = 0.14
			no_bubble.visible = t < 4.05
			if no_bubble.visible:
				var nu := back_out(seg(t, 0.0, 0.22))
				no_bubble.scale = Vector3.ONE * nu
			if tomorrow_kip.crack_nodes.size() >= 3:
				tomorrow_kip.crack_nodes[2].visible = false
		else:
			# Betrayal! Extra crack appears + slow-motion slump down the glass!
			no_bubble.visible = false
			if tomorrow_kip.crack_nodes.size() >= 3:
				tomorrow_kip.crack_nodes[2].visible = true
			var sl := ease_io(seg(t, 5.55, 7.20))
			tomorrow_kip.position.y = lerpf(0.14, -0.14, sl)
			tomorrow_kip.rotation_degrees.y = lerpf(-48.0, -20.0, sl)
			tomorrow_kip.rotation_degrees.z = lerpf(0.0, 12.0, sl)
			tomorrow_kip.hand_l.position = Vector3(-0.44, lerpf(0.36, 0.16, sl), 0.26)
			tomorrow_kip.hand_r.position = Vector3(-0.34, lerpf(0.24, 0.12, sl), 0.34)

		if t < 2.35:
			hook_card.visible = true
			hook_card.modulate.a = 1.0 - ease_in(seg(t, 2.05, 2.35))
			status_pill.position.y = 292.0
		else:
			hook_card.visible = false
			status_pill.position.y = lerpf(292.0, 134.0, ease_io(seg(t, 2.35, 2.75)))

		var shots := [
			{"t": 0.0, "pos": Vector3(0.0, 1.52, 5.65), "target": Vector3(0.0, 1.12, -0.35), "fov": 48.0},
			{"t": 3.8, "pos": Vector3(-0.06, 1.46, 5.35), "target": Vector3(0.0, 1.10, -0.35), "fov": 47.0},
			{"t": 7.5, "pos": Vector3(0.06, 1.40, 5.20), "target": Vector3(0.04, 1.05, -0.35), "fov": 47.0},
		]
		shot_cam(t, shots)
		if no_bubble.visible:
			face_camera(no_bubble, cam.global_position)
		if thumbs_up_node.visible:
			face_camera(thumbs_up_node, cam.global_position)
	else:
		# Beat 3: Hard cut to 7:00 AM dead-eyed close-up in DEAD SILENCE!
		split_stage.visible = false
		morning_stage.visible = true
		hook_card.visible = false
		status_pill.visible = true
		status_pill.position.y = 134.0
		status_lbl.text = "7:00 AM  •  SLEEP: 3 HRS 41 MIN"
		status_sb.border_color = Color(1.0, 0.24, 0.28, 0.95)

		closeup_kip.animate_steam(t, 0.05)
		# Subtle nervous eye twitch on left lid
		var twitch := 0.035 if (fmod(t, 1.15) > 0.92 and fmod(t, 1.15) < 1.04) else 0.0
		closeup_kip.lid_l.position.y = 0.048 - twitch
		closeup_kip.lid_r.position.y = 0.048

		# Silent pulsing red ALARM IN 19 MIN overhead bar
		var pulse := 0.95 + 0.85 * absf(sin(t * 7.5))
		alarm_bar_mat.emission_energy_multiplier = pulse

		end_card.visible = false
		# Silent visual escalation at 8.75s: timer silently ticks 19 -> 18 MIN + fresh crack silently appears on mug!
		if t >= 8.75:
			alarm_lbl.text = "ALARM IN 18 MIN"
			final_crack.visible = true
		else:
			alarm_lbl.text = "ALARM IN 19 MIN"
			final_crack.visible = false

		var shots2 := [
			{"t": CUT_T, "pos": Vector3(0.0, 0.96, 3.55), "target": Vector3(0.0, 0.86, 0.0), "fov": 48.0, "cut": true},
			{"t": 10.5,  "pos": Vector3(0.0, 0.92, 3.30), "target": Vector3(0.0, 0.84, 0.0), "fov": 46.0},
		]
		shot_cam(t, shots2)

func _process(_d: float) -> void:
	var t := frame / FPS
	update_scene(t)
	frame += 1
	if frame > int(round(TOTAL * FPS)):
		get_tree().quit()
