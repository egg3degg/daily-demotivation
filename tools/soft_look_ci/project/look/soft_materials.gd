extends RefCounted
class_name SoftMaterials
# Materials for the soft look. Works on Compatibility and Forward+.

# Matte floor: high roughness, low specular, so the light falloff is a smooth gradient.
static func matte_floor(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = 0.92
	m.metallic = 0.0
	m.metallic_specular = 0.25
	return m

# Satin ball: coloured body, broad soft highlight, a faint clear coat for roundness,
# almost no emission so the shading (not a flat glow) describes the sphere.
static func satin_ball(c: Color, rough := 0.38) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	m.metallic = 0.0
	m.metallic_specular = 0.55
	m.clearcoat_enabled = true
	m.clearcoat = 0.35
	m.clearcoat_roughness = 0.25
	return m

# Soft glowing ring: lit body plus gentle emission, kept below clipping.
static func soft_glow(c: Color, e := 0.6, rough := 0.55) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	m.metallic_specular = 0.3
	m.emission_enabled = true
	m.emission = c
	m.emission_energy_multiplier = e
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m

# Soft blob shadow texture: radial gradient, dark centre fading to transparent.
static func blob_texture(size := 128, power := 1.6) -> ImageTexture:
	var img := Image.create(size, size, false, Image.FORMAT_RGBA8)
	for y in size:
		for x in size:
			var dx := (float(x) + 0.5) / float(size) * 2.0 - 1.0
			var dy := (float(y) + 0.5) / float(size) * 2.0 - 1.0
			var d := sqrt(dx * dx + dy * dy)
			var a := clampf(1.0 - d, 0.0, 1.0)
			a = pow(a, power)
			img.set_pixel(x, y, Color(0, 0, 0, a))
	return ImageTexture.create_from_image(img)

static func blob_material(tex: Texture2D, strength := 0.45, tint := Color(0.05, 0.06, 0.10)) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_texture = tex
	m.albedo_color = Color(tint.r, tint.g, tint.b, strength)
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m
