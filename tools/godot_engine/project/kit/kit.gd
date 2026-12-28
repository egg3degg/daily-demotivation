extends Node3D
# DDD Godot 4.8 visual kit (Compatibility renderer, headless-safe via xvfb + llvmpipe).
# Episodes extend this script. Provides: easing helpers, clay / matte-gloss materials, mesh builders,
# a multi-light rig (warm key + cool rim + bounce fill + shadow-casting key), soft contact-shadow discs,
# crisp HUD text and correctly oriented Label3D text, and a shot-based camera (cuts, dolly, push, shake).

var cam: Camera3D
var env: Environment
var font_bold: FontVariation
var font_black: FontVariation
var font_round: FontVariation
var ui: CanvasLayer
var tag: Label
var lights := {}

const C_BLOB := Color(0.36, 0.60, 0.77)
const C_INK := Color(0.09, 0.09, 0.11)

# ---------------------------------------------------------------- easing
func clamp01(x: float) -> float: return clampf(x, 0.0, 1.0)
func seg(t: float, a: float, b: float) -> float: return clamp01((t - a) / maxf(1e-5, b - a))
func ease_io(u: float) -> float: u = clamp01(u); return u * u * (3.0 - 2.0 * u)
func ease_out(u: float) -> float: u = clamp01(u); return 1.0 - pow(1.0 - u, 3.0)
func ease_in(u: float) -> float: u = clamp01(u); return u * u * u
func back_out(u: float, s := 1.7) -> float:
	u = clamp01(u) - 1.0
	return 1.0 + u * u * ((s + 1.0) * u + s)
func lerp3(a: Vector3, b: Vector3, u: float) -> Vector3: return a + (b - a) * u
# damped spring impulse: 0 before t0, rings out after
func spring(t: float, t0: float, freq := 9.0, decay := 6.0) -> float:
	if t < t0: return 0.0
	var d := t - t0
	return sin(d * freq * TAU * 0.25) * exp(-d * decay)

# ---------------------------------------------------------------- fonts
func load_font(path: String, wght: int) -> FontVariation:
	var f := FontVariation.new()
	f.base_font = load(path)
	var ts := TextServerManager.get_primary_interface()
	f.variation_opentype = { ts.name_to_tag("wght"): wght }
	return f

func load_kit_fonts() -> void:
	font_bold = load_font("res://fonts/Nunito.ttf", 800)
	font_black = load_font("res://fonts/Nunito.ttf", 900)
	font_round = load_font("res://fonts/Baloo2.ttf", 800)

# ---------------------------------------------------------------- materials
# Clay: soft matte with a broad, weak highlight and a gentle rim so the silhouette separates from the set.
func clay(c: Color, rough := 0.72) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	m.metallic = 0.0
	m.metallic_specular = 0.35
	m.rim_enabled = true
	m.rim = 0.35
	m.rim_tint = 0.6
	return m

# Matte-gloss: props like phones, clocks, plastic buttons. Tighter highlight, still not mirror-like.
func gloss(c: Color, rough := 0.28) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	m.metallic = 0.0
	m.metallic_specular = 0.7
	m.rim_enabled = true
	m.rim = 0.2
	m.rim_tint = 0.3
	return m

func fabric(c: Color) -> StandardMaterial3D:
	var m := clay(c, 0.95)
	m.rim = 0.5
	m.rim_tint = 0.8
	return m

func unshaded(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	if c.a < 0.999:
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	return m

func glow_mat(c: Color, e := 1.0) -> StandardMaterial3D:
	var m := unshaded(c)
	m.emission_enabled = true
	m.emission = c
	m.emission_energy_multiplier = e
	return m

# ---------------------------------------------------------------- meshes
func mi(mesh: Mesh, m: Material, pos := Vector3.ZERO, parent: Node = null) -> MeshInstance3D:
	var n := MeshInstance3D.new()
	n.mesh = mesh
	n.material_override = m
	n.position = pos
	(parent if parent else self).add_child(n)
	return n

func box(size: Vector3, c: Color, pos: Vector3, parent: Node = null, m: Material = null) -> MeshInstance3D:
	var b := BoxMesh.new(); b.size = size
	return mi(b, m if m else clay(c), pos, parent)

func sph(r: float, c: Color, pos: Vector3, parent: Node = null, squash := Vector3.ONE, m: Material = null) -> MeshInstance3D:
	var s := SphereMesh.new(); s.radius = r; s.height = r * 2.0; s.radial_segments = 48; s.rings = 24
	var n := mi(s, m if m else clay(c), pos, parent)
	n.scale = squash
	return n

func cyl(r: float, h: float, c: Color, pos: Vector3, parent: Node = null, m: Material = null) -> MeshInstance3D:
	var s := CylinderMesh.new(); s.top_radius = r; s.bottom_radius = r; s.height = h; s.radial_segments = 48
	return mi(s, m if m else clay(c), pos, parent)

func capsule(r: float, h: float, c: Color, pos: Vector3, parent: Node = null) -> MeshInstance3D:
	var s := CapsuleMesh.new(); s.radius = r; s.height = h; s.radial_segments = 32; s.rings = 8
	return mi(s, clay(c), pos, parent)

func torus(inner: float, outer: float, c: Color, pos: Vector3, parent: Node = null) -> MeshInstance3D:
	var s := TorusMesh.new(); s.inner_radius = inner; s.outer_radius = outer; s.rings = 48; s.ring_segments = 24
	return mi(s, clay(c), pos, parent)

func quad(size: Vector2, m: Material, pos: Vector3, parent: Node = null) -> MeshInstance3D:
	var q := QuadMesh.new(); q.size = size
	return mi(q, m, pos, parent)

# Soft round contact shadow: concentric translucent discs (cheap fake blur that works in Compatibility).
func contact_shadow(radius: float, pos: Vector3, parent: Node = null, strength := 0.34, flat := Vector3(1, 1, 1)) -> Node3D:
	var root := Node3D.new(); root.position = pos; (parent if parent else self).add_child(root)
	var steps := 5
	for i in steps:
		var k := float(i) / float(steps - 1)
		var r := radius * lerpf(1.25, 0.7, k)
		var a := strength * lerpf(0.10, 0.30, k)
		var d := cyl(r, 0.004, Color(0, 0, 0, a), Vector3(0, 0.002 * i, 0), root, unshaded(Color(0.02, 0.02, 0.04, a)))
		d.scale = flat
		d.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return root

# ---------------------------------------------------------------- lighting
func build_world(bg: Color, amb: Color, amb_energy := 0.45, exposure := 0.95) -> void:
	var we := WorldEnvironment.new()
	env = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = bg
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = amb
	env.ambient_light_energy = amb_energy
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = exposure
	env.tonemap_white = 4.0
	we.environment = env
	add_child(we)

# Multi-light rig. key casts shadows; rim separates the subject; bounce lifts the shadow side; practical is optional.
func build_light_rig(key_col := Color(1.0, 0.90, 0.78), key_e := 1.25, key_rot := Vector3(-42, -32, 0),
		rim_col := Color(0.62, 0.76, 1.0), rim_e := 0.9, rim_rot := Vector3(-18, 150, 0),
		bounce_col := Color(1.0, 0.82, 0.70), bounce_e := 0.35) -> void:
	var key := DirectionalLight3D.new()
	key.rotation_degrees = key_rot
	key.light_color = key_col
	key.light_energy = key_e
	key.shadow_enabled = true
	key.shadow_blur = 2.0
	key.directional_shadow_max_distance = 20.0
	add_child(key)
	lights["key"] = key
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = rim_rot
	rim.light_color = rim_col
	rim.light_energy = rim_e
	rim.shadow_enabled = false
	add_child(rim)
	lights["rim"] = rim
	var bounce := DirectionalLight3D.new()
	bounce.rotation_degrees = Vector3(38, 20, 0)
	bounce.light_color = bounce_col
	bounce.light_energy = bounce_e
	bounce.shadow_enabled = false
	add_child(bounce)
	lights["bounce"] = bounce

func omni(col: Color, energy: float, rng: float, pos: Vector3, shadows := false) -> OmniLight3D:
	var o := OmniLight3D.new()
	o.light_color = col
	o.light_energy = energy
	o.omni_range = rng
	o.position = pos
	o.shadow_enabled = shadows
	add_child(o)
	return o

func make_camera() -> void:
	cam = Camera3D.new()
	cam.near = 0.05
	cam.far = 60.0
	add_child(cam)
	cam.current = true

# ---------------------------------------------------------------- text
# 3D text. Label3D reads correctly when its +Z faces the camera; never give it a negative scale
# (that mirrors the glyphs). face_camera() yaws the label toward the camera instead.
func label3d(text: String, size: int, c: Color, pos: Vector3, parent: Node, font: Font = null) -> Label3D:
	var l := Label3D.new()
	l.text = text
	l.font = font if font else font_black
	l.font_size = size
	l.pixel_size = 0.002
	l.modulate = c
	l.outline_size = 0
	l.position = pos
	l.shaded = false
	l.double_sided = false
	l.billboard = BaseMaterial3D.BILLBOARD_DISABLED
	l.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	parent.add_child(l)
	return l

func face_camera(l: Node3D, cam_pos: Vector3) -> void:
	var d := cam_pos - l.global_position
	l.rotation = Vector3(0, atan2(d.x, d.z), 0)

func mk_label(text: String, size: int, c: Color, pos: Vector2, f: Font) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_override("font", f)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", c)
	l.position = pos
	return l

func rrect(size: Vector2, c: Color, pos: Vector2, radius: int, parent: Node) -> Panel:
	var p := Panel.new()
	var sb := StyleBoxFlat.new(); sb.bg_color = c; sb.set_corner_radius_all(radius)
	p.add_theme_stylebox_override("panel", sb)
	p.size = size; p.position = pos
	parent.add_child(p)
	return p

# Subtle series marker, visible only in the first second.
func build_series_tag(txt := "DDD // BLOB", col := Color(0.92, 0.92, 0.95, 0.55)) -> void:
	ui = CanvasLayer.new(); add_child(ui)
	tag = mk_label(txt, 34, col, Vector2(56, 64), font_bold)
	ui.add_child(tag)

func update_series_tag(t: float, fade_from := 0.8, fade_to := 1.15) -> void:
	if tag:
		tag.modulate.a = 0.55 * (1.0 - ease_io(seg(t, fade_from, fade_to)))

# ---------------------------------------------------------------- camera
func look_cam(pos: Vector3, target: Vector3, fov: float) -> void:
	cam.fov = fov
	cam.look_at_from_position(pos, target, Vector3.UP)

# Shot list: array of {t, pos, target, fov, cut(optional true = hard cut at t)}.
# Between keys the camera dollies with smooth easing; a key with cut=true jumps.
func shot_cam(t: float, shots: Array, shake := Vector3.ZERO) -> void:
	var i := 0
	for k in shots.size():
		if t >= float(shots[k]["t"]): i = k
	var a: Dictionary = shots[i]
	var pos: Vector3 = a["pos"]; var tgt: Vector3 = a["target"]; var fov: float = a["fov"]
	if i + 1 < shots.size():
		var b: Dictionary = shots[i + 1]
		if not b.get("cut", false):
			var u := ease_io(seg(t, float(a["t"]), float(b["t"])))
			pos = lerp3(pos, b["pos"], u)
			tgt = lerp3(tgt, b["target"], u)
			fov = lerpf(fov, float(b["fov"]), u)
	look_cam(pos + shake, tgt + shake * 0.3, fov)
