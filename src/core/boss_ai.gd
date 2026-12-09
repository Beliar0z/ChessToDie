# res://src/core/boss_ai.gd
# GDScript / boss_ai.gd / Godot 4.7 / Core Engine — Strict Fog of War AI
class_name BossAI
extends RefCounted

const CENTER_CELLS: Array[Vector2i] = [
	Vector2i(3, 3), Vector2i(4, 3),
	Vector2i(3, 4), Vector2i(4, 4)
]

var ai_depth: int = 1

func _init(p_depth: int = 1) -> void:
	ai_depth = maxi(1, p_depth)

# Fog of War visibility check: BossAI NEVER inspects opponent hand, opponent passive slots,
# or enemy pieces that are stealthed / hidden inside opponent's Satariel fog.
static func is_piece_visible_to_ai(board: BoardState, pos: Vector2i, piece: PieceData, ai_team: PieceData.Team) -> bool:
	if piece == null:
		return false
	if piece.team == ai_team:
		return true
	if piece.is_stealth:
		return false
	if board.satariel_fog_cells.has(pos) and board.satariel_owner == int(piece.team):
		return false
	return true

func choose_and_execute_turn(turn_manager: TurnManager, boss_team: PieceData.Team) -> Dictionary:
	var report: Dictionary = {
		"claimed_draw": false,
		"played_mega": "",
		"placed_passive": "",
		"played_active": "",
		"move_from": Vector2i(-1, -1),
		"move_to": Vector2i(-1, -1),
		"move_executed": false
	}

	if turn_manager == null or turn_manager.is_game_over:
		return report
	if turn_manager.current_turn_team != boss_team:
		return report

	# Only access Boss's OWN engine — NEVER touch opponent's engine or opponent's passive slots!
	var boss_engine: CardEngine = turn_manager.white_engine if boss_team == PieceData.Team.WHITE else turn_manager.black_engine
	var board: BoardState = turn_manager.board

	# 1. Claim pending draw if available
	if boss_engine.has_pending_draw():
		var drawn: CardResource = boss_engine.claim_pending_draw()
		report["claimed_draw"] = (drawn != null)

	# 2. Prioritize playing a Mega card into MegaSlot
	for card in boss_engine.hand.duplicate():
		if card.is_mega() and boss_engine.can_play_mega(card):
			var mega_targets: Array = _pick_targets_for_mega(board, boss_team, card)
			if turn_manager.play_mega_card(card, mega_targets):
				report["played_mega"] = card.id
				break

	# 3. Place 1 Passive card if own passive row has space
	if turn_manager.passive_manager.can_place_passive(boss_team):
		for card in boss_engine.hand.duplicate():
			if card.is_passive() and boss_engine.can_place_passive(card):
				if turn_manager.place_passive_card(card):
					report["placed_passive"] = card.id
					break

	# 4. Play 1 suitable Active card based on visible board state only
	var chosen_active: Dictionary = _choose_active_card(board, boss_engine, boss_team)
	if not chosen_active.is_empty():
		var a_card: CardResource = chosen_active["card"] as CardResource
		var a_targets: Array = chosen_active["targets"]
		if turn_manager.play_active_card(a_card, Vector2i(-1, -1), Vector2i(-1, -1), a_targets):
			report["played_active"] = a_card.id

	# 5. Choose best legal chess move via Fog-of-War heuristic
	var best_move: Dictionary = _choose_best_move(turn_manager, boss_team)
	if not best_move.is_empty():
		var m_from: Vector2i = best_move["from"] as Vector2i
		var m_to: Vector2i = best_move["to"] as Vector2i
		if turn_manager.execute_move(m_from, m_to):
			report["move_from"] = m_from
			report["move_to"] = m_to
			report["move_executed"] = true

	return report

func _get_visible_enemies(board: BoardState, boss_team: PieceData.Team) -> Array[Dictionary]:
	var opp_team: PieceData.Team = PieceData.Team.BLACK if boss_team == PieceData.Team.WHITE else PieceData.Team.WHITE
	var visible: Array[Dictionary] = []
	for entry in board.get_all_pieces(opp_team):
		var pos: Vector2i = entry["pos"] as Vector2i
		var p: PieceData = entry["piece"] as PieceData
		if is_piece_visible_to_ai(board, pos, p, boss_team):
			visible.append(entry)
	return visible

func _pick_targets_for_mega(board: BoardState, boss_team: PieceData.Team, card: CardResource) -> Array:
	var visible_enemies: Array[Dictionary] = _get_visible_enemies(board, boss_team)
	var allies: Array[Dictionary] = board.get_all_pieces(boss_team)

	match card.id:
		"MEGA_01": # Enemy <= 3pts
			for entry in visible_enemies:
				var p: PieceData = entry["piece"] as PieceData
				if p.points <= 3 and p.type != PieceData.PieceType.KING:
					return [entry["pos"]]
		"MEGA_09": # Up to 2 high-value visible enemies
			visible_enemies.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return (a["piece"] as PieceData).points > (b["piece"] as PieceData).points)
			var res: Array = []
			for entry in visible_enemies:
				var p: PieceData = entry["piece"] as PieceData
				if p.type != PieceData.PieceType.KING and p.type != PieceData.PieceType.PAWN:
					res.append(entry["pos"])
					if res.size() >= 2:
						break
			return res
		"MEGA_11": # Bomb on highest-value visible enemy
			visible_enemies.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return (a["piece"] as PieceData).points > (b["piece"] as PieceData).points)
			if not visible_enemies.is_empty():
				return [visible_enemies[0]["pos"]]
		"MEGA_13": # Evolve an ally Knight/Rook/Pawn
			for entry in allies:
				var p: PieceData = entry["piece"] as PieceData
				if p.type != PieceData.PieceType.KING:
					return [entry["pos"]]
		"MEGA_19": # Clone strongest visible piece
			var best_pos: Vector2i = Vector2i(-1, -1)
			var best_pts: int = -1
			for entry in allies:
				var p: PieceData = entry["piece"] as PieceData
				if p.type != PieceData.PieceType.KING and p.points > best_pts:
					best_pts = p.points
					best_pos = entry["pos"] as Vector2i
			for entry in visible_enemies:
				var p: PieceData = entry["piece"] as PieceData
				if p.type != PieceData.PieceType.KING and p.points > best_pts:
					best_pts = p.points
					best_pos = entry["pos"] as Vector2i
			if best_pos != Vector2i(-1, -1):
				return [best_pos]
	return []

func _choose_active_card(board: BoardState, boss_engine: CardEngine, boss_team: PieceData.Team) -> Dictionary:
	var visible_enemies: Array[Dictionary] = _get_visible_enemies(board, boss_team)
	var in_check: bool = MoveValidator.is_in_check(board, boss_team)

	for card in boss_engine.hand:
		if not boss_engine.can_play_active(card):
			continue
		match card.id:
			"ACTIVE_04": # King shield when in check or early protection
				if in_check:
					return {"card": card, "targets": []}
			"ACTIVE_18": # River barrier
				return {"card": card, "targets": []}
			"ACTIVE_19": # Lock enemy Rook
				for e in visible_enemies:
					var p: PieceData = e["piece"] as PieceData
					if (p.type == PieceData.PieceType.ROOK or p.type == PieceData.PieceType.SUPER_ROOK) and p.can_be_targeted():
						return {"card": card, "targets": [e["pos"]]}
			"ACTIVE_20": # Lock enemy Knight
				for e in visible_enemies:
					var p: PieceData = e["piece"] as PieceData
					if (p.type == PieceData.PieceType.KNIGHT or p.type == PieceData.PieceType.SUPER_KNIGHT) and p.can_be_targeted():
						return {"card": card, "targets": [e["pos"]]}
			"ACTIVE_21": # Lock enemy Bishop
				for e in visible_enemies:
					var p: PieceData = e["piece"] as PieceData
					if (p.type == PieceData.PieceType.BISHOP or p.type == PieceData.PieceType.SUPER_BISHOP) and p.can_be_targeted():
						return {"card": card, "targets": [e["pos"]]}
			"ACTIVE_22": # Lock enemy Queen
				for e in visible_enemies:
					var p: PieceData = e["piece"] as PieceData
					if (p.type == PieceData.PieceType.QUEEN or p.type == PieceData.PieceType.SUPER_QUEEN) and p.can_be_targeted():
						return {"card": card, "targets": [e["pos"]]}
			"ACTIVE_24": # Mute passives
				return {"card": card, "targets": []}
			"ACTIVE_31": # Death Curse on visible high-value enemy
				visible_enemies.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return (a["piece"] as PieceData).points > (b["piece"] as PieceData).points)
				for e in visible_enemies:
					var p: PieceData = e["piece"] as PieceData
					if p.type != PieceData.PieceType.KING and p.can_be_targeted() and not p.is_cursed:
						return {"card": card, "targets": [e["pos"]]}
	return {}

func _choose_best_move(turn_manager: TurnManager, boss_team: PieceData.Team) -> Dictionary:
	var board: BoardState = turn_manager.board
	var is_holy_war: bool = turn_manager.death_ring_system.is_holy_war_active
	var allow_king_attacks: bool = is_holy_war or (turn_manager.interception_extra_moves > 0 and turn_manager.interception_scope == "KING")
	var all_moves: Array[Dictionary] = MoveValidator.get_all_legal_moves(board, boss_team, allow_king_attacks)

	# Respect forced King move (PASSIVE_14) or interception KING scope
	var filtered_moves: Array[Dictionary] = []
	var must_move_king: bool = (turn_manager.forced_king_move_team == int(boss_team)) or (turn_manager.interception_extra_moves > 0 and turn_manager.interception_scope == "KING")
	if must_move_king:
		for mv in all_moves:
			var p: PieceData = board.get_piece(mv["from"] as Vector2i)
			if p != null and p.type == PieceData.PieceType.KING:
				filtered_moves.append(mv)
	if filtered_moves.is_empty():
		filtered_moves = all_moves

	if filtered_moves.is_empty():
		return {}

	var opp_team: PieceData.Team = PieceData.Team.BLACK if boss_team == PieceData.Team.WHITE else PieceData.Team.WHITE
	var best_score: float = -999999.0
	var best_move: Dictionary = filtered_moves[0]

	for mv in filtered_moves:
		var from_pos: Vector2i = mv["from"] as Vector2i
		var to_pos: Vector2i = mv["to"] as Vector2i
		var mover: PieceData = board.get_piece(from_pos)
		if mover == null:
			continue

		var score: float = 0.0

		# 1. Capture value (ONLY if target is visible under Fog of War)
		var target: PieceData = board.get_piece(to_pos)
		if target != null and is_piece_visible_to_ai(board, to_pos, target, boss_team):
			score += float(target.points) * 10.0
			if target.type == PieceData.PieceType.KING:
				score += 500.0

		# 2. Center control bonus (d4, e4, d5, e5)
		if CENTER_CELLS.has(to_pos):
			score += 2.5

		# 3. Simulate move for check / safety evaluation (visible enemies only)
		var sim: BoardState = board.clone()
		sim.move_piece(from_pos, to_pos)

		# Avoid stepping onto enemy-owned Samael traps if visible or known fire diagonals
		if sim.fire_diagonals.has(to_pos):
			score -= 3.0

		# Check bonus (only if opponent King is visible)
		var opp_kpos: Vector2i = sim.find_king(opp_team)
		var opp_king: PieceData = sim.get_piece(opp_kpos)
		if opp_king != null and is_piece_visible_to_ai(sim, opp_kpos, opp_king, boss_team):
			if MoveValidator.is_in_check(sim, opp_team):
				score += 4.5

		# Hanging piece penalty: check if destination is attacked by visible enemy pieces
		if _is_square_attacked_by_visible_enemy(sim, to_pos, opp_team, boss_team):
			score -= float(mover.points) * 6.0

		# Small deterministic jitter to break ties naturally
		score += float((to_pos.x * 7 + to_pos.y * 13) % 5) * 0.05

		if score > best_score:
			best_score = score
			best_move = mv

	return best_move

func _is_square_attacked_by_visible_enemy(board: BoardState, pos: Vector2i, opp_team: PieceData.Team, ai_team: PieceData.Team) -> bool:
	for y in range(BoardState.BOARD_SIZE):
		for x in range(BoardState.BOARD_SIZE):
			var p: PieceData = board.grid[y][x] as PieceData
			if p == null or p.team != opp_team or not p.can_attack():
				continue
			var from_p: Vector2i = Vector2i(x, y)
			if not is_piece_visible_to_ai(board, from_p, p, ai_team):
				continue
			if p.type == PieceData.PieceType.PAWN:
				var forward: int = 1 if p.team == PieceData.Team.WHITE else -1
				if pos == Vector2i(x - 1, y + forward) or pos == Vector2i(x + 1, y + forward):
					return true
			elif p.type == PieceData.PieceType.KING:
				if absi(pos.x - x) <= 1 and absi(pos.y - y) <= 1:
					return true
			else:
				var attacks: Array[Vector2i] = MoveValidator.get_pseudo_legal_moves(board, from_p, false, false)
				if attacks.has(pos):
					return true
	return false
