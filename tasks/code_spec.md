# CODE SPEC (AG2) — MILESTONE 3A: CAMPAIGN PROGRESSION, CHECKPOINT, QUÁN BAR SHOP CORE & DIVINE CAP
**Tham chiếu chân lý:** `design/GDD_Core.md`, `design/10 con boss và 20 lá mega.md`, `tasks/STATE.md`
**Engine:** Godot 4.7.1 (`E:\Godot_v4.7.1-stable_win64.exe\Godot_v4.7.1-stable_win64_console.exe`)
**Ngôn ngữ:** GDScript chuẩn typed (`var x: int`, `func foo() -> void`).

---

## 1. HỢP ĐỒNG ĐƯỜNG DẪN & SCENE (KHỚP 100% VỚI AG3)
- Scene Quán Rượu (Spawn Hub FPS): `res://assets/ui/tavern_hub_3d.tscn`
- Scene Phòng Boss 3D: `res://assets/ui/boss_room_3d.tscn`
- Scene Bàn cờ 2D: `res://assets/ui/game_scene.tscn`
- Ảnh Lá bài Record Cây Qliphoth: `res://assets/sprites/cards/qliphoth_record_card.png`
- 10 mô hình Cánh cửa 3D: `res://assets/models/door_01.glb` .. `res://assets/models/door_10.glb`

---

## 2. MỞ RỘNG DATA MODEL (`src/resources/card_resource.gd`)
- Thêm `DIVINE` vào `enum CardType { ACTIVE, PASSIVE, MEGA, DIVINE }`.
- Thêm hàm helper `func is_divine() -> bool: return card_type == CardType.DIVINE`.
- **LƯU Ý:** KHÔNG thêm lá bài Thần Thánh giả vào `CardDatabase` làm hỏng số lượng 71 lá hiện tại (51 cơ bản + 20 Mega). 10 lá Thần Thánh đang chờ Game Designer chốt hiệu ứng ở Giai đoạn 3B; trước mắt chỉ chuẩn bị enum `DIVINE` + khung kiểm tra giới hạn trong `CampaignState`.

---

## 3. TẠO MỚI `src/core/campaign_state.gd` (`class_name CampaignState`)
Quản lý toàn bộ tiến trình chiến dịch, checkpoint, tiền tệ, 10 ấn Qliphoth, bộ bài 27 lá tùy chỉnh và luồng quay về Quán Rượu / Phòng Boss.

### 3.1. Singleton & Persistence
- `static var _instance: CampaignState = null`
- `static func get_instance() -> CampaignState` (tạo mới nếu null)
- `static func reset_instance() -> CampaignState` (dùng cho unit test sạch)
- `func reset() -> void`

### 3.2. Các biến trạng thái bắt buộc
- `var current_boss_checkpoint: int = 1` (`1..10`)
- `var defeated_bosses: Array[int] = []` (các `boss_id` từ `1..10` đã đánh bại — ứng với 10 quả cầu ấn trên Lá bài Cây Qliphoth)
- `var gold: int = 0`
- `var owned_divine_cards: Array[String] = []` (mảng ID `"DIVINE_01"`..`"DIVINE_10"` đã sở hữu)
- `var player_deck_ids: Array[String] = []` (mảng 27 ID lá bài người chơi đã xếp; nếu rỗng sẽ tự sinh deck 27 lá chuẩn từ `CardDatabase`)
- `var active_drink_buff: String = ""` (ID đồ uống bổ trợ cho duy nhất trận tiếp theo)
- `var return_mode: String = "FRESH"` — các giá trị chuẩn:
  - `"FRESH"` (mới vào game)
  - `"VICTORY_LOOP"` (thắng Boss, vừa đi qua hành lang sau lưng Boss vòng ngược về Quán Rượu)
  - `"DEFEAT_KNOCKBACK"` (thua Boss, vừa bị Boss tung chưởng đẩy văng khỏi cửa → tối đen → mở mắt tỉnh lại trong Quán Bar)
- `var boss_room_entry_mode: String = "APPROACH"` — các giá trị chuẩn cho `boss_room_3d.tscn`:
  - `"APPROACH"` (vừa bước qua cửa Boss để vào bàn đấu)
  - `"POST_VICTORY"` (vừa thắng trận trên `game_scene.tscn`, quay lại phòng Boss để bước vào hành lang thoát vòng về Quán Rượu)
  - `"POST_DEFEAT"` (vừa thua trận trên `game_scene.tscn`, quay lại phòng Boss để chạy cutscene Boss tung chưởng đẩy văng khỏi cửa → tối đen → tỉnh lại Quán Bar)
- `var last_battle_boss_id: int = 1`
- `var last_reward_gold: int = 0`
- `var is_practice_mode: bool = false` (true khi ngồi vào Bàn đấu tập trong Quán Rượu)

### 3.3. Các hàm nghiệp vụ bắt buộc
1. `func is_shop_unlocked() -> bool`:
   - Trả về `true` nếu `defeated_bosses.has(1)` hoặc `current_boss_checkpoint > 1` (Shop chỉ mở sau khi hạ Boss #1 Naamah).
2. `func is_seal_lit(boss_id: int) -> bool`:
   - Trả về `defeated_bosses.has(boss_id)`.
3. `func get_lit_seal_count() -> int`:
   - Trả về `defeated_bosses.size()`.
4. `func has_completed_all_seals() -> bool`:
   - Trả về `defeated_bosses.size() >= 10` (đủ 10/10 ấn -> Lá bài Cây Qliphoth thành Chìa Khóa Phá Đảo).
5. `func get_max_divine_cards_allowed() -> int`:
   - Đúng mốc Game Designer đã chốt:
     - Nếu `current_boss_checkpoint >= 8` hoặc `defeated_bosses.has(7)`: trả về `3` (Boss #8 → #10).
     - Nếu `current_boss_checkpoint >= 5` hoặc `defeated_bosses.has(4)`: trả về `2` (Boss #5 → #7).
     - Ngược lại: trả về `1` (Boss #1 → #4).
6. `func record_boss_victory(boss_id: int) -> Dictionary`:
   - Ghi nhận thắng Boss `#boss_id`:
     - `var was_shop_unlocked: bool = is_shop_unlocked()`
     - Nếu chưa có `boss_id` trong `defeated_bosses`, thêm vào và sắp xếp tăng dần.
     - Cộng tiền thưởng thắng: `var earned: int = 100 + boss_id * 50`. `gold += earned`.
     - Cập nhật checkpoint: `current_boss_checkpoint = clampi(maxi(current_boss_checkpoint, boss_id + 1), 1, 10)`.
     - Xóa `active_drink_buff = ""`.
     - Đặt `last_battle_boss_id = boss_id`, `last_reward_gold = earned`, `boss_room_entry_mode = "POST_VICTORY"`, `return_mode = "VICTORY_LOOP"`.
     - Trả về `{"gold_earned": earned, "new_checkpoint": current_boss_checkpoint, "shop_just_unlocked": (not was_shop_unlocked and is_shop_unlocked()), "seal_unlocked": boss_id}`.
7. `func record_boss_defeat(boss_id: int) -> Dictionary`:
   - Ghi nhận thua Boss `#boss_id`:
     - **Checkpoint giữ nguyên tại `boss_id`** (nếu `boss_id > current_boss_checkpoint` thì giữ `boss_id`, không tụt về Boss #1).
     - Cộng tiền an ủi: `var consolation: int = 25 + boss_id * 5`. `gold += consolation`.
     - Xóa `active_drink_buff = ""`.
     - Đặt `last_battle_boss_id = boss_id`, `last_reward_gold = consolation`, `boss_room_entry_mode = "POST_DEFEAT"`, `return_mode = "DEFEAT_KNOCKBACK"`.
     - Trả về `{"consolation_gold": consolation, "checkpoint": current_boss_checkpoint}`.
8. `func validate_custom_deck(card_ids: Array[String]) -> Dictionary`:
   - Kiểm tra `card_ids.size() == CardEngine.DECK_SIZE` (27 lá).
   - Đếm số lá có tiền tố `"DIVINE_"` hoặc `CardDatabase.get_card(id).is_divine()`: không được vượt quá `get_max_divine_cards_allowed()`.
   - Trả về `{"valid": bool, "reason": String, "divine_count": int, "max_divine": int}`.
9. `func set_player_deck(card_ids: Array[String]) -> bool`:
   - Validate bằng `validate_custom_deck(card_ids)`; nếu hợp lệ thì lưu vào `player_deck_ids` và trả về `true`.
10. `func build_player_deck_resources() -> Array[CardResource]`:
    - Nếu `player_deck_ids.size() == CardEngine.DECK_SIZE`, map ra `Array[CardResource]` (bỏ qua ID TBD chưa có trong DB và bù bằng bài cơ bản nếu cần). Nếu rỗng, dùng `CardEngine.setup_default_deck()` để sinh 27 lá chuẩn và lưu ID vào `player_deck_ids`.
11. `func buy_drink_buff(drink_id: String, cost: int) -> bool`:
    - Kiểm tra `is_shop_unlocked()` và `gold >= cost` và `active_drink_buff == ""`; trừ tiền, gán `active_drink_buff = drink_id`, trả về `true`.
12. `func get_shop_drinks_catalog() -> Array[Dictionary]` & `func get_divine_cards_slots() -> Array[Dictionary]`:
    - Trả về khung dữ liệu Quầy Bar (10 slot `DIVINE_01`..`DIVINE_10` đánh dấu `tbd = true` chờ Designer chốt hiệu ứng; 3 mẫu đồ uống placeholder rõ nhãn `[TBD - Khung thử nghiệm]` có giá tiền để test luồng mua/dùng).

---

## 4. KIỂM THỬ TỰ ĐỘNG (`src/core/test_runner.gd`)
- Giữ nguyên **100% 26 test cũ** (cập nhật tổng thành `30`).
- Bổ sung 4 test mới (`27..30`):
  - `27`: `test_campaign_checkpoint_and_defeat_consolation` — Thua Boss #4 giữ checkpoint #4, cộng tiền an ủi > 0, `boss_room_entry_mode == "POST_DEFEAT"`, `return_mode == "DEFEAT_KNOCKBACK"`.
  - `28`: `test_campaign_shop_unlock_and_qliphoth_seals` — Ban đầu `is_shop_unlocked() == false`; thắng Boss #1 mở Shop + sáng ấn #1; thắng đủ 1..10 -> `has_completed_all_seals() == true`.
  - `29`: `test_divine_card_deck_cap_progression` — Kiểm tra `get_max_divine_cards_allowed()` và `validate_custom_deck()` đúng mốc: Boss 1–4 tối đa 1 lá, Boss 5–7 tối đa 2 lá, Boss 8–10 tối đa 3 lá, đủ 27 lá.
  - `30`: `test_tavern_and_boss_room_3d_scenes_load` — Kiểm tra `tavern_hub_3d.tscn` và `boss_room_3d.tscn` (nếu đã tồn tại, fallback graceful nếu Ag3 chưa xong) instantiate sạch, có node `FPSPlayer` và các vùng tương tác cốt lõi.
