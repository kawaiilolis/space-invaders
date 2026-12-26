import random
import pygame


# =========================
# Cấu hình chung của game
# =========================
WIDTH = 1280
HEIGHT = 960
FPS = 60

# Màu sắc
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 255, 0)
RED = (255, 0, 0)
YELLOW = (255, 255, 0)

# Thông số người chơi
PLAYER_WIDTH = 100
PLAYER_HEIGHT = 60
PLAYER_Y = 880
PLAYER_SPEED = 8
PLAYER_LIVES = 3
PLAYER_SHOOT_COOLDOWN = 0.3  # giây

# Thông số đạn
PLAYER_BULLET_WIDTH = 8
PLAYER_BULLET_HEIGHT = 20
PLAYER_BULLET_SPEED = 16

ALIEN_BULLET_WIDTH = 8
ALIEN_BULLET_HEIGHT = 20
ALIEN_BULLET_SPEED = 10

# Thông số alien
ALIEN_ROWS = 5
ALIEN_COLS = 11
ALIEN_WIDTH = 80
ALIEN_HEIGHT = 60
ALIEN_X_GAP = 20
ALIEN_Y_GAP = 20
ALIEN_START_X = 100
ALIEN_START_Y = 80
ALIEN_DROP = 40


class Player:
    """Người chơi điều khiển tàu ở đáy màn hình."""

    def __init__(self):
        self.width = PLAYER_WIDTH
        self.height = PLAYER_HEIGHT
        self.speed = PLAYER_SPEED
        self.lives = PLAYER_LIVES
        self.rect = pygame.Rect(0, 0, self.width, self.height)
        self.reset_position()
        self.shoot_timer = 0.0

    def reset_position(self):
        # Đặt người chơi về giữa đáy màn hình
        self.rect.x = (WIDTH - self.width) // 2
        self.rect.y = PLAYER_Y

    def update(self, keys, dt):
        # Di chuyển trái/phải theo phím mũi tên hoặc A/D
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.rect.x -= self.speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.rect.x += self.speed

        # Giới hạn không cho đi ra ngoài màn hình
        if self.rect.left < 0:
            self.rect.left = 0
        if self.rect.right > WIDTH:
            self.rect.right = WIDTH

        # Cập nhật thời gian hồi chiêu bắn
        if self.shoot_timer > 0:
            self.shoot_timer -= dt

    def can_shoot(self):
        return self.shoot_timer <= 0

    def shoot(self):
        # Tạo viên đạn bay lên từ giữa tàu
        self.shoot_timer = PLAYER_SHOOT_COOLDOWN
        bullet_x = self.rect.centerx - PLAYER_BULLET_WIDTH // 2
        bullet_y = self.rect.top - PLAYER_BULLET_HEIGHT
        return Bullet(
            bullet_x,
            bullet_y,
            PLAYER_BULLET_WIDTH,
            PLAYER_BULLET_HEIGHT,
            -PLAYER_BULLET_SPEED,
            WHITE,
        )

    def draw(self, surface):
        pygame.draw.rect(surface, GREEN, self.rect)


class Bullet:
    """Đạn của người chơi hoặc của alien."""

    def __init__(self, x, y, width, height, speed_y, color):
        self.rect = pygame.Rect(x, y, width, height)
        self.speed_y = speed_y
        self.color = color
        self.active = True

    def update(self):
        # Di chuyển đạn theo chiều dọc
        self.rect.y += self.speed_y

        # Đánh dấu đạn không còn hoạt động khi ra khỏi màn hình
        if self.rect.bottom < 0 or self.rect.top > HEIGHT:
            self.active = False

    def draw(self, surface):
        pygame.draw.rect(surface, self.color, self.rect)


class Alien:
    """Một kẻ địch alien."""

    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, ALIEN_WIDTH, ALIEN_HEIGHT)
        self.alive = True

    def draw(self, surface):
        if self.alive:
            pygame.draw.rect(surface, RED, self.rect)


class Game:
    """Quản lý toàn bộ trạng thái và logic của game."""

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Space Invaders")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.big_font = pygame.font.Font(None, 72)
        self.running = True
        self.reset_game()

    def reset_game(self):
        # Khởi tạo lại toàn bộ trạng thái khi bắt đầu/chơi lại
        self.player = Player()
        self.player_bullets = []
        self.alien_bullets = []
        self.aliens = self.create_aliens()
        self.alien_direction = 1  # 1: sang phải, -1: sang trái
        self.alien_speed = 1.0
        self.score = 0
        self.game_over = False
        self.win = False
        self.alien_shoot_timer = 0.0

    def create_aliens(self):
        # Tạo đội hình 5 hàng x 11 cột alien
        aliens = []
        for row in range(ALIEN_ROWS):
            for col in range(ALIEN_COLS):
                x = ALIEN_START_X + col * (ALIEN_WIDTH + ALIEN_X_GAP)
                y = ALIEN_START_Y + row * (ALIEN_HEIGHT + ALIEN_Y_GAP)
                aliens.append(Alien(x, y))
        return aliens

    def handle_events(self):
        # Xử lý sự kiện bàn phím và đóng cửa sổ
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_r:
                    self.reset_game()
                elif event.key == pygame.K_SPACE and not self.game_over and not self.win:
                    if self.player.can_shoot():
                        self.player_bullets.append(self.player.shoot())

    def update(self, dt):
        # Không cập nhật logic khi đã thắng hoặc thua
        if self.game_over or self.win:
            return

        keys = pygame.key.get_pressed()
        self.player.update(keys, dt)

        # Cập nhật đạn người chơi
        for bullet in self.player_bullets:
            bullet.update()
        self.player_bullets = [b for b in self.player_bullets if b.active]

        # Cập nhật đạn alien
        for bullet in self.alien_bullets:
            bullet.update()
        self.alien_bullets = [b for b in self.alien_bullets if b.active]

        self.update_aliens()
        self.update_alien_shooting(dt)
        self.handle_collisions()
        self.check_game_state()

    def update_aliens(self):
        # Tính tốc độ dựa trên số alien còn lại (càng ít càng nhanh)
        alive_aliens = [a for a in self.aliens if a.alive]
        if not alive_aliens:
            return

        alive_count = len(alive_aliens)
        total_aliens = ALIEN_ROWS * ALIEN_COLS
        self.alien_speed = 1.0 + (total_aliens - alive_count) * 0.08

        dx = self.alien_direction * self.alien_speed

        # Kiểm tra xem đội hình có chạm mép màn hình không
        hit_edge = False
        for alien in alive_aliens:
            next_left = alien.rect.left + dx
            next_right = alien.rect.right + dx
            if next_left <= 0 or next_right >= WIDTH:
                hit_edge = True
                break

        # Chạm mép thì đổi hướng và tụt xuống
        if hit_edge:
            self.alien_direction *= -1
            for alien in alive_aliens:
                alien.rect.y += ALIEN_DROP
        else:
            for alien in alive_aliens:
                alien.rect.x += dx

    def update_alien_shooting(self, dt):
        # Alien bắn ngẫu nhiên xuống dưới (mỗi giây có xác suất nhỏ)
        self.alien_shoot_timer += dt
        if self.alien_shoot_timer < 0.5:
            return

        self.alien_shoot_timer = 0.0
        alive_aliens = [a for a in self.aliens if a.alive]
        if not alive_aliens:
            return

        # Xác suất nhỏ để bắn mỗi nửa giây (tương đương xác suất nhỏ mỗi giây)
        if random.random() < 0.35:
            shooter = random.choice(alive_aliens)
            bullet_x = shooter.rect.centerx - ALIEN_BULLET_WIDTH // 2
            bullet_y = shooter.rect.bottom
            self.alien_bullets.append(
                Bullet(
                    bullet_x,
                    bullet_y,
                    ALIEN_BULLET_WIDTH,
                    ALIEN_BULLET_HEIGHT,
                    ALIEN_BULLET_SPEED,
                    YELLOW,
                )
            )

    def handle_collisions(self):
        # Đạn người chơi trúng alien
        for bullet in self.player_bullets:
            if not bullet.active:
                continue
            for alien in self.aliens:
                if alien.alive and bullet.rect.colliderect(alien.rect):
                    alien.alive = False
                    bullet.active = False
                    self.score += 10
                    break

        # Loại bỏ đạn người chơi đã va chạm
        self.player_bullets = [b for b in self.player_bullets if b.active]

        # Đạn alien trúng người chơi
        for bullet in self.alien_bullets:
            if bullet.active and bullet.rect.colliderect(self.player.rect):
                bullet.active = False
                self.player.lives -= 1
                if self.player.lives > 0:
                    # Hồi sinh người chơi về vị trí ban đầu
                    self.player.reset_position()
                    # Xóa đạn alien để tránh bị trúng liên tiếp ngay lập tức
                    self.alien_bullets.clear()
                    break
                else:
                    self.game_over = True
                    break

        self.alien_bullets = [b for b in self.alien_bullets if b.active]

        # Alien chạm người chơi => thua ngay
        for alien in self.aliens:
            if alien.alive and alien.rect.colliderect(self.player.rect):
                self.game_over = True
                return

    def check_game_state(self):
        alive_aliens = [a for a in self.aliens if a.alive]

        # Hết alien => thắng
        if not alive_aliens:
            self.win = True
            return

        # Alien chạm đáy màn hình => thua
        for alien in alive_aliens:
            if alien.rect.bottom >= HEIGHT:
                self.game_over = True
                return

        # Hết mạng => thua
        if self.player.lives <= 0:
            self.game_over = True

    def draw(self):
        # Vẽ nền và các đối tượng
        self.screen.fill(BLACK)

        self.player.draw(self.screen)

        for alien in self.aliens:
            alien.draw(self.screen)

        for bullet in self.player_bullets:
            bullet.draw(self.screen)

        for bullet in self.alien_bullets:
            bullet.draw(self.screen)

        # Hiển thị mạng (góc trên trái) và điểm (góc trên phải)
        lives_text = self.font.render(f"Lives: {self.player.lives}", True, WHITE)
        score_text = self.font.render(f"Score: {self.score}", True, WHITE)
        self.screen.blit(lives_text, (20, 20))

        score_rect = score_text.get_rect(topright=(WIDTH - 20, 20))
        self.screen.blit(score_text, score_rect)

        # Hiển thị thông báo thắng/thua
        if self.game_over:
            self.draw_center_text("GAME OVER", self.big_font, WHITE, -30)
            self.draw_center_text("Nhan R de choi lai - ESC de thoat", self.font, WHITE, 40)
        elif self.win:
            self.draw_center_text("YOU WIN", self.big_font, WHITE, -30)
            self.draw_center_text("Nhan R de choi lai - ESC de thoat", self.font, WHITE, 40)

        pygame.display.flip()

    def draw_center_text(self, text, font, color, y_offset=0):
        # Vẽ chữ căn giữa màn hình
        surface = font.render(text, True, color)
        rect = surface.get_rect(center=(WIDTH // 2, HEIGHT // 2 + y_offset))
        self.screen.blit(surface, rect)

    def run(self):
        # Vòng lặp game chuẩn của Pygame
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0  # delta time (giây)
            self.handle_events()
            self.update(dt)
            self.draw()

        pygame.quit()


def main():
    # Điểm vào chương trình
    game = Game()
    game.run()


if __name__ == "__main__":
    main()
