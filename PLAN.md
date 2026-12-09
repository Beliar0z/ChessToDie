# KẾ HOẠCH PHÁT TRIỂN DỰ ÁN (PROJECT PLAN) - CHESS TO DIE
**Tech Lead & Producer:** AG1  
**Đội ngũ thực thi:** Ag2 (Game Developer), Ag3 (Graphic Designer & Tech Artist)  
**Tài liệu tham chiếu:** `design/GDD_Core.md`, `Gemini.md`  

---

## TỔNG QUAN TIẾN ĐỘ THEO MILESTONE

- [x] **Milestone 0: Khởi tạo Kiến trúc & Kiểm toán Thiết kế (GDD Audit)**
  - [x] Thiết lập cấu trúc thư mục phân tách độc lập (`src/`, `assets/`, `tasks/`, `design/`).
  - [x] Tạo `project.godot` Forward+, độ phân giải 1920x1080.
  - [x] Rà soát toàn bộ luật và 51 lá bài, chốt 6 quyết định thiết kế then chốt với Game Designer.
  - [x] Tạo bản phân tích kỹ thuật `tasks/gdd_audit.md`.

- [x] **Milestone 1: Khóa Hợp đồng Kỹ thuật & Phát triển Core Song song (Parallel Sprint 1)**
  - [x] Bóc tách và khóa hợp đồng kỹ thuật: `tasks/code_spec.md` và `tasks/art_spec.md`.
  - [x] **Ag2 (Coder):** Xây dựng Core Logic cờ vua FIDE + Biến thể 51 lá bài (Headless GDScript):
    - [x] Hệ thống bàn cờ $8 \times 8$, nước đi chuẩn và hệ thống điểm/HP quân cờ.
    - [x] Cấu trúc dữ liệu thẻ bài `CardResource` (`res://src/resources/cards/`).
    - [x] Bộ máy Turn Machine 4 Phase (`DrawPhase`, `MainPhase`, `MovePhase`, `EndPhase`).
    - [x] Bộ xử lý 31 Active Cards và 20 Passive Cards.
    - [x] Checkmate Interception Hook (cứu thua khi bị chiếu hết).
    - [x] Bộ xử lý Vòng lửa sinh tử & Thánh chiến (Holy War giữa 2 Vua).
    - [x] Bộ chạy Unit Test Headless `res://src/core/test_runner.gd`.
  - [x] **Ag3 (Graphic Designer):** Dựng UI 2D tối giản Chess.com & Hệ thống Asset Vector/Shader:
    - [x] Khung giao diện bàn cờ 2D và Theme `res://assets/ui/main_theme.tres`.
    - [x] Bộ Icon 24 quân cờ chuẩn và siêu quân cờ (SVG sắc nét).
    - [x] Khung thẻ bài Active, Passive và Mặt sau bài úp.
    - [x] Bộ Shader ma thuật: Vòng lửa sinh tử, Dòng sông ranh giới, Kết giới đốt điểm, Tàng hình.
    - [x] Xuất `assets/manifest.json` đăng ký 100% asset.

- [ ] **Milestone 2: Tích hợp Giao diện Bàn cờ 2D & Đấu Boss Roguelike**
  - [x] **Giai đoạn 2A: Nối mạch Core Logic và UI Scene (Ưu tiên số 1):**
    - [x] Tạo Main Game Scene (`res://assets/ui/game_scene.tscn` / `res://src/scenes/game_controller.gd`) tích hợp toàn bộ các Scene UI từ `assets/ui/` (`chessboard.tscn`, `hand_bar.tscn`, `card_ui.tscn`, `passive_slot.tscn`, `active_slot.tscn`, `combat_hud.tscn`) theo wireframe `design/bố cục UI.png`.
    - [x] Kết nối tương tác bàn cờ: click chọn quân, highlight các ô đi hợp lệ, ăn quân, phong cấp tốt, cập nhật trực quan quân cờ bằng sprite SVG từ `assets/sprites/pieces/`.
    - [x] Kết nối tương tác thẻ bài: render bài trên tay (`hand_bar`), click phóng to thẻ bài (`card_ui`), click đánh Active vào `active_slot` và úp vào 4 ô `passive_slot`.
    - [x] Kết nối HUD trận đấu: cập nhật điểm số động, pha lượt đi (Draw/Main/Move/End), nút End Turn, banner thông báo sự kiện đặc biệt.
    - [x] Áp dụng các Shader hiệu ứng (`death_ring`, `river_barrier`, `barrier_burn`, `holy_war`, `stealth`) vào bàn cờ khi trạng thái tương ứng được kích hoạt.
    - [x] Thiết lập Main Scene mặc định trong `project.godot` (`run/main_scene="res://assets/ui/game_scene.tscn"`) chạy được trực tiếp trên Godot 4.7.
    - [x] Thêm test case `test_ui_scene_integration` vào `test_runner.gd` — Đạt 8/8 test cases PASS.
  - [x] **Giai đoạn 2A+ (Sprint Fix.md & Sprint Bổ Sung - Modular UI, 51 Icons & VFX):**
    - [x] Nâng cấp Fan Arc mượt bằng `Tween`, Passive Glow-to-Click (`passive_pulse.gdshader`), Targeting System tuần tự, `position_history`.
    - [x] Thiết kế lại `card_ui.tscn` 4 phần bằng `StyleBoxFlat` và vẽ đủ 51 icon SVG riêng biệt (`assets/sprites/cards/icons/`).
    - [x] Triển khai `VFXManager` (bay bài vào `ActiveSlot`, 6 hiệu ứng chiêu thức trên ô cờ, Screen Shake) và áp trực tiếp 5 shader bàn cờ.
    - [x] Bố cục UI Modular chuẩn Chess.com (`main_theme.tres`, tọa độ `a–h`/`1–8`, chấm nước đi & vòng ăn quân mượt), tự chụp `tasks/ui_preview.png` và đạt **14/14** Headless Test PASS.
  - [~] **Giai đoạn 2B: 10 Boss Qliphoth, 20 Lá Mega, AI Boss Roguelike & 10 Cánh Cửa 3D:**
    - [x] **Ag2 (Core):** `CardType.MEGA` + 20 lá Mega (`MEGA_01`..`MEGA_20`), `MegaManager` (Ô Mega riêng, duy trì vĩnh viễn theo chu kỳ/Lãnh địa), quân mới `BLACK_CROW`, `BossDatabase` (10 Boss Qliphoth), `BossAI` (Fog of War — không đọc lén bài úp), mở rộng `test_runner.gd` lên **26/26 PASS**.
    - [x] **Ag3 (Godot UI/3D):** Thêm `mega_slot.tscn` (`PlayerMegaSlot`/`OpponentMegaSlot`), tích hợp khung `frame_mega.png` & mặt lưng `the_abyss_back.png`, nối `BLACK_CROW` + theme bàn cờ riêng theo từng Boss + chế độ đấu `BossAI`, dựng scene 3D Forward+ chọn 10 cánh cửa Qliphoth (`assets/ui/door_select_3d.tscn`).
    - [x] **Ag4 (Blender 3D):** Render `black_crow_white.png` / `black_crow_black.png` (`64x64` 3D-to-Pixel) và xuất 10 mô hình cánh cửa Qliphoth 3D (`assets/models/door_01.glb`..`door_10.glb`).
    - [ ] **Ag5 (SD Forge + Pillow):** Vẽ 20 tranh lá Mega (`assets/sprites/cards/art/mega_01.png`..`mega_20.png`) khi bật SD Forge và cập nhật `assets/manifest.json`.

- [~] **Milestone 3: Vòng Lặp 3D Nhập Vai (Diegetic Loop), Kiểm thử Chéo (QA) & Đóng gói**
  - [x] **Giai đoạn 3A: Khung Vòng Lặp 3D Góc Nhìn Thứ Nhất (Những phần đã chốt):**
    - [x] **Ag2 (Core):** `CampaignState` (Checkpoint theo Boss, tiền thắng/tiền an ủi khi thua, mở Shop sau Boss #1, 10 ấn Qliphoth, giới hạn 1/2/3 lá Bài Thần Thánh theo mốc Boss 1–4 / 5–7 / 8–10, validate bộ 27 lá, khung Đồ uống bổ trợ) + `CardType.DIVINE` + mở rộng `test_runner.gd` lên **30/30 PASS**.
    - [x] **Ag3 (Godot 3D/UI):** `FPSPlayer` (`WASD` + chuột + `[E]` tương tác), Quán Rượu Spawn Hub (`tavern_hub_3d.tscn` — tường trái tranh Menu/Settings/Deck Builder, bàn tập Tutorial, quầy Bar + Bartender + Lá bài Record Cây Qliphoth 10 ấn, hành lang loading kiểu God of War với `load_threaded_request` + `door_XX.glb`), Phòng Boss 3D Modular (`boss_room_3d.tscn` — bàn Boss, hành lang thoát vòng về Quán Rượu, cutscene thua Boss tung chưởng đẩy văng khỏi cửa → tối đen → mở mắt tỉnh lại Quán Bar), nối `game_controller.gd` & đặt `tavern_hub_3d.tscn` làm `main_scene`.
  - [x] **Giai đoạn 3A+ (Đại tu Đồ họa 3D Dark Gothic PBR & Vẽ lại Lá bài Cây Qliphoth tách lớp):**
    - [x] **Ag4 (Blender 5.3):** Xuất 10/10 mô hình Dark Gothic PBR `.glb` (`assets/models/tavern/`: `bar_counter`, `bar_stool`, `practice_table`, `lantern_chandelier`, `wall_torch`, `gothic_arch`, `painting_frame`, `qliphoth_stand`, `bartender_npc`, `boss_throne_table`).
    - [x] **Ag3 (Art & Godot Forward+):** Vẽ lại 100% nguyên bản `qliphoth_record_card.png` (`592x824`) + 10 lớp Sigil phát sáng `qliphoth_seals/seal_01..10.png`, sinh 12 PBR Textures (`assets/textures/pbr/`), bật ACES/SSAO/Volumetric Fog/Shadows/Candle Flicker/Dust Particles cho `tavern_hub_3d` & `boss_room_3d` (**30/30 PASS**, 0 SCRIPT ERROR).
  - [ ] **Giai đoạn 3B (Chờ Game Designer chốt):** 10 Theme Phòng Boss + Bàn cờ, hiệu ứng 10 Lá Bài Thần Thánh + Đồ uống bổ trợ, và cơ chế Cánh cửa Phá Đảo.
  - [ ] Chạy tự động `godot --headless -s res://src/core/test_runner.gd` kiểm tra 100% ca kiểm thử.
  - [ ] Đối chiếu 1:1 giữa Asset gọi trong `src/` và Asset thực tế trong `assets/`.
  - [ ] Xuất báo cáo nghiệm thu hoàn chỉnh trình Game Designer.
