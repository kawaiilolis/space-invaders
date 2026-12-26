# -*- coding: utf-8 -*-
"""Cac lop doi tuong trong game: nen sao, hat no, tau, dan, alien, boss, UFO, power-up."""

import math
import random

import pygame

import settings as S


class Starfield:
    """Nen sao chay voi 3 lop toc do khac nhau tao cam giac chuyen dong."""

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
    """Mot hat no bay ra va tan dan."""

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
        self.vx *= 0.98
        self.vy *= 0.98
        self.life -= dt

    def draw(self, surf):
        frac = max(0.0, self.life / self.max_life)
        size = max(1, int(self.size * frac))
        pygame.draw.rect(surf, self.color, (int(self.x), int(self.y), size, size))


class ExplosionAnim:
    """Phat lan luot cac khung hinh no (fire00..fire19) roi tu bien mat."""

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
    """Tao vu no gop hai phan: hat tia sang + anhuyen no (neu co)."""
    for _ in range(count):
        particles.append(Particle(x, y, color,
                                  speed=random.uniform(speed * 0.3, speed)))
    if fire_frames:
        explosions.append(ExplosionAnim(x, y, fire_frames, size))


class Player:
    """Tau cua nguoi choi o day man hinh."""

    def __init__(self, ship_sprite, small_sprite, shield_frames=None):
        self.sprite = ship_sprite
        self.small_sprite = small_sprite
        self.shield_frames = shield_frames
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
        # Di chuyen trai/phai (mui ten hoac A/D)
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.fx -= S.PLAYER_SPEED * dt
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.fx += S.PLAYER_SPEED * dt
        self.fx = max(0.0, min(float(S.WIDTH - self.rect.width), self.fx))
        self.rect.x = int(self.fx)

        # Giam dan cac dong ho hieu luc
        self.shoot_timer = max(0.0, self.shoot_timer - dt)
        self.rapid_timer = max(0.0, self.rapid_timer - dt)
        self.shield_timer = max(0.0, self.shield_timer - dt)
        self.invincible_timer = max(0.0, self.invincible_timer - dt)
        self.shield_t += dt

    def can_shoot(self):
        return self.shoot_timer <= 0.0

    def try_shoot(self):
        """Ban dan; tra ve vien dan moi (goi xac dinh tu phia game)."""
        self.shoot_timer = S.RAPID_COOLDOWN if self.rapid_active else S.SHOOT_COOLDOWN
        x = self.rect.centerx - S.PLAYER_BULLET_W // 2
        y = self.rect.top - S.PLAYER_BULLET_H
        return Bullet(x, y, 0, -S.PLAYER_BULLET_SPEED, S.WHITE)

    def hit(self):
        """Bi ban. True = khiem chan chan dan (khong mat mang)."""
        if self.shield_timer > 0:
            self.shield_timer = 0.0
            return True
        self.lives -= 1
        return False

    def draw(self, surf, time):
        # nhan nhap (nhay lap lap) khi moi hoi sinh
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
    """Dan cua nguoi choi hoac cua alien (co the co khung hinh laser)."""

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
        self.frames = frames
        self.fps = fps
        self.anim_t = random.uniform(0, 1.0) if frames else 0.0

    def update(self, dt):
        self.fx += self.vx * dt
        self.fy += self.vy * dt
        self.rect.x = int(self.fx)
        self.rect.y = int(self.fy)
        if self.frames:
            self.anim_t += dt
        # Ngoai man hinh -> viet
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
    """Mot enemy trong doi hinh."""

    def __init__(self, x, y, type_idx):
        self.rect = pygame.Rect(x, y, S.ALIEN_W, S.ALIEN_H)
        self.fx = float(x)
        self.fy = float(y)
        self.type = type_idx
        self.points = S.SCORE_BY_TYPE[type_idx]
        self.alive = True
        self.raider = False       # alien rieng xuong tam con
        self.shoot_cd = random.uniform(0.6, 1.6)

    def draw(self, surf, frame, sprites):
        spr = sprites.get(f"alien{self.type}_{frame}")
        if spr:
            surf.blit(spr, spr.get_rect(center=self.rect.center))
        else:
            color = sprites["alien_colors"][self.type]
            pygame.draw.rect(surf, color, self.rect)


class Boss:
    """Trum tuong xuat hien cu moi BOSS_EVERY wave."""

    def __init__(self, wave, sprite):
        self.sprite = sprite
        w, h = sprite.get_size()
        self.rect = pygame.Rect(S.WIDTH // 2 - w // 2, 30, w, h)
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
        """Tra ve danh sach vx cua dan can ban ra (rong = khong ban)."""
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
        # Thanh mau
        bar_w = 220
        x = self.rect.centerx - bar_w // 2
        y = max(4, self.rect.top - 18)
        frac = max(0.0, self.hp / self.max_hp)
        pygame.draw.rect(surf, (60, 60, 60), (x, y, bar_w, 10))
        color = (0, 220, 80) if frac > 0.5 else (255, 200, 0) if frac > 0.25 else (255, 60, 60)
        pygame.draw.rect(surf, color, (x, y, int(bar_w * frac), 10))
        pygame.draw.rect(surf, S.WHITE, (x, y, bar_w, 10), 2)


class UFO:
    """UFO bonus di ngang qua, ban tram de luong diem lon."""

    def __init__(self, sprite):
        self.sprite = sprite
        self.dir = random.choice((-1, 1))
        w, h = sprite.get_size() if sprite else (96, 42)
        x = -w - 10 if self.dir == 1 else S.WIDTH + 10
        self.rect = pygame.Rect(x, 36, w, h)
        self.speed = 180
        self.done = False

    def update(self, dt):
        self.rect.x += int(self.dir * self.speed * dt)
        if self.dir == 1 and self.rect.left > S.WIDTH + 20:
            self.done = True
        elif self.dir == -1 and self.rect.right < -20:
            self.done = True

    def draw(self, surf):
        if self.sprite:
            surf.blit(self.sprite, self.rect)
        else:
            pygame.draw.rect(surf, S.PINK, self.rect)


POWERUP_COLORS = {"rapid": S.CYAN, "shield": S.BLUE, "life": S.GREEN, "bomb": S.RED}
POWERUP_LABELS = {"rapid": "R", "shield": "S", "life": "+", "bomb": "B"}
POWERUP_NAMES = {
    "rapid": "BAN LIEN TAU!",
    "shield": "KHIEN SAT CHAN!",
    "life": "+1 MANG!",
    "bomb": "DI NOA MAY!",
}


class PowerUp:
    """Vat pham roi xuong tu alien, bat duoc khi nguoi choi cham vao."""

    SIZE = 38

    def __init__(self, x, y, kind, image=None):
        self.kind = kind
        self.image = image
        self.rect = pygame.Rect(0, 0, self.SIZE, self.SIZE)
        self.rect.center = (int(x), int(y))
        self.active = True

    def update(self, dt):
        self.rect.y += int(S.POWERUP_FALL_SPEED * dt)
        if self.rect.top > S.HEIGHT:
            self.active = False

    def draw(self, surf, font):
        if self.image:
            surf.blit(self.image, self.image.get_rect(center=self.rect.center))
            return
        # Phuong an du phong: o mau + chu cai
        color = POWERUP_COLORS[self.kind]
        pygame.draw.rect(surf, color, self.rect, border_radius=8)
        pygame.draw.rect(surf, S.WHITE, self.rect, 2, border_radius=8)
        label = font.render(POWERUP_LABELS[self.kind], True, S.BLACK)
        surf.blit(label, label.get_rect(center=self.rect.center))
