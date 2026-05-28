"""
ui/hud.py — DANCE BATTLE ROBOT
Top HUD (round pill, HP bars), bottom score bar (big timer), hint bar (voice).

All public method signatures match the original so display.py keeps working.
"""

import math
import time as _time
import pygame

from ui.assets import (
    font, pixel_font, display_font,
    BG, WHITE, GOLD, GREY, BLACK, AMBER, INK_DIM, INK_FAINT,
    P1_COLOR, P2_COLOR, TIMER_COLOR,
    HP_GREEN, HP_YELLOW, HP_RED, HP_EMPTY,
    BORDER_HI, BORDER_LO, NEON_GREEN, SURFACE,
    HUD_H, SCORE_BAR_H, HINT_BAR_H,
    BUTTON_W, BUTTON_H,
)


# ─── helpers ─────────────────────────────────────────────────────────────────

def _hp_color(ratio: float) -> tuple:
    if ratio >= 0.7: return HP_GREEN
    if ratio >= 0.4: return HP_YELLOW
    return HP_RED


def _glow_rect(surf, rect, color, alpha=70, expand=8):
    """Soft glow halo around a rect (additive on dark BG)."""
    layer = pygame.Surface((rect.w + expand * 2, rect.h + expand * 2),
                           pygame.SRCALPHA)
    for i in range(3):
        a = max(0, alpha - i * 22)
        e = expand - i * 2
        if e < 0: continue
        r = pygame.Rect(expand - e, expand - e, rect.w + e * 2, rect.h + e * 2)
        pygame.draw.rect(layer, (*color, a), r, border_radius=2)
    surf.blit(layer, (rect.x - expand, rect.y - expand),
              special_flags=pygame.BLEND_PREMULTIPLIED if False else 0)


def _draw_hp_bar(surf, rect: pygame.Rect, ratio: float,
                 color: tuple, fill_left: bool = True) -> None:
    """Thin HP-style bar with end-caps and glow."""
    # backing
    pygame.draw.rect(surf, (0, 0, 0), rect)
    pygame.draw.rect(surf, BORDER_LO, rect, 1)
    inner = rect.inflate(-4, -4)
    pygame.draw.rect(surf, HP_EMPTY, inner)

    ratio = max(0.0, min(1.0, ratio))
    filled_w = int(inner.width * ratio)
    if filled_w > 0:
        if fill_left:
            fill = pygame.Rect(inner.x, inner.y, filled_w, inner.height)
        else:
            fill = pygame.Rect(inner.right - filled_w, inner.y,
                               filled_w, inner.height)
        # gradient: brighter at the leading edge
        for i in range(fill.width):
            t = i / max(1, fill.width - 1)
            shade = tuple(int(c * (0.55 + 0.45 * (t if fill_left else 1 - t)))
                          for c in color)
            x = fill.x + i
            pygame.draw.line(surf, shade, (x, fill.y), (x, fill.bottom - 1))
        # leading highlight
        edge_x = fill.right - 1 if fill_left else fill.x
        pygame.draw.line(surf, WHITE, (edge_x, fill.y),
                         (edge_x, fill.bottom - 1))

    # outer pixel border
    pygame.draw.rect(surf, color, rect, 1)
    # corner ticks
    for cx, cy in [(rect.x, rect.y), (rect.right - 3, rect.y),
                   (rect.x, rect.bottom - 3), (rect.right - 3, rect.bottom - 3)]:
        pygame.draw.rect(surf, GOLD, (cx, cy, 3, 3))


def _glow_text(surf, text, fnt, color, glow_color, cx, cy,
               glow_radius=8, glow_alpha=40) -> pygame.Rect:
    """Multi-pass blur-style glow under a text render."""
    base = fnt.render(text, True, color)
    w, h = base.get_size()
    src = fnt.render(text, True, glow_color)
    for r, a in ((glow_radius, glow_alpha),
                 (max(1, glow_radius // 2), glow_alpha + 20),
                 (max(1, glow_radius // 4), glow_alpha + 40)):
        if r <= 0: continue
        sw, sh = w + r * 2, h + r * 2
        layer = pygame.Surface((sw, sh))
        layer.set_colorkey((0, 0, 0))  # treat black as transparent
        layer.fill((0, 0, 0))
        layer.blit(pygame.transform.smoothscale(src, (sw, sh)), (0, 0))
        layer.set_alpha(a)
        surf.blit(layer, (cx - sw // 2, cy - sh // 2))
    surf.blit(base, (cx - w // 2, cy - h // 2))
    return base.get_rect(center=(cx, cy))


# ─── HUD ─────────────────────────────────────────────────────────────────────

class HUD:
    def __init__(self):
        self._eq_phase = 0.0

    # ── top bar — round pill + HP bars + NEXT/STOP buttons ────────────────────
    def render_top(self, surf, round_num, total_rounds,
                   p1_live=0.0, p2_live=0.0, show_buttons=True):
        w = surf.get_width()
        # Backing — subtle gradient under the bar
        bar = pygame.Rect(0, 0, w, HUD_H)
        pygame.draw.rect(surf, (8, 11, 16), bar)
        for i in range(8):
            a = 14 - i * 2
            if a <= 0: continue
            line_layer = pygame.Surface((w, 1), pygame.SRCALPHA)
            line_layer.fill((*NEON_GREEN, a))
            surf.blit(line_layer, (0, i))
        pygame.draw.line(surf, (28, 34, 44), (0, HUD_H - 1), (w, HUD_H - 1), 1)

        mid = w // 2
        pad = 14
        bar_w = mid - 170

        # ── HP bars
        hp1 = pygame.Rect(pad, 14, bar_w, 22)
        _draw_hp_bar(surf, hp1, p1_live, P1_COLOR, fill_left=True)
        # P1 label + percent under it
        p1_lbl = font(13, bold=True).render("P1", True, P1_COLOR)
        surf.blit(p1_lbl, (pad, hp1.bottom + 4))
        pct1 = font(13, bold=True).render(f"{int(p1_live * 100)}%", True, P1_COLOR)
        surf.blit(pct1, (pad + bar_w - pct1.get_width(), hp1.bottom + 4))

        hp2 = pygame.Rect(w - pad - bar_w, 14, bar_w, 22)
        _draw_hp_bar(surf, hp2, p2_live, P2_COLOR, fill_left=False)
        p2_lbl = font(13, bold=True).render("P2", True, P2_COLOR)
        surf.blit(p2_lbl, (w - pad - p2_lbl.get_width(), hp2.bottom + 4))
        pct2 = font(13, bold=True).render(f"{int(p2_live * 100)}%", True, P2_COLOR)
        surf.blit(pct2, (w - pad - bar_w, hp2.bottom + 4))

        # ── Round pill (center)
        round_txt = f"ROUND {round_num}/{total_rounds}"
        pill_font = display_font(20, bold=True)
        tw, th = pill_font.size(round_txt)
        pill_w = tw + 32
        pill_h = th + 12
        pill = pygame.Rect(mid - pill_w // 2, 8, pill_w, pill_h)

        # outer glow
        for r in range(3, 0, -1):
            layer = pygame.Surface((pill.w + r * 6, pill.h + r * 6), pygame.SRCALPHA)
            pygame.draw.rect(layer, (*NEON_GREEN, 28 // r),
                             (0, 0, layer.get_width(), layer.get_height()),
                             border_radius=2)
            surf.blit(layer, (pill.x - r * 3, pill.y - r * 3))
        pygame.draw.rect(surf, BG, pill)
        pygame.draw.rect(surf, NEON_GREEN, pill, 2)
        text_surf = pill_font.render(round_txt, True, NEON_GREEN)
        surf.blit(text_surf,
                  (pill.centerx - text_surf.get_width() // 2,
                   pill.centery - text_surf.get_height() // 2))

        # round dots under pill
        dots_y = pill.bottom + 6
        dot_count = max(1, min(9, total_rounds))
        gap = 12
        start_x = mid - (dot_count * gap - gap) // 2
        for i in range(dot_count):
            cx = start_x + i * gap
            is_done = i < (round_num - 1)
            is_cur  = i == (round_num - 1)
            if is_done:
                pygame.draw.circle(surf, NEON_GREEN, (cx, dots_y), 4)
            elif is_cur:
                pygame.draw.circle(surf, AMBER, (cx, dots_y), 4, 1)
                # pulse
                pulse = (math.sin(_time.time() * 4) + 1) / 2
                a = int(40 + 60 * pulse)
                glow = pygame.Surface((14, 14), pygame.SRCALPHA)
                pygame.draw.circle(glow, (*AMBER, a), (7, 7), 6)
                surf.blit(glow, (cx - 7, dots_y - 7))
            else:
                pygame.draw.circle(surf, INK_FAINT, (cx, dots_y), 4, 1)

        # ── NEXT / STOP buttons
        buttons = {}
        if show_buttons:
            btn_y = HUD_H - BUTTON_H - 8
            btn_total = BUTTON_W * 2 + 8
            base_x = mid - btn_total // 2
            for i, (label, border_color) in enumerate(
                    [("NEXT", NEON_GREEN), ("STOP", P2_COLOR)]):
                bx = base_x + i * (BUTTON_W + 8)
                rect = pygame.Rect(bx, btn_y, BUTTON_W, BUTTON_H)
                pygame.draw.rect(surf, BG, rect)
                pygame.draw.rect(surf, border_color, rect, 1)
                # inner shadow line for depth
                pygame.draw.line(surf, (*border_color, 80),
                                 (rect.x + 1, rect.y + 1),
                                 (rect.right - 1, rect.y + 1))
                lbl = font(12, bold=True).render(label, True, WHITE)
                surf.blit(lbl, (rect.centerx - lbl.get_width() // 2,
                                rect.centery - lbl.get_height() // 2))
                buttons[label.lower()] = rect
        return buttons

    # ── score / timer bar (bottom, above hints) ───────────────────────────────
    def render_scores(self, surf, p1_live, p2_live,
                      p1_total, p2_total, time_remaining):
        w = surf.get_width()
        h = surf.get_height()
        y0 = h - SCORE_BAR_H - HINT_BAR_H
        bar = pygame.Rect(0, y0, w, SCORE_BAR_H)
        pygame.draw.rect(surf, (6, 8, 12), bar)
        pygame.draw.line(surf, (28, 34, 44), (0, y0), (w, y0), 1)

        mid = w // 2
        cy = y0 + SCORE_BAR_H // 2

        # Big amber timer — glowing
        t_str = f"{max(0.0, time_remaining):.1f}"
        _glow_text(surf, t_str, display_font(40, bold=True),
                   AMBER, AMBER, mid, cy, glow_radius=10, glow_alpha=30)

        # P1 score (left) — pill with subtle border
        s1_lbl = font(11, bold=True).render("SCORE", True, INK_DIM)
        s1_val = display_font(26, bold=True).render(str(p1_total), True, P1_COLOR)
        surf.blit(s1_lbl, (20, cy - 14))
        # glow under value
        _glow_text(surf, str(p1_total), display_font(26, bold=True),
                   P1_COLOR, P1_COLOR, 20 + s1_val.get_width() // 2 + 60,
                   cy + 2, glow_radius=6, glow_alpha=40)

        # P2 score (right)
        s2_lbl = font(11, bold=True).render("SCORE", True, INK_DIM)
        s2_val_text = str(p2_total)
        s2_val = display_font(26, bold=True).render(s2_val_text, True, P2_COLOR)
        lbl_x = w - 20 - s2_lbl.get_width()
        surf.blit(s2_lbl, (lbl_x, cy - 14))
        _glow_text(surf, s2_val_text, display_font(26, bold=True),
                   P2_COLOR, P2_COLOR,
                   lbl_x - 30, cy + 2, glow_radius=6, glow_alpha=40)

    # ── hint bar (bottom) — voice listening + per-player hints ────────────────
    def render_hints(self, surf, p1_hints, p2_hints):
        w = surf.get_width()
        h = surf.get_height()
        y0 = h - HINT_BAR_H
        pygame.draw.rect(surf, (4, 6, 10), pygame.Rect(0, y0, w, HINT_BAR_H))
        cy = y0 + HINT_BAR_H // 2

        # P1 hint (left)
        p1_str = ("  |  ".join(p1_hints[:2])) if p1_hints else "Stand in position!"
        p1_txt = font(12).render("> " + p1_str, True, P1_COLOR)
        surf.blit(p1_txt, (14, cy - p1_txt.get_height() // 2))

        # P2 hint (right)
        p2_str = ("  |  ".join(p2_hints[:2])) if p2_hints else "Stand in position!"
        p2_txt = font(12).render(p2_str + " <", True, P2_COLOR)
        surf.blit(p2_txt, (w - 14 - p2_txt.get_width(),
                           cy - p2_txt.get_height() // 2))

        # Centre listening indicator with animated EQ bars
        self._eq_phase += 0.18
        mic_x = w // 2 - 60
        # red mic dot
        dot_pulse = (math.sin(_time.time() * 5) + 1) / 2
        dot_r = 4
        glow = pygame.Surface((16, 16), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*P2_COLOR, int(60 + 60 * dot_pulse)),
                           (8, 8), 7)
        surf.blit(glow, (mic_x - 8, cy - 8))
        pygame.draw.circle(surf, P2_COLOR, (mic_x, cy), dot_r)

        listen_txt = font(11, bold=True).render("LISTENING", True, INK_DIM)
        surf.blit(listen_txt, (mic_x + 10, cy - listen_txt.get_height() // 2))

        # equalizer bars to the right of the LISTENING label
        eq_x = mic_x + 10 + listen_txt.get_width() + 8
        for i in range(5):
            phase = self._eq_phase + i * 0.7
            hgt = int(3 + (math.sin(phase) + 1) * 5)
            bar = pygame.Rect(eq_x + i * 4, cy + 6 - hgt, 3, hgt)
            pygame.draw.rect(surf, NEON_GREEN, bar)
