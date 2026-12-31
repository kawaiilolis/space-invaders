# -*- coding: utf-8 -*-
"""
Module tài nguyên (asset) cho game Space Invaders.

Nguyên tắc:
1) Sprite hình ảnh
   - Ưu tiên dùng sprite Kenney (giấy phép CC0 - không bắt buộc ghi công)
     nằm trong thư mục assets/kenney/.
   - Nếu thiếu bất kỳ file nào (hoặc copy game đi chỗ khác không kèm asset),
     tự động chuyển sang sprite pixel-art được VẼ BẰNG CODE theo bản đồ pixel.
2) Âm thanh
   - Nhạc nền + hiệu ứng được TỔNG HỢP BẰNG CODE (sóng square/sine/noise),
     ghi ra file .wav trong thư mục assets/ ở lần chạy đầu tiên, lưu lại lần sau.

Nhờ vậy game luôn chạy được, kể cả khi không có mạng.
"""

import math
import os
import random
import struct
import wave

import pygame

import settings as S

SAMPLE_RATE = 22050
ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
EXTERNAL_DIR = os.path.join(ASSETS_DIR, "kenney")

# ======================================================================
# 1) SPRITE PIXEL (dự phòng khi không có asset ảnh)
#    '#' là ô màu chính, 'O' là ô màu phụ, '.' trong suốt
# ======================================================================

PLAYER_MAP = [
    "......#......",
    ".....#O#.....",
    ".....###.....",
    ".#...###...#.",
    ".##.#####.##.",
    "#############",
    "#############",
    "#.#.#####.#.#",
]

# 3 kiểu alien, mỗi kiểu 2 khung hình (đổi khung cho sinh động)
ALIEN_FRAMES = [
    # Kiểu 0 - trên cùng, 30 điểm
    [
        [
            "..#.....#..",
            "...#...#...",
            "..#######..",
            ".##.###.##.",
            "###########",
            "#.#######.#",
            "#.#.....#.#",
            "...##.##...",
        ],
        [
            "..#.....#..",
            "#..#...#..#",
            "#.#######.#",
            "###.###.###",
            "###########",
            ".#########.",
            "..#.....#..",
            ".#.......#.",
        ],
    ],
    # Kiểu 1 - giữa, 20 điểm
    [
        [
            "#.........#",
            ".#.......#.",
            ".#.#####.#.",
            ".##.###.##.",
            "###########",
            "##.#####.##",
            "#.........#",
            ".#.......#.",
        ],
        [
            "#.........#",
            "#.#.....#.#",
            "#.#######.#",
            "###.###.###",
            "###########",
            "###########",
            ".#.......#.",
            "..#.....#..",
        ],
    ],
    # Kiểu 2 - dưới, 10 điểm
    [
        [
            "....###....",
            "..#######..",
            ".#########.",
            "##.#####.##",
            "###########",
            "###.###.###",
            "##.......##",
            ".#.......#.",
        ],
        [
            "....###....",
            "..#######..",
            ".#########.",
            "##.#####.##",
            "###########",
            "##.#####.##",
            ".##.....##.",
            "..#.....#..",
        ],
    ],
]

ALIEN_COLORS = [S.CYAN, S.PURPLE, S.ORANGE]

# Màu hạt nổ tương ứng với sprite Kenney (đỏ / xanh dương / xanh lá)
EXTERNAL_ALIEN_COLORS = [(255, 90, 90), (90, 160, 255), (90, 220, 110)]

UFO_MAP = [
    ".....######.....",
    "...##########...",
    "..############..",
    ".##.##.##.##.##.",
    "################",
    "..###......###..",
    "....##....##....",
]

BOSS_MAP = [
    ".....######.....",
    "...##########...",
    "..############..",
    ".####.####.####.",
    "################",
    "################",
    "###.########.###",
    "##..##....##..##",
    "....##....##....",
    "...##......##...",
]

_SPRITE_CACHE = None


def make_surface_from_map(rows, palette, scale=1):
    """Chuyển bản đồ pixel thành pygame.Surface trong suốt."""
    height = len(rows) * scale
    width = len(rows[0]) * scale
    surf = pygame.Surface((width, height), pygame.SRCALPHA)
    for ry, row in enumerate(rows):
        for rx, ch in enumerate(row):
            color = palette.get(ch)
            if color is None:
                continue
            pygame.draw.rect(surf, color, (rx * scale, ry * scale, scale, scale))
    return surf


def _fit(surf, box_w, box_h):
    """Thu nhỏ sprite vừa vào kích thước cho trước, giữ nguyên tỉ lệ."""
    if surf is None:
        return None
    sw, sh = surf.get_size()
    scale = min(box_w / sw, box_h / sh)
    return pygame.transform.scale(surf, (max(1, int(sw * scale)), max(1, int(sh * scale))))


def _load_png(name):
    path = os.path.join(EXTERNAL_DIR, name)
    if not os.path.exists(path):
        return None
    try:
        return pygame.image.load(path).convert_alpha()
    except Exception:
        return None


# Danh sách file sprite Kenney cần có (thiếu một file -> bỏ qua cả bộ)
_EXTERNAL_FILES = (
    ["license.txt", "playerShip2_green.png", "ufoGreen.png",
     "enemyRed1.png", "enemyBlue1.png", "enemyGreen1.png",
     "powerupBlue_bolt.png", "powerupGreen_shield.png", "pill_green.png", "powerupRed.png"]
    + [f"laserGreen{i:02d}.png" for i in range(1, 17)]
    + [f"laserRed{i:02d}.png" for i in range(1, 17)]
    + [f"fire{i:02d}.png" for i in range(20)]
    + [f"shield{i}.png" for i in range(1, 4)]
)


def _try_external_sprites():
    """Dùng sprite Kenney CC0 nếu đủ tài liệu. Trả về None nếu thiếu/không đọc được."""
    if not all(os.path.exists(os.path.join(EXTERNAL_DIR, f)) for f in _EXTERNAL_FILES):
        return None

    s = {}
    ship = _load_png("playerShip2_green.png")
    s["player"] = _fit(ship, S.PLAYER_WIDTH, S.PLAYER_HEIGHT)
    s["player_small"] = _fit(ship, 40, 26)
    if s["player"] is None:
        return None  # không đọc được ảnh (thiếu display...) -> dùng phương án dự phòng

    for i, name in enumerate(("enemyRed1.png", "enemyBlue1.png", "enemyGreen1.png")):
        spr = _fit(_load_png(name), S.ALIEN_W, S.ALIEN_H)
        s[f"alien{i}_0"] = spr
        s[f"alien{i}_1"] = spr  # sprite tĩnh, 2 khung giống nhau

    s["ufo"] = _fit(_load_png("ufoGreen.png"), 110, 48)
    s["laser_player"] = [_fit(_load_png(f"laserGreen{i:02d}.png"), 12, 34) for i in range(1, 17)]
    s["laser_enemy"] = [_fit(_load_png(f"laserRed{i:02d}.png"), 12, 34) for i in range(1, 17)]
    s["fire"] = [_fit(_load_png(f"fire{i:02d}.png"), 96, 96) for i in range(20)]
    s["shield"] = [_fit(_load_png(f"shield{i}.png"), 170, 120) for i in range(1, 4)]
    # Một file ảnh hỏng/không đọc được -> bỏ cả bộ, dùng sprite pixel dự phòng
    # (tránh None nằm trong danh sách khung hình gây lỗi khi vẽ).
    required = (s["laser_player"], s["laser_enemy"], s["fire"], s["shield"])
    if any(frames is None or any(f is None for f in frames) for frames in required):
        return None
    s["pu_rapid"] = _fit(_load_png("powerupBlue_bolt.png"), 38, 38)
    s["pu_shield"] = _fit(_load_png("powerupGreen_shield.png"), 38, 38)
    s["pu_life"] = _fit(_load_png("pill_green.png"), 38, 38)
    s["pu_bomb"] = _fit(_load_png("powerupRed.png"), 38, 38)
    s["alien_colors"] = EXTERNAL_ALIEN_COLORS
    return s


def _procedural_sprites():
    """Sprite vẽ bằng code - phương án dự phòng khi không có asset ảnh."""
    s = {}
    ship_palette = {"#": (0, 225, 90), "O": (190, 255, 255)}
    s["player"] = make_surface_from_map(PLAYER_MAP, ship_palette, 7)
    s["player_small"] = make_surface_from_map(PLAYER_MAP, ship_palette, 3)

    for i, (frame_a, frame_b) in enumerate(ALIEN_FRAMES):
        color = ALIEN_COLORS[i]
        s[f"alien{i}_0"] = make_surface_from_map(frame_a, {"#": color}, 6)
        s[f"alien{i}_1"] = make_surface_from_map(frame_b, {"#": color}, 6)

    s["ufo"] = make_surface_from_map(UFO_MAP, {"#": S.PINK}, 6)
    s["laser_player"] = None
    s["laser_enemy"] = None
    s["fire"] = None
    s["shield"] = None
    s["pu_rapid"] = None
    s["pu_shield"] = None
    s["pu_life"] = None
    s["pu_bomb"] = None
    s["alien_colors"] = ALIEN_COLORS
    return s


def build_sprites():
    """Tạo (và ghi nhớ) toàn bộ sprite của game."""
    global _SPRITE_CACHE
    if _SPRITE_CACHE is not None:
        return _SPRITE_CACHE

    s = _try_external_sprites()
    if s is None:
        s = _procedural_sprites()

    # Boss không có trong gói Kenney -> luôn vẽ bằng pixel-art
    s["boss"] = make_surface_from_map(BOSS_MAP, {"#": (255, 70, 70)}, 12)
    s["use_external"] = s.get("laser_player") is not None

    _SPRITE_CACHE = s
    return s


def get_font(size, bold=False):
    """Font chữ hỗ trợ tiếng Việt có dấu, fallback an toàn đa nền tảng."""
    try:
        return pygame.font.SysFont("segoeui,arial,dejavusans,tahoma", size, bold=bold)
    except Exception:
        return pygame.font.Font(None, size)


# ======================================================================
# 2) ÂM THANH - tổng hợp sóng âm, ghi file .wav (thư viện chuẩn wave)
# ======================================================================

def _note_freq(midi):
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def _write_wav(path, samples):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        data = bytearray()
        for smp in samples:
            v = int(max(-1.0, min(1.0, smp)) * 32767)
            data += struct.pack("<h", v)
        w.writeframes(bytes(data))


def _gen_tone(freq, dur, kind="sine", vol=0.4):
    """Một nốt: sine hoặc square, có envelope Attack + Decay."""
    n = int(SAMPLE_RATE * dur)
    out = []
    phase = 0.0
    dphase = 2.0 * math.pi * freq / SAMPLE_RATE
    for i in range(n):
        phase += dphase
        if phase >= 2.0 * math.pi:
            phase -= 2.0 * math.pi
        s = math.sin(phase)
        if kind == "square":
            s = 1.0 if s >= 0 else -1.0
        t = i / n
        env = min(1.0, t / 0.02 + 0.001) * ((1.0 - t) ** 0.5)
        out.append(s * env * vol)
    return out


def _gen_sweep(f0, f1, dur, kind="square", vol=0.4):
    """Tiếng quét tần số - dùng cho tiếng bắn."""
    n = int(SAMPLE_RATE * dur)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / n
        f = f0 + (f1 - f0) * t
        phase += 2.0 * math.pi * f / SAMPLE_RATE
        s = math.sin(phase)
        if kind == "square":
            s = 1.0 if s >= 0 else -1.0
        out.append(s * (1.0 - t) * vol)
    return out


def _gen_noise(dur, vol=0.5, decay=2.0):
    """Nhiễu trắng giảm dần - dùng cho tiếng nổ."""
    n = int(SAMPLE_RATE * dur)
    out = []
    for i in range(n):
        t = i / n
        out.append((random.random() * 2.0 - 1.0) * ((1.0 - t) ** decay) * vol)
    return out


def _gen_music():
    """Nhạc nền chiptune: 4 ô nhịp (Am - F - C - G), lặp vô hạn."""
    bpm = 132
    eighth = (60.0 / bpm) / 2.0
    n_note = int(SAMPLE_RATE * eighth)

    melody = [
        69, 72, 76, 72, 69, 72, 76, 72,   # Am
        65, 69, 72, 69, 65, 69, 72, 69,   # F
        64, 67, 72, 67, 64, 67, 72, 67,   # C
        62, 67, 71, 67, 62, 67, 71, 74,   # G
    ]
    bass = [45, 45, 45, 45, 41, 41, 41, 41, 48, 48, 48, 48, 43, 43, 43, 43]

    total = n_note * len(melody)
    mix = [0.0] * total
    kick = _gen_tone(70, 0.09, "sine", 0.5)
    hat = _gen_noise(0.03, 0.10, 3.0)

    def add(seg, off):
        for i, v in enumerate(seg):
            j = off + i
            if j < total:
                mix[j] += v

    for k, m in enumerate(melody):
        add(_gen_tone(_note_freq(m), eighth, "square", 0.13), k * n_note)
    for k, bm in enumerate(bass):
        add(_gen_tone(_note_freq(bm), eighth * 2, "square", 0.10), k * 2 * n_note)
    for k in range(len(melody)):
        add(kick if k % 2 == 0 else hat, k * n_note)
    return mix


def _build_sfx():
    powerup = []
    for f in (660, 880, 1320):
        powerup += _gen_tone(f, 0.07, "sine", 0.30)
    return {
        "laser": _gen_sweep(1200, 260, 0.12, "square", 0.30),
        "alien_laser": _gen_sweep(520, 150, 0.16, "square", 0.22),
        "explosion": _gen_noise(0.28, 0.45, 2.0),
        "big_explosion": _gen_noise(0.55, 0.55, 1.5),
        "player_hit": _gen_noise(0.40, 0.50, 1.6),
        "powerup": powerup,
        "select": _gen_tone(880, 0.06, "sine", 0.25),
    }


AUDIO_NAMES = ["laser", "alien_laser", "explosion", "big_explosion",
               "player_hit", "powerup", "select", "music"]


def _generate_audio_file(name, path):
    """Tổng hợp 1 file .wav (ghi file tạm rồi đổi tên để không để lại file hỏng)."""
    samples = _gen_music() if name == "music" else _build_sfx()[name]
    tmp = path + ".tmp"
    _write_wav(tmp, samples)
    os.replace(tmp, path)


def ensure_audio_files(force=()):
    """Đảm bảo đủ file .wav trong assets/ (chỉ tổng hợp bù file thiếu/hỏng)."""
    os.makedirs(ASSETS_DIR, exist_ok=True)
    paths = {n: os.path.join(ASSETS_DIR, n + ".wav") for n in AUDIO_NAMES}
    for name, path in paths.items():
        missing = not os.path.exists(path) or os.path.getsize(path) == 0
        if missing or name in force:
            _generate_audio_file(name, path)
    return paths


def load_audio():
    """
    Trả về (sounds, music_path).
    Nếu hệ thống không có thiết bị âm thanh thì trả về (None, None),
    game vẫn chạy bình thường, chỉ im lặng.
    """
    try:
        try:
            pygame.mixer.init(SAMPLE_RATE, -16, 1, 512)
        except pygame.error:
            pygame.mixer.init()
        paths = ensure_audio_files()
    except Exception:
        return None, None

    sounds = {}
    for name, path in paths.items():
        if name == "music":
            continue
        try:
            sounds[name] = pygame.mixer.Sound(path)
        except Exception:
            # File hỏng: tổng hợp lại riêng file đó rồi thử lần nữa
            try:
                _generate_audio_file(name, path)
                sounds[name] = pygame.mixer.Sound(path)
            except Exception:
                pass

    # Nạp sẵn nhạc nền để pygame.mixer.music.play() dùng được ngay
    music_path = paths["music"]
    try:
        pygame.mixer.music.load(music_path)
    except Exception:
        try:
            _generate_audio_file("music", music_path)
            pygame.mixer.music.load(music_path)
        except Exception:
            music_path = None

    return (sounds or None), music_path
