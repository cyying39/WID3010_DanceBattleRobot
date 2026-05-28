from __future__ import annotations
import os
import pygame
from ui.assets import TARGET_PANEL_W, PANEL_H, DARK_BG, GOLD, WHITE, GREY
from poses.pose_library import ReferencePose

# Label area height reserved at the bottom
_LABEL_H = 90


class PoseRenderer:
    """
    Renders a real reference photo for each pose.
    Images are loaded from assets/poses/ and matched by pose name.
    Falls back to a text placeholder if no image is found.
    """

    def __init__(self, width: int = TARGET_PANEL_W, height: int = PANEL_H):
        self._w = width
        self._h = height
        self._cache: dict[str, pygame.Surface] = {}
        self._assets_dir = os.path.join(
            os.path.dirname(__file__), "..", "assets", "poses"
        )

    def render(self, pose: ReferencePose) -> pygame.Surface:
        if pose.name in self._cache:
            return self._cache[pose.name]

        surf = pygame.Surface((self._w, self._h))
        surf.fill(DARK_BG)

        img_loaded = self._draw_image(surf, pose.name)
        if not img_loaded:
            self._draw_placeholder(surf, pose.name)

        self._draw_label(surf, pose)

        self._cache[pose.name] = surf
        return surf

    # ── Image loading ─────────────────────────────────────────────────────────

    def _draw_image(self, surf: pygame.Surface, pose_name: str) -> bool:
        """Try to load and draw a photo for this pose. Returns True if successful."""
        for ext in (".jpg", ".jpeg", ".png"):
            path = os.path.join(self._assets_dir, pose_name + ext)
            if os.path.exists(path):
                try:
                    img = pygame.image.load(path).convert()
                    img_w, img_h = img.get_size()

                    # Image area = full panel minus label strip at bottom
                    area_w = self._w
                    area_h = self._h - _LABEL_H

                    # Scale to FIT (no cropping) inside the image area
                    scale = min(area_w / img_w, area_h / img_h)
                    new_w = int(img_w * scale)
                    new_h = int(img_h * scale)
                    img = pygame.transform.scale(img, (new_w, new_h))

                    # Centre horizontally, align to top of image area
                    x_off = (area_w - new_w) // 2
                    y_off = (area_h - new_h) // 2
                    surf.blit(img, (x_off, y_off))

                    # Dark strip behind label text
                    overlay = pygame.Surface((self._w, _LABEL_H), pygame.SRCALPHA)
                    overlay.fill((0, 0, 0, 200))
                    surf.blit(overlay, (0, self._h - _LABEL_H))

                    return True
                except Exception as e:
                    print(f"[PoseRenderer] Could not load image '{path}': {e}")
                    return False
        return False

    # ── Fallback ──────────────────────────────────────────────────────────────

    def _draw_placeholder(self, surf: pygame.Surface, pose_name: str) -> None:
        from ui.assets import font
        msg1 = font(16, bold=True).render("[ NO IMAGE ]", True, GREY)
        msg2 = font(13).render(pose_name, True, GREY)
        msg3 = font(11).render("Add image to assets/poses/", True, (50, 50, 70))
        cx = self._w // 2
        cy = (self._h - _LABEL_H) // 2
        surf.blit(msg1, (cx - msg1.get_width() // 2, cy - 30))
        surf.blit(msg2, (cx - msg2.get_width() // 2, cy))
        surf.blit(msg3, (cx - msg3.get_width() // 2, cy + 24))

    # ── Label (pose name + description + stars) ───────────────────────────────

    def _draw_label(self, surf: pygame.Surface, pose: ReferencePose) -> None:
        from ui.assets import font
        cx = self._w // 2

        # Pose name
        name_surf = font(20, bold=True).render(pose.name, True, GOLD)
        surf.blit(name_surf, (cx - name_surf.get_width() // 2, self._h - _LABEL_H + 6))

        # Description — truncate if too long to fit
        desc = pose.description
        desc_fnt = font(13)
        desc_surf = desc_fnt.render(desc, True, WHITE)
        # Shrink text if it overflows the panel width
        while desc_surf.get_width() > self._w - 16 and len(desc) > 10:
            desc = desc[:-4] + "..."
            desc_surf = desc_fnt.render(desc, True, WHITE)
        surf.blit(desc_surf, (cx - desc_surf.get_width() // 2, self._h - _LABEL_H + 34))

        # Difficulty as ASCII stars (avoids Unicode rendering issues)
        stars = "*" * pose.difficulty + "-" * (3 - pose.difficulty)
        diff_surf = font(16).render(stars, True, GOLD)
        surf.blit(diff_surf, (cx - diff_surf.get_width() // 2, self._h - _LABEL_H + 60))