# SD FORGE + PILLOW ART SPEC (AG5) — MILESTONE 2B: KHUNG MEGA, MẶT LƯNG THE ABYSS & 20 TRANH LÁ MEGA
**SD Forge API:** `http://127.0.0.1:7860/sdapi/v1/txt2img` (Checkpoint: `DreamshaperPixelart.safetensors`)
**Tham chiếu phong cách:** `design/art_bible.md` v1.1 (Balatro Pixel Art sắc nét, lượng tử hóa 16–20 màu, `NEAREST`).

---

## 1. KHUNG MẶT TRƯỚC & MẶT LƯNG LÁ MEGA (`148x206` px — Pillow lưới `74x103` phóng `2x NEAREST`)
1. `E:\ChessToDie\assets\ui\textures\frame_mega.png`:
   - Bố cục giống `frame_active.png` / `frame_passive.png` (cửa sổ tranh trong suốt hoàn toàn `alpha = 0` đúng tọa độ `(6, 30, 141, 123)`, dải tiêu đề & khung mô tả nền giấy cổ `#F5EFE6` cho chữ tối `#1A1A1D`).
   - Bảng màu riêng **MEGA (Obsidian Crimson Gold):** Viền ngoài đen dày `#121014`, dải mây lửa & hoa văn ngăn cách tông Đỏ Huyết `#B91C1C` + Vàng Hoàng Gia `#F59E0B` + Điểm sáng `#FEF3C7`, huy hiệu góc trên-trái hình **Vương Miện / Con Mắt Abyss**.
2. `E:\ChessToDie\assets\sprites\cards\the_abyss_back.png`:
   - Mặt lưng Tarot cười quái dị tông Đỏ Huyết / Đen Vực Thẳm / Vàng Kim (`#1A050A`, `#991B1B`, `#F59E0B`, `#FEF3C7`, `#121014`), thanh tên đáy `• THE ABYSS •`, biểu tượng Nhật Thực / Con Mắt Cười bao quanh bởi hào quang gai nhọn & sao 8 cánh.

---

## 2. 20 TRANH LÁ BÀI MEGA (`136x104` px từ lưới `68x52` phóng `2x NEAREST`, 18 màu Balatro)
Xuất vào `E:\ChessToDie\assets\sprites\cards\art\`:
- `mega_01.png`: Puppet strings controlling a glowing chess piece, dark purple crimson aura (Naamah)
- `mega_02.png`: Cursed obsidian chessboard domain with golden chains locking squares (Lãnh địa Nahemoth)
- `mega_03.png`: Spectral silver mirror reflection of chess knight and rook, moonlit purple mist (Lilith)
- `mega_04.png`: Swirling tarot vortex shuffling floating chess pieces in space (Lãnh địa Gamaliel)
- `mega_05.png`: Crimson blood mark draining glowing points from three dark chess pieces (Adramalech)
- `mega_06.png`: Toxic emerald traps, exploding rune tiles and morphing pawn shadows on board (Lãnh địa Samael)
- `mega_07.png`: Two menacing black ravens perched on dark chess pieces with lightning eyes (Baal)
- `mega_08.png`: Electric blue thunderstorm striking cracked chessboard squares (Lãnh địa Zaraq)
- `mega_09.png`: Cracked hourglass turning a royal rook into a withered pawn (Belphegor)
- `mega_10.png`: Skeletal hands dragging two chess pieces into a glowing gravestone portal (Lãnh địa Thagirion)
- `mega_11.png`: Ticking hellfire bomb attached to a chess piece ready to explode (Asmodeus)
- `mega_12.png`: Fiery cursed runes burning footsteps along a chess path (Lãnh địa Golachab)
- `mega_13.png`: Mutating chess pawn devouring crowns and evolving into a fiery giant king (Astaroth)
- `mega_14.png`: Grim reaper scythe executing chess pieces in ascending hierarchy (Lãnh địa Gha)
- `mega_15.png`: Cloaked invisible chess king fading into shadowy mist (Lucifuge Rofocale)
- `mega_16.png`: Six dark fog tiles hiding glowing predator eyes peering out (Lãnh địa Satariel)
- `mega_17.png`: Inverted mirror scale reversing a slain king and a shattered enemy queen (Beelzebub)
- `mega_18.png`: Twisted demonic hourglass doubling crimson chains and halving blue curses (Lãnh địa Ghagiel)
- `mega_19.png`: Twin obsidian shadow clone rising from a crowned super queen (Satan & Moloch)
- `mega_20.png`: Apocalyptic black hole vortex and fiery blast at center of chessboard (Lãnh địa Thaumiel)

---

## 3. CẬP NHẬT `assets/manifest.json`
- Đăng ký đầy đủ `frame_mega.png`, `the_abyss_back.png`, `mega_01.png`..`mega_20.png`, `black_crow_white.png`, `black_crow_black.png`, và `door_01.glb`..`door_10.glb`.
