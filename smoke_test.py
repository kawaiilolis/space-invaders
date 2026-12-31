# -*- coding: utf-8 -*-
"""Test nhanh: chạy game với driver giả lập để kiểm tra logic (không mở cửa sổ thật)."""

import os
import shutil
import sys
import tempfile
import time

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import pygame
import game as G
import settings as S
import sprites as SP

# Không đụng vào highscore.txt thật của người chơi khi chạy test
TEST_HS = os.path.join(tempfile.gettempdir(), "space_invaders_smoke_highscore.txt")
S.HIGHSCORE_FILE = TEST_HS
if os.path.exists(TEST_HS):
    os.remove(TEST_HS)

g = G.Game()
print("Sprite external:", g.sprites["use_external"])
print("Âm thanh:", "OK" if g.sounds else "Tắt (không có thiết bị)")

# --- Điều hướng menu + chọn Bắt đầu ---
for key in (pygame.K_DOWN, pygame.K_UP, pygame.K_RETURN):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))
g.handle_events()
assert g.state == "playing", "Menu chọn không vào được game: " + g.state
print("Menu -> playing: OK")

# --- Chạy 180 frame ---
for _ in range(180):
    g.handle_events()
    g.update(1 / 60)
    g.draw()
print("180 frame playing: OK (wave", g.wave, ", điểm", g.score, ")")

# --- Hồi chiêu bắn: try_shoot từ chối khi đang hồi ---
g.start_game()
b1 = g.player.try_shoot()
b2 = g.player.try_shoot()
assert b1 is not None and b2 is None, "try_shoot phải tôn trọng thời gian hồi"
print("Hồi chiêu bắn: OK")

# --- Wave boss ---
g.wave = 2
g.next_wave()  # wave 3 -> boss
assert g.boss is not None, "Wave 3 phải có boss"
assert g.boss.rect.top >= 54, "Boss không được đè lên chữ Wave trên HUD"
assert min(a.rect.top for a in g.aliens) > g.boss.rect.bottom + 24, \
    "Alien wave boss phải nằm dưới thanh máu boss"
for _ in range(120):
    g.update(1 / 60)
    g.draw()
print("Boss wave: OK (boss HP", g.boss.hp if g.boss else "dead", ")")

# --- Tất cả power-up + chữ bay (nhãn thông báo) ---
g.start_game()
expected = {"rapid": "BẮN NHANH!", "shield": "KHIÊN CHẮN ĐẠN!",
            "life": "+1 MẠNG!", "bomb": "SIÊU BOM!"}
for kind in expected:
    g.apply_powerup(kind)
    assert g.floaters[-1]["text"] == expected[kind], g.floaters[-1]["text"]
# Nhiều thông báo cùng lúc phải xếp chồng, không đè lên nhau
assert len(g.floaters) >= 4
ys = [f["y"] for f in g.floaters[-4:]]
assert len(set(ys)) == len(ys), "Chữ bay phải được xếp chồng dọc"
# Tàu sát mép trái/phải: nhãn không được tràn ra ngoài màn hình
g.player.fx = 0.0
g.add_floater("KHIÊN CHẮN ĐẠN!", 20, 820, S.CYAN)
g.player.fx = float(S.WIDTH - g.player.rect.width)
g.add_floater("KHIÊN CHẮN ĐẠN!", S.WIDTH - 20, 820, S.CYAN)
for _ in range(10):
    g.update(1 / 60)
g.draw()
# Chữ bay tự biến mất sau FLOATER_DURATION
for _ in range(int(S.FLOATER_DURATION * 60) + 10):
    g.update(1 / 60)
assert not g.floaters, "Chữ bay phải tự biến mất"
print("Power-up + chữ bay: OK")

# --- Nhãn chữ bay: nằm tách khỏi tàu, không phóng to làm nhoè chữ ---
g.start_game()
g.player.lives = 3
for kind in ("rapid", "shield", "bomb", "rapid"):
    g.apply_powerup(kind)
f = g.floaters[-1]
assert f["y"] <= g.player.rect.top - S.FLOATER_OFFSET_Y + 1, f["y"]
assert g.player.rect.top - (f["y"] + 30) >= 20, "Nhãn phải cách tàu/đường bắn một khoảng"
ys_new = sorted(x["y"] for x in g.floaters)
assert all(b - a >= S.FLOATER_STACK_GAP - 1 for a, b in zip(ys_new, ys_new[1:])), \
    f"Nhãn chồng nhau: {ys_new}"
label1 = g._floater_label(f["text"], f["color"])
g.draw()
assert g._floater_label(f["text"], f["color"]) is label1, "Nhãn phải được vẽ sẵn và dùng lại"
label_size = label1.get_size()
g.floaters[-1]["age"] = 0.01
g.draw()
assert label1.get_size() == label_size, "Nhãn không được đổi kích thước (không nhoè chữ)"
print("Nhãn chữ bay sắc nét, tách khỏi tàu: OK")

# --- Đủ mạng tối đa: không rơi power-up mạng nữa, nhặt mạng báo "đầy" ---
g.start_game()
g.player.lives = S.MAX_LIVES
g.powerups.clear()
for _ in range(200):
    g.drop_powerup((100, 100))
assert all(p.kind != "life" for p in g.powerups), "Đủ mạng tối đa thì không nên rơi mạng"
g.powerups.clear()
g.apply_powerup("life")
assert g.player.lives == S.MAX_LIVES and g.floaters[-1]["text"] == "MẠNG ĐÃ ĐẦY!"
print("Power-up mạng khi đủ mạng: OK")

# --- Khiên đỡ 1 phát; 2 viên đạn cùng lúc không trừ thêm mạng ---
g.start_game()
g.player.lives = 3
g.apply_powerup("shield")
g.aliens.clear()
g.boss = None
g.alien_bullets.clear()
for _ in range(2):
    g.alien_bullets.append(SP.Bullet(
        g.player.rect.centerx, g.player.rect.centery, 0, 0, S.YELLOW,
        w=S.ALIEN_BULLET_W, h=S.ALIEN_BULLET_H))
g.update(1 / 60)
assert g.player.lives == 3, "Khiên đỡ phải giữ nguyên mạng"
assert not g.player.shield_active and g.player.invincible_timer > 0
assert g.floaters and g.floaters[-1]["text"] == "KHIÊN CHẶN!"
print("Khiên đỡ đạn + bất tử ngắn: OK")

# --- Đạn người chơi dùng khung hình laser khi có asset Kenney ---
g.start_game()
b = g.player.try_shoot()
if g.sprites["use_external"]:
    assert b.frames and len(b.frames) == 16, "Đạn người chơi phải dùng khung hình laser"
    assert b.rect.width == S.PLAYER_BULLET_W
print("Đạn laser người chơi: OK")

# --- Nhạc nền được nạp và phát thật (play / pause / resume / stop) ---
g.start_game()
assert g.music_path and pygame.mixer.music.get_busy(), "Nhạc nền chưa được nạp/phát"
g.pause_game()
assert not pygame.mixer.music.get_busy(), "Nhạc phải tạm dừng khi pause"
g.resume_game()
assert pygame.mixer.music.get_busy(), "Nhạc phải chạy lại khi tiếp tục"
g.game_over()
assert not pygame.mixer.music.get_busy(), "Nhạc phải dừng khi thua"
print("Nhạc nền play/pause/resume/stop: OK")

# --- Power-up / UFO di chuyển đúng tốc độ (không bị cắt phần lẻ) ---
pu = SP.PowerUp(100, 0, "rapid")
y0 = pu.rect.y
for _ in range(60):
    pu.update(1 / 60)
assert abs((pu.rect.y - y0) - S.POWERUP_FALL_SPEED) <= 2, pu.rect.y - y0
ufo = SP.UFO(None)
start_x = ufo.fx
for _ in range(60):
    ufo.update(1 / 60)
assert abs(abs(ufo.fx - start_x) - ufo.speed) <= 2, ufo.fx - start_x
print("Tốc độ power-up/UFO: OK")

# --- Các màn hình khác đều vẽ được ---
for st in ("paused", "controls", "gameover", "victory", "menu"):
    g.state = st
    g.draw()
print("Các màn hình: OK")

# --- Chiến đấu thật sự: bắn liên tục 900 frame ---
g.start_game()
shots = 0
for _ in range(900):
    g.player.shoot_timer = 0.0
    if len(g.player_bullets) < 4:
        b = g.player.try_shoot()
        if b:
            g.player_bullets.append(b)
            shots += 1
    g.update(1 / 60)
    g.draw()
    if g.state != "playing":
        break
print("900 frame chiến đấu: OK (bắn", shots, "đạn, wave", g.wave,
      ", trạng thái", g.state, ", điểm", g.score, ")")

# --- Alien chạm đáy -> game over ---
g.start_game()
for a in g.aliens:
    a.rect.y = S.PLAYER_Y - 10
g.update(1 / 60)
assert g.state == "gameover", "Alien chạm đáy phải game over"
print("Alien chạm đáy -> gameover: OK")

# --- Rung màn hình phải tự tắt sau vài giây (không đóng băng ở menu) ---
g.start_game()
g.shake(1.0, 8)
g.game_over()
assert g.shake_t > 0
for _ in range(100):  # ~1.67s > 1.2s
    g.update(1 / 60)
assert g.shake_t == 0, "Shake phải tắt sau khi thua"
g.goto_menu()
assert g.shake_t == 0 and g.flash_t == 0
g.draw()
print("Shake tự tắt sau khi thua + menu yên tĩnh: OK")

# --- Chiến thắng đúng 1 lần ở wave 10; chơi tiếp vô hạn không lặp lại màn thắng ---
g.start_game()
g.wave = S.WAVE_VICTORY
g.aliens = []
g.boss = None
g.wave_delay = 0.0
g.update(1 / 60)
assert g.state == "victory", "Wave 10 xong phải hiện chiến thắng"
g.continue_endless()
assert g.state == "playing" and g.wave == S.WAVE_VICTORY + 1
g.aliens = []
g.boss = None
g.update(1 / 60)
assert g.state == "playing" and g.wave_delay > 0, "Wave 11 xong không được hiện chiến thắng lại"
print("Chiến thắng 1 lần + endless: OK")

# --- Lưu kỷ lục khi thoát ra menu / khi thoát game ---
g.start_game()
g.add_score(12345)
g.goto_menu()
with open(TEST_HS, "r", encoding="utf-8") as f:
    saved = int(f.read().strip())
assert saved == 12345, f"Kỷ lục chưa được lưu: {saved}"
g2 = G.Game()
assert g2.high_score >= 12345, "Không đọc lại được kỷ lục đã lưu"
print("Lưu/đọc kỷ lục: OK")

# --- Tắt/bật âm thanh + toàn màn hình không lỗi ---
g2.toggle_mute()
g2.toggle_mute()
g2.toggle_fullscreen()
g2.toggle_fullscreen()
g2.draw()
assert g2.state == "menu"
print("Mute + fullscreen: OK")

# --- Font hiển thị được tiếng Việt có dấu ---
for text in ("Điểm: 123", "Kỷ lục: 456", "CHIẾN THẮNG!", "BẮN NHANH!"):
    surf = g2.font.render(text, True, S.WHITE)
    assert surf.get_width() > 0
print("Font tiếng Việt: OK")

# --- Thiếu 1 file âm thanh: chỉ tổng hợp bù đúng file đó ---
import assets as A
old_assets_dir = A.ASSETS_DIR
tmp_audio = tempfile.mkdtemp(prefix="si_audio_")
try:
    A.ASSETS_DIR = tmp_audio
    paths = A.ensure_audio_files()
    assert all(os.path.exists(p) and os.path.getsize(p) > 0 for p in paths.values())
    mt = {n: os.path.getmtime(p) for n, p in paths.items()}
    os.remove(paths["select"])
    time.sleep(0.05)
    paths2 = A.ensure_audio_files()
    assert os.path.exists(paths2["select"]) and os.path.getsize(paths2["select"]) > 0
    assert os.path.getmtime(paths2["select"]) > mt["select"]
    for n in paths2:
        if n != "select":
            assert os.path.getmtime(paths2[n]) == mt[n], f"Không được sinh lại {n}"
finally:
    A.ASSETS_DIR = old_assets_dir
    shutil.rmtree(tmp_audio, ignore_errors=True)
print("Chỉ sinh bù file âm thanh bị thiếu: OK")

# --- Không có sprite Kenney: tự chuyển sang sprite pixel vẽ bằng code ---
old_ext_dir = A.EXTERNAL_DIR
old_sprite_cache = A._SPRITE_CACHE
try:
    A.EXTERNAL_DIR = old_ext_dir + "_khong_ton_tai"
    A._SPRITE_CACHE = None
    g3 = G.Game()
    assert not g3.sprites["use_external"], "Thiếu Kenney phải dùng sprite pixel dự phòng"
    g3.start_game()
    b = g3.player.try_shoot()
    assert b is not None and b.frames is None
    g3.player_bullets.append(b)
    for _ in range(20):
        g3.update(1 / 60)
        g3.draw()
    g3.wave = 2
    g3.next_wave()          # wave 3: boss
    g3.apply_powerup("bomb")
    g3.apply_powerup("shield")
    for _ in range(20):
        g3.update(1 / 60)
        g3.draw()
    for st in ("paused", "controls", "gameover", "victory", "menu"):
        g3.state = st
        g3.draw()
finally:
    A.EXTERNAL_DIR = old_ext_dir
    A._SPRITE_CACHE = old_sprite_cache
print("Fallback sprite pixel: OK")

pygame.quit()
if os.path.exists(TEST_HS):
    os.remove(TEST_HS)
print("SMOKE OK - tất cả test đều đạt")
