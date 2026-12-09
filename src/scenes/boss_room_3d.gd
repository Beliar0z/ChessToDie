# res://src/scenes/boss_room_3d.gd
# GDScript / boss_room_3d.gd / Godot 4.7 Forward+ / Modular 3D Boss Room (Approach / Victory Loop / Defeat Cutscene)
class_name BossRoom3D
extends Node3D

const TAVERN_SCENE_PATH: String = "res://assets/ui/tavern_hub_3d.tscn"
const GAME_SCENE_PATH: String = "res://assets/ui/game_scene.tscn"
const PBR_TEX_DIR: String = "res://assets/textures/pbr/"
const TAVERN_MODELS_DIR: String = "res://assets/models/tavern/"
const VIGNETTE_SHADER_PATH: String = "res://assets/shaders/cinematic_vignette.gdshader"
const CAMPAIGN_STATE_SCRIPT_PATH: String = "res://src/core/campaign_state.gd"
const BOSS_DB_SCRIPT_PATH: String = "res://src/core/boss_database.gd"

const BOSS_FALLBACK_NAMES: Array[String] = [
	"Naamah", "Lilith", "Adramalech", "Baal", "Belphegor",
	"Asmodeus", "Astaroth", "Lucifuge Rofocale", "Beelzebub", "Satan & Moloch"
]
const BOSS_FALLBACK_COLORS: Array[Color] = [
	Color("#E11D48"), Color("#A855F7"), Color("#22C55E"), Color("#38BDF8"), Color("#F59E0B"),
	Color("#EF4444"), Color("#8B5CF6"), Color("#6366F1"), Color("#84CC16"), Color("#DC2626")
]

@onready var fps_player: FPSPlayer = $FPSPlayer
@onready var room_geometry: Node3D = $RoomGeometry
@onready var entry_door_anchor: Node3D = $EntryDoorAnchor
@onready var exit_load_trigger: Area3D = $ExitCorridor/ExitLoadTrigger
@onready var exit_loop_trigger: Area3D = $ExitCorridor/ExitLoopEndTrigger
@onready var hud_layer: CanvasLayer = $HUD

var active_boss_id: int = 1
var entry_mode: String = "APPROACH"

var _boss_entity: Node3D = null
var _boss_aura_light: OmniLight3D = null
var _throne_spotlight: SpotLight3D = null
var _table_node: StaticBody3D = null
var _exit_seal_barrier: StaticBody3D = null
var _exit_guide_node: Node3D = null
var _room_accent_lights: Array[OmniLight3D] = []
var _flicker_lights: Array[Dictionary] = []
var _energy_orb: MeshInstance3D = null

var _exit_loading_started: bool = false
var _transitioning: bool = false
var _shake_strength: float = 0.0
var _pulse_time: float = 0.0

# HUD
var _crosshair: ColorRect = null
var _prompt_panel: PanelContainer = null
var _prompt_label: Label = null
var _header_label: Label = null
var _sub_status_label: Label = null
var _flash_rect: ColorRect = null
var _fade_rect: ColorRect = null

func _ready() -> void:
	_resolve_campaign_entry()
	_build_modular_hall()
	_build_entry_boss_door()
	_build_boss_table_and_entity()
	_build_exit_corridor()
	_build_hud()
	apply_boss_room_theme(active_boss_id)
	_connect_signals()
	_apply_entry_mode()

func _process(delta: float) -> void:
	_pulse_time += delta
	if _boss_aura_light != null and _boss_entity != null and _boss_entity.visible:
		_boss_aura_light.light_energy = 3.2 + sin(_pulse_time * 3.0) * 0.65

	for fl in _flicker_lights:
		var l: OmniLight3D = fl.get("light") as OmniLight3D
		if l != null and is_instance_valid(l):
			var base_e: float = float(fl.get("base_energy", 1.8))
			var spd: float = float(fl.get("speed", 5.2))
			var amp: float = float(fl.get("amp", 0.28))
			var ph: float = float(fl.get("phase", 0.0))
			var wave: float = sin(_pulse_time * spd + ph) * 0.65 + sin(_pulse_time * spd * 2.27 + ph * 1.4) * 0.35
			l.light_energy = maxf(0.25, base_e + wave * amp)

	if _shake_strength > 0.001 and fps_player != null and fps_player.camera_3d != null:
		fps_player.camera_3d.h_offset = randf_range(-_shake_strength, _shake_strength)
		fps_player.camera_3d.v_offset = randf_range(-_shake_strength, _shake_strength)
		_shake_strength = maxf(0.0, _shake_strength - delta * 1.1)
	elif fps_player != null and fps_player.camera_3d != null:
		fps_player.camera_3d.h_offset = 0.0
		fps_player.camera_3d.v_offset = 0.0

# -------------------------------------------------------------
# CampaignState & BossDatabase Safe Helpers
# -------------------------------------------------------------

func _get_campaign() -> Variant:
	if ResourceLoader.exists(CAMPAIGN_STATE_SCRIPT_PATH):
		var sc: Script = load(CAMPAIGN_STATE_SCRIPT_PATH) as Script
		if sc != null and sc.has_method("get_instance"):
			return sc.call("get_instance")
	return null

func _resolve_campaign_entry() -> void:
	var cs: Variant = _get_campaign()
	if cs != null:
		entry_mode = String(cs.get("boss_room_entry_mode"))
		if entry_mode == "":
			entry_mode = "APPROACH"
		if entry_mode == "POST_VICTORY" or entry_mode == "POST_DEFEAT":
			active_boss_id = clampi(int(cs.get("last_battle_boss_id")), 1, 10)
		else:
			active_boss_id = clampi(int(Engine.get_meta("selected_boss_id", int(cs.get("current_boss_checkpoint")))), 1, 10)
	else:
		active_boss_id = clampi(int(Engine.get_meta("selected_boss_id", 1)), 1, 10)
		entry_mode = "APPROACH"

func _get_boss_name(boss_id: int) -> String:
	var idx: int = clampi(boss_id, 1, 10) - 1
	if ResourceLoader.exists(BOSS_DB_SCRIPT_PATH):
		var sc: Script = load(BOSS_DB_SCRIPT_PATH) as Script
		if sc != null and sc.has_method("get_boss"):
			var info: Variant = sc.call("get_boss", boss_id)
			if typeof(info) == TYPE_DICTIONARY and (info as Dictionary).has("name"):
				return String((info as Dictionary)["name"])
	return BOSS_FALLBACK_NAMES[idx]

func _get_boss_accent(boss_id: int) -> Color:
	var idx: int = clampi(boss_id, 1, 10) - 1
	if ResourceLoader.exists(BOSS_DB_SCRIPT_PATH):
		var sc: Script = load(BOSS_DB_SCRIPT_PATH) as Script
		if sc != null and sc.has_method("get_boss"):
			var info: Variant = sc.call("get_boss", boss_id)
			if typeof(info) == TYPE_DICTIONARY:
				var ui_t: Variant = (info as Dictionary).get("ui_theme", {})
				if typeof(ui_t) == TYPE_DICTIONARY and (ui_t as Dictionary).has("accent"):
					return (ui_t as Dictionary)["accent"] as Color
	return BOSS_FALLBACK_COLORS[idx]

# Modular lighting hook — subtly tints neutral room lights from BossDatabase (no invented themes)
func apply_boss_room_theme(boss_id: int) -> void:
	var accent: Color = _get_boss_accent(boss_id)
	var soft_tint: Color = Color(0.82, 0.80, 0.85).lerp(accent, 0.35)
	for l in _room_accent_lights:
		if l != null:
			l.light_color = soft_tint
	if _boss_aura_light != null:
		_boss_aura_light.light_color = accent
	if _throne_spotlight != null:
		_throne_spotlight.light_color = Color(0.95, 0.90, 0.86).lerp(accent, 0.22)

# -------------------------------------------------------------
# Modular 3D Hall Geometry (Neutral, Clean, Expandable)
# -------------------------------------------------------------

func _make_mat(col: Color, rough: float = 0.78, metal: float = 0.12, emit_col: Color = Color.BLACK, emit_energy: float = 0.0) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = col
	m.roughness = rough
	m.metallic = metal
	if emit_energy > 0.0:
		m.emission_enabled = true
		m.emission = emit_col
		m.emission_energy_multiplier = emit_energy
	return m

func _make_pbr_mat(prefix: String, uv_scale: Vector3 = Vector3(0.42, 0.42, 0.42), tint: Color = Color.WHITE, metallic: float = 0.06, normal_scale: float = 1.15) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = tint
	m.metallic = metallic
	m.roughness = 1.0
	m.uv1_triplanar = true
	m.uv1_scale = uv_scale

	var p_alb: String = PBR_TEX_DIR + prefix + "_albedo.png"
	var p_nrm: String = PBR_TEX_DIR + prefix + "_normal.png"
	var p_rgh: String = PBR_TEX_DIR + prefix + "_roughness.png"
	if ResourceLoader.exists(p_alb):
		m.albedo_texture = load(p_alb) as Texture2D
	if ResourceLoader.exists(p_nrm):
		m.normal_enabled = true
		m.normal_texture = load(p_nrm) as Texture2D
		m.normal_scale = normal_scale
	if ResourceLoader.exists(p_rgh):
		m.roughness_texture = load(p_rgh) as Texture2D
		m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
	return m

func _instantiate_glb(model_filename: String) -> Node3D:
	var full_path: String = TAVERN_MODELS_DIR + model_filename
	if ResourceLoader.exists(full_path):
		var packed: PackedScene = load(full_path) as PackedScene
		if packed != null:
			var inst: Node = packed.instantiate()
			if inst is Node3D:
				return inst as Node3D
	return null

func _register_flicker_light(light: OmniLight3D, base_energy: float, speed: float = 5.4, amp: float = 0.30, phase: float = 0.0) -> void:
	_flicker_lights.append({
		"light": light,
		"base_energy": base_energy,
		"speed": speed,
		"amp": amp,
		"phase": phase,
	})

func _add_dust_particles(parent: Node3D, node_name: String, pos: Vector3, extents: Vector3, tint: Color, amount: int = 56) -> GPUParticles3D:
	var p: GPUParticles3D = GPUParticles3D.new()
	p.name = node_name
	p.position = pos
	p.amount = amount
	p.lifetime = 9.0
	p.preprocess = 4.5
	p.visibility_aabb = AABB(-extents * 1.4, extents * 2.8)

	var pm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = extents
	pm.direction = Vector3(0.0, 1.0, 0.0)
	pm.spread = 45.0
	pm.gravity = Vector3(0.0, 0.018, 0.0)
	pm.initial_velocity_min = 0.02
	pm.initial_velocity_max = 0.07
	pm.scale_min = 0.6
	pm.scale_max = 1.4
	pm.color = tint
	p.process_material = pm

	var qm: QuadMesh = QuadMesh.new()
	qm.size = Vector2(0.036, 0.036)
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	mat.albedo_color = tint
	mat.vertex_color_use_as_albedo = true
	qm.material = mat
	p.draw_pass_1 = qm

	parent.add_child(p)
	return p

func _add_box(parent: Node3D, node_name: String, size: Vector3, pos: Vector3, mat: Material, with_col: bool = true) -> Node3D:
	var holder: Node3D = StaticBody3D.new() if with_col else Node3D.new()
	holder.name = node_name
	holder.position = pos
	parent.add_child(holder)

	var mi: MeshInstance3D = MeshInstance3D.new()
	var bm: BoxMesh = BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	holder.add_child(mi)

	if with_col:
		var cs: CollisionShape3D = CollisionShape3D.new()
		var bs: BoxShape3D = BoxShape3D.new()
		bs.size = size
		cs.shape = bs
		holder.add_child(cs)
	return holder

func _build_modular_hall() -> void:
	if room_geometry == null:
		return

	_flicker_lights.clear()
	var floor_mat: StandardMaterial3D = _make_pbr_mat("gothic_stone", Vector3(0.38, 0.38, 0.38), Color(0.76, 0.75, 0.82), 0.12, 1.25)
	var wall_mat: StandardMaterial3D = _make_pbr_mat("gothic_stone", Vector3(0.36, 0.36, 0.36), Color(0.86, 0.85, 0.92), 0.06, 1.20)
	var pillar_mat: StandardMaterial3D = _make_pbr_mat("gothic_stone", Vector3(0.50, 0.50, 0.50), Color(0.95, 0.94, 1.0), 0.10, 1.30)
	var trim_mat: StandardMaterial3D = _make_pbr_mat("dark_oak", Vector3(0.50, 0.50, 0.50), Color(0.72, 0.70, 0.78), 0.22, 1.05)

	# Main Boss Chamber: 14m wide (x -7..7), 18m deep (z -9..+9), height 6.0m
	_add_box(room_geometry, "ChamberFloor", Vector3(14.4, 0.3, 18.6), Vector3(0.0, -0.15, 0.0), floor_mat, true)
	_add_box(room_geometry, "ChamberCeiling", Vector3(14.4, 0.3, 18.6), Vector3(0.0, 6.15, 0.0), wall_mat, true)
	_add_box(room_geometry, "WallLeft", Vector3(0.3, 6.2, 18.6), Vector3(-7.15, 3.0, 0.0), wall_mat, true)
	_add_box(room_geometry, "WallRight", Vector3(0.3, 6.2, 18.6), Vector3(7.15, 3.0, 0.0), wall_mat, true)
	_add_box(room_geometry, "WallSouth", Vector3(14.4, 6.2, 0.3), Vector3(0.0, 3.0, 9.25), wall_mat, true)

	# North Wall with 3.6m archway into Exit Corridor (x: -1.8..+1.8)
	_add_box(room_geometry, "WallNorthLeft", Vector3(5.3, 6.2, 0.3), Vector3(-4.45, 3.0, -9.15), wall_mat, true)
	_add_box(room_geometry, "WallNorthRight", Vector3(5.3, 6.2, 0.3), Vector3(4.45, 3.0, -9.15), wall_mat, true)
	_add_box(room_geometry, "WallNorthLintel", Vector3(3.8, 2.2, 0.35), Vector3(0.0, 5.0, -9.15), trim_mat, true)

	# 6 Classical Stone Pillars + 6 Gothic Wall Torches (wall_torch.glb) flanking the hall
	_room_accent_lights.clear()
	var torch_idx: int = 0
	for pz in [-5.5, 0.0, 5.5]:
		for side in [-1.0, 1.0]:
			_add_box(room_geometry, "Pillar_%s_%s" % [str(side), str(pz)], Vector3(0.75, 6.0, 0.75), Vector3(side * 5.2, 3.0, pz), pillar_mat, true)
			_add_box(room_geometry, "PillarCap_%s_%s" % [str(side), str(pz)], Vector3(0.95, 0.25, 0.95), Vector3(side * 5.2, 5.8, pz), trim_mat, false)

			var torch_glb: Node3D = _instantiate_glb("wall_torch.glb")
			if torch_glb != null:
				torch_glb.name = "HallWallTorch_%d" % torch_idx
				torch_glb.position = Vector3(side * 6.96, 2.75, pz)
				torch_glb.rotation.y = PI * 0.5 if side < 0.0 else -PI * 0.5
				room_geometry.add_child(torch_glb)

			var t_light: OmniLight3D = OmniLight3D.new()
			t_light.name = "HallTorchLight_%d" % torch_idx
			t_light.position = Vector3(side * 6.25, 3.15, pz)
			t_light.light_color = Color("#FF8C42")
			t_light.light_energy = 1.9
			t_light.omni_range = 9.5
			room_geometry.add_child(t_light)
			_register_flicker_light(t_light, 1.9, 5.8 + float(torch_idx) * 0.5, 0.32, float(torch_idx) * 1.2)
			torch_idx += 1

		var l: OmniLight3D = OmniLight3D.new()
		l.position = Vector3(0.0, 4.9, pz)
		l.light_energy = 1.65
		l.omni_range = 14.0
		l.shadow_enabled = (is_equal_approx(pz, 0.0))
		l.shadow_bias = 0.05
		room_geometry.add_child(l)
		_room_accent_lights.append(l)

	# Dramatic overhead Chiaroscuro SpotLight3D raking down onto the Altar Chess Table & Boss Throne
	_throne_spotlight = SpotLight3D.new()
	_throne_spotlight.name = "BossThroneOverheadSpot"
	_throne_spotlight.position = Vector3(0.0, 5.75, -0.75)
	_throne_spotlight.light_color = Color("#FFE6CC")
	_throne_spotlight.light_energy = 6.2
	_throne_spotlight.spot_range = 12.0
	_throne_spotlight.spot_angle = 36.0
	_throne_spotlight.spot_angle_attenuation = 1.25
	_throne_spotlight.shadow_enabled = true
	_throne_spotlight.shadow_bias = 0.04
	room_geometry.add_child(_throne_spotlight)
	_throne_spotlight.look_at(Vector3(0.0, 0.85, -0.75), Vector3.FORWARD)

	# Floating golden dust motes in Boss Chamber
	_add_dust_particles(room_geometry, "BossChamberDust", Vector3(0.0, 2.5, 0.0), Vector3(6.2, 2.2, 8.0), Color(0.96, 0.84, 0.58, 0.42), 64)

	# Dark ash / shadow mist drifting slowly around the Boss Throne
	_add_throne_ash_particles(room_geometry, Vector3(0.0, 1.45, -1.65))

func _add_throne_ash_particles(parent: Node3D, pos: Vector3) -> GPUParticles3D:
	var p: GPUParticles3D = GPUParticles3D.new()
	p.name = "BossThroneDarkAsh"
	p.position = pos
	p.amount = 48
	p.lifetime = 6.5
	p.preprocess = 3.5
	p.visibility_aabb = AABB(Vector3(-3.0, -1.6, -2.5), Vector3(6.0, 4.5, 5.0))

	var pm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = Vector3(1.9, 0.9, 1.5)
	pm.direction = Vector3(0.0, 1.0, 0.15)
	pm.spread = 52.0
	pm.gravity = Vector3(0.0, 0.04, 0.0)
	pm.initial_velocity_min = 0.05
	pm.initial_velocity_max = 0.18
	pm.scale_min = 0.7
	pm.scale_max = 1.8
	pm.color = Color(0.08, 0.06, 0.10, 0.62)
	p.process_material = pm

	var qm: QuadMesh = QuadMesh.new()
	qm.size = Vector2(0.085, 0.085)
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	mat.albedo_color = Color(0.09, 0.07, 0.11, 0.58)
	mat.vertex_color_use_as_albedo = true
	qm.material = mat
	p.draw_pass_1 = qm

	parent.add_child(p)
	return p

func _build_entry_boss_door() -> void:
	if entry_door_anchor == null:
		return
	for ch in entry_door_anchor.get_children():
		ch.queue_free()

	var model_path: String = "res://assets/models/door_%02d.glb" % active_boss_id
	var loaded: Node = null
	if ResourceLoader.exists(model_path):
		var packed: PackedScene = load(model_path) as PackedScene
		if packed != null:
			loaded = packed.instantiate()
	if loaded != null:
		if loaded is Node3D:
			(loaded as Node3D).scale = Vector3(0.85, 0.85, 0.85)
			(loaded as Node3D).rotation.y = PI
		entry_door_anchor.add_child(loaded)
	else:
		var accent: Color = _get_boss_accent(active_boss_id)
		_add_box(entry_door_anchor, "FallbackEntryDoor", Vector3(2.4, 3.8, 0.35), Vector3(0.0, 1.9, 0.0), _make_mat(accent.darkened(0.4), 0.4, 0.2, accent, 0.9), false)

func _build_boss_table_and_entity() -> void:
	if room_geometry == null:
		return

	# Central Gothic Boss Throne & Altar Table (boss_throne_table.glb) at Vector3(0, 0, -0.4)
	_table_node = StaticBody3D.new()
	_table_node.name = "BossBattleTable"
	_table_node.position = Vector3(0.0, 0.0, -0.4)
	_table_node.set_meta("interact_id", "boss_table")
	_table_node.set_meta("interact_label", "[E] NGỒI VÀO BÀN ĐẤU VỚI %s" % _get_boss_name(active_boss_id).to_upper())
	room_geometry.add_child(_table_node)

	var col: CollisionShape3D = CollisionShape3D.new()
	var bs: BoxShape3D = BoxShape3D.new()
	bs.size = Vector3(2.45, 1.15, 1.75)
	col.shape = bs
	col.position = Vector3(0.0, 0.58, 0.0)
	_table_node.add_child(col)

	var throne_glb: Node3D = _instantiate_glb("boss_throne_table.glb")
	if throne_glb != null:
		throne_glb.name = "BossThroneTableGLB"
		_table_node.add_child(throne_glb)
	else:
		var table_mat: StandardMaterial3D = _make_mat(Color("#2B1F24"), 0.55, 0.20)
		_add_box(_table_node, "TableTopFallback", Vector3(2.2, 0.86, 1.5), Vector3(0.0, 0.43, 0.0), table_mat, false)

	# Boss Aura Light & Title anchor above the Gothic Throne (-Z side of altar)
	_boss_entity = Node3D.new()
	_boss_entity.name = "BossEntity"
	_boss_entity.position = Vector3(0.0, 0.0, -1.85)
	room_geometry.add_child(_boss_entity)

	var accent: Color = _get_boss_accent(active_boss_id)
	if throne_glb == null:
		var cloak_mat: StandardMaterial3D = _make_mat(Color("#0D0A12"), 0.75, 0.18)
		var cloak_mi: MeshInstance3D = MeshInstance3D.new()
		var cone: CylinderMesh = CylinderMesh.new()
		cone.top_radius = 0.26
		cone.bottom_radius = 0.58
		cone.height = 1.45
		cloak_mi.mesh = cone
		cloak_mi.material_override = cloak_mat
		cloak_mi.position = Vector3(0.0, 1.15, 0.0)
		_boss_entity.add_child(cloak_mi)

	_boss_aura_light = OmniLight3D.new()
	_boss_aura_light.position = Vector3(0.0, 2.35, 0.55)
	_boss_aura_light.light_color = accent
	_boss_aura_light.light_energy = 3.2
	_boss_aura_light.omni_range = 9.5
	_boss_aura_light.shadow_enabled = true
	_boss_aura_light.shadow_bias = 0.05
	_boss_entity.add_child(_boss_aura_light)

	var b_lbl: Label3D = Label3D.new()
	b_lbl.position = Vector3(0.0, 3.05, 0.0)
	b_lbl.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
	b_lbl.text = "BOSS #%d — %s" % [active_boss_id, _get_boss_name(active_boss_id).to_upper()]
	b_lbl.font_size = 38
	b_lbl.pixel_size = 0.005
	b_lbl.modulate = accent.lightened(0.4)
	b_lbl.outline_size = 8
	_boss_entity.add_child(b_lbl)

	# Defeat Cutscene Energy Orb (hidden until POST_DEFEAT)
	_energy_orb = MeshInstance3D.new()
	_energy_orb.name = "BossEnergyOrb"
	var orb_sp: SphereMesh = SphereMesh.new()
	orb_sp.radius = 0.36
	orb_sp.height = 0.72
	_energy_orb.mesh = orb_sp
	_energy_orb.material_override = _make_mat(accent.lightened(0.6), 0.05, 0.0, accent, 6.0)
	_energy_orb.position = Vector3(0.0, 1.55, -0.6)
	_energy_orb.visible = false
	room_geometry.add_child(_energy_orb)

func _build_exit_corridor() -> void:
	var exit_corridor: Node3D = get_node_or_null("ExitCorridor") as Node3D
	if exit_corridor == null:
		return

	var stone_mat: StandardMaterial3D = _make_pbr_mat("gothic_stone", Vector3(0.44, 0.44, 0.44), Color(0.80, 0.78, 0.86), 0.06, 1.25)
	var floor_mat: StandardMaterial3D = _make_pbr_mat("gothic_stone", Vector3(0.48, 0.48, 0.48), Color(0.68, 0.66, 0.75), 0.10, 1.15)

	# Victory Loop Exit Corridor: z = -9.0 .. -24.0 (length 15m)
	_add_box(exit_corridor, "ExitFloor", Vector3(4.0, 0.3, 15.6), Vector3(0.0, -0.15, -16.6), floor_mat, true)
	_add_box(exit_corridor, "ExitCeiling", Vector3(4.0, 0.3, 15.6), Vector3(0.0, 4.35, -16.6), stone_mat, true)
	_add_box(exit_corridor, "ExitWallL", Vector3(0.3, 4.5, 15.6), Vector3(-2.05, 2.1, -16.6), stone_mat, true)
	_add_box(exit_corridor, "ExitWallR", Vector3(0.3, 4.5, 15.6), Vector3(2.05, 2.1, -16.6), stone_mat, true)
	_add_box(exit_corridor, "ExitBackWall", Vector3(4.2, 4.5, 0.3), Vector3(0.0, 2.1, -24.3), stone_mat, true)

	# 4 Gothic Stone Arches (gothic_arch.glb) along Exit Corridor
	var arch_z: Array[float] = [-9.6, -13.6, -17.6, -21.6]
	for ai in range(arch_z.size()):
		var arch_glb: Node3D = _instantiate_glb("gothic_arch.glb")
		if arch_glb != null:
			arch_glb.name = "ExitArch_%d" % ai
			arch_glb.position = Vector3(0.0, 0.0, arch_z[ai])
			exit_corridor.add_child(arch_glb)

	# Crimson Seal Barrier blocking exit during APPROACH
	var barrier_mat: StandardMaterial3D = _make_mat(Color(0.85, 0.12, 0.18, 0.55), 0.2, 0.0, Color("#EF4444"), 2.4)
	barrier_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_exit_seal_barrier = _add_box(exit_corridor, "ExitSealBarrier", Vector3(3.6, 3.8, 0.24), Vector3(0.0, 1.9, -9.05), barrier_mat, true) as StaticBody3D

	# Golden Guiding Beacon & Arrow shown during POST_VICTORY
	_exit_guide_node = Node3D.new()
	_exit_guide_node.name = "VictoryExitGuide"
	_exit_guide_node.visible = false
	exit_corridor.add_child(_exit_guide_node)

	var guide_light: OmniLight3D = OmniLight3D.new()
	guide_light.position = Vector3(0.0, 2.5, -11.5)
	guide_light.light_color = Color("#FCD34D")
	guide_light.light_energy = 3.5
	guide_light.omni_range = 12.0
	_exit_guide_node.add_child(guide_light)

	var end_light: OmniLight3D = OmniLight3D.new()
	end_light.position = Vector3(0.0, 2.3, -22.2)
	end_light.light_color = Color("#F59E0B")
	end_light.light_energy = 4.2
	end_light.omni_range = 10.0
	_exit_guide_node.add_child(end_light)

	var guide_lbl: Label3D = Label3D.new()
	guide_lbl.position = Vector3(0.0, 3.1, -9.2)
	guide_lbl.text = "HÀNH LANG TRỞ VỀ QUÁN RƯỢU →"
	guide_lbl.font_size = 38
	guide_lbl.pixel_size = 0.005
	guide_lbl.modulate = Color("#FDE68A")
	guide_lbl.outline_size = 8
	_exit_guide_node.add_child(guide_lbl)

# -------------------------------------------------------------
# HUD Construction
# -------------------------------------------------------------

func _build_hud() -> void:
	if hud_layer == null:
		return

	# Subtle full-screen Cinematic Vignette (~28% corner darkening)
	var vignette_rect: ColorRect = ColorRect.new()
	vignette_rect.name = "CinematicVignette"
	vignette_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	vignette_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if ResourceLoader.exists(VIGNETTE_SHADER_PATH):
		var v_sh: Shader = load(VIGNETTE_SHADER_PATH) as Shader
		if v_sh != null:
			var v_mat: ShaderMaterial = ShaderMaterial.new()
			v_mat.shader = v_sh
			v_mat.set_shader_parameter("vignette_strength", 0.30)
			vignette_rect.material = v_mat
	else:
		vignette_rect.color = Color(0.0, 0.0, 0.0, 0.0)
	hud_layer.add_child(vignette_rect)

	_crosshair = ColorRect.new()
	_crosshair.name = "Crosshair"
	_crosshair.color = Color(1.0, 0.95, 0.80, 0.85)
	_crosshair.set_anchors_preset(Control.PRESET_CENTER)
	_crosshair.offset_left = -3.0
	_crosshair.offset_top = -3.0
	_crosshair.offset_right = 3.0
	_crosshair.offset_bottom = 3.0
	_crosshair.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_layer.add_child(_crosshair)

	_header_label = Label.new()
	_header_label.set_anchors_preset(Control.PRESET_TOP_WIDE)
	_header_label.offset_top = 18.0
	_header_label.offset_bottom = 58.0
	_header_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_header_label.add_theme_font_size_override("font_size", 24)
	_header_label.add_theme_color_override("font_color", Color("#FDE68A"))
	_header_label.text = "PHÒNG BOSS #%d — %s" % [active_boss_id, _get_boss_name(active_boss_id).to_upper()]
	hud_layer.add_child(_header_label)

	_prompt_panel = PanelContainer.new()
	_prompt_panel.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_prompt_panel.offset_left = -280.0
	_prompt_panel.offset_top = -120.0
	_prompt_panel.offset_right = 280.0
	_prompt_panel.offset_bottom = -64.0
	_prompt_panel.visible = false
	_prompt_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sb: StyleBoxFlat = StyleBoxFlat.new()
	sb.bg_color = Color(0.07, 0.05, 0.08, 0.90)
	sb.border_color = Color("#F59E0B")
	sb.border_width_left = 2
	sb.border_width_top = 2
	sb.border_width_right = 2
	sb.border_width_bottom = 2
	sb.corner_radius_top_left = 8
	sb.corner_radius_top_right = 8
	sb.corner_radius_bottom_left = 8
	sb.corner_radius_bottom_right = 8
	_prompt_panel.add_theme_stylebox_override("panel", sb)
	hud_layer.add_child(_prompt_panel)

	_prompt_label = Label.new()
	_prompt_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_prompt_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_prompt_label.add_theme_font_size_override("font_size", 18)
	_prompt_label.add_theme_color_override("font_color", Color("#FEF3C7"))
	_prompt_panel.add_child(_prompt_label)

	_sub_status_label = Label.new()
	_sub_status_label.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_sub_status_label.offset_left = 24.0
	_sub_status_label.offset_top = -48.0
	_sub_status_label.offset_right = 820.0
	_sub_status_label.offset_bottom = -16.0
	_sub_status_label.add_theme_font_size_override("font_size", 15)
	_sub_status_label.add_theme_color_override("font_color", Color("#FCD34D"))
	hud_layer.add_child(_sub_status_label)

	_flash_rect = ColorRect.new()
	_flash_rect.name = "FlashRect"
	_flash_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	_flash_rect.color = Color(1.0, 0.85, 0.80, 0.0)
	_flash_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_layer.add_child(_flash_rect)

	_fade_rect = ColorRect.new()
	_fade_rect.name = "FadeRect"
	_fade_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	_fade_rect.color = Color(0.0, 0.0, 0.0, 0.0)
	_fade_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_layer.add_child(_fade_rect)

# -------------------------------------------------------------
# Signals & 3 Mode Flows (APPROACH / POST_VICTORY / POST_DEFEAT)
# -------------------------------------------------------------

func _connect_signals() -> void:
	if fps_player != null:
		if not fps_player.interacted.is_connected(_on_player_interacted):
			fps_player.interacted.connect(_on_player_interacted)
		if not fps_player.hovered_interact_changed.is_connected(_on_hovered_changed):
			fps_player.hovered_interact_changed.connect(_on_hovered_changed)
		if not fps_player.escape_pressed.is_connected(_on_escape_pressed):
			fps_player.escape_pressed.connect(_on_escape_pressed)

	if exit_load_trigger != null and not exit_load_trigger.body_entered.is_connected(_on_exit_corridor_entered):
		exit_load_trigger.body_entered.connect(_on_exit_corridor_entered)
	if exit_loop_trigger != null and not exit_loop_trigger.body_entered.is_connected(_on_exit_loop_reached):
		exit_loop_trigger.body_entered.connect(_on_exit_loop_reached)

func _on_hovered_changed(interact_id: String, label_text: String, _node: Node) -> void:
	if _prompt_panel == null or _prompt_label == null:
		return
	if interact_id == "" or _transitioning or entry_mode == "POST_DEFEAT":
		_prompt_panel.visible = false
		return
	_prompt_label.text = label_text if label_text != "" else "[E] TƯƠNG TÁC"
	_prompt_panel.visible = true

func _on_escape_pressed() -> void:
	if fps_player != null and not fps_player.movement_locked:
		fps_player.set_mouse_captured(not fps_player.mouse_captured)

func _on_player_interacted(interact_id: String, _node: Node) -> void:
	if _transitioning or entry_mode != "APPROACH":
		return
	if interact_id == "boss_table":
		_sit_at_boss_table()

func _apply_entry_mode() -> void:
	match entry_mode:
		"POST_VICTORY":
			if _boss_entity != null:
				_boss_entity.visible = false
			if _exit_seal_barrier != null:
				_exit_seal_barrier.visible = false
				_exit_seal_barrier.process_mode = Node.PROCESS_MODE_DISABLED
				for ch in _exit_seal_barrier.get_children():
					if ch is CollisionShape3D:
						(ch as CollisionShape3D).disabled = true
			if _exit_guide_node != null:
				_exit_guide_node.visible = true
			if _table_node != null:
				_table_node.remove_meta("interact_id")
			if fps_player != null:
				fps_player.position = Vector3(0.0, 0.1, 2.2)
				fps_player.set_look_angles(0.0, 0.0)
				fps_player.movement_locked = false
				fps_player.set_mouse_captured(true)
			if _sub_status_label != null:
				_sub_status_label.text = "Boss đã tan biến! Bước qua hành lang phía trước để vòng ngược về Quán Rượu."

		"POST_DEFEAT":
			if _boss_entity != null:
				_boss_entity.visible = true
			if _crosshair != null:
				_crosshair.visible = false
			if fps_player != null:
				fps_player.position = Vector3(0.0, 0.1, 2.2)
				fps_player.set_look_angles(0.0, deg_to_rad(6.0))
				fps_player.movement_locked = true
				fps_player.set_mouse_captured(false)
			if _sub_status_label != null:
				_sub_status_label.text = "%s đang tung đòn kết liễu..." % _get_boss_name(active_boss_id)
			_play_defeat_knockback_cutscene()

		_:
			# APPROACH (default)
			if _boss_entity != null:
				_boss_entity.visible = true
			if _exit_seal_barrier != null:
				_exit_seal_barrier.visible = true
			if _exit_guide_node != null:
				_exit_guide_node.visible = false
			if fps_player != null:
				fps_player.position = Vector3(0.0, 0.1, 7.0)
				fps_player.set_look_angles(0.0, 0.0)
				fps_player.movement_locked = false
				fps_player.set_mouse_captured(true)
			if _sub_status_label != null:
				_sub_status_label.text = "Tiến tới Bàn Đấu ở giữa phòng và bấm [E] để bắt đầu trận đấu với %s." % _get_boss_name(active_boss_id)

func _sit_at_boss_table() -> void:
	if _transitioning:
		return
	_transitioning = true
	if _prompt_panel != null:
		_prompt_panel.visible = false
	if fps_player != null:
		fps_player.movement_locked = true
		fps_player.set_mouse_captured(false)

	Engine.set_meta("selected_boss_id", active_boss_id)
	var cs: Variant = _get_campaign()
	if cs != null:
		cs.set("is_practice_mode", false)

	var tw: Tween = create_tween()
	tw.set_trans(Tween.TRANS_CUBIC)
	tw.set_ease(Tween.EASE_IN_OUT)
	if fps_player != null:
		tw.tween_property(fps_player, "position", Vector3(0.0, 0.1, 1.05), 0.45)
		if fps_player.head != null:
			tw.parallel().tween_property(fps_player.head, "rotation:x", deg_to_rad(-42.0), 0.45)
	tw.parallel().tween_property(_fade_rect, "color:a", 1.0, 0.45)
	tw.finished.connect(func():
		if get_tree() != null and ResourceLoader.exists(GAME_SCENE_PATH):
			get_tree().change_scene_to_file(GAME_SCENE_PATH)
	)

func _on_exit_corridor_entered(body: Node) -> void:
	if body != fps_player or entry_mode != "POST_VICTORY" or _exit_loading_started:
		return
	_exit_loading_started = true
	if ResourceLoader.exists(TAVERN_SCENE_PATH):
		ResourceLoader.load_threaded_request(TAVERN_SCENE_PATH)
	if _sub_status_label != null:
		_sub_status_label.text = "Đang vòng ngược trở lại Quán Rượu..."

func _on_exit_loop_reached(body: Node) -> void:
	if body != fps_player or entry_mode != "POST_VICTORY" or _transitioning:
		return
	_transition_to_tavern()

func _play_defeat_knockback_cutscene() -> void:
	if _transitioning:
		return
	_transitioning = true

	# Start background load of Tavern Hub immediately
	if ResourceLoader.exists(TAVERN_SCENE_PATH):
		ResourceLoader.load_threaded_request(TAVERN_SCENE_PATH)
		_exit_loading_started = true

	if _energy_orb != null:
		_energy_orb.visible = true
		_energy_orb.position = Vector3(0.0, 1.55, -0.6)
		_energy_orb.scale = Vector3(0.35, 0.35, 0.35)

	var tw: Tween = create_tween()
	# 1. Boss flares & energy orb rushes toward camera
	if _boss_aura_light != null:
		tw.tween_property(_boss_aura_light, "light_energy", 10.0, 0.25)
	if _energy_orb != null:
		tw.parallel().tween_property(_energy_orb, "position", Vector3(0.0, 1.55, 2.05), 0.32).set_trans(Tween.TRANS_EXPO).set_ease(Tween.EASE_IN)
		tw.parallel().tween_property(_energy_orb, "scale", Vector3(1.8, 1.8, 1.8), 0.32)

	# 2. Impact flash + heavy shake + knock player backward to south door (z: 2.2 -> 8.8 in 0.75s)
	tw.tween_callback(func():
		_shake_strength = 0.28
		if _flash_rect != null:
			_flash_rect.color = Color(1.0, 0.72, 0.65, 0.85)
		if _energy_orb != null:
			_energy_orb.visible = false
	)
	if _flash_rect != null:
		tw.tween_property(_flash_rect, "color:a", 0.0, 0.35)
	if fps_player != null:
		tw.parallel().tween_property(fps_player, "position", Vector3(0.0, 0.25, 8.8), 0.75).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		if fps_player.head != null:
			tw.parallel().tween_property(fps_player.head, "rotation:z", deg_to_rad(14.0), 0.75)

	# 3. Blackout (~1.1s total) then return to Tavern Hub for eyelid wake-up
	tw.tween_property(_fade_rect, "color:a", 1.0, 0.30)
	tw.tween_interval(0.85)
	tw.finished.connect(_finish_return_to_tavern)

func _transition_to_tavern() -> void:
	if _transitioning:
		return
	_transitioning = true
	if fps_player != null:
		fps_player.movement_locked = true
		fps_player.set_mouse_captured(false)
	var tw: Tween = create_tween()
	tw.tween_property(_fade_rect, "color:a", 1.0, 0.35)
	tw.finished.connect(_finish_return_to_tavern)

func _finish_return_to_tavern() -> void:
	if get_tree() == null:
		return
	if _exit_loading_started:
		var status: ResourceLoader.ThreadLoadStatus = ResourceLoader.load_threaded_get_status(TAVERN_SCENE_PATH)
		if status == ResourceLoader.THREAD_LOAD_LOADED:
			var packed: PackedScene = ResourceLoader.load_threaded_get(TAVERN_SCENE_PATH) as PackedScene
			if packed != null:
				get_tree().change_scene_to_packed(packed)
				return
	if ResourceLoader.exists(TAVERN_SCENE_PATH):
		get_tree().change_scene_to_file(TAVERN_SCENE_PATH)
