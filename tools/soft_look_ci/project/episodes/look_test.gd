extends "res://episodes/godot_09_physics_todo.gd"

func arg(name: String, def: String) -> String:
	for a in OS.get_cmdline_user_args():
		if a.trim_prefix("--").begins_with(name + "="):
			return a.trim_prefix("--").substr(name.length() + 1)
	return def

func _ready() -> void:
	super._ready()
	var mode := arg("look", "base")
	print("LOOKMODE ", mode, " args ", OS.get_cmdline_user_args())
	if mode == "base":
		return
	env.ssao_enabled = true
	env.ssao_radius = 0.6
	env.ssao_intensity = 3.0
	if mode.contains("sdfgi"):
		env.sdfgi_enabled = true
		env.sdfgi_use_occlusion = true
	if mode.contains("ssil"):
		env.ssil_enabled = true
	if mode.contains("pcss"):
		var key: DirectionalLight3D = lights["key"]
		key.light_angular_distance = 4.0
		key.shadow_blur = 2.0
		RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_HIGH)
		RenderingServer.positional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_HIGH)
