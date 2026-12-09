# res://src/core/boss_database.gd
# GDScript / boss_database.gd / Godot 4.7 / Core Engine
class_name BossDatabase
extends RefCounted

static var _bosses: Array[Dictionary] = []
static var _initialized: bool = false

static func get_all_bosses() -> Array[Dictionary]:
	_ensure_initialized()
	return _bosses

static func get_boss(boss_id: int) -> Dictionary:
	_ensure_initialized()
	for b in _bosses:
		if int(b.get("id", 0)) == boss_id:
			return b
	return {}

static func build_boss_deck(boss_id: int) -> Array[CardResource]:
	var deck: Array[CardResource] = []
	var boss: Dictionary = get_boss(boss_id)
	var mega_ids: Array = boss.get("mega_cards", [])
	for mid in mega_ids:
		var mc: CardResource = CardDatabase.get_card(String(mid))
		if mc != null:
			deck.append(mc)

	var all_ids: Array = CardDatabase.get_all_card_ids()
	var active_pool: Array[CardResource] = []
	var passive_pool: Array[CardResource] = []
	for id in all_ids:
		var c: CardResource = CardDatabase.get_card(String(id))
		if c != null:
			if c.is_active():
				active_pool.append(c)
			elif c.is_passive():
				passive_pool.append(c)

	active_pool.shuffle()
	passive_pool.shuffle()

	var target_actives: int = mini(15, active_pool.size())
	for i in range(target_actives):
		if deck.size() < CardEngine.DECK_SIZE:
			deck.append(active_pool[i])

	var idx: int = 0
	while deck.size() < CardEngine.DECK_SIZE and not passive_pool.is_empty():
		deck.append(passive_pool[idx % passive_pool.size()])
		idx += 1

	deck.shuffle()
	return deck

static func _ensure_initialized() -> void:
	if _initialized:
		return
	_init_bosses()
	_initialized = true

static func _make_boss(
	id: int,
	boss_name: String,
	title: String,
	domain_name: String,
	mega_cards: Array[String],
	light_hex: String,
	dark_hex: String,
	highlight_hex: String,
	bg_hex: String,
	panel_hex: String,
	ai_depth: int
) -> Dictionary:
	var hl_col: Color = Color(highlight_hex)
	var hl_sel: Color = Color(hl_col.r, hl_col.g, hl_col.b, 0.45)
	return {
		"id": id,
		"name": boss_name,
		"title": title,
		"domain_name": domain_name,
		"mega_cards": mega_cards,
		"door_model_path": "res://assets/models/door_%02d.glb" % id,
		"board_theme": {
			"light_tile": light_hex,
			"dark_tile": dark_hex,
			"highlight": highlight_hex,
			"tile_light": Color(light_hex),
			"tile_dark": Color(dark_hex),
			"highlight_select": hl_sel,
			"coord_on_light": Color(0.08, 0.08, 0.10, 0.90),
			"coord_on_dark": Color(0.86, 0.86, 0.90, 0.80),
			"target_ring": Color(hl_col.r, hl_col.g, hl_col.b, 0.88)
		},
		"ui_theme": {
			"bg_color": Color(bg_hex),
			"panel_bg": Color(panel_hex),
			"accent": hl_col,
			"accent_dim": Color(hl_col.r, hl_col.g, hl_col.b, 0.38),
			"center_bg": Color(panel_hex).lightened(0.05)
		},
		"ai_depth": ai_depth
	}

static func _init_bosses() -> void:
	_bosses.clear()
	_bosses.append(_make_boss(1, "Naamah", "Nữ Hoàng Mê Hoặc", "Lãnh Địa Nahemoth", ["MEGA_01", "MEGA_02"], "#4A314A", "#211423", "#D946EF", "#100812", "#180D1C", 1))
	_bosses.append(_make_boss(2, "Lilith", "Mẫu Hậu Huyễn Ảnh", "Lãnh Địa Gamaliel", ["MEGA_03", "MEGA_04"], "#522C4D", "#241124", "#EC4899", "#130812", "#1D0E1D", 1))
	_bosses.append(_make_boss(3, "Adramalech", "Tể Tướng Độc Huyết", "Lãnh Địa Samael", ["MEGA_05", "MEGA_06"], "#3D4226", "#1A1E10", "#84CC16", "#0B0E07", "#14190C", 1))
	_bosses.append(_make_boss(4, "Baal", "Chúa Tể Bão Tố", "Lãnh Địa Zaraq", ["MEGA_07", "MEGA_08"], "#2C3D55", "#111A28", "#38BDF8", "#070C14", "#0D1524", 1))
	_bosses.append(_make_boss(5, "Belphegor", "Ác Quỷ Thời Gian", "Lãnh Địa Thagirion", ["MEGA_09", "MEGA_10"], "#4B3E2B", "#1F1910", "#F59E0B", "#120E08", "#1C160D", 1))
	_bosses.append(_make_boss(6, "Asmodeus", "Vua Hỏa Ngục", "Lãnh Địa Golachab", ["MEGA_11", "MEGA_12"], "#542720", "#220D0A", "#EF4444", "#150706", "#200C0A", 2))
	_bosses.append(_make_boss(7, "Astaroth", "Công Tước Tiến Hóa", "Lãnh Địa Gha", ["MEGA_13", "MEGA_14"], "#2A443B", "#101E19", "#10B981", "#07110D", "#0D1B16", 2))
	_bosses.append(_make_boss(8, "Lucifuge Rofocale", "Hoàng Đế Sương Mù", "Lãnh Địa Satariel", ["MEGA_15", "MEGA_16"], "#343747", "#14151E", "#94A3B8", "#0A0B10", "#12141D", 2))
	_bosses.append(_make_boss(9, "Beelzebub", "Chúa Ruồi Đảo Nghịch", "Lãnh Địa Ghagiel", ["MEGA_17", "MEGA_18"], "#3B4729", "#181E0F", "#A3E635", "#0C1007", "#151C0C", 2))
	_bosses.append(_make_boss(10, "Satan & Moloch", "Song Đế Vực Thẳm", "Lãnh Địa Thaumiel", ["MEGA_19", "MEGA_20"], "#4B1B1D", "#180608", "#DC2626", "#140406", "#1F080A", 2))
