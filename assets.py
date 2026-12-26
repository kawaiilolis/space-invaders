# -*- coding: utf-8 -*-
"""
Module tai nguyen (asset) cho game Space Invaders.

Nguyen tac:
1) Sprite hinh anh
   - Uu tien dung sprite Kenney (giay phep CC0 - muon merit khong can ghi cong)
     tai trong thu muc assets/kenney/.
   - Neu thieu bat ky file nao (hoac copy game di cho khong kem asset),
     tu dong chuyen sang sprite pixel-art duoc VE BANG CODE theo ban do pixel.
2) Am thanh
   - Chuong trinh nhac + hieu ung duoc TONG HOP BANG CODE (song square/sine/noise),
     ghi ra file .wav thuoc thu muc assets/ lan chay dau tien, luu lai lan sau.

Vi vay game luon chay duoc, ke ca khi khong co mang.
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
# 1) SPRITE PIXEL (du phong khi khong co asset anh)
#    '#' la o mau chinh, 'O' la o mau phu, '.' trong suot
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

# 3 kieu alien, moi kieu 2 khung hình (doi khung cho song dong)
ALIEN_FRAMES = [
    # Kieu 0 - tren cung, 30 diem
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
    # Kieu 1 - giua, 20 diem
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
    # Kieu 2 - duoi, 10 diem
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

# Mau hat no tuong ung voi sprite Kenney (do / xanh duong / xanh la)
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
    """Chuyen ban do pixel thanh pygame.Surface trong suot."""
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
    """Thu nho sprite vao trong kich thuoc cho truoc, giu ti le."""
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


# Danh sách file sprite Kenney can co (thieu mot file -> ca bo vuot qua)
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
    """Dung sprite Kenney CC0 neu du tai lieu. Tra ve None neu thieu/khong doc duoc."""
    if not all(os.path.exists(os.path.join(EXTERNAL_DIR, f)) for f in _EXTERNAL_FILES):
        return None

    s = {}
    ship = _load_png("playerShip2_green.png")
    s["player"] = _fit(ship, S.PLAYER_WIDTH, S.PLAYER_HEIGHT)
    s["player_small"] = _fit(ship, 40, 26)
    if s["player"] is None:
        return None  # khong doc duoc anh (thieu display...) -> dung phuong an du phong

    for i, name in enumerate(("enemyRed1.png", "enemyBlue1.png", "enemyGreen1.png")):
        spr = _fit(_load_png(name), S.ALIEN_W, S.ALIEN_H)
        s[f"alien{i}_0"] = spr
        s[f"alien{i}_1"] = spr  # sprite tinh, 2 khung giong nhau

    s["ufo"] = _fit(_load_png("ufoGreen.png"), 110, 48)
    s["laser_player"] = [_fit(_load_png(f"laserGreen{i:02d}.png"), 12, 34) for i in range(1, 17)]
    s["laser_enemy"] = [_fit(_load_png(f"laserRed{i:02d}.png"), 12, 34) for i in range(1, 17)]
    s["fire"] = [_fit(_load_png(f"fire{i:02d}.png"), 96, 96) for i in range(20)]
    s["shield"] = [_fit(_load_png(f"shield{i}.png"), 170, 120) for i in range(1, 4)]
    s["pu_rapid"] = _fit(_load_png("powerupBlue_bolt.png"), 38, 38)
    s["pu_shield"] = _fit(_load_png("powerupGreen_shield.png"), 38, 38)
    s["pu_life"] = _fit(_load_png("pill_green.png"), 38, 38)
    s["pu_bomb"] = _fit(_load_png("powerupRed.png"), 38, 38)
    s["alien_colors"] = EXTERNAL_ALIEN_COLORS
    return s


def _procedural_sprites():
    """Sprite ve bang code - phuong an du phong khi khong co asset anh."""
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

    # Boss khong co trong goi Kenney -> luon ve bang pixel-art
    s["boss"] = make_surface_from_map(BOSS_MAP, {"#": (255, 70, 70)}, 12)
    s["use_external"] = s.get("laser_player") is not None

    _SPRITE_CACHE = s
    return s


def get_font(size, bold=False):
    """Font chu voi fallback an toan (text trong game dung tieng Viet khong dau)."""
    try:
        return pygame.font.SysFont("segoeui", size, bold=bold)
    except Exception:
        return pygame.font.Font(None, size)


# ======================================================================
# 2) AM THANH - tong hop song am, ghi file .wav (thu vien chuan wave)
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
    """Mot not: sine hoac square, co envelope Attack + Decay."""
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
    """Tieng quat tan so - dung cho tieng ban."""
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
    """Nhieu trang giam dan - dung cho tieng no."""
    n = int(SAMPLE_RATE * dur)
    out = []
    for i in range(n):
        t = i / n
        out.append((random.random() * 2.0 - 1.0) * ((1.0 - t) ** decay) * vol)
    return out


def _gen_music():
    """Nhac nen chiptune: 4 o nhac (Am - F - C - G), lap vo han."""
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


def ensure_audio_files():
    """Dam bao du file .wav trong assets/ (thieu thi tong hop bu)."""
    os.makedirs(ASSETS_DIR, exist_ok=True)
    names = ["laser", "alien_laser", "explosion", "big_explosion",
             "player_hit", "powerup", "select", "music"]
    paths = {n: os.path.join(ASSETS_DIR, n + ".wav") for n in names}

    if any(not os.path.exists(p) for p in paths.values()):
        for name, samples in _build_sfx().items():
            _write_wav(paths[name], samples)
        _write_wav(paths["music"], _gen_music())
    return paths


def load_audio():
    """
    Tra ve (sounds, music_path).
    Neu he thong khong co thiet bi am thanh thi tra ve (None, None),
    game van chay binh thuong, chi yen lang.
    """
    try:
        try:
            pygame.mixer.init(SAMPLE_RATE, -16, 1, 512)
        except pygame.error:
            pygame.mixer.init()
        paths = ensure_audio_files()
        sounds = {n: pygame.mixer.Sound(p) for n, p in paths.items() if n != "music"}
        return sounds, paths["music"]
    except Exception:
        return None, None
