# res://src/scenes/tavern_hub_3d.gd
# GDScript / tavern_hub_3d.gd / Godot 4.7 Forward+ / Diegetic FPS Tavern Hub & GoW Corridor
class_name TavernHub3D
extends Node3D

const BOSS_ROOM_SCENE_PATH: String = "res://assets/ui/boss_room_3d.tscn"
const GAME_SCENE_PATH: String = "res://assets/ui/game_scene.tscn"
const DOOR_SELECT_SCENE_PATH: String = "res://assets/ui/door_select_3d.tscn"
const QLIPHOTH_CARD_TEX_PATH: String = "res://assets/sprites/cards/qliphoth_record_card.png"
const QLIPHOTH_SEAL_TEX_FMT: String = "res://assets/sprites/cards/qliphoth_seals/seal_%02d.png"
const PBR_TEX_DIR: String = "res://assets/textures/pbr/"
const TAVERN_MODELS_DIR: String = "res://assets/models/tavern/"
const TAVERN_PAINTING_DIR: String = "res://assets/sprites/tavern/"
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

# 10 Qliphoth Tree seal normalized UV positions on qliphoth_record_card.png (x: -0.5..0.5, y: -0.5..0.5)
const QLIPHOTH_SEAL_OFFSETS: Array[Vector2] = [
	Vector2(0.00, -0.34), # 1 Naamah (bottom sphere)
	Vector2(0.00, -0.22), # 2 Lilith
	Vector2(-0.18, -0.13), # 3 Adramalech
	Vector2(0.18, -0.13), # 4 Baal
	Vector2(0.00, -0.02), # 5 Belphegor
	Vector2(-0.19, 0.08), # 6 Asmodeus
	Vector2(0.19, 0.08), # 7 Astaroth
	Vector2(-0.17, 0.21), # 8 Lucifuge Rofocale
	Vector2(0.17, 0.21), # 9 Beelzebub
	Vector2(0.00, 0.33), # 10 Satan & Moloch (crown sphere)
]

@onready var fps_player: FPSPlayer = $FPSPlayer
@onready var geometry_root: Node3D = $TavernGeometry
@onready var interactables_root: Node3D = $Interactables
@onready var boss_door_anchor: Node3D = $Corridor/BossDoorAnchor
@onready var corridor_load_trigger: Area3D = $Corridor/CorridorLoadTrigger
@onready var hud_layer: CanvasLayer = $HUD

var _boss_door_light: OmniLight3D = null
var _seal_mesh_nodes: Array[MeshInstance3D] = []
var _record_overlay_seals: Array[TextureRect] = []
var _flicker_lights: Array[Dictionary] = []
var _corridor_loading_started: bool = false
var _transitioning: bool = false
var _active_overlay: Control = null
var _pulse_time: float = 0.0

# HUD widgets
var _crosshair: ColorRect = null
var _prompt_panel: PanelContainer = null
var _prompt_label: Label = null
var _status_label: Label = null
var _corridor_status_label: Label = null
var _toast_panel: PanelContainer = null
var _toast_label: Label = null
var _top_eyelid: ColorRect = null
var _bottom_eyelid: ColorRect = null
var _fade_rect: ColorRect = null

# Overlays
var _overlay_backdrop: ColorRect = null
var _deck_overlay: PanelContainer = null
var _shop_overlay: PanelContainer = null
var _record_overlay: PanelContainer = null
var _tutorial_overlay: PanelContainer = null
var _settings_overlay: PanelContainer = null
var _bartender_dialogue: PanelContainer = null

# Deck builder working copy
var _editing_deck_ids: Array[String] = []
var _deck_count_label: Label = null
var _deck_divine_label: Label = null
var _deck_status_label: Label = null
var _deck_grid: GridContainer = null

# Shop dynamic labels
var _shop_gold_label: Label = null
var _shop_buff_label: Label = null
var _shop_drinks_box: VBoxContainer = null
var _shop_divine_grid: GridContainer = null

func _ready() -> void:
	_build_tavern_environment()
	_build_left_menu_wall()
	_build_practice_table()
	_build_bar_counter_and_bartender()
	_build_qliphoth_record_stand()
	_build_corridor_and_boss_door()
	_build_hud()
	_connect_signals()
	_apply_entry_state()

func _process(delta: float) -> void:
	_pulse_time += delta
	if _boss_door_light != null:
		_boss_door_light.light_energy = 3.8 + sin(_pulse_time * 2.4) * 0.55

	# Subtle candle & torch light flicker
	for fl in _flicker_lights:
		var l: OmniLight3D = fl.get("light") as OmniLight3D
		if l != null and is_instance_valid(l):
			var base_e: float = float(fl.get("base_energy", 2.0))
			var spd: float = float(fl.get("speed", 4.0))
			var amp: float = float(fl.get("amp", 0.25))
			var ph: float = float(fl.get("phase", 0.0))
			var wave: float = sin(_pulse_time * spd + ph) * 0.65 + sin(_pulse_time * spd * 2.31 + ph * 1.7) * 0.35
			l.light_energy = maxf(0.2, base_e + wave * amp)

	# Check threaded loading progress if started
	if _corridor_loading_started and not _transitioning and _corridor_status_label != null:
		var status: ResourceLoader.ThreadLoadStatus = ResourceLoader.load_threaded_get_status(BOSS_ROOM_SCENE_PATH)
		var cp: int = _get_checkpoint_boss_id()
		var bname: String = _get_boss_name(cp)
		if status == ResourceLoader.THREAD_LOAD_LOADED:
			_corridor_status_label.text = "Cánh cửa tầng Qliphoth #%d — %s đã sẵn sàng phía cuối hành lang." % [cp, bname]
		elif status == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			_corridor_status_label.text = "Đang tiến vào tầng Qliphoth #%d — %s..." % [cp, bname]

# -------------------------------------------------------------
# CampaignState Safe Bridge (compatible even before class_name import)
# -------------------------------------------------------------

func _get_campaign() -> Variant:
	if ResourceLoader.exists(CAMPAIGN_STATE_SCRIPT_PATH):
		var sc: Script = load(CAMPAIGN_STATE_SCRIPT_PATH) as Script
		if sc != null and sc.has_method("get_instance"):
			return sc.call("get_instance")
	return null

func _get_checkpoint_boss_id() -> int:
	var cs: Variant = _get_campaign()
	if cs != null:
		return clampi(int(cs.get("current_boss_checkpoint")), 1, 10)
	return clampi(int(Engine.get_meta("selected_boss_id", 1)), 1, 10)

func _is_shop_unlocked() -> bool:
	var cs: Variant = _get_campaign()
	if cs != null and cs.has_method("is_shop_unlocked"):
		return bool(cs.call("is_shop_unlocked"))
	return false

func _is_seal_lit(boss_id: int) -> bool:
	var cs: Variant = _get_campaign()
	if cs != null and cs.has_method("is_seal_lit"):
		return bool(cs.call("is_seal_lit", boss_id))
	return false

func _get_lit_seal_count() -> int:
	var cs: Variant = _get_campaign()
	if cs != null and cs.has_method("get_lit_seal_count"):
		return int(cs.call("get_lit_seal_count"))
	return 0

func _get_gold() -> int:
	var cs: Variant = _get_campaign()
	if cs != null:
		return int(cs.get("gold"))
	return 0

func _get_max_divine_allowed() -> int:
	var cs: Variant = _get_campaign()
	if cs != null and cs.has_method("get_max_divine_cards_allowed"):
		return int(cs.call("get_max_divine_cards_allowed"))
	return 1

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
				var d: Dictionary = info as Dictionary
				var ui_t: Variant = d.get("ui_theme", {})
				if typeof(ui_t) == TYPE_DICTIONARY and (ui_t as Dictionary).has("accent"):
					return (ui_t as Dictionary)["accent"] as Color
	return BOSS_FALLBACK_COLORS[idx]

# -------------------------------------------------------------
# 3D Tavern Construction (Figma Page 2 Layout)
# -------------------------------------------------------------

func _make_mat(col: Color, rough: float = 0.78, metal: float = 0.08, emit_col: Color = Color.BLACK, emit_energy: float = 0.0) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = col
	m.roughness = rough
	m.metallic = metal
	if emit_energy > 0.0:
		m.emission_enabled = true
		m.emission = emit_col
		m.emission_energy_multiplier = emit_energy
	return m

func _make_pbr_mat(prefix: String, uv_scale: Vector3 = Vector3(0.45, 0.45, 0.45), tint: Color = Color.WHITE, metallic: float = 0.04, normal_scale: float = 1.0) -> StandardMaterial3D:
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

func _register_flicker_light(light: OmniLight3D, base_energy: float, speed: float = 4.6, amp: float = 0.24, phase: float = 0.0) -> void:
	_flicker_lights.append({
		"light": light,
		"base_energy": base_energy,
		"speed": speed,
		"amp": amp,
		"phase": phase,
	})

func _add_dust_particles(parent: Node3D, node_name: String, pos: Vector3, extents: Vector3, tint: Color, amount: int = 48) -> GPUParticles3D:
	var p: GPUParticles3D = GPUParticles3D.new()
	p.name = node_name
	p.position = pos
	p.amount = amount
	p.lifetime = 8.0
	p.preprocess = 4.0
	p.visibility_aabb = AABB(-extents * 1.4, extents * 2.8)

	var pm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = extents
	pm.direction = Vector3(0.0, 1.0, 0.0)
	pm.spread = 45.0
	pm.gravity = Vector3(0.0, 0.02, 0.0)
	pm.initial_velocity_min = 0.02
	pm.initial_velocity_max = 0.08
	pm.scale_min = 0.6
	pm.scale_max = 1.4
	pm.color = tint
	p.process_material = pm

	var qm: QuadMesh = QuadMesh.new()
	qm.size = Vector2(0.032, 0.032)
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

func _add_solid_box(parent: Node3D, node_name: String, size: Vector3, pos: Vector3, mat: Material, with_collision: bool = true) -> Node3D:
	var holder: Node3D = StaticBody3D.new() if with_collision else Node3D.new()
	holder.name = node_name
	holder.position = pos
	parent.add_child(holder)

	var mi: MeshInstance3D = MeshInstance3D.new()
	var bm: BoxMesh = BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	holder.add_child(mi)

	if with_collision:
		var cs: CollisionShape3D = CollisionShape3D.new()
		var bs: BoxShape3D = BoxShape3D.new()
		bs.size = size
		cs.shape = bs
		holder.add_child(cs)
	return holder

func _add_collision_box(parent: Node3D, node_name: String, size: Vector3, pos: Vector3) -> StaticBody3D:
	var body: StaticBody3D = StaticBody3D.new()
	body.name = node_name
	body.position = pos
	parent.add_child(body)
	var cs: CollisionShape3D = CollisionShape3D.new()
	var bs: BoxShape3D = BoxShape3D.new()
	bs.size = size
	cs.shape = bs
	body.add_child(cs)
	return body

func _build_tavern_environment() -> void:
	if geometry_root == null:
		return

	_flicker_lights.clear()
	var wood_floor: StandardMaterial3D = _make_pbr_mat("wood_planks", Vector3(0.45, 0.45, 0.45), Color(0.95, 0.90, 0.85), 0.04, 1.15)
	var wall_plaster: StandardMaterial3D = _make_pbr_mat("tavern_plaster", Vector3(0.40, 0.40, 0.40), Color(0.92, 0.88, 0.82), 0.02, 1.05)
	var dark_beam: StandardMaterial3D = _make_pbr_mat("dark_oak", Vector3(0.55, 0.55, 0.55), Color(0.90, 0.85, 0.80), 0.06, 1.10)
	var ceiling_mat: StandardMaterial3D = _make_pbr_mat("dark_oak", Vector3(0.42, 0.42, 0.42), Color(0.68, 0.62, 0.58), 0.04, 0.95)
	var lantern_mat: StandardMaterial3D = _make_mat(Color("#FCD34D"), 0.25, 0.1, Color("#F59E0B"), 2.4)

	# Main Tavern Floor (12m x 12m: x -6..6, z -6..6)
	_add_solid_box(geometry_root, "TavernFloor", Vector3(12.4, 0.3, 12.4), Vector3(0.0, -0.15, 0.0), wood_floor, true)
	# Ceiling
	_add_solid_box(geometry_root, "TavernCeiling", Vector3(12.4, 0.3, 12.4), Vector3(0.0, 4.55, 0.0), ceiling_mat, true)

	# Left Wall (x = -6.0)
	_add_solid_box(geometry_root, "LeftWall", Vector3(0.3, 4.6, 12.4), Vector3(-6.15, 2.2, 0.0), wall_plaster, true)
	# Right Wall (x = +6.0)
	_add_solid_box(geometry_root, "RightWall", Vector3(0.3, 4.6, 12.4), Vector3(6.15, 2.2, 0.0), wall_plaster, true)
	# South Wall behind player (z = +6.0)
	_add_solid_box(geometry_root, "SouthWall", Vector3(12.4, 4.6, 0.3), Vector3(0.0, 2.2, 6.15), wall_plaster, true)

	# North Wall with 3.6m archway opening to Corridor (x: -1.8 .. +1.8)
	_add_solid_box(geometry_root, "NorthWallLeft", Vector3(4.3, 4.6, 0.3), Vector3(-3.95, 2.2, -6.15), wall_plaster, true)
	_add_solid_box(geometry_root, "NorthWallRight", Vector3(4.3, 4.6, 0.3), Vector3(3.95, 2.2, -6.15), wall_plaster, true)
	_add_solid_box(geometry_root, "NorthWallLintel", Vector3(3.8, 1.0, 0.35), Vector3(0.0, 4.0, -6.15), dark_beam, true)

	# Decorative Timber Ceiling Beams & Corner Pillars (NO center pillar on LeftWall z=0.0!)
	for z_beam in [-4.5, -1.5, 1.5, 4.5]:
		_add_solid_box(geometry_root, "Beam_%s" % str(z_beam), Vector3(12.0, 0.28, 0.28), Vector3(0.0, 4.26, z_beam), dark_beam, false)
	for cx in [-5.85, 5.85]:
		var z_pillars: Array[float] = [-5.85, 5.85]
		if not is_equal_approx(cx, -5.85):
			z_pillars = [-5.85, 0.0, 5.85]
		for cz in z_pillars:
			_add_solid_box(geometry_root, "Pillar_%s_%s" % [str(cx), str(cz)], Vector3(0.32, 4.4, 0.32), Vector3(cx, 2.2, cz), dark_beam, false)

	# 3 Wrought-Iron Gothic Chandeliers (lantern_chandelier.glb) with shadow-casting flickering OmniLight3D
	var chandelier_positions: Array[Vector3] = [
		Vector3(-2.5, 3.45, 0.6),
		Vector3(3.3, 3.45, 0.0),
		Vector3(0.0, 3.45, -3.5),
	]
	for i in range(chandelier_positions.size()):
		var lp: Vector3 = chandelier_positions[i]
		var chand: Node3D = _instantiate_glb("lantern_chandelier.glb")
		if chand != null:
			chand.name = "Chandelier_%d" % i
			chand.position = lp
			geometry_root.add_child(chand)
		else:
			_add_solid_box(geometry_root, "LanternRod_%d" % i, Vector3(0.05, 0.75, 0.05), lp + Vector3(0.0, 0.4, 0.0), dark_beam, false)
			_add_solid_box(geometry_root, "LanternGlow_%d" % i, Vector3(0.28, 0.34, 0.28), lp, lantern_mat, false)

		var light: OmniLight3D = OmniLight3D.new()
		light.name = "TavernLight_%d" % i
		light.position = lp + Vector3(0.0, -0.25, 0.0)
		light.light_color = Color("#FFAE52")
		light.light_energy = 2.05
		light.omni_range = 10.5
		light.shadow_enabled = true
		light.shadow_bias = 0.04
		geometry_root.add_child(light)
		_register_flicker_light(light, 2.05, 4.2 + float(i) * 0.7, 0.22, float(i) * 2.1)

	# --- Hero Props & Architectural Trim (Milestone 3A++) ---
	_build_tavern_hero_props()
	_build_tavern_wainscoting()
	_build_tavern_velvet_rug()
	_build_chiaroscuro_spotlights()

	# Floating golden dust motes in the warm tavern light
	_add_dust_particles(geometry_root, "TavernGoldenDust", Vector3(0.0, 2.1, 0.0), Vector3(5.2, 1.8, 5.2), Color(1.0, 0.82, 0.45, 0.55), 56)

	# Archway Sign above corridor entrance
	var sign_lbl: Label3D = Label3D.new()
	sign_lbl.name = "CorridorSign"
	sign_lbl.position = Vector3(0.0, 3.68, -5.92)
	sign_lbl.text = "LỐI VÀO TẦNG QLIPHOTH"
	sign_lbl.font_size = 42
	sign_lbl.pixel_size = 0.0055
	sign_lbl.modulate = Color("#FCD34D")
	sign_lbl.outline_size = 8
	geometry_root.add_child(sign_lbl)

func _add_spotlight(parent: Node3D, node_name: String, pos: Vector3, target_pos: Vector3, col: Color, energy: float, spot_range: float, angle_deg: float, atten: float = 1.2, cast_shadow: bool = false) -> SpotLight3D:
	var sp: SpotLight3D = SpotLight3D.new()
	sp.name = node_name
	sp.position = pos
	sp.light_color = col
	sp.light_energy = energy
	sp.spot_range = spot_range
	sp.spot_angle = angle_deg
	sp.spot_angle_attenuation = atten
	sp.shadow_enabled = cast_shadow
	sp.shadow_bias = 0.04
	parent.add_child(sp)
	var dir: Vector3 = (target_pos - pos).normalized()
	var up_vec: Vector3 = Vector3.FORWARD if absf(dir.dot(Vector3.UP)) > 0.98 else Vector3.UP
	sp.look_at(target_pos, up_vec)
	return sp

func _build_tavern_hero_props() -> void:
	# 1. South Wall Gothic Stone Fireplace (z = +5.95, facing -Z into tavern)
	var fp_glb: Node3D = _instantiate_glb("stone_fireplace.glb")
	if fp_glb != null:
		fp_glb.name = "StoneFireplaceGLB"
		fp_glb.position = Vector3(0.0, 0.0, 5.95)
		geometry_root.add_child(fp_glb)
	_add_collision_box(geometry_root, "FireplaceCol", Vector3(3.2, 4.4, 1.05), Vector3(0.0, 2.2, 5.45))

	# Shadow-casting flickering hearth firelight
	var fire_light: OmniLight3D = OmniLight3D.new()
	fire_light.name = "FireplaceHearthLight"
	fire_light.position = Vector3(0.0, 0.72, 5.15)
	fire_light.light_color = Color("#FF6A2B")
	fire_light.light_energy = 3.1
	fire_light.omni_range = 10.5
	fire_light.shadow_enabled = true
	fire_light.shadow_bias = 0.04
	geometry_root.add_child(fire_light)
	_register_flicker_light(fire_light, 3.1, 7.2, 0.52, 0.4)

	# Rising glowing embers inside the fireplace chimney
	var embers: GPUParticles3D = GPUParticles3D.new()
	embers.name = "FireplaceEmbers"
	embers.position = Vector3(0.0, 0.48, 5.42)
	embers.amount = 36
	embers.lifetime = 2.4
	embers.preprocess = 1.5
	embers.visibility_aabb = AABB(Vector3(-0.8, -0.2, -0.6), Vector3(1.6, 2.4, 1.2))
	var epm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	epm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	epm.emission_box_extents = Vector3(0.42, 0.12, 0.22)
	epm.direction = Vector3(0.0, 1.0, -0.05)
	epm.spread = 22.0
	epm.gravity = Vector3(0.0, 0.25, 0.0)
	epm.initial_velocity_min = 0.28
	epm.initial_velocity_max = 0.68
	epm.scale_min = 0.5
	epm.scale_max = 1.2
	epm.color = Color(1.0, 0.52, 0.16, 0.92)
	embers.process_material = epm
	var eqm: QuadMesh = QuadMesh.new()
	eqm.size = Vector2(0.028, 0.028)
	var emat: StandardMaterial3D = StandardMaterial3D.new()
	emat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	emat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	emat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	emat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	emat.albedo_color = Color(1.0, 0.58, 0.18, 0.95)
	emat.vertex_color_use_as_albedo = true
	eqm.material = emat
	embers.draw_pass_1 = eqm
	geometry_root.add_child(embers)

	# 2. Two Oak Barrel Clusters in West corners
	var barrel_specs: Array[Dictionary] = [
		{"name": "OakBarrelCluster_SW", "pos": Vector3(-4.8, 0.0, 4.9), "rot_y": deg_to_rad(28.0)},
		{"name": "OakBarrelCluster_NW", "pos": Vector3(-4.7, 0.0, -4.9), "rot_y": deg_to_rad(-36.0)},
	]
	for bs_item in barrel_specs:
		var b_glb: Node3D = _instantiate_glb("oak_barrel_cluster.glb")
		var bp: Vector3 = bs_item["pos"] as Vector3
		if b_glb != null:
			b_glb.name = String(bs_item["name"])
			b_glb.position = bp
			b_glb.rotation.y = float(bs_item["rot_y"])
			geometry_root.add_child(b_glb)
		_add_collision_box(geometry_root, String(bs_item["name"]) + "_Col", Vector3(1.35, 1.55, 1.25), bp + Vector3(0.0, 0.78, 0.0))

	# 3. Two Tall Gothic Bookshelves flanking the South Fireplace
	var shelf_x_positions: Array[float] = [-3.4, 3.4]
	for si in range(shelf_x_positions.size()):
		var sx: float = shelf_x_positions[si]
		var s_glb: Node3D = _instantiate_glb("gothic_bookshelf.glb")
		if s_glb != null:
			s_glb.name = "GothicBookshelf_%d" % si
			s_glb.position = Vector3(sx, 0.0, 5.85)
			geometry_root.add_child(s_glb)
		_add_collision_box(geometry_root, "GothicBookshelfCol_%d" % si, Vector3(1.78, 2.85, 0.52), Vector3(sx, 1.425, 5.60))

func _build_tavern_wainscoting() -> void:
	# Modular 2.0m Gothic oak wainscot panels along all 4 walls (clear of corridor archway & fireplace)
	var placements: Array[Dictionary] = [
		# Left Wall (x = -5.98, relief facing +X -> rot_y = +PI/2)
		{"pos": Vector3(-5.98, 0.0, -5.0), "rot_y": PI * 0.5},
		{"pos": Vector3(-5.98, 0.0, -3.0), "rot_y": PI * 0.5},
		{"pos": Vector3(-5.98, 0.0, -1.0), "rot_y": PI * 0.5},
		{"pos": Vector3(-5.98, 0.0,  1.0), "rot_y": PI * 0.5},
		{"pos": Vector3(-5.98, 0.0,  3.0), "rot_y": PI * 0.5},
		{"pos": Vector3(-5.98, 0.0,  5.0), "rot_y": PI * 0.5},
		# Right Wall (x = +5.98, relief facing -X -> rot_y = -PI/2)
		{"pos": Vector3(5.98, 0.0, -5.0), "rot_y": -PI * 0.5},
		{"pos": Vector3(5.98, 0.0, -3.0), "rot_y": -PI * 0.5},
		{"pos": Vector3(5.98, 0.0, -1.0), "rot_y": -PI * 0.5},
		{"pos": Vector3(5.98, 0.0,  1.0), "rot_y": -PI * 0.5},
		{"pos": Vector3(5.98, 0.0,  3.0), "rot_y": -PI * 0.5},
		{"pos": Vector3(5.98, 0.0,  5.0), "rot_y": -PI * 0.5},
		# North Wall flanking Corridor Archway (z = -5.98, relief facing +Z -> rot_y = 0)
		{"pos": Vector3(-4.85, 0.0, -5.98), "rot_y": 0.0},
		{"pos": Vector3(-2.85, 0.0, -5.98), "rot_y": 0.0},
		{"pos": Vector3( 2.85, 0.0, -5.98), "rot_y": 0.0},
		{"pos": Vector3( 4.85, 0.0, -5.98), "rot_y": 0.0},
		# South Wall flanking Stone Fireplace (z = +5.98, relief facing -Z -> rot_y = PI)
		{"pos": Vector3(-4.85, 0.0, 5.98), "rot_y": PI},
		{"pos": Vector3(-2.85, 0.0, 5.98), "rot_y": PI},
		{"pos": Vector3( 2.85, 0.0, 5.98), "rot_y": PI},
		{"pos": Vector3( 4.85, 0.0, 5.98), "rot_y": PI},
	]
	for wi in range(placements.size()):
		var wp: Dictionary = placements[wi]
		var panel_glb: Node3D = _instantiate_glb("wainscot_panel.glb")
		if panel_glb != null:
			panel_glb.name = "Wainscot_%02d" % wi
			panel_glb.position = wp["pos"] as Vector3
			panel_glb.rotation.y = float(wp["rot_y"])
			geometry_root.add_child(panel_glb)

func _build_tavern_velvet_rug() -> void:
	# Gothic Crimson-Gold Velvet Runner Rug (2.6m x 8.4m) leading from center toward Corridor Archway
	var rug_mi: MeshInstance3D = MeshInstance3D.new()
	rug_mi.name = "GothicVelvetRug"
	var pm: PlaneMesh = PlaneMesh.new()
	pm.size = Vector2(2.6, 8.4)
	rug_mi.mesh = pm
	rug_mi.position = Vector3(0.0, 0.012, -1.2)

	var rmat: StandardMaterial3D = StandardMaterial3D.new()
	rmat.roughness = 0.88
	rmat.metallic = 0.08
	rmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	rmat.alpha_scissor_threshold = 0.45
	var p_alb: String = PBR_TEX_DIR + "tavern_rug_albedo.png"
	var p_nrm: String = PBR_TEX_DIR + "tavern_rug_normal.png"
	if ResourceLoader.exists(p_alb):
		rmat.albedo_texture = load(p_alb) as Texture2D
	else:
		rmat.albedo_color = Color("#6B151D")
	if ResourceLoader.exists(p_nrm):
		rmat.normal_enabled = true
		rmat.normal_texture = load(p_nrm) as Texture2D
		rmat.normal_scale = 1.15
	rug_mi.material_override = rmat
	geometry_root.add_child(rug_mi)

func _build_chiaroscuro_spotlights() -> void:
	# 1. Warm focused spotlight onto the Practice Table
	_add_spotlight(
		geometry_root, "SpotPracticeTable",
		Vector3(-2.5, 3.8, 0.6), Vector3(-2.5, 0.85, 0.6),
		Color("#FFBE68"), 4.2, 8.5, 36.0, 1.3, true
	)
	# 2. Warm spotlight onto the Bar Counter & Qliphoth Record Card
	_add_spotlight(
		geometry_root, "SpotBarAndQliphoth",
		Vector3(2.6, 3.6, -1.2), Vector3(3.65, 1.30, -0.85),
		Color("#FFC576"), 4.5, 9.0, 42.0, 1.2, true
	)
	# 3. Soft gallery picture wash lighting the 5 antique left-wall paintings
	_add_spotlight(
		geometry_root, "SpotPaintingsSouth",
		Vector3(-3.0, 3.55, 2.0), Vector3(-5.95, 1.95, 2.0),
		Color("#FFD59A"), 2.8, 8.5, 52.0, 1.1, false
	)
	_add_spotlight(
		geometry_root, "SpotPaintingsNorth",
		Vector3(-3.0, 3.55, -2.0), Vector3(-5.95, 1.95, -2.0),
		Color("#FFD59A"), 2.8, 8.5, 52.0, 1.1, false
	)
	# 4. Contrasting Cold/Crimson-Violet Qliphoth Abyss beam raking back from Corridor into Tavern
	_add_spotlight(
		geometry_root, "SpotCorridorAbyssContrast",
		Vector3(0.0, 3.65, -11.5), Vector3(0.0, 0.9, -2.8),
		Color("#A855F7").lerp(Color("#EF4444"), 0.42), 5.2, 16.0, 34.0, 1.15, false
	)

func _build_left_menu_wall() -> void:
	if interactables_root == null:
		return

	var frame_mat: StandardMaterial3D = _make_mat(Color("#4A2E1B"), 0.55, 0.25)
	var canvas_mat: StandardMaterial3D = _make_mat(Color("#E9DEC7"), 0.90, 0.02)
	var accent_mat: StandardMaterial3D = _make_mat(Color("#C9963A"), 0.38, 0.65)
	var plaque_mat: StandardMaterial3D = _make_mat(Color("#2B1D12"), 0.42, 0.68)
	var plaque_rim_mat: StandardMaterial3D = _make_mat(Color("#C9963A"), 0.32, 0.78)

	var paintings: Array[Dictionary] = [
		{"id": "menu_deck", "title": "BỘ BÀI 27 LÁ", "sub": "Xếp bài & Bài Thần Thánh", "z": 3.8, "tex": "painting_deck.png"},
		{"id": "menu_tutorial", "title": "HƯỚNG DẪN", "sub": "Luật cờ • Active • Passive • Mega", "z": 1.9, "tex": "painting_tutorial.png"},
		{"id": "menu_settings", "title": "CÀI ĐẶT", "sub": "Chuột • Âm lượng • Toàn màn hình", "z": 0.0, "tex": "painting_settings.png"},
		{"id": "menu_doors_dev", "title": "10 CÁNH CỬA", "sub": "Phòng chọn nhanh 10 Boss", "z": -1.9, "tex": "painting_doors.png"},
		{"id": "menu_quit", "title": "THOÁT GAME", "sub": "Rời khỏi Quán Rượu", "z": -3.8, "tex": "painting_quit.png"},
	]

	for p in paintings:
		var body: StaticBody3D = StaticBody3D.new()
		body.name = "Painting_" + String(p["id"])
		body.position = Vector3(-5.98, 2.02, float(p["z"]))
		body.set_meta("interact_id", String(p["id"]))
		body.set_meta("interact_label", "[E] " + String(p["title"]))
		interactables_root.add_child(body)

		var col: CollisionShape3D = CollisionShape3D.new()
		var bs: BoxShape3D = BoxShape3D.new()
		bs.size = Vector3(0.28, 1.48, 1.52)
		col.shape = bs
		col.position = Vector3(0.08, -0.04, 0.0)
		body.add_child(col)

		var glb_frame: Node3D = _instantiate_glb("painting_frame.glb")
		if glb_frame != null:
			glb_frame.name = "FrameGLB"
			body.add_child(glb_frame)
		else:
			var f_mesh: MeshInstance3D = MeshInstance3D.new()
			var f_box: BoxMesh = BoxMesh.new()
			f_box.size = Vector3(0.10, 1.32, 1.44)
			f_mesh.mesh = f_box
			f_mesh.material_override = frame_mat
			f_mesh.position = Vector3(0.05, 0.0, 0.0)
			body.add_child(f_mesh)

			var t_mesh: MeshInstance3D = MeshInstance3D.new()
			var t_box: BoxMesh = BoxMesh.new()
			t_box.size = Vector3(0.12, 1.18, 1.30)
			t_mesh.mesh = t_box
			t_mesh.material_override = accent_mat
			t_mesh.position = Vector3(0.05, 0.0, 0.0)
			body.add_child(t_mesh)

			var c_mesh: MeshInstance3D = MeshInstance3D.new()
			var c_box: BoxMesh = BoxMesh.new()
			c_box.size = Vector3(0.14, 1.08, 1.20)
			c_mesh.mesh = c_box
			c_mesh.material_override = canvas_mat
			c_mesh.position = Vector3(0.05, 0.0, 0.0)
			body.add_child(c_mesh)

		# Antique woodcut illustration quad mounted inside the ornate frame recessed parchment
		var tex_path: String = TAVERN_PAINTING_DIR + String(p["tex"])
		var has_art: bool = ResourceLoader.exists(tex_path)
		if has_art:
			var art_tex: Texture2D = load(tex_path) as Texture2D
			if art_tex != null:
				var art_mi: MeshInstance3D = MeshInstance3D.new()
				art_mi.name = "PaintingArtwork"
				var art_q: QuadMesh = QuadMesh.new()
				art_q.size = Vector2(1.16, 1.02)
				art_mi.mesh = art_q
				art_mi.position = Vector3(0.055, 0.0, 0.0)
				art_mi.rotation.y = PI * 0.5
				var art_mat: StandardMaterial3D = StandardMaterial3D.new()
				art_mat.albedo_texture = art_tex
				art_mat.roughness = 0.78
				art_mat.metallic = 0.04
				art_mi.material_override = art_mat
				body.add_child(art_mi)

		# Small antique bronze gallery nameplate mounted below each frame
		_add_solid_box(body, "BronzePlaqueRim", Vector3(0.04, 0.19, 0.92), Vector3(0.03, -0.80, 0.0), plaque_rim_mat, false)
		_add_solid_box(body, "BronzePlaqueFace", Vector3(0.05, 0.15, 0.86), Vector3(0.035, -0.80, 0.0), plaque_mat, false)

		var plaque_lbl: Label3D = Label3D.new()
		plaque_lbl.name = "PlaqueTitle"
		plaque_lbl.position = Vector3(0.068, -0.80, 0.0)
		plaque_lbl.rotation.y = PI * 0.5
		plaque_lbl.text = String(p["title"])
		plaque_lbl.font_size = 28
		plaque_lbl.pixel_size = 0.0034
		plaque_lbl.modulate = Color("#FDE68A")
		plaque_lbl.outline_size = 4
		plaque_lbl.outline_modulate = Color("#1A110A")
		body.add_child(plaque_lbl)

		if not has_art:
			var sub_lbl: Label3D = Label3D.new()
			sub_lbl.position = Vector3(0.148, 0.0, 0.0)
			sub_lbl.rotation.y = PI * 0.5
			sub_lbl.text = String(p["sub"])
			sub_lbl.font_size = 22
			sub_lbl.pixel_size = 0.0036
			sub_lbl.modulate = Color("#4A3525")
			sub_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			sub_lbl.width = 280.0
			body.add_child(sub_lbl)

func _build_practice_table() -> void:
	if interactables_root == null:
		return

	var table: StaticBody3D = StaticBody3D.new()
	table.name = "PracticeTable"
	table.position = Vector3(-2.5, 0.0, 0.6)
	table.set_meta("interact_id", "practice_table")
	table.set_meta("interact_label", "[E] NGỒI BÀN ĐẤU TẬP (TUTORIAL / PRACTICE)")
	interactables_root.add_child(table)

	var col: CollisionShape3D = CollisionShape3D.new()
	var bs: BoxShape3D = BoxShape3D.new()
	bs.size = Vector3(1.55, 0.96, 1.55)
	col.shape = bs
	col.position = Vector3(0.0, 0.48, 0.0)
	table.add_child(col)

	var glb_table: Node3D = _instantiate_glb("practice_table.glb")
	if glb_table != null:
		glb_table.name = "PracticeTableGLB"
		table.add_child(glb_table)
	else:
		var table_wood: StandardMaterial3D = _make_mat(Color("#3F2618"), 0.68, 0.08)
		_add_solid_box(table, "TableTop", Vector3(1.48, 0.10, 1.48), Vector3(0.0, 0.84, 0.0), table_wood, false)

	var lbl: Label3D = Label3D.new()
	lbl.position = Vector3(0.0, 1.45, 0.0)
	lbl.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
	lbl.text = "BÀN ĐẤU TẬP"
	lbl.font_size = 32
	lbl.pixel_size = 0.0045
	lbl.modulate = Color("#FDE68A")
	lbl.outline_size = 6
	table.add_child(lbl)

func _build_bar_counter_and_bartender() -> void:
	if interactables_root == null:
		return

	var bar_root: Node3D = Node3D.new()
	bar_root.name = "BarCounterGroup"
	interactables_root.add_child(bar_root)

	# U-shaped Gothic Bar Counter + Back Bottle Shelf (bar_counter.glb) at (x = +4.4, z = 0.0)
	var bar_glb: Node3D = _instantiate_glb("bar_counter.glb")
	if bar_glb != null:
		bar_glb.name = "BarCounterGLB"
		bar_glb.position = Vector3(4.4, 0.0, 0.0)
		bar_root.add_child(bar_glb)
		# Invisible collision volumes matching U-shaped counter so FPS player cannot walk through it
		_add_collision_box(bar_root, "BarFrontCol", Vector3(0.85, 1.15, 5.4), Vector3(3.40, 0.575, 0.0))
		_add_collision_box(bar_root, "BarNorthWingCol", Vector3(2.2, 1.15, 0.75), Vector3(4.55, 0.575, -2.55))
		_add_collision_box(bar_root, "BarSouthWingCol", Vector3(2.2, 1.15, 0.75), Vector3(4.55, 0.575, 2.55))
	else:
		var bar_wood: StandardMaterial3D = _make_pbr_mat("dark_oak", Vector3(0.6, 0.6, 0.6))
		_add_solid_box(bar_root, "BarFrontBase", Vector3(0.75, 1.10, 5.4), Vector3(3.45, 0.55, 0.0), bar_wood, true)

	# 6 Gothic Bar Stools (bar_stool.glb) arranged around the outside of the bar counter
	var stool_positions: Array[Vector3] = [
		Vector3(2.55, 0.0, -2.05),
		Vector3(2.55, 0.0, -1.02),
		Vector3(2.55, 0.0, 0.0),
		Vector3(2.55, 0.0, 1.02),
		Vector3(2.55, 0.0, 2.05),
		Vector3(4.25, 0.0, 3.35),
	]
	for si in range(stool_positions.size()):
		var sp: Vector3 = stool_positions[si]
		var stool_glb: Node3D = _instantiate_glb("bar_stool.glb")
		if stool_glb != null:
			stool_glb.name = "BarStool_%d" % si
			stool_glb.position = sp
			bar_root.add_child(stool_glb)
		else:
			var fallback_stool: Node3D = _add_solid_box(bar_root, "BarStool_%d" % si, Vector3(0.42, 0.76, 0.42), sp + Vector3(0.0, 0.38, 0.0), _make_mat(Color("#6E1E24"), 0.6, 0.1), false)
			fallback_stool.name = "BarStool_%d" % si

	# Dark Gothic Bartender NPC behind counter (x = +4.95, y = 0.0, z = 0.0)
	var bartender: StaticBody3D = StaticBody3D.new()
	bartender.name = "BartenderNPC"
	bartender.position = Vector3(4.95, 0.0, 0.0)
	bartender.set_meta("interact_id", "bartender_shop")
	bartender.set_meta("interact_label", "[E] NÓI CHUYỆN VỚI CHỦ QUÁN BAR (SHOP)")
	interactables_root.add_child(bartender)

	var b_col: CollisionShape3D = CollisionShape3D.new()
	var b_cap: CapsuleShape3D = CapsuleShape3D.new()
	b_cap.radius = 0.65
	b_cap.height = 2.0
	b_col.shape = b_cap
	b_col.position = Vector3(-0.55, 1.15, 0.0)
	bartender.add_child(b_col)

	var npc_glb: Node3D = _instantiate_glb("bartender_npc.glb")
	if npc_glb != null:
		npc_glb.name = "BartenderGLB"
		bartender.add_child(npc_glb)
	else:
		var vest_mat: StandardMaterial3D = _make_mat(Color("#1A1318"), 0.7, 0.15)
		_add_solid_box(bartender, "TorsoFallback", Vector3(0.42, 1.60, 0.58), Vector3(0.0, 0.85, 0.0), vest_mat, false)

	var b_lbl: Label3D = Label3D.new()
	b_lbl.position = Vector3(0.0, 2.35, 0.0)
	b_lbl.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
	b_lbl.text = "CHỦ QUÁN BAR (SHOP)"
	b_lbl.font_size = 30
	b_lbl.pixel_size = 0.0045
	b_lbl.modulate = Color("#FCD34D")
	b_lbl.outline_size = 6
	bartender.add_child(b_lbl)

func _build_qliphoth_record_stand() -> void:
	if interactables_root == null:
		return

	var stand_mat: StandardMaterial3D = _make_mat(Color("#C9963A"), 0.32, 0.72)
	var card_back_mat: StandardMaterial3D = _make_mat(Color("#1B141A"), 0.65, 0.15)

	var stand: StaticBody3D = StaticBody3D.new()
	stand.name = "QliphothRecordStand"
	stand.position = Vector3(3.38, 1.12, -1.65)
	stand.rotation.y = deg_to_rad(18.0)
	stand.set_meta("interact_id", "qliphoth_record")
	stand.set_meta("interact_label", "[E] SOI LÁ BÀI QLIPHOTH (%d/10 ẤN)" % _get_lit_seal_count())
	interactables_root.add_child(stand)

	var col: CollisionShape3D = CollisionShape3D.new()
	var bs: BoxShape3D = BoxShape3D.new()
	bs.size = Vector3(0.50, 0.88, 0.62)
	col.shape = bs
	col.position = Vector3(0.0, 0.40, 0.0)
	stand.add_child(col)

	var stand_glb: Node3D = _instantiate_glb("qliphoth_stand.glb")
	if stand_glb != null:
		stand_glb.name = "QliphothStandGLB"
		stand.add_child(stand_glb)
	else:
		_add_solid_box(stand, "Base", Vector3(0.26, 0.05, 0.48), Vector3(0.0, 0.025, 0.0), stand_mat, false)

	# Tilted card holder facing local -X (tilted back 14° to match qliphoth_stand.glb)
	var card_pivot: Node3D = Node3D.new()
	card_pivot.name = "CardPivot"
	card_pivot.position = Vector3(-0.02, 0.42, 0.0)
	card_pivot.rotation.y = -PI * 0.5
	card_pivot.rotation.x = deg_to_rad(-14.0)
	stand.add_child(card_pivot)

	var card_w: float = 0.46
	var card_h: float = 0.64
	_add_solid_box(card_pivot, "CardBacking", Vector3(card_w + 0.024, card_h + 0.024, 0.018), Vector3(0.0, 0.0, -0.012), card_back_mat, false)

	var card_face: MeshInstance3D = MeshInstance3D.new()
	card_face.name = "CardBaseFace"
	var quad: QuadMesh = QuadMesh.new()
	quad.size = Vector2(card_w, card_h)
	card_face.mesh = quad
	card_face.position = Vector3(0.0, 0.0, 0.002)

	var card_mat: StandardMaterial3D = StandardMaterial3D.new()
	card_mat.roughness = 0.48
	if ResourceLoader.exists(QLIPHOTH_CARD_TEX_PATH):
		var tex: Texture2D = load(QLIPHOTH_CARD_TEX_PATH) as Texture2D
		if tex != null:
			card_mat.albedo_texture = tex
	else:
		card_mat.albedo_color = Color("#2C1C28")
	card_face.material_override = card_mat
	card_pivot.add_child(card_face)

	# 10 exact 1-1 Qliphoth glowing Sigil overlay quads (seal_01..10.png)
	_seal_mesh_nodes.clear()
	for i in range(10):
		var boss_id: int = i + 1
		var seal_path: String = QLIPHOTH_SEAL_TEX_FMT % boss_id
		var layer_mi: MeshInstance3D = MeshInstance3D.new()
		layer_mi.name = "SealLayer_%02d" % boss_id
		var sq: QuadMesh = QuadMesh.new()
		sq.size = Vector2(card_w, card_h)
		layer_mi.mesh = sq
		layer_mi.position = Vector3(0.0, 0.0, 0.004 + float(i) * 0.0005)

		var smat: StandardMaterial3D = StandardMaterial3D.new()
		smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		smat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		smat.cull_mode = BaseMaterial3D.CULL_BACK
		if ResourceLoader.exists(seal_path):
			var stex: Texture2D = load(seal_path) as Texture2D
			if stex != null:
				smat.albedo_texture = stex
				smat.emission_enabled = true
				smat.emission = Color.WHITE
				smat.emission_texture = stex
				smat.emission_energy_multiplier = 2.6
		else:
			var fb_col: Color = _get_boss_accent(boss_id)
			smat.albedo_color = fb_col
			smat.emission_enabled = true
			smat.emission = fb_col
			smat.emission_energy_multiplier = 2.6
		layer_mi.material_override = smat
		card_pivot.add_child(layer_mi)
		_seal_mesh_nodes.append(layer_mi)

	_refresh_qliphoth_seal_visuals()

	var lbl: Label3D = Label3D.new()
	lbl.position = Vector3(0.0, 0.94, 0.0)
	lbl.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
	lbl.text = "LÁ BÀI QLIPHOTH"
	lbl.font_size = 26
	lbl.pixel_size = 0.0040
	lbl.modulate = Color("#F59E0B")
	lbl.outline_size = 6
	stand.add_child(lbl)

func _refresh_qliphoth_seal_visuals() -> void:
	for i in range(_seal_mesh_nodes.size()):
		var boss_id: int = i + 1
		var layer_mi: MeshInstance3D = _seal_mesh_nodes[i]
		if layer_mi != null:
			layer_mi.visible = _is_seal_lit(boss_id)

	var stand: Node = interactables_root.get_node_or_null("QliphothRecordStand") if interactables_root != null else null
	if stand != null:
		stand.set_meta("interact_label", "[E] SOI LÁ BÀI QLIPHOTH (%d/10 ẤN)" % _get_lit_seal_count())

func _build_corridor_and_boss_door() -> void:
	var corridor: Node3D = get_node_or_null("Corridor") as Node3D
	if corridor == null:
		return

	var stone_mat: StandardMaterial3D = _make_pbr_mat("gothic_stone", Vector3(0.45, 0.45, 0.45), Color(0.82, 0.80, 0.88), 0.06, 1.25)
	var floor_stone: StandardMaterial3D = _make_pbr_mat("gothic_stone", Vector3(0.50, 0.50, 0.50), Color(0.68, 0.66, 0.74), 0.10, 1.15)
	var torch_fallback_mat: StandardMaterial3D = _make_mat(Color("#FB923C"), 0.2, 0.0, Color("#F97316"), 2.8)

	# 18m God of War Loading Corridor: z = -6.0 .. -24.0 (center z = -15.0)
	_add_solid_box(corridor, "CorridorFloor", Vector3(4.0, 0.3, 18.6), Vector3(0.0, -0.15, -15.1), floor_stone, true)
	_add_solid_box(corridor, "CorridorCeiling", Vector3(4.0, 0.3, 18.6), Vector3(0.0, 4.35, -15.1), stone_mat, true)
	_add_solid_box(corridor, "CorridorWallL", Vector3(0.3, 4.5, 18.6), Vector3(-2.05, 2.1, -15.1), stone_mat, true)
	_add_solid_box(corridor, "CorridorWallR", Vector3(0.3, 4.5, 18.6), Vector3(2.05, 2.1, -15.1), stone_mat, true)
	_add_solid_box(corridor, "CorridorBackCap", Vector3(4.2, 4.5, 0.3), Vector3(0.0, 2.1, -24.3), stone_mat, true)

	# 5 Gothic Stone Arches (gothic_arch.glb) evenly spaced along the 18m corridor
	var arch_z_positions: Array[float] = [-6.5, -10.5, -14.5, -18.5, -22.0]
	for ai in range(arch_z_positions.size()):
		var az: float = arch_z_positions[ai]
		var arch_glb: Node3D = _instantiate_glb("gothic_arch.glb")
		if arch_glb != null:
			arch_glb.name = "CorridorArch_%d" % ai
			arch_glb.position = Vector3(0.0, 0.0, az)
			corridor.add_child(arch_glb)

	# 6 Staggered Wall Torches (wall_torch.glb) along both walls with flickering firelight
	var torch_specs: Array[Dictionary] = [
		{"z": -8.5,  "side": -1.0},
		{"z": -10.8, "side":  1.0},
		{"z": -13.5, "side": -1.0},
		{"z": -15.8, "side":  1.0},
		{"z": -18.5, "side": -1.0},
		{"z": -20.5, "side":  1.0},
	]
	for ti in range(torch_specs.size()):
		var ts: Dictionary = torch_specs[ti]
		var tz: float = float(ts["z"])
		var side: float = float(ts["side"])
		var wall_x: float = side * 1.88
		var torch_glb: Node3D = _instantiate_glb("wall_torch.glb")
		if torch_glb != null:
			torch_glb.name = "CorridorTorch_%d" % ti
			torch_glb.position = Vector3(wall_x, 2.15, tz)
			torch_glb.rotation.y = PI * 0.5 if side < 0.0 else -PI * 0.5
			corridor.add_child(torch_glb)
		else:
			_add_solid_box(corridor, "TorchFallback_%d" % ti, Vector3(0.14, 0.24, 0.14), Vector3(side * 1.72, 2.35, tz), torch_fallback_mat, false)

		var t_light: OmniLight3D = OmniLight3D.new()
		t_light.name = "CorridorTorchLight_%d" % ti
		t_light.position = Vector3(side * 1.35, 2.55, tz)
		t_light.light_color = Color("#FF7D36")
		t_light.light_energy = 1.85
		t_light.omni_range = 7.8
		t_light.shadow_enabled = (ti % 2 == 0)
		t_light.shadow_bias = 0.05
		corridor.add_child(t_light)
		_register_flicker_light(t_light, 1.85, 6.2 + float(ti) * 0.65, 0.34, float(ti) * 1.45)

	# Floating golden dust motes along the Gothic corridor
	_add_dust_particles(corridor, "CorridorGoldenDust", Vector3(0.0, 2.0, -15.0), Vector3(1.5, 1.6, 8.2), Color(1.0, 0.72, 0.36, 0.48), 44)

	# Spawn current checkpoint Boss 3D Door at corridor end (z = -23.0)
	if boss_door_anchor == null:
		return
	for ch in boss_door_anchor.get_children():
		ch.queue_free()

	var cp: int = _get_checkpoint_boss_id()
	var bname: String = _get_boss_name(cp)
	var accent: Color = _get_boss_accent(cp)
	var model_path: String = "res://assets/models/door_%02d.glb" % cp

	var loaded_door: Node = null
	if ResourceLoader.exists(model_path):
		var packed: PackedScene = load(model_path) as PackedScene
		if packed != null:
			loaded_door = packed.instantiate()
	if loaded_door != null:
		if loaded_door is Node3D:
			(loaded_door as Node3D).scale = Vector3(0.76, 0.76, 0.76)
		boss_door_anchor.add_child(loaded_door)
	else:
		var fb_mat: StandardMaterial3D = _make_mat(accent.darkened(0.35), 0.35, 0.3, accent, 1.5)
		_add_solid_box(boss_door_anchor, "FallbackBossDoor", Vector3(2.2, 3.4, 0.35), Vector3(0.0, 1.7, 0.0), fb_mat, false)

	# Door interact collider
	var door_body: StaticBody3D = StaticBody3D.new()
	door_body.name = "BossDoorInteractBody"
	door_body.set_meta("interact_id", "enter_boss_door")
	door_body.set_meta("interact_label", "[E] MỞ CỬA BOSS #%d — %s" % [cp, bname.to_upper()])
	boss_door_anchor.add_child(door_body)

	var d_col: CollisionShape3D = CollisionShape3D.new()
	var d_box: BoxShape3D = BoxShape3D.new()
	d_box.size = Vector3(2.8, 3.6, 0.9)
	d_col.shape = d_box
	d_col.position = Vector3(0.0, 1.8, 0.0)
	door_body.add_child(d_col)

	# Door light & label
	_boss_door_light = OmniLight3D.new()
	_boss_door_light.position = Vector3(0.0, 2.3, 1.8)
	_boss_door_light.light_color = accent
	_boss_door_light.light_energy = 3.8
	_boss_door_light.omni_range = 9.0
	boss_door_anchor.add_child(_boss_door_light)

	var d_lbl: Label3D = Label3D.new()
	d_lbl.position = Vector3(0.0, 3.45, 0.55)
	d_lbl.text = "BOSS #%d — %s" % [cp, bname.to_upper()]
	d_lbl.font_size = 36
	d_lbl.pixel_size = 0.005
	d_lbl.modulate = accent.lightened(0.45)
	d_lbl.outline_size = 8
	boss_door_anchor.add_child(d_lbl)

# -------------------------------------------------------------
# HUD & Overlays Construction
# -------------------------------------------------------------

func _make_panel_style(bg: Color, border: Color, bw: int = 2, radius: int = 8) -> StyleBoxFlat:
	var sb: StyleBoxFlat = StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.border_width_left = bw
	sb.border_width_top = bw
	sb.border_width_right = bw
	sb.border_width_bottom = bw
	sb.corner_radius_top_left = radius
	sb.corner_radius_top_right = radius
	sb.corner_radius_bottom_left = radius
	sb.corner_radius_bottom_right = radius
	sb.content_margin_left = 18.0
	sb.content_margin_top = 14.0
	sb.content_margin_right = 18.0
	sb.content_margin_bottom = 14.0
	return sb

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
			v_mat.set_shader_parameter("vignette_strength", 0.28)
			vignette_rect.material = v_mat
	else:
		vignette_rect.color = Color(0.0, 0.0, 0.0, 0.0)
	hud_layer.add_child(vignette_rect)

	# Crosshair dot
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

	# Top-left compact campaign status pill
	var status_panel: PanelContainer = PanelContainer.new()
	status_panel.name = "CampaignStatusPanel"
	status_panel.offset_left = 20.0
	status_panel.offset_top = 18.0
	status_panel.offset_right = 560.0
	status_panel.offset_bottom = 86.0
	status_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	status_panel.add_theme_stylebox_override("panel", _make_panel_style(Color(0.08, 0.06, 0.09, 0.82), Color("#C9963A"), 2, 6))
	hud_layer.add_child(status_panel)

	_status_label = Label.new()
	_status_label.add_theme_font_size_override("font_size", 15)
	_status_label.add_theme_color_override("font_color", Color("#FEF3C7"))
	status_panel.add_child(_status_label)

	# Bottom-center interact prompt
	_prompt_panel = PanelContainer.new()
	_prompt_panel.name = "InteractPromptPanel"
	_prompt_panel.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_prompt_panel.offset_left = -280.0
	_prompt_panel.offset_top = -120.0
	_prompt_panel.offset_right = 280.0
	_prompt_panel.offset_bottom = -64.0
	_prompt_panel.visible = false
	_prompt_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_prompt_panel.add_theme_stylebox_override("panel", _make_panel_style(Color(0.07, 0.05, 0.08, 0.90), Color("#F59E0B"), 2, 8))
	hud_layer.add_child(_prompt_panel)

	_prompt_label = Label.new()
	_prompt_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_prompt_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_prompt_label.add_theme_font_size_override("font_size", 18)
	_prompt_label.add_theme_color_override("font_color", Color("#FDE68A"))
	_prompt_panel.add_child(_prompt_label)

	# Bottom-left corridor threaded loading status
	_corridor_status_label = Label.new()
	_corridor_status_label.name = "CorridorStatusLabel"
	_corridor_status_label.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_corridor_status_label.offset_left = 24.0
	_corridor_status_label.offset_top = -48.0
	_corridor_status_label.offset_right = 760.0
	_corridor_status_label.offset_bottom = -16.0
	_corridor_status_label.add_theme_font_size_override("font_size", 15)
	_corridor_status_label.add_theme_color_override("font_color", Color("#FCD34D"))
	_corridor_status_label.text = "WASD: Di chuyển • Chuột: Nhìn • E / Click trái: Tương tác • ESC: Thả chuột"
	hud_layer.add_child(_corridor_status_label)

	# Top-center Toast Notification Banner
	_toast_panel = PanelContainer.new()
	_toast_panel.name = "ToastBanner"
	_toast_panel.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_toast_panel.offset_left = -420.0
	_toast_panel.offset_top = 24.0
	_toast_panel.offset_right = 420.0
	_toast_panel.offset_bottom = 96.0
	_toast_panel.visible = false
	_toast_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_toast_panel.add_theme_stylebox_override("panel", _make_panel_style(Color(0.11, 0.06, 0.08, 0.94), Color("#F59E0B"), 2, 8))
	hud_layer.add_child(_toast_panel)

	_toast_label = Label.new()
	_toast_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_toast_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_toast_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_toast_label.add_theme_font_size_override("font_size", 17)
	_toast_label.add_theme_color_override("font_color", Color("#FEF3C7"))
	_toast_panel.add_child(_toast_label)

	# Modal backdrop
	_overlay_backdrop = ColorRect.new()
	_overlay_backdrop.name = "OverlayBackdrop"
	_overlay_backdrop.set_anchors_preset(Control.PRESET_FULL_RECT)
	_overlay_backdrop.color = Color(0.02, 0.015, 0.03, 0.72)
	_overlay_backdrop.visible = false
	hud_layer.add_child(_overlay_backdrop)

	_build_deck_overlay()
	_build_shop_overlay()
	_build_record_overlay()
	_build_tutorial_overlay()
	_build_settings_overlay()
	_build_bartender_dialogue()

	# Two Black Eyelids for DEFEAT_KNOCKBACK wake-up effect
	_top_eyelid = ColorRect.new()
	_top_eyelid.name = "TopEyelid"
	_top_eyelid.color = Color(0.0, 0.0, 0.0, 1.0)
	_top_eyelid.set_anchors_preset(Control.PRESET_TOP_WIDE)
	_top_eyelid.offset_bottom = 0.0
	_top_eyelid.visible = false
	_top_eyelid.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_layer.add_child(_top_eyelid)

	_bottom_eyelid = ColorRect.new()
	_bottom_eyelid.name = "BottomEyelid"
	_bottom_eyelid.color = Color(0.0, 0.0, 0.0, 1.0)
	_bottom_eyelid.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_bottom_eyelid.offset_top = 0.0
	_bottom_eyelid.visible = false
	_bottom_eyelid.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_layer.add_child(_bottom_eyelid)

	# Fullscreen FadeRect for smooth scene transitions
	_fade_rect = ColorRect.new()
	_fade_rect.name = "FadeRect"
	_fade_rect.color = Color(0.0, 0.0, 0.0, 0.0)
	_fade_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	_fade_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud_layer.add_child(_fade_rect)

	_refresh_status_hud()

func _make_modal_panel(node_name: String, w: float, h: float, border_col: Color = Color("#C9963A")) -> PanelContainer:
	var p: PanelContainer = PanelContainer.new()
	p.name = node_name
	p.set_anchors_preset(Control.PRESET_CENTER)
	p.offset_left = -w * 0.5
	p.offset_top = -h * 0.5
	p.offset_right = w * 0.5
	p.offset_bottom = h * 0.5
	p.visible = false
	p.add_theme_stylebox_override("panel", _make_panel_style(Color(0.07, 0.055, 0.09, 0.97), border_col, 3, 10))
	hud_layer.add_child(p)
	return p

func _build_deck_overlay() -> void:
	_deck_overlay = _make_modal_panel("DeckBuilderOverlay", 1180.0, 780.0, Color("#F59E0B"))
	var vb: VBoxContainer = VBoxContainer.new()
	vb.add_theme_constant_override("separation", 10)
	_deck_overlay.add_child(vb)

	var header: HBoxContainer = HBoxContainer.new()
	vb.add_child(header)

	var title: Label = Label.new()
	title.text = "BỘ BÀI 27 LÁ (DECK BUILDER)"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.add_theme_font_size_override("font_size", 24)
	title.add_theme_color_override("font_color", Color("#FDE68A"))
	header.add_child(title)

	var close_btn: Button = Button.new()
	close_btn.text = "ĐÓNG [ESC]"
	close_btn.pressed.connect(_close_active_overlay)
	header.add_child(close_btn)

	var info_row: HBoxContainer = HBoxContainer.new()
	info_row.add_theme_constant_override("separation", 24)
	vb.add_child(info_row)

	_deck_count_label = Label.new()
	_deck_count_label.add_theme_font_size_override("font_size", 16)
	_deck_count_label.add_theme_color_override("font_color", Color("#FEF3C7"))
	info_row.add_child(_deck_count_label)

	_deck_divine_label = Label.new()
	_deck_divine_label.add_theme_font_size_override("font_size", 16)
	_deck_divine_label.add_theme_color_override("font_color", Color("#38BDF8"))
	info_row.add_child(_deck_divine_label)

	_deck_status_label = Label.new()
	_deck_status_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_deck_status_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_deck_status_label.add_theme_font_size_override("font_size", 15)
	_deck_status_label.add_theme_color_override("font_color", Color("#86EFAC"))
	info_row.add_child(_deck_status_label)

	var scroll: ScrollContainer = ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vb.add_child(scroll)

	_deck_grid = GridContainer.new()
	_deck_grid.columns = 3
	_deck_grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_deck_grid.add_theme_constant_override("h_separation", 10)
	_deck_grid.add_theme_constant_override("v_separation", 8)
	scroll.add_child(_deck_grid)

	var footer: HBoxContainer = HBoxContainer.new()
	footer.alignment = BoxContainer.ALIGNMENT_END
	footer.add_theme_constant_override("separation", 12)
	vb.add_child(footer)

	var reset_btn: Button = Button.new()
	reset_btn.text = "KHÔI PHỤC DECK MẶC ĐỊNH (27 LÁ)"
	reset_btn.pressed.connect(_on_deck_reset_default)
	footer.add_child(reset_btn)

	var save_btn: Button = Button.new()
	save_btn.text = "LƯU BỘ BÀI 27 LÁ"
	save_btn.pressed.connect(_on_deck_save_pressed)
	footer.add_child(save_btn)

func _build_shop_overlay() -> void:
	_shop_overlay = _make_modal_panel("BarShopOverlay", 1120.0, 740.0, Color("#F59E0B"))
	var vb: VBoxContainer = VBoxContainer.new()
	vb.add_theme_constant_override("separation", 12)
	_shop_overlay.add_child(vb)

	var header: HBoxContainer = HBoxContainer.new()
	vb.add_child(header)

	var title: Label = Label.new()
	title.text = "QUẦY BAR SHOP — BÀI THẦN THÁNH & ĐỒ UỐNG BỔ TRỢ"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.add_theme_font_size_override("font_size", 22)
	title.add_theme_color_override("font_color", Color("#FDE68A"))
	header.add_child(title)

	var close_btn: Button = Button.new()
	close_btn.text = "ĐÓNG [ESC]"
	close_btn.pressed.connect(_close_active_overlay)
	header.add_child(close_btn)

	var stats: HBoxContainer = HBoxContainer.new()
	stats.add_theme_constant_override("separation", 24)
	vb.add_child(stats)

	_shop_gold_label = Label.new()
	_shop_gold_label.add_theme_font_size_override("font_size", 18)
	_shop_gold_label.add_theme_color_override("font_color", Color("#FACC15"))
	stats.add_child(_shop_gold_label)

	_shop_buff_label = Label.new()
	_shop_buff_label.add_theme_font_size_override("font_size", 16)
	_shop_buff_label.add_theme_color_override("font_color", Color("#86EFAC"))
	stats.add_child(_shop_buff_label)

	var drinks_title: Label = Label.new()
	drinks_title.text = "ĐỒ UỐNG BỔ TRỢ (CHO VÁN TIẾP THEO):"
	drinks_title.add_theme_font_size_override("font_size", 16)
	drinks_title.add_theme_color_override("font_color", Color("#FDBA74"))
	vb.add_child(drinks_title)

	_shop_drinks_box = VBoxContainer.new()
	_shop_drinks_box.add_theme_constant_override("separation", 6)
	vb.add_child(_shop_drinks_box)

	var div_title: Label = Label.new()
	div_title.text = "10 Ô BÀI THẦN THÁNH (ĐỐI TRỌNG LÁ MEGA — CHỜ CHỐT HIỆU ỨNG):"
	div_title.add_theme_font_size_override("font_size", 16)
	div_title.add_theme_color_override("font_color", Color("#93C5FD"))
	vb.add_child(div_title)

	var scroll: ScrollContainer = ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vb.add_child(scroll)

	_shop_divine_grid = GridContainer.new()
	_shop_divine_grid.columns = 2
	_shop_divine_grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_shop_divine_grid.add_theme_constant_override("h_separation", 10)
	_shop_divine_grid.add_theme_constant_override("v_separation", 8)
	scroll.add_child(_shop_divine_grid)

func _build_record_overlay() -> void:
	_record_overlay = _make_modal_panel("QliphothRecordOverlay", 1040.0, 720.0, Color("#E11D48"))
	var vb: VBoxContainer = VBoxContainer.new()
	vb.add_theme_constant_override("separation", 12)
	_record_overlay.add_child(vb)

	var header: HBoxContainer = HBoxContainer.new()
	vb.add_child(header)

	var title: Label = Label.new()
	title.text = "LÁ BÀI RECORD CÂY QLIPHOTH — CHÌA KHÓA PHÁ ĐẢO"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.add_theme_font_size_override("font_size", 22)
	title.add_theme_color_override("font_color", Color("#FDE68A"))
	header.add_child(title)

	var close_btn: Button = Button.new()
	close_btn.text = "ĐÓNG [ESC]"
	close_btn.pressed.connect(_close_active_overlay)
	header.add_child(close_btn)

	var content: HBoxContainer = HBoxContainer.new()
	content.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content.add_theme_constant_override("separation", 24)
	vb.add_child(content)

	var tex_rect: TextureRect = TextureRect.new()
	tex_rect.name = "RecordCardTex"
	tex_rect.custom_minimum_size = Vector2(390.0, 542.0)
	tex_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tex_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	if ResourceLoader.exists(QLIPHOTH_CARD_TEX_PATH):
		tex_rect.texture = load(QLIPHOTH_CARD_TEX_PATH) as Texture2D
	content.add_child(tex_rect)

	# 10 exact 1-1 aligned glowing Sigil overlays (seal_01..10.png) stacked on RecordCardTex
	_record_overlay_seals.clear()
	for i in range(1, 11):
		var seal_rect: TextureRect = TextureRect.new()
		seal_rect.name = "SealTex_%02d" % i
		seal_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
		seal_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		seal_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		seal_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var spath: String = QLIPHOTH_SEAL_TEX_FMT % i
		if ResourceLoader.exists(spath):
			seal_rect.texture = load(spath) as Texture2D
		seal_rect.visible = _is_seal_lit(i)
		tex_rect.add_child(seal_rect)
		_record_overlay_seals.append(seal_rect)

	var right_vb: VBoxContainer = VBoxContainer.new()
	right_vb.name = "SealsListVBox"
	right_vb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right_vb.add_theme_constant_override("separation", 8)
	content.add_child(right_vb)

func _build_tutorial_overlay() -> void:
	_tutorial_overlay = _make_modal_panel("TutorialOverlay", 920.0, 640.0, Color("#38BDF8"))
	var vb: VBoxContainer = VBoxContainer.new()
	vb.add_theme_constant_override("separation", 12)
	_tutorial_overlay.add_child(vb)

	var header: HBoxContainer = HBoxContainer.new()
	vb.add_child(header)
	var title: Label = Label.new()
	title.text = "LUẬT CHƠI & HƯỚNG DẪN CHESS TO DIE"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.add_theme_font_size_override("font_size", 22)
	title.add_theme_color_override("font_color", Color("#BAE6FD"))
	header.add_child(title)
	var close_btn: Button = Button.new()
	close_btn.text = "ĐÓNG [ESC]"
	close_btn.pressed.connect(_close_active_overlay)
	header.add_child(close_btn)

	var body: Label = Label.new()
	body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_theme_font_size_override("font_size", 16)
	body.add_theme_color_override("font_color", Color("#F3F4F6"))
	body.text = (
		"1. LUỒNG LƯỢT CHƠI: Rút bài (mỗi 2 nước đi bấm Deck để rút) → Dùng bài (tối đa 1 Active + úp 1 Passive mỗi lượt) → Đi 1 nước cờ → Kết thúc lượt.\n\n"
		+ "2. BÀI ACTIVE (THE SUN) & PASSIVE (THE MOON): Kéo thả hoặc bấm vào Active Slot / 4 ô Passive Slot bên phải bàn cờ. Hover lên lá bài để phóng to xem chi tiết.\n\n"
		+ "3. LÁ MEGA (THE ABYSS) & 10 BOSS QLIPHOTH: Mỗi Boss sở hữu 2 lá Mega Lãnh Địa cực mạnh đặt tại MegaSlot. Hạ Boss #1 (Naamah) để mở Quầy Bar Shop.\n\n"
		+ "4. BÀI THẦN THÁNH TRONG BỘ 27 LÁ: Boss #1–#4 mang tối đa 1 lá; Boss #5–#7 tối đa 2 lá; Boss #8–#10 tối đa 3 lá.\n\n"
		+ "5. VÒNG LỬA SINH TỬ & THÁNH CHIẾN: Khi còn rất ít quân, Vòng Lửa thu hẹp bàn cờ; khi chỉ còn 2 Vua, Thánh Chiến mở ra và Vua được ăn nhau trực tiếp.\n\n"
		+ "6. CHECKPOINT & VÒNG LẶP QUÁN RƯỢU: Thắng Boss → đi hành lang sau lưng Boss vòng về Quán Rượu thắp sáng ấn trên Lá Bài Qliphoth. Thua Boss → tỉnh dậy tại Quán Bar, giữ nguyên checkpoint và nhận vàng an ủi."
	)
	vb.add_child(body)

func _build_settings_overlay() -> void:
	_settings_overlay = _make_modal_panel("SettingsOverlay", 640.0, 420.0, Color("#A855F7"))
	var vb: VBoxContainer = VBoxContainer.new()
	vb.add_theme_constant_override("separation", 16)
	_settings_overlay.add_child(vb)

	var header: HBoxContainer = HBoxContainer.new()
	vb.add_child(header)
	var title: Label = Label.new()
	title.text = "CÀI ĐẶT (SETTINGS)"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.add_theme_font_size_override("font_size", 22)
	title.add_theme_color_override("font_color", Color("#E9D5FF"))
	header.add_child(title)
	var close_btn: Button = Button.new()
	close_btn.text = "ĐÓNG [ESC]"
	close_btn.pressed.connect(_close_active_overlay)
	header.add_child(close_btn)

	# Mouse sensitivity
	var sens_lbl: Label = Label.new()
	sens_lbl.text = "Độ nhạy chuột FPS:"
	vb.add_child(sens_lbl)
	var sens_slider: HSlider = HSlider.new()
	sens_slider.min_value = 0.0008
	sens_slider.max_value = 0.0060
	sens_slider.step = 0.0002
	sens_slider.value = fps_player.mouse_sensitivity if fps_player != null else 0.0024
	sens_slider.value_changed.connect(func(v: float):
		if fps_player != null:
			fps_player.set_sensitivity(v)
	)
	vb.add_child(sens_slider)

	# Master Volume
	var vol_lbl: Label = Label.new()
	vol_lbl.text = "Âm lượng tổng (Master Volume):"
	vb.add_child(vol_lbl)
	var vol_slider: HSlider = HSlider.new()
	vol_slider.min_value = -40.0
	vol_slider.max_value = 0.0
	vol_slider.step = 1.0
	vol_slider.value = AudioServer.get_bus_volume_db(0) if AudioServer.bus_count > 0 else 0.0
	vol_slider.value_changed.connect(func(v: float):
		if AudioServer.bus_count > 0:
			AudioServer.set_bus_volume_db(0, v)
	)
	vb.add_child(vol_slider)

	# Fullscreen toggle
	var fs_btn: CheckButton = CheckButton.new()
	fs_btn.text = "Chế độ Toàn Màn Hình (Fullscreen)"
	fs_btn.button_pressed = (DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN)
	fs_btn.toggled.connect(func(on: bool):
		if DisplayServer.get_name() != "headless":
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if on else DisplayServer.WINDOW_MODE_WINDOWED)
	)
	vb.add_child(fs_btn)

func _build_bartender_dialogue() -> void:
	_bartender_dialogue = _make_modal_panel("BartenderDialogue", 760.0, 220.0, Color("#F59E0B"))
	var vb: VBoxContainer = VBoxContainer.new()
	vb.add_theme_constant_override("separation", 14)
	_bartender_dialogue.add_child(vb)

	var speaker: Label = Label.new()
	speaker.text = "CHỦ QUÁN BAR:"
	speaker.add_theme_font_size_override("font_size", 18)
	speaker.add_theme_color_override("font_color", Color("#FCD34D"))
	vb.add_child(speaker)

	var line: Label = Label.new()
	line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	line.add_theme_font_size_override("font_size", 17)
	line.add_theme_color_override("font_color", Color("#F3F4F6"))
	line.text = "\"Hãy hạ Naamah phía sau cánh cửa kia trước, rồi ta sẽ mở kho Bài Thần Thánh & Rượu Bổ Trợ cho ngươi.\""
	vb.add_child(line)

	var ok_btn: Button = Button.new()
	ok_btn.text = "ĐÃ HIỂU [ESC]"
	ok_btn.pressed.connect(_close_active_overlay)
	vb.add_child(ok_btn)

# -------------------------------------------------------------
# Signals & Interaction Routing
# -------------------------------------------------------------

func _connect_signals() -> void:
	if fps_player != null:
		if not fps_player.interacted.is_connected(_on_player_interacted):
			fps_player.interacted.connect(_on_player_interacted)
		if not fps_player.hovered_interact_changed.is_connected(_on_hovered_interact_changed):
			fps_player.hovered_interact_changed.connect(_on_hovered_interact_changed)
		if not fps_player.escape_pressed.is_connected(_on_escape_pressed):
			fps_player.escape_pressed.connect(_on_escape_pressed)

	if corridor_load_trigger != null and not corridor_load_trigger.body_entered.is_connected(_on_corridor_entered):
		corridor_load_trigger.body_entered.connect(_on_corridor_entered)

func _on_hovered_interact_changed(interact_id: String, label_text: String, _node: Node) -> void:
	if _prompt_panel == null or _prompt_label == null:
		return
	if _active_overlay != null or interact_id == "":
		_prompt_panel.visible = false
		return
	_prompt_label.text = label_text if label_text != "" else "[E] TƯƠNG TÁC"
	_prompt_panel.visible = true

func _on_escape_pressed() -> void:
	if _active_overlay != null:
		_close_active_overlay()
		return
	if fps_player != null:
		fps_player.set_mouse_captured(not fps_player.mouse_captured)

func _on_player_interacted(interact_id: String, _node: Node) -> void:
	if _active_overlay != null or _transitioning:
		return
	match interact_id:
		"menu_deck":
			_open_deck_builder()
		"menu_tutorial":
			_open_overlay(_tutorial_overlay)
		"menu_settings":
			_open_overlay(_settings_overlay)
		"menu_doors_dev":
			_go_to_scene_direct(DOOR_SELECT_SCENE_PATH)
		"menu_quit":
			if get_tree() != null:
				get_tree().quit()
		"practice_table":
			var cs: Variant = _get_campaign()
			if cs != null:
				cs.set("is_practice_mode", true)
			Engine.set_meta("selected_boss_id", 0)
			_go_to_scene_direct(GAME_SCENE_PATH)
		"bartender_shop":
			if _is_shop_unlocked():
				_open_shop_overlay()
			else:
				_open_overlay(_bartender_dialogue)
		"qliphoth_record":
			_open_record_overlay()
		"enter_boss_door":
			_enter_boss_room_via_door()

func _on_corridor_entered(body: Node) -> void:
	if body != fps_player or _corridor_loading_started:
		return
	_corridor_loading_started = true
	if ResourceLoader.exists(BOSS_ROOM_SCENE_PATH):
		ResourceLoader.load_threaded_request(BOSS_ROOM_SCENE_PATH)
	var cp: int = _get_checkpoint_boss_id()
	var bname: String = _get_boss_name(cp)
	if _corridor_status_label != null:
		_corridor_status_label.text = "Đang tiến vào tầng Qliphoth #%d — %s..." % [cp, bname]

func _enter_boss_room_via_door() -> void:
	if _transitioning:
		return
	_transitioning = true
	if fps_player != null:
		fps_player.movement_locked = true
		fps_player.set_mouse_captured(false)

	var cp: int = _get_checkpoint_boss_id()
	Engine.set_meta("selected_boss_id", cp)
	var cs: Variant = _get_campaign()
	if cs != null:
		cs.set("boss_room_entry_mode", "APPROACH")
		cs.set("is_practice_mode", false)

	var tw: Tween = create_tween()
	tw.tween_property(_fade_rect, "color:a", 1.0, 0.35)
	tw.finished.connect(func():
		if get_tree() == null:
			return
		if _corridor_loading_started:
			var status: ResourceLoader.ThreadLoadStatus = ResourceLoader.load_threaded_get_status(BOSS_ROOM_SCENE_PATH)
			if status == ResourceLoader.THREAD_LOAD_LOADED:
				var packed: PackedScene = ResourceLoader.load_threaded_get(BOSS_ROOM_SCENE_PATH) as PackedScene
				if packed != null:
					get_tree().change_scene_to_packed(packed)
					return
		if ResourceLoader.exists(BOSS_ROOM_SCENE_PATH):
			get_tree().change_scene_to_file(BOSS_ROOM_SCENE_PATH)
	)

func _go_to_scene_direct(path: String) -> void:
	if _transitioning:
		return
	_transitioning = true
	if fps_player != null:
		fps_player.movement_locked = true
		fps_player.set_mouse_captured(false)
	if get_tree() != null and ResourceLoader.exists(path):
		get_tree().change_scene_to_file(path)

# -------------------------------------------------------------
# Overlay Open / Close & Data Population
# -------------------------------------------------------------

func _open_overlay(panel: Control) -> void:
	if panel == null:
		return
	_active_overlay = panel
	_overlay_backdrop.visible = true
	panel.visible = true
	if _prompt_panel != null:
		_prompt_panel.visible = false
	if fps_player != null:
		fps_player.movement_locked = true
		fps_player.set_mouse_captured(false)

func _close_active_overlay() -> void:
	if _active_overlay != null:
		_active_overlay.visible = false
		_active_overlay = null
	if _overlay_backdrop != null:
		_overlay_backdrop.visible = false
	if fps_player != null:
		fps_player.movement_locked = false
		fps_player.set_mouse_captured(true)
	_refresh_status_hud()

func _open_deck_builder() -> void:
	_editing_deck_ids.clear()
	var cs: Variant = _get_campaign()
	if cs != null:
		var saved: Variant = cs.get("player_deck_ids")
		if typeof(saved) == TYPE_ARRAY and not (saved as Array).is_empty():
			for cid in (saved as Array):
				_editing_deck_ids.append(String(cid))
		elif cs.has_method("build_player_deck_resources"):
			var res_list: Variant = cs.call("build_player_deck_resources")
			if typeof(res_list) == TYPE_ARRAY:
				for c in (res_list as Array):
					if c is CardResource:
						_editing_deck_ids.append((c as CardResource).id)

	if _editing_deck_ids.is_empty():
		var tmp_eng: CardEngine = CardEngine.new()
		tmp_eng.setup_default_deck()
		for c in tmp_eng.draw_pile:
			_editing_deck_ids.append(c.id)

	_rebuild_deck_grid()
	_open_overlay(_deck_overlay)

func _rebuild_deck_grid() -> void:
	if _deck_grid == null:
		return
	for ch in _deck_grid.get_children():
		ch.queue_free()

	var counts: Dictionary = {}
	var divine_count: int = 0
	for cid in _editing_deck_ids:
		counts[cid] = int(counts.get(cid, 0)) + 1
		if cid.begins_with("DIVINE_"):
			divine_count += 1

	var all_cards_dict: Dictionary = CardDatabase.get_all_cards()
	var sorted_ids: Array = all_cards_dict.keys()
	sorted_ids.sort()
	for cid_key in sorted_ids:
		var card: CardResource = all_cards_dict.get(cid_key) as CardResource
		if card == null or card.id.begins_with("MEGA_"):
			continue
		var cur_cnt: int = int(counts.get(card.id, 0))
		var row: PanelContainer = PanelContainer.new()
		var tag_col: Color = Color("#F59E0B") if card.is_active() else Color("#64B5F6")
		row.add_theme_stylebox_override("panel", _make_panel_style(Color(0.11, 0.09, 0.14, 0.92), tag_col if cur_cnt > 0 else Color(0.28, 0.25, 0.32, 0.6), 1, 6))
		_deck_grid.add_child(row)

		var hb: HBoxContainer = HBoxContainer.new()
		hb.add_theme_constant_override("separation", 6)
		row.add_child(hb)

		var lbl: Label = Label.new()
		lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		lbl.text = "%s (%s) [x%d]" % [card.title, "ACT" if card.is_active() else "PAS", cur_cnt]
		lbl.clip_text = true
		lbl.add_theme_font_size_override("font_size", 13)
		hb.add_child(lbl)

		var minus_b: Button = Button.new()
		minus_b.text = "-"
		minus_b.disabled = cur_cnt <= 0
		minus_b.pressed.connect(func():
			var idx: int = _editing_deck_ids.find(card.id)
			if idx != -1:
				_editing_deck_ids.remove_at(idx)
				_rebuild_deck_grid()
		)
		hb.add_child(minus_b)

		var plus_b: Button = Button.new()
		plus_b.text = "+"
		plus_b.disabled = (_editing_deck_ids.size() >= CardEngine.DECK_SIZE)
		plus_b.pressed.connect(func():
			if _editing_deck_ids.size() < CardEngine.DECK_SIZE:
				_editing_deck_ids.append(card.id)
				_rebuild_deck_grid()
		)
		hb.add_child(plus_b)

	var max_div: int = _get_max_divine_allowed()
	if _deck_count_label != null:
		_deck_count_label.text = "Số lá trong Deck: %d / %d" % [_editing_deck_ids.size(), CardEngine.DECK_SIZE]
	if _deck_divine_label != null:
		_deck_divine_label.text = "Giới hạn Bài Thần Thánh (Boss #%d): %d / %d lá (Mốc: 1–4: 1 | 5–7: 2 | 8–10: 3)" % [_get_checkpoint_boss_id(), divine_count, max_div]
	if _deck_status_label != null:
		_deck_status_label.text = "Hợp lệ — Sẵn sàng lưu!" if _editing_deck_ids.size() == CardEngine.DECK_SIZE else "Cần đúng 27 lá bài!"

func _on_deck_reset_default() -> void:
	_editing_deck_ids.clear()
	var tmp_eng: CardEngine = CardEngine.new()
	tmp_eng.setup_default_deck()
	for c in tmp_eng.draw_pile:
		_editing_deck_ids.append(c.id)
	_rebuild_deck_grid()

func _on_deck_save_pressed() -> void:
	var cs: Variant = _get_campaign()
	if cs != null and cs.has_method("set_player_deck"):
		var ok: bool = bool(cs.call("set_player_deck", _editing_deck_ids))
		if ok:
			_show_toast("Đã lưu bộ bài 27 lá mới!")
			_close_active_overlay()
		else:
			if _deck_status_label != null:
				_deck_status_label.text = "Bộ bài chưa hợp lệ (phải đủ 27 lá & đúng giới hạn Bài Thần Thánh)!"
	else:
		_close_active_overlay()

func _open_shop_overlay() -> void:
	_refresh_shop_ui()
	_open_overlay(_shop_overlay)

func _refresh_shop_ui() -> void:
	var cs: Variant = _get_campaign()
	var gold: int = _get_gold()
	var active_buff: String = String(cs.get("active_drink_buff")) if cs != null else ""
	if _shop_gold_label != null:
		_shop_gold_label.text = "VÀNG HIỆN CÓ: %d G" % gold
	if _shop_buff_label != null:
		_shop_buff_label.text = "Đồ uống đang hiệu lực: %s | Slot Bài Thần Thánh: tối đa %d lá" % [active_buff if active_buff != "" else "(Chưa uống)", _get_max_divine_allowed()]

	if _shop_drinks_box != null:
		for ch in _shop_drinks_box.get_children():
			ch.queue_free()
		var drinks: Array = []
		if cs != null and cs.has_method("get_shop_drinks_catalog"):
			drinks = cs.call("get_shop_drinks_catalog") as Array
		if drinks.is_empty():
			drinks = [
				{"id": "DRINK_01", "name": "Rượu Vang Huyết Ấn [TBD]", "cost": 50, "desc": "Bổ trợ ván tiếp theo (khung thử nghiệm)"},
				{"id": "DRINK_02", "name": "Bia Đen Qliphoth [TBD]", "cost": 75, "desc": "Bổ trợ ván tiếp theo (khung thử nghiệm)"},
			]
		for d_item in drinks:
			if typeof(d_item) != TYPE_DICTIONARY:
				continue
			var d: Dictionary = d_item as Dictionary
			var d_id: String = String(d.get("id", "DRINK"))
			var d_name: String = String(d.get("name", d_id))
			var d_cost: int = int(d.get("cost", 50))
			var d_desc: String = String(d.get("desc", d.get("description", "")))

			var row: HBoxContainer = HBoxContainer.new()
			row.add_theme_constant_override("separation", 12)
			_shop_drinks_box.add_child(row)

			var lbl: Label = Label.new()
			lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			lbl.text = "• %s — %s (%d G)" % [d_name, d_desc, d_cost]
			lbl.add_theme_font_size_override("font_size", 15)
			row.add_child(lbl)

			var buy_btn: Button = Button.new()
			buy_btn.text = "ĐÃ MUA" if active_buff == d_id else "MUA (%d G)" % d_cost
			buy_btn.disabled = (active_buff != "" or gold < d_cost)
			buy_btn.pressed.connect(func():
				if cs != null and cs.has_method("buy_drink_buff"):
					if bool(cs.call("buy_drink_buff", d_id, d_cost)):
						_show_toast("Đã mua %s cho trận đấu tiếp theo!" % d_name)
						_refresh_shop_ui()
						_refresh_status_hud()
			)
			row.add_child(buy_btn)

	if _shop_divine_grid != null:
		for ch in _shop_divine_grid.get_children():
			ch.queue_free()
		var slots: Array = []
		if cs != null and cs.has_method("get_divine_cards_slots"):
			slots = cs.call("get_divine_cards_slots") as Array
		if slots.is_empty():
			for i in range(1, 11):
				slots.append({"id": "DIVINE_%02d" % i, "name": "Lá Bài Thần Thánh #%d [TBD]" % i, "tbd": true})
		for s_item in slots:
			if typeof(s_item) != TYPE_DICTIONARY:
				continue
			var s: Dictionary = s_item as Dictionary
			var card_box: PanelContainer = PanelContainer.new()
			card_box.add_theme_stylebox_override("panel", _make_panel_style(Color(0.10, 0.11, 0.16, 0.92), Color("#38BDF8"), 1, 6))
			_shop_divine_grid.add_child(card_box)

			var slbl: Label = Label.new()
			slbl.text = "%s — %s\n[TBD - Chờ Game Designer chốt hiệu ứng]" % [String(s.get("id", "")), String(s.get("name", "Bài Thần Thánh"))]
			slbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			slbl.add_theme_font_size_override("font_size", 14)
			card_box.add_child(slbl)

func _open_record_overlay() -> void:
	for i in range(_record_overlay_seals.size()):
		var sr: TextureRect = _record_overlay_seals[i]
		if sr != null:
			sr.visible = _is_seal_lit(i + 1)
	_refresh_qliphoth_seal_visuals()

	var list_box: VBoxContainer = _record_overlay.find_child("SealsListVBox", true, false) as VBoxContainer
	if list_box != null:
		for ch in list_box.get_children():
			ch.queue_free()
		var lit_count: int = _get_lit_seal_count()
		var summary: Label = Label.new()
		summary.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		summary.add_theme_font_size_override("font_size", 16)
		summary.add_theme_color_override("font_color", Color("#FCD34D"))
		if lit_count >= 10:
			summary.text = "ĐÃ GOM ĐỦ 10/10 ẤN! LÁ BÀI QLIPHOTH ĐÃ THÀNH CHÌA KHÓA MỞ CÁNH CỬA PHÁ ĐẢO!"
		else:
			summary.text = "Tiến độ: %d / 10 Ấn Qliphoth đã thắp sáng.\nGom đủ 10/10 Ấn để biến Lá Bài thành Chìa Khóa mở Cánh Cửa Phá Đảo." % lit_count
		list_box.add_child(summary)

		for i in range(1, 11):
			var lit: bool = _is_seal_lit(i)
			var row_lbl: Label = Label.new()
			row_lbl.add_theme_font_size_override("font_size", 15)
			row_lbl.add_theme_color_override("font_color", Color("#FDE68A") if lit else Color("#9CA3AF"))
			row_lbl.text = "%s Ấn #%02d — %s" % ["[★ ĐÃ MỞ]" if lit else "[  CHƯA ]", i, _get_boss_name(i)]
			list_box.add_child(row_lbl)

	_open_overlay(_record_overlay)

# -------------------------------------------------------------
# Entry State Handling (FRESH / VICTORY_LOOP / DEFEAT_KNOCKBACK)
# -------------------------------------------------------------

func _apply_entry_state() -> void:
	var cs: Variant = _get_campaign()
	var mode: String = String(cs.get("return_mode")) if cs != null else "FRESH"
	var last_boss: int = int(cs.get("last_battle_boss_id")) if cs != null else _get_checkpoint_boss_id()
	var last_gold: int = int(cs.get("last_reward_gold")) if cs != null else 0

	if mode == "DEFEAT_KNOCKBACK":
		if fps_player != null:
			fps_player.position = Vector3(0.4, 0.1, 1.4)
			fps_player.set_look_angles(deg_to_rad(-28.0), deg_to_rad(-4.0))
			fps_player.movement_locked = true
		_play_eyelid_wakeup_effect(last_boss, last_gold)
		if cs != null:
			cs.set("return_mode", "FRESH")
	elif mode == "VICTORY_LOOP":
		if fps_player != null:
			fps_player.position = Vector3(0.0, 0.1, -3.6)
			fps_player.set_look_angles(PI, 0.0)
			fps_player.movement_locked = false
			fps_player.set_mouse_captured(true)
		var msg: String = "Chiến thắng! Ấn Qliphoth #%d đã thắp sáng trên Lá Bài tại Quầy Bar (+%d Vàng)" % [last_boss, last_gold]
		if last_boss == 1 and _is_shop_unlocked():
			msg += "\nQUẦY BAR SHOP ĐÃ MỞ KHÓA!"
		_show_toast(msg, 5.5)
		if cs != null:
			cs.set("return_mode", "FRESH")
	else:
		if fps_player != null:
			fps_player.position = Vector3(0.0, 0.1, 3.2)
			fps_player.set_look_angles(0.0, 0.0)
			fps_player.movement_locked = false
			fps_player.set_mouse_captured(true)

	_refresh_status_hud()
	_refresh_qliphoth_seal_visuals()

func _play_eyelid_wakeup_effect(boss_id: int, consolation_gold: int) -> void:
	if _top_eyelid == null or _bottom_eyelid == null:
		if fps_player != null:
			fps_player.movement_locked = false
			fps_player.set_mouse_captured(true)
		return

	var half_h: float = 540.0
	if get_viewport() != null and get_viewport().get_visible_rect().size.y > 0.0:
		half_h = get_viewport().get_visible_rect().size.y * 0.52

	_top_eyelid.visible = true
	_bottom_eyelid.visible = true
	_top_eyelid.offset_bottom = half_h
	_bottom_eyelid.offset_top = -half_h

	var tw: Tween = create_tween()
	tw.set_trans(Tween.TRANS_SINE)
	tw.set_ease(Tween.EASE_IN_OUT)
	# Beat 1: slowly squint open partially, then close slightly
	tw.tween_property(_top_eyelid, "offset_bottom", half_h * 0.58, 0.45)
	tw.parallel().tween_property(_bottom_eyelid, "offset_top", -half_h * 0.58, 0.45)
	if fps_player != null and fps_player.head != null:
		tw.parallel().tween_property(fps_player.head, "rotation:z", deg_to_rad(4.5), 0.45)

	tw.tween_property(_top_eyelid, "offset_bottom", half_h * 0.85, 0.25)
	tw.parallel().tween_property(_bottom_eyelid, "offset_top", -half_h * 0.85, 0.25)
	if fps_player != null and fps_player.head != null:
		tw.parallel().tween_property(fps_player.head, "rotation:z", deg_to_rad(-3.0), 0.25)

	# Beat 2: open fully
	tw.tween_property(_top_eyelid, "offset_bottom", 0.0, 0.75)
	tw.parallel().tween_property(_bottom_eyelid, "offset_top", 0.0, 0.75)
	if fps_player != null and fps_player.head != null:
		tw.parallel().tween_property(fps_player.head, "rotation:z", 0.0, 0.75)

	tw.finished.connect(func():
		_top_eyelid.visible = false
		_bottom_eyelid.visible = false
		if fps_player != null:
			fps_player.movement_locked = false
			fps_player.set_mouse_captured(true)
		_show_toast("Ngươi đã tỉnh lại tại Quán Bar — Checkpoint giữ ở Boss #%d (+%d Vàng an ủi)" % [boss_id, consolation_gold], 5.5)
	)

func _show_toast(msg: String, duration: float = 4.0) -> void:
	if _toast_panel == null or _toast_label == null:
		return
	_toast_label.text = msg
	_toast_panel.visible = true
	_toast_panel.modulate.a = 1.0
	if is_inside_tree():
		var timer: SceneTreeTimer = get_tree().create_timer(duration)
		timer.timeout.connect(func():
			if _toast_panel != null and is_instance_valid(_toast_panel):
				_toast_panel.visible = false
		)

func _refresh_status_hud() -> void:
	if _status_label == null:
		return
	var cp: int = _get_checkpoint_boss_id()
	var bname: String = _get_boss_name(cp)
	var gold: int = _get_gold()
	var lit: int = _get_lit_seal_count()
	var cs: Variant = _get_campaign()
	var buff: String = String(cs.get("active_drink_buff")) if cs != null else ""
	var buff_str: String = (" | Buff: " + buff) if buff != "" else ""
	_status_label.text = "QUÁN RƯỢU QLIPHOTH | Checkpoint: Boss #%d %s\nVàng: %d G | Ấn Qliphoth: %d/10%s" % [cp, bname, gold, lit, buff_str]
