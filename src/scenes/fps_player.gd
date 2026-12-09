# res://src/scenes/fps_player.gd
# GDScript / fps_player.gd / Godot 4.7 Forward+ / First-Person Player Controller
class_name FPSPlayer
extends CharacterBody3D

signal interacted(interact_id: String, node: Node)
signal hovered_interact_changed(interact_id: String, label_text: String, node: Node)
signal escape_pressed()

@export var move_speed: float = 4.8
@export var mouse_sensitivity: float = 0.0024
@export var gravity: float = 16.0

var movement_locked: bool = false
var mouse_captured: bool = false
var current_interact_id: String = ""
var current_interact_label: String = ""
var current_interact_node: Node = null

var head: Node3D = null
var camera_3d: Camera3D = null
var interact_ray: RayCast3D = null
var _bob_time: float = 0.0
var _base_head_y: float = 1.65

func _ready() -> void:
	_ensure_rig()
	_base_head_y = head.position.y if head != null else 1.65

func _ensure_rig() -> void:
	var col: CollisionShape3D = get_node_or_null("CollisionShape3D") as CollisionShape3D
	if col == null:
		col = CollisionShape3D.new()
		col.name = "CollisionShape3D"
		var cap: CapsuleShape3D = CapsuleShape3D.new()
		cap.radius = 0.40
		cap.height = 1.75
		col.shape = cap
		col.position = Vector3(0.0, 0.875, 0.0)
		add_child(col)

	head = get_node_or_null("Head") as Node3D
	if head == null:
		head = Node3D.new()
		head.name = "Head"
		head.position = Vector3(0.0, 1.65, 0.0)
		add_child(head)

	camera_3d = head.get_node_or_null("Camera3D") as Camera3D
	if camera_3d == null:
		camera_3d = Camera3D.new()
		camera_3d.name = "Camera3D"
		camera_3d.fov = 68.0
		camera_3d.near = 0.05
		camera_3d.far = 160.0
		head.add_child(camera_3d)
	camera_3d.current = true

	interact_ray = head.get_node_or_null("InteractRay") as RayCast3D
	if interact_ray == null:
		interact_ray = RayCast3D.new()
		interact_ray.name = "InteractRay"
		interact_ray.target_position = Vector3(0.0, 0.0, -4.2)
		interact_ray.collide_with_areas = true
		interact_ray.collide_with_bodies = true
		interact_ray.enabled = true
		head.add_child(interact_ray)

func set_mouse_captured(captured: bool) -> void:
	mouse_captured = captured
	if DisplayServer.get_name() == "headless":
		return
	if captured:
		Input.set_mouse_mode(Input.MOUSE_MODE_CAPTURED)
	else:
		Input.set_mouse_mode(Input.MOUSE_MODE_VISIBLE)

func set_look_angles(yaw_rad: float, pitch_rad: float = 0.0) -> void:
	rotation.y = yaw_rad
	if head != null:
		head.rotation.x = clampf(pitch_rad, deg_to_rad(-72.0), deg_to_rad(72.0))

func set_sensitivity(sens: float) -> void:
	mouse_sensitivity = clampf(sens, 0.0006, 0.008)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey:
		var ke: InputEventKey = event as InputEventKey
		if ke.pressed and not ke.echo:
			if ke.keycode == KEY_ESCAPE:
				escape_pressed.emit()
				return
			if not movement_locked and ke.keycode == KEY_E:
				_try_trigger_interact()
				return

	if movement_locked:
		return

	if event is InputEventMouseButton:
		var mb: InputEventMouseButton = event as InputEventMouseButton
		if mb.pressed and mb.button_index == MOUSE_BUTTON_LEFT:
			if not mouse_captured:
				set_mouse_captured(true)
			else:
				_try_trigger_interact()
			return

	if event is InputEventMouseMotion and mouse_captured:
		var mm: InputEventMouseMotion = event as InputEventMouseMotion
		rotate_y(-mm.relative.x * mouse_sensitivity)
		if head != null:
			head.rotation.x = clampf(
				head.rotation.x - mm.relative.y * mouse_sensitivity,
				deg_to_rad(-72.0),
				deg_to_rad(72.0)
			)

func _physics_process(delta: float) -> void:
	if movement_locked:
		velocity = Vector3.ZERO
		_update_interact_ray(true)
		return

	var input_vec: Vector2 = Vector2.ZERO
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
		input_vec.y -= 1.0
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
		input_vec.y += 1.0
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		input_vec.x -= 1.0
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		input_vec.x += 1.0

	if input_vec.length_squared() > 1.0:
		input_vec = input_vec.normalized()

	var move_dir: Vector3 = (transform.basis * Vector3(input_vec.x, 0.0, input_vec.y)).normalized()
	velocity.x = move_dir.x * move_speed
	velocity.z = move_dir.z * move_speed

	if not is_on_floor():
		velocity.y -= gravity * delta
	else:
		velocity.y = -0.1

	move_and_slide()

	# Subtle head bob when walking
	if head != null:
		if move_dir.length_squared() > 0.05 and is_on_floor():
			_bob_time += delta * 8.5
			head.position.y = lerpf(head.position.y, _base_head_y + sin(_bob_time) * 0.032, clampf(delta * 10.0, 0.0, 1.0))
		else:
			head.position.y = lerpf(head.position.y, _base_head_y, clampf(delta * 8.0, 0.0, 1.0))

	_update_interact_ray(false)

func _update_interact_ray(force_clear: bool) -> void:
	var found_id: String = ""
	var found_label: String = ""
	var found_node: Node = null

	if not force_clear and interact_ray != null and interact_ray.is_colliding():
		var col: Object = interact_ray.get_collider()
		if col is Node:
			var cur: Node = col as Node
			for _depth in range(3):
				if cur == null:
					break
				if cur.has_meta("interact_id"):
					found_id = String(cur.get_meta("interact_id", ""))
					found_label = String(cur.get_meta("interact_label", ""))
					found_node = cur
					break
				cur = cur.get_parent()

	if found_id != current_interact_id or found_label != current_interact_label:
		current_interact_id = found_id
		current_interact_label = found_label
		current_interact_node = found_node
		hovered_interact_changed.emit(current_interact_id, current_interact_label, current_interact_node)

func _try_trigger_interact() -> void:
	if current_interact_id != "" and current_interact_node != null:
		interacted.emit(current_interact_id, current_interact_node)
