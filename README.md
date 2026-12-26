# Space Invaders (Pygame)

Game Space Invaders viết bằng Python + Pygame, lấy cảm hứng từ kinh điển và thêm vài cơ chế cải tiến (power-up, boss, UFO...).

## Cách chạy

```bash
pip install pygame
python main.py
```

## Điều khiển

| Phím | Chức năng |
|---|---|
| ← / → hoặc A / D | Di chuyển |
| Space | Bắn |
| ↑ / ↓ hoặc W / S | Dời trong menu |
| Enter | Chọn |
| P / Esc | Tạm dừng |
| M | Tắt/bật tiếng |
| F11 | Toàn màn hình |
| R | Chơi lại (màn hình thua) |

## Ghi chú

- Nếu không có thư mục `assets/kenney/`, game tự dùng sprite pixel vẽ bằng code.
- Đồ họa: pack **Space Shooter** bởi [Kenney](https://www.kenney.nl) — giấy phép CC0.

## Cấu trúc

```
main.py          - điểm vào
game.py          - logic chính + vòng lặp game
sprites.py       - tàu, đạn, alien, boss, UFO, power-up, hạt nổ
menu.py          - các màn menu
assets.py        - tài nguyên: sprite + âm thanh tổng hợp
settings.py      - cấu hình toàn cục
space_invaders.py- bản một file (bản đầu)
smoke_test.py    - test nhanh không cần cửa sổ
```