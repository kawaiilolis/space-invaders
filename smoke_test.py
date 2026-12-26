# -*- coding: utf-8 -*-
"""Test nhanh: chay game voi driver gium de kiem tra loi logic (khong mo cua so that)."""

import os
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame
import game as G
import settings as S

g = G.Game()
print("Sprite external:", g.sprites["use_external"])
print("Am thanh:", "OK" if g.sounds else "Tat (khong co thiet bi)")

# --- Dieo huong menu + chon Bat dau ---
for key in (pygame.K_DOWN, pygame.K_UP, pygame.K_RETURN):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))
g.handle_events()
assert g.state == "playing", "Menu chon khong vao duoc game: " + g.state
print("Menu -> playing: OK")

# --- Chay 180 frame ---
for _ in range(180):
    g.handle_events()
    g.update(1 / 60)
    g.draw()
print("180 frame playing: OK (wave", g.wave, ", diem", g.score, ")")

# --- Wave boss ---
g.wave = 2
g.next_wave()  # wave 3 -> boss
assert g.boss is not None, "Wave 3 phai co boss"
for _ in range(120):
    g.update(1 / 60)
    g.draw()
print("Boss wave: OK (boss HP", g.boss.hp if g.boss else "dead", ")")

# --- Tat ca power-up ---
for kind in ("rapid", "shield", "life", "bomb"):
    g.apply_powerup(kind)
g.draw()
print("Power-ups: OK")

# --- Cac man hinh khac deu ve duoc ---
for st in ("paused", "controls", "gameover", "victory", "menu"):
    g.state = st
    g.draw()
print("Cac man hinh: OK")

# --- Chien dau that su: ban lien tuc 900 frame ---
g.start_game()
shots = 0
for _ in range(900):
    g.player.shoot_timer = 0.0
    if len(g.player_bullets) < 4:
        g.player_bullets.append(g.player.try_shoot())
        shots += 1
    g.update(1 / 60)
    g.draw()
    if g.state != "playing":
        break
print("900 frame chien dau: OK (ban", shots, "dan, wave", g.wave,
      ", trang thai", g.state, ", diem", g.score, ")")

# --- Alien cham duoi -> game over ---
g.start_game()
for a in g.aliens:
    a.rect.y = S.PLAYER_Y - 10
g.update(1 / 60)
assert g.state == "gameover", "Alien cham duoi phai game over"
print("Alien cham duoi -> gameover: OK")

# --- Rung man hinh phai tu tat sau vai giay (khong dong bang o menu) ---
g.start_game()
g.shake(1.0, 8)
g.game_over()
assert g.shake_t > 0
for _ in range(100):  # ~1.67s > 1.2s
    g.update(1 / 60)
assert g.shake_t == 0, "Shake phai tat sau khi thua"
g.goto_menu()
assert g.shake_t == 0 and g.flash_t == 0
g.draw()
print("Shake tu tat sau khi thua + menu yen tinh: OK")

pygame.quit()
print("SMOKE OK - tat ca test deu dat")
