# ART & CINEMATIC POLISH SPEC (AG3) — MILESTONE 3A++: AA DARK GOTHIC LIGHTING, 1024P PBR, WALL PAINTINGS & HERO PROPS
**Tham chiếu chân lý:** `tasks/blender_spec.md`, `tasks/STATE.md`
**Mục tiêu:** Nâng cấp Quán Rượu & Hành lang & Phòng Boss lên chất lượng **Dark Gothic AA** (giàu chi tiết, ánh sáng tương phản nóng-lạnh Chiaroscuro, 5 bức tranh tường vẽ minh họa cổ thật, lò sưởi cháy bập bùng, thảm nhung trải lối đi, lam gỗ chân tường, không còn mảng trống phẳng!).

---

## 1. NÂNG CẤP BỘ TEXTURE PBR LÊN `1024x1024` + THÊM THẢM NHUNG HOA VĂN (`tools/art_pipeline/generate_pbr_textures.py`)
- Nâng độ phân giải toàn bộ 12 file PBR trong `assets/textures/pbr/` từ `512x512` lên **`1024x1024`** sắc nét hơn (tăng độ tương phản khe ván gỗ, độ nổi Normal Map, mảng bóng/nhám tự nhiên trên `roughness` để ánh nến phản chiếu lấp lánh trên mặt gỗ & đá ẩm!).
- Sinh thêm texture **Thảm nhung Đỏ-Vàng Gothic** (`assets/textures/pbr/tavern_rug_albedo.png` & `tavern_rug_normal.png`, `512x1024` RGBA có viền hoa văn vàng đồng + họa tiết hình học cổ điển & tua rua 2 đầu!).

---

## 2. VẼ 5 BỨC TRANH KHẮC MỰC CỔ CHO TƯỜNG MENU BÊN TRÁI (`tools/art_pipeline/generate_tavern_paintings.py`)
Tạo 5 bức tranh minh họa khắc gỗ/mực cổ trên nền giấy da (`512x512` RGBA, có đường nét huyền bí & tiêu đề chữ cổ tích hợp hài hòa!) lưu vào `assets/sprites/tavern/`:
1. `painting_deck.png` — **"BỘ BÀI 27 LÁ"** (bàn tay xòe 3 lá bài Tarot Mặt Trời & Mặt Trăng phát sáng).
2. `painting_tutorial.png` — **"HƯỚNG DẪN"** (quân Vua cờ vua đặt trên cuộn sách mở + vòng lửa).
3. `painting_settings.png` — **"CÀI ĐẶT"** (bánh răng đồng hồ cổ & la bàn huyền bí).
4. `painting_doors.png` — **"10 CÁNH CỬA"** (cánh cổng Gothic mở ra ánh sáng Qliphoth).
5. `painting_quit.png` — **"THOÁT GAME"** (ngọn nến tắt khói bay & cánh cửa khép).

Lắp thẳng 5 bức tranh này lên mặt giấy da bên trong 5 `painting_frame.glb` trên tường trái Quán Rượu (giữ thêm bảng tên đồng nhỏ phía dưới khung cho dễ đọc cực sang!).

---

## 3. LẮP 4 HERO PROPS MỚI + ÁNH SÁNG ĐIỆN ẢNH CHIAROSCURO VÀO `tavern_hub_3d` & `boss_room_3d`
1. **Trong [tavern_hub_3d.gd](file:///E:/ChessToDie/src/scenes/tavern_hub_3d.gd) & [tavern_hub_3d.tscn](file:///E:/ChessToDie/assets/ui/tavern_hub_3d.tscn):**
   - **Tường Nam (`z = +5.9`, sau lưng người chơi):** Lắp **`stone_fireplace.glb`** chính giữa (`Vector3(0.0, 0.0, 5.95)`) kèm đèn lửa cam-đỏ lập lòe (`OmniLight3D` bật `shadow_enabled = true`) + **`GPUParticles3D` tàn lửa nhỏ bay lên trong ống khói**!
   - **Các góc quán:** Đặt 2 **`oak_barrel_cluster.glb`** (góc Tây-Nam `(-4.8, 0, 4.9)` & góc Tây-Bắc `(-4.7, 0, -4.9)`), và 2 **`gothic_bookshelf.glb`** áp tường Nam hai bên lò sưởi (`(-3.4, 0, 5.85)` và `(+3.4, 0, 5.85)`).
   - **Chân tường lam gỗ (`wainscot_panel.glb`):** Chạy dọc tường trái, tường phải, tường Bắc (2 bên cửa hành lang) và tường Nam (2 bên lò sưởi) để chân tường có phào chỉ 3D thật, xóa sạch cảm giác hộp!
   - **Thảm nhung Gothic (`tavern_rug_albedo.png` + `tavern_rug_normal.png`):** Trải 1 tấm thảm lớn (`2.6m x 8.4m`) ngay trục giữa Quán Rượu (`y = 0.012`, `z = -1.2`) dẫn ánh mắt thẳng từ khu trung tâm tới Cửa Hành Lang Qliphoth!
   - **Ánh sáng Chiaroscuro điện ảnh:**
     - Hạ nhẹ `ambient_light_energy` xuống `0.38` (tạo vùng tối sâu sang trọng thay vì xám đều!).
     - Thêm **SpotLight3D chiếu rọi có chủ đích**:
       - Đèn rọi vàng ấm chiếu thẳng xuống **Bàn đấu tập** (`(-2.5, 3.8, 0.6)`).
       - Đèn rọi ấm chiếu thẳng vào **Quầy Bar & Lá bài Cây Qliphoth** (`(2.6, 3.6, -1.2)`).
       - Đèn hắt tranh nhẹ chiếu dọc 5 bức tranh tường trái.
       - Ánh sáng **lạnh/tím-đỏ tương phản** rọi hắt ngược ra từ cuối **Hành lang Loading** (tạo chiều sâu Nóng Quán Rượu ↔ Lạnh Vực Thẳm Qliphoth!).
   - **Hậu kỳ nhẹ nhàng (Cinematic Vignette):** Thêm 1 `ColorRect` full-screen (`mouse_filter = IGNORE`) phủ shader vignette cực dịu (`assets/shaders/cinematic_vignette.gdshader`, tối nhẹ 4 góc màn hình ~28%) tăng hẳn chất lượng hình ảnh điện ảnh!
2. **Trong [boss_room_3d.gd](file:///E:/ChessToDie/src/scenes/boss_room_3d.gd) & [boss_room_3d.tscn](file:///E:/ChessToDie/assets/ui/boss_room_3d.tscn):**
   - Tự động sử dụng bản `boss_throne_table.glb` nâng cấp mới của Ag4!
   - Hạ nhẹ `ambient_light_energy` xuống `0.28`, thêm **SpotLight3D đỉnh đầu** (`shadow_enabled = true`) rọi thẳng xuống Bàn đấu & Ngai Boss tạo kịch tính điện ảnh!
   - Thêm **`GPUParticles3D` làn sương/tro đen bay nhẹ quanh Ngai Boss** + dùng chung shader `cinematic_vignette.gdshader`.
3. **Kiểm thử bắt buộc:**
   - `Godot --headless --import --path E:\ChessToDie` (0 lỗi)
   - `Godot --headless --path E:\ChessToDie --quit-after 3 res://assets/ui/tavern_hub_3d.tscn` (0 SCRIPT ERROR)
   - `Godot --headless --path E:\ChessToDie --quit-after 3 res://assets/ui/boss_room_3d.tscn` (0 SCRIPT ERROR)
   - `Godot --headless --path E:\ChessToDie -s res://src/core/test_runner.gd` (**30/30 PASS**)
   - TUYỆT ĐỐI giữ nguyên không có cột giữa tường trái (`z = 0.0`) và không dùng ternary gán `Array[T]` từ literal!
