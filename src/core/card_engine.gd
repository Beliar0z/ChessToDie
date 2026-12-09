class_name CardEngine
extends RefCounted

const DECK_SIZE: int = 27
const INITIAL_DRAW_COUNT: int = 6
const MAX_HAND_SIZE: int = 10
const DRAW_MOVE_INTERVAL: int = 2

var team: PieceData.Team = PieceData.Team.WHITE
var deck: Array[CardResource] = []
var hand: Array[CardResource] = []
var discard_pile: Array[CardResource] = []

var self_move_count: int = 0
var actives_used_this_turn: int = 0
var passives_placed_this_turn: int = 0
var megas_used_this_turn: int = 0
var active_locked_turns: int = 0
var manual_draw_mode: bool = false
var pending_draws: int = 0

func _init(p_team: PieceData.Team = PieceData.Team.WHITE) -> void:
	team = p_team
	deck.clear()
	hand.clear()
	discard_pile.clear()
	self_move_count = 0
	actives_used_this_turn = 0
	passives_placed_this_turn = 0
	megas_used_this_turn = 0
	active_locked_turns = 0
	pending_draws = 0

func setup_default_deck() -> void:
	deck.clear()
	hand.clear()
	discard_pile.clear()
	self_move_count = 0
	actives_used_this_turn = 0
	passives_placed_this_turn = 0
	megas_used_this_turn = 0
	active_locked_turns = 0
	pending_draws = 0

	var all_ids: Array = CardDatabase.get_all_card_ids()
	var active_pool: Array[CardResource] = []
	var passive_pool: Array[CardResource] = []

	for id in all_ids:
		var card: CardResource = CardDatabase.get_card(id)
		if card != null:
			if card.is_active():
				active_pool.append(card)
			elif card.is_passive():
				passive_pool.append(card)

	active_pool.shuffle()
	passive_pool.shuffle()

	# Cân bằng bộ bài 27 lá: ~16 Active + ~11 Passive
	var target_actives: int = mini(16, active_pool.size())
	for i in range(target_actives):
		deck.append(active_pool[i])

	var remaining: int = DECK_SIZE - deck.size()
	for i in range(remaining):
		if not passive_pool.is_empty():
			deck.append(passive_pool[i % passive_pool.size()])
		elif not active_pool.is_empty():
			deck.append(active_pool[i % active_pool.size()])

	deck.shuffle()

func set_custom_deck(cards: Array[CardResource]) -> void:
	deck.clear()
	hand.clear()
	discard_pile.clear()
	for c in cards:
		deck.append(c)

func draw_initial_hand() -> Array[CardResource]:
	var drawn: Array[CardResource] = []
	for i in range(INITIAL_DRAW_COUNT):
		var c: CardResource = draw_card()
		if c != null:
			drawn.append(c)
	return drawn

func draw_card() -> CardResource:
	if deck.is_empty():
		return null
	if hand.size() >= MAX_HAND_SIZE:
		return null
	var card: CardResource = deck.pop_front()
	hand.append(card)
	return card

func on_move_completed() -> bool:
	self_move_count += 1
	if self_move_count % DRAW_MOVE_INTERVAL == 0:
		if manual_draw_mode:
			pending_draws += 1
			return true
		var drawn: CardResource = draw_card()
		return drawn != null
	return false

func has_pending_draw() -> bool:
	return pending_draws > 0 and not deck.is_empty()

func claim_pending_draw() -> CardResource:
	if pending_draws <= 0 or hand.size() >= MAX_HAND_SIZE:
		return null
	var drawn: CardResource = draw_card()
	if drawn != null:
		pending_draws = maxi(0, pending_draws - 1)
	return drawn

func skip_pending_draw() -> void:
	pending_draws = maxi(0, pending_draws - 1)

func moves_until_next_draw() -> int:
	return DRAW_MOVE_INTERVAL - (self_move_count % DRAW_MOVE_INTERVAL)

func can_play_active(card: CardResource) -> bool:
	if card == null or not card.is_active():
		return false
	if active_locked_turns > 0:
		return false
	if actives_used_this_turn >= 1:
		return false
	return hand.has(card)

func play_active(card: CardResource) -> bool:
	if not can_play_active(card):
		return false
	hand.erase(card)
	discard_pile.append(card)
	actives_used_this_turn += 1
	return true

func can_place_passive(card: CardResource) -> bool:
	if card == null or not card.is_passive():
		return false
	if passives_placed_this_turn >= 1:
		return false
	return hand.has(card)

func take_passive_from_hand(card: CardResource) -> CardResource:
	if not can_place_passive(card):
		return null
	hand.erase(card)
	passives_placed_this_turn += 1
	return card

func can_play_mega(card: CardResource) -> bool:
	if card == null or not card.is_mega():
		return false
	if megas_used_this_turn >= 1:
		return false
	return hand.has(card)

func play_mega(card: CardResource) -> bool:
	if not can_play_mega(card):
		return false
	hand.erase(card)
	discard_pile.append(card)
	megas_used_this_turn += 1
	return true

func reset_turn_limits() -> void:
	actives_used_this_turn = 0
	passives_placed_this_turn = 0
	megas_used_this_turn = 0
