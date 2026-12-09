# BLENDER 3D SPEC (AG4) — MILESTONE 3A++: CINEMATIC DARK GOTHIC HERO PROPS & CHARACTER POLISH
**Mục tiêu:** Nâng cấp Quán Rượu & Phòng Boss từ "khá ổn" lên **chất lượng Dark Fantasy AA** (giàu chi tiết kể chuyện, hết mảng tường trống, nhân vật có chiều sâu sắc nét) — giữ nguyên toàn bộ 10 `.glb` hiện có và **bổ sung 4 Hero Props mới + nâng cấp 2 nhân vật (`bartender_npc.glb`, `boss_throne_table.glb`)**!
**Công cụ:** `E:\blender\blender.exe` (Blender 5.3.0, chạy `--background --python`).

---

## 1. BỔ SUNG 4 MÔ HÌNH HERO PROPS MỚI VÀO `assets/models/tavern/`
Tạo script mới `E:\ChessToDie\tools\blender\generate_tavern_hero_props.py` xuất 4 file `.glb` chi tiết cao (bevel, `shade_smooth`, vật liệu Principled BSDF PBR + Emission):

1. **`assets/models/tavern/stone_fireplace.glb`** *(Đặt ở tường Nam `z = +5.9`, phía sau lưng người chơi khi mới spawn — lấp hoàn toàn bức tường trống & tạo nguồn sáng lửa ấm sống động!)*
   - Lò sưởi đá khối Gothic rộng `3.2m`, cao `4.4m` (có ống khói vát lên chạm trần!), vòm miệng lò hình cung đá, bệ lò bằng đá dày đặt 2 chân nến đồng + đồng hồ/sọ trang trí, vỉ sắt rèn bên trong với củi gỗ cháy đen & cụm than hồng/ngọn lửa nhiều lớp phát sáng (`Emission` cam-đỏ rực!).
   - Mặt lưng ốp tường tại `z = 0`, vươn ra `-Z` (`0.95m`) hướng vào phòng, đế `y = 0`.
2. **`assets/models/tavern/oak_barrel_cluster.glb`** *(Cụm 3 thùng gỗ ủ rượu xếp góc quán rượu cho cực có không khí!)*
   - 2 thùng gỗ đứng (bầu cong mượt bằng lathe, các đai sắt rèn có đinh tán, vòi đồng) + 1 thùng nằm ngang gác lên trên giá gỗ, thêm 1 chai rượu & cốc vại đặt trên nắp thùng.
   - Tâm đế `y = 0`, chiếm cụm `~1.35m x 1.25m`, cao `~1.55m`.
3. **`assets/models/tavern/gothic_bookshelf.glb`** *(Tủ sách cổ đặt góc quán rượu cạnh tường Nam/Đông-Tây)*
   - Tủ gỗ sồi cao `2.85m`, rộng `1.75m`, sâu `0.48m` có chóp phào chỉ Gothic trên đỉnh, 5 tầng kệ xếp dày **40–50 cuốn sách bìa da đủ chiều cao & độ nghiêng tự nhiên** (đỏ rượu, xanh đêm, nâu da, gáy mạ vàng) + 1 quả cầu/lọ thuốc phát sáng + nến sáp chảy!
   - Mặt lưng ở `z = 0`, vươn ra `-Z` hoặc `+Z` (chuẩn: mặt trước hướng `-Z`, mặt lưng ở `z = 0`), đế `y = 0`.
4. **`assets/models/tavern/wainscot_panel.glb`** *(Mảng lam gỗ chân tường + phào chỉ chạy dọc tường Quán Rượu để xóa sạch cảm giác tường phẳng cắt vuông vào sàn!)*
   - Dài `2.0m` (dọc trục `X` từ `-1.0..+1.0`), cao `1.15m` (`y = 0..1.15`), dày `0.10m`, gồm chân tường dày (baseboard), 3 ô khung panel gỗ chạm lõm, và gờ tay vịn trên đỉnh vát bevel.

---

## 2. NÂNG CẤP CHI TIẾT 2 MÔ HÌNH NHÂN VẬT HIỆN CÓ (GHI ĐÈ TRỰC TIẾP, GIỮ NGUYÊN TỌA ĐỘ/HƯỚNG!)
Cập nhật trong cùng script `generate_tavern_hero_props.py` (xuất đè lên 2 file cũ để tăng mạnh độ sắc nét khi nhìn cận cảnh):

5. **`assets/models/tavern/bartender_npc.glb`** *(Nâng cấp từ bản cũ — giữ nguyên đế `y = 0`, cao `~1.84m`, mặt hướng `-X`)*:
   - Thân hình mượt hơn với áo ghi-lê khuy đồng, **tạp dề da nâu sẫm có dây đai khóa đồng**, áo choàng vai xếp nếp mềm, khăn quàng cổ trắng ngà, bàn tay đang lau ly thủy tinh / giữ bình rượu cổ thon, mũ rộng vành kiểu thợ săn Gothic (Bloodborne/Van Helsing vibe!) che nửa trên khuôn mặt cùng đôi mắt hổ phách phát sáng sâu.
6. **`assets/models/tavern/boss_throne_table.glb`** *(Nâng cấp từ bản cũ — giữ nguyên đế `y = 0`, Boss ngồi ở `-Z` nhìn về `+Z`)*:
   - Bàn tế đàn đá chạm phù điêu cạnh bàn, trên bàn có **32 quân cờ tối giản cao cấp xếp đúng vị trí khai cuộc** + 2 chân nến 3 nhánh bằng đồng cổ hai bên!
   - Ngai Vàng Gothic lưng cao `3.0m` chạm vòm nhọn & gai sắt rèn + đệm nhung đỏ thẫm.
   - Thực thể Boss mặc áo choàng mũ trùm rộng xếp nhiều nếp vải mềm, **vương miện gai sắt đen trên mũ trùm**, 2 bàn tay đặt trên tay vịn ngai, 2 mắt phát sáng uy nghiêm nhìn thẳng về phía người chơi.

---

## 3. KIỂM TRA ĐẦU RA BẮT BUỘC
- Chạy `& "E:\blender\blender.exe" --background --python E:\ChessToDie\tools\blender\generate_tavern_hero_props.py`.
- Xác nhận đủ cả **6 file `.glb`** xuất sạch không lỗi, dung lượng đều > 15 KB.
