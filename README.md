# Space Invaders (Pygame)

Game Space Invaders viết bằng Python + Pygame, lấy cảm hứng từ kinh điển và thêm vài cơ chế cải tiến (power-up, boss, UFO, endless...).

## Cách chạy

```bash
pip install -r requirements.txt
python main.py
```

Yêu cầu: Python 3.8+ và Pygame 2.1+.

## Điều khiển

| Phím | Chức năng |
|---|---|
| ← / → hoặc A / D | Di chuyển |
| Space (giữ để bắn liên tục) | Bắn |
| ↑ / ↓ hoặc W / S | Dời trong menu |
| Enter / Space | Chọn |
| P / Esc | Tạm dừng |
| M | Tắt/bật âm thanh |
| F11 | Bật/tắt toàn màn hình (cửa sổ kéo giãn được) |
| R | Chơi lại (màn hình thua) |

## Cơ chế chính

- Alien di chuyển theo đội hình, càng ít alien càng nhanh; chạm mép thì tụt xuống.
- Cứ mỗi 3 wave có **BOSS**; vượt wave 10 để **chiến thắng**, sau đó có thể chơi tiếp vô hạn.
- **UFO hồng** bay ngang cho điểm thưởng lớn, alien **raider** tách hàng lao xuống.
- **Power-up** rơi từ alien: `R` bắn nhanh, `S` khiên chắn đạn, `+` thêm mạng, `B` siêu bom.
- Kỷ lục điểm cao được lưu tự động vào `highscore.txt` (file sinh ra khi chạy, đã nằm trong `.gitignore`).

## Ghi chú

- Nếu không có thư mục `assets/kenney/`, game tự dùng sprite pixel vẽ bằng code.
- Âm thanh (nhạc + hiệu ứng) được tổng hợp bằng code và lưu vào `assets/*.wav`; thiếu file nào sẽ tự sinh bù.
- Đồ họa: pack **Space Shooter** bởi [Kenney](https://www.kenney.nl) — giấy phép CC0 (xem `assets/kenney/license.txt`).

## Test

```bash
python smoke_test.py
```

Test chạy headless (không cần cửa sổ, không cần thiết bị âm thanh).

## Cấu trúc

```
main.py          - điểm vào
game.py          - logic chính + vòng lặp game
sprites.py       - tàu, đạn, alien, boss, UFO, power-up, hạt nổ
menu.py          - các màn menu
assets.py        - tài nguyên: sprite + âm thanh tổng hợp
settings.py      - cấu hình toàn cục
smoke_test.py    - test nhanh không cần cửa sổ
assets/          - âm thanh .wav + sprite Kenney (CC0)
```
