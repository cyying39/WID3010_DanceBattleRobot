"""
ui/display.py — DANCE BATTLE ROBOT
DisplayManager: composes camera panels, target panel, HUD and full-screen
overlays (idle, countdown, round-result, game-over).

Drop-in replacement for the original; preserves every public method
signature so the rest of the codebase keeps working.
"""

from __future__ import annotations
import math
import time as _time
import cv2
import numpy as np
import pygame

from ui.assets import (
    font, pixel_font, display_font,
    BG, WHITE, GOLD, BLACK, GREY, AMBER, INK_DIM, INK_FAINT, SURFACE,
    P1_COLOR, P2_COLOR, GREEN_OK, RED_BAD, TIMER_COLOR,
    BORDER_HI, BORDER_LO, PANEL_BG,
    NEON_GREEN, CENTER_LINE_COLOR,
    HUD_H, SCORE_BAR_H, HINT_BAR_H,
    PLAYER_PANEL_W, TARGET_PANEL_W,
    P1_PANEL_X, TARGET_PANEL_X, P2_PANEL_X,
)
from ui.hud import HUD, _glow_text
from utils.drawing import draw_skeleton_on_frame


# ─── cached surfaces ─────────────────────────────────────────────────────────

_scanline_surf: pygame.Surface | None = None
_grid_floor_surf: pygame.Surface | None = None


def _get_scanlines(w: int, h: int) -> pygame.Surface:
    global _scanline_surf
    if _scanline_surf is None or _scanline_surf.get_size() != (w, h):
        _scanline_surf = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(0, h, 3):
            pygame.draw.line(_scanline_surf, (0, 0, 0, 38), (0, y), (w, y))
    return _scanline_surf


def _get_grid_floor(w: int, h: int) -> pygame.Surface:
    """Perspective-projected grid for the title screen floor."""
    global _grid_floor_surf
    if _grid_floor_surf is None or _grid_floor_surf.get_size() != (w, h):
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        rows = 14
        for i in range(rows):
            t = i / (rows - 1)            # 0 at top → 1 at bottom
            y = int(h * (t ** 1.8))       # accelerate downward
            a = int(20 + 110 * t)         # fade brighter near bottom
            pygame.draw.line(s, (*NEON_GREEN, a), (0, y), (w, y), 1)
        # vanishing-point verticals
        cx = w // 2
        cols = 22
        for c in range(cols + 1):
            x_bot = int((c / cols) * w * 2 - w / 2)
            pygame.draw.line(s, (*NEON_GREEN, 80), (cx, 0), (x_bot, h), 1)
        _grid_floor_surf = s
    return _grid_floor_surf


# ─── drawing helpers ─────────────────────────────────────────────────────────

def _corner_brackets(surf: pygame.Surface, rect: pygame.Rect,
                     color: tuple, length: int = 14, thickness: int = 2) -> None:
    """Four L-shaped gold corner brackets, sitting OUTSIDE the rect edge."""
    x, y, r, b = rect.left, rect.top, rect.right, rect.bottom
    # top-left
    pygame.draw.line(surf, color, (x, y), (x + length, y), thickness)
    pygame.draw.line(surf, color, (x, y), (x, y + length), thickness)
    # top-right
    pygame.draw.line(surf, color, (r, y), (r - length, y), thickness)
    pygame.draw.line(surf, color, (r, y), (r, y + length), thickness)
    # bottom-left
    pygame.draw.line(surf, color, (x, b), (x + length, b), thickness)
    pygame.draw.line(surf, color, (x, b), (x, b - length), thickness)
    # bottom-right
    pygame.draw.line(surf, color, (r, b), (r - length, b), thickness)
    pygame.draw.line(surf, color, (r, b), (r, b - length), thickness)


def _pixel_border(surf: pygame.Surface, rect: pygame.Rect,
                  color: tuple, thickness: int = 2) -> None:
    """Thin border with gold corner ticks (original look, kept for compat)."""
    pygame.draw.rect(surf, color, rect, thickness)
    cs = 5
    for cx, cy in [(rect.x, rect.y), (rect.right - cs, rect.y),
                   (rect.x, rect.bottom - cs), (rect.right - cs, rect.bottom - cs)]:
        pygame.draw.rect(surf, GOLD, (cx, cy, cs, cs))


def _glow_border(surf, rect, color, thickness=2, glow_alpha=30, expand=10):
    layer = pygame.Surface((rect.w + expand * 2, rect.h + expand * 2),
                           pygame.SRCALPHA)
    for i in range(3):
        e = expand - i * 3
        if e <= 0: continue
        a = max(0, glow_alpha - i * 8)
        pygame.draw.rect(layer, (*color, a),
                         (expand - e, expand - e,
                          rect.w + e * 2, rect.h + e * 2), 2)
    surf.blit(layer, (rect.x - expand, rect.y - expand))
    pygame.draw.rect(surf, color, rect, thickness)


def _neon_text(surf, text, fnt, text_color, glow_color, cx, cy,
               glow_r: int = 10) -> pygame.Rect:
    """Multi-pass glow text — public for back-compat."""
    return _glow_text(surf, text, fnt, text_color, glow_color,
                      cx, cy, glow_radius=glow_r, glow_alpha=34)


def _vertical_grad(surf, rect, top_alpha=0, bottom_alpha=220,
                   color=(0, 0, 0)):
    """Vertical alpha gradient inside `rect` for fading overlays."""
    h = rect.height
    layer = pygame.Surface((rect.w, h), pygame.SRCALPHA)
    for y in range(h):
        t = y / max(1, h - 1)
        a = int(top_alpha + (bottom_alpha - top_alpha) * t)
        pygame.draw.line(layer, (*color, a), (0, y), (rect.w - 1, y))
    surf.blit(layer, (rect.x, rect.y))


def _draw_triangles(surf, cx, cy):
    """Small directional triangles around the DANCE/BATTLE title."""
    s = 10
    gap = 36
    pygame.draw.polygon(surf, NEON_GREEN,
                        [(cx - gap, cy),
                         (cx - gap + s, cy - s // 2),
                         (cx - gap + s, cy + s // 2)])
    pygame.draw.polygon(surf, NEON_GREEN,
                        [(cx + gap, cy),
                         (cx + gap - s, cy - s // 2),
                         (cx + gap - s, cy + s // 2)])
    pygame.draw.polygon(surf, P2_COLOR,
                        [(cx - s // 2, cy - gap),
                         (cx + s // 2, cy - gap),
                         (cx, cy - gap - s)])
    pygame.draw.polygon(surf, P2_COLOR,
                        [(cx - s // 2, cy + gap),
                         (cx + s // 2, cy + gap),
                         (cx, cy + gap + s)])


def _draw_stars(surf, stars, cx, cy, color, size: int = 18) -> None:
    """Five stars centred at (cx, cy), filled up to `stars`."""
    total = 5
    gap = size + 4
    start_x = cx - (total * gap) // 2
    fnt = font(size)
    for i in range(total):
        ch = "*" if i < stars else "-"
        clr = color if i < stars else INK_FAINT
        s = fnt.render(ch, True, clr)
        surf.blit(s, (start_x + i * gap, cy - s.get_height() // 2))


def _judgement_for(ratio: float) -> tuple[str, tuple]:
    """Map 0-1 accuracy onto a label + colour, matching the HTML mock."""
    pct = ratio * 100
    if pct >= 90: return "PERFECT", NEON_GREEN
    if pct >= 75: return "GREAT",   AMBER
    if pct >= 55: return "GOOD",    P1_COLOR
    if pct >= 30: return "OK",      INK_DIM
    return "MISS", P2_COLOR


def _mini_bar(surf, rect: pygame.Rect, ratio: float, color: tuple):
    """Tiny horizontal bar used in scoreboards."""
    pygame.draw.rect(surf, (10, 14, 20), rect)
    pygame.draw.rect(surf, BORDER_LO, rect, 1)
    inner = rect.inflate(-2, -2)
    w = int(inner.width * max(0.0, min(1.0, ratio)))
    if w > 0:
        pygame.draw.rect(surf, color, (inner.x, inner.y, w, inner.height))


# ─── Display Manager ─────────────────────────────────────────────────────────

class DisplayManager:
    def __init__(self, width: int, height: int, fps: int):
        self._w   = width
        self._h   = height
        self._fps = fps
        self._screen: pygame.Surface | None = None
        self._clock:  pygame.time.Clock | None = None
        self._hud = HUD()
        self._button_rects: dict[str, pygame.Rect] = {}
        self._t0 = _time.time()       # used for subtle animations

    def init(self) -> None:
        pygame.init()
        self._screen = pygame.display.set_mode((self._w, self._h))
        pygame.display.set_caption("DANCE BATTLE ROBOT")
        self._clock = pygame.time.Clock()

    def get_button_rects(self) -> dict[str, pygame.Rect]:
        return self._button_rects

    # ── Main render ───────────────────────────────────────────────────────────

    def render_frame(
        self,
        state_name: str,
        round_num: int,
        total_rounds: int,
        p1_frame, p2_frame,
        p1_result, p2_result,
        target_surface,
        p1_score: float,
        p2_score: float,
        p1_hints: list[str], p2_hints: list[str],
        time_remaining: float,
        p1_total: int, p2_total: int,
    ) -> None:
        self._screen.fill(BG)

        panel_y = HUD_H
        panel_h = self._h - HUD_H - SCORE_BAR_H - HINT_BAR_H

        # Side panels
        self._draw_camera_panel(
            p1_frame, p1_result,
            pygame.Rect(P1_PANEL_X, panel_y, PLAYER_PANEL_W, panel_h),
            "PLAYER 1", P1_COLOR, p1_score, side="left",
        )
        self._draw_target_panel(
            target_surface,
            pygame.Rect(TARGET_PANEL_X, panel_y, TARGET_PANEL_W, panel_h),
        )
        self._draw_camera_panel(
            p2_frame, p2_result,
            pygame.Rect(P2_PANEL_X, panel_y, PLAYER_PANEL_W, panel_h),
            "PLAYER 2", P2_COLOR, p2_score, side="right",
        )

        # HUD on top of everything
        self._button_rects = self._hud.render_top(
            self._screen, round_num, total_rounds, p1_score, p2_score,
            show_buttons=(state_name not in ("JUDGING", "COUNTDOWN")),
        )
        self._hud.render_scores(self._screen, p1_score, p2_score,
                                p1_total, p2_total, time_remaining)
        self._hud.render_hints(self._screen, p1_hints, p2_hints)

        # Full-screen overlays
        if state_name == "IDLE":
            self._draw_idle_overlay()
        elif state_name == "COUNTDOWN":
            self._draw_countdown_overlay(int(max(1, round(time_remaining))))

    # ── Camera panels ─────────────────────────────────────────────────────────

    def _draw_camera_panel(self, frame, result, rect: pygame.Rect,
                           label: str, color: tuple,
                           live_ratio: float, side: str = "left") -> None:
        pygame.draw.rect(self._screen, PANEL_BG, rect)

        if frame is not None:
            display_frame = frame.copy()
            if result is not None:
                draw_skeleton_on_frame(display_frame, result.landmarks)
            resized = cv2.resize(display_frame, (rect.width, rect.height))
            surf = self._bgr_to_surface(resized)
            surf.blit(_get_scanlines(rect.width, rect.height), (0, 0))
            self._screen.blit(surf, (rect.x, rect.y))
            # Subtle player tint
            tint = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            tint.fill((*color, 16))
            self._screen.blit(tint, (rect.x, rect.y))
        else:
            # No-signal placeholder
            tag = font(13, bold=True).render("-- NO SIGNAL --", True, GREY)
            self._screen.blit(tag, (rect.centerx - tag.get_width() // 2,
                                    rect.centery - 12))
            nd = font(12).render("WAITING FOR PLAYER", True, INK_FAINT)
            self._screen.blit(nd, (rect.centerx - nd.get_width() // 2,
                                   rect.centery + 8))

        # ── Header bar with player label
        hdr = pygame.Rect(rect.x, rect.y, rect.width, 26)
        pygame.draw.rect(self._screen, (0, 0, 0), hdr)
        pygame.draw.line(self._screen, color,
                         (rect.x, rect.y + 26), (rect.right, rect.y + 26), 1)
        lbl = display_font(18, bold=True).render(label, True, color)
        self._screen.blit(lbl, (rect.x + 12, rect.y + 4))

        # ── Live percent (big) + judgement + combo, opposite side from label
        pct_int = int(live_ratio * 100)
        pct_y = rect.y + 38
        if side == "left":
            x_anchor = rect.x + 12
            text_align = "left"
        else:
            x_anchor = rect.right - 12
            text_align = "right"

        big = display_font(38, bold=True).render(f"{pct_int}%", True, color)
        if text_align == "left":
            self._screen.blit(big, (x_anchor, pct_y))
        else:
            self._screen.blit(big, (x_anchor - big.get_width(), pct_y))
        # subtle glow
        _glow_text(self._screen, f"{pct_int}%", display_font(38, bold=True),
                   color, color,
                   x_anchor + big.get_width() // 2 if text_align == "left"
                   else x_anchor - big.get_width() // 2,
                   pct_y + big.get_height() // 2,
                   glow_radius=6, glow_alpha=30)

        # Judgement label under the percent
        judge_text, judge_color = _judgement_for(live_ratio)
        j_y = pct_y + big.get_height() + 2
        j_surf = display_font(18, bold=True).render(judge_text, True, judge_color)
        if text_align == "left":
            self._screen.blit(j_surf, (x_anchor, j_y))
        else:
            self._screen.blit(j_surf, (x_anchor - j_surf.get_width(), j_y))

        # Combo
        combo = max(1, pct_int // 25)
        c_surf = font(11, bold=True).render(f"COMBO ×{combo}", True, INK_DIM)
        c_y = j_y + j_surf.get_height() + 4
        if text_align == "left":
            self._screen.blit(c_surf, (x_anchor, c_y))
        else:
            self._screen.blit(c_surf, (x_anchor - c_surf.get_width(), c_y))

        # "LOCK ACQUIRED" tag — only when accuracy is high enough
        if live_ratio > 0.6:
            lock_text = "↑ LOCK ACQUIRED" if side == "left" else "LOCK ACQUIRED ↑"
            l_surf = font(10, bold=True).render(lock_text, True, NEON_GREEN)
            l_y = c_y + c_surf.get_height() + 2
            if text_align == "left":
                self._screen.blit(l_surf, (x_anchor, l_y))
            else:
                self._screen.blit(l_surf, (x_anchor - l_surf.get_width(), l_y))

        # Border + corner brackets
        _pixel_border(self._screen, rect, color, thickness=2)
        _corner_brackets(self._screen, rect.inflate(-6, -6),
                         AMBER, length=12, thickness=2)

    # ── Target panel ──────────────────────────────────────────────────────────

    def _draw_target_panel(self, target_surface, rect: pygame.Rect) -> None:
        pygame.draw.rect(self._screen, (2, 4, 7), rect)

        if target_surface is not None:
            scaled = pygame.transform.scale(target_surface,
                                            (rect.width, rect.height))
            self._screen.blit(scaled, (rect.x, rect.y))
        else:
            # Placeholder striping when no image is loaded yet
            for y in range(0, rect.height, 6):
                pygame.draw.line(self._screen, (10, 14, 20),
                                 (rect.x, rect.y + y),
                                 (rect.right, rect.y + y))

        # Bottom gradient so any caption text sits on a legible base
        grad_rect = pygame.Rect(rect.x, rect.bottom - 110, rect.width, 110)
        _vertical_grad(self._screen, grad_rect, 0, 200, (2, 4, 7))

        # Header bar
        hdr = pygame.Rect(rect.x, rect.y, rect.width, 26)
        pygame.draw.rect(self._screen, BLACK, hdr)
        hdr_txt = pixel_font(18).render("- TARGET POSE -", True, NEON_GREEN)
        self._screen.blit(hdr_txt,
                          (rect.centerx - hdr_txt.get_width() // 2, rect.y + 4))
        pygame.draw.line(self._screen, NEON_GREEN,
                         (rect.x, rect.y + 26), (rect.right, rect.y + 26), 1)

        # Border + gold corner brackets sitting on top
        _pixel_border(self._screen, rect, NEON_GREEN, thickness=2)
        _corner_brackets(self._screen, rect, AMBER, length=16, thickness=2)

    # ── Idle / Insert Coin overlay ────────────────────────────────────────────

    def _draw_idle_overlay(self) -> None:
        # Dim the whole screen
        overlay = pygame.Surface((self._w, self._h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 235))
        self._screen.blit(overlay, (0, 0))

        # Animated grid floor (lower half)
        gf = _get_grid_floor(self._w, self._h // 2)
        # scroll the floor with time for a subtle parallax
        offset = int((_time.time() * 30) % 30)
        floor_rect = pygame.Rect(0, self._h // 2 - offset, self._w, self._h // 2)
        self._screen.blit(gf, floor_rect.topleft)

        # Side accent stripes (cyan / red), like the HTML
        stripe_y0 = int(self._h * 0.30)
        stripe_y1 = int(self._h * 0.70)
        pygame.draw.line(self._screen, P1_COLOR,
                         (16, stripe_y0), (16, stripe_y1), 2)
        pygame.draw.line(self._screen, P2_COLOR,
                         (self._w - 16, stripe_y0),
                         (self._w - 16, stripe_y1), 2)

        # HI-SCORE strip at the top of the panel area
        strip_y = HUD_H + 22
        items = [
            ("HI-SCORE",   "04 / 920 PTS", AMBER),
            ("SESSION",    "247",          INK_DIM),
            ("NODE",       "ONLINE",       NEON_GREEN),
        ]
        text_lines = []
        for k, v, c in items:
            kl = font(11, bold=True).render(k, True, INK_DIM)
            vl = font(11, bold=True).render(v, True, c)
            text_lines.append((kl, vl))
        widths = [a.get_width() + 6 + b.get_width() for a, b in text_lines]
        gap = 48
        total = sum(widths) + gap * (len(widths) - 1)
        x = self._w // 2 - total // 2
        for (kl, vl), wpx in zip(text_lines, widths):
            self._screen.blit(kl, (x, strip_y))
            self._screen.blit(vl, (x + kl.get_width() + 6, strip_y))
            x += wpx + gap

        # Title block
        mid = self._w // 2
        cy = self._h // 2 - 160

        _draw_triangles(self._screen, mid, cy - 14)
        cy += 8

        _neon_text(self._screen, "DANCE", pixel_font(112),
                   NEON_GREEN, NEON_GREEN, mid, cy, glow_r=16)
        cy += 110

        _neon_text(self._screen, "BATTLE", pixel_font(112),
                   P2_COLOR, P2_COLOR, mid, cy, glow_r=16)
        cy += 110

        # Player instructions
        p1 = font(13).render("PLAYER 1  —  stand on the  LEFT", True, P1_COLOR)
        p2 = font(13).render("PLAYER 2  —  stand on the  RIGHT", True, P2_COLOR)
        self._screen.blit(p1, (mid - p1.get_width() // 2, cy))
        cy += 22
        self._screen.blit(p2, (mid - p2.get_width() // 2, cy))
        cy += 38

        # INSERT COIN button (pulses)
        pulse = (math.sin(_time.time() * 3) + 1) / 2
        btn_w, btn_h = 290, 50
        btn_rect = pygame.Rect(mid - btn_w // 2, cy, btn_w, btn_h)
        # outer glow
        glow_layer = pygame.Surface((btn_w + 40, btn_h + 40), pygame.SRCALPHA)
        pygame.draw.rect(glow_layer, (*NEON_GREEN, int(30 + 40 * pulse)),
                         (0, 0, btn_w + 40, btn_h + 40), 4)
        self._screen.blit(glow_layer, (btn_rect.x - 20, btn_rect.y - 20))
        pygame.draw.rect(self._screen, BG, btn_rect)
        pygame.draw.rect(self._screen, NEON_GREEN, btn_rect, 2)
        # corner notches
        _corner_brackets(self._screen, btn_rect.inflate(8, 8),
                         NEON_GREEN, length=8, thickness=2)
        coin = pixel_font(30).render("▸ START GAME", True, WHITE)
        self._screen.blit(coin, (mid - coin.get_width() // 2,
                                 btn_rect.centery - coin.get_height() // 2))
        cy += btn_h + 18

        sub = font(12).render("or say  'START GAME'   /   press  SPACE",
                              True, GREY)
        self._screen.blit(sub, (mid - sub.get_width() // 2, cy))

        # Bottom marquee
        marquee = font(11).render(
            "▸  BEST OF 5 ROUNDS  ·  STRIKE THE TARGET POSE  ·  "
            "HOLD IT TO SCORE  ·  HIGHEST ACCURACY WINS  ◂",
            True, INK_FAINT)
        self._screen.blit(marquee, (mid - marquee.get_width() // 2,
                                    self._h - HINT_BAR_H - 28))

    # ── Countdown overlay ─────────────────────────────────────────────────────

    def _draw_countdown_overlay(self, number: int) -> None:
        overlay = pygame.Surface((self._w, self._h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self._screen.blit(overlay, (0, 0))

        mid = self._w // 2
        cy  = self._h // 2

        # ring around the number
        ring_r = 130
        for i in range(3):
            pygame.draw.circle(self._screen, (*AMBER, 0),
                               (mid, cy), ring_r + i * 6, 1)
        pygame.draw.circle(self._screen, AMBER, (mid, cy), ring_r, 2)
        _corner_brackets(self._screen,
                         pygame.Rect(mid - ring_r - 14, cy - ring_r - 14,
                                     (ring_r + 14) * 2, (ring_r + 14) * 2),
                         AMBER, length=18, thickness=2)

        if number > 0:
            _neon_text(self._screen, str(number), pixel_font(220),
                       AMBER, AMBER, mid, cy, glow_r=24)
        else:
            _neon_text(self._screen, "GO!", pixel_font(140),
                       NEON_GREEN, NEON_GREEN, mid, cy, glow_r=18)

        sub = font(13).render("▸  GET INTO POSITION  ▸", True, INK_DIM)
        self._screen.blit(sub, (mid - sub.get_width() // 2,
                                cy + ring_r + 30))

    # ── Round result ──────────────────────────────────────────────────────────

    def draw_round_result(
        self,
        winner: str,
        p1_round: int,
        p2_round: int,
        p1_total: int,
        p2_total: int,
        p1_stars: int = 0,
        p2_stars: int = 0,
    ) -> None:
        overlay = pygame.Surface((self._w, self._h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 220))
        self._screen.blit(overlay, (0, 0))

        # Card
        card_w, card_h = 880, 460
        card = pygame.Rect((self._w - card_w) // 2,
                           (self._h - card_h) // 2,
                           card_w, card_h)
        pygame.draw.rect(self._screen, SURFACE, card)
        pygame.draw.rect(self._screen, BORDER_LO, card, 1)
        _corner_brackets(self._screen, card, AMBER, length=20, thickness=2)

        mid = self._w // 2
        cy = card.y + 36

        # Top thin label
        rounds_lbl = font(11, bold=True).render(
            "▸  ROUND COMPLETE  ▸", True, NEON_GREEN)
        self._screen.blit(rounds_lbl, (mid - rounds_lbl.get_width() // 2, cy))
        cy += 22

        # Winner banner
        if winner == "TIE":
            ko_text, ko_color = "DRAW!", WHITE
        elif winner == "P1":
            ko_text, ko_color = "P1 WINS!", P1_COLOR
        else:
            ko_text, ko_color = "P2 WINS!", P2_COLOR

        _neon_text(self._screen, ko_text, display_font(80, bold=True),
                   ko_color, ko_color, mid, cy + 36, glow_r=14)
        cy += 90

        # Side-by-side score boxes
        box_w = 320
        box_h = 180
        gap = 40
        boxes_y = cy + 20
        # P1 box
        p1_box = pygame.Rect(mid - box_w - gap // 2, boxes_y, box_w, box_h)
        self._draw_score_box(p1_box, "PLAYER 1", p1_round, P1_COLOR,
                              winner == "P1", winner == "TIE")
        # VS
        vs = display_font(36, bold=True).render("VS", True, INK_FAINT)
        self._screen.blit(vs, (mid - vs.get_width() // 2,
                               boxes_y + box_h // 2 - vs.get_height() // 2))
        # P2 box
        p2_box = pygame.Rect(mid + gap // 2, boxes_y, box_w, box_h)
        self._draw_score_box(p2_box, "PLAYER 2", p2_round, P2_COLOR,
                              winner == "P2", winner == "TIE")

        # Stars under each box
        sy = boxes_y + box_h + 18
        _draw_stars(self._screen, p1_stars, p1_box.centerx, sy,
                    P1_COLOR, size=18)
        _draw_stars(self._screen, p2_stars, p2_box.centerx, sy,
                    P2_COLOR, size=18)

        # Running total
        tot = font(15, bold=True).render(
            f"TOTAL  >>   P1: {p1_total}     P2: {p2_total}", True, AMBER)
        self._screen.blit(tot, (mid - tot.get_width() // 2,
                                card.bottom - 56))

        # CTA prompt
        cta = font(12).render(
            "SAY  'NEXT'   OR   PRESS  N", True, GREY)
        self._screen.blit(cta, (mid - cta.get_width() // 2,
                                card.bottom - 28))

    def _draw_score_box(self, rect: pygame.Rect, name: str, pts: int,
                        color: tuple, is_winner: bool, is_tie: bool) -> None:
        # tinted backing
        bg = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        bg.fill((*color, 18 if is_winner else 8))
        self._screen.blit(bg, rect.topleft)
        pygame.draw.rect(self._screen, color, rect, 2)
        _corner_brackets(self._screen, rect, AMBER, length=10, thickness=2)

        # name
        lbl = display_font(18, bold=True).render(name, True, color)
        self._screen.blit(lbl, (rect.centerx - lbl.get_width() // 2,
                                rect.y + 14))
        # big points
        _neon_text(self._screen, str(pts), display_font(64, bold=True),
                   WHITE, color, rect.centerx, rect.y + 78, glow_r=10)
        # tag
        if is_tie:
            tag, tag_c = "± NO POINTS", INK_DIM
        elif is_winner:
            tag, tag_c = "+1 ROUND WON", NEON_GREEN
        else:
            tag, tag_c = "— ROUND LOST", INK_FAINT
        t = font(11, bold=True).render(tag, True, tag_c)
        self._screen.blit(t, (rect.centerx - t.get_width() // 2,
                              rect.bottom - 28))

    # ── Game over ─────────────────────────────────────────────────────────────

    def draw_game_over(
        self,
        p1_total: int,
        p2_total: int,
        overall_winner: str,
        history: list,
        anim_t: float = 0.0,
    ) -> None:
        self._screen.fill(BG)
        # Faint grid floor in the background
        gf = _get_grid_floor(self._w, self._h // 2)
        self._screen.blit(gf, (0, self._h // 2))
        # dim it
        dim = pygame.Surface((self._w, self._h // 2), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 200))
        self._screen.blit(dim, (0, self._h // 2))

        COUNT_DUR    = 2.0
        REVEAL_DELAY = 2.0

        mid = self._w // 2
        margin = 60

        # ── Headline ──────────────────────────────────────────────────────────
        cy = 50
        _neon_text(self._screen, "GAME  OVER", display_font(72, bold=True),
                   P2_COLOR, P2_COLOR, mid, cy, glow_r=14)
        cy += 50
        sub = font(11, bold=True).render(
            f"▸  MATCH SUMMARY  ·  NODE 0xA7  ·  "
            f"{len(history)} ROUNDS PLAYED  ◂", True, INK_DIM)
        self._screen.blit(sub, (mid - sub.get_width() // 2, cy))
        cy += 18

        pygame.draw.line(self._screen, NEON_GREEN,
                         (margin, cy), (self._w - margin, cy), 1)
        cy += 12

        # ── Scoreboard frame ─────────────────────────────────────────────────
        board = pygame.Rect(margin, cy, self._w - margin * 2,
                            self._h - cy - 130)
        pygame.draw.rect(self._screen, SURFACE, board)
        pygame.draw.rect(self._screen, BORDER_LO, board, 1)
        _corner_brackets(self._screen, board, AMBER, length=14, thickness=2)

        # ── Column layout (relative to board) ────────────────────────────────
        bx = board.x + 24
        bw = board.w - 48
        col_round = bx
        col_pose  = bx + 60
        col_p1bar = bx + int(bw * 0.50)
        col_p1pts = bx + int(bw * 0.62)
        col_p2bar = bx + int(bw * 0.72)
        col_p2pts = bx + int(bw * 0.84)
        col_win   = bx + int(bw * 0.92)

        # ── Header row ───────────────────────────────────────────────────────
        hy = board.y + 16
        hf = font(11, bold=True)
        for txt, x, c in [
            ("RND",     col_round, INK_DIM),
            ("POSE",    col_pose,  INK_DIM),
            ("P1 PTS",  col_p1bar, P1_COLOR),
            ("P2 PTS",  col_p2bar, P2_COLOR),
            ("WINNER",  col_win,   INK_DIM),
        ]:
            self._screen.blit(hf.render(txt, True, c), (x, hy))
        hy += 18
        pygame.draw.line(self._screen, BORDER_LO,
                         (board.x + 12, hy), (board.right - 12, hy), 1)
        hy += 6

        # ── Rows (animate in) ────────────────────────────────────────────────
        row_h = 28
        for i, entry in enumerate(history):
            if anim_t < i * 0.2:
                break
            pose_name, p1_pts, p2_pts, p1_st, p2_st = entry

            if p1_pts > p2_pts:
                w_lbl, w_clr = "P1", P1_COLOR
                p1_clr, p2_clr = P1_COLOR, INK_DIM
            elif p2_pts > p1_pts:
                w_lbl, w_clr = "P2", P2_COLOR
                p1_clr, p2_clr = INK_DIM, P2_COLOR
            else:
                w_lbl, w_clr = "—", INK_FAINT
                p1_clr = p2_clr = WHITE

            name_display = pose_name if len(pose_name) <= 22 else pose_name[:20] + ".."

            self._screen.blit(display_font(20, bold=True)
                              .render(f"0{i + 1}", True, NEON_GREEN),
                              (col_round, hy - 2))
            self._screen.blit(font(13).render(
                name_display.upper(), True, WHITE), (col_pose, hy + 1))

            # Mini bars + numbers
            _mini_bar(self._screen,
                      pygame.Rect(col_p1bar, hy + 8, 80, 6),
                      p1_pts / 100.0, P1_COLOR)
            self._screen.blit(font(13, bold=True)
                              .render(str(p1_pts), True, p1_clr),
                              (col_p1pts, hy + 1))

            _mini_bar(self._screen,
                      pygame.Rect(col_p2bar, hy + 8, 80, 6),
                      p2_pts / 100.0, P2_COLOR)
            self._screen.blit(font(13, bold=True)
                              .render(str(p2_pts), True, p2_clr),
                              (col_p2pts, hy + 1))

            self._screen.blit(font(12, bold=True)
                              .render(f"▸ {w_lbl}", True, w_clr),
                              (col_win, hy + 1))

            hy += row_h
            pygame.draw.line(self._screen, (16, 20, 28),
                             (board.x + 12, hy - 4),
                             (board.right - 12, hy - 4), 1)

        # ── Totals strip ─────────────────────────────────────────────────────
        ease     = 1.0 - (1.0 - min(1.0, anim_t / COUNT_DUR)) ** 3
        shown_p1 = int(p1_total * ease)
        shown_p2 = int(p2_total * ease)

        totals_y = board.bottom - 56
        pygame.draw.line(self._screen, AMBER,
                         (board.x + 12, totals_y - 6),
                         (board.right - 12, totals_y - 6), 1)

        third = (board.w - 48) // 3
        for i, (lab, val, col) in enumerate([
            ("TOTAL P1", shown_p1, P1_COLOR),
            ("TOTAL P2", shown_p2, P2_COLOR),
            ("DELTA",    shown_p1 - shown_p2, AMBER),
        ]):
            cx = board.x + 24 + third * i + third // 2
            lbl = font(11, bold=True).render(lab, True, INK_DIM)
            self._screen.blit(lbl, (cx - lbl.get_width() // 2, totals_y))
            sign = "+" if i == 2 and val >= 0 else ""
            _neon_text(self._screen, f"{sign}{val}",
                       display_font(36, bold=True),
                       col, col, cx, totals_y + 32, glow_r=8)

        # ── Overall stars (small) ────────────────────────────────────────────
        from vision.pose_scorer import PoseScorer
        p1_avg = p1_total / (len(history) * 100) if history else 0
        p2_avg = p2_total / (len(history) * 100) if history else 0
        p1_overall_stars = PoseScorer.score_to_stars(p1_avg)
        p2_overall_stars = PoseScorer.score_to_stars(p2_avg)

        star_y = self._h - 90
        overall_label = font(11, bold=True).render("OVERALL:", True, INK_DIM)
        self._screen.blit(overall_label, (mid - 320, star_y - 6))
        _draw_stars(self._screen, p1_overall_stars,
                    mid - 150, star_y, P1_COLOR, size=18)
        _draw_stars(self._screen, p2_overall_stars,
                    mid + 150, star_y, P2_COLOR, size=18)

        # ── Champion banner (slides up) ──────────────────────────────────────
        if anim_t >= REVEAL_DELAY:
            t = min(1.0, (anim_t - REVEAL_DELAY) / 0.7)
            ease_in = 1 - (1 - t) ** 3
            if overall_winner == "TIE":
                w_text, w_color = "DRAW!", WHITE
            elif overall_winner == "P1":
                w_text, w_color = "PLAYER 1  WINS!", P1_COLOR
            else:
                w_text, w_color = "PLAYER 2  WINS!", P2_COLOR

            target_y = self._h - 50
            start_y  = self._h + 60
            banner_y = int(start_y + (target_y - start_y) * ease_in)
            _neon_text(self._screen, w_text, display_font(52, bold=True),
                       w_color, w_color, mid, banner_y, glow_r=12)

        if anim_t >= REVEAL_DELAY + 1.2:
            blink = (math.sin(_time.time() * 3) + 1) / 2
            again_color = (
                int(INK_DIM[0] + (WHITE[0] - INK_DIM[0]) * blink),
                int(INK_DIM[1] + (WHITE[1] - INK_DIM[1]) * blink),
                int(INK_DIM[2] + (WHITE[2] - INK_DIM[2]) * blink),
            )
            again = font(12).render(
                "SAY  'START GAME'   OR   PRESS  SPACE   TO PLAY AGAIN",
                True, again_color)
            self._screen.blit(again, (mid - again.get_width() // 2,
                                      self._h - 18))

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _bgr_to_surface(frame: np.ndarray) -> pygame.Surface:
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        return pygame.surfarray.make_surface(rgb.swapaxes(0, 1))

    def tick(self) -> None:
        pygame.display.flip()
        self._clock.tick(self._fps)

    def quit(self) -> None:
        pygame.quit()
