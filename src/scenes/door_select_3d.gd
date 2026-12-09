# res://src/scenes/door_select_3d.gd
# GDScript / door_select_3d.gd / Godot 4.7 Forward+ / 10 Qliphoth Boss Doors 3D Selector
class_name DoorSelect3D
extends Node3D

const GAME_SCENE_PATH: String = "res://assets/ui/game_scene.tscn"
const ARC_RADIUS: float = 16.0
const ARC_SPREAD_DEG: float = 135.0
const CAMERA_LERP_SPEED: float = 5.5

var current_boss_id: int = 1
var boss_entries: Array[Dictionary] = []
var door_nodes: Array[Node3D] = []
var door_positions: Array[Vector3] = []

@onready var camera_3d: Camera3D = $Camera3D
@onready var focus_light: OmniLight3D = $FocusLight
@onready var doors_container: Node3D = $DoorsContainer

@onready var boss_title_label: Label = $HUD/InfoPanel/VBox/BossTitleLabel
@onready var domain_label: Label = $HUD/InfoPanel/VBox/DomainLabel
@onready var mega1_label: Label = $HUD/InfoPanel/VBox/Mega1Label
@onready var mega2_label: Label = $HUD/InfoPanel/VBox/Mega2Label
@onready var counter_label: Label = $HUD/TopBar/CounterLabel
@onready var prev_button: Button = $HUD/PrevButton
@onready var next_button: Button = $HUD/NextButton
@onready var enter_button: Button = $HUD/InfoPanel/VBox/ActionRow/EnterDoorButton
@onready var free_test_button: Button = $HUD/TopBar/FreeTestButton

var _target_cam_pos: Vector3 = Vector3(0.0, 2.8, 4.5)
var _target_look_pos: Vector3 = Vector3(0.0, 2.4, -16.0)
var _current_look_pos: Vector3 = Vector3(0.0, 2.4, -16.0)
var _pulse_time: float = 0.0

func _ready() -> void:
	boss_entries = _build_boss_entries()
	var saved_id: int = int(Engine.get_meta("selected_boss_id", 1))
	current_boss_id = clampi(saved_id if saved_id >= 1 else 1, 1, 10)

	_spawn_ten_doors()
	_connect_ui()
	_select_boss(current_boss_id, true)

func _connect_ui() -> void:
	if prev_button != null and not prev_button.pressed.is_connected(_on_prev_pressed):
		prev_button.pressed.connect(_on_prev_pressed)
	if next_button != null and not next_button.pressed.is_connected(_on_next_pressed):
		next_button.pressed.connect(_on_next_pressed)
	if enter_button != null and not enter_button.pressed.is_connected(_on_enter_door_pressed):
		enter_button.pressed.connect(_on_enter_door_pressed)
	if free_test_button != null and not free_test_button.pressed.is_connected(_on_free_test_pressed):
		free_test_button.pressed.connect(_on_free_test_pressed)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		var ke: InputEventKey = event as InputEventKey
		if ke.keycode == KEY_LEFT or ke.keycode == KEY_A:
			_on_prev_pressed()
		elif ke.keycode == KEY_RIGHT or ke.keycode == KEY_D:
			_on_next_pressed()
		elif ke.keycode == KEY_ENTER or ke.keycode == KEY_KP_ENTER or ke.keycode == KEY_SPACE:
			_on_enter_door_pressed()
		elif ke.keycode == KEY_ESCAPE:
			_on_free_test_pressed()

func _process(delta: float) -> void:
	_pulse_time += delta
	if camera_3d != null:
		var w: float = clampf(delta * CAMERA_LERP_SPEED, 0.0, 1.0)
		camera_3d.position = camera_3d.position.lerp(_target_cam_pos, w)
		_current_look_pos = _current_look_pos.lerp(_target_look_pos, w)
		camera_3d.look_at(_current_look_pos, Vector3.UP)

	if focus_light != null and current_boss_id >= 1 and current_boss_id <= door_positions.size():
		var door_pos: Vector3 = door_positions[current_boss_id - 1]
		var inward: Vector3 = (-door_pos).normalized()
		var light_target: Vector3 = door_pos + inward * 2.8 + Vector3(0.0, 3.0, 0.0)
		focus_light.position = focus_light.position.lerp(light_target, clampf(delta * 6.0, 0.0, 1.0))
		focus_light.light_energy = 4.2 + sin(_pulse_time * 2.6) * 0.65

	# Subtle hover/float pulse on selected door
	for i in range(door_nodes.size()):
		var dn: Node3D = door_nodes[i]
		if dn == null:
			continue
		var is_sel: bool = (i + 1 == current_boss_id)
		var target_scale: Vector3 = Vector3(1.08, 1.08, 1.08) if is_sel else Vector3.ONE
		dn.scale = dn.scale.lerp(target_scale, clampf(delta * 6.0, 0.0, 1.0))

func _spawn_ten_doors() -> void:
	if doors_container == null:
		return
	for child in doors_container.get_children():
		child.queue_free()
	door_nodes.clear()
	door_positions.clear()

	var count: int = boss_entries.size()
	for i in range(count):
		var entry: Dictionary = boss_entries[i]
		var t: float = float(i) / maxf(float(count - 1), 1.0) - 0.5
		var angle_rad: float = deg_to_rad(t * ARC_SPREAD_DEG)
		var pos: Vector3 = Vector3(sin(angle_rad) * ARC_RADIUS, 0.0, -cos(angle_rad) * ARC_RADIUS)

		var anchor: Node3D = Node3D.new()
		anchor.name = "QliphothDoor_%02d" % [i + 1]
		anchor.position = pos
		doors_container.add_child(anchor)
		# Face inward toward camera origin
		anchor.look_at(Vector3(0.0, 0.0, 0.0), Vector3.UP)

		var model_path: String = String(entry.get("door_model_path", "res://assets/models/door_%02d.glb" % [i + 1]))
		var loaded_model: Node = null
		if model_path != "" and ResourceLoader.exists(model_path):
			var packed: PackedScene = load(model_path) as PackedScene
			if packed != null:
				loaded_model = packed.instantiate()

		if loaded_model != null:
			anchor.add_child(loaded_model)
		else:
			var accent: Color = entry.get("accent_color", Color("#D93848")) as Color
			var fallback_door: Node3D = _build_fallback_door(accent, i + 1)
			anchor.add_child(fallback_door)

		door_nodes.append(anchor)
		door_positions.append(pos)

func _build_fallback_door(accent: Color, boss_num: int) -> Node3D:
	var root: Node3D = Node3D.new()
	root.name = "FallbackDoor_%02d" % boss_num

	var stone_mat: StandardMaterial3D = StandardMaterial3D.new()
	stone_mat.albedo_color = Color(0.09, 0.08, 0.11, 1.0)
	stone_mat.roughness = 0.72
	stone_mat.metallic = 0.25

	var trim_mat: StandardMaterial3D = StandardMaterial3D.new()
	trim_mat.albedo_color = accent.lerp(Color(0.95, 0.78, 0.35), 0.35)
	trim_mat.metallic = 0.65
	trim_mat.roughness = 0.32
	trim_mat.emission_enabled = true
	trim_mat.emission = accent
	trim_mat.emission_energy_multiplier = 0.85

	var portal_mat: StandardMaterial3D = StandardMaterial3D.new()
	portal_mat.albedo_color = accent.darkened(0.45)
	portal_mat.emission_enabled = true
	portal_mat.emission = accent
	portal_mat.emission_energy_multiplier = 2.1
	portal_mat.roughness = 0.18

	# Base pedestal
	var base_mesh: MeshInstance3D = MeshInstance3D.new()
	var base_box: BoxMesh = BoxMesh.new()
	base_box.size = Vector3(3.4, 0.35, 1.1)
	base_mesh.mesh = base_box
	base_mesh.material_override = stone_mat
	base_mesh.position = Vector3(0.0, 0.175, 0.0)
	root.add_child(base_mesh)

	# Left & right Gothic pillars
	for side in [-1.0, 1.0]:
		var pillar: MeshInstance3D = MeshInstance3D.new()
		var p_box: BoxMesh = BoxMesh.new()
		p_box.size = Vector3(0.48, 4.4, 0.72)
		pillar.mesh = p_box
		pillar.material_override = stone_mat
		pillar.position = Vector3(side * 1.28, 2.35, 0.0)
		root.add_child(pillar)

		var trim: MeshInstance3D = MeshInstance3D.new()
		var t_box: BoxMesh = BoxMesh.new()
		t_box.size = Vector3(0.12, 4.1, 0.78)
		trim.mesh = t_box
		trim.material_override = trim_mat
		trim.position = Vector3(side * 1.02, 2.35, 0.02)
		root.add_child(trim)

	# Upper lintel & crown arch
	var lintel: MeshInstance3D = MeshInstance3D.new()
	var l_box: BoxMesh = BoxMesh.new()
	l_box.size = Vector3(3.25, 0.58, 0.85)
	lintel.mesh = l_box
	lintel.material_override = stone_mat
	lintel.position = Vector3(0.0, 4.65, 0.0)
	root.add_child(lintel)

	var crest: MeshInstance3D = MeshInstance3D.new()
	var c_prism: PrismMesh = PrismMesh.new()
	c_prism.size = Vector3(1.5, 0.95, 0.55)
	crest.mesh = c_prism
	crest.material_override = trim_mat
	crest.position = Vector3(0.0, 5.38, 0.0)
	root.add_child(crest)

	# Glowing Abyssal Portal Core
	var portal: MeshInstance3D = MeshInstance3D.new()
	var p_core: BoxMesh = BoxMesh.new()
	p_core.size = Vector3(1.96, 4.05, 0.22)
	portal.mesh = p_core
	portal.material_override = portal_mat
	portal.position = Vector3(0.0, 2.35, -0.05)
	root.add_child(portal)

	return root

func _select_boss(boss_id: int, instant: bool = false) -> void:
	current_boss_id = clampi(boss_id, 1, boss_entries.size())
	var idx: int = current_boss_id - 1
	var entry: Dictionary = boss_entries[idx]

	if idx < door_positions.size():
		var door_pos: Vector3 = door_positions[idx]
		var inward: Vector3 = (-door_pos).normalized()
		_target_cam_pos = door_pos + inward * 6.4 + Vector3(0.0, 2.55, 0.0)
		_target_look_pos = door_pos + Vector3(0.0, 2.35, 0.0)
		if instant and camera_3d != null:
			camera_3d.position = _target_cam_pos
			_current_look_pos = _target_look_pos
			camera_3d.look_at(_current_look_pos, Vector3.UP)

	if focus_light != null:
		focus_light.light_color = entry.get("accent_color", Color("#F59E0B")) as Color

	if counter_label != null:
		counter_label.text = "CÁNH CỬA %d / %d" % [current_boss_id, boss_entries.size()]
	if boss_title_label != null:
		boss_title_label.text = "#%d %s" % [current_boss_id, String(entry.get("name", "")).to_upper()]
	if domain_label != null:
		domain_label.text = "LÃNH ĐỊA: %s" % String(entry.get("domain_name", "")).to_upper()
	if mega1_label != null:
		mega1_label.text = "★ MEGA 1: %s" % String(entry.get("mega_1_text", ""))
	if mega2_label != null:
		mega2_label.text = "★ MEGA 2: %s" % String(entry.get("mega_2_text", ""))

func _on_prev_pressed() -> void:
	var next_id: int = current_boss_id - 1
	if next_id < 1:
		next_id = boss_entries.size()
	_select_boss(next_id)

func _on_next_pressed() -> void:
	var next_id: int = current_boss_id + 1
	if next_id > boss_entries.size():
		next_id = 1
	_select_boss(next_id)

func _on_enter_door_pressed() -> void:
	Engine.set_meta("selected_boss_id", current_boss_id)
	if get_tree() != null and ResourceLoader.exists(GAME_SCENE_PATH):
		get_tree().change_scene_to_file(GAME_SCENE_PATH)

func _on_free_test_pressed() -> void:
	Engine.set_meta("selected_boss_id", 0)
	if get_tree() != null and ResourceLoader.exists(GAME_SCENE_PATH):
		get_tree().change_scene_to_file(GAME_SCENE_PATH)

func _build_boss_entries() -> Array[Dictionary]:
	var defaults: Array[Dictionary] = [
		{
			"id": 1, "name": "Naamah", "domain_name": "Lãnh Địa Nahemoth",
			"door_model_path": "res://assets/models/door_01.glb",
			"accent_color": Color("#E11D48"),
			"mega_1_text": "Mê Hoặc Tức Thời — Cứ 3 lượt thao túng 1 quân địch <=3đ trong 1 lượt.",
			"mega_2_text": "Lãnh Địa Nahemoth — Mỗi lượt khóa 2 quân / khóa Active / khóa Passive / 10 ô cấm."
		},
		{
			"id": 2, "name": "Lilith", "domain_name": "Lãnh Địa Gamaliel",
			"door_model_path": "res://assets/models/door_02.glb",
			"accent_color": Color("#A855F7"),
			"mega_1_text": "Ảnh Phân Thân — Cứ 4 lượt tạo 1 phân thân Mã/Tượng/Xe tồn tại 2 lượt.",
			"mega_2_text": "Lãnh Địa Gamaliel — Cứ 4 lượt xáo trộn vị trí toàn bộ quân trên bàn cờ."
		},
		{
			"id": 3, "name": "Adramalech", "domain_name": "Lãnh Địa Samael",
			"door_model_path": "res://assets/models/door_03.glb",
			"accent_color": Color("#22C55E"),
			"mega_1_text": "Suy Tàn Huyết Ấn — Khi có quân bị ăn, 3 quân địch giảm 1đ/lượt trong 2 lượt.",
			"mega_2_text": "Lãnh Địa Samael — Mỗi lượt rải 7 bẫy nổ, 7 ô độc (-2đ), 7 ô hóa Tốt."
		},
		{
			"id": 4, "name": "Baal", "domain_name": "Lãnh Địa Zaraq",
			"door_model_path": "res://assets/models/door_04.glb",
			"accent_color": Color("#38BDF8"),
			"mega_1_text": "Triệu Hồi Quạ Đen — Triệu hồi 2 Quạ Đen (chéo tối đa 3 ô + nhảy Mã).",
			"mega_2_text": "Lãnh Địa Zaraq — Cứ 2 lượt giáng bão sấm sét 3–9 ô gây choáng 1 lượt."
		},
		{
			"id": 5, "name": "Belphegor", "domain_name": "Lãnh Địa Thagirion",
			"door_model_path": "res://assets/models/door_05.glb",
			"accent_color": Color("#F59E0B"),
			"mega_1_text": "Lão Hóa Tức Thời — Cứ 3 lượt biến 2 quân đối thủ thành Tốt trong 1 lượt.",
			"mega_2_text": "Lãnh Địa Thagirion — Cứ 3 lượt đưa ngẫu nhiên 2 quân cờ về mộ tạm 1 lượt."
		},
		{
			"id": 6, "name": "Asmodeus", "domain_name": "Lãnh Địa Golachab",
			"door_model_path": "res://assets/models/door_06.glb",
			"accent_color": Color("#EF4444"),
			"mega_1_text": "Hỏa Ngục Ký Sinh — Gắn bom 3 lượt, phát nổ tiêu diệt mọi quân bán kính 2 ô.",
			"mega_2_text": "Lãnh Địa Golachab — Cứ 3 lượt nguyền 3 quân; đi quá xa (lượt*ô > 8) phát nổ."
		},
		{
			"id": 7, "name": "Astaroth", "domain_name": "Lãnh Địa Gha",
			"door_model_path": "res://assets/models/door_07.glb",
			"accent_color": Color("#8B5CF6"),
			"mega_1_text": "Tiến Hóa Vô Hạn — Cướp điểm khi ăn quân, mở khóa nước đi siêu quân, 25đ thành Vua.",
			"mega_2_text": "Lãnh Địa Gha — Cứ 8 lượt hành quyết 1 quân địch theo bậc tiến trình."
		},
		{
			"id": 8, "name": "Lucifuge Rofocale", "domain_name": "Lãnh Địa Satariel",
			"door_model_path": "res://assets/models/door_08.glb",
			"accent_color": Color("#6366F1"),
			"mega_1_text": "Ẩn Thân Hoàng Đế — Tàng hình Vua đồng minh cho đến khi bị chiếu.",
			"mega_2_text": "Lãnh Địa Satariel — Tạo vùng sương mù 6 ô bất khả xâm phạm, đổi vùng mỗi 4 lượt."
		},
		{
			"id": 9, "name": "Beelzebub", "domain_name": "Lãnh Địa Ghagiel",
			"door_model_path": "res://assets/models/door_09.glb",
			"accent_color": Color("#84CC16"),
			"mega_1_text": "Đảo Ngược Nhận Thức — Quân địch ăn quân mình sẽ bị đảo ngược chết thay.",
			"mega_2_text": "Lãnh Địa Ghagiel — Debuff gây ra x2 thời gian/số lượng, debuff nhận vào giảm 1/2."
		},
		{
			"id": 10, "name": "Satan & Moloch", "domain_name": "Lãnh Địa Thaumiel",
			"door_model_path": "res://assets/models/door_10.glb",
			"accent_color": Color("#DC2626"),
			"mega_1_text": "Bản Thể Vĩnh Cửu — Tạo 1 phân thân vĩnh viễn của bất kỳ quân nào (kể cả Siêu quân).",
			"mega_2_text": "Lãnh Địa Thaumiel — Cứ 2 lượt kích hoạt Vụ Nổ Trung Tâm hoặc Xoáy 3x5 tâm d4/d5."
		},
	]

	# Enrich dynamically from BossDatabase if Ag2 has already created it
	if ResourceLoader.exists("res://src/core/boss_database.gd"):
		var db_script: Script = load("res://src/core/boss_database.gd") as Script
		if db_script != null and db_script.has_method("get_boss"):
			for i in range(defaults.size()):
				var info: Variant = db_script.call("get_boss", i + 1)
				if typeof(info) == TYPE_DICTIONARY and not (info as Dictionary).is_empty():
					var d: Dictionary = info as Dictionary
					if d.has("name"):
						defaults[i]["name"] = String(d["name"])
					if d.has("domain_name"):
						defaults[i]["domain_name"] = String(d["domain_name"])
					if d.has("door_model_path"):
						defaults[i]["door_model_path"] = String(d["door_model_path"])
	return defaults
