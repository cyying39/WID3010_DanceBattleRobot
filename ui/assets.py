"""
ui/assets.py  —  DANCE BATTLE ROBOT
Arcade-cyberpunk palette + layout constants + cached fonts.

Drop-in replacement for the original assets.py — all existing names are
preserved so hud.py / display.py keep importing without changes. New names
added at the bottom (AMBER, INK_DIM, etc.) are used by the redesigned UI.
"""

import pygame

# ── Neon arcade colour palette ────────────────────────────────────────────────
BG          = (  4,   5,   8)
PANEL_BG    = ( 10,  13,  18)
SURFACE     = ( 14,  18,  23)

P1_COLOR    = ( 90, 200, 255)    # neon cyan
P2_COLOR    = (255,  70,  95)    # hot magenta-red
GOLD        = (255, 210,  70)    # amber-gold
AMBER       = GOLD
WHITE       = (235, 240, 245)
GREY        = (138, 150, 166)
INK_DIM     = GREY
INK_FAINT   = ( 74,  82,  96)
BLACK       = (  0,   0,   0)
DARK_BG     = BG

NEON_GREEN        = ( 80, 255, 150)
CENTER_LINE_COLOR = NEON_GREEN

# HP bar gradient
HP_GREEN    = NEON_GREEN
HP_YELLOW   = (255, 210,  70)
HP_RED      = (255,  70,  95)
HP_EMPTY    = ( 20,  24,  32)

BORDER_LO   = ( 28,  34,  44)
BORDER_HI   = NEON_GREEN
ACCENT      = NEON_GREEN

GREEN_OK    = HP_GREEN
RED_BAD     = HP_RED
TIMER_COLOR = AMBER
STAR_ON     = AMBER
STAR_OFF    = ( 50,  56,  68)

# Soft / glow shades (RGB ready — alpha applied at draw time)
GREEN_SOFT  = ( 80, 255, 150)
P1_SOFT     = ( 90, 200, 255)
P2_SOFT     = (255,  70,  95)
AMBER_SOFT  = (255, 210,  70)

# ── Layout ────────────────────────────────────────────────────────────────────
HUD_H          = 80
SCORE_BAR_H    = 56
HINT_BAR_H     = 36

PLAYER_PANEL_W = 400
TARGET_PANEL_W = 480
PANEL_H        = 568            # depends on window height; recomputed at runtime

P1_PANEL_X     = 0
TARGET_PANEL_X = 400
P2_PANEL_X     = 880

BUTTON_W = 84
BUTTON_H = 30

# ── Fonts ─────────────────────────────────────────────────────────────────────
_cache: dict = {}

# Preferred families per role — tried in order, first hit wins.
_FAMILIES_MONO    = ["JetBrains Mono", "Menlo", "Consolas",
                     "DejaVu Sans Mono", "Courier New"]
_FAMILIES_DISPLAY = ["Space Grotesk", "Helvetica Neue", "Inter",
                     "Arial Black", "Arial"]
_FAMILIES_PIXEL   = ["VT323", "Press Start 2P", "Consolas",
                     "DejaVu Sans Mono", "Courier New"]


def _init():
    if not pygame.font.get_init():
        pygame.font.init()


def _try_families(families, size, bold=False):
    _init()
    available = set(pygame.font.get_fonts())
    norm = {f.lower().replace(" ", ""): f for f in families}
    for key, family in norm.items():
        if key in available:
            try:
                return pygame.font.SysFont(family, size, bold=bold)
            except Exception:
                pass
    # SysFont gracefully picks a default when family is missing
    return pygame.font.SysFont(families[0], size, bold=bold)


def font(size: int, bold: bool = False) -> pygame.font.Font:
    """Mono — terminal feel. Used for everything narrative/HUD."""
    key = ("mono", size, bold)
    if key not in _cache:
        _cache[key] = _try_families(_FAMILIES_MONO, size, bold=bold)
    return _cache[key]


def display_font(size: int, bold: bool = True) -> pygame.font.Font:
    """Display sans — used for big headlines and the title."""
    key = ("display", size, bold)
    if key not in _cache:
        _cache[key] = _try_families(_FAMILIES_DISPLAY, size, bold=bold)
    return _cache[key]


def pixel_font(size: int) -> pygame.font.Font:
    """Chunky retro display font — used for marquee text."""
    key = ("pixel", size)
    if key not in _cache:
        _cache[key] = _try_families(_FAMILIES_PIXEL, size, bold=False)
    return _cache[key]


def init_fonts() -> None:
    _init()
