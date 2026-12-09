# BỘ NHỚ TRẠNG THÁI DỰ ÁN (PERSISTENT STATE)
**Cập nhật lần cuối:** 09/12/2026 - HOÀN TẤT NGHIỆM THU GIAI ĐOẠN 3A++ (Nâng tầm Đồ họa Dark Gothic AA: thêm 4 Hero Props Blender `stone_fireplace`, `oak_barrel_cluster`, `gothic_bookshelf`, `wainscot_panel` + nâng cấp cận cảnh `bartender_npc` & `boss_throne_table` với 32 quân cờ, nâng toàn bộ PBR lên `1024x1024`, trải Thảm nhung Đỏ–Vàng, vẽ 5 Tranh khắc mực cổ tường trái, ánh sáng Chiaroscuro SpotLight3D + tàn lửa lò sưởi + khói tro Ngai Boss + `cinematic_vignette.gdshader`, **0 SCRIPT ERROR**, **30/30 PASS**!).

## 1. Mốc hiện tại
- **Sprint A (Core Logic Full Fix):** ĐÃ NGHIỆM THU HOÀN TẤT 100% (20/20 Headless Test PASS).
- **Sprint B (Golden Standard + Sản xuất hàng loạt Asset Pixel Art + Tích hợp Godot UI/VFX):** **ĐÃ NGHIỆM THU HOÀN TẤT 100%**
  - `design/art_bible.md` v1.1 đã khóa cứng phong cách Balatro Pixel Art sắc nét (`TEXTURE_FILTER_NEAREST`).
  - **24/24 quân cờ 3D-to-Pixel (`64x64` RGBA, alpha nhị phân `{0, 255}`):** `assets/sprites/pieces/*.png` (12 quân chuẩn + 10 siêu quân + `scarecrow.png` + `heal_point.png`).
  - **51/51 tranh thẻ bài (`136x104` từ lưới `68x52` phóng `2x NEAREST`, 18 màu Balatro):** `assets/sprites/cards/art/active_01.png`..`active_31.png` và `passive_01.png`..`passive_20.png`.
  - **2 khung mặt trước cảm hứng `samplecard.jfif` (`148x206`):** `assets/ui/textures/frame_active.png`, `frame_passive.png`.
  - **2 mặt lưng Tarot đã chốt (`148x206`):** `assets/sprites/cards/the_sun_back.png` (Mặt Trời híp mắt nhe răng), `assets/sprites/cards/the_moon_back.png` (Mặt Trăng chữ `C` mắt lòng đen tròng trắng từ `tasks/images.jfif` + vòng thiên văn/mây/sao).
  - **`assets/manifest.json`:** `180/180` asset hợp lệ, `0` file thiếu trên đĩa.
  - **Tích hợp Godot 4.7.1:** Bật `default_texture_filter=0` (`NEAREST`) trong `project.godot`, nối đủ 24 quân cờ PNG + 51 tranh bài PNG + 2 khung + 2 mặt lưng Tarot + `CardInspector` phóng to `2x` (`296x412`) khi hover.
  - **Cơ chế Test tạm 2 máy LAN PvP (`src/scenes/lan_test_bridge.gd`) & Fix UI:**
    - Thanh LAN góc trên-phải (`HOST TRẮNG` / nhập IP / `JOIN ĐEN`, port `7777`): tự lật bàn cờ + đảo góc nhìn bài/Fog of War cho phe Đen, đồng bộ lockstep nước đi/bài Active/Passive/rút bài/End Turn.
    - Fix chữ `ĐÃ ÚP` đẩy lên trên ngoài khung bài (`offset_top = -18`), fix `DECK` / `BOSS DECK` nằm tách hẳn dưới ảnh mặt lưng Tarot (`offset_bottom = -26`), tân trang ô `ActiveSlot` (viền The Sun `#F4A236`) & `PassiveSlot` (viền The Moon `#64B5F6`).
  - **Godot 4.7.1 Headless Test (`test_runner.gd`):** **ALL TESTS PASSED! (20/20)** — 0 lỗi biên dịch, 0 lỗi parse, 0 lỗi thiếu resource.

## 2. Các quyết định Game Designer đã chốt
1. **Thứ tự ưu tiên:** Hoàn thiện sạch 100% Core Logic (Sprint A) → Cải tổ mỹ thuật Pixel Art & tích hợp UI Godot (Sprint B — ĐÃ XONG) → 10 Boss Qliphoth, 20 lá Mega, AI Boss Roguelike & 10 cánh cửa 3D (Giai đoạn 2B).
2. **Bố cục Phương án 1:** Bài đối thủ trên đỉnh cột trái → Bàn cờ `680x680` giữa → Bài người chơi dưới cột trái; cột phải phóng to 8 Passive (`148x206`), 2 Active (`148x196`), 2 Deck (`156x216`) + **bổ sung thêm `MegaSlot` riêng** cho lá Mega duy trì vĩnh viễn.
3. **Art Bible v1.1 (`design/art_bible.md`):** Pixel Art sắc nét, tương phản cao, bảng màu giới hạn kiểu Balatro, bắt buộc `TEXTURE_FILTER_NEAREST`; Mặt sau Active = Tarot The Sun (`#2E0F15`, `#F4A236`, `#FFF0C2`), Passive = Tarot The Moon (`#0B3D91`, `#64B5F6`, `#E3F2FD`); Mặt trước viền đen dày bo góc, khung tiêu đề & mô tả giấy cổ `#F5EFE6` chữ `#1A1A1D`.
4. **Quyết định Giai đoạn 2B — 10 Boss & 20 Lá Mega (`design/10 con boss và 20 lá mega.md`):**
   - **Boss #10:** Tên chính thức là **Satan & Moloch** (Lãnh địa Thaumiel).
   - **Boss #3 Adramalech (Lãnh địa Samael — 7 ô bẫy nổ):** Chỉ nổ quân **đối phương** bước vào (trừ Vua/Bất tử).
   - **Boss #7 Astaroth (Mega 1 Tiến hóa):** Đã cập nhật mốc **25đ thành Vua** trong `design/10 con boss và 20 lá mega.md`.
   - **Cơ chế lá Mega:** Rút và đánh như bài bình thường, đặt vào **1 Ô Mega riêng (`MegaSlot`)**. Lá có chu kỳ (`mỗi 2/3/4/8 lượt` / Lãnh địa) **duy trì vĩnh viễn cả ván**; lá không có vòng lặp chạy theo hiệu ứng riêng của lá.
   - **Boss #9 Beelzebub (Lãnh địa Ghagiel — Mega 2):** ĐÃ CHỐT (`b3f452c`) — debuff gây lên đối phương x2 thời gian/số lượng, đồng thời giảm 1/2 (chia đôi) thời gian/số lượng debuff nhận vào từ đối phương suốt cả ván đấu.
5. **Định hướng & Quyết định Cấu trúc Màn chơi 3D (Giai đoạn 3 — Chốt qua Figma `DAlJJWK0gHgLSKV5A59Q6o`, 08/12/2026):**
   - **Góc nhìn & Nhập vai:** **Góc nhìn thứ nhất (FPS)** trong toàn bộ Quán Rượu / Hành lang / Phòng Boss (ngồi vào bàn đấu thì chuyển sang bàn cờ).
   - **Quán Rượu (Spawn Room — thay hoàn toàn Main Menu):**
     - **Tường bên trái:** Treo các khung **tranh chữ viết** ứng với toàn bộ chức năng Menu/Settings/Xếp bài/Hướng dẫn.
     - **Giữa-trái phòng:** **Bàn đấu tập** dành cho người chơi thử nghiệm & chơi Tutorial.
     - **Tường trên (chính giữa):** **Cửa bước vào Hành lang chuyển cảnh** (kiểu God of War — đi bộ qua hành lang hẹp để load ngầm phòng Boss kế tiếp, cuối hành lang là Cửa Boss riêng `#1..#10`).
     - **Bên phải:** **Quầy Bar + Người bán hàng (Bartender)** — mở Shop sau khi hạ Boss #1. Không làm skin bài; Shop bán **10 Lá Bài Thần Thánh** (đối trọng lá Mega của Boss) + **Đồ uống bổ trợ cho ván tiếp theo**.
     - **Trên thành Quầy Bar:** **Lá bài Record chiến tích Boss** thiết kế theo ảnh mẫu `design/images.jfif` (Cây Qliphoth 10 quả cầu ấn + song xà + 2 sọ quạ). Hạ từng Boss sẽ kích hoạt ấn tương ứng, gom đủ sẽ biến thành **"Chìa Khóa" mở Cánh cửa Phá Đảo** (chi tiết cánh cửa phá đảo sẽ chốt sau).
   - **Vòng lặp Màn chơi (Non-Euclidean Loop):** Quán Rượu → Hành lang loading → Cửa Boss `#X` → Phòng Boss `#X` (Boss ngồi chờ sẵn ở bàn đấu) → Thắng xong đi qua hành lang thoát phía sau Boss để **vòng ngược về chính Quán Rượu** (xếp lại bộ bài, mua đồ ở Quầy Bar, gắn ấn lên lá bài Record) → lặp lại tới Boss #10.
   - **Cơ chế khi THUA Boss & Checkpoint:** Boss tung chưởng đẩy người chơi văng bật khỏi cửa → màn hình tối đen chờ load → người chơi **mở mắt tỉnh lại trong Quán Bar**. **Checkpoint giữ nguyên tại đúng Boss vừa thua** (không reset về Boss #1), đồng thời nhận **một ít tiền an ủi** để mua đồ bổ trợ/bài phục thù.
   - **Giới hạn 10 Lá Bài Thần Thánh trong bộ bài 27 lá (mở dần theo tiến trình):**
     - Boss #1 → #4: Tối đa **1 lá Bài Thần Thánh**.
     - Từ Boss #5 (Belphegor) → #7: Tối đa **2 lá Bài Thần Thánh**.
     - Từ Boss #8 (Lucifuge Rofocale) → #10: Tối đa **3 lá Bài Thần Thánh**.
   - **Đồng bộ Theme Phòng Boss + Bàn cờ:** Phòng 3D và bàn cờ bắt buộc trùng 1 theme thống nhất; **bộ 10 Theme chi tiết đang để mở (TBD)** chờ Game Designer tự chọn/tìm ảnh tham khảo rồi chốt (tuyệt đối không tự ý chế theme).
   - **Phong cách Đồ họa 3D Quán Rượu & Hành lang:** ĐÃ CHỐT **Phương án A — Dark Gothic PBR sắc nét** (dựng model `.glb` chi tiết bằng Blender + Texture PBR Albedo/Normal/Roughness + Volumetric Fog + SSAO + Shadows + đèn nến lập lòe).
   - **Lá bài Record Cây Qliphoth:** Phải **vẽ lại 100% nguyên bản** (lấy `design/images.jfif` làm tham khảo bố cục), tách thành **1 nền tối + 10 lớp biểu tượng Sigil phát sáng riêng biệt** để mỗi khi hạ Boss thì đúng biểu tượng ấn tương ứng bừng sáng lên trên lá bài.
   - **Đa ngôn ngữ (Localization VI / EN):** Sẽ bổ sung tính năng chuyển ngôn ngữ ở giai đoạn sau khi đã hoàn thiện 100% nội dung game bằng Tiếng Việt.

## 3. Trạng thái Ag2, Ag3, Ag4 & Ag5
- **Ag2 (Coder):** ĐÃ XONG Giai đoạn 3A — `CampaignState` (`src/core/campaign_state.gd`), `CardType.DIVINE` (`src/resources/card_resource.gd`), mở rộng `test_runner.gd` lên **30/30 PASS** (`0` lỗi).
- **Ag3 (Godot UI/VFX & 3D):** ĐÃ XONG Giai đoạn 3A++ — 12 Texture PBR `1024x1024` + Thảm nhung Gothic (`tavern_rug_*`), 5 bức tranh minh họa tường trái (`assets/sprites/tavern/painting_*.png`), shader [cinematic_vignette.gdshader](file:///E:/ChessToDie/assets/shaders/cinematic_vignette.gdshader), lắp lò sưởi + tàn lửa + thùng rượu + tủ sách + 20 lam gỗ chân tường + ánh sáng Chiaroscuro SpotLight3D & khói tro Ngai Boss vào `tavern_hub_3d` & `boss_room_3d`.
- **Ag4 (Blender 3D Artist):** ĐÃ XONG Giai đoạn 3A++ — tổng cộng **14 mô hình `.glb` Dark Gothic PBR** trong `assets/models/tavern/` (thêm `stone_fireplace`, `oak_barrel_cluster`, `gothic_bookshelf`, `wainscot_panel` và nâng cấp cao độ chi tiết `bartender_npc` + `boss_throne_table` đủ 32 quân cờ khai cuộc).
- **Ag5 (SD Forge Art Pipeline):** Đang chờ bật SD Forge để vẽ nốt 20 tranh lá Mega (`assets/sprites/cards/art/mega_01.png`..`mega_20.png`) & cập nhật `assets/manifest.json`.

## 4. Việc cần làm ngay khi mở lại CLI
- Mời Game Designer mở Godot 4.7.1 bấm **F5 (Run Project)** để đi bộ trực tiếp trong **Quán Rượu FPS**, soi **Lá bài Cây Qliphoth**, bước qua **Hành lang Loading God of War** tới **Cửa Boss #1**, vào **Phòng Boss** đánh thử và test cả vòng lặp thắng lẫn cutscene thua bị chưởng đẩy văng!
- Khi nào Game Designer sẵn sàng cho Giai đoạn 3B thì chốt dần 3 mảnh ghép đang để mở:
  1. Hiệu ứng **10 Lá Bài Thần Thánh** & **Đồ uống bổ trợ** bán tại Quầy Bar.
  2. Ý tưởng / ảnh tham khảo **10 Theme Phòng Boss + Bàn cờ**.
  3. Chi tiết cơ chế **Cánh cửa Phá Đảo** khi đủ 10/10 ấn Qliphoth.
- Khi nào bật SD Forge (`127.0.0.1:7860`) thì gọi Ag5 vẽ nốt 20 tranh lá Mega & cập nhật `manifest.json`.
