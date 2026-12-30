extends Node3D
# Dispatcher: picks the episode scene script from `-- episode=<id>` user args (default: first bank entry).

const EPISODES := {
	"godot_04_loading_life": "res://episodes/godot_04_loading_life.gd",
	"godot_05_five_min_snooze": "res://episodes/godot_05_five_min_snooze.gd",
	"godot_06_3am_brain": "res://episodes/godot_06_3am_brain.gd",
	"godot_07_top_of_hour": "res://episodes/godot_07_top_of_hour.gd",
	"godot_08_sunday_monday": "res://episodes/godot_08_sunday_monday.gd",
	"godot_09_physics_todo": "res://episodes/godot_09_physics_todo.gd",
	"godot_10_physics_willpower": "res://episodes/godot_10_physics_willpower.gd",
	"godot_11_world_snooze_tax": "res://episodes/godot_11_world_snooze_tax.gd",
	"godot_12_volt_charger": "res://episodes/godot_12_volt_charger.gd",
	"godot_13_pip_garbage_draft": "res://episodes/godot_13_pip_garbage_draft.gd",
	"godot_14_kip_tomorrow_you": "res://episodes/godot_14_kip_tomorrow_you.gd",
	# Soft look (opt-in): Forward+ on software Vulkan, see render_episode.py SOFT_EPISODES.
	"godot_09_soft": "res://episodes/godot_09_soft.gd",
	"godot_10_soft": "res://episodes/godot_10_soft.gd",
	# Jan boost candidates (31 Dec 2026)
	"godot_17_quick_call": "res://episodes/godot_17_quick_call.gd",
	# Jan boost candidates (31 Dec 2026)
	"godot_16_quick_sync": "res://episodes/godot_16_quick_sync.gd",
	# Jan boost candidates (31 Dec 2026)
	"godot_15_got_a_sec": "res://episodes/godot_15_got_a_sec.gd",
}

func _ready() -> void:
	var ep := "godot_04_loading_life"
	for a in OS.get_cmdline_user_args():
		var s := a.trim_prefix("--")
		if s.begins_with("episode="):
			ep = s.substr(8)
	if not EPISODES.has(ep):
		push_error("unknown episode: " + ep)
		get_tree().quit(2)
		return
	var node := Node3D.new()
	node.name = "Episode"
	node.set_script(load(EPISODES[ep]))
	add_child(node)
