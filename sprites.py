# -*- coding: utf-8 -*-
"""Các lớp đối tượng trong game: nền sao, hạt nổ, tàu, đạn, alien, boss, UFO, power-up."""

import math
import random

import pygame

import settings as S


class Starfield:
    """Nền sao chạy với 3 lớp tốc độ khác nhau tạo cảm giác chuyển động."""

    def __init__(self, count=150):
        self.stars = []
        for _ in range(count):
            layer = random.randint(1, 3)
            self.stars.append({
                "x": random.uniform(0, S.WIDTH),
                "y": random.uniform(0, S.HEIGHT),
                "speed": layer * random.uniform(18, 30),
                "size": layer,
                "color": (255, 255, 255) if layer == 3
                else (170, 170, 195) if layer == 2 else (110, 110, 135),
            })

    def update(self, dt):
        for st in self.stars:
            st["y"] += st["speed"] * dt
            if st["y"] > S.HEIGHT:
                st["y"] -= S.HEIGHT
                st["x"] = random.uniform(0, S.WIDTH)

    def draw(self, surf):
        for st in self.stars:
            pygame.draw.rect(surf, st["color"],
                             (int(st["x"]), int(st["y"]), st["size"], st["size"]))


class Particle:
    """Một hạt nổ bay ra và tàn dần."""

    def __init__(self, x, y, color, speed=None, life=None, size=None):
        speed = speed if speed is not None else random.uniform(80, 320)
        angle = random.uniform(0, 2 * math.pi)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.x = float(x)
        self.y = float(y)
        self.life = life if life is not None else random.uniform(0.3, 0.7)
        self.max_life = self.life
        self.color = color
        self.size = size if size is not None else random.randint(2, 5)

    @property
    def alive(self):
        return self.life > 0

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        # Giảm tốc theo thời gian thực (không phụ thuộc FPS)
        drag = 0.98 ** (dt * 60.0)
        self.vx *= drag
        self.vy *= drag
        self.life -= dt

    def draw(self, surf):
        frac = max(0.0, self.life / self.max_life)
        size = max(1, int(self.size * frac))
        pygame.draw.rect(surf, self.color, (int(self.x), int(self.y), size, size))


class ExplosionAnim:
    """Phát lần lượt các khung hình nổ (fire00..fire19) rồi tự biến mất."""

    def __init__(self, x, y, frames, size=96, fps=26):
        self.frames = frames or []
        if self.frames and self.frames[0].get_size() != (size, size):
            self.frames = [pygame.transform.scale(f, (size, size)) for f in self.frames]
        self.x = float(x)
        self.y = float(y)
        self.timer = 0.0
        self.fps = fps
        self.done = not self.frames

    def update(self, dt):
        self.timer += dt
        if not self.frames or self.timer >= len(self.frames) / self.fps:
            self.done = True

    def draw(self, surf):
        if not self.frames:
            return
        idx = int(self.timer * self.fps)
        if 0 <= idx < len(self.frames):
            rect = self.frames[idx].get_rect(center=(int(self.x), int(self.y)))
            surf.blit(self.frames[idx], rect)


def spawn_explosion(particles, explosions, x, y, color, fire_frames,
                    size=96, count=14, speed=260):
    """Tạo vụ nổ gồm hai phần: hạt tia sáng + hoạt ảnh nổ (nếu có)."""
    for _ in range(count):
        particles.append(Particle(x, y, color,
                                  speed=random.uniform(speed * 0.3, speed)))
    if fire_frames:
        explosions.append(ExplosionAnim(x, y, fire_frames, size))


class Player:
    """Tàu của người chơi ở đáy màn hình."""

    def __init__(self, ship_sprite, small_sprite, shield_frames=None, laser_frames=None):
        self.sprite = ship_sprite
        self.small_sprite = small_sprite
        self.shield_frames = shield_frames
        self.laser_frames = laser_frames
        self.rect = pygame.Rect(0, 0, S.PLAYER_WIDTH, S.PLAYER_HEIGHT)
        self.fx = 0.0
        self.lives = S.PLAYER_LIVES
        self.shoot_timer = 0.0
        self.rapid_timer = 0.0
        self.shield_timer = 0.0
        self.invincible_timer = 0.0
        self.shield_t = 0.0
        self.reset_position()

    def reset_position(self):
        self.fx = float(S.WIDTH // 2 - self.rect.width // 2)
        self.rect.x = int(self.fx)
        self.rect.y = S.PLAYER_Y

    @property
    def rapid_active(self):
        return self.rapid_timer > 0

    @property
    def shield_active(self):
        return self.shield_timer > 0

    def update(self, dt, keys):
        # Di chuyển trái/phải (mũi tên hoặc A/D)
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.fx -= S.PLAYER_SPEED * dt
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.fx += S.PLAYER_SPEED * dt
        self.fx = max(0.0, min(float(S.WIDTH - self.rect.width), self.fx))
        self.rect.x = int(self.fx)

        # Giảm dần các đồng hồ hiệu lực
        self.shoot_timer = max(0.0, self.shoot_timer - dt)
        self.rapid_timer = max(0.0, self.rapid_timer - dt)
        self.shield_timer = max(0.0, self.shield_timer - dt)
        self.invincible_timer = max(0.0, self.invincible_timer - dt)
        self.shield_t += dt

    def can_shoot(self):
        return self.shoot_timer <= 0.0

    def try_shoot(self):
        """Bắn đạn nếu hết thời gian hồi; trả về viên đạn mới hoặc None."""
        if not self.can_shoot():
            return None
        self.shoot_timer = S.RAPID_COOLDOWN if self.rapid_active else S.SHOOT_COOLDOWN
        x = self.rect.centerx - S.PLAYER_BULLET_W // 2
        y = self.rect.top - S.PLAYER_BULLET_H
        return Bullet(x, y, 0, -S.PLAYER_BULLET_SPEED, S.WHITE,
                      frames=self.laser_frames)

    def hit(self):
        """Bị bắn. True = khiên đỡ được viên đạn (không mất mạng)."""
        if self.shield_timer > 0:
            self.shield_timer = 0.0
            return True
        self.lives -= 1
        return False

    def draw(self, surf, time):
        # Nháy nhấp (mờ dần) khi vừa hồi sinh
        blinking = self.invincible_timer > 0 and int(time * 12) % 2 == 0
        if not blinking and self.sprite:
            surf.blit(self.sprite, self.sprite.get_rect(center=self.rect.center))
        elif not blinking:
            pygame.draw.rect(surf, S.GREEN, self.rect)

        if self.shield_active:
            if self.shield_frames:
                idx = int(self.shield_t * 12) % len(self.shield_frames)
                spr = self.shield_frames[idx]
                surf.blit(spr, spr.get_rect(center=self.rect.center))
            else:
                shield = pygame.Surface((self.rect.width + 34, self.rect.height + 26),
                                        pygame.SRCALPHA)
                pygame.draw.ellipse(shield, (80, 160, 255, 80), shield.get_rect())
                pygame.draw.ellipse(shield, (160, 220, 255, 170), shield.get_rect(), 3)
                surf.blit(shield, shield.get_rect(center=self.rect.center))


class Bullet:
    """Đạn của người chơi hoặc của alien (có thể có khung hình laser)."""

    def __init__(self, x, y, vx, vy, color, w=None, h=None, damage=1,
                 frames=None, fps=26):
        w = w if w is not None else S.PLAYER_BULLET_W
        h = h if h is not None else S.PLAYER_BULLET_H
        self.rect = pygame.Rect(int(x), int(y), w, h)
        self.fx = float(x)
        self.fy = float(y)
        self.vx = vx
        self.vy = vy
        self.color = color
        self.damage = damage
        self.active = True
        if frames:
            frames = [f for f in frames if f is not None]
        self.frames = frames or None
        self.fps = fps
        self.anim_t = random.uniform(0, 1.0) if self.frames else 0.0

    def update(self, dt):
        self.fx += self.vx * dt
        self.fy += self.vy * dt
        self.rect.x = int(self.fx)
        self.rect.y = int(self.fy)
        if self.frames:
            self.anim_t += dt
        # Ra ngoài màn hình -> tắt
        if (self.rect.bottom < -20 or self.rect.top > S.HEIGHT + 20
                or self.rect.right < -20 or self.rect.left > S.WIDTH + 20):
            self.active = False

    def draw(self, surf):
        if self.frames:
            idx = int(self.anim_t * self.fps) % len(self.frames)
            spr = self.frames[idx]
            surf.blit(spr, spr.get_rect(center=self.rect.center))
        else:
            pygame.draw.rect(surf, self.color, self.rect)
            glow = tuple(min(255, c + 80) for c in self.color)
            inner = pygame.Rect(self.rect.x + 2, self.rect.y + 3,
                                max(1, self.rect.width - 4), max(1, self.rect.height - 6))
            pygame.draw.rect(surf, glow, inner)


class Alien:
    """Một kẻ địch trong đội hình."""

    def __init__(self, x, y, type_idx):
        self.rect = pygame.Rect(x, y, S.ALIEN_W, S.ALIEN_H)
        self.fx = float(x)
        self.fy = float(y)
        self.type = type_idx
        self.points = S.SCORE_BY_TYPE[type_idx]
        self.alive = True
        self.raider = False       # alien tách đội hình lao xuống tấn công
        self.shoot_cd = random.uniform(0.6, 1.6)

    def draw(self, surf, frame, sprites):
        spr = sprites.get(f"alien{self.type}_{frame}")
        if spr:
            surf.blit(spr, spr.get_rect(center=self.rect.center))
        else:
            color = sprites["alien_colors"][self.type]
            pygame.draw.rect(surf, color, self.rect)


class Boss:
    """Trùm xuất hiện cứ mỗi BOSS_EVERY wave."""

    def __init__(self, wave, sprite):
        self.sprite = sprite
        w, h = sprite.get_size()
        # Đặt dưới HUD để không đè lên chữ "Wave N" ở giữa trên
        self.rect = pygame.Rect(S.WIDTH // 2 - w // 2, 64, w, h)
        self.fx = float(self.rect.x)
        self.max_hp = S.BOSS_BASE_HP + wave * S.BOSS_HP_PER_WAVE
        self.hp = self.max_hp
        self.dir = random.choice((-1, 1))
        self.speed = 110 + wave * 8
        self.shoot_timer = 1.2
        self.shoot_interval = max(0.55, 1.35 - wave * 0.06)
        self.pattern = 0

    def update(self, dt):
        self.fx += self.dir * self.speed * dt
        self.rect.x = int(self.fx)
        if self.rect.left < 10:
            self.rect.left = 10
            self.fx = float(self.rect.x)
            self.dir = 1
        elif self.rect.right > S.WIDTH - 10:
            self.rect.right = S.WIDTH - 10
            self.fx = float(self.rect.x)
            self.dir = -1

    def update_shoot(self, dt):
        """Trả về danh sách vx của đạn cần bắn ra (rỗng = không bắn)."""
        self.shoot_timer -= dt
        if self.shoot_timer > 0:
            return []
        self.shoot_timer = self.shoot_interval
        self.pattern += 1
        if self.pattern % 2 == 0:
            return [-160, -80, 0, 80, 160]
        return [-200, -100, 0, 100, 200]

    def draw(self, surf):
        if self.sprite:
            surf.blit(self.sprite, self.sprite.get_rect(center=self.rect.center))
        else:
            pygame.draw.rect(surf, S.RED, self.rect)
        # Thanh máu đặt ngay dưới boss (không đè lên chữ Wave trên HUD)
        bar_w = 220
        x = self.rect.centerx - bar_w // 2
        y = self.rect.bottom + 6
        frac = max(0.0, self.hp / self.max_hp)
        pygame.draw.rect(surf, (60, 60, 60), (x, y, bar_w, 10))
        color = (0, 220, 80) if frac > 0.5 else (255, 200, 0) if frac > 0.25 else (255, 60, 60)
        pygame.draw.rect(surf, color, (x, y, int(bar_w * frac), 10))
        pygame.draw.rect(surf, S.WHITE, (x, y, bar_w, 10), 2)


class UFO:
    """UFO bonus bay ngang qua, bắn trúng để lấy điểm lớn."""

    def __init__(self, sprite):
        self.sprite = sprite
        self.dir = random.choice((-1, 1))
        w, h = sprite.get_size() if sprite else (96, 42)
        x = -w - 10 if self.dir == 1 else S.WIDTH + 10
        self.rect = pygame.Rect(x, 36, w, h)
        self.fx = float(x)
        self.speed = 180
        self.done = False

    def update(self, dt):
        self.fx += self.dir * self.speed * dt
        self.rect.x = int(self.fx)
        if self.dir == 1 and self.rect.left > S.WIDTH + 20:
            self.done = True
        elif self.dir == -1 and self.rect.right < -20:
            self.done = True

    def draw(self, surf):
        if self.sprite:
            surf.blit(self.sprite, self.rect)
        else:
            pygame.draw.rect(surf, S.PINK, self.rect)


POWERUP_COLORS = {"rapid": S.CYAN, "shield": (120, 185, 255),
                  "life": S.GREEN, "bomb": S.RED}
POWERUP_LABELS = {"rapid": "R", "shield": "S", "life": "+", "bomb": "B"}
POWERUP_NAMES = {
    "rapid": "BẮN NHANH!",
    "shield": "KHIÊN CHẮN ĐẠN!",
    "life": "+1 MẠNG!",
    "bomb": "SIÊU BOM!",
}


class PowerUp:
    """Vật phẩm rơi xuống từ alien, nhặt được khi người chơi chạm vào."""

    SIZE = 38

    def __init__(self, x, y, kind, image=None):
        self.kind = kind
        self.image = image
        self.rect = pygame.Rect(0, 0, self.SIZE, self.SIZE)
        self.rect.center = (int(x), int(y))
        self.fy = float(self.rect.y)
        self.active = True

    def update(self, dt):
        self.fy += S.POWERUP_FALL_SPEED * dt
        self.rect.y = int(self.fy)
        if self.rect.top > S.HEIGHT:
            self.active = False

    def draw(self, surf, font):
        if self.image:
            surf.blit(self.image, self.image.get_rect(center=self.rect.center))
            return
        # Phương án dự phòng: ô màu + chữ cái
        color = POWERUP_COLORS[self.kind]
        pygame.draw.rect(surf, color, self.rect, border_radius=8)
        pygame.draw.rect(surf, S.WHITE, self.rect, 2, border_radius=8)
        label = font.render(POWERUP_LABELS[self.kind], True, S.BLACK)
        surf.blit(label, label.get_rect(center=self.rect.center))
