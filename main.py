# -*- coding: utf-8 -*-
"""
Space Invaders - bản cải tiến (lấy cảm hứng từ Chicken Invaders).

Chạy game:
    python main.py

Các file:
    main.py      - điểm vào
    game.py      - logic chính + vòng lặp game
    sprites.py   - tàu, đạn, alien, boss, UFO, power-up, hạt nổ
    menu.py      - các màn menu
    assets.py    - tài nguyên: sprite (Kenney CC0 hoặc pixel tự vẽ) + âm thanh tổng hợp
    settings.py  - cấu hình toàn cục

Nếu không có thư mục assets/kenney, game tự động dùng sprite pixel vẽ bằng code.
Xem thêm README.md để biết điều khiển và cách chạy test.
"""

from game import Game


def main():
    Game().run()


if __name__ == "__main__":
    main()
