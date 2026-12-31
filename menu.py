# -*- coding: utf-8 -*-
"""Các màn menu đơn giản, điều hướng bằng phím (Lên/Xuống + Enter, ESC quay lại)."""

import math

import pygame

import settings as S


class Menu:
    # Kích thước nút menu
    BUTTON_W = 560
    BUTTON_H = 68
    BUTTON_GAP = 20

    def __init__(self, title, options):
        self.title = title
        self.options = options
        self.index = 0
        self.subtitle = ""

    def handle_event(self, event):
        """Trả về (loại_hành_động, vị_trí); loại là None nếu không có gì xảy ra."""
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
             title=None, title_color=S.WHITE, show_back=True):
        title = title if title is not None else self.title
        cx = S.WIDTH // 2

        # Tiêu đề (có bóng cho đẹp, bồng bềnh theo thời gian)
        title_surf = font_title.render(title, True, title_color)
        shadow = font_title.render(title, True, (35, 35, 70))
        bob = int(math.sin(time * 2.0) * 8)
        cy = 240 + bob
        screen.blit(shadow, shadow.get_rect(center=(cx + 4, cy + 4)))
        screen.blit(title_surf, title_surf.get_rect(center=(cx, cy)))

        # Phụ đề (điểm, kỷ lục...)
        if self.subtitle:
            sub = font_opt.render(self.subtitle, True, S.GREY)
            screen.blit(sub, sub.get_rect(center=(cx, cy + title_surf.get_height() // 2 + 34)))

        # Các lựa chọn - nút hình thang cân (nhọn trên, rộng dưới)
        n = len(self.options)
        total_h = n * self.BUTTON_H + (n - 1) * self.BUTTON_GAP
        y = 570 - total_h // 2
        for i, opt in enumerate(self.options):
            rect = pygame.Rect(cx - self.BUTTON_W // 2, y,
                               self.BUTTON_W, self.BUTTON_H)
            self._draw_button(screen, rect, i == self.index, font_opt, opt)
            y += self.BUTTON_H + self.BUTTON_GAP

        # Hướng dẫn chung
        hint_text = "Lên/Xuống: di chuyển   |   Enter: chọn"
        if show_back:
            hint_text += "   |   ESC: quay lại"
        else:
            hint_text += "   |   M: âm thanh   |   F11: toàn màn hình"
        hint = hint_font.render(hint_text, True, (120, 120, 145))
        screen.blit(hint, hint.get_rect(center=(cx, S.HEIGHT - 56)))

    def _draw_button(self, screen, rect, selected, font, text):
        """Vẽ nút hình thang cân: cạnh trên nhọn hơn cạnh dưới 2 bên."""
        if selected:
            rect = rect.inflate(18, 8)  # nút đang chọn phóng to hơn chút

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
