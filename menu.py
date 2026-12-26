# -*- coding: utf-8 -*-
"""Cac man menu don gian, dieu huong bang phim (Len/Xuong + Enter, ESC quay lai)."""

import math

import pygame

import settings as S


class Menu:
    def __init__(self, title, options):
        self.title = title
        self.options = options
        self.index = 0
        self.subtitle = ""

    def handle_event(self, event):
        """Tra ve (loai_hanh_dong, vi_tri); loai la None khong co gi happened."""
        if event.key in (pygame.K_UP, pygame.K_w):
            self.index = (self.index - 1) % len(self.options)
            return ("move", self.index)
        if event.key in (pygame.K_DOWN, pygame.K_s):
            self.index = (self.index + 1) % len(self.options)
            return ("move", self.index)
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            return ("select", self.index)
        if event.key == pygame.K_ESCAPE:
            return ("back", self.index)
        return (None, self.index)

    def draw(self, screen, font_title, font_opt, hint_font, time,
             title=None, title_color=S.WHITE):
        title = title if title is not None else self.title
        cx = S.WIDTH // 2

        # Tieu de (co bong cho dep, bop long theo thoi gian)
        title_surf = font_title.render(title, True, title_color)
        shadow = font_title.render(title, True, (35, 35, 70))
        bob = int(math.sin(time * 2.0) * 8)
        cy = 240 + bob
        screen.blit(shadow, shadow.get_rect(center=(cx + 4, cy + 4)))
        screen.blit(title_surf, title_surf.get_rect(center=(cx, cy)))

        # Phu de (diem, ky luc...)
        if self.subtitle:
            sub = font_opt.render(self.subtitle, True, S.GREY)
            screen.blit(sub, sub.get_rect(center=(cx, cy + title_surf.get_height() // 2 + 34)))

        # Cac lua chon - nut hinh thang can (nhon tren, rong duoi)
        n = len(self.options)
        total_h = n * self.BUTTON_H + (n - 1) * self.BUTTON_GAP
        y = 570 - total_h // 2
        for i, opt in enumerate(self.options):
            rect = pygame.Rect(cx - self.BUTTON_W // 2, y,
                               self.BUTTON_W, self.BUTTON_H)
            self._draw_button(screen, rect, i == self.index, font_opt, opt)
            y += self.BUTTON_H + self.BUTTON_GAP

        # Huong dan chung
        hint = hint_font.render(
            "Len/Xuong: di chuyen   |   Enter: chon   |   ESC: quay lai",
            True, (95, 95, 115))
        screen.blit(hint, hint.get_rect(center=(cx, S.HEIGHT - 56)))

    # Kich thuoc nut menu
    BUTTON_W = 560
    BUTTON_H = 68
    BUTTON_GAP = 20

    def _draw_button(self, screen, rect, selected, font, text):
        """Ve nut hinh thang can: canh tren nhon hon canh duoi 2 ben."""
        if selected:
            rect = rect.inflate(18, 8)  # nut dang chon phong to hon tí

        inset = 26
        points = [
            (rect.left + inset, rect.top),
            (rect.right - inset, rect.top),
            (rect.right, rect.bottom),
            (rect.left, rect.bottom),
        ]
        if selected:
            fill = (35, 55, 95)
            border = S.YELLOW
            text_color = S.YELLOW
            line = 3
        else:
            fill = (18, 22, 38)
            border = (95, 95, 125)
            text_color = (205, 205, 220)
            line = 2

        pygame.draw.polygon(screen, fill, points)
        pygame.draw.polygon(screen, border, points, line)
        surf = font.render(text, True, text_color)
        screen.blit(surf, surf.get_rect(center=rect.center))
