# -*- coding: utf-8 -*-
"""Cấu hình toàn cục cho game Space Invaders."""

# Kích thước cửa sổ
WIDTH = 1280
HEIGHT = 960
FPS = 60

# Màu sắc
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 255, 0)
RED = (255, 60, 60)
ORANGE = (255, 160, 40)
YELLOW = (255, 230, 80)
CYAN = (90, 220, 255)
PURPLE = (190, 110, 255)
GREY = (150, 150, 165)
BLUE = (90, 150, 255)
PINK = (255, 110, 190)

# Người chơi
PLAYER_WIDTH = 100
PLAYER_HEIGHT = 60
PLAYER_Y = HEIGHT - 90          # mép trên của tàu
PLAYER_SPEED = 480              # pixel/giây
PLAYER_LIVES = 3
MAX_LIVES = 5
SHOOT_COOLDOWN = 0.30           # giây entre mỗi lần bắn thường
RAPID_COOLDOWN = 0.12           # giây entre khi bắn nhanh
RAPID_DURATION = 8.0
SHIELD_DURATION = 10.0

# Đạn
PLAYER_BULLET_W = 8
PLAYER_BULLET_H = 22
PLAYER_BULLET_SPEED = 900       # pixel/giây (~15 px/frame)
ALIEN_BULLET_W = 8
ALIEN_BULLET_H = 22
ALIEN_BULLET_SPEED = 380
MAX_ALIEN_BULLETS = 3

# Alien
ALIEN_COLS = 11
ALIEN_W = 72
ALIEN_H = 52
ALIEN_GAP_X = 24
ALIEN_GAP_Y = 18
ALIEN_TOP = 90
ALIEN_DROP = 40
ALIEN_BASE_SPEED = 60           # pixel/giây khi còn đầy quân

# Điểm số
SCORE_BY_TYPE = {0: 30, 1: 20, 2: 10}
BOSS_SCORE = 500
UFO_SCORE_MIN = 50
UFO_SCORE_MAX = 300
WAVE_VICTORY = 10               # hoàn thành wave này thì chiếu màn hình chiến thắng

# Boss (xuất hiện cứ mỗi BOSS_EVERY wave)
BOSS_EVERY = 3
BOSS_BASE_HP = 12
BOSS_HP_PER_WAVE = 5

# Power-up
POWERUP_FALL_SPEED = 220
POWERUP_CHANCE = 0.12           # xác suất rơi khi giết một alien
BOMB_DAMAGE_BOSS = 5

# File lưu kỷ lục điểm cao nhất
HIGHSCORE_FILE = "highscore.txt"
