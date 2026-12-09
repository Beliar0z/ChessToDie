# res://src/core/campaign_state.gd
# GDScript / campaign_state.gd / Godot 4.7 / Core Engine
class_name CampaignState
extends RefCounted

const MAX_BOSS_ID: int = 10

static var _instance: CampaignState = null

var current_boss_checkpoint: int = 1
var defeated_bosses: Array[int] = []
var gold: int = 0
var owned_divine_cards: Array[String] = []
var player_deck_ids: Array[String] = []
var active_drink_buff: String = ""
var return_mode: String = "FRESH" # "FRESH", "VICTORY_LOOP", "DEFEAT_KNOCKBACK"
var boss_room_entry_mode: String = "APPROACH" # "APPROACH", "POST_VICTORY", "POST_DEFEAT"
var last_battle_boss_id: int = 1
var last_reward_gold: int = 0
var is_practice_mode: bool = false

static func get_instance() -> CampaignState:
	if _instance == null:
		_instance = CampaignState.new()
	return _instance

static func reset_instance() -> CampaignState:
	_instance = CampaignState.new()
	return _instance

func reset() -> void:
	current_boss_checkpoint = 1
	defeated_bosses.clear()
	gold = 0
	owned_divine_cards.clear()
	player_deck_ids.clear()
	active_drink_buff = ""
	return_mode = "FRESH"
	boss_room_entry_mode = "APPROACH"
	last_battle_boss_id = 1
	last_reward_gold = 0
	is_practice_mode = false

func is_shop_unlocked() -> bool:
	return defeated_bosses.has(1) or current_boss_checkpoint > 1

func is_seal_lit(boss_id: int) -> bool:
	return defeated_bosses.has(boss_id)

func get_lit_seal_count() -> int:
	return defeated_bosses.size()

func has_completed_all_seals() -> bool:
	return defeated_bosses.size() >= MAX_BOSS_ID

func get_max_divine_cards_allowed() -> int:
	if current_boss_checkpoint >= 8 or defeated_bosses.has(7):
		return 3
	if current_boss_checkpoint >= 5 or defeated_bosses.has(4):
		return 2
	return 1

func record_boss_victory(boss_id: int) -> Dictionary:
	var clamped_id: int = clampi(boss_id, 1, MAX_BOSS_ID)
	var was_shop_unlocked: bool = is_shop_unlocked()

	if not defeated_bosses.has(clamped_id):
		defeated_bosses.append(clamped_id)
		defeated_bosses.sort()

	var earned: int = 100 + clamped_id * 50
	gold += earned
	current_boss_checkpoint = clampi(maxi(current_boss_checkpoint, clamped_id + 1), 1, MAX_BOSS_ID)
	active_drink_buff = ""
	last_battle_boss_id = clamped_id
	last_reward_gold = earned
	boss_room_entry_mode = "POST_VICTORY"
	return_mode = "VICTORY_LOOP"

	return {
		"gold_earned": earned,
		"new_checkpoint": current_boss_checkpoint,
		"shop_just_unlocked": (not was_shop_unlocked and is_shop_unlocked()),
		"seal_unlocked": clamped_id
	}

func record_boss_defeat(boss_id: int) -> Dictionary:
	var clamped_id: int = clampi(boss_id, 1, MAX_BOSS_ID)
	current_boss_checkpoint = clampi(maxi(current_boss_checkpoint, clamped_id), 1, MAX_BOSS_ID)

	var consolation: int = 25 + clamped_id * 5
	gold += consolation
	active_drink_buff = ""
	last_battle_boss_id = clamped_id
	last_reward_gold = consolation
	boss_room_entry_mode = "POST_DEFEAT"
	return_mode = "DEFEAT_KNOCKBACK"

	return {
		"consolation_gold": consolation,
		"checkpoint": current_boss_checkpoint
	}

func validate_custom_deck(card_ids: Array[String]) -> Dictionary:
	var max_divine: int = get_max_divine_cards_allowed()
	var divine_count: int = 0

	for cid in card_ids:
		var card: CardResource = CardDatabase.get_card(cid)
		if cid.begins_with("DIVINE_") or (card != null and card.is_divine()):
			divine_count += 1

	if card_ids.size() != CardEngine.DECK_SIZE:
		return {
			"valid": false,
			"reason": "Bộ bài phải có đúng %d lá (hiện tại: %d)." % [CardEngine.DECK_SIZE, card_ids.size()],
			"divine_count": divine_count,
			"max_divine": max_divine
		}

	if divine_count > max_divine:
		return {
			"valid": false,
			"reason": "Vượt quá giới hạn Bài Thần Thánh (%d/%d)." % [divine_count, max_divine],
			"divine_count": divine_count,
			"max_divine": max_divine
		}

	return {
		"valid": true,
		"reason": "",
		"divine_count": divine_count,
		"max_divine": max_divine
	}

func set_player_deck(card_ids: Array[String]) -> bool:
	var check: Dictionary = validate_custom_deck(card_ids)
	if not bool(check.get("valid", false)):
		return false
	player_deck_ids = card_ids.duplicate()
	return true

func build_player_deck_resources() -> Array[CardResource]:
	var result: Array[CardResource] = []

	if player_deck_ids.size() == CardEngine.DECK_SIZE:
		for cid in player_deck_ids:
			var card: CardResource = CardDatabase.get_card(cid)
			if card != null:
				result.append(card)

		if result.size() < CardEngine.DECK_SIZE:
			var fallback_pool: Array[CardResource] = []
			for id in CardDatabase.get_all_card_ids():
				var c: CardResource = CardDatabase.get_card(String(id))
				if c != null and (c.is_active() or c.is_passive()):
					fallback_pool.append(c)
			var idx: int = 0
			while result.size() < CardEngine.DECK_SIZE and not fallback_pool.is_empty():
				result.append(fallback_pool[idx % fallback_pool.size()])
				idx += 1
		return result

	var engine: CardEngine = CardEngine.new(PieceData.Team.WHITE)
	engine.setup_default_deck()
	player_deck_ids.clear()
	for card in engine.deck:
		result.append(card)
		player_deck_ids.append(card.id)
	return result

func buy_drink_buff(drink_id: String, cost: int) -> bool:
	if not is_shop_unlocked():
		return false
	if drink_id.is_empty() or cost < 0:
		return false
	if gold < cost:
		return false
	if active_drink_buff != "":
		return false

	gold -= cost
	active_drink_buff = drink_id
	return true

func get_shop_drinks_catalog() -> Array[Dictionary]:
	return [
		{
			"id": "DRINK_BLOOD_WINE",
			"name": "Rượu Huyết Nho [TBD - Khung thử nghiệm]",
			"cost": 60,
			"description": "[TBD - Khung thử nghiệm] Đồ uống bổ trợ cho duy nhất trận Boss tiếp theo.",
			"tbd": true
		},
		{
			"id": "DRINK_ASH_BREW",
			"name": "Bia Tro Tàn [TBD - Khung thử nghiệm]",
			"cost": 90,
			"description": "[TBD - Khung thử nghiệm] Đồ uống bổ trợ phòng thủ cho duy nhất trận Boss tiếp theo.",
			"tbd": true
		},
		{
			"id": "DRINK_ABYSS_TONIC",
			"name": "Dược Tửu Vực Sâu [TBD - Khung thử nghiệm]",
			"cost": 120,
			"description": "[TBD - Khung thử nghiệm] Đồ uống bổ trợ chiến thuật cho duy nhất trận Boss tiếp theo.",
			"tbd": true
		}
	]

func get_divine_cards_slots() -> Array[Dictionary]:
	var slots: Array[Dictionary] = []
	for i in range(1, MAX_BOSS_ID + 1):
		var card_id: String = "DIVINE_%02d" % i
		slots.append({
			"id": card_id,
			"index": i,
			"title": "Lá Bài Thần Thánh #%02d [TBD]" % i,
			"cost": 150 + i * 25,
			"owned": owned_divine_cards.has(card_id),
			"tbd": true,
			"description": "[TBD] Chờ Game Designer chốt hiệu ứng ở Giai đoạn 3B."
		})
	return slots
