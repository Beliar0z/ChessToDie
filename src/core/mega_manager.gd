# res://src/core/mega_manager.gd
# GDScript / mega_manager.gd / Godot 4.7 / Core Engine
class_name MegaManager
extends RefCounted

var white_mega_slot: Dictionary = {}
var black_mega_slot: Dictionary = {}

# Active persistent/cyclic mega effects:
# { "card": CardResource, "team": PieceData.Team, "activated_turn": int, "ticks_elapsed": int, "cycle": int }
var active_domains: Array[Dictionary] = []

# Temporarily exiled pieces by MEGA_10 (Thagirion):
# { "piece": PieceData, "pos": Vector2i, "team": PieceData.Team, "turns_left": int }
var thagirion_exiled: Array[Dictionary] = []

# Kill progression tracker for MEGA_14 (Gha):
# team_int -> {"pawns": int, "minors": int, "rooks": int}
var gha_progress: Dictionary = {
	0: {"pawns": 0, "minors": 0, "rooks": 0},
	1: {"pawns": 0, "minors": 0, "rooks": 0}
}

# Persistent flags per team
var adramalech_active: Dictionary = {0: false, 1: false}
var reverse_kill_active: Dictionary = {0: false, 1: false}
var ghagiel_active: Dictionary = {0: false, 1: false}

func _init() -> void:
	clear()

func clear() -> void:
	white_mega_slot.clear()
	black_mega_slot.clear()
	active_domains.clear()
	thagirion_exiled.clear()
	gha_progress = {
		0: {"pawns": 0, "minors": 0, "rooks": 0},
		1: {"pawns": 0, "minors": 0, "rooks": 0}
	}
	adramalech_active = {0: false, 1: false}
	reverse_kill_active = {0: false, 1: false}
	ghagiel_active = {0: false, 1: false}

func get_mega_slot(team: PieceData.Team) -> Dictionary:
	return white_mega_slot if team == PieceData.Team.WHITE else black_mega_slot

func set_mega_slot(team: PieceData.Team, slot_data: Dictionary) -> void:
	if team == PieceData.Team.WHITE:
		white_mega_slot = slot_data
	else:
		black_mega_slot = slot_data

func has_domain(team: PieceData.Team, card_id: String) -> bool:
	for dom in active_domains:
		var c: CardResource = dom.get("card", null) as CardResource
		if c != null and c.id == card_id and int(dom.get("team", -1)) == int(team):
			return true
	return false

func get_debuff_duration_multiplier(source_team: PieceData.Team, target_team: PieceData.Team) -> float:
	var mult: float = 1.0
	if bool(ghagiel_active.get(int(source_team), false)):
		mult *= 2.0
	if bool(ghagiel_active.get(int(target_team), false)):
		mult *= 0.5
	return mult

func apply_debuff_turns(base_turns: int, source_team: PieceData.Team, target_team: PieceData.Team) -> int:
	var mult: float = get_debuff_duration_multiplier(source_team, target_team)
	return maxi(1, int(round(float(base_turns) * mult)))

func _get_cycle_for_card(card_id: String) -> int:
	match card_id:
		"MEGA_01": return 3
		"MEGA_02": return 1
		"MEGA_03": return 4
		"MEGA_04": return 4
		"MEGA_06": return 1
		"MEGA_08": return 2
		"MEGA_09": return 3
		"MEGA_10": return 3
		"MEGA_12": return 3
		"MEGA_14": return 8
		"MEGA_16": return 4
		"MEGA_20": return 2
		_: return 0

func _is_persistent_mega(card_id: String) -> bool:
	return _get_cycle_for_card(card_id) > 0 or card_id in ["MEGA_05", "MEGA_17", "MEGA_18"]

func play_mega_card(
	team: PieceData.Team,
	card: CardResource,
	targets: Array,
	board: BoardState,
	passive_manager: PassiveManager,
	turn_number: int,
	opp_engine: CardEngine = null
) -> Dictionary:
	if card == null or not card.is_mega():
		return {"success": false, "reason": "INVALID_MEGA_CARD"}

	var slot_data: Dictionary = {
		"card": card,
		"team": team,
		"activated_turn": turn_number,
		"is_persistent": _is_persistent_mega(card.id)
	}
	set_mega_slot(team, slot_data)

	var cycle: int = _get_cycle_for_card(card.id)
	if cycle > 0 and not has_domain(team, card.id):
		active_domains.append({
			"card": card,
			"team": team,
			"activated_turn": turn_number,
			"ticks_elapsed": 0,
			"cycle": cycle
		})

	var result: Dictionary = _execute_mega_immediate(team, card, targets, board, passive_manager, opp_engine)
	result["success"] = true
	result["card"] = card
	return result

func _execute_mega_immediate(
	team: PieceData.Team,
	card: CardResource,
	targets: Array,
	board: BoardState,
	passive_manager: PassiveManager,
	opp_engine: CardEngine
) -> Dictionary:
	var opp_team: PieceData.Team = PieceData.Team.BLACK if team == PieceData.Team.WHITE else PieceData.Team.WHITE
	var target_pos: Vector2i = targets[0] if targets.size() > 0 and targets[0] is Vector2i else Vector2i(-1, -1)
	var extra_pos: Vector2i = targets[1] if targets.size() > 1 and targets[1] is Vector2i else Vector2i(-1, -1)

	match card.id:
		"MEGA_01": # Naamah — Mê Hoặc Tức Thời (<=3đ trong 1 lượt)
			return _trigger_naamah_charm(team, board, target_pos)
		"MEGA_02": # Lãnh Địa Nahemoth
			return _trigger_nahemoth_event(team, board, passive_manager, opp_engine)
		"MEGA_03": # Lilith — Ảnh Phân Thân
			return _trigger_lilith_clone(team, board, target_pos)
		"MEGA_04": # Lãnh Địa Gamaliel
			return _trigger_gamaliel_shuffle(board)
		"MEGA_05": # Adramalech — Suy Tàn Huyết Ấn
			adramalech_active[int(team)] = true
			return {"effect": "ADRAMALECH_ACTIVE"}
		"MEGA_06": # Lãnh Địa Samael
			return _trigger_samael_traps(team, board)
		"MEGA_07": # Baal — Triệu Hồi Quạ Đen (2 quân tại sân nhà)
			return _trigger_baal_crows(team, board, targets)
		"MEGA_08": # Lãnh Địa Zaraq
			return _trigger_zaraq_storm(team, board)
		"MEGA_09": # Belphegor — Lão Hóa Tức Thời (2 quân địch thành Tốt 1 lượt)
			return _trigger_belphegor_aging(team, board, targets)
		"MEGA_10": # Lãnh Địa Thagirion (2 quân về mộ tạm 1 lượt)
			return _trigger_thagirion_exile(team, board)
		"MEGA_11": # Asmodeus — Hỏa Ngục Ký Sinh (gắn bom 3 turn, nổ bán kính 2 ô)
			var p: PieceData = board.get_piece(target_pos)
			if p == null:
				# Fallback: pick first enemy non-king piece
				for entry in board.get_all_pieces(opp_team):
					var cand: PieceData = entry["piece"] as PieceData
					if cand != null and cand.type != PieceData.PieceType.KING:
						p = cand
						target_pos = entry["pos"] as Vector2i
						break
			if p != null:
				p.bomb_turns = 3
				return {"effect": "ASMODEUS_BOMB", "target": target_pos}
			return {"effect": "ASMODEUS_BOMB", "target": Vector2i(-1, -1)}
		"MEGA_12": # Lãnh Địa Golachab
			return _trigger_golachab_curse(team, board, targets)
		"MEGA_13": # Astaroth — Tiến Hóa Vô Hạn
			var p: PieceData = board.get_piece(target_pos)
			if p == null or p.team != team:
				for entry in board.get_all_pieces(team):
					var cand: PieceData = entry["piece"] as PieceData
					if cand != null and cand.type != PieceData.PieceType.KING:
						p = cand
						target_pos = entry["pos"] as Vector2i
						break
			if p != null and p.team == team:
				p.is_evolving = true
				return {"effect": "ASTAROTH_EVOLVE", "target": target_pos}
			return {"effect": "ASTAROTH_EVOLVE", "target": Vector2i(-1, -1)}
		"MEGA_14": # Lãnh Địa Gha
			return _trigger_gha_execute(team, board)
		"MEGA_15": # Lucifuge — Ẩn Thân Hoàng Đế
			var kpos: Vector2i = board.find_king(team)
			var king: PieceData = board.get_piece(kpos)
			if king != null:
				king.is_stealth = true
				king.stealth_until_checked = true
				king.stealth_turns = 999
				return {"effect": "LUCIFUGE_STEALTH", "king_pos": kpos}
			return {"effect": "LUCIFUGE_STEALTH"}
		"MEGA_16": # Lãnh Địa Satariel (vùng sương mù 6 ô liền kề)
			return _trigger_satariel_fog(team, board, targets)
		"MEGA_17": # Beelzebub — Đảo Ngược Nhận Thức
			reverse_kill_active[int(team)] = true
			if target_pos != Vector2i(-1, -1):
				var p17: PieceData = board.get_piece(target_pos)
				if p17 != null and p17.team == team:
					p17.reverse_kill_shield = true
			return {"effect": "BEELZEBUB_REVERSE_ACTIVE"}
		"MEGA_18": # Lãnh Địa Ghagiel
			ghagiel_active[int(team)] = true
			return {"effect": "GHAGIEL_ACTIVE"}
		"MEGA_19": # Satan & Moloch — Bản Thể Vĩnh Cửu
			return _trigger_satan_permanent_clone(team, board, target_pos, extra_pos)
		"MEGA_20": # Lãnh Địa Thaumiel
			return _trigger_thaumiel_event(board)

	return {}

func on_turn_start(
	team: PieceData.Team,
	_turn_number: int,
	board: BoardState,
	passive_manager: PassiveManager,
	white_engine: CardEngine = null,
	black_engine: CardEngine = null
) -> Array[Dictionary]:
	var events: Array[Dictionary] = []

	# 1. Return Thagirion exiled pieces (MEGA_10)
	if not thagirion_exiled.is_empty():
		var remaining_exiled: Array[Dictionary] = []
		for ex in thagirion_exiled:
			if int(ex["team"]) == int(team):
				var t_left: int = int(ex["turns_left"]) - 1
				if t_left <= 0:
					var piece: PieceData = ex["piece"] as PieceData
					var orig_pos: Vector2i = ex["pos"] as Vector2i
					var dest: Vector2i = orig_pos if (board.is_valid_cell(orig_pos) and board.get_piece(orig_pos) == null) else board.find_nearest_empty_cell(orig_pos)
					if dest != Vector2i(-1, -1):
						board.set_piece(dest, piece)
						events.append({"event": "THAGIRION_RETURN", "pos": dest})
				else:
					ex["turns_left"] = t_left
					remaining_exiled.append(ex)
			else:
				remaining_exiled.append(ex)
		thagirion_exiled = remaining_exiled

	# 2. Tick per-piece Mega statuses (Bomb, Aging, Poison Burn, Golachab Curse)
	var bomb_explosions: Array[Vector2i] = []
	for y in range(BoardState.BOARD_SIZE):
		for x in range(BoardState.BOARD_SIZE):
			var pos: Vector2i = Vector2i(x, y)
			var p: PieceData = board.grid[y][x] as PieceData
			if p == null:
				continue

			# Asmodeus Bomb (MEGA_11) ticks every turn start
			if p.bomb_turns > 0:
				p.bomb_turns -= 1
				if p.bomb_turns <= 0:
					bomb_explosions.append(pos)

			# Belphegor Aging (MEGA_09) restores on target team's turn start
			if p.aged_turns > 0 and p.team == team:
				p.aged_turns -= 1
				if p.aged_turns <= 0 and p.aged_original_type >= 0:
					p.type = p.aged_original_type as PieceData.PieceType
					p.points = PieceData.get_default_points(p.type)
					p.current_points = float(p.points)
					p.aged_original_type = -1

			# Adramalech Poison Burn (MEGA_05): -1pt/turn
			if p.poison_burn_turns > 0 and p.team == team:
				p.poison_burn_turns -= 1
				if not p.is_immortal and p.type != PieceData.PieceType.SCARECROW and p.type != PieceData.PieceType.HEAL_POINT:
					p.current_points -= 1.0
					p.points = maxi(0, int(ceil(p.current_points)))
					p.affected_by_point_penalty = true
					if p.current_points <= 0.001:
						board.remove_piece(pos)
						_send_to_grave(board, p)
						events.append({"event": "POISON_KILL", "pos": pos, "piece": p})
						continue

			# Golachab Curse expiry (MEGA_12)
			if p.golachab_curse_turns > 0 and p.team == team:
				p.golachab_curse_turns -= 1
				if p.golachab_curse_turns <= 0:
					p.golachab_move_count = 0
					p.golachab_distance_sum = 0

	# Process Asmodeus Bomb explosions (radius 2 Chebyshev, destroys all except immortal)
	for bpos in bomb_explosions:
		var exp_res: Dictionary = _detonate_asmodeus_bomb(bpos, board)
		events.append(exp_res)

	# 3. Tick active cyclic Mega domains owned by current team
	for dom in active_domains:
		if int(dom["team"]) != int(team):
			continue
		dom["ticks_elapsed"] = int(dom.get("ticks_elapsed", 0)) + 1
		var cycle: int = int(dom.get("cycle", 1))
		if cycle > 0 and int(dom["ticks_elapsed"]) % cycle == 0:
			var card: CardResource = dom["card"] as CardResource
			var opp_eng: CardEngine = black_engine if team == PieceData.Team.WHITE else white_engine
			var ev: Dictionary = _execute_mega_immediate(team, card, [], board, passive_manager, opp_eng)
			ev["card_id"] = card.id
			events.append(ev)

	return events

func on_piece_moved(
	piece: PieceData,
	from_pos: Vector2i,
	to_pos: Vector2i,
	captured: PieceData,
	board: BoardState,
	passive_manager: PassiveManager
) -> Dictionary:
	var res: Dictionary = {
		"reversed_kill": false,
		"attacker_killed": false,
		"king_slain_team": -1,
		"golachab_exploded": false,
		"samael_triggered": ""
	}

	if piece == null:
		return res

	# 1. Beelzebub Reverse Kill (MEGA_17)
	if captured != null and (captured.reverse_kill_shield or bool(reverse_kill_active.get(int(captured.team), false))):
		# Remove attacker from board and send to attacker's grave
		board.remove_piece(to_pos)
		_send_to_grave(board, piece)
		# Restore captured piece from its grave back to to_pos
		if captured.team == PieceData.Team.WHITE:
			board.grave_white.erase(captured)
			board.black_points_captured = maxi(0, board.black_points_captured - captured.points)
		else:
			board.grave_black.erase(captured)
			board.white_points_captured = maxi(0, board.white_points_captured - captured.points)
		captured.reverse_kill_shield = false
		board.set_piece(to_pos, captured)
		res["reversed_kill"] = true
		res["attacker_killed"] = true
		if piece.type == PieceData.PieceType.KING and not piece.is_clone:
			res["king_slain_team"] = int(piece.team)
		return res

	# 2. Astaroth Evolution (MEGA_13): steal points on capture, evolve to King at >= 25 pts
	if piece.is_evolving and captured != null:
		piece.current_points += float(captured.points)
		piece.points = int(ceil(piece.current_points))
		if piece.points >= 25 and piece.type != PieceData.PieceType.KING:
			piece.type = PieceData.PieceType.KING

	# 3. Adramalech Suy Tàn Huyết Ấn (MEGA_05): whenever a piece is captured, 3 random enemies take -1pt/turn for 2 turns
	if captured != null:
		for t_int in [0, 1]:
			if bool(adramalech_active.get(t_int, false)):
				var owner_team: PieceData.Team = PieceData.Team.WHITE if t_int == 0 else PieceData.Team.BLACK
				var victim_team: PieceData.Team = PieceData.Team.BLACK if t_int == 0 else PieceData.Team.WHITE
				var enemies: Array[Dictionary] = board.get_all_pieces(victim_team)
				enemies.shuffle()
				var burn_dur: int = apply_debuff_turns(2, owner_team, victim_team)
				var applied: int = 0
				for entry in enemies:
					if applied >= 3:
						break
					var ep: PieceData = entry["piece"] as PieceData
					if ep != null and ep.can_be_targeted():
						ep.poison_burn_turns = maxi(ep.poison_burn_turns, burn_dur)
						applied += 1

	# 4. Gha Kill Progress Tracking (MEGA_14)
	if captured != null:
		var prog: Dictionary = gha_progress.get(int(piece.team), {"pawns": 0, "minors": 0, "rooks": 0})
		match captured.type:
			PieceData.PieceType.PAWN, PieceData.PieceType.SUPER_PAWN:
				prog["pawns"] = int(prog["pawns"]) + 1
			PieceData.PieceType.KNIGHT, PieceData.PieceType.BISHOP, PieceData.PieceType.SUPER_KNIGHT, PieceData.PieceType.SUPER_BISHOP, PieceData.PieceType.BLACK_CROW:
				prog["minors"] = int(prog["minors"]) + 1
			PieceData.PieceType.ROOK, PieceData.PieceType.SUPER_ROOK:
				prog["rooks"] = int(prog["rooks"]) + 1
		gha_progress[int(piece.team)] = prog

	# 5. Golachab Curse check (MEGA_12): moves * total_dist > 8 -> explode & die
	if piece.golachab_curse_turns > 0 and board.get_piece(to_pos) == piece:
		piece.golachab_move_count += 1
		var dx: int = absi(to_pos.x - from_pos.x)
		var dy: int = absi(to_pos.y - from_pos.y)
		var is_knight_jump: bool = (dx * dy == 2) or piece.type == PieceData.PieceType.KNIGHT or piece.type == PieceData.PieceType.SUPER_KNIGHT
		var move_dist: int = 2 if is_knight_jump else maxi(dx, dy)
		piece.golachab_distance_sum += move_dist
		if piece.golachab_move_count * piece.golachab_distance_sum > 8:
			if not piece.is_immortal:
				board.remove_piece(to_pos)
				_send_to_grave(board, piece)
				res["golachab_exploded"] = true
				if piece.type == PieceData.PieceType.KING and not piece.is_clone:
					res["king_slain_team"] = int(piece.team)
				return res

	# 6. Samael Traps (MEGA_06): only affects enemy pieces stepping onto trap
	if board.samael_traps.has(to_pos) and board.get_piece(to_pos) == piece:
		var trap: Dictionary = board.samael_traps[to_pos]
		var trap_owner: int = int(trap.get("owner", -1))
		if int(piece.team) != trap_owner:
			var trap_type: String = String(trap.get("type", ""))
			board.samael_traps.erase(to_pos)
			res["samael_triggered"] = trap_type
			match trap_type:
				"EXPLODE":
					if piece.type != PieceData.PieceType.KING and not piece.is_immortal:
						board.remove_piece(to_pos)
						_send_to_grave(board, piece)
				"POISON":
					if not piece.is_immortal:
						piece.current_points -= 2.0
						piece.points = maxi(0, int(ceil(piece.current_points)))
						piece.affected_by_point_penalty = true
						if piece.current_points <= 0.001 and piece.type != PieceData.PieceType.KING:
							board.remove_piece(to_pos)
							_send_to_grave(board, piece)
						passive_manager.evaluate_triggers("point_penalty_applied", {
							"target_team": int(piece.team),
							"board": board
						})
				"POLYMORPH":
					if piece.type != PieceData.PieceType.KING and not piece.is_immortal:
						piece.type = PieceData.PieceType.PAWN
						piece.points = 1
						piece.current_points = 1.0

	return res

func on_king_checked(checked_team: PieceData.Team, board: BoardState) -> void:
	var kpos: Vector2i = board.find_king(checked_team)
	var king: PieceData = board.get_piece(kpos)
	if king != null and king.stealth_until_checked:
		king.is_stealth = false
		king.stealth_until_checked = false
		king.stealth_turns = 0

func _detonate_asmodeus_bomb(center: Vector2i, board: BoardState) -> Dictionary:
	var killed: Array[PieceData] = []
	var king_slain_team: int = -1
	for y in range(BoardState.BOARD_SIZE):
		for x in range(BoardState.BOARD_SIZE):
			var pos: Vector2i = Vector2i(x, y)
			var dist: int = maxi(absi(pos.x - center.x), absi(pos.y - center.y))
			if dist <= 2:
				var p: PieceData = board.get_piece(pos)
				if p != null and not p.is_immortal:
					board.remove_piece(pos)
					_send_to_grave(board, p)
					killed.append(p)
					if p.type == PieceData.PieceType.KING and not p.is_clone:
						king_slain_team = int(p.team)
	return {"event": "ASMODEUS_EXPLOSION", "center": center, "killed_count": killed.size(), "king_slain_team": king_slain_team}

func _trigger_naamah_charm(team: PieceData.Team, board: BoardState, target_pos: Vector2i) -> Dictionary:
	var opp_team: PieceData.Team = PieceData.Team.BLACK if team == PieceData.Team.WHITE else PieceData.Team.WHITE
	var p: PieceData = board.get_piece(target_pos)
	if p == null or p.team != opp_team or p.points > 3 or p.type == PieceData.PieceType.KING:
		p = null
		for entry in board.get_all_pieces(opp_team):
			var cand: PieceData = entry["piece"] as PieceData
			if cand != null and cand.points <= 3 and cand.type != PieceData.PieceType.KING and cand.can_be_targeted():
				p = cand
				target_pos = entry["pos"] as Vector2i
				break
	if p != null:
		p.mind_control_original_team = int(p.team)
		p.team = team
		p.mind_controlled_turns = apply_debuff_turns(1, team, opp_team)
		return {"effect": "NAAMAH_CHARM", "target": target_pos}
	return {"effect": "NAAMAH_CHARM", "target": Vector2i(-1, -1)}

func _trigger_nahemoth_event(team: PieceData.Team, board: BoardState, passive_manager: PassiveManager, opp_engine: CardEngine) -> Dictionary:
	var opp_team: PieceData.Team = PieceData.Team.BLACK if team == PieceData.Team.WHITE else PieceData.Team.WHITE
	var roll: int = randi() % 4
	var dur: int = apply_debuff_turns(1, team, opp_team)
	match roll:
		0: # Lock 2 enemy pieces
			var enemies: Array[Dictionary] = board.get_all_pieces(opp_team)
			enemies.shuffle()
			var count: int = 0
			for entry in enemies:
				if count >= 2:
					break
				var ep: PieceData = entry["piece"] as PieceData
				if ep != null and ep.type != PieceData.PieceType.KING and ep.can_be_targeted():
					ep.is_locked = true
					ep.locked_turns = maxi(ep.locked_turns, dur)
					count += 1
			return {"effect": "NAHEMOTH_LOCK_2", "count": count}
		1: # Lock opponent Active slot
			if opp_engine != null:
				opp_engine.active_locked_turns = maxi(opp_engine.active_locked_turns, dur)
			return {"effect": "NAHEMOTH_LOCK_ACTIVE"}
		2: # Mute all opponent Passives
			if opp_team == PieceData.Team.WHITE:
				passive_manager.white_passives_muted_turns = maxi(passive_manager.white_passives_muted_turns, dur)
			else:
				passive_manager.black_passives_muted_turns = maxi(passive_manager.black_passives_muted_turns, dur)
			return {"effect": "NAHEMOTH_MUTE_PASSIVE"}
		_: # 10 random forbidden cells
			var empties: Array[Vector2i] = _get_empty_cells(board)
			empties.shuffle()
			var placed: int = 0
			for i in range(mini(10, empties.size())):
				board.forbidden_cells[empties[i]] = dur
				placed += 1
			return {"effect": "NAHEMOTH_FORBIDDEN_10", "count": placed}

func _trigger_lilith_clone(team: PieceData.Team, board: BoardState, target_pos: Vector2i) -> Dictionary:
	var pool: Array[PieceData.PieceType] = [PieceData.PieceType.KNIGHT, PieceData.PieceType.BISHOP, PieceData.PieceType.ROOK]
	var chosen_type: PieceData.PieceType = pool[randi() % pool.size()]
	var spawn_pos: Vector2i = target_pos
	if not board.is_valid_cell(spawn_pos) or board.get_piece(spawn_pos) != null:
		spawn_pos = _find_home_empty_cell(board, team)
	if spawn_pos != Vector2i(-1, -1):
		var clone_p: PieceData = PieceData.new(chosen_type, team)
		clone_p.temporary_clone_turns = 2
		board.set_piece(spawn_pos, clone_p)
		return {"effect": "LILITH_CLONE", "pos": spawn_pos, "type": chosen_type}
	return {"effect": "LILITH_CLONE", "pos": Vector2i(-1, -1)}

func _trigger_gamaliel_shuffle(board: BoardState) -> Dictionary:
	var movable_positions: Array[Vector2i] = []
	var movable_pieces: Array[PieceData] = []
	for y in range(BoardState.BOARD_SIZE):
		for x in range(BoardState.BOARD_SIZE):
			var pos: Vector2i = Vector2i(x, y)
			var p: PieceData = board.grid[y][x] as PieceData
			if p != null and not p.has_shield and not p.is_immortal and p.type != PieceData.PieceType.SCARECROW and p.type != PieceData.PieceType.HEAL_POINT:
				movable_positions.append(pos)
				movable_pieces.append(p)
				board.grid[y][x] = null
	movable_positions.shuffle()
	for i in range(movable_pieces.size()):
		board.set_piece(movable_positions[i], movable_pieces[i])
	return {"effect": "GAMALIEL_SHUFFLE", "shuffled_count": movable_pieces.size()}

func _trigger_samael_traps(team: PieceData.Team, board: BoardState) -> Dictionary:
	board.samael_traps.clear()
	var empties: Array[Vector2i] = _get_empty_cells(board)
	empties.shuffle()
	var idx: int = 0
	var trap_types: Array[String] = ["EXPLODE", "POISON", "POLYMORPH"]
	for ttype in trap_types:
		for _i in range(7):
			if idx >= empties.size():
				break
			board.samael_traps[empties[idx]] = {"type": ttype, "owner": int(team)}
			idx += 1
	return {"effect": "SAMAEL_TRAPS", "placed": idx}

func _trigger_baal_crows(team: PieceData.Team, board: BoardState, targets: Array) -> Dictionary:
	var spawned: Array[Vector2i] = []
	var requested: Array[Vector2i] = []
	for t in targets:
		if t is Vector2i and board.is_valid_cell(t) and board.get_piece(t) == null:
			requested.append(t)
	while requested.size() < 2:
		var cand: Vector2i = _find_home_empty_cell(board, team, requested)
		if cand == Vector2i(-1, -1):
			break
		requested.append(cand)
	for i in range(mini(2, requested.size())):
		var crow: PieceData = PieceData.new(PieceData.PieceType.BLACK_CROW, team)
		board.set_piece(requested[i], crow)
		spawned.append(requested[i])
	return {"effect": "BAAL_BLACK_CROW", "spawned": spawned}

func _trigger_zaraq_storm(team: PieceData.Team, board: BoardState) -> Dictionary:
	var opp_team: PieceData.Team = PieceData.Team.BLACK if team == PieceData.Team.WHITE else PieceData.Team.WHITE
	board.zaraq_lightning_cells.clear()
	var all_cells: Array[Vector2i] = []
	for y in range(BoardState.BOARD_SIZE):
		for x in range(BoardState.BOARD_SIZE):
			all_cells.append(Vector2i(x, y))
	all_cells.shuffle()
	var strike_count: int = 3 + (randi() % 7) # 3..9
	var stunned: int = 0
	for i in range(strike_count):
		var c: Vector2i = all_cells[i]
		board.zaraq_lightning_cells.append(c)
		var p: PieceData = board.get_piece(c)
		if p != null and not p.is_immortal:
			var dur: int = apply_debuff_turns(1, team, p.team) if p.team == opp_team else 1
			p.lightning_stunned_turns = maxi(p.lightning_stunned_turns, dur)
			stunned += 1
	return {"effect": "ZARAQ_STORM", "cells": strike_count, "stunned": stunned}

func _trigger_belphegor_aging(team: PieceData.Team, board: BoardState, targets: Array) -> Dictionary:
	var opp_team: PieceData.Team = PieceData.Team.BLACK if team == PieceData.Team.WHITE else PieceData.Team.WHITE
	var chosen: Array[Vector2i] = []
	for t in targets:
		if t is Vector2i and chosen.size() < 2:
			var p: PieceData = board.get_piece(t)
			if p != null and p.team == opp_team and p.type != PieceData.PieceType.KING and p.type != PieceData.PieceType.PAWN:
				chosen.append(t)
	if chosen.size() < 2:
		var enemies: Array[Dictionary] = board.get_all_pieces(opp_team)
		enemies.shuffle()
		for entry in enemies:
			if chosen.size() >= 2:
				break
			var pos: Vector2i = entry["pos"] as Vector2i
			var ep: PieceData = entry["piece"] as PieceData
			if not chosen.has(pos) and ep != null and ep.type != PieceData.PieceType.KING and ep.type != PieceData.PieceType.PAWN and ep.can_be_targeted():
				chosen.append(pos)
	var dur: int = apply_debuff_turns(1, team, opp_team)
	for pos in chosen:
		var p: PieceData = board.get_piece(pos)
		if p != null:
			if p.aged_original_type < 0:
				p.aged_original_type = int(p.type)
			p.type = PieceData.PieceType.PAWN
			p.points = 1
			p.current_points = 1.0
			p.aged_turns = maxi(p.aged_turns, dur)
	return {"effect": "BELPHEGOR_AGE", "count": chosen.size()}

func _trigger_thagirion_exile(team: PieceData.Team, board: BoardState) -> Dictionary:
	var opp_team: PieceData.Team = PieceData.Team.BLACK if team == PieceData.Team.WHITE else PieceData.Team.WHITE
	var candidates: Array[Dictionary] = []
	for y in range(BoardState.BOARD_SIZE):
		for x in range(BoardState.BOARD_SIZE):
			var p: PieceData = board.grid[y][x] as PieceData
			if p != null and p.type != PieceData.PieceType.KING and not p.is_immortal and p.type != PieceData.PieceType.SCARECROW:
				candidates.append({"pos": Vector2i(x, y), "piece": p})
	candidates.shuffle()
	var exiled_count: int = 0
	for i in range(mini(2, candidates.size())):
		var pos: Vector2i = candidates[i]["pos"] as Vector2i
		var p: PieceData = board.remove_piece(pos)
		if p != null:
			var dur: int = apply_debuff_turns(1, team, p.team) if p.team == opp_team else 1
			thagirion_exiled.append({"piece": p, "pos": pos, "team": p.team, "turns_left": dur})
			exiled_count += 1
	return {"effect": "THAGIRION_EXILE", "count": exiled_count}

func _trigger_golachab_curse(team: PieceData.Team, board: BoardState, targets: Array) -> Dictionary:
	var opp_team: PieceData.Team = PieceData.Team.BLACK if team == PieceData.Team.WHITE else PieceData.Team.WHITE
	var chosen: Array[Vector2i] = []
	for t in targets:
		if t is Vector2i and chosen.size() < 3:
			var p: PieceData = board.get_piece(t)
			if p != null and p.can_be_targeted():
				chosen.append(t)
	if chosen.is_empty():
		var enemies: Array[Dictionary] = board.get_all_pieces(opp_team)
		enemies.shuffle()
		for i in range(mini(3, enemies.size())):
			chosen.append(enemies[i]["pos"] as Vector2i)
	var dur: int = apply_debuff_turns(2, team, opp_team)
	for pos in chosen:
		var p: PieceData = board.get_piece(pos)
		if p != null:
			p.golachab_curse_turns = maxi(p.golachab_curse_turns, dur)
			p.golachab_move_count = 0
			p.golachab_distance_sum = 0
	return {"effect": "GOLACHAB_CURSE", "count": chosen.size()}

func _trigger_gha_execute(team: PieceData.Team, board: BoardState) -> Dictionary:
	var opp_team: PieceData.Team = PieceData.Team.BLACK if team == PieceData.Team.WHITE else PieceData.Team.WHITE
	var prog: Dictionary = gha_progress.get(int(team), {"pawns": 0, "minors": 0, "rooks": 0})
	var pawns_killed: int = int(prog["pawns"])
	var minors_killed: int = int(prog["minors"])
	var rooks_killed: int = int(prog["rooks"])

	# Progression tiers: <5 pawns -> kill Pawn; >=5 pawns & <2 minors -> kill Minor; >=2 minors & <1 rook -> kill Rook; else -> kill Queen
	var allowed_types: Array[PieceData.PieceType] = []
	if pawns_killed < 5:
		allowed_types = [PieceData.PieceType.PAWN, PieceData.PieceType.SUPER_PAWN]
	elif minors_killed < 2:
		allowed_types = [PieceData.PieceType.KNIGHT, PieceData.PieceType.BISHOP, PieceData.PieceType.SUPER_KNIGHT, PieceData.PieceType.SUPER_BISHOP]
	elif rooks_killed < 1:
		allowed_types = [PieceData.PieceType.ROOK, PieceData.PieceType.SUPER_ROOK]
	else:
		allowed_types = [PieceData.PieceType.QUEEN, PieceData.PieceType.SUPER_QUEEN]

	for entry in board.get_all_pieces(opp_team):
		var p: PieceData = entry["piece"] as PieceData
		var pos: Vector2i = entry["pos"] as Vector2i
		if p != null and allowed_types.has(p.type) and not p.is_immortal:
			board.remove_piece(pos)
			_send_to_grave(board, p)
			return {"effect": "GHA_EXECUTE", "killed_pos": pos, "killed_type": p.type}
	return {"effect": "GHA_EXECUTE", "killed_pos": Vector2i(-1, -1)}

func _trigger_satariel_fog(team: PieceData.Team, board: BoardState, targets: Array) -> Dictionary:
	board.satariel_fog_cells.clear()
	board.satariel_owner = int(team)
	var cells: Array[Vector2i] = []
	for t in targets:
		if t is Vector2i and board.is_valid_cell(t) and cells.size() < 6:
			cells.append(t)
	if cells.size() < 6:
		# Default 2x3 contiguous region near ally territory
		var base_y: int = 1 if team == PieceData.Team.WHITE else 5
		var base_x: int = randi() % 6
		cells.clear()
		for dy in range(2):
			for dx in range(3):
				var c: Vector2i = Vector2i(base_x + dx, base_y + dy)
				if board.is_valid_cell(c):
					cells.append(c)
	board.satariel_fog_cells = cells
	return {"effect": "SATARIEL_FOG", "cells": cells}

func _trigger_satan_permanent_clone(team: PieceData.Team, board: BoardState, source_pos: Vector2i, dest_pos: Vector2i) -> Dictionary:
	var src: PieceData = board.get_piece(source_pos)
	if src == null:
		# Pick highest-value non-king piece on board
		var best_pts: int = -1
		for y in range(BoardState.BOARD_SIZE):
			for x in range(BoardState.BOARD_SIZE):
				var p: PieceData = board.grid[y][x] as PieceData
				if p != null and p.type != PieceData.PieceType.KING and p.points > best_pts:
					best_pts = p.points
					src = p
					source_pos = Vector2i(x, y)
	if src == null:
		return {"effect": "SATAN_CLONE", "pos": Vector2i(-1, -1)}
	var spawn_pos: Vector2i = dest_pos
	if not board.is_valid_cell(spawn_pos) or board.get_piece(spawn_pos) != null:
		spawn_pos = _find_home_empty_cell(board, team)
	if spawn_pos == Vector2i(-1, -1):
		return {"effect": "SATAN_CLONE", "pos": Vector2i(-1, -1)}
	var perm: PieceData = src.clone()
	perm.team = team
	perm.permanent_clone = true
	perm.is_clone = false # Captures normally, unlike ACTIVE_29 ban-clones
	board.set_piece(spawn_pos, perm)
	return {"effect": "SATAN_CLONE", "pos": spawn_pos, "type": perm.type}

func _trigger_thaumiel_event(board: BoardState) -> Dictionary:
	var mode: int = randi() % 2
	var center: Vector2i = Vector2i(3, 3) if (randi() % 2 == 0) else Vector2i(3, 4) # d4 or d5
	if mode == 0:
		# Center explosion radius 5: deduct total_pts / (count * 2)
		var affected: Array[Dictionary] = []
		var total_pts: float = 0.0
		for y in range(BoardState.BOARD_SIZE):
			for x in range(BoardState.BOARD_SIZE):
				var pos: Vector2i = Vector2i(x, y)
				if maxi(absi(pos.x - center.x), absi(pos.y - center.y)) <= 5:
					var p: PieceData = board.get_piece(pos)
					if p != null and not p.is_immortal:
						affected.append({"pos": pos, "piece": p})
						total_pts += p.current_points
		if affected.is_empty():
			return {"effect": "THAUMIEL_EXPLOSION", "affected": 0}
		var dmg: float = total_pts / float(affected.size() * 2)
		for item in affected:
			var p: PieceData = item["piece"] as PieceData
			var pos: Vector2i = item["pos"] as Vector2i
			p.current_points = maxf(0.0, p.current_points - dmg)
			p.points = maxi(0, int(ceil(p.current_points)))
			p.affected_by_point_penalty = true
			if p.current_points <= 0.001 and p.type != PieceData.PieceType.KING:
				board.remove_piece(pos)
				_send_to_grave(board, p)
		return {"effect": "THAUMIEL_EXPLOSION", "affected": affected.size(), "dmg": dmg}
	else:
		# 3x5 vortex centered at d4/d5 (dx in -2..2, dy in -1..1): pull inward 1 cell, center + 2 random adjacent die, others lose total/count
		var in_zone: Array[Dictionary] = []
		var total_pts: float = 0.0
		for y in range(BoardState.BOARD_SIZE):
			for x in range(BoardState.BOARD_SIZE):
				if absi(x - center.x) <= 2 and absi(y - center.y) <= 1:
					var pos: Vector2i = Vector2i(x, y)
					var p: PieceData = board.get_piece(pos)
					if p != null and not p.is_immortal:
						in_zone.append({"pos": pos, "piece": p})
						total_pts += p.current_points
		if in_zone.is_empty():
			return {"effect": "THAUMIEL_VORTEX", "affected": 0}
		var avg_dmg: float = total_pts / float(in_zone.size())
		var kill_cells: Array[Vector2i] = [center]
		var adj_cells: Array[Vector2i] = []
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				var c: Vector2i = center + Vector2i(dx, dy)
				if c != center and board.is_valid_cell(c):
					adj_cells.append(c)
		adj_cells.shuffle()
		for i in range(mini(2, adj_cells.size())):
			kill_cells.append(adj_cells[i])
		for item in in_zone:
			var pos: Vector2i = item["pos"] as Vector2i
			var p: PieceData = item["piece"] as PieceData
			if kill_cells.has(pos) and p.type != PieceData.PieceType.KING:
				board.remove_piece(pos)
				_send_to_grave(board, p)
			else:
				p.current_points = maxf(0.0, p.current_points - avg_dmg)
				p.points = maxi(0, int(ceil(p.current_points)))
				p.affected_by_point_penalty = true
				var step: Vector2i = Vector2i(signi(center.x - pos.x), signi(center.y - pos.y))
				var dest: Vector2i = pos + step
				if dest != pos and board.is_valid_cell(dest) and board.get_piece(dest) == null:
					board.remove_piece(pos)
					board.set_piece(dest, p)
		return {"effect": "THAUMIEL_VORTEX", "affected": in_zone.size()}

func _get_empty_cells(board: BoardState) -> Array[Vector2i]:
	var res: Array[Vector2i] = []
	for y in range(BoardState.BOARD_SIZE):
		for x in range(BoardState.BOARD_SIZE):
			var pos: Vector2i = Vector2i(x, y)
			if board.get_piece(pos) == null and not board.is_cell_forbidden(pos):
				res.append(pos)
	return res

func _find_home_empty_cell(board: BoardState, team: PieceData.Team, exclude: Array[Vector2i] = []) -> Vector2i:
	var y_range: Array[int] = [0, 1, 2, 3]
	if team != PieceData.Team.WHITE:
		y_range = [7, 6, 5, 4]
	for y in y_range:
		for x in range(BoardState.BOARD_SIZE):
			var pos: Vector2i = Vector2i(x, y)
			if not exclude.has(pos) and board.get_piece(pos) == null and not board.is_cell_forbidden(pos):
				return pos
	return Vector2i(-1, -1)

func _send_to_grave(board: BoardState, p: PieceData) -> void:
	if p.team == PieceData.Team.WHITE:
		board.grave_white.append(p)
	else:
		board.grave_black.append(p)
