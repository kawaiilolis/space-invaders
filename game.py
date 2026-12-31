# -*- coding: utf-8 -*-
"""
Logic chính của game Space Invaders.

Cấu trúc:
- GameState: menu -> playing <-> paused, gameover, victory, controls
- Wave vô hạn, cứ mỗi BOSS_EVERY wave có boss
- Alien di chuyển theo đội hình, đổi hướng và tụt xuống khi chạm mép;
  tốc độ tăng dần khi càng ít alien sống sót
- Raider: alien tách khỏi đội hình lao xuống tấn công người chơi
- UFO bonus, power-up, hạt nổ, rung màn hình, nhạc + hiệu ứng âm thanh
"""

import math
import os
import random

import pygame

import assets
import menu as M
import settings as S
import sprites as SP


class Game:
    def __init__(self):
        pygame.init()
        self.screen = None
        self.fullscreen = False
        self._set_mode()
        pygame.display.set_caption("Space Invaders")
        self.world = pygame.Surface((S.WIDTH, S.HEIGHT))
        self.clock = pygame.time.Clock()

        self.font_small = assets.get_font(24)
        self.font = assets.get_font(36)
        self.font_floater = assets.get_font(30, bold=True)
        self.font_big = assets.get_font(72)
        self.font_title = assets.get_font(110)

        self.sprites = assets.build_sprites()
        self.sounds, self.music_path = assets.load_audio()
        self.muted = False

        self.starfield = SP.Starfield()
        self.high_score = self._load_high_score()

        self.running = True
        self.state = "menu"
        self.time = 0.0

        self.main_menu = M.Menu("SPACE INVADERS", ["Bắt đầu chơi", "Hướng dẫn", "Thoát"])
        self.pause_menu = M.Menu("TẠM DỪNG", ["Tiếp tục", "Chơi lại", "Menu chính", "Thoát game"])
        self.over_menu = M.Menu("GAME OVER", ["Chơi lại", "Menu chính"])
        self.win_menu = M.Menu("CHIẾN THẮNG!", ["Tiếp tục (vô hạn)", "Menu chính"])

        self._floater_cache = {}    # (chữ, màu) -> nhãn đã vẽ sẵn (giữ chữ sắc nét)
        self.reset_world()

    # ------------------------------------------------------------------
    # Cửa sổ / hiển thị
    # ------------------------------------------------------------------

    def _set_mode(self):
        """Đặt chế độ hiển thị: cửa sổ kéo giãn được, F11 bật/tắt toàn màn hình."""
        flags = pygame.SCALED | pygame.RESIZABLE
        if self.fullscreen:
            flags |= pygame.FULLSCREEN
        try:
            self.screen = pygame.display.set_mode((S.WIDTH, S.HEIGHT), flags, vsync=1)
        except (pygame.error, TypeError):
            try:
                self.screen = pygame.display.set_mode((S.WIDTH, S.HEIGHT), flags)
            except pygame.error:
                self.screen = pygame.display.set_mode(
                    (S.WIDTH, S.HEIGHT),
                    pygame.FULLSCREEN if self.fullscreen else 0)

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self._set_mode()
        pygame.display.set_caption("Space Invaders")

    # ------------------------------------------------------------------
    # Hỗ trợ lưu trữ
    # ------------------------------------------------------------------

    @property
    def hs_path(self):
        base = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(base, S.HIGHSCORE_FILE)

    def _load_high_score(self):
        try:
            with open(self.hs_path, "r", encoding="utf-8") as f:
                return int(f.read().strip() or 0)
        except Exception:
            return 0

    def _save_high_score(self):
        try:
            with open(self.hs_path, "w", encoding="utf-8") as f:
                f.write(str(self.high_score))
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Âm thanh
    # ------------------------------------------------------------------

    def play(self, name):
        if self.muted or not self.sounds:
            return
        try:
            self.sounds[name].play()
        except Exception:
            pass

    def _play_music(self):
        # Luôn phát nhạc (kể cả khi đang tắt tiếng, âm lượng 0) để khi bật lại
        # âm thanh giữa chừng thì nhạc vẫn có sẵn.
        if not self.music_path:
            return
        try:
            pygame.mixer.music.play(-1)
            pygame.mixer.music.set_volume(0.0 if self.muted else 0.5)
        except Exception:
            pass

    def _stop_music(self):
        if not self.music_path:
            return
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass

    def toggle_mute(self):
        self.muted = not self.muted
        vol = 0.0 if self.muted else 1.0
        try:
            if self.sounds:
                for snd in self.sounds.values():
                    snd.set_volume(vol)
            if self.music_path:
                pygame.mixer.music.set_volume(0.0 if self.muted else 0.5)
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Khởi tạo / reset thế giới game
    # ------------------------------------------------------------------

    def reset_world(self):
        self.player = SP.Player(
            self.sprites["player"],
            self.sprites["player_small"],
            shield_frames=self.sprites["shield"],
            laser_frames=self.sprites.get("laser_player"),
        )
        self.player_bullets = []
        self.alien_bullets = []
        self.aliens = []
        self.particles = []
        self.explosions = []
        self.powerups = []
        self.floaters = []          # chữ bay (điểm, tên power-up...)
        self.boss = None
        self.ufo = None
        self.wave = 0
        self.total_aliens = 0
        self.score = 0
        self.alien_dir = 1
        self.alien_acc = 0.0
        self.alien_frame_t = 0.0
        self.alien_frame = 0
        self.shoot_timer = 1.2
        self.raider_timer = random.uniform(5.0, 9.0)
        self.ufo_timer = random.uniform(12.0, 20.0)
        self.wave_delay = 0.0
        self.wave_banner_t = 0.0
        self.wave_banner_text = ""
        self.shake_t = 0.0
        self.shake_dur = 1.0
        self.shake_mag = 0.0
        self.flash_t = 0.0

    def start_game(self):
        self.reset_world()
        self.next_wave()
        self.state = "playing"
        self._play_music()

    def next_wave(self):
        self.wave += 1
        self.aliens = []
        self.ufo = None
        self.player_bullets.clear()
        self.alien_bullets.clear()
        self.alien_dir = 1
        self.alien_acc = 0.0
        self.shoot_timer = 1.2

        is_boss = self.wave % S.BOSS_EVERY == 0
        rows = 2 if is_boss else min(5 + (self.wave - 1) // 3, 6)
        if is_boss:
            self.boss = SP.Boss(self.wave, self.sprites["boss"])
            self.wave_banner_text = "CẢNH BÁO: BOSS!"
        else:
            self.boss = None
            self.wave_banner_text = f"WAVE {self.wave}"

        total_w = S.ALIEN_COLS * S.ALIEN_W + (S.ALIEN_COLS - 1) * S.ALIEN_GAP_X
        start_x = (S.WIDTH - total_w) // 2
        # Wave boss: boss chiếm y 64..196 + thanh máu tới ~212 -> đẩy alien xuống dưới
        top = S.ALIEN_TOP + (140 if is_boss else 0)
        for r in range(rows):
            for c in range(S.ALIEN_COLS):
                type_idx = 0 if r == 0 else (1 if r <= 2 else 2)
                x = start_x + c * (S.ALIEN_W + S.ALIEN_GAP_X)
                y = top + r * (S.ALIEN_H + S.ALIEN_GAP_Y)
                self.aliens.append(SP.Alien(x, y, type_idx))

        self.total_aliens = len(self.aliens)
        self.wave_banner_t = 2.0

    def goto_menu(self):
        self._save_high_score()
        self.state = "menu"
        self.main_menu.index = 0
        self.shake_t = 0.0   # về menu là màn hình yên tĩnh
        self.flash_t = 0.0
        self._stop_music()

    def pause_game(self):
        if self.state != "playing":
            return
        self.state = "paused"
        self.pause_menu.index = 0
        try:
            if self.music_path:
                pygame.mixer.music.pause()
        except Exception:
            pass

    def resume_game(self):
        if self.state != "paused":
            return
        self.state = "playing"
        try:
            if self.music_path:
                pygame.mixer.music.unpause()
        except Exception:
            pass

    def continue_endless(self):
        self.state = "playing"
        self.wave_delay = 0.0
        self.next_wave()
        self._play_music()

    # ------------------------------------------------------------------
    # Xử lý sự kiện
    # ------------------------------------------------------------------

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                continue
            if event.type != pygame.KEYDOWN:
                continue

            key = event.key
            if key == pygame.K_m:
                self.toggle_mute()
            elif key == pygame.K_F11:
                self.toggle_fullscreen()

            if self.state == "menu":
                kind, idx = self.main_menu.handle_event(event)
                if kind:
                    self.play("select")
                if kind == "select":
                    if idx == 0:
                        self.start_game()
                    elif idx == 1:
                        self.state = "controls"
                    else:
                        self.running = False

            elif self.state == "controls":
                if key in (pygame.K_ESCAPE, pygame.K_RETURN):
                    self.state = "menu"

            elif self.state == "playing":
                if key in (pygame.K_p, pygame.K_ESCAPE):
                    self.pause_game()

            elif self.state == "paused":
                kind, idx = self.pause_menu.handle_event(event)
                if kind == "select":
                    self.play("select")
                    if idx == 0:
                        self.resume_game()
                    elif idx == 1:
                        self.start_game()
                    elif idx == 2:
                        self.goto_menu()
                    else:
                        self.running = False
                elif kind == "move":
                    self.play("select")
                elif kind == "back" or key == pygame.K_p:
                    self.resume_game()

            elif self.state == "gameover":
                if key == pygame.K_r:
                    self.start_game()
                else:
                    kind, idx = self.over_menu.handle_event(event)
                    if kind:
                        self.play("select")
                    if kind == "select":
                        if idx == 0:
                            self.start_game()
                        else:
                            self.goto_menu()
                    elif kind == "back":
                        self.goto_menu()

            elif self.state == "victory":
                kind, idx = self.win_menu.handle_event(event)
                if kind:
                    self.play("select")
                if kind == "select":
                    if idx == 0:
                        self.continue_endless()
                    else:
                        self.goto_menu()
                elif kind == "back":
                    self.goto_menu()

    # ------------------------------------------------------------------
    # Cập nhật logic
    # ------------------------------------------------------------------

    def update(self, dt):
        self.time += dt
        self.starfield.update(dt)

        # Đồng hồ hiệu ứng ở TẤT CẢ trạng thái.
        # (Nếu để sau dòng return dưới đây thì shake_t bị đóng băng
        #  khi thua -> màn hình rung liên tục cả ở menu.)
        self.wave_banner_t = max(0.0, self.wave_banner_t - dt)
        self.flash_t = max(0.0, self.flash_t - dt)
        self.shake_t = max(0.0, self.shake_t - dt)

        if self.state != "playing":
            return

        # Đếm ngược giữa 2 wave
        if self.wave_delay > 0:
            self.wave_delay -= dt
            if self.wave_delay <= 0:
                self.next_wave()

        keys = pygame.key.get_pressed()
        self.player.update(dt, keys)

        # Giữ Space để bắn liên tục
        if keys[pygame.K_SPACE] and self.player.can_shoot() and len(self.player_bullets) < 4:
            bullet = self.player.try_shoot()
            if bullet:
                self.player_bullets.append(bullet)
                self.play("laser")

        # Hoạt ảnh alien (đổi khung 0.4s)
        self.alien_frame_t += dt
        if self.alien_frame_t >= 0.4:
            self.alien_frame_t = 0.0
            self.alien_frame = 1 - self.alien_frame

        self.update_formation(dt)
        if self.state != "playing":     # alien chạm đáy -> game over
            return
        self.update_raiders(dt)
        self.update_formation_shooting(dt)
        self.update_boss(dt)
        self.update_ufo(dt)

        # Đạn
        for b in self.player_bullets:
            b.update(dt)
        self.player_bullets = [b for b in self.player_bullets if b.active]
        for b in self.alien_bullets:
            b.update(dt)
        self.alien_bullets = [b for b in self.alien_bullets if b.active]

        # Power-up / hạt nổ / hoạt ảnh nổ / chữ bay
        for pu in self.powerups:
            pu.update(dt)
        self.powerups = [pu for pu in self.powerups if pu.active]
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.alive]
        for e in self.explosions:
            e.update(dt)
        self.explosions = [e for e in self.explosions if not e.done]
        for f in self.floaters:
            f["age"] += dt
            f["t"] -= dt
            # Bay lên chậm dần
            ease = 0.35 + 0.65 * max(0.0, f["t"] / f["dur"])
            f["y"] += f["vy"] * ease * dt
        self.floaters = [f for f in self.floaters if f["t"] > 0]

        self.handle_collisions()
        if self.state == "playing":
            self.check_wave_clear()

    def update_formation(self, dt):
        """Đội hình alien đi ngang, chạm mép thì đổi hướng và tụt xuống 40px."""
        alive = [a for a in self.aliens if a.alive and not a.raider]
        if not alive:
            return

        # Tốc độ tăng khi càng ít alien sống sót và khi alien xuống thấp
        killed = 1.0 - len(alive) / max(1, self.total_aliens)
        speed = S.ALIEN_BASE_SPEED * (1.0 + 0.12 * (self.wave - 1)) * (1.0 + 2.4 * killed)
        lowest = max(a.rect.bottom for a in alive)
        if lowest > int(S.HEIGHT * 0.62):
            speed *= 1.6

        # Alien xuống đến đáy người chơi -> thua
        if lowest >= S.PLAYER_Y:
            self.game_over()
            return

        dx = self.alien_dir * speed * dt
        self.alien_acc += dx
        step = int(self.alien_acc)
        self.alien_acc -= step

        hit_edge = False
        for a in alive:
            if a.rect.left + step <= 0 or a.rect.right + step >= S.WIDTH:
                hit_edge = True
                break

        if hit_edge:
            self.alien_dir *= -1
            self.alien_acc = 0.0
            for a in alive:
                a.rect.y += S.ALIEN_DROP
                a.fy = float(a.rect.y)
        elif step != 0:
            for a in alive:
                a.rect.x += step

    def _raider_vx(self, raider):
        vx = (self.player.rect.centerx - raider.rect.centerx) * 0.9
        return max(-150, min(150, vx))

    def update_raiders(self, dt):
        """Thỉnh thoảng có alien tách đội hình lao xuống tấn công người chơi."""
        self.raider_timer -= dt
        if self.raider_timer <= 0:
            self.raider_timer = random.uniform(6.0, 11.0)
            if self.wave >= 2:
                candidates = [a for a in self.aliens
                              if a.alive and not a.raider and a.rect.bottom < S.HEIGHT * 0.55]
                if candidates:
                    r = random.choice(candidates)
                    r.raider = True
                    r.fx = float(r.rect.x)
                    r.fy = float(r.rect.y)

        for a in self.aliens:
            if not (a.alive and a.raider):
                continue
            a.fx += self._raider_vx(a) * dt
            a.fy += (170 + self.wave * 12) * dt
            a.rect.x = int(a.fx)
            a.rect.y = int(a.fy)

            # Bắn xuống
            a.shoot_cd -= dt
            if a.shoot_cd <= 0 and 0 < a.rect.centery < S.HEIGHT - 100:
                a.shoot_cd = random.uniform(0.7, 1.4)
                vx = max(-90, min(90, (self.player.rect.centerx - a.rect.centerx) * 0.25))
                self.alien_bullets.append(SP.Bullet(
                    a.rect.centerx - S.ALIEN_BULLET_W // 2, a.rect.bottom,
                    vx, S.ALIEN_BULLET_SPEED, S.YELLOW,
                    w=S.ALIEN_BULLET_W, h=S.ALIEN_BULLET_H,
                    frames=self.sprites["laser_enemy"]))
                self.play("alien_laser")

            # Chạm đáy màn hình -> biến mất (không tính điểm)
            if a.rect.top > S.HEIGHT:
                a.alive = False

    def update_formation_shooting(self, dt):
        """Alien ở dưới đội hình tự nhiên bắn xuống."""
        self.shoot_timer -= dt
        if self.shoot_timer > 0:
            return
        self.shoot_timer = max(0.35, 1.15 - self.wave * 0.06) * random.uniform(0.7, 1.4)

        max_bullets = S.MAX_ALIEN_BULLETS + self.wave // 3
        if len(self.alien_bullets) >= max_bullets:
            return
        alive = [a for a in self.aliens if a.alive and not a.raider]
        if not alive:
            return
        lowest = max(a.rect.bottom for a in alive)
        candidates = [a for a in alive if a.rect.bottom >= lowest - 90]
        shooter = random.choice(candidates)
        self.alien_bullets.append(SP.Bullet(
            shooter.rect.centerx - S.ALIEN_BULLET_W // 2, shooter.rect.bottom,
            0, S.ALIEN_BULLET_SPEED, S.YELLOW,
            w=S.ALIEN_BULLET_W, h=S.ALIEN_BULLET_H,
            frames=self.sprites["laser_enemy"]))
        self.play("alien_laser")

    def update_boss(self, dt):
        if not self.boss:
            return
        self.boss.update(dt)
        for vx in self.boss.update_shoot(dt):
            if len(self.alien_bullets) >= S.MAX_ALIEN_BULLETS + 4:
                break
            self.alien_bullets.append(SP.Bullet(
                self.boss.rect.centerx - S.ALIEN_BULLET_W // 2,
                self.boss.rect.bottom,
                vx, int(S.ALIEN_BULLET_SPEED * 1.15), (255, 130, 60),
                w=S.ALIEN_BULLET_W, h=S.ALIEN_BULLET_H,
                frames=self.sprites["laser_enemy"]))
            self.play("alien_laser")

    def update_ufo(self, dt):
        self.ufo_timer -= dt
        if self.ufo_timer <= 0 and self.ufo is None:
            if self.boss is None:
                self.ufo_timer = random.uniform(14.0, 24.0)
                self.ufo = SP.UFO(self.sprites["ufo"])
            else:
                self.ufo_timer = 2.0  # nhường sân cho boss, thử lại sau
        if self.ufo:
            self.ufo.update(dt)
            if self.ufo.done:
                self.ufo = None

    # ------------------------------------------------------------------
    # Va chạm
    # ------------------------------------------------------------------

    def add_score(self, pts):
        self.score += pts
        if self.score > self.high_score:
            self.high_score = self.score

    def shake(self, dur, mag):
        if dur >= self.shake_t:
            self.shake_t = dur
            self.shake_dur = dur
            self.shake_mag = mag

    def add_floater(self, text, x, y, color, dur=None):
        """Thêm một dòng chữ bay lên từ vị trí (x, y)."""
        dur = dur if dur is not None else S.FLOATER_DURATION
        x = float(x)
        y = float(y)
        # Xếp chồng theo chiều dọc nếu nhiều thông báo xuất hiện cùng lúc/gần nhau
        gap = S.FLOATER_STACK_GAP
        for f in self.floaters:          # danh sách theo thứ tự cũ -> mới
            if (f["age"] < 0.7 and abs(f["x"] - x) < 200
                    and abs(f["y"] - y) < gap + 8):
                y = min(y, f["y"] - gap)
        self.floaters.append({"text": text, "x": x, "y": y,
                              "vy": -60.0, "t": dur, "dur": dur, "age": 0.0,
                              "color": color})

    def explode(self, x, y, color, size=96, count=14, speed=260):
        SP.spawn_explosion(self.particles, self.explosions, x, y, color,
                           self.sprites["fire"], size=size, count=count, speed=speed)

    def drop_powerup(self, pos):
        r = random.random()
        if r < 0.35:
            kind = "rapid"
        elif r < 0.65:
            kind = "shield"
        elif r < 0.85:
            kind = "bomb"
        elif self.player.lives < S.MAX_LIVES:
            kind = "life"
        else:
            kind = "rapid"     # đã đủ mạng tối đa -> đổi sang bắn nhanh
        self.powerups.append(SP.PowerUp(
            pos[0], pos[1], kind, image=self.sprites["pu_" + kind]))

    def kill_alien(self, alien, drop=True, scored=True):
        alien.alive = False
        if scored:
            pts = alien.points * (2 if alien.raider else 1)
            self.add_score(pts)
        color = self.sprites["alien_colors"][alien.type]
        self.explode(*alien.rect.center, color=color, count=12)
        self.play("explosion")
        self.shake(0.12, 3)
        if drop and not alien.raider and random.random() < S.POWERUP_CHANCE:
            self.drop_powerup(alien.rect.center)

    def kill_boss(self):
        boss = self.boss
        self.add_score(S.BOSS_SCORE)
        cx, cy = boss.rect.center
        self.explode(cx, cy, (255, 90, 90), size=200, count=40, speed=420)
        self.explode(cx, cy, S.YELLOW, size=140, count=24, speed=320)
        self.play("big_explosion")
        self.shake(0.5, 14)
        self.add_floater(f"+{S.BOSS_SCORE}", cx, cy, S.YELLOW)
        self.drop_powerup((cx - 70, cy))
        self.drop_powerup((cx + 70, cy))
        self.boss = None

    def apply_powerup(self, kind):
        p = self.player
        text = SP.POWERUP_NAMES[kind]
        if kind == "rapid":
            p.rapid_timer = S.RAPID_DURATION
        elif kind == "shield":
            p.shield_timer = S.SHIELD_DURATION
        elif kind == "life":
            if p.lives < S.MAX_LIVES:
                p.lives += 1
            else:
                text = "MẠNG ĐÃ ĐẦY!"
        elif kind == "bomb":
            self.flash_t = 0.3
            self.alien_bullets.clear()
            for a in list(self.aliens):
                if a.alive:
                    self.kill_alien(a, drop=False)
            if self.boss:
                self.boss.hp -= S.BOMB_DAMAGE_BOSS
                self.explode(self.boss.rect.centerx, self.boss.rect.centery,
                             (255, 150, 100), size=120, count=16)
                if self.boss.hp <= 0:
                    self.kill_boss()
            self.shake(0.3, 8)
        self.play("powerup")
        self.add_floater(text, p.rect.centerx,
                         p.rect.top - S.FLOATER_OFFSET_Y, SP.POWERUP_COLORS[kind])

    def player_hit(self):
        p = self.player
        if p.invincible_timer > 0:
            return
        if p.hit():
            # Khiên chặn đạn (bất tử ngắn để đạn bắn cùng lúc không trúng tiếp)
            p.invincible_timer = max(p.invincible_timer, S.SHIELD_BREAK_GRACE)
            self.explode(p.rect.centerx, p.rect.centery, S.BLUE, size=120, count=18)
            self.play("explosion")
            self.shake(0.2, 6)
            self.add_floater("KHIÊN CHẶN!", p.rect.centerx,
                             p.rect.top - S.FLOATER_OFFSET_Y, S.CYAN)
            return

        self.play("player_hit")
        self.explode(p.rect.centerx, p.rect.centery, S.GREEN, size=140, count=26)
        self.shake(0.35, 10)
        if p.lives <= 0:
            self.game_over()
        else:
            p.reset_position()
            p.invincible_timer = 2.0
            self.alien_bullets.clear()

    def game_over(self):
        if self.state != "playing":
            return
        self.state = "gameover"
        self.shake(1.2, 9)  # rung màn hình vài giây khi thua, rồi tự dừng lại
        self.over_menu.subtitle = f"Điểm: {self.score}   |   Kỷ lục: {self.high_score}"
        self.over_menu.index = 0
        self._save_high_score()
        self._stop_music()
        self.play("big_explosion")

    def victory(self):
        self.state = "victory"
        self.win_menu.subtitle = f"Điểm: {self.score}   |   Kỷ lục: {self.high_score}"
        self.win_menu.index = 0
        self._save_high_score()
        self._stop_music()

    def handle_collisions(self):
        p = self.player

        # --- Đạn người chơi -> alien / boss / UFO ---
        for b in self.player_bullets:
            if not b.active:
                continue
            hit = False
            for a in self.aliens:
                if a.alive and b.rect.colliderect(a.rect):
                    b.active = False
                    hit = True
                    self.kill_alien(a)
                    break
            if hit:
                continue
            if self.boss and b.rect.colliderect(self.boss.rect):
                b.active = False
                self.boss.hp -= b.damage
                self.explode(b.rect.centerx, b.rect.top, (255, 150, 100),
                             size=48, count=6, speed=160)
                if self.boss.hp <= 0:
                    self.kill_boss()
                continue
            if self.ufo and b.rect.colliderect(self.ufo.rect):
                b.active = False
                pts = random.randint(S.UFO_SCORE_MIN, S.UFO_SCORE_MAX)
                self.add_score(pts)
                self.add_floater(f"+{pts}", self.ufo.rect.centerx,
                                 self.ufo.rect.centery, S.PINK)
                self.explode(self.ufo.rect.centerx, self.ufo.rect.centery,
                             S.PINK, size=130, count=24, speed=340)
                self.play("big_explosion")
                self.shake(0.2, 5)
                self.ufo = None
        self.player_bullets = [b for b in self.player_bullets if b.active]

        # --- Đạn alien -> người chơi ---
        for b in self.alien_bullets:
            if b.active and b.rect.colliderect(p.rect):
                b.active = False
                self.player_hit()
                if self.state != "playing":
                    return
        self.alien_bullets = [b for b in self.alien_bullets if b.active]

        # --- Alien chạm người chơi -> thua ngay ---
        for a in self.aliens:
            if a.alive and a.rect.colliderect(p.rect):
                self.game_over()
                return

        # --- Người chơi nhặt power-up ---
        for pu in self.powerups:
            if pu.active and pu.rect.colliderect(p.rect):
                pu.active = False
                self.apply_powerup(pu.kind)
        self.powerups = [pu for pu in self.powerups if pu.active]

    def check_wave_clear(self):
        if self.wave_delay > 0:
            return
        if any(a.alive for a in self.aliens) or self.boss:
            return
        # Chỉ hiện màn hình chiến thắng đúng lần đầu hoàn thành wave 10;
        # chế độ vô hạn sau đó tiếp tục bình thường.
        if self.wave == S.WAVE_VICTORY:
            self.victory()
        else:
            self.wave_delay = 1.6

    # ------------------------------------------------------------------
    # Vẽ
    # ------------------------------------------------------------------

    def draw(self):
        t = self.time

        # 1) Vẽ thế giới (có thể bị rung) vào surface riêng
        self.world.fill(S.BLACK)
        self.starfield.draw(self.world)
        if self.state in ("playing", "paused", "gameover", "victory"):
            self.draw_world(self.world)
        elif self.state == "menu":
            self.draw_menu_deco(self.world)     # màn hướng dẫn để nền sao trống cho dễ đọc

        # 2) Độ rung màn hình
        ox = oy = 0
        if self.shake_t > 0:
            k = self.shake_t / max(0.01, self.shake_dur)
            ox = int(random.uniform(-1, 1) * self.shake_mag * k)
            oy = int(random.uniform(-1, 1) * self.shake_mag * k)

        self.screen.fill(S.BLACK)
        self.screen.blit(self.world, (ox, oy))

        # 3) HUD + các màn phủ
        if self.state in ("playing", "paused", "gameover", "victory"):
            self.draw_hud()

        if self.state == "menu":
            self.main_menu.draw(self.screen, self.font_title, self.font_big,
                                self.font_small, t, show_back=False)
        elif self.state == "controls":
            self.draw_controls()
        elif self.state == "paused":
            self._dim(140)
            self.pause_menu.draw(self.screen, self.font_big, self.font,
                                 self.font_small, t)
        elif self.state == "gameover":
            self._dim(150)
            self.over_menu.draw(self.screen, self.font_title, self.font,
                                self.font_small, t, title_color=S.RED)
        elif self.state == "victory":
            self._dim(150)
            self.win_menu.draw(self.screen, self.font_title, self.font,
                               self.font_small, t, title_color=S.YELLOW)
        if self.muted and self.state in ("menu", "controls"):
            # Vẫn báo trạng thái tắt tiếng ngoài màn chơi (HUD chỉ vẽ khi đang chơi)
            s = self.font_small.render("TẮT ÂM THANH (M)", True, S.GREY)
            self.screen.blit(s, s.get_rect(bottomleft=(16, S.HEIGHT - 16)))

        # 4) Biển báo wave (đặt dưới đội hình alien để không đè lên quái)
        if self.wave_banner_t > 0 and self.state == "playing":
            alpha = min(255, int(255 * min(1.0, self.wave_banner_t)))
            surf = self.font_big.render(self.wave_banner_text, True, S.YELLOW)
            band = pygame.Surface((surf.get_width() + 96, surf.get_height() + 24),
                                  pygame.SRCALPHA)
            pygame.draw.rect(band, (8, 10, 24, 185), band.get_rect(), border_radius=18)
            pygame.draw.rect(band, (255, 230, 80, 150), band.get_rect(), 2,
                             border_radius=18)
            band.blit(surf, surf.get_rect(center=band.get_rect().center))
            band.set_alpha(alpha)
            self.screen.blit(band, band.get_rect(center=(S.WIDTH // 2, 560)))

        # 5) Nhoè sáng (bom)
        if self.flash_t > 0:
            flash = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
            flash.fill((255, 255, 255, int(160 * self.flash_t / 0.3)))
            self.screen.blit(flash, (0, 0))

        pygame.display.flip()

    def draw_world(self, surf):
        frame = self.alien_frame
        for a in self.aliens:
            if a.alive:
                a.draw(surf, frame, self.sprites)
        if self.boss:
            self.boss.draw(surf)
        if self.ufo:
            self.ufo.draw(surf)
        for pu in self.powerups:
            pu.draw(surf, self.font_small)
        # Chữ bay nằm dưới đạn + tàu để không che đường bắn của người chơi
        for f in self.floaters:
            self._draw_floater(surf, f)
        for b in self.player_bullets:
            b.draw(surf)
        for b in self.alien_bullets:
            b.draw(surf)
        if self.state != "gameover" or self.player.lives > 0:
            self.player.draw(surf, self.time)
        for p in self.particles:
            p.draw(surf)
        for e in self.explosions:
            e.draw(surf)

    def _floater_label(self, text, color):
        """Trả về (và ghi nhớ) nhãn chữ bay đã vẽ sẵn - chữ luôn sắc nét, không bị nhoè."""
        color = tuple(color)
        key = (text, color)
        label = self._floater_cache.get(key)
        if label is not None:
            return label
        txt = self.font_floater.render(text, True, color)
        pad_x, pad_y = 20, 8
        w = txt.get_width() + pad_x * 2
        h = txt.get_height() + pad_y * 2
        label = pygame.Surface((w, h + 4), pygame.SRCALPHA)
        radius = h // 2
        body = pygame.Rect(0, 0, w, h)
        # Bóng đổ nhẹ + nền tối đặc (không để đạn/hạt xuyên qua trông rối) + viền màu
        pygame.draw.rect(label, (0, 0, 0, 130), body.move(0, 4), border_radius=radius)
        bg = (10 + color[0] // 9, 14 + color[1] // 9, 30 + color[2] // 9, 242)
        pygame.draw.rect(label, bg, body, border_radius=radius)
        pygame.draw.rect(label, (*color, 255), body, 2, border_radius=radius)
        label.blit(txt, (pad_x, pad_y))
        self._floater_cache[key] = label
        return label

    def _draw_floater(self, surf, f):
        """Vẽ nhãn chữ bay: hiện nhanh (mờ dần vào), trôi lên chậm dần rồi mờ dần ra."""
        dur = max(0.01, f["dur"])
        t = f["t"]
        age = f["age"]
        alpha = int(255 * min(1.0, age / 0.10) * max(0.0, min(1.0, t / 0.35)))
        if alpha <= 0:
            return

        label = self._floater_label(f["text"], f["color"])
        lw, lh = label.get_size()
        # Giữ nhãn không tràn ra ngoài màn hình
        cx = max(lw // 2 + 8, min(S.WIDTH - lw // 2 - 8, int(round(f["x"]))))
        cy = max(lh // 2 + 8, int(round(f["y"])))
        label.set_alpha(alpha)
        surf.blit(label, (cx - lw // 2, cy - lh // 2))

    def draw_menu_deco(self, surf):
        """Alien diễu hành ở màn menu."""
        t = self.time
        for i, type_idx in enumerate((0, 1, 2, 1, 0)):
            frame = int(t * 2.5 + i) % 2
            spr = self.sprites.get(f"alien{type_idx}_{frame}")
            span = S.WIDTH + 240
            x = int((t * 90 + i * 230) % span) - 120
            y = 110 + i * 76 + int(math.sin(t * 2 + i) * 10)
            if spr:
                surf.blit(spr, (x, y))
        # UFO bay ngang thoáng qua
        ufo_x = int((t * 140) % (S.WIDTH + 300)) - 150
        ufo = self.sprites.get("ufo")
        if ufo:
            surf.blit(ufo, (ufo_x, S.HEIGHT - 160))

    def draw_hud(self):
        # Mạng: hình tàu nhỏ góc trái trên
        small = self.sprites["player_small"]
        for i in range(self.player.lives):
            if small:
                self.screen.blit(small, (16 + i * 44, 14))
            else:
                pygame.draw.rect(self.screen, S.GREEN, (16 + i * 44, 20, 32, 20))

        # Điểm + kỷ lục góc phải trên
        score_s = self.font.render(f"Điểm: {self.score}", True, S.WHITE)
        hs_s = self.font_small.render(f"Kỷ lục: {self.high_score}", True, S.GREY)
        self.screen.blit(score_s, score_s.get_rect(topright=(S.WIDTH - 16, 12)))
        self.screen.blit(hs_s, hs_s.get_rect(topright=(S.WIDTH - 16, 52)))

        # Wave giữa trên
        wave_s = self.font.render(f"Wave {self.wave}", True, S.CYAN)
        self.screen.blit(wave_s, wave_s.get_rect(center=(S.WIDTH // 2, 30)))

        # Thời gian power-up còn hiệu lực
        y = 64
        if self.player.rapid_active:
            s = self.font_small.render(f"Bắn nhanh: {self.player.rapid_timer:.1f}s",
                                       True, S.CYAN)
            self.screen.blit(s, (16, y))
            y += 28
        if self.player.shield_active:
            s = self.font_small.render(f"Khiên: {self.player.shield_timer:.1f}s",
                                       True, S.BLUE)
            self.screen.blit(s, (16, y))

        if self.muted:
            s = self.font_small.render("TẮT ÂM THANH (M)", True, S.GREY)
            self.screen.blit(s, s.get_rect(bottomright=(S.WIDTH - 16, S.HEIGHT - 16)))

    def draw_controls(self):
        cx = S.WIDTH // 2
        title = self.font_title.render("HƯỚNG DẪN", True, S.CYAN)
        self.screen.blit(title, title.get_rect(center=(cx, 150)))

        lines = [
            "Mũi tên trái/phải hoặc A/D: Di chuyển tàu",
            "Space (giữ để bắn liên tục): Bắn đạn",
            "P hoặc ESC: Tạm dừng   |   M: Âm thanh   |   F11: Toàn màn hình",
            "",
            "Chặn alien không cho chúng xuống đáy màn hình!",
            "Alien: 10-30 điểm  |  UFO hồng: 50-300 điểm  |  Boss: 500 điểm",
            "Power-up:  R = bắn nhanh,  S = khiên,  + = thêm mạng,  B = siêu bom",
            "Cứ mỗi 3 wave có BOSS. Vượt qua wave 10 để chiến thắng.",
        ]
        y = 290
        for line in lines:
            surf = self.font.render(line, True, S.WHITE)
            if surf.get_width() > S.WIDTH - 80:
                surf = self.font_small.render(line, True, S.WHITE)
            self.screen.blit(surf, surf.get_rect(center=(cx, y)))
            y += 50

        if self.sprites.get("use_external"):
            credit = self.font_small.render(
                "Sprite: Kenney.nl (CC0)  |  Nhạc & hiệu ứng tổng hợp bằng code",
                True, (110, 110, 130))
            self.screen.blit(credit, credit.get_rect(center=(cx, S.HEIGHT - 130)))

        hint = self.font_small.render("Nhấn ESC hoặc Enter để quay lại menu",
                                      True, S.GREY)
        self.screen.blit(hint, hint.get_rect(center=(cx, S.HEIGHT - 80)))

    def _dim(self, alpha):
        overlay = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, alpha))
        self.screen.blit(overlay, (0, 0))

    # ------------------------------------------------------------------
    # Vòng lặp chính
    # ------------------------------------------------------------------

    def run(self):
        while self.running:
            dt = self.clock.tick(S.FPS) / 1000.0
            dt = min(dt, 0.05)  # chặn nhảy khi bị tiêu CPU
            self.handle_events()
            self.update(dt)
            self.draw()
        self._save_high_score()
        pygame.quit()
