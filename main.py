# -*- coding: utf-8 -*-
"""
Space Invaders - ban cai tien (lay cam gon tu Chicken Invaders).

Chay game:
    python main.py

Cac file:
    main.py      - diem vao
    game.py      - logic chinh + vong lap game
    sprites.py   - tau, dan, alien, boss, UFO, power-up, hat no
    menu.py      - cac man menu
    assets.py    - tai nguyen: sprite (Kenney CC0 hoac pixel tu ve) + am thanh tong hop
    settings.py  - cau hinh toan cuc

Neu khong co thu muc assets/kenney, game tu dong dung sprite pixel ve bang code.
"""

from game import Game


def main():
    Game().run()


if __name__ == "__main__":
    main()
