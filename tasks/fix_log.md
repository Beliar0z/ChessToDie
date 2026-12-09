# FIX LOG — BLACK SCREEN HOTFIX (08/12/2026)
- **Lỗi phát hiện:** `SCRIPT ERROR: Trying to assign an array of type "Array" to a variable of type "Array[float]"` tại `res://src/scenes/tavern_hub_3d.gd:247` trong `_build_tavern_environment()`.
- **Nguyên nhân:** Ternary với array literal `[-5.85, 5.85] if ... else [-5.85, 0.0, 5.85]` trong GDScript 4 trả về `Array` không định kiểu, làm văng lỗi ngay giữa `_ready()` trước khi dựng đèn/nội thất/HUD -> màn hình tối đen.
- **Cách sửa:** Khai báo `var z_pillars: Array[float] = [-5.85, 5.85]` rồi `if not is_equal_approx(cx, -5.85): z_pillars = [-5.85, 0.0, 5.85]`.
- **Kiểm tra bắt buộc:** Chạy `Godot --headless --path E:\ChessToDie --quit-after 3 res://assets/ui/tavern_hub_3d.tscn` phải 0 SCRIPT ERROR.
